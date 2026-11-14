#!/usr/bin/env python3
"""Check actor construction and bone dimensions with synthetic shared resources.

Allocation, model/coordinate setup, motion selection, thinking assignment and
collision registration execute normally. Only weapon file transport and the
terminal equip operation are supplied. No ordinary-play result is claimed.
"""

import hashlib
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, Machine, short, signed
from check_graphics import get, put
from check_memory import BASE, chain, initialize
from check_models import IDENTITY, IDENTITY_MATRIX, set_colors

CREATE = 0x8001B5AC
DIMENSIONS = 0x8002F11C
RESULT = 0x8008EB00
ORIGIN = 0x8008E4E4
DEFINITIONS = 0x800D74E4
WEAPONS = 0x80081E5C
COUNT = 0x8008E7D6
LIMIT = 0x8008E7D4
ACTORS = 0x800C2F58
COLLISIONS = 0x800C3038
COLLISION_COUNT = 0x8008E816
CAST = 0x800D82AC
HEADER = 0x80110000
REGISTRY = 0x80110800
CLIPS = (0x80110A00, 0x80110A80)
WEAPON_HEADER = 0x80110B00
LIBRARY = 0x80110C00
KEYS = 0x80110D00
NAME = 0x80110F00
POSITION = 0x80112000
MODEL = 0x80113000
HEAP_BYTES = 0x8000


def write(machine, address, fmt, *values):
    put(machine, address, struct.pack(fmt, *values))


def read(machine, address, fmt):
    return struct.unpack(fmt, get(machine, address, struct.calcsize(fmt)))


def model_header(parts, count=None):
    return struct.pack(
        "<I4hI", 0xA0000000, -32768, len(parts) if count is None else count, 0, 0, 0
    ) + b"".join(struct.pack("<4hII", *part, 0, 0) for part in parts)


def dimensions(parts, origin):
    result = list(origin)
    for index, part in enumerate(parts):
        point = list(part[:3])
        parent = parts[index][3]
        while parent >= 0:
            point = [short(a + b) for a, b in zip(point, parts[parent][:3])]
            parent = parts[parent][3]
        for axis, value in enumerate((abs(point[0]), -point[1], abs(point[2]))):
            result[axis] = max(result[axis], short(value))
    return result


class ActorMachine(Machine):
    def __init__(self, image):
        super().__init__(image)
        self.loads = []
        self.equips = []
        for entry in (0x80014F24, 0x8001F768):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        argument = cpu.reg_read(mips.UC_MIPS_REG_A0)
        if address == 0x80014F24:
            path = get(self, argument, 64).split(b"\0", 1)[0]
            if path != b"o:\\cdimage\\game\\weapon\\fixture.mdl":
                raise ValueError(f"unexpected actor resource: {path!r}")
            self.loads.append(path)
            cpu.reg_write(mips.UC_MIPS_REG_V0, WEAPON_HEADER)
        else:
            actor = read(self, 0x8008EAB0, "<I")[0]
            self.equips.append((actor, short(argument)))
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def check_dimensions(machines):
    cases = [
        ([], 0),
        ([], -1),
        ([], -32768),
        ([(0, 0, 0, -1)], None),
        ([(-32768, -32768, -32768, -1)], None),
        ([(32767, 32767, 32767, -1), (1, 1, 1, 0)], None),
        ([(100, -10, -50, 2), (-20, -30, 40, -1), (200, -300, -400, 1)], None),
    ]
    rng = random.Random(0x2F11C)
    for _ in range(40):
        parts = []
        for index in range(rng.randrange(1, 22)):
            parts.append(
                (
                    *[rng.randrange(-32768, 32768) for _ in range(3)],
                    rng.randrange(-1, index),
                )
            )
        cases.append((parts, None))
    for parts, count in cases:
        for origin in ((0, 0, 0, 0), (-7, 23, 51, -12345)):
            header = model_header(parts, count)
            expected = struct.pack("<4h", *dimensions(parts, origin))
            for machine in machines:
                put(machine, HEADER - 8, b"\x69" * 8 + header + b"\x96" * 8)
                write(machine, MODEL, "<I", HEADER)
                write(machine, ORIGIN, "<4h", *origin)
                put(machine, RESULT - 4, b"\x71" * 16)
                if machine.call(DIMENSIONS, MODEL) & 0xFFFFFFFF != RESULT:
                    raise ValueError("dimension result address differs")
                if get(machine, RESULT - 4, 16) != b"\x71" * 4 + expected + b"\x71" * 4:
                    raise ValueError(
                        f"bone dimensions/retained pad differ: {parts, origin}"
                    )
                if (
                    get(machine, HEADER - 8, len(header) + 16)
                    != b"\x69" * 8 + header + b"\x96" * 8
                ):
                    raise ValueError("dimension input or guards changed")
    return len(cases) * 2


