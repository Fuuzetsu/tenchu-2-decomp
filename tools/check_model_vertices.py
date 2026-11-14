#!/usr/bin/env python3
"""Check the handwritten CPU vertex projector with synthetic matrices/vertices.

The sole COP2 read is supplied as a raw H-register read value. All transform,
perspective, clipping and store instructions execute; this is not GTE emulation
or a rendered-output check. Input count+1 behavior is intentionally retained.
"""

from contextlib import contextmanager
import hashlib
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, Machine, short, signed
from check_graphics import get, put
from check_motion import divide

PROJECT = 0x800188B8
READ_H = 0x80018A70
CLIP_DEPTH = 0x80018AD4
DEPTH_LIMIT = 0x8008EA98
VERTEX_BUFFER = 0x8008E4EC
PART = 0x80110000
MATRIX = 0x80111000
VERTICES = 0x80112000
OUTPUT = 0x80114000
IDENTITY = (4096, 0, 0, 0, 4096, 0, 0, 0, 4096)


@contextmanager
def projection_distance(machine, value):
    reads = []

    def hook(cpu, address, size, data):
        instruction = struct.unpack("<I", get(machine, address, 4))[0]
        if instruction != 0x4848D000:
            raise ValueError("unexpected projection-distance read instruction")
        reads.append(value)
        cpu.reg_write(mips.UC_MIPS_REG_T0, value & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    handle = machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=READ_H, end=READ_H)
    try:
        yield reads
    finally:
        machine.cpu.hook_del(handle)


def project(vertex, matrix, translation, distance, limit):
    transformed = [
        signed(
            sum(
                (vertex[column] * (matrix[row * 3 + column] << 10)) >> 12
                for column in range(3)
            )
            + translation[row]
        )
        for row in range(3)
    ]
    depth = transformed[2]
    if depth <= 0:
        return struct.pack("<2h2H", 0, 0, depth & 65535, 7), False
    x, y = (divide(signed(value * distance), depth) for value in transformed[:2])
    flags = int(signed(x + 160) < 0 or signed(x - 160) >= 0)
    if (y + 128) & 0xFF00:
        flags |= 2
    cutoff = signed((limit << 4) - 4000)
    difference = depth - cutoff
    if not -0x80000000 <= difference <= 0x7FFFFFFF:
        raise OverflowError("retail SUB traps at the depth boundary")
    if difference <= 0:
        flags = 7
    return struct.pack("<2h2H", short(x), short(y), depth & 65535, flags), True


