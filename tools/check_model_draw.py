#!/usr/bin/env python3
"""Check model/sprite projection wrappers and draw dispatch using finite fixtures.

SDK matrix/projection and handwritten polygon routines are call boundaries here.
The retail work-base accessor and sprite wrapper execute. These checks cover
control flow and state, not GTE projection accuracy, rendered output or play.
"""

from contextlib import contextmanager
import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, Machine, short
from check_graphics import SORT_SPRITE, get, put
from check_models import IDENTITY_MATRIX

POINT = 0x80018030
SPRITE_DRAW = 0x800180F4
MODEL_DRAW = 0x800183C0
PROJECT = 0x80018688
SOFTWARE = 0x800188B8
CLAMPED = 0x80018B34
FACES = 0x80018E6C
GET_LS = 0x80074890
SET_LS = 0x80072F60
ROT_TRANS = 0x80070310
GET_WORK = 0x80073FA0
WORK_BASE = 0x800CEFF0
ORIGIN = 0x8008E4E4
DEPTH_LIMIT = 0x8008EA98
VERTEX_BUFFER = 0x8008E4EC
VERTEX_STORAGE = 0x800C06A8
MODE = 0x8008E4F0
BIAS = 0x8008E4F2
PAGE = 0x8008EA94
PACKETS = 0x800986A8
COLORS = 0x80081544
CURRENT_COLORS = 0x8008EAA8
CURRENT_OT = 0x8008EA9C
MODEL = 0x80110000
HEADER = 0x80112000
SPRITE = 0x80114000
SCREEN = 0x80115000
OT = 0x80116000
INITIAL_COLORS = 0x80117000


def word(machine, address):
    return struct.unpack("<I", get(machine, address, 4))[0]


@contextmanager
def drawing(machine, xy=(137, -211), sdk_depth=1600):
    calls = []

    def hook(cpu, address, size, data):
        if address not in (
            GET_LS,
            SET_LS,
            ROT_TRANS,
            GET_WORK,
            SORT_SPRITE,
            PROJECT,
            CLAMPED,
            SOFTWARE,
            FACES,
        ):
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        result = 0
        if address == GET_LS:
            calls.append(("matrix", args[0]))
            put(machine, args[1], IDENTITY_MATRIX)
        elif address == SET_LS:
            if get(machine, args[0], 32) != IDENTITY_MATRIX:
                raise ValueError("matrix publication differs")
            calls.append(("set_matrix",))
        elif address == ROT_TRANS:
            if (args[0], args[2], args[3]) != (ORIGIN, 0, 0):
                raise ValueError("origin/projection output arguments differ")
            put(machine, args[1], struct.pack("<2h", *xy))
            calls.append(("point",))
            result = sdk_depth & 0xFFFFFFFF
        elif address == GET_WORK:
            calls.append(("work_base",))
            return  # Execute the real accessor.
        elif address == SORT_SPRITE:
            calls.append(("sprite", get(machine, args[0], 36), args[1], args[2]))
        elif address == FACES:
            calls.append(
                (
                    "faces",
                    args[0],
                    word(machine, CURRENT_COLORS),
                    struct.unpack("<h", get(machine, BIAS, 2))[0],
                    word(machine, VERTEX_BUFFER),
                )
            )
        else:
            if address == SOFTWARE and get(machine, args[1], 32) != IDENTITY_MATRIX:
                raise ValueError("software projection matrix differs")
            calls.append((address, args[0]))
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    handle = machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook)
    try:
        yield calls
    finally:
        machine.cpu.hook_del(handle)


def point_calls(coordinate):
    return [("matrix", coordinate), ("set_matrix",), ("point",)]


