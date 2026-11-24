#!/usr/bin/env python3
"""Check model allocation/coordinates and vertex-color state with synthetic data.

The real allocator, memset, coordinate initialization and SDK rotation routines
execute. A third fixture independently links the color effect and color-loading draft.
No drawing, hardware timing or ordinary-play validation is claimed.
"""

import hashlib
import json
import struct

from build import compile_fixture
from check_geometry import ROOT, Machine, short
from check_memory import BASE, MAIN_SYMBOLS as MEMORY_SYMBOLS, expect_layout, initialize
from check_motion import get, put

COLORS = 0x80081544
BACKUP = 0x800C26A8
CURRENT = 0x8008EAA8
MODE = 0x8008E4E0
SET_COLORS = 0x80017E38
SET_EFFECT = 0x80017D34
INIT_PART = 0x80017F6C
UPDATE = 0x80017FD0
UPDATE_ZYX = 0x80018000
CREATE = 0x800181A4
FREE = 0x800185FC
IDENTITY = 0x800CEF18
HEADER = 0x80110000
PART = 0x80160000
PARENT = 0x80161000
RGB = 0x80170000
DRAFT = 0x801A0000
EFFECT_SOURCE = DRAFT + 0x1000
IDENTITY_MATRIX = struct.pack("<9h2x3i", 4096, 0, 0, 0, 4096, 0, 0, 0, 4096, 0, 0, 0)
GRAY_BANK = b"".join(struct.pack("<I", value * 0x10101) for value in range(256))


MAIN_SYMBOLS = {
    **MEMORY_SYMBOLS,
    "ModelColorTables": COLORS,
    "SavedModelColorTables": BACKUP,
    "CurrentModelColors": CURRENT,
    "ModelColorEffect": MODE,
    "SetModelColors": SET_COLORS,
    "SetModelColorEffect": SET_EFFECT,
    "InitModelPart": INIT_PART,
    "UpdateModelPart": UPDATE,
    "UpdateModelPartZYX": UPDATE_ZYX,
    "CreateModelInstance": CREATE,
    "FreeModelInstance": FREE,
    "SDKIdentityMatrix": IDENTITY,
    "MemoryBase": BASE,
    "RotMatrixYXZ": 0x80070490,
    "RotMatrixZYX": 0x80070720,
}


def set_colors(machine, first=0x12345678, symbols=MAIN_SYMBOLS):
    colors = bytearray(struct.pack("<I", first))
    colors += b"".join(
        struct.pack("<I", (index * 0x10107 + 0x71000000) & 0xFFFFFFFF)
        for index in range(1, 512)
    )
    backup = bytes((index * 13 + 7) & 255 for index in range(2048))
    put(machine, symbols["ModelColorTables"], colors)
    put(machine, symbols["SavedModelColorTables"], backup)
    put(machine, symbols["CurrentModelColors"], struct.pack("<I", 0))
    put(machine, symbols["ModelColorEffect"], struct.pack("<i", 0))
    return colors, backup


