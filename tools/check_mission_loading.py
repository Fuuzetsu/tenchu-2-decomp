#!/usr/bin/env python3
"""Check mission-loading glyph conversion, uploads and cached-image ownership.

Reuses the guarded-memory, allocator and ABI instruction fixtures. SDK TIM
parsing and free execute; file acquisition, GPU upload and synchronization are
supplied boundaries. This does not establish displayed output or ordinary play.
"""

import argparse
from functools import partial
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_backgrounds import ExpectedBackground, value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_graphics import DRAW_SYNC, LOAD_FILE, LOAD_IMAGE, get, put
from check_map_models import owned
from check_memory import ALLOCATE, BASE, LAST_ALLOCATION, RELEASE, expect_layout
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

RUN, CODE, MEMORY_C = 0x800627AC, 0x80180000, 0x80190000
PARSE, CACHE, PAGE, PATH = 0x80073DD0, 0x8008E9D0, 0x8008EA94, 0x800130B4
FILE, OTHER, CAPACITY = BASE + 8, 0x80150000, 8192
STACKS = (0x801FF000 - 120, 0x801FF000 - 240)
MAIN_SYMBOLS = {
    "ShowMissionLoading": RUN,
    "LoadFile": LOAD_FILE,
    "GsGetTimInfo": PARSE,
    "LoadImage": LOAD_IMAGE,
    "DrawSync": DRAW_SYNC,
    "valloc": ALLOCATE,
    "vfree": RELEASE,
    "MemoryBase": BASE,
    "LastAllocation": LAST_ALLOCATION,
    "MissionLoadingImage": CACHE,
    "DrawingPage": PAGE,
    "MissionLoadingImagePath": PATH,
}


class MissingImage(Exception):
    """Stop at the unchecked null TIM pointer, before executing the SDK parser."""


class LoadingMachine(ThinkingMachine):
    def __init__(
        self,
        image,
        code=None,
        memory=None,
        *,
        symbols=MAIN_SYMBOLS,
        gp=0x8008E464,
        sources=(),
    ):
        super().__init__(image, gp=gp)
        self.symbols = symbols
        self.events, self.counts, self.changes = [], {}, {}
        self.file_result = symbols["MemoryBase"] + 8
        routes = (
            {}
            if code is None
            else {
                symbols["ShowMissionLoading"]: CODE,
                symbols["vfree"]: MEMORY_C + symbols["vfree"] - symbols["valloc"],
            }
        )
        if code is not None:
            put(self, CODE, code)
            put(self, MEMORY_C, memory)
        for address, contents, entries in sources:
            self.load_source(address, contents, entries)
            routes.update((entry, address + offset) for entry, offset in entries)
        self.canonical = {target: entry for entry, target in routes.items()}
        for entry, target in routes.items():
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, target, begin=entry, end=entry
            )
        self.boundaries = {
            symbols[name]: event
            for name, event in (
                ("LoadFile", "file"),
                ("GsGetTimInfo", "parse"),
                ("LoadImage", "upload"),
                ("DrawSync", "sync"),
                ("vfree", "free"),
            )
        }
        for entry in (symbols["ShowMissionLoading"], *self.boundaries):
            at = routes.get(entry, entry)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)

    def redirect(self, cpu, address, size, target):
        cpu.reg_write(mips.UC_MIPS_REG_PC, target)

    def call(self, entry, *args, instruction_limit=1000000):
        return super().call(entry, *args, instruction_limit=instruction_limit)

    def boundary(self, cpu, address, size, data):
        symbols = self.symbols
        entry = self.canonical.get(address, address)
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if entry == symbols["ShowMissionLoading"]:
            self.events.append(("run", args[0]))
            return
        name = self.boundaries[entry]
        if entry == symbols["LoadFile"]:
            event = (name, args[0], get(self, args[0], 40).split(b"\0", 1)[0])
        elif entry == symbols["LoadImage"]:
            rect = struct.unpack("<4h", get(self, args[0], 8))
            sp = cpu.reg_read(mips.UC_MIPS_REG_SP)
            event = (
                name,
                rect,
                args[1],
                get(self, args[1], rect[2] * rect[3] * 2),
                get(self, sp + 56, 32),
            )
        else:
            event = (name, *args[: 2 if entry == symbols["GsGetTimInfo"] else 1])
        self.events.append(event)
        index = self.counts.get(name, 0)
        self.counts[name] = index + 1
        for at, changed in self.changes.get((name, index), ()):
            put(self, at, changed)
        if entry == symbols["GsGetTimInfo"]:
            if args[0] == 4:
                raise MissingImage
            return
        if entry == symbols["vfree"]:
            return
        cpu.reg_write(
            mips.UC_MIPS_REG_V0, self.file_result if entry == symbols["LoadFile"] else 0
        )
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def make_image(width=16, height=144, mode=2, palette=False):
    data = bytearray(struct.pack("<2I", 16, mode | (8 if palette else 0)))
    if palette:
        data += struct.pack("<I4H", 44, 640, 480, 16, 1) + bytes(range(32))
    pixels = [((i * 1237 + 37) ^ (i << 4)) & 65535 for i in range(16 * 144)]
    # Mixed transparent runs, high-bit-only pixels and later opaque islands.
    for row in range(144):
        start, end = row % 7, 8 + row % 8
        for x in range(16):
            if x < start or x == end:
                pixels[row * 16 + x] = 0x8000 if x & 1 else 0
    data += struct.pack("<I4H", 12 + len(pixels) * 2, 320, 0, width, height)
    data += struct.pack("<2304H", *pixels)
    return bytes(data)