def check_points(machines):
    cases = [
        ((x, y), 1600, 400)
        for x, y in (
            (0, 0),
            (-320, -240),
            (320, 240),
            (-321, 0),
            (321, 0),
            (0, -241),
            (0, 241),
            (-32768, 32767),
        )
    ]
    cases += [
        ((137, -211), raw, limit)
        for raw, limit in (
            (0, 400),
            (3, 400),
            (4, 400),
            (7, 400),
            (1599, 400),
            (1603, 400),
            (1604, 400),
            (1600, 0),
            (1600, -1),
            (-4, 400),
            (-8, 400),
        )
    ]
    coordinate = bytes((i * 37 + 11) & 255 for i in range(80))
    for xy, raw, limit in cases:
        depth = raw >> 2
        accepted = (
            depth != 0 and depth <= limit and abs(xy[0]) <= 320 and abs(xy[1]) <= 240
        )
        for output in (0, SCREEN):
            for machine in machines:
                put(machine, MODEL, coordinate)
                put(machine, SCREEN - 8, b"\x69" * 8 + b"\xa5" * 4 + b"\x96" * 8)
                put(machine, DEPTH_LIMIT, struct.pack("<i", limit))
                with drawing(machine, xy, raw) as calls:
                    result = machine.call(POINT, MODEL, output)
                expected = (
                    struct.pack("<2h", *xy) if accepted and output else b"\xa5" * 4
                )
                if (
                    result != (depth if accepted else -1)
                    or calls != point_calls(MODEL)
                    or get(machine, SCREEN - 8, 20)
                    != b"\x69" * 8 + expected + b"\x96" * 8
                    or get(machine, MODEL, 80) != coordinate
                ):
                    raise ValueError(
                        f"point gate/output differs: {xy}, {raw}, {limit}, {output:#x}"
                    )
    return len(cases) * 2


