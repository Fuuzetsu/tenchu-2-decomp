#!/usr/bin/env python3
"""Check model/sprite projection wrappers and draw dispatch using finite fixtures.

SDK matrix/projection and handwritten polygon routines are call boundaries here.
The retail work-base accessor and sprite wrapper execute. These checks cover
control flow and state, not GTE projection accuracy, rendered output or play.
"""

from contextlib import contextmanager
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, Machine, short
from check_geometry import signed
from check_graphics import SORT_SPRITE, get, put
from check_models import IDENTITY_MATRIX
from check_actor_thinking import ThinkingMachine
from check_sprite_effects import divide

POINT = 0x80018030
SPRITE_DRAW = 0x800180F4
MODEL_DRAW = 0x800183C0
PROJECT = 0x80018688
SOFTWARE = 0x800188B8
CLAMPED = 0x80018B34
FACES = 0x80018E6C
GET_LS = 0x80074890
GET_LW = 0x80074550
SET_LS = 0x80072F60
ROT_TRANS_PERS = 0x80070310
ROT_TRANS = 0x800703A0
WORLD_POINT, SCREEN_POINT = 0x8002F05C, 0x8002F0B4
WORLD_RESULT, SCREEN_RESULT = 0x800C3C38, 0x8008EAF8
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
OFFSET = 0x80118000
STORY_SPRITE, SCREEN_OVERLAY, OVERLAY_SPRITE = 0x80046B94, 0x8004311C, 0x800C53E8


MAIN_SYMBOLS = {
    "ProjectModelPoint": POINT,
    "DrawStorySprite": STORY_SPRITE,
    "DrawScreenOverlay": SCREEN_OVERLAY,
    "ScreenOverlaySprite": OVERLAY_SPRITE,
    "DrawProjectedSprite": SPRITE_DRAW,
    "DrawModelInstance": MODEL_DRAW,
    "ProjectModelVertices": PROJECT,
    "ProjectModelVerticesSoftware": SOFTWARE,
    "ProjectModelVerticesClamped": CLAMPED,
    "DrawModelFaces": FACES,
    "GsGetLs": GET_LS,
    "GsGetLw": GET_LW,
    "GsSetLsMatrix": SET_LS,
    "RotTransPers": ROT_TRANS_PERS,
    "RotTrans": ROT_TRANS,
    "GsGetWorkBase": GET_WORK,
    "SDKWorkBase": WORK_BASE,
    "ProjectionOrigin": ORIGIN,
    "ModelDepthLimit": DEPTH_LIMIT,
    "ModelVertexBuffer": VERTEX_BUFFER,
    "ModelVertexStorage": VERTEX_STORAGE,
    "ModelDrawMode": MODE,
    "ModelOrderingBias": BIAS,
    "DrawingPage": PAGE,
    "DrawPackets": PACKETS,
    "ModelColorTables": COLORS,
    "CurrentModelColors": CURRENT_COLORS,
    "CurrentOrderingTable": CURRENT_OT,
    "GsSortSprite": SORT_SPRITE,
}


def word(machine, address):
    return struct.unpack("<I", get(machine, address, 4))[0]


@contextmanager
def drawing(
    machine,
    xy=(137, -211),
    sdk_depth=1600,
    *,
    offset=None,
    input_vector=None,
    world_xyz=(12345, -67890, 100000),
    matrix=IDENTITY_MATRIX,
    on_project=None,
    on_sort=None,
    symbols=MAIN_SYMBOLS,
):
    if offset is None:
        offset = symbols["ProjectionOrigin"]
    calls = []

    def hook(cpu, address, size, data):
        if address not in (
            symbols["GsGetLs"],
            symbols["GsGetLw"],
            symbols["GsSetLsMatrix"],
            symbols["RotTransPers"],
            symbols["RotTrans"],
            symbols["GsGetWorkBase"],
            symbols["GsSortSprite"],
            symbols["ProjectModelVertices"],
            symbols["ProjectModelVerticesClamped"],
            symbols["ProjectModelVerticesSoftware"],
            symbols["DrawModelFaces"],
        ):
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        result = 0
        if address in (symbols["GsGetLs"], symbols["GsGetLw"]):
            calls.append(
                ("matrix" if address == symbols["GsGetLs"] else "world_matrix", args[0])
            )
            put(machine, args[1], matrix)
        elif address == symbols["GsSetLsMatrix"]:
            if get(machine, args[0], 32) != matrix:
                raise ValueError("matrix publication differs")
            calls.append(("set_matrix",))
        elif address in (symbols["RotTrans"], symbols["RotTransPers"]):
            if (args[0], args[2]) != (offset, 0) or (
                address == symbols["RotTransPers"] and args[3] != 0
            ):
                raise ValueError("origin/projection output arguments differ")
            if input_vector is not None and get(machine, args[0], 8) != input_vector:
                raise ValueError("transform input vector changed")
            if address == symbols["RotTrans"]:
                put(machine, args[1], struct.pack("<3i", *world_xyz))
                calls.append(("world_point",))
            else:
                put(machine, args[1], struct.pack("<2h", *xy))
                calls.append(("point",))
                result = sdk_depth & 0xFFFFFFFF
                if on_project:
                    on_project()
        elif address == symbols["GsGetWorkBase"]:
            calls.append(("work_base",))
            return  # Execute the real accessor.
        elif address == symbols["GsSortSprite"]:
            calls.append(("sprite", get(machine, args[0], 36), args[1], args[2]))
            if on_sort:
                on_sort(args[0])
        elif address == symbols["DrawModelFaces"]:
            calls.append(
                (
                    "faces",
                    args[0],
                    word(machine, symbols["CurrentModelColors"]),
                    struct.unpack("<h", get(machine, symbols["ModelOrderingBias"], 2))[
                        0
                    ],
                    word(machine, symbols["ModelVertexBuffer"]),
                )
            )
        else:
            if (
                address == symbols["ProjectModelVerticesSoftware"]
                and get(machine, args[1], 32) != IDENTITY_MATRIX
            ):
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