def weapon_row(kind, name, part, slot, cached):
    return struct.pack(
        "<2hI12hI", kind, 17, name, 1, 2, 3, part, 4, 5, 6, slot, 7, 8, 9, 10, cached
    )


def check_reset(machines):
    for count in (0, 1, 5):
        before = b"".join(
            weapon_row(10 + i, NAME, 0, 0, 0x12340000 + i) for i in range(count)
        )
        before += weapon_row(-1, NAME, 0, 0, 0x99999999)
        expected = bytearray(before)
        for index in range(count):
            struct.pack_into("<I", expected, index * 36 + 32, 0)
        for machine in machines:
            put(machine, WEAPONS - 8, b"\x69" * 8 + before + b"\x96" * 8)
            put(machine, LIMIT, b"\x73" * 12)
            put(machine, POSITION, bytes(range(16)))
            if machine.call(CREATE, -1, POSITION) != 0:
                raise ValueError("actor reset returned a pointer")
            if (
                get(machine, WEAPONS - 8, len(before) + 16)
                != b"\x69" * 8 + expected + b"\x96" * 8
            ):
                raise ValueError("reset touched non-cache weapon fields or sentinel")
            if get(machine, LIMIT, 12) != b"\x73" * 2 + struct.pack(
                "<hh", 0, 5
            ) + b"\x73" * 2 + bytes(4):
                raise ValueError("actor reset changed unrelated globals")
    return 3