def check_colors(machines, symbols=MAIN_SYMBOLS, blue_transform=None):
    checked = 0
    for machine in machines:
        colors, _ = set_colors(machine, symbols=symbols)
        for bank, pattern in ((0, None), (1, 1), (0, 2), (1, None)):
            if pattern is None:
                expected_bank = GRAY_BANK
                source = 0
            else:
                raw = bytes((index * (17 + pattern) + 31) & 255 for index in range(768))
                put(machine, RGB - 8, b"\x69" * 8 + raw + b"\x96" * 8)
                expected_bank = b"".join(
                    raw[i : i + 3] + b"\0" for i in range(0, len(raw), 3)
                )
                source = RGB
            colors[bank * 1024 : (bank + 1) * 1024] = expected_bank
            result = machine.call(symbols["SetModelColors"], bank, source) & 0xFFFFFFFF
            if result != symbols["ModelColorTables"] + bank * 1024 or get(
                machine, symbols["CurrentModelColors"], 4
            ) != struct.pack("<I", result):
                raise ValueError("color-bank selection/result differs")
            if (
                get(machine, symbols["ModelColorTables"], 2048) != colors
                or get(machine, symbols["SavedModelColorTables"], 2048) != colors
            ):
                raise ValueError("color conversion/whole-table backup differs")
            if source and get(machine, RGB - 8, 784) != b"\x69" * 8 + raw + b"\x96" * 8:
                raise ValueError("color input/guards changed")
        colors, backup = set_colors(machine, symbols=symbols)
        mode = 0
        for requested in (0, 1, 1, 2, 0, 0, -1, -1, 0):
            if mode != requested:
                if requested:
                    backup = bytes(colors)
                    transformed = bytearray()
                    for (value,) in struct.iter_unpack("<I", colors[:1024]):
                        blue = (
                            blue_transform(value)
                            if blue_transform
                            else min((value & 0xFF0000) + 0x200000, 0xF70000)
                        )
                        transformed += struct.pack("<I", (value & 0xFFFF) | blue)
                    colors = transformed * 2
                else:
                    colors = bytearray(backup)
                mode = requested
            machine.call(symbols["SetModelColorEffect"], requested)
            if (
                get(machine, symbols["ModelColorTables"], 2048) != colors
                or get(machine, symbols["SavedModelColorTables"], 2048) != backup
            ):
                raise ValueError(f"color effect/save/restore differs: mode {requested}")
            if get(machine, symbols["ModelColorEffect"], 4) != struct.pack("<i", mode):
                raise ValueError("color effect state differs")
        checked = 13
    return checked


def check_color_effect_lifetime(machines, symbols=MAIN_SYMBOLS, *, wrap_blue=False):
    """Carry all blue values through mode changes, saturation/wrap and restores."""
    current = bytes(
        channel
        for bank in range(2)
        for index in range(256)
        for channel in (
            (index * 17 + 3 + bank * 73) & 255,
            (index * 31 + 7 + bank * 11) & 255,
            (index + bank * 37) & 255,
            (index * 19 + 0x80 + bank * 23) & 255,
        )
    )
    backup = bytes((index * 13 + 0x96) & 255 for index in range(2048))
    modes = (
        0,
        1,
        1,
        2,
        0,
        0,
        -1,
        -1,
        0,
        -2147483648,
        -2147483648,
        2147483647,
        0,
        7,
        8,
        9,
        10,
        11,
        12,
        13,
        14,
        15,
        16,
        0,
    )
    previous = 0
    current_pointer = struct.pack("<I", symbols["ModelColorTables"] + 0x4FC)
    guards = b"\x69" * 8, b"\x96" * 8
    for machine in machines:
        for name, payload in (
            ("ModelColorTables", current),
            ("SavedModelColorTables", backup),
            ("ModelColorEffect", struct.pack("<i", previous)),
        ):
            put(machine, symbols[name] - 8, guards[0] + payload + guards[1])
        put(machine, symbols["CurrentModelColors"], current_pointer)
    for mode in modes:
        if mode != previous:
            if mode:
                backup = current
                transformed = bytearray(current[:1024])
                for offset in range(0, 1024, 4):
                    blue = transformed[offset + 2] + 32
                    if wrap_blue:
                        blue %= 256
                        if blue == 0:
                            blue = 255
                    else:
                        blue = min(blue, 247)
                    transformed[offset + 2] = blue
                    transformed[offset + 3] = 0
                current = bytes(transformed) * 2
            else:
                current = backup
            previous = mode
        for machine in machines:
            machine.call(symbols["SetModelColorEffect"], mode)
            for name, payload in (
                ("ModelColorTables", current),
                ("SavedModelColorTables", backup),
                ("ModelColorEffect", struct.pack("<i", previous)),
            ):
                assert get(machine, symbols[name] - 8, len(payload) + 16) == (
                    guards[0] + payload + guards[1]
                ), (name, mode, wrap_blue)
            assert get(machine, symbols["CurrentModelColors"], 4) == current_pointer
    return len(modes)


