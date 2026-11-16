#!/usr/bin/env python3
"""Check equipment description rasterization with the existing instruction fixture.

Supplied font bitmaps exercise the retail rasterizer; BIOS font acquisition and
GPU clear/upload/sync/submission remain boundaries. This does not establish BIOS
contents, rendered pixels, the full equipment selector or ordinary play.
"""

import hashlib
import itertools
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch, verify
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_mission_scenario import CODE, DRAW, QUAD, Reference, ScenarioMachine
from check_mission_scenario import initial as scenario_state
from check_sprite_spawns import half
from check_story_faces import number
from check_water_effects import peek

PREPARE, FONT_LOOKUP, CLEAR, SYNC, UPLOAD, MEMSET, TPAGE = (
    0x800D1B24,
    0x80066420,
    0x8006C740,
    0x8006C5BC,
    0x8006C868,
    0x8007FA10,
    0x8006F2B0,
)
TEXT, FONT, FONT_B = 0x80118020, 0x80118220, 0x80118260


class DescriptionMachine(ScenarioMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image, module, replacements)
        self.fonts = {}
        for entry in (FONT_LOOKUP, CLEAR, SYNC, UPLOAD):
            put(self, entry, bytes.fromhex("0800e00300000000"))
        for entry in (PREPARE, FONT_LOOKUP, CLEAR, SYNC, UPLOAD, MEMSET, TPAGE):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def call(self, address, *arguments, instruction_limit=500000):
        return super().call(address, *arguments, instruction_limit=instruction_limit)

    def boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        result = 0
        if address == CLEAR:
            event = ("clear", get(self, args[0], 8), *args[1:])
        elif address == SYNC:
            event = ("sync", args[0])
        elif address == FONT_LOOKUP:
            event = ("font", args[0])
            result = self.fonts.get(args[0], FONT)
        elif address == UPLOAD:
            rect = get(self, args[0], 8)
            width, height = struct.unpack_from("<2h", rect, 4)
            if (width, height) != (16, 15):
                raise ValueError("description upload escaped its 16x15 bitmap")
            event = ("upload", rect, get(self, args[1], 480))
        elif address == MEMSET:
            event = ("memset", *args[:3])
        elif address == TPAGE:
            event = ("tpage", *map(signed, args), get(self, QUAD, 40))
        else:
            return super().boundary(cpu, address, size, data)
        self.events.append(event)
        index = self.counts[event[0]]
        self.counts[event[0]] += 1
        for at, contents in self.changes.get((event[0], index), ()):
            put(self, at, contents)
        if address in (FONT_LOOKUP, CLEAR, SYNC, UPLOAD):
            for register in (
                *range(mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_T7 + 1),
                mips.UC_MIPS_REG_T8,
                mips.UC_MIPS_REG_T9,
                mips.UC_MIPS_REG_V1,
            ):
                cpu.reg_write(register, 0xBADC0000 + register)
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)


def rasterize(data):
    rows = struct.unpack(">15H", data)
    pixels = [[32767 if row & (0x8000 >> x) else 0 for x in range(16)] for row in rows]
    result = [row[:] for row in pixels]
    for y in range(1, 14):
        for x in range(1, 15):
            vertical = pixels[y - 1][x] == 32767 or pixels[y + 1][x] == 32767
            horizontal = pixels[y][x - 1] == 32767 or pixels[y][x + 1] == 32767
            if pixels[y][x] == 0 and vertical and horizontal:
                result[y][x] = 0x1CE7
    return struct.pack("<240H", *(pixel for row in result for pixel in row))


class DescriptionReference(Reference):
    def __init__(self, state, fonts, changes):
        super().__init__(state, None, changes)
        self.fonts = fonts

    def prepare(self, text, line):
        state = self.state
        patch(state, QUAD + 20, b"\0")
        patch(state, QUAD + 12, b"\0")
        if not (
            number(state, text, "<B") & 128 and number(state, text + 2, "<B") & 128
        ):
            return
        line_y = short(line) * 16
        rect = [0, short(480 - line_y), 256, 15]
        self.emit("clear", struct.pack("<4h", *rect), 0, 0, 0)
        self.emit("sync", 0)
        rect[2] = 16
        if not number(state, text, "<B"):
            patch(state, QUAD + 20, b"\0")
            patch(state, QUAD + 12, b"\0")
            return
        for offset in range(0, 32, 2):
            code = int.from_bytes(peek(state, text + offset, 2), "big")
            self.emit("font", code)
            font = self.fonts.get(code, FONT)
            if font != -1:
                pixels = rasterize(peek(state, font, 30))
                self.emit("upload", struct.pack("<4h", *rect), pixels)
                self.emit("sync", 0)
                rect[0] += 16
            if not number(state, text + offset + 2, "<B"):
                break
        self.emit("memset", QUAD, 255, 40)
        patch(state, QUAD, b"\xff" * 40)
        top, right = (224 - line_y) & 255, (rect[0] - 1) & 255
        for offset, value in (
            (3, 9),
            (7, 44),
            (28, 0),
            (12, 0),
            (21, top),
            (13, top),
            (36, right),
            (20, right),
            (37, (top + 15) & 255),
            (29, (top + 15) & 255),
        ):
            patch(state, QUAD + offset, bytes((value,)))
        page_y = 480 - short(line_y)
        self.emit("tpage", 2, 0, 0, page_y, peek(state, QUAD, 40))
        half(state, QUAD + 22, 256 | ((page_y & 256) >> 4) | ((page_y & 512) << 2))