def check_creation(machines):
    profiles = (
        [(120, -600, 30, -1), (-80, -200, 70, 0), (400, -100, -50, 1)],
        [(-32768, 32767, -32768, -1), (32767, 1, 32767, 0)],
    )
    kinds = (
        0,
        1,
        2,
        0x30,
        0x68,
        0x71,
        0x75,
        0x79,
        0x7A,
        0xE5,
        0xF6,
        0xF8,
        0xF9,
        0x100,
        0x168,
        -2,
    )
    cases = [(kind, profile, 1, 94, 31, 0) for kind in kinds for profile in range(2)]
    cases += [
        (0, 0, weapons, sequence, health, count)
        for weapons, sequence, health, count in (
            (0, 93, 0, 0),
            (1, 93, -1, 1),
            (2, 94, -32768, -1),
            (2, 32767, 32767, 32767),
        )
    ]
    for case_index, (
        kind,
        profile,
        weapon_mode,
        sequence,
        health,
        initial_count,
    ) in enumerate(cases):
        parts = profiles[profile]
        origin = (0, 0, 0, 0)
        dimensions_before = dimensions(parts, origin)
        type_byte = kind & 255
        special = type_byte in (0x71, 0x75, 0xE5)
        player_shape = type_byte in (0, 1, 2, 0xF6, 0xF8, 0xF9)
        if type_byte in (0x79, 0x7A):
            width, height = 200, 1000
        elif special:
            width = height = (
                short((dimensions_before[0] + dimensions_before[2]) * 2)
                if type_byte == 0x71
                else dimensions_before[1]
            )
        else:
            width = (
                500
                if player_shape
                else short((dimensions_before[0] + dimensions_before[2]) * 2)
            )
            width = min(width, 450)
            height = short(dimensions_before[1] + 200)
        starts_ready = type_byte == 2 or (type_byte == 0 and sequence > 93)
        health = 32767 if kind == 0x68 else health
        position = (0x7FFFFFFD, -0x7FFFFFFD, -123456, 0x1234ABCD)
        shifted = (position[0], signed(position[1] - 10), position[2], position[3])
        cast = (
            [kind]
            if case_index % 3 == 0
            else [0x123, kind]
            if case_index % 3 == 1
            else [0x123]
        )
        bank = 5 + cast.index(kind) if kind in cast else 4
        model = BASE + 8 + 360 + 8
        weapon_count = 0 if weapon_mode == 0 else 2
        snapshots = []
        for machine in machines:
            machine.loads.clear()
            machine.equips.clear()
            put(machine, BASE - 8, b"\x69" * 8 + bytes(HEAP_BYTES) + b"\x96" * 8)
            initialize(machine, [(HEAP_BYTES // 4 - 2, False)])
            put(machine, IDENTITY, IDENTITY_MATRIX)
            set_colors(machine)
            write(machine, ORIGIN, "<4h", *origin)
            write(machine, 0x8008EA98, "<I", 0x12348000 + case_index)
            write(machine, COUNT, "<h", initial_count)
            write(machine, LIMIT, "<h", 3)
            write(machine, COLLISION_COUNT, "<h", 0)
            put(machine, COLLISIONS, b"\x5a" * (64 * 48))
            write(machine, 0x8008E9BC, "<2h", sequence, 2)
            write(machine, 0x8008E9C2, "<h", 3)
            write(
                machine,
                CAST + 3 * 96 + 2 * 32,
                "<16h",
                *(cast + [-1] * (16 - len(cast))),
            )
            put(machine, HEADER, model_header(parts))
            put(machine, WEAPON_HEADER, model_header([(0, 0, 0, -1)]))
            put(machine, NAME, b"fixture\0")
            write(machine, LIBRARY, "<3I", *CLIPS, 0)
            write(machine, 0x8008E4F4, "<I", LIBRARY)
            registry = b"".join(
                struct.pack("<hhI", action, i + 5, 0)
                for i, action in enumerate((0, 0x100))
            ) + struct.pack("<hhI", -1, 0, 0)
            put(machine, REGISTRY, registry)
            for index, clip in enumerate(CLIPS):
                write(
                    machine,
                    clip,
                    "<6hI" + "I" * len(parts),
                    index + 5,
                    0,
                    len(parts),
                    3 + index,
                    123,
                    -45,
                    KEYS,
                    *([KEYS + 8] * len(parts)),
                )
            definition = struct.pack(
                "<2hII4hI",
                kind,
                health if kind != 0x68 else -9,
                NAME,
                REGISTRY,
                7,
                -321,
                17,
                -222,
                HEADER,
            )
            put(
                machine,
                DEFINITIONS,
                struct.pack("<2hII4hI", 0x345, 1, NAME, REGISTRY, 7, 1, 1, 1, HEADER)
                + definition,
            )
            if weapon_count:
                weapons = (
                    weapon_row(2, 0, 0, 0, 0)
                    + weapon_row(
                        7, NAME, 0, 0, WEAPON_HEADER if weapon_mode == 2 else 0
                    )
                    + weapon_row(7, NAME, 1, 4, WEAPON_HEADER)
                    + weapon_row(-1, 0, 0, 0, 0)
                )
            else:
                weapons = (
                    weapon_row(2, 0, 0, 0, 0)
                    + weapon_row(7, 0, 0, 0, 0)
                    + weapon_row(-1, 0, 0, 0, 0)
                )
            put(machine, WEAPONS, weapons)
            write(machine, POSITION, "<4i", *position)
            write(machine, 0x8008EAB0, "<I", 0x80170000)
            registry_slot = ACTORS + initial_count * 4
            put(machine, registry_slot - 4, b"\x71" * 12)
            result = machine.call(CREATE, kind, POSITION) & 0xFFFFFFFF
            if result != BASE + 8:
                raise ValueError("actor allocation address differs")
            actor = get(machine, result, 360)
            expected = bytearray(360)
            struct.pack_into(
                "<I4B2h2H4h4B",
                expected,
                0,
                2 if starts_ready else 0,
                type_byte,
                int(starts_ready),
                0,
                100,
                health,
                health,
                width & 65535,
                height & 65535,
                short((0x8000 + case_index - 17 * 125) * 16),
                -222,
                -321,
                0,
                0,
                bank,
                0,
                0,
            )
            for offset in (0x1C, 0x3C, 0x4C):
                struct.pack_into("<4i", expected, offset, *shifted)
            struct.pack_into("<2I", expected, 0x2C, model + 0x1C, model + 0x54)
            struct.pack_into("<I", expected, 0x60, model)
            used = chain(machine)
            weapon_ptrs = [address + 8 for address, _ in used[2 : 2 + weapon_count]]
            for slot, pointer in zip((0, 4), weapon_ptrs):
                struct.pack_into("<I", expected, 0x64 + slot * 4, pointer)
            control = used[2 + weapon_count][0] + 8
            clip_index = int(starts_ready)
            struct.pack_into(
                "<4h5I",
                expected,
                0x78,
                0x100 if starts_ready else 0,
                -3 - clip_index,
                0,
                len(parts),
                0xFFFFFFFF,
                CLIPS[clip_index],
                model,
                REGISTRY,
                control,
            )
            struct.pack_into("<I", expected, 0xE0, read(machine, 0x80083608, "<I")[0])
            struct.pack_into("<I", expected, 0x11C, WEAPONS + 36)
            if actor != expected:
                differences = [
                    hex(i) for i, (a, b) in enumerate(zip(actor, expected)) if a != b
                ]
                raise ValueError(
                    f"actor fields differ: case {case_index}, offsets {differences}"
                )
            if read(machine, model + 0x1C, "<4i") != shifted or read(
                machine, model + 0x56, "<h"
            )[0] != short(position[3]):
                raise ValueError("actor root position/yaw copy differs")
            if (
                read(machine, COUNT, "<h")[0] != short(initial_count + 1)
                or get(machine, registry_slot - 4, 12)
                != b"\x71" * 4 + struct.pack("<I", result) + b"\x71" * 4
            ):
                raise ValueError(
                    "actor registry insertion or signed count wrap differs"
                )
            if read(machine, LIMIT, "<h")[0] != (6 if player_shape else 3):
                raise ValueError("player-shaped actor limit differs")
            if read(machine, DEFINITIONS + 24 + 2, "<h")[0] != health:
                raise ValueError("definition health mutation differs")
            if len(machine.loads) != (
                1 if weapon_mode == 1 else 0
            ) or machine.equips != ([(result, 0)] if starts_ready else []):
                raise ValueError("weapon cache/equip trace differs")
            if (
                read(machine, 0x8008EAB0, "<I")[0] != 0x80170000
                or read(machine, POSITION, "<4i") != position
            ):
                raise ValueError("equip context or constructor input changed")
            for index, pointer in enumerate(weapon_ptrs):
                if (
                    read(machine, pointer + 4 + 72, "<I")[0]
                    != model + 0x5C + index * 88
                ):
                    raise ValueError("weapon attachment parent differs")
            if read(machine, COLLISION_COUNT, "<h")[0] != 1 + special:
                raise ValueError("actor collision count differs")
            for index in range(1 + special):
                collision = read(machine, COLLISIONS + index * 48, "<I4i3hH4hI2I")
                parent = 1 if special and index == 0 else 0
                expected_height = int(height / 2)
                if parent == 0 and health == 0:
                    expected_height = int(expected_height / 4)
                offset = (
                    (0, -500, 0)
                    if special and index == 0 and type_byte == 0x71
                    else (0, 0, -1000)
                    if special and index == 0
                    else (0, 0, 0)
                )
                if collision != (
                    model + 0x5C + parent * 88,
                    0,
                    0,
                    0,
                    0,
                    *offset,
                    0x2000,
                    int(width / 2),
                    expected_height,
                    int(width / 2),
                    0,
                    result,
                    0,
                    0,
                ):
                    raise ValueError(
                        f"actor collision contents differ: {case_index, index, collision}"
                    )
            snapshots.append(
                (
                    get(machine, BASE - 8, HEAP_BYTES + 16),
                    get(machine, COLLISIONS, 64 * 48),
                    get(machine, REGISTRY, len(registry)),
                    get(machine, WEAPONS, len(weapons)),
                )
            )
        if snapshots[0] != snapshots[1]:
            raise ValueError(
                f"original/rebuilt shared state differs: case {case_index}"
            )
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before actor setup checks")
    machines = [ActorMachine(original), ActorMachine(rebuilt)]
    bounds = check_dimensions(machines)
    reset = check_reset(machines)
    actors = check_creation(machines)
    print(
        f"Actor setup: {bounds} bone-dimension, {reset} cache-reset and {actors} complete actor cases pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    main()
