#!/usr/bin/env python3
"""Compare standalone menu control, title and image helpers with JP instructions.

The title routes extend the PC port's title-oracle.py input cases. Retail,
rebuilt and independently linked C execute the complete controllers, image
cache/layout/slicing, fades and font copy. Device, movie, allocation and other
screen handlers are supplied boundaries. This is bounded CPU evidence, not
ordinary play, rendered output or real memory-card/movie transport.
"""

from collections import Counter
import hashlib
import itertools
import json
import random
import re
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_fixture
from check_geometry import ROOT, RETURN, SOURCE_ARENA, Machine, memory_address, signed

CODE, RODATA, DATA = SOURCE_ARENA, SOURCE_ARENA + 0x8000, SOURCE_ARENA + 0x9000
STACK = 0x801FF000
BUNDLE, TIM, IMAGE = 0x801A0000, 0x801A1000, 0x801A5000
SPRITES, BACKGROUND, WORK = 0x801A6000, 0x801AA000, 0x801AB000
PACKETS, ORDERING, TAG = 0x801B0000, 0x801B8000, 0x801B8100
SAVED = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]
OWNED = (
    "main RunTitleMenu SetMenuImageArchive DrawMenuImageLayout GetMenuSprite "
    "SliceMenuSpriteHorizontal SliceMenuSpriteVertical GetMenuBackground "
    "SetMenuFontRegions ClearMenuScreen DrawTitleFade"
).split()
BOUNDARIES = {
    "__main": 0,
    "ResetCallback": 0,
    "InitFileSystem": 1,
    "InitGraphicsSystem": 0,
    "InitMenuMemoryCard": 0,
    "InitPadControl": 0,
    "InitAudioSystem": 0,
    "LoadXaArchive": 2,
    "LoadModule": 1,
    "LoadMenuSound": 2,
    "SelectMenuFont": 1,
    "PollStartupMemoryCard": 0,
    "ReadPadPorts": 0,
    "PresentFrame": 1,
    "RunMissionMenu": 0,
    "RunOptionsMenu": 0,
    "LaunchExecutable": 2,
    "LoadFile": 1,
    "RelocatePointerBundle": 1,
    "FreePointerBundle": 1,
    "LoadTimImage": 1,
    "CreateSprite": 1,
    "FreeSprite": 1,
    "CreateBackground": 1,
    "FreeBackground": 1,
    "DrawSprite": 2,
    "DrawBackground": 2,
    "SetDispMask": 1,
    "OpenMenuMovie": 2,
    "SetMasterVolume": 1,
    "SetSoundEffectVolume": 1,
    "SetXaVolume": 1,
    "SetMenuMovieVolume": 1,
    "DecodeMenuMovieFrame": 0,
    "CloseMenuMovie": 0,
    "VSync": 1,
    "GsInitGraph2": 5,
    "PlaySoundEffect": 2,
    "GsInit3D": 0,
    "GsGetWorkBase": 0,
    "GsSetWorkBase": 1,
    "ClearImage": 4,
    "DrawSync": 1,
}


def source_pack(symbols):
    units = json.loads((ROOT / "config/units.json").read_text())["menu.exe"]
    selected = [
        u
        for u in units
        if set(u["functions"]) & set(OWNED)
        or u["source"] == "src/menu.exe/title_layout.c"
    ]
    wrapper = ROOT / ".build/fixtures/menu_title_source.c"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '#include "../../nonmatching/menu.exe/title.c"\n'
        + "".join(f'#include "../../{u["source"]}"\n' for u in selected)
    )
    gp = sorted({n for u in selected for n in u.get("gp_externs", ())})
    code = compile_fixture(
        wrapper, CODE, gp, target="menu.exe", rodata_address=RODATA, data_address=DATA
    )
    linked = {
        name: int(at, 16) & 0xFFFFFFFF
        for at, _, name in (
            row.split()
            for row in subprocess.check_output(
                [PREFIX + "nm", "--defined-only", wrapper.with_suffix(".elf")],
                text=True,
            ).splitlines()
        )
    }
    if any(not CODE <= linked[n] < RODATA for n in OWNED):
        raise ValueError("menu fixture did not independently link every source body")
    if linked["TitleImageLayout"] != DATA or len(code) != DATA - CODE + 70:
        raise ValueError("independent title layout extent differs")
    return code, {n: linked[n] for n in (*OWNED, "TitleImageLayout")}