def check_sprites(machines):
    cases = [
        ((137, -211), depth)
        for depth in (
            -2,
            -1,
            0,
            1,
            2,
            3,
            4,
            5,
            8,
            9,
            10,
            74,
            75,
            76,
            299,
            300,
            4095,
            32768,
            65537,
        )
    ] + [((321, 0), 400), ((0, -241), 400)]
    for xy, depth in cases:
        for machine in machines:
            before = bytes((i * 17 + 31) & 255 for i in range(36))
            put(machine, SPRITE - 8, b"\x69" * 8 + before + b"\x96" * 8)
            put(machine, DEPTH_LIMIT, struct.pack("<i", 100000))
            put(machine, CURRENT_OT, struct.pack("<I", OT))
            expected = bytearray(before)
            expected_calls = point_calls(MODEL)
            projected = depth != 0 and abs(xy[0]) <= 320 and abs(xy[1]) <= 240
            if projected:
                struct.pack_into("<2h", expected, 4, *xy)
            drawn = projected and depth > 0
            if drawn:
                scale = short(0x12C000 // (depth * 4))
                struct.pack_into("<2h", expected, 28, scale, scale)
                if depth >= 300 or scale > 4096:
                    expected_calls.append(
                        ("sprite", bytes(expected), OT, depth & 65535)
                    )
            with drawing(machine, xy, depth * 4) as calls:
                result = machine.call(SPRITE_DRAW, MODEL, SPRITE)
            if (
                result != (depth if drawn else -1)
                or calls != expected_calls
                or get(machine, SPRITE - 8, 52) != b"\x69" * 8 + expected + b"\x96" * 8
            ):
                raise ValueError(
                    f"projected sprite scale/gate/fields differ: {xy}, {depth}"
                )
    return len(cases)


def packet_limit(faces):
    half = abs(faces) // 2 * (-1 if faces < 0 else 1)
    return (0x14000 - half * 52) & 0xFFFFFFFF


def check_models(machines):
    cases = [
        dict(mode=mode | flags) for flags in (0, 0x4000, 0x8000) for mode in range(16)
    ]
    cases += [
        dict(mode=mode, vertices=vertices, parts=parts)
        for mode in (0, 3, 5)
        for vertices, parts in ((125, 0), (126, 1), (-1, -1), (32767, 3))
    ]
    cases += [dict(mode=mode, depth=0) for mode in (0, 1, 6, 0x8000, 0x8006, 5, 7)]
    cases += [
        dict(
            mode=1,
            faces=faces,
            page=page,
            used=(packet_limit(faces) + delta) & 0xFFFFFFFF,
        )
        for faces in (-32768, -5, -1, 0, 1, 2, 32767)
        for page in (-1, 0, 1)
        for delta in (-1, 0, 1)
    ]
    cases += [dict(mode=6, used=0xFFFFFFFF), dict(mode=0x8006, used=0xFFFFFFFF)]
    for case in cases:
        mode = case["mode"]
        vertices, parts = case.get("vertices", 125), case.get("parts", 3)
        faces, page, used = (
            case.get("faces", 11),
            case.get("page", 1),
            case.get("used", 1024),
        )
        depth = case.get("depth", 400)
        for machine in machines:
            header = bytearray((i * 13 + 19) & 255 for i in range(16 + 3 * 16))
            struct.pack_into("<3h", header, 6, parts, vertices, faces)
            model = bytearray((i * 17 + 31) & 255 for i in range(0x5C + 3 * 88))
            struct.pack_into("<I", model, 0, HEADER)
            put(machine, HEADER - 8, b"\x69" * 8 + header + b"\x96" * 8)
            put(machine, MODEL - 8, b"\x69" * 8 + model + b"\x96" * 8)
            put(machine, MODE, struct.pack("<Hh", mode, 9))
            put(machine, PAGE, struct.pack("<h", page))
            put(machine, DEPTH_LIMIT, struct.pack("<i", 400))
            put(machine, CURRENT_COLORS, struct.pack("<I", INITIAL_COLORS))
            put(
                machine,
                WORK_BASE,
                struct.pack("<I", (PACKETS + page * 0x14000 + used) & 0xFFFFFFFF),
            )
            put(machine, VERTEX_BUFFER, struct.pack("<I", 0))
            buffer = 0x1F800000 if vertices < 126 else VERTEX_STORAGE
            calls_expected, result, colors, bias = [], 1, INITIAL_COLORS, 9
            selected = mode & 15
            if selected in (0, 1, 6):
                if not mode & 0x8000:
                    calls_expected += point_calls(MODEL + 0x5C)
                    result = depth if depth else -1
                    if result >= 0:
                        calls_expected.append(("work_base",))
                        if used >= packet_limit(faces):
                            result = -1
                if result >= 0:
                    for index in range(parts):
                        calls_expected += [
                            ("matrix", MODEL + 0x5C + index * 88),
                            ("set_matrix",),
                            (PROJECT, HEADER + 16 + index * 16),
                        ]
                    colors = COLORS
            elif selected in (2, 3, 4, 5):
                colors = COLORS + 1024
                calls_expected.append(("matrix", MODEL + 0x5C))
                if mode == 5:
                    calls_expected.append((SOFTWARE, HEADER + 16))
                    bias, result = -1, 0
                else:
                    calls_expected += [
                        ("set_matrix",),
                        (PROJECT if mode == 4 else CLAMPED, HEADER + 16),
                    ]
            if result >= 0:
                calls_expected.append(("faces", HEADER, colors, bias, buffer))
            with drawing(machine, sdk_depth=depth * 4) as calls:
                actual = machine.call(MODEL_DRAW, MODEL)
            if actual != result or calls != calls_expected:
                raise ValueError(
                    f"model dispatch/sequence differs: {case}: {actual}, {calls}, expected {result}, {calls_expected}"
                )
            if (
                word(machine, VERTEX_BUFFER) != buffer
                or word(machine, CURRENT_COLORS) != colors
                or get(machine, MODE, 4)
                != struct.pack("<Hh", mode, 0 if mode == 5 else 9)
                or get(machine, HEADER - 8, len(header) + 16)
                != b"\x69" * 8 + header + b"\x96" * 8
                or get(machine, MODEL - 8, len(model) + 16)
                != b"\x69" * 8 + model + b"\x96" * 8
            ):
                raise ValueError(f"model dispatch state/guards differ: {case}")
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before model draw checks")
    machines = [Machine(original), Machine(rebuilt)]
    points = check_points(machines)
    sprites = check_sprites(machines)
    models = check_models(machines)
    print(
        f"Model drawing: {points} projection, {sprites} sprite and {models} dispatch cases pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    main()