class ExpectedLoading(ExpectedBackground):
    def __init__(
        self, machines, blob, cached, page, changes, file_result, symbols=MAIN_SYMBOLS
    ):
        self.symbols = symbols
        base = symbols["MemoryBase"]
        self.memory = owned(
            (),
            (
                (base - 8, (CAPACITY + 2) * 4 + 16),
                (OTHER - 8, len(blob) + 528),
                (symbols["LastAllocation"] - 8, 20),
                (symbols["MissionLoadingImage"] - 8, 20),
                (symbols["DrawingPage"] - 8, 18),
                *((sp + 16, 72) for sp in STACKS),
            ),
        )
        self.events, self.counts, self.changes = [], {}, changes
        self.file_result = file_result
        words = (len(blob) + 3) // 4
        self.blocks = [
            [base, words, True],
            [base + (words + 2) * 4, CAPACITY - words - 2, False],
        ]
        self.header(0)
        self.header(1)
        word(self.memory, symbols["LastAllocation"], base + 8)
        word(self.memory, symbols["MissionLoadingImage"], cached)
        half(self.memory, symbols["DrawingPage"], page)
        patch(self.memory, base + 8, blob)
        patch(self.memory, OTHER, blob)
        for machine in machines:
            machine.changes, machine.file_result = changes, file_result
            machine.events.clear()
            machine.counts.clear()
            for at, data in self.memory.items():
                put(machine, at, bytes(data))

    def run(self, raw_step, depth=0):
        self.events.append(("run", raw_step & 0xFFFFFFFF))
        m, step, sp = self.memory, short(raw_step), STACKS[depth]
        cache, page = self.symbols["MissionLoadingImage"], self.symbols["DrawingPage"]
        if step < 0:
            if value(m, cache):
                self.release(value(m, cache))
                word(m, cache, 0)
            return
        if step == 0 and value(m, cache) == 0:
            self.event(
                "file",
                self.symbols["MissionLoadingImagePath"],
                b"o:\\cdimage\\game\\image\\kuji.tim",
            )
            word(m, cache, self.file_result)
        file = value(m, cache)
        descriptor, rectangle, pixels = sp + 16, sp + 48, sp + 56
        self.event("parse", file + 4, descriptor)
        if file == 0:
            raise MissingImage
        mode = value(m, file + 4)
        word(m, descriptor, mode)
        block = file + 8
        if mode & 8:
            patch(m, descriptor + 16, peek(m, block + 4, 8))
            word(m, descriptor + 24, block + 12)
            block += value(m, block)
        patch(m, descriptor + 4, peek(m, block + 4, 8))
        word(m, descriptor + 12, block + 12)
        half(m, rectangle + 6, 1)
        row = 0
        while row < value(m, descriptor + 10, "<H") // 9:
            width = value(m, descriptor + 8, "<H")
            if width > 16:
                raise ValueError(
                    "fixture does not execute the unchecked stack overflow"
                )
            source = value(m, descriptor + 12) + (step % 10) * 512 + row * 32
            for x in range(width):
                color = value(m, source + x * 2, "<H")
                if step < 10:
                    result = color & 0x7FFF
                else:
                    level = max(color & 31, color >> 5 & 31, color >> 10 & 31) // 2
                    result = level * 0x421
                half(m, pixels + x * 2, result)
            converted = struct.unpack("<16H", peek(m, pixels, 32))
            first = next((x for x in range(width) if converted[x]), width)
            if first != width:
                end = next((x for x in range(first, width) if not converted[x]), width)
                first &= ~1
                end += end & 1
                rect = (
                    short(first + (step % 10 - 4) * 20 - (width // 2 - 160)),
                    short(row + (448 if value(m, page, "<h") == 0 else 208)),
                    end - first,
                )
                patch(m, rectangle, struct.pack("<3h", *rect))
                rect = (*rect, value(m, rectangle + 6, "<h"))
                self.event(
                    "upload",
                    rect,
                    pixels + first * 2,
                    peek(m, pixels + first * 2, (end - first) * rect[3] * 2),
                    peek(m, pixels, 32),
                )
            row += 1
        self.event("sync", 0)
        if step == 0:
            for glyph in range(11, 19):
                self.run(glyph, depth + 1)


def case(
    machines,
    label,
    steps=(1,),
    blob=None,
    cached=None,
    page=0,
    changes=None,
    file_result=None,
    *,
    symbols=MAIN_SYMBOLS,
):
    if cached is None:
        cached = symbols["MemoryBase"] + 8
    if file_result is None:
        file_result = symbols["MemoryBase"] + 8
    expected = ExpectedLoading(
        machines,
        blob or make_image(),
        cached,
        page,
        changes or {},
        file_result,
        symbols,
    )
    for step in steps:
        stopped = False
        try:
            expected.run(step)
        except MissingImage:
            stopped = True
        for index, machine in enumerate(machines):
            actual_stop = False
            try:
                machine.checked_call(symbols["ShowMissionLoading"], step)
            except MissingImage:
                actual_stop = True
            if actual_stop != stopped:
                raise ValueError(
                    f"{label}: missing-image boundary differs on machine {index}"
                )
            if machine.events != expected.events:
                mismatch = next(
                    (i, a, b)
                    for i, (a, b) in enumerate(
                        itertools.zip_longest(machine.events, expected.events)
                    )
                    if a != b
                )
                raise ValueError(f"{label}: machine {index} event differs: {mismatch}")
            expect_layout(
                machine, [(words, used) for _, words, used in expected.blocks], symbols
            )
        try:
            verify(machines, expected.memory)
        except ValueError as error:
            raise ValueError(f"{label}, step {step}: {error}") from error


def checks(machines, volume=None, *, symbols=MAIN_SYMBOLS):
    run_case = partial(case, machines, symbols=symbols)
    file = symbols["MemoryBase"] + 8
    cache, page_address = symbols["MissionLoadingImage"], symbols["DrawingPage"]
    count = 0
    for step, page in itertools.product(
        (
            -32768,
            -1,
            0,
            1,
            8,
            9,
            10,
            11,
            18,
            19,
            20,
            32767,
            0x10000,
            0xFFFF0008,
            0x80008000,
        ),
        (-32768, -1, 0, 1, 32767),
    ):
        run_case(f"step/page {step, page}", (step,), page=page)
        count += 1
    for width, height in itertools.product(
        (0, 1, 2, 3, 15, 16), (0, 1, 8, 9, 17, 18, 143, 144, 145)
    ):
        for step in (1, 11):
            run_case(
                f"dimensions {width, height, step}",
                (step,),
                make_image(width, height),
            )
            count += 1
    for height in (32767, 32768, 65535):
        run_case(f"empty tall image {height}", blob=make_image(0, height))
        count += 1
    for mode, palette in itertools.product(range(4), (False, True)):
        run_case(
            f"TIM mode {mode, palette}",
            (0, -1),
            make_image(mode=mode, palette=palette),
            cached=0,
        )
        count += 1
    for fill, step in itertools.product((0, 1, 0x8000, 0xFFFF), (1, 11)):
        blob = make_image()[:20] + struct.pack("<2304H", *([fill] * 2304))
        run_case(f"solid glyph {fill, step}", (step,), blob)
        count += 1
    for first in range(0, 65536, 256):
        blob = bytearray(make_image())
        struct.pack_into("<256H", blob, 20 + 512, *range(first, first + 256))
        for step in (1, 11):
            run_case(f"RGB555 {first, step}", (step,), bytes(blob))
            count += 1
    for cached in (0, file, OTHER, file + 4):
        run_case(f"cleanup {cached:#x}", (-1, -1), cached=cached)
        count += 1
    for step, file_result in ((1, file), (11, file), (0, 0)):
        run_case(
            f"missing image {step, file_result}",
            (step,),
            cached=0,
            file_result=file_result,
        )
        count += 1
    mutations = (
        {("upload", 0): ((page_address, struct.pack("<h", -1)),)},
        {("upload", 0): ((STACKS[0] + 26, struct.pack("<H", 9)),)},
        {("upload", 0): ((STACKS[0] + 24, struct.pack("<H", 3)),)},
        {("upload", 0): ((STACKS[0] + 28, struct.pack("<I", OTHER + 20)),)},
        {("upload", 0): ((file + 20 + 512 + 32, bytes(32)),)},
        {("upload", 0): ((cache, struct.pack("<I", OTHER)),)},
        {("sync", 0): ((cache, struct.pack("<I", OTHER)),)},
        {("free", 0): ((cache, struct.pack("<I", OTHER)),)},
    )
    for index, changes in enumerate(mutations):
        run_case(f"live mutation {index}", (0, 1, -1), changes=changes)
        count += 1
    run_case("carried mission loading", (*range(9), -1, -1), cached=0)
    count += 1
    if volume:
        volume = volume_files(File(volume))
        span = volume[(name_hash(r"o:\cdimage\game\image"), name_hash("kuji.tim"))]
        blob = span.read(0, span.size)
        if (
            hashlib.sha256(blob).hexdigest()
            != "3709601ffd45bab938784df242060c4b4a7d08304a2a4113298c38b357d747db"
        ):
            raise ValueError("wrong JP KUJI.TIM identity")
        for page in (0, 1):
            run_case(
                f"disc image lifecycle {page}",
                (*range(9), -1, -1),
                blob,
                cached=0,
                page=page,
            )
            count += 1
    return count


def check():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--volume", type=Path, help="optional user's extracted VOLUME.DAT"
    )
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before loading checks")
    code = compile_fixture(
        ROOT / "src/game.exe/mission_loading.c", CODE, ("MissionLoadingImage",)
    )
    memory = compile_fixture(
        ROOT / "src/game.exe/memory.c", MEMORY_C, ("LastAllocation",)
    )
    machines = [
        LoadingMachine(original),
        LoadingMachine(rebuilt),
        LoadingMachine(original, code, memory),
    ]
    count = checks(machines, args.volume)
    print(
        f"Mission loading: {count} cases, including every RGB555 word in both modes; retail/rebuilt/independent C agree"
    )


if __name__ == "__main__":
    check()