def check_software(machines):
    cases = []
    for x, y, z in (
        (0, 0, -1),
        (0, 0, 0),
        (0, 0, 1),
        (-161, -129, 256),
        (-160, -128, 256),
        (159, 127, 256),
        (160, 128, 256),
        (123, 65536, 256),
        (-127, -65536, 256),
        (0x7FFFFFFF, -0x80000000, 256),
    ):
        cases.append((IDENTITY, (x, y, z), [(0, 0, 0, 32767)], 0, 256, 0))
    for depth in (3999, 4000, 4001, 65535, 65536, 0x7FFFFFFF):
        cases.append((IDENTITY, (101, -99, depth), [(0, 0, 0, -1)], 0, 300, 500))
    for count in (-32768, -2, -1, 0, 1, 2, 5):
        vertices = [
            (i - 3, i * 3 - 7, i + 1, short(0x7FFF - i * 997))
            for i in range(max(1, count + 1))
        ]
        cases.append(
            ((1, -1, 1, -1, 1, -1, 1, 1, 1), (19, -23, 4096), vertices, count, 300, 500)
        )
    for value in (0, 1, -1, 32767, -32768, 65535):
        cases.append(
            (IDENTITY, (0x12345678, -0x23456789, 37), [(0, 0, 0, 123)], 0, value, -1)
        )
    # Repeated negative fractional terms distinguish per-product shifts from a
    # fused dot-product shift. Extreme matrices also exercise 64-bit products.
    for matrix in ((1,) * 9, (-1,) * 9, (32767,) * 9, (-32768,) * 9):
        cases.append(
            (
                matrix,
                (7, -11, 900000000),
                [(-1, -1, -1, 0), (-32768, 32767, -32768, -1)],
                1,
                300,
                500,
            )
        )
    rng = random.Random(0x188B8)
    for _ in range(100):
        count = rng.randrange(5)
        cases.append(
            (
                tuple(rng.randrange(-32768, 32768) for _ in range(9)),
                tuple(rng.randrange(-1000000, 1000001) for _ in range(3)),
                [
                    tuple(rng.randrange(-32768, 32768) for _ in range(4))
                    for _ in range(count + 1)
                ],
                count,
                rng.choice((0, 256, 300, -300, 32767)),
                rng.choice((-1, 0, 500, 4096)),
            )
        )
    for matrix, translation, vertices, count, distance, limit in cases:
        expected, reads_expected = bytearray(), []
        for vertex in vertices:
            record, read_h = project(vertex, matrix, translation, distance, limit)
            expected += record
            if read_h:
                reads_expected.append(distance)
        part = struct.pack("<4hII", 123, -456, 789, -1, count & 0xFFFFFFFF, VERTICES)
        transform = struct.pack("<10h3i", *matrix, 0x4321, *translation)
        inputs = (
            (PART, part),
            (MATRIX, transform),
            (VERTICES, b"".join(struct.pack("<4h", *v) for v in vertices)),
        )
        for machine in machines:
            for address, data in inputs:
                put(machine, address - 8, b"\x69" * 8 + data + b"\x96" * 8)
            put(
                machine, OUTPUT - 8, b"\x69" * 8 + b"\xa5" * len(expected) + b"\x96" * 8
            )
            put(machine, VERTEX_BUFFER, struct.pack("<I", OUTPUT))
            put(machine, DEPTH_LIMIT, struct.pack("<i", limit))
            saved = [0x31570000 + i * 37 for i in range(8)]
            for i, value in enumerate(saved):
                machine.cpu.reg_write(mips.UC_MIPS_REG_S0 + i, value)
            machine.cpu.reg_write(mips.UC_MIPS_REG_FP, 0x71717171)
            with projection_distance(machine, distance) as reads:
                machine.call(PROJECT, PART, MATRIX)
            if (
                get(machine, OUTPUT - 8, len(expected) + 16)
                != b"\x69" * 8 + expected + b"\x96" * 8
                or reads != reads_expected
            ):
                raise ValueError(
                    f"software projection/clip/count differs: {matrix}, {translation}, {vertices}, {count}, {distance}, {limit}"
                )
            for address, data in inputs:
                if (
                    get(machine, address - 8, len(data) + 16)
                    != b"\x69" * 8 + data + b"\x96" * 8
                ):
                    raise ValueError("software projector changed an input/guard")
            if (
                [machine.cpu.reg_read(mips.UC_MIPS_REG_S0 + i) for i in range(8)]
                != saved
                or machine.cpu.reg_read(mips.UC_MIPS_REG_FP) != 0x71717171
                or machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
            ):
                raise ValueError(
                    "software projector did not restore saved registers/stack"
                )
    return len(cases)


def check_depth_trap(machines):
    for machine in machines:
        put(machine, PART, struct.pack("<4hII", 0, 0, 0, -1, 0, VERTICES))
        put(machine, VERTICES, bytes(8))
        put(machine, MATRIX, struct.pack("<9h2x3i", *IDENTITY, 0, 0, 0x7FFFFFFF))
        put(machine, DEPTH_LIMIT, struct.pack("<i", -1))
        put(machine, VERTEX_BUFFER, struct.pack("<I", OUTPUT))
        put(machine, OUTPUT, b"\xa5" * 8)
        reached = []

        def at_sub(cpu, address, size, data):
            reached.append(address)

        handle = machine.cpu.hook_add(
            unicorn.UC_HOOK_CODE, at_sub, begin=CLIP_DEPTH, end=CLIP_DEPTH
        )
        try:
            with projection_distance(machine, 300):
                try:
                    machine.call(PROJECT, PART, MATRIX)
                except unicorn.UcError as error:
                    if error.errno != unicorn.UC_ERR_EXCEPTION or reached != [
                        CLIP_DEPTH
                    ]:
                        raise
                else:
                    raise ValueError("depth subtraction no longer traps on overflow")
            if get(machine, OUTPUT, 8) != b"\xa5" * 8:
                raise ValueError("depth trap stored an incomplete output record")
        finally:
            machine.cpu.hook_del(handle)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before vertex checks")
    machines = [Machine(original), Machine(rebuilt)]
    count = check_software(machines)
    check_depth_trap(machines)
    print(
        f"Model vertices: {count} software projection cases and depth-overflow trap pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    main()