class TitleMachine(Machine):
    def __init__(self, image, spec, symbols, source=None):
        super().__init__(image[:2048], gp=int(spec["gp"], 0))
        self.cpu.mem_write(int(spec["load"], 0) & 0x1FFFFF, image[2048:])
        self.symbols = dict(symbols)
        self.executed = Counter()
        if source:
            code, linked = source
            self.load_source(CODE, code)
            self.symbols.update(linked)
            at = symbols["TitleImageLayout"]
            self.put(at, b"\xd3" * 70)
            for alias in (at, memory_address(at)):
                self.cpu.hook_add(
                    unicorn.UC_HOOK_MEM_READ,
                    self.reject_layout,
                    begin=alias,
                    end=alias + 69,
                )
        self.initial_ram = bytes(self.cpu.mem_read(0, 0x200000))
        self.initial_layout = self.get(self.symbols["TitleImageLayout"], 70)
        self.entries = {self.symbols[n]: n for n in (*OWNED, *BOUNDARIES)}
        for at in self.entries:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)

    def reject_layout(self, *args):
        raise ValueError("independent menu C read the original title layout")

    def get(self, at, size):
        return bytes(self.cpu.mem_read(memory_address(at), size))

    def put(self, at, value):
        self.cpu.mem_write(memory_address(at), value)

    def read(self, at, fmt="<I"):
        return struct.unpack(fmt, self.get(at, struct.calcsize(fmt)))[0]

    def write(self, at, value, fmt="<I"):
        self.put(at, struct.pack(fmt, value))

    def configure(self, row):
        self.cpu.mem_write(0, self.initial_ram)
        self.row, self.events, self.calls = row, [], Counter()
        self.pointer, self.movie_frame, self.movie = PACKETS, 0, b""
        self.bounded = False
        layout = self.symbols["TitleImageLayout"]
        self.put(layout - 8, b"\xa7" * 8 + self.initial_layout + b"\x7a" * 8)
        self.put(PACKETS - 8, b"\x69" * 8 + b"\x5a" * 128 + b"\x96" * 8)
        self.write(ORDERING + 4, TAG)
        self.write(TAG, 0xA5FFFFFF)
        self.write(self.symbols["CurrentOrderingTable"], ORDERING)
        self.write(self.symbols["TitleMovieFlags"], row.get("flags", 0), "<h")
        self.write(0x80010008, row.get("save_flags", 0), "<B")
        self.write(BUNDLE, row.get("image_count", 4) | 0x80000000)
        for i in range(48):
            self.write(BUNDLE + 4 + i * 4, TIM + i * 16)
        for at, payload in row.get("initial", ()):
            self.put(at, payload)

    def arguments(self, count):
        return tuple(
            self.cpu.reg_read(mips.UC_MIPS_REG_A0 + i)
            if i < 4
            else self.read(self.cpu.reg_read(mips.UC_MIPS_REG_SP) + i * 4)
            for i in range(count)
        )

    def boundary(self, cpu, address, size, data):
        name = self.entries[address]
        index = self.calls[name]
        self.calls[name] += 1
        if name in OWNED:
            self.executed[name] += 1
            if name == "SetMenuFontRegions":
                self.events.append((name, self.get(self.arguments(1)[0], 16)))
            elif name == "SetMenuImageArchive":
                self.events.append(
                    (
                        name,
                        self.arguments(1),
                        self.read(self.symbols["TitleImageLayout"] + 30, "<B"),
                    )
                )
            elif name == "RunTitleMenu" and self.row.get("main"):
                choices = self.row["choices"]
                if index == len(choices):
                    self.bounded = True
                    cpu.reg_write(mips.UC_MIPS_REG_PC, RETURN)
                    return
                self.events.append(
                    (name, self.read(self.symbols["TitleMovieFlags"], "<h"))
                )
                result = choices[index]
                self.write(
                    self.symbols["TitleMovieFlags"],
                    3 if signed(result) < 0 else 0,
                    "<h",
                )
                cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
                cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
            return

        args = self.arguments(BOUNDARIES[name])
        observed, result = args, 0
        if name == "ReadPadPorts":
            pads = self.row.get("pads", (0,))
            if index > 10000:
                raise ValueError("title did not leave its authored input session")
            result = pads[min(index, len(pads) - 1)]
        elif name == "PollStartupMemoryCard":
            result = int(index >= self.row.get("card_wait", 0))
        elif name in ("LoadModule", "LoadFile", "LaunchExecutable", "OpenMenuMovie"):
            path = self.get(args[0], 96).split(b"\0", 1)[0]
            observed = (path, *args[1:])
            if name == "LoadFile":
                result = BUNDLE
            elif name == "OpenMenuMovie":
                self.movie, self.movie_frame = path, 0
        elif name == "DecodeMenuMovieFrame":
            frames = self.row.get("movie_frames")
            self.movie_frame += 1
            result = (
                frames[min(self.movie_frame - 1, len(frames) - 1)]
                if frames
                else self.movie_frame
            )
        elif name == "RelocatePointerBundle":
            result = args[0]
        elif name == "LoadTimImage":
            image_index = (args[0] - TIM) // 16
            self.put(
                IMAGE,
                struct.pack(
                    "<IhhHHIhhHHI",
                    8,
                    64,
                    32,
                    128,
                    45,
                    TIM + image_index,
                    256,
                    480,
                    16,
                    1,
                    TIM + 128,
                ),
            )
            result = IMAGE
        elif name in ("CreateSprite", "CreateBackground"):
            image_index = (args[0] - self.symbols["MenuImages"]) // 28
            result = (
                SPRITES + image_index * 64 if name == "CreateSprite" else BACKGROUND
            )
            sprite = bytearray(b"\x6d" * 36)
            struct.pack_into("<IhhHH", sprite, 0, 0x20000000, -17, 23, 128, 45)
            sprite[14:16] = bytes((249, 240))
            sprite[20:23] = bytes((128, 128, 128))
            self.put(result, bytes(sprite))
            observed = (args[0], self.get(args[0], 28))
        elif name in ("DrawSprite", "DrawBackground"):
            observed = (self.get(args[0], 36), args[1])
        elif name == "GsGetWorkBase":
            result = self.pointer
        elif name == "GsSetWorkBase":
            self.pointer = args[0]
        elif name == "ClearImage":
            observed = (self.get(args[0], 8), *args[1:])
        elif name == "PresentFrame":
            if not PACKETS <= self.pointer <= PACKETS + 128:
                raise ValueError("fade packet escaped its reservation")
            observed = (
                *args,
                self.read(self.symbols["GameTick"]),
                self.get(PACKETS, self.pointer - PACKETS),
                self.read(TAG),
                self.get(self.symbols["BackgroundRed"], 3),
            )
            tick = self.read(self.symbols["GameTick"])
            self.write(
                self.symbols["GameTick"],
                (tick + self.row.get("tick_step", 1)) & 0xFFFFFFFF,
            )
            self.pointer = PACKETS
            self.write(TAG, 0xA5FFFFFF)
        self.events.append((name, observed))
        for location, payload in self.row.get("changes", {}).get((name, index), ()):
            at = self.symbols[location] if isinstance(location, str) else location
            self.put(at, payload)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def run(self, name, *args):
        saved = [0x12340000 + i * 17 for i in range(len(SAVED))]
        for register, value in zip(SAVED, saved):
            self.cpu.reg_write(register, value)
        result = self.call(self.symbols[name], *args, instruction_limit=10000000)
        if name != "main" and (
            self.cpu.reg_read(mips.UC_MIPS_REG_SP) != STACK
            or self.cpu.reg_read(mips.UC_MIPS_REG_GP) != self.gp
            or [self.cpu.reg_read(r) for r in SAVED] != saved
        ):
            raise ValueError(f"menu returning ABI differs: {name}")
        if name == "main" and (
            not self.bounded or self.cpu.reg_read(mips.UC_MIPS_REG_SP) != STACK - 48
        ):
            raise ValueError("main failed its bounded dispatch checkpoint")
        return result

    def state(self):
        s = self.symbols
        return (
            self.get(s["TitleImageLayout"] - 8, 86),
            self.get(s["MenuImages"], 48 * 28),
            self.get(s["MenuSprites"], 48 * 4),
            self.get(s["MenuBackground"], 4),
            self.get(s["MenuHorizontalSlice"], 84),
            self.get(s["MenuFontRegions"], 16),
            self.get(s["TitleMovieFlags"], 2),
            self.get(s["GameTick"], 4),
            self.get(0x80010000, 16),
            self.get(PACKETS - 8, 144),
            self.read(TAG),
            self.get(WORK - 8, 128),
            self.get(SPRITES, 48 * 64),
            self.get(BACKGROUND, 36),
        )


