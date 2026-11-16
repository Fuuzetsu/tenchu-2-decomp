#!/usr/bin/env python3
"""Check story caption packing, glyph uploads and GPU packets with owned state.

Reuses the story instruction/ABI fixture and packet expectations. Font lookup,
GPU sync and transfer are supplied; work-buffer publication executes directly.
These bounded cases do not establish rendered text or ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_gpu_packets import link
from check_graphics import get, put
from check_map_models import owned
from check_model_draw import CURRENT_OT, GET_WORK, WORK_BASE
from check_motion import divide
from check_sprite_spawns import half
from check_story_faces import number
from check_story_motion import CODE, StoryMotionMachine
from check_water_effects import peek

PREPARE, PACK, DRAW = 0x800D6908, 0x800D6984, 0x800D6A00
FIND, UPLOAD_GLYPH, EXPAND, POSITION = 0x800D6C98, 0x800D6CE0, 0x800D6D78, 0x800D6DD8
SYNC, FONT_LOOKUP, UPLOAD, SET_WORK = 0x8006C5BC, 0x8006F570, 0x8006C868, 0x80073F90
WIDTHS, PAGE, REGIONS = 0x800D6F78, 0x800D6F7C, 0x800D6F80
GLYPHS, PIXELS, CURSOR = 0x800D7444, 0x800D7820, 0x800D7994
DATA, OUTPUT, FONT, PACKET, OT, TAGS = (
    0x80160040,
    0x80163040,
    0x80160540,
    0x80170040,
    0x80133000,
    0x80132000,
)
SOURCES = (
    (PREPARE, "story_caption_prepare.c"),
    (PACK, "story_caption_pack.c"),
    (DRAW, "story_caption_draw.c"),
    (FIND, "story_glyph_find.c"),
    (UPLOAD_GLYPH, "story_glyph_upload.c"),
    (EXPAND, "story_glyph_expand.c"),
    (POSITION, "story_glyph_position.c"),
)


class CaptionDivisionTrap(Exception):
    pass


class CaptionMachine(StoryMotionMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image, module, replacements)
        for entry in (SYNC, FONT_LOOKUP, UPLOAD):
            put(self, entry, bytes.fromhex("0800e00300000000"))
        for entry in (*dict(SOURCES), SYNC, FONT_LOOKUP, UPLOAD, GET_WORK, SET_WORK):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        for entry in {POSITION, self.entries.get(POSITION, POSITION)}:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                self.division_trap,
                begin=entry + 0x54,
                end=entry + 0x54,
            )
        self.reset()

    def division_trap(self, cpu, address, size, data):
        if get(self, address, 4) != bytes.fromhex("0d000700"):
            raise ValueError("caption trap boundary is not the retail break 7")
        raise CaptionDivisionTrap()

    def reset(self, changes=None):
        self.events, self.counts, self.changes = [], Counter(), changes or {}

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2)]
        event, result = None, 0
        if address == SYNC:
            event = ("sync", args[0])
        elif address == FONT_LOOKUP:
            event, result = ("font", args[0]), FONT
        elif address == UPLOAD:
            event = ("upload", get(self, args[0], 8), get(self, args[1], 128))
        elif address == GET_WORK:
            event = ("get", struct.unpack("<I", get(self, WORK_BASE, 4))[0])
        elif address == SET_WORK:
            event = ("set", args[0])
        if event:
            self.events.append(event)
            name = event[0]
            index = self.counts[name]
            self.counts[name] += 1
            for at, changed in self.changes.get((name, index), ()):
                put(self, at, changed)
        if address in (SYNC, FONT_LOOKUP, UPLOAD):
            for reg in (
                *range(mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_T7 + 1),
                mips.UC_MIPS_REG_T8,
                mips.UC_MIPS_REG_T9,
                mips.UC_MIPS_REG_V1,
            ):
                cpu.reg_write(reg, 0xBADC0000 + reg)
            cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        elif address in self.entries:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.entries[address])


def initial():
    state = owned(
        (),
        (
            (0x800D6EE4, 0x1760),
            (DATA - 8, 0x810),
            (OUTPUT - 8, 48),
            (PACKET - 8, 0x1010),
            (OT - 8, 48),
            (TAGS - 8, 48),
            (WORK_BASE - 8, 24),
            (CURRENT_OT - 8, 24),
        ),
    )
    half(state, PAGE, 0)
    patch(state, WIDTHS, struct.pack("<2h", -7, 19))
    patch(state, REGIONS, struct.pack("<8h", 320, 256, 128, 16, 384, 272, 128, 16))
    for i, code in enumerate((0x989F, 0xFFFF, 0x9981, 0x989F, 0)):
        half(state, GLYPHS + i * 32, code)
    word(state, WORK_BASE, PACKET)
    word(state, CURRENT_OT, OT)
    word(state, OT + 4, TAGS)
    word(state, CURSOR, DATA)
    return state


def expected_find(state, code):
    slot = 0
    while number(state, GLYPHS + slot * 32, "<H") not in (0, code & 65535):
        slot += 1
    return GLYPHS + slot * 32 + 2


def expected_expand(state, glyph):
    for byte in range(30):
        bits = number(state, glyph + byte, "<B")
        pixels = [
            ((bits >> bit) & 1) | (((bits >> (bit - 1)) & 1) << 4)
            for bit in (7, 5, 3, 1)
        ]
        patch(state, PIXELS + byte * 4, bytes(pixels))
    patch(state, PIXELS + 120, bytes(8))
    return PIXELS


def expected_position(state, x=OUTPUT, y=OUTPUT + 2):
    page = number(state, PAGE, "<h")
    count = number(state, WIDTHS + page * 2, "<h")
    rx, ry, width, _ = struct.unpack("<4h", peek(state, REGIONS + page * 8, 8))
    columns = divide(width, 4)
    row = divide(count, columns)
    column = count - row * columns
    half(state, WIDTHS + page * 2, count + 1)
    half(state, x, rx + column * 4)
    half(state, y, ry + row * 16)
    return number(state, WIDTHS + number(state, PAGE, "<h") * 2, "<h")


class CaptionReference:
    def __init__(self, state, changes):
        self.state, self.changes = state, changes
        self.events, self.counts = [], Counter()

    def event(self, *event):
        self.events.append(event)
        name = event[0]
        index = self.counts[name]
        self.counts[name] += 1
        for at, changed in self.changes.get((name, index), ()):
            patch(self.state, at, changed)

    def upload(self, code):
        state = self.state
        # The rectangle is fixed before synchronization or font acquisition.
        expected_position(state)
        rect = peek(state, OUTPUT, 4) + struct.pack("<2h", 4, 16)
        code &= 65535
        self.event("sync", 0)
        if code <= 0x989E:
            self.event("font", code)
            glyph = FONT
        else:
            glyph = expected_find(state, code)
        expected_expand(state, glyph)
        self.event("upload", rect, peek(state, PIXELS, 128))
        return 0

    def pack(self, text):
        state = self.state
        half(state, PAGE, number(state, PAGE, "<H") ^ 1)
        half(state, WIDTHS + number(state, PAGE, "<h") * 2, 0)
        while number(state, text, "<B") >= 32:
            code = int.from_bytes(peek(state, text, 2), "big")
            text += 2
            self.upload(code)
        return 0

    def prepare(self):
        state = self.state
        self.pack(number(state, CURSOR))
        cursor = number(state, CURSOR)
        while number(state, cursor, "<B") >= 32:
            cursor += 2
        word(state, CURSOR, cursor + 2)

    def draw(self, x, y, color):
        state = self.state
        self.event("get", number(state, WORK_BASE))
        packet = number(state, WORK_BASE)
        page = number(state, PAGE, "<h")
        count = number(state, WIDTHS + page * 2, "<h")
        rx, ry = struct.unpack("<2h", peek(state, REGIONS + page * 8, 4))
        patch(
            state,
            packet + 3,
            bytes(
                (
                    9,
                    (color >> 16) & 255,
                    (color >> 8) & 255,
                    color & 255,
                    0x2C | ((color >> 25) & 2),
                )
            ),
        )
        right, bottom = x + count * 16 - 1, y + 16
        for offset, value in (
            (8, x),
            (10, y),
            (16, right),
            (18, y),
            (24, x),
            (26, bottom),
            (32, right),
            (34, bottom),
        ):
            half(state, packet + offset, value)
        half(state, packet + 14, 0x7810)
        half(
            state,
            packet + 22,
            ((color >> 19) & 96)
            | ((rx & 1023) >> 6)
            | ((ry & 256) >> 4)
            | ((ry & 512) << 2),
        )
        u, v = (rx & 63) * 4, ry & 255
        for offset, uv in (
            (12, (u, v)),
            (20, (u + count * 16 - 1, v)),
            (28, (u, v + 16)),
            (36, (u + count * 16 - 1, v + 16)),
        ):
            patch(state, packet + offset, bytes(value & 255 for value in uv))
        link(state, packet, 0)
        self.event("set", packet + 40)
        word(state, WORK_BASE, packet + 40)
        return 0


def case(machines, state, entry, args=(), changes=None):
    for machine in machines:
        machine.reset(changes)
        for at, data in state.items():
            put(machine, at, bytes(data))
    reference = CaptionReference(state, changes or {})
    if entry == FIND:
        expected = expected_find(state, *args)
    elif entry == EXPAND:
        expected = expected_expand(state, *args)
    elif entry == POSITION:
        expected = expected_position(state, *args)
    else:
        # Temporary coordinates in the scalar reference represent stack locals.
        before = peek(state, OUTPUT, 4)
        expected = {
            PREPARE: reference.prepare,
            PACK: reference.pack,
            UPLOAD_GLYPH: reference.upload,
            DRAW: reference.draw,
        }[entry](*args)
        patch(state, OUTPUT, before)
    for i, machine in enumerate(machines):
        result = machine.checked_call(entry, *args)
        if expected is not None and result & 0xFFFFFFFF != expected & 0xFFFFFFFF:
            raise ValueError(
                f"caption {entry:#x} {args}: machine {i} return {result} != {expected}"
            )
        if machine.events != reference.events:
            raise ValueError(
                f"caption {entry:#x} {args}: machine {i} calls {machine.events} != {reference.events}"
            )
    verify(machines, state)


def check():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        spec = specs[target]
        data = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(data).hexdigest() != spec["sha256"] or result != data:
            raise ValueError(f"run the exact {target} build before caption checks")
        original.append(data)
        rebuilt.append(result)
    replacements = [
        (
            entry,
            CODE + i * 0x1000,
            compile_fixture(
                ROOT
                / ("nonmatching" if entry == DRAW else "src")
                / "game/event.bin"
                / source,
                CODE + i * 0x1000,
                target="game/event.bin",
            ),
        )
        for i, (entry, source) in enumerate(SOURCES)
    ]
    machines = [
        CaptionMachine(*original),
        CaptionMachine(*rebuilt),
        CaptionMachine(*original, replacements),
    ]
    count = 0
    for code, empty in itertools.product(
        (0, 0x20, 0x989F, 0xFFFF, 0x9981, 0x10000, -1), (False, True)
    ):
        state = initial()
        if empty:
            half(state, GLYPHS, 0)
        case(machines, state, FIND, (code,))
        count += 1
    rng = random.Random(EXPAND)
    for pattern in [bytes([i]) * 30 for i in range(256)] + [
        rng.randbytes(30) for _ in range(32)
    ]:
        state = initial()
        patch(state, DATA, pattern)
        case(machines, state, EXPAND, (DATA,))
        count += 1
    for offset in (-30, -1, 0, 1, 32, 120):
        case(machines, initial(), EXPAND, (PIXELS + offset,))
        count += 1
    print(
        f"Story glyph lookup/expansion: {count} cases pass, including first-match/sentinel fallback, all byte patterns, overlap and blank final row",
        flush=True,
    )

    count = 0
    for page, size, width, xy in itertools.product(
        (0, 1),
        (-32768, -33, -1, 0, 1, 15, 16, 32767),
        (-32768, -65, -5, -4, 4, 7, 8, 64, 32767),
        ((-32768, 32767), (-1, 0), (32760, -32760)),
    ):
        state = initial()
        half(state, PAGE, page)
        half(state, WIDTHS + page * 2, size)
        patch(state, REGIONS + page * 8, struct.pack("<4h", *xy, width, -1))
        case(machines, state, POSITION, (OUTPUT, OUTPUT + 2))
        count += 1
    for page, x, y in itertools.product(
        (0, 1), (OUTPUT, WIDTHS, REGIONS), (OUTPUT, WIDTHS + 2, PAGE)
    ):
        state = initial()
        half(state, PAGE, page)
        half(state, WIDTHS + page * 2, 0)
        patch(state, REGIONS + page * 8, struct.pack("<4h", 1, page ^ 1, 64, 16))
        case(machines, state, POSITION, (x, y))
        count += 1
    print(
        f"Story glyph placement: {count} signed/wrapped/aliased cases pass with returning ABI",
        flush=True,
    )

    for width in range(-3, 4):
        state = initial()
        half(state, REGIONS + 4, width)
        for machine in machines:
            machine.reset()
            for at, data in state.items():
                put(machine, at, bytes(data))
            try:
                machine.checked_call(POSITION, OUTPUT, OUTPUT + 2)
            except CaptionDivisionTrap:
                pass
            else:
                raise ValueError("caption zero-column placement bypassed division trap")
        verify(machines, state)
    print(
        "Story glyph placement: seven zero-column widths trap before writing state",
        flush=True,
    )

    count = 0
    for page, size, color, xy in itertools.product(
        (0, 1),
        (-32768, -1, 0, 1, 15, 16, 31, 32767),
        (
            0,
            0x010203,
            0x05202020,
            0x05606060,
            0x03000000,
            0x04000000,
            0x07000000,
            0xFFFFFFFF,
        ),
        ((-32768, 32767), (-160, 90), (32760, -32760)),
    ):
        state = initial()
        half(state, PAGE, page)
        half(state, WIDTHS + page * 2, size)
        patch(state, REGIONS + page * 8, struct.pack("<4h", *xy, 128, 16))
        case(machines, state, DRAW, (*xy, color))
        count += 1
    for tags in (PACKET, PACKET + 4, PACKET + 16):
        state = initial()
        word(state, OT + 4, tags)
        case(machines, state, DRAW, (-19, 90, 0x05606060))
        count += 1
    state = initial()
    case(
        machines,
        state,
        DRAW,
        (3, -10, 0x01234567),
        {
            ("get", 0): [
                (PAGE, struct.pack("<h", 1)),
                (WIDTHS + 2, struct.pack("<h", 28)),
            ]
        },
    )
    count += 1
    print(
        f"Story caption drawing: {count} cases pass with full packets, retained padding, DMA aliases and real work-buffer getter/setter",
        flush=True,
    )

    count = 0
    changes = (
        {},
        {("sync", 0): [(PAGE, struct.pack("<h", 1))]},
        {("font", 0): [(FONT, bytes([0xA5]) * 30)]},
        {
            ("upload", 0): [
                (PAGE, struct.pack("<h", 0)),
                (WIDTHS, struct.pack("<h", 32767)),
            ]
        },
    )
    for code, change in itertools.product(
        (0, 0x8140, 0x989E, 0x989F, 0x9981, 0xFFFF, 0x10000, -1), changes
    ):
        case(machines, initial(), UPLOAD_GLYPH, (code,), change)
        count += 1
    for page, length, terminator, change in itertools.product(
        (0, 1), (0, 1, 16, 17, 33), (0, 10, 31), changes
    ):
        state = initial()
        half(state, PAGE, page)
        text = b"".join(
            struct.pack(
                ">H", (0x2000, 0x8140, 0x989E, 0x989F, 0xFFFF, 0x9981, 0xFFFF)[i % 7]
            )
            for i in range(length)
        )
        patch(state, DATA, text + bytes((terminator, 0xFF, 0, 0)))
        for entry in (PACK, PREPARE):
            copied = {at: bytearray(data) for at, data in state.items()}
            case(machines, copied, entry, (DATA,) if entry == PACK else (), change)
            count += 1
    for page in (0, 1):
        state = initial()
        half(state, PAGE, page)
        patch(state, DATA, b"\x81\x40\x00\x00")
        patch(state, DATA + 0x100, b"\x99\x81\x98\x9f\x1f\xff")
        case(
            machines,
            state,
            PREPARE,
            changes={("upload", 0): [(CURSOR, struct.pack("<I", DATA + 0x100))]},
        )
        count += 1
    print(
        f"Story caption upload/packing: {count} cases pass with two-byte terminators, page switching, font threshold, live callbacks and cached upload rectangles",
        flush=True,
    )

    count = 0
    for page in (0, 1):
        state = initial()
        half(state, PAGE, page)
        lines = (b"\x81\x40\x98\x9f\x99\x81", b"", b"\xff\xff" * 33)
        patch(state, DATA, b"\x00\x00".join(lines) + b"\x00\x00")
        for _ in lines:
            case(machines, state, PREPARE)
            x = short(-number(state, WIDTHS + number(state, PAGE, "<h") * 2, "<h") * 8)
            for dx, y, color in (
                (0, 90, 0x05606060),
                (1, 90, 0x05202020),
                (0, 91, 0x05202020),
            ):
                case(machines, state, DRAW, (short(x + dx), y, color))
            count += 1
    print(
        f"Story captions: {count} carried prepare/three-pass-draw cycles pass retail/rebuilt/independent C; font acquisition and GPU transfer remain supplied",
        flush=True,
    )


if __name__ == "__main__":
    check()