def check_coordinate_helpers(machines):
    cases = [
        (WORLD_POINT, position, 0)
        for position in (
            (0, 0, 0),
            (123456, -654321, 987654),
            (-2147483648, 2147483647, -1),
        )
    ]
    cases += [
        (SCREEN_POINT, xy, depth)
        for xy, depth in itertools.product(
            ((0, 0), (-32768, 32767), (321, -241)),
            (-2147483648, -5, -4, -1, 0, 3, 4, 65535, 131071, 131072, 2147483647),
        )
    ]
    coordinate = bytes((i * 37 + 11) & 255 for i in range(80))
    matrix = struct.pack(
        "<9h2x3i", -4096, 11, 23, 37, 4096, -41, 53, -67, 4096, 91, -101, 111
    )
    origin = struct.pack("<4h", -21, 35, 67, -91)
    custom = struct.pack("<4h", 32767, -32768, -4097, 12345)
    saved = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]
    for entry, values, depth in cases:
        target = WORLD_RESULT if entry == WORLD_POINT else SCREEN_RESULT
        for offset in (0, OFFSET, target):
            for machine in machines:
                put(machine, MODEL - 8, b"\x69" * 8 + coordinate + b"\x96" * 8)
                put(machine, OFFSET - 8, b"\x69" * 8 + custom + b"\x96" * 8)
                put(machine, ORIGIN, origin)
                before = {
                    WORLD_RESULT: bytes(range(16)),
                    SCREEN_RESULT: bytes(range(8)),
                }
                for address, data in before.items():
                    put(machine, address - 8, b"\x69" * 8 + data + b"\x96" * 8)
                source = offset or ORIGIN
                for index, register in enumerate(saved):
                    machine.cpu.reg_write(register, 0x13570000 + index)
                with drawing(
                    machine,
                    xy=values if entry == SCREEN_POINT else (0, 0),
                    sdk_depth=depth,
                    offset=source,
                    input_vector=get(machine, source, 8),
                    world_xyz=values if entry == WORLD_POINT else (0, 0, 0),
                    matrix=matrix,
                ) as calls:
                    result = machine.call(entry, MODEL, offset) & 0xFFFFFFFF
                expected = (
                    struct.pack("<3i", *values) + before[target][12:]
                    if entry == WORLD_POINT
                    else struct.pack("<3h", *values, short(depth >> 2))
                    + before[target][6:]
                )
                expected_calls = [
                    ("world_matrix" if entry == WORLD_POINT else "matrix", MODEL),
                    ("set_matrix",),
                    ("world_point" if entry == WORLD_POINT else "point",),
                ]
                if result != target or calls != expected_calls:
                    raise ValueError(
                        "world/screen helper result pointer or SDK sequence differs"
                    )
                for address, data in before.items():
                    if (
                        get(machine, address - 8, len(data) + 16)
                        != b"\x69" * 8
                        + (expected if address == target else data)
                        + b"\x96" * 8
                    ):
                        raise ValueError(
                            f"world/screen helper output, pad or guards differ: {entry:#x}, {values}, {depth}"
                        )
                if (
                    get(machine, MODEL - 8, 96)
                    != b"\x69" * 8 + coordinate + b"\x96" * 8
                    or get(machine, OFFSET - 8, 24)
                    != b"\x69" * 8 + custom + b"\x96" * 8
                    or get(machine, ORIGIN, 8) != origin
                ):
                    raise ValueError("world/screen helper changed its input data")
                if (
                    machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
                    or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != 0x8008E464
                    or any(
                        machine.cpu.reg_read(register) != 0x13570000 + index
                        for index, register in enumerate(saved)
                    )
                ):
                    raise ValueError("world/screen helper changed preserved registers")
    return len(cases) * 3