def check_coordinates(machines, symbols=MAIN_SYMBOLS):
    checked = 0
    for parent in (0, 1, PARENT):
        for allocated in (False, True):
            for machine in machines:
                initialize(machine, [(256, False)], symbols=symbols)
                put(machine, symbols["SDKIdentityMatrix"], IDENTITY_MATRIX)
                put(machine, PARENT, b"\x96" * 88)
                before = bytes((index * 19 + 7) & 255 for index in range(88))
                if not allocated:
                    put(machine, PART - 8, b"\x69" * 8 + before + b"\x96" * 8)
                result = (
                    machine.call(
                        symbols["InitModelPart"], parent, 0 if allocated else PART
                    )
                    & 0xFFFFFFFF
                )
                if result != (symbols["MemoryBase"] + 8 if allocated else PART):
                    raise ValueError("coordinate allocation/result differs")
                expected = bytearray(88) if allocated else bytearray(before)
                expected[4:36] = IDENTITY_MATRIX
                struct.pack_into("<I", expected, 0, 0)
                struct.pack_into("<I", expected, 72, parent)
                # Obtain SDK's matrix for the supplied rotation independently of the wrapper.
                put(machine, RGB, expected)
                machine.call(symbols["RotMatrixYXZ"], RGB + 80, RGB + 4)
                expected[4:36] = get(machine, RGB + 4, 32)
                if get(machine, result, 88) != expected:
                    raise ValueError("coordinate initialization/retained fields differ")
                if parent == PARENT:
                    expected_parent = bytearray(b"\x96" * 88)
                    struct.pack_into("<I", expected_parent, 76, result)
                    if get(machine, PARENT, 88) != expected_parent:
                        raise ValueError("parent child-link update differs")
                if allocated:
                    expect_layout(machine, [(22, True), (232, False)], symbols)
                elif (
                    get(machine, PART - 8, 8) != b"\x69" * 8
                    or get(machine, PART + 88, 8) != b"\x96" * 8
                ):
                    raise ValueError("coordinate guards changed")
            checked += 1
    for entry, sdk in (
        (symbols["UpdateModelPart"], symbols["RotMatrixYXZ"]),
        (symbols["UpdateModelPartZYX"], symbols["RotMatrixZYX"]),
    ):
        for angles in (
            (0, 0, 0),
            (1024, 0, 0),
            (0, 1024, 0),
            (0, 0, 1024),
            (2137, -3141, 691),
            (-32768, 32767, -2049),
        ):
            for machine in machines:
                before = bytearray((index * 17 + 31) & 255 for index in range(88))
                struct.pack_into("<3h", before, 80, *angles)
                put(machine, PART, before)
                put(machine, RGB, before)
                machine.call(sdk, RGB + 80, RGB + 4)
                expected = bytearray(get(machine, RGB, 88))
                struct.pack_into("<I", expected, 0, 0)
                machine.call(entry, PART)
                if get(machine, PART, 88) != expected:
                    raise ValueError(
                        f"rotation convention/retained state differs: {entry:#x}, {angles}"
                    )
            checked += 1
    return checked