def compare(machines, name, row, args=(), *, returns=True):
    observed = []
    for machine in machines:
        machine.configure(row)
        result = machine.run(name, *args)
        observed.append((result if returns else None, machine.events, machine.state()))
    if any(item != observed[0] for item in observed[1:]):
        for lane, item in enumerate(observed[1:], 1):
            if item != observed[0]:
                for event, pair in enumerate(
                    itertools.zip_longest(observed[0][1], item[1])
                ):
                    if pair[0] != pair[1]:
                        raise ValueError(
                            f"menu {name} lane {lane} event {event}: {pair}; row={row}"
                        )
                raise ValueError(
                    f"menu {name} lane {lane} result/state differs; row={row}"
                )
    return observed[0]


def title_cases():
    # Same seed, holds, releases, opposing directions and random traces as the
    # existing PC oracle; additional cases exercise both movie branches.
    cases = [[0] * 1900, [0] * 32 + [0x2000] * 50 + [0, 0x2000] + [0] * 40]
    for selection in range(3):
        cases.append(
            [0] * 32
            + [0x2000, 0, 0x10, 0]
            + [0x40, 0] * selection
            + [0x2000]
            + [0] * 40
        )
    cases.append(
        [0] * 32
        + [8, 0]
        + [0x40, 0] * 8
        + [0x10, 0] * 8
        + [0x2010, 0, 0x50, 0, 0x2000]
        + [0] * 40
    )
    rng = random.Random(642)
    for _ in range(60):
        pads = [0] * 32
        for _ in range(160):
            pads += [
                rng.choice([0, 8, 0x10, 0x40, 0x50, 0x80, 0x20, 0x4000, 0x8010])
            ] * rng.randrange(1, 8) + [0] * rng.randrange(0, 4)
        cases.append(pads + [0, 0x2000] + [0] * 40)
    rows = [{"pads": pads} for pads in cases]
    for flags in (1, 2, 3):
        rows.append({"flags": flags})
        rows.append(
            {
                "flags": flags,
                "pads": [0x2000] * 12
                + [0, 0x2000, 0, 8, 0, 0x40, 0, 0x2000]
                + [0] * 40,
            }
        )
        rows.append(
            {"flags": flags, "movie_frames": [-1, 212, 213, 2689, 2690], "tick_step": 7}
        )
    rows += [
        {
            "flags": 3,
            "changes": {("OpenMenuMovie", 0): [("TitleMovieFlags", b"\x00\x00")]},
        },
        {
            "flags": 1,
            "changes": {("CloseMenuMovie", 0): [("TitleMovieFlags", b"\x02\x00")]},
        },
        {
            "pads": cases[2],
            "changes": {
                ("PresentFrame", 30): [(SPRITES + 2 * 64 + 20, bytes((127, 5, 255)))]
            },
        },
    ]
    return rows