def check_points(machines, symbols=MAIN_SYMBOLS):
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
                put(machine, symbols["ModelDepthLimit"], struct.pack("<i", limit))
                with drawing(machine, xy, raw, symbols=symbols) as calls:
                    result = machine.call(symbols["ProjectModelPoint"], MODEL, output)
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


def check_sprites(machines, symbols=MAIN_SYMBOLS):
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
            put(machine, symbols["ModelDepthLimit"], struct.pack("<i", 100000))
            put(machine, symbols["CurrentOrderingTable"], struct.pack("<I", OT))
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
            with drawing(machine, xy, depth * 4, symbols=symbols) as calls:
                result = machine.call(symbols["DrawProjectedSprite"], MODEL, SPRITE)
            if (
                result != (depth if drawn else -1)
                or calls != expected_calls
                or get(machine, SPRITE - 8, 52) != b"\x69" * 8 + expected + b"\x96" * 8
            ):
                raise ValueError(
                    f"projected sprite scale/gate/fields differ: {xy}, {depth}"
                )
    return len(cases)


def check_effect_sprites(machines, symbols=MAIN_SYMBOLS):
    cases = [
        ((137, -211), raw, limit)
        for raw, limit in (
            (-8, 400),
            (-4, 400),
            (0, 400),
            (3, 400),
            (4, 400),
            (7, 400),
            (2799, 400),
            (2800, 400),
            (2803, 400),
            (2804, 400),
            (131072, 32768),
            (2147483647, 2147483347),
            (4, 2147483647),
            (4, -2147483648),
        )
    ] + [
        ((x, y), 1600, 400) for x, y in ((-320, -240), (320, 240), (321, 0), (0, -241))
    ]
    checked = 0
    position = struct.pack("<4i", 2147483647, -2147483648, -1234567, 73)
    local_part = 0x801FEF98
    for (xy, raw, limit), scales, mutation in itertools.product(
        cases, ((4096, 4096), (32767, -32768), (-1, 0), (219, -511)), (0, 17)
    ):
        for machine in machines:
            sprite = bytearray((i * 17 + 31) & 255 for i in range(36))
            struct.pack_into("<2h", sprite, 28, *scales)
            put(machine, MODEL - 8, b"\x69" * 8 + position + b"\x96" * 8)
            put(machine, SPRITE - 8, b"\x69" * 8 + bytes(sprite) + b"\x96" * 8)
            put(machine, symbols["ModelDepthLimit"], struct.pack("<i", limit))
            put(machine, symbols["CurrentOrderingTable"], struct.pack("<I", OT))
            part_calls = []

            def inspect(cpu, address, size, data):
                coordinate = cpu.reg_read(mips.UC_MIPS_REG_A0)
                part_calls.append(
                    (
                        coordinate,
                        get(machine, coordinate, 88),
                        word(machine, symbols["ModelDepthLimit"]),
                    )
                )

            def project_mutation():
                put(
                    machine,
                    symbols["ModelDepthLimit"],
                    struct.pack("<i", signed(limit + 300 + mutation)),
                )

            def sprite_mutation(address):
                if mutation:
                    put(machine, address + 20, b"\x5b")
                    put(machine, address + 28, bytes.fromhex("efbefeca"))

            entry = getattr(machine, "redirects", {}).get(
                symbols["ProjectModelPoint"], symbols["ProjectModelPoint"]
            )
            handle = machine.cpu.hook_add(
                unicorn.UC_HOOK_CODE, inspect, begin=entry, end=entry
            )
            try:
                with drawing(
                    machine,
                    xy,
                    raw,
                    on_project=project_mutation,
                    on_sort=sprite_mutation,
                    symbols=symbols,
                ) as calls:
                    machine.checked_call(symbols["DrawStorySprite"], MODEL, SPRITE)
            finally:
                machine.cpu.hook_del(handle)
            coordinate = bytearray(88)
            coordinate[4:36] = IDENTITY_MATRIX
            coordinate[24:36] = position[:12]
            if part_calls != [
                (local_part, bytes(coordinate), (limit + 300) & 0xFFFFFFFF)
            ]:
                raise ValueError(
                    "story sprite coordinate or expanded depth limit differs"
                )
            depth = raw >> 2
            projected = (
                depth != 0
                and depth <= signed(limit + 300 + mutation)
                and abs(xy[0]) <= 320
                and abs(xy[1]) <= 240
            )
            if projected:
                struct.pack_into("<2h", sprite, 4, *xy)
            expected_calls = point_calls(local_part)
            if projected and depth > 0:
                drawn = bytearray(sprite)
                struct.pack_into(
                    "<2h",
                    drawn,
                    28,
                    *(
                        short(divide(signed((scale * 75) << 10), signed(depth * 4)))
                        for scale in scales
                    ),
                )
                expected_calls.append(("sprite", bytes(drawn), OT, depth & 65535))
                if mutation:
                    sprite[20] = 91
            if (
                calls != expected_calls
                or word(machine, symbols["ModelDepthLimit"])
                != (limit + mutation) & 0xFFFFFFFF
                or get(machine, SPRITE - 8, 52) != b"\x69" * 8 + sprite + b"\x96" * 8
                or get(machine, MODEL - 8, 32) != b"\x69" * 8 + position + b"\x96" * 8
            ):
                raise ValueError(
                    f"story sprite fields/scale restoration differ: {xy}, {raw}, {limit}, {scales}, {mutation}"
                )
        checked += 1
    for scale, color in itertools.product(
        (-32768, -1, 0, 4096, 32767, 65537), (0, 0x12345678, 0xFFFFFFFF)
    ):
        for machine in machines:
            sprite = bytearray((i * 23 + 11) & 255 for i in range(36))
            put(
                machine,
                symbols["ScreenOverlaySprite"] - 8,
                b"\x69" * 8 + bytes(sprite) + b"\x96" * 8,
            )
            put(machine, symbols["CurrentOrderingTable"], struct.pack("<I", OT))
            struct.pack_into("<I", sprite, 20, color)
            struct.pack_into("<2h", sprite, 28, short(scale), short(scale))
            with drawing(machine, symbols=symbols) as calls:
                machine.checked_call(symbols["DrawScreenOverlay"], scale, color)
            if (
                calls != [("sprite", bytes(sprite), OT, 1)]
                or get(machine, symbols["ScreenOverlaySprite"] - 8, 52)
                != b"\x69" * 8 + sprite + b"\x96" * 8
            ):
                raise ValueError("screen overlay color/pad/scales or priority differs")
        checked += 1
    return checked