def check_creation(machines, symbols=MAIN_SYMBOLS):
    checked = 0
    for parents in (
        (-1,),
        (-1, 0, 0),
        (2, -1, 1),
        tuple([-1] + [i // 2 for i in range(1, 20)]),
    ):
        count = len(parents)
        for flag, initialize_colors in (
            (0, False),
            (0, True),
            (-32768, True),
            (1, False),
        ):
            for machine in machines:
                initialize(machine, [(2048, False)], symbols=symbols)
                put(machine, symbols["SDKIdentityMatrix"], IDENTITY_MATRIX)
                colors, backup = set_colors(
                    machine, 0xFF if initialize_colors else 0x12345678, symbols
                )
                size = 0x5C + count * 88
                model_address = symbols["MemoryBase"] + 8
                header = bytearray(16 + count * 16 + 64)
                face_offset = 16 + count * 16
                struct.pack_into(
                    "<IhhHHI",
                    header,
                    0,
                    0x99000000,
                    flag,
                    count,
                    0,
                    0,
                    face_offset + (HEADER if flag else 0),
                )
                positions = []
                for index, parent in enumerate(parents):
                    position = (
                        short(index * 713 - 32768),
                        short(-640 - index * 17),
                        short(32767 - index * 1047),
                    )
                    positions.append(position)
                    struct.pack_into(
                        "<4hII",
                        header,
                        16 + index * 16,
                        *position,
                        parent,
                        0,
                        face_offset + (HEADER if flag else 0),
                    )
                put(machine, HEADER - 8, b"\x69" * 8 + header + b"\x96" * 8)
                expected_header = bytearray(header)
                if not flag:
                    struct.pack_into("<h", expected_header, 4, -32768)
                    struct.pack_into("<I", expected_header, 12, HEADER + face_offset)
                    for index in range(count):
                        struct.pack_into(
                            "<I", expected_header, 28 + index * 16, HEADER + face_offset
                        )
                    if initialize_colors:
                        colors, backup = GRAY_BANK * 2, GRAY_BANK * 2
                expected = bytearray(size)
                struct.pack_into("<I", expected, 0, HEADER)
                for index in range(count + 1):
                    offset = 4 + index * 88
                    expected[offset + 4 : offset + 36] = IDENTITY_MATRIX
                    struct.pack_into("<h", expected, offset + 86, -1)
                    if index:
                        parent = parents[index - 1]
                        parent_offset = 4 if parent == -1 else 0x5C + parent * 88
                        struct.pack_into(
                            "<3i", expected, offset + 24, *positions[index - 1]
                        )
                        struct.pack_into(
                            "<I", expected, offset + 72, model_address + parent_offset
                        )
                        struct.pack_into(
                            "<I", expected, parent_offset + 76, model_address + offset
                        )
                struct.pack_into("<h", expected, 0x5A, positions[0][1])
                result = (
                    machine.call(symbols["CreateModelInstance"], HEADER) & 0xFFFFFFFF
                )
                if result != model_address or get(machine, result, size) != expected:
                    raise ValueError(
                        f"created model/root/parent links differ: {parents}, {flag}"
                    )
                if (
                    get(machine, HEADER - 8, len(header) + 16)
                    != b"\x69" * 8 + expected_header + b"\x96" * 8
                ):
                    raise ValueError("model relocation/guards differ")
                if (
                    get(machine, symbols["ModelColorTables"], 2048) != colors
                    or get(machine, symbols["SavedModelColorTables"], 2048) != backup
                ):
                    raise ValueError("model lazy color initialization differs")
                words = size // 4
                expect_layout(
                    machine, [(words, True), (2048 - words - 2, False)], symbols
                )
                machine.call(symbols["FreeModelInstance"], result)
                expect_layout(machine, [(2048, False)], symbols)
                if get(machine, HEADER, len(header)) != expected_header:
                    raise ValueError("model release changed shared header")
            checked += 1
    return checked


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before model checks")
    machines = [Machine(original), Machine(rebuilt)]
    draft = Machine(rebuilt)
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/model_color_table.c", DRAFT, ["CurrentModelColors"]
    )
    put(draft, DRAFT, code)
    put(
        draft,
        SET_COLORS,
        struct.pack("<II", 0x08000000 | ((DRAFT >> 2) & 0x3FFFFFF), 0),
    )
    effect = compile_fixture(
        ROOT / "src/game.exe/model_color_effect.c", EFFECT_SOURCE, ["ModelColorEffect"]
    )
    put(draft, EFFECT_SOURCE, effect)
    put(
        draft,
        SET_EFFECT,
        struct.pack("<II", 0x08000000 | ((EFFECT_SOURCE >> 2) & 0x3FFFFFF), 0),
    )
    machines.append(draft)
    colors = check_colors(machines)
    lifetime = check_color_effect_lifetime(machines)
    coordinates = check_coordinates(machines)
    models = check_creation(machines)
    print(
        f"Models: {colors} color transitions, {lifetime} carried color-effect calls, {coordinates} coordinate cases and {models} creation/release cases pass original/rebuilt/independent color C and loading draft"
    )


if __name__ == "__main__":
    main()