def check_helpers(machines):
    count = 0
    for name in ("ClearMenuScreen", "DrawTitleFade"):
        for value in (
            0,
            -32768,
            -2147483648,
            -257,
            -240,
            -1,
            1,
            127,
            240,
            255,
            256,
            2147483647,
        ):
            compare(machines, name, {}, (value,), returns=False)
            count += 1
    for flags in range(255):
        records = (
            struct.pack("<BBhhhBB", flags, flags % 4, -32768, 32767, -1, 3, 255)
            + bytes((255,))
            + bytes(9)
        )
        compare(
            machines,
            "DrawMenuImageLayout",
            {"initial": [(WORK, records)]},
            (WORK,),
            returns=False,
        )
        count += 1
    sprite = bytes((i * 29 + 17) & 255 for i in range(36))
    for name in ("SliceMenuSpriteHorizontal", "SliceMenuSpriteVertical"):
        for divisions, frame in itertools.product(
            (-32768, -3, -1, 1, 3, 256, 32767), (-32768, -1, 0, 1, 32767)
        ):
            compare(
                machines,
                name,
                {"initial": [(WORK - 8, b"\x69" * 8 + sprite + b"\x96" * 8)]},
                (WORK, divisions, frame),
            )
            count += 1
    for alignment in range(4):
        payload = bytes((i * 19 + 29) & 255 for i in range(32))
        compare(
            machines,
            "SetMenuFontRegions",
            {"initial": [(WORK, payload)]},
            (WORK + alignment,),
            returns=False,
        )
        count += 1
    # Retail does not clamp the archive count to the 48-entry image cache.
    for images in (0, 1, 4, 48, 49):
        compare(machines, "SetMenuImageArchive", {"image_count": images}, (BUNDLE,))
        count += 1
    for images in (1, 5):
        row = {
            "changes": {
                ("LoadTimImage", 0): [(BUNDLE, struct.pack("<I", 0x80000000 | images))]
            }
        }
        compare(machines, "SetMenuImageArchive", row, (BUNDLE,))
        count += 1
    s = machines[0].symbols
    pointers = struct.pack("<48I", *(SPRITES + i * 64 for i in range(48)))
    row = {
        "initial": [
            (s["MenuSprites"], pointers),
            (s["MenuBackground"], struct.pack("<I", BACKGROUND)),
        ],
        "changes": {
            ("FreeSprite", 0): [
                (s["MenuSprites"] + 4, bytes(4)),
                (s["MenuSprites"] + 47 * 4, struct.pack("<I", SPRITES)),
            ]
        },
    }
    compare(machines, "SetMenuImageArchive", row, (0,))
    count += 1
    for name, storage in (
        ("SliceMenuSpriteHorizontal", "MenuHorizontalSlice"),
        ("SliceMenuSpriteVertical", "MenuVerticalSlice"),
    ):
        for offset in (-4, 0, 4):
            row = {
                "initial": [
                    (s[storage] - 8, bytes((i * 11 + 7) & 255 for i in range(52)))
                ]
            }
            compare(machines, name, row, (s[storage] + offset, -3, 32767))
            count += 1
    records = (
        struct.pack("<BBhhhBB", 1, 1, 5, 6, 2, 0, 0) * 2 + bytes((255,)) + bytes(9)
    )
    row = {
        "initial": [(WORK, records)],
        "changes": {
            ("CreateSprite", 0): [(WORK + 2, struct.pack("<3h", -123, 456, -7))],
            ("DrawSprite", 0): [(WORK + 10, b"\xff")],
        },
    }
    compare(machines, "DrawMenuImageLayout", row, (WORK,), returns=False)
    count += 1
    return count


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["menu.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/menu.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact MENU.EXE build before title checks")
    symbols = {
        n: int(at, 16)
        for n, at in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / "config/menu.exe.symbols.ld").read_text(),
        )
    }
    pack = source_pack(symbols)
    machines = [
        TitleMachine(original, spec, symbols),
        TitleMachine(rebuilt, spec, symbols),
        TitleMachine(rebuilt, spec, symbols, pack),
    ]
    helpers = check_helpers(machines)
    print(
        f"MENU helpers: {helpers} cache/layout/slice/font/fade cases pass three lanes",
        flush=True,
    )
    main_count = 0
    for flags, delay in itertools.product((0, 1, 0x7E, 0xFF), (0, 1, 7)):
        row = {
            "main": True,
            "choices": [-1, -1, 0, 1, 2, 3, -2, 0x10001, 0xFFFF],
            "save_flags": flags,
            "card_wait": delay,
            "changes": {("PollStartupMemoryCard", delay): [(0x80010008, b"\x84")]},
        }
        _, events, _ = compare(machines, "main", row, returns=False)
        calls = Counter(name for name, *_ in events)
        if (
            calls["RunMissionMenu"] != 1
            or calls["LaunchExecutable"] != 2
            or calls["RunOptionsMenu"] != 1
        ):
            raise ValueError(
                "main dispatch did not preserve short results and retry routing"
            )
        main_count += 1
    print(
        f"MENU main: {main_count} bounded startup/card/dispatch cases pass three lanes",
        flush=True,
    )
    rows, frames = title_cases(), 0
    for index, row in enumerate(rows):
        result, events, _ = compare(machines, "RunTitleMenu", row)
        frames += sum(n == "PresentFrame" for n, *_ in events)
        if index == 0 and result != -1:
            raise ValueError("title inactivity did not restart attract mode")
        if index in (2, 3, 4) and result != index - 2:
            raise ValueError("title returned the wrong selected destination")
    if set(OWNED) - machines[2].executed.keys():
        raise ValueError("menu fixture failed to exercise every independent C body")
    print(
        f"MENU title: {len(rows)} complete sessions / {frames} presentations pass retail/rebuilt/independent C; relocated layout and returning ABI checked; device boundaries supplied, no ordinary-play claim",
        flush=True,
    )


if __name__ == "__main__":
    main()
