#!/usr/bin/env python3
"""Check handwritten vertex projection with synthetic matrices and GTE results.

The CPU path receives a raw H-register read value; its transform, perspective,
clipping and stores execute. Batched paths receive RTPT outputs while real COP2
loads/reads, clipping, lookahead and stores run. This is not full GTE emulation
or a rendered-output check. Original count/pipeline behavior is retained.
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
BATCH = 0x80018688
CLAMPED = 0x80018B34
DRAW_MODE = 0x8008E4F0
READ_H = 0x80018A70
CLIP_DEPTH = 0x80018AD4
DEPTH_LIMIT = 0x8008EA98
VERTEX_BUFFER = 0x8008E4EC
SYMBOLS = {
    "ProjectModelVerticesSoftware": PROJECT,
    "ProjectModelVertices": BATCH,
    "ProjectModelVerticesClamped": CLAMPED,
    "ModelDrawMode": DRAW_MODE,
    "ModelDepthLimit": DEPTH_LIMIT,
    "ModelVertexBuffer": VERTEX_BUFFER,
}
PART = 0x80110000
MATRIX = 0x80111000
VERTICES = 0x80112000
OUTPUT = 0x80114000
IDENTITY = (4096, 0, 0, 0, 4096, 0, 0, 0, 4096)


@contextmanager
def projection_distance(machine, value, *, entry=PROJECT):
    reads = []

    def hook(cpu, address, size, data):
        instruction = struct.unpack("<I", get(machine, address, 4))[0]
        if instruction != 0x4848D000:
            raise ValueError("unexpected projection-distance read instruction")
        reads.append(value)
        cpu.reg_write(mips.UC_MIPS_REG_T0, value & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    read_h = entry + READ_H - PROJECT
    handle = machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=read_h, end=read_h)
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


def check_software(machines, symbols=SYMBOLS):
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
            put(machine, symbols["ModelVertexBuffer"], struct.pack("<I", OUTPUT))
            put(machine, symbols["ModelDepthLimit"], struct.pack("<i", limit))
            saved = [0x31570000 + i * 37 for i in range(8)]
            for i, value in enumerate(saved):
                machine.cpu.reg_write(mips.UC_MIPS_REG_S0 + i, value)
            machine.cpu.reg_write(mips.UC_MIPS_REG_FP, 0x71717171)
            entry = symbols["ProjectModelVerticesSoftware"]
            with projection_distance(machine, distance, entry=entry) as reads:
                machine.call(entry, PART, MATRIX)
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


def check_depth_trap(machines, symbols=SYMBOLS):
    entry = symbols["ProjectModelVerticesSoftware"]
    clip_depth = entry + CLIP_DEPTH - PROJECT
    for machine in machines:
        put(machine, PART, struct.pack("<4hII", 0, 0, 0, -1, 0, VERTICES))
        put(machine, VERTICES, bytes(8))
        put(machine, MATRIX, struct.pack("<9h2x3i", *IDENTITY, 0, 0, 0x7FFFFFFF))
        put(machine, symbols["ModelDepthLimit"], struct.pack("<i", -1))
        put(machine, symbols["ModelVertexBuffer"], struct.pack("<I", OUTPUT))
        put(machine, OUTPUT, b"\xa5" * 8)
        reached = []

        def at_sub(cpu, address, size, data):
            reached.append(address)

        handle = machine.cpu.hook_add(
            unicorn.UC_HOOK_CODE, at_sub, begin=clip_depth, end=clip_depth
        )
        try:
            with projection_distance(machine, 300, entry=entry):
                try:
                    machine.call(entry, PART, MATRIX)
                except unicorn.UcError as error:
                    if error.errno != unicorn.UC_ERR_EXCEPTION or reached != [
                        clip_depth
                    ]:
                        raise
                else:
                    raise ValueError("depth subtraction no longer traps on overflow")
            if get(machine, OUTPUT, 8) != b"\xa5" * 8:
                raise ValueError("depth trap stored an incomplete output record")
        finally:
            machine.cpu.hook_del(handle)


@contextmanager
def projected_triangles(machine, entry, results, *, code_ranges=None, controls=None):
    """Supply RTPT/RTPS results while checking real COP2 register transport."""
    registers, inputs = [0] * 32, []

    def hook(cpu, address, size, data):
        instruction = struct.unpack("<I", get(machine, address, 4))[0]
        opcode = instruction >> 26
        rt, rd, rs = (
            (instruction >> 16) & 31,
            (instruction >> 11) & 31,
            (instruction >> 21) & 31,
        )
        if opcode == 0x32:
            source = (
                cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            ) & 0xFFFFFFFF
            physical = source & 0x1FFFFFFF
            raw = (
                bytes(cpu.mem_read(physical, 4))
                if 0x1F800000 <= physical < 0x1F800400
                else get(machine, source, 4)
            )
            registers[rt] = struct.unpack("<I", raw)[0]
        elif opcode == 0x3A:
            target = (
                cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            ) & 0xFFFFFFFF
            raw = struct.pack("<I", registers[rt] & 0xFFFFFFFF)
            physical = target & 0x1FFFFFFF
            if 0x1F800000 <= physical < 0x1F800400:
                cpu.mem_write(physical, raw)
            else:
                put(machine, target, raw)
        elif opcode == 0x12:
            if rs == 0:
                cpu.reg_write(mips.UC_MIPS_REG_0 + rt, registers[rd])
            elif rs == 6 and controls is not None:
                controls[rd] = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            elif instruction in (0x4A280030, 0x4A180001):
                batch = len(inputs)
                if batch >= len(results):
                    raise ValueError("unexpected additional projection lookahead")
                count = 3 if instruction == 0x4A280030 else 1
                if len(results[batch]) != count:
                    raise ValueError("projection response has the wrong vertex count")
                inputs.append(struct.pack(f"<{count * 2}I", *registers[: count * 2]))
                for index, (x, y, z) in enumerate(results[batch]):
                    slot = index if count == 3 else 2
                    registers[12 + slot] = (x & 65535) | ((y & 65535) << 16)
                    registers[17 + slot] = z
            else:
                raise ValueError(f"unexpected batch COP2 instruction: {instruction:#x}")
        else:
            return
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    extent = 560 if entry == BATCH else 824
    handles = [
        machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=first, end=last)
        for first, last in (code_ranges or ((entry, entry + extent - 4),))
    ]
    try:
        yield inputs
    finally:
        for handle in handles:
            machine.cpu.hook_del(handle)


def batch_record(x, y, z, mode, limit, clamped):
    flags = 0
    if not mode & 0x4000:
        if z == 0:
            flags = 65535
            if clamped:
                x, y = max(-1023, min(1023, x)), max(-511, min(511, y))
        else:
            far = 0x8000 if mode & 4 else limit
            flags = 2 if signed((z >> 4) - far) >= 0 else 0
            flags |= 4 if x < -160 else 8 if x >= 160 else 0
            flags |= 16 if y < -128 else 32 if y >= 128 else 0
    return struct.pack("<2h2H", x, y, z, flags)


def check_batches(machines, symbols=SYMBOLS):
    triples = [
        [(-160, -128, 1599), (159, 127, 1600), (160, 128, 1601)],
        [(-161, -129, 1), (0, 0, 65535), (137, -211, 0)],
        [(-1024, -512, 0), (1024, 512, 0), (-1023, -511, 0)],
        [(1023, 511, 0), (-32768, 32767, 0), (32767, -32768, 0)],
    ]
    cases = [
        (count, 0, 100, 7, triples) for count in (-128, -1, 0, 1, 2, 3, 4, 5, 6, 7)
    ]
    cases += [
        (9, mode, limit, 0, triples)
        for mode in (0, 4, 0x4000, 0x4004, 0x8000)
        for limit in (-0x80000000, -1, 0, 100, 0x7FFFFFFF)
    ]
    cases += [
        (1, 0, 100, index, [triple, triple])
        for index in (0, 7, 65535)
        for triple in triples
    ]
    for name, clamped in (
        ("ProjectModelVertices", False),
        ("ProjectModelVerticesClamped", True),
    ):
        entry = symbols[name]
        for count, mode, limit, index, results in cases:
            groups = max(1, (count + 2) // 3)
            vertices = bytearray((i * 19 + 31) & 255 for i in range((groups + 1) * 24))
            struct.pack_into("<H", vertices, 6, index)
            part = struct.pack(
                "<4hII", 123, -456, 789, -1, count & 0xFFFFFFFF, VERTICES
            )
            expected = b"".join(
                batch_record(*vertex, mode, limit, clamped)
                for triple in results[:groups]
                for vertex in triple
            )
            before = b"\xa5" * (index * 8)
            inputs_expected = [
                vertices[offset : offset + 24] for offset in range(0, len(vertices), 24)
            ]
            for machine in machines:
                put(machine, PART - 8, b"\x69" * 8 + part + b"\x96" * 8)
                put(machine, VERTICES - 8, b"\x69" * 8 + vertices + b"\x96" * 8)
                put(
                    machine,
                    OUTPUT - 8,
                    b"\x69" * 8 + before + b"\xa5" * len(expected) + b"\x96" * 8,
                )
                put(machine, symbols["ModelVertexBuffer"], struct.pack("<I", OUTPUT))
                put(machine, symbols["ModelDepthLimit"], struct.pack("<i", limit))
                put(machine, symbols["ModelDrawMode"], struct.pack("<H", mode))
                machine.cpu.reg_write(mips.UC_MIPS_REG_S2, 0x71717171)
                extent = 824 if clamped else 560
                with projected_triangles(
                    machine, entry, results, code_ranges=((entry, entry + extent - 4),)
                ) as inputs:
                    machine.call(entry, PART)
                if (
                    get(machine, OUTPUT - 8, len(before) + len(expected) + 16)
                    != b"\x69" * 8 + before + expected + b"\x96" * 8
                    or inputs != inputs_expected
                ):
                    raise ValueError(
                        f"batched projection/clipping/lookahead differs: {entry:#x}, {count}, {mode:#x}, {limit}, {index}"
                    )
                if (
                    get(machine, PART - 8, 32) != b"\x69" * 8 + part + b"\x96" * 8
                    or get(machine, VERTICES - 8, len(vertices) + 16)
                    != b"\x69" * 8 + vertices + b"\x96" * 8
                    or machine.cpu.reg_read(mips.UC_MIPS_REG_S2) != 0x71717171
                    or machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
                ):
                    raise ValueError(
                        "batched projector changed input/guards/saved state"
                    )
    return len(cases) * 2


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before vertex checks")
    machines = [Machine(original), Machine(rebuilt)]
    count = check_software(machines)
    batches = check_batches(machines)
    check_depth_trap(machines)
    print(
        f"Model vertices: {count} software, {batches} batched projection cases and depth-overflow trap pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    main()