def packet_limit(faces):
    half = abs(faces) // 2 * (-1 if faces < 0 else 1)
    return (0x14000 - half * 52) & 0xFFFFFFFF


def check_models(machines, symbols=MAIN_SYMBOLS):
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
            put(machine, symbols["ModelDrawMode"], struct.pack("<Hh", mode, 9))
            put(machine, symbols["DrawingPage"], struct.pack("<h", page))
            put(machine, symbols["ModelDepthLimit"], struct.pack("<i", 400))
            put(
                machine,
                symbols["CurrentModelColors"],
                struct.pack("<I", INITIAL_COLORS),
            )
            put(
                machine,
                symbols["SDKWorkBase"],
                struct.pack(
                    "<I", (symbols["DrawPackets"] + page * 0x14000 + used) & 0xFFFFFFFF
                ),
            )
            put(machine, symbols["ModelVertexBuffer"], struct.pack("<I", 0))
            buffer = 0x1F800000 if vertices < 126 else symbols["ModelVertexStorage"]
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
                            (symbols["ProjectModelVertices"], HEADER + 16 + index * 16),
                        ]
                    colors = symbols["ModelColorTables"]
            elif selected in (2, 3, 4, 5):
                colors = symbols["ModelColorTables"] + 1024
                calls_expected.append(("matrix", MODEL + 0x5C))
                if mode == 5:
                    calls_expected.append(
                        (symbols["ProjectModelVerticesSoftware"], HEADER + 16)
                    )
                    bias, result = -1, 0
                else:
                    calls_expected += [
                        ("set_matrix",),
                        (
                            symbols["ProjectModelVertices"]
                            if mode == 4
                            else symbols["ProjectModelVerticesClamped"],
                            HEADER + 16,
                        ),
                    ]
            if result >= 0:
                calls_expected.append(("faces", HEADER, colors, bias, buffer))
            with drawing(machine, sdk_depth=depth * 4, symbols=symbols) as calls:
                actual = machine.call(symbols["DrawModelInstance"], MODEL)
            if actual != result or calls != calls_expected:
                raise ValueError(
                    f"model dispatch/sequence differs: {case}: {actual}, {calls}, expected {result}, {calls_expected}"
                )
            if (
                word(machine, symbols["ModelVertexBuffer"]) != buffer
                or word(machine, symbols["CurrentModelColors"]) != colors
                or get(machine, symbols["ModelDrawMode"], 4)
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
    coordinates = check_coordinate_helpers(machines)
    points = check_points(machines)
    sprites = check_sprites(machines)
    models = check_models(machines)
    effects = check_effect_sprites(
        [ThinkingMachine(original), ThinkingMachine(rebuilt)]
    )
    print(
        f"Model drawing: {coordinates} world/screen coordinate, {points} projection, {sprites} sprite, {models} dispatch and {effects} story/overlay sprite cases pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    main()