def initial(text, glyph, at=TEXT):
    state = scenario_state()
    state.update(owned((), ((TEXT - 8, 96), (FONT - 8, 48), (FONT_B - 8, 48))))
    patch(state, at, text)
    patch(state, FONT, glyph)
    patch(state, FONT_B, bytes(value ^ 255 for value in glyph))
    return state


def case(machines, state, line, fonts=None, changes=None, text=TEXT, draw=None):
    fonts = fonts or {}
    for machine in machines:
        machine.reset(changes)
        machine.fonts = fonts
        for at, data in state.items():
            put(machine, at, bytes(data))
    reference = DescriptionReference(state, fonts, changes)
    reference.prepare(text, line)
    if draw is not None:
        reference.run(DRAW, draw, 0)
    for machine in machines:
        machine.checked_call(PREPARE, text, line)
        if draw is not None:
            machine.checked_call(DRAW, *draw)
        if machine.events != reference.events:
            for index, (actual, expected) in enumerate(
                itertools.zip_longest(machine.events, reference.events)
            ):
                if actual != expected:
                    raise ValueError(
                        f"equipment description differs at event {index}, line {line}: {actual!r} != {expected!r}"
                    )
    verify(machines, state)
    return reference.events


def check():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("game.exe", "game/datamng.bin"):
        spec = specs[target]
        source = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(source).hexdigest() != spec["sha256"] or result != source:
            raise ValueError(f"run exact {target} build before description checks")
        original.append(source)
        rebuilt.append(result)
    replacements = [
        (
            entry,
            CODE + index * 0x1000,
            compile_fixture(
                ROOT / "src/game/datamng.bin" / source,
                CODE + index * 0x1000,
                target="game/datamng.bin",
            ),
        )
        for index, (entry, source) in enumerate(
            (
                (PREPARE, "equipment_description_prepare.c"),
                (DRAW, "equipment_description_draw.c"),
            )
        )
    ]
    machines = [
        DescriptionMachine(*original),
        DescriptionMachine(*rebuilt),
        DescriptionMachine(*original, replacements),
    ]
    rng = random.Random(0x1B24)
    glyphs = (
        bytes(30),
        b"\xff" * 30,
        b"\x80\x01" * 15,
        b"\x55\xaa" * 15,
        bytes(rng.randrange(256) for _ in range(30)),
    )
    texts = (
        b"\0\0\0\0",
        b"ascii\0",
        b"\x81\x40\0\0",
        b"\x01\x40\x81\x41\0",
        b"\x81\x40\x01\x41\0",
        b"\x81\x40\x81\x41\0",
        b"\x81\x99\x81\x41\x81\x42\0",
        b"\x81\x40" * 17 + b"\0",
    )
    count = 0
    for text, glyph, line in itertools.product(
        texts, glyphs, (-32768, -2049, -1, 0, 1, 2, 2048, 32767, 65537)
    ):
        case(machines, initial(text, glyph), line)
        count += 1
    print(
        f"Equipment description: {count} text, glyph and signed-line cases pass",
        flush=True,
    )
    text = b"\x81\x40\x81\x41\x81\x42\0"
    count = 0
    for results in itertools.product((-1, FONT, FONT_B), repeat=3):
        fonts = dict(zip((0x8140, 0x8141, 0x8142), results))
        case(machines, initial(text, glyphs[-1]), 0, fonts)
        count += 1
    changes = (
        {("clear", 0): [(TEXT, b"\0")]},
        {("sync", 0): [(TEXT, b"\0"), (QUAD + 12, b"\xff")]},
        {("sync", 0): [(TEXT, b"\x11\x40\x11\x41\0")]},
        {("font", 0): [(FONT, glyphs[-1])]},
        {("upload", 0): [(TEXT + 2, b"\0")]},
        {("sync", 1): [(TEXT + 2, b"\x81\x99\0")]},
        {("memset", 0): [(QUAD, b"\x5a" * 40)]},
        {("tpage", 0): [(QUAD, b"\x5a" * 40)]},
    )
    for mutation in changes:
        case(machines, initial(text, glyphs[2]), 1, changes=mutation)
    for at in (QUAD, QUAD + 12):
        case(machines, initial(text, glyphs[-1], at), -1, text=at)
    print(
        f"Equipment description: {count} missing/alternate-font cases, {len(changes)} live callbacks and 2 aliases pass",
        flush=True,
    )
    state = initial(text, glyphs[-1])
    submissions = 0
    for line, text in enumerate(
        (texts[5], texts[1], texts[-1], texts[6], texts[2], texts[5])
    ):
        patch(state, TEXT, text)
        events = case(
            machines, state, line, draw=(-32768 + line * 17, 32767 - line * 11)
        )
        submissions += sum(event[0] == "poly" for event in events)
    print(
        f"Equipment description: 6 carried prepare/draw cycles pass with {submissions} textured submissions; complete buffers, call order and returning ABI agree",
        flush=True,
    )


if __name__ == "__main__":
    check()
