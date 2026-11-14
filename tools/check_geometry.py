#!/usr/bin/env python3
"""Check T2 scalar geometry edges against original instructions and rebuilt C.

The bounded Unicorn/GTE leading-zero hook follows the PC port's existing
private/tenchu2-campaign-20261108/math-oracle.py. This is an isolated instruction
check, not an input replay, GTE renderer or ordinary-play validation.
"""

import hashlib
import json
from pathlib import Path
import random
import struct

import unicorn
from unicorn import mips_const as mips

ROOT = Path(__file__).resolve().parent.parent
LENGTH = 0x8005EEC0
COSINE = 0x8005EF90
SQRT = 0x8006FCC0
RETURN = 0x80010000


def signed(value):
    value &= 0xFFFFFFFF
    return value if value < 0x80000000 else value - 0x100000000


class Machine:
    def __init__(self, image):
        self.cpu = unicorn.Uc(
            unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN
        )
        self.cpu.mem_map(0, 0x200000)
        self.cpu.mem_write(0x12000, image[2048:])
        self.gte = [0] * 32
        self.sqrt_inputs = []
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.sqrt_hook, begin=SQRT, end=SQRT + 0x7C
        )

    def sqrt_hook(self, cpu, address, size, data):
        if address == SQRT:
            self.sqrt_inputs.append(cpu.reg_read(mips.UC_MIPS_REG_A0))
        instruction = struct.unpack("<I", cpu.mem_read(address & 0x1FFFFF, 4))[0]
        if instruction >> 26 != 0x12:
            return
        rs, rt, rd = (
            (instruction >> 21) & 31,
            (instruction >> 16) & 31,
            (instruction >> 11) & 31,
        )
        if rs == 4:
            value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            self.gte[rd] = value
            if rd == 30:
                self.gte[31] = (
                    32
                    - (value if value < 0x80000000 else value ^ 0xFFFFFFFF).bit_length()
                )
        elif rs == 0:
            cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.gte[rd])
        else:
            raise ValueError(f"unsupported GTE operation at {address:#x}")
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def call(self, address, *arguments):
        self.sqrt_inputs.clear()
        cpu = self.cpu
        for index in range(4):
            cpu.reg_write(
                mips.UC_MIPS_REG_A0 + index,
                (arguments[index] if index < len(arguments) else 0) & 0xFFFFFFFF,
            )
        cpu.reg_write(mips.UC_MIPS_REG_SP, 0x801FF000)
        cpu.reg_write(mips.UC_MIPS_REG_GP, 0x8008E464)
        cpu.reg_write(mips.UC_MIPS_REG_RA, RETURN)
        cpu.emu_start(address, RETURN, count=100000)
        if cpu.reg_read(mips.UC_MIPS_REG_PC) != RETURN:
            raise ValueError(f"instruction budget exceeded at {address:#x}")
        return signed(cpu.reg_read(mips.UC_MIPS_REG_V0))

    def cosine(self, first, second):
        self.cpu.mem_write(0x1F0000, struct.pack("<4h", *first, 0))
        self.cpu.mem_write(0x1F0010, struct.pack("<4h", *second, 0))
        return self.call(COSINE, 0x801F0000, 0x801F0010)


def check():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before geometry checks")
    machines = [Machine(original), Machine(rebuilt)]
    edges = [
        0,
        1,
        -1,
        255,
        -255,
        256,
        -257,
        32767,
        -32767,
        32768,
        -32768,
        -32769,
        0x7FFFFFFF,
        -0x80000000,
    ]
    vectors = [
        tuple(value if index == axis else 0 for index in range(3))
        for axis in range(3)
        for value in edges
    ]
    vectors += [(-32769, 32768, -257), (32767, 32767, 32767), (-0x80000000,) * 3]
    rng = random.Random(0x5EEC0)
    vectors += [
        tuple(rng.randrange(-1000000, 1000000) for _ in range(3)) for _ in range(300)
    ]
    for vector in vectors:
        rescale = any(signed(abs(value)) > 32767 for value in vector)
        scaled = [value >> 8 if rescale else value for value in vector]
        square = sum(value * value for value in scaled) & 0xFFFFFFFF
        expected = signed(machines[0].call(SQRT, square) << (8 if rescale else 0))
        for machine in machines:
            actual = machine.call(LENGTH, *vector)
            if actual != expected or machine.sqrt_inputs != [square]:
                raise ValueError(
                    f"length edge mismatch: {vector}, {actual}, {expected}, {machine.sqrt_inputs}"
                )
    pairs = [
        ((0, 0, 0), (0, 0, 0)),
        ((4096, 0, 0), (4096, 0, 0)),
        ((4096, 0, 0), (-4096, 0, 0)),
        ((32767, 32767, 32767), (-32768, -32768, -32768)),
    ]
    pairs += [
        (
            tuple(rng.randrange(-32768, 32768) for _ in range(3)),
            tuple(rng.randrange(-32768, 32768) for _ in range(3)),
        )
        for _ in range(300)
    ]
    for first, second in pairs:
        reference, candidate = [machine.cosine(first, second) for machine in machines]
        if reference != candidate:
            raise ValueError(f"cosine mismatch: {first}, {second}")
    # The negative-dot path does not rescale: this source overflow is intentional.
    for machine in machines:
        if machine.cosine((4096, 0, 0), (4096, 0, 0)) != 4096:
            raise ValueError("positive collinear cosine differs")
        if machine.cosine((4096, 0, 0), (-4096, 0, 0)) != 0:
            raise ValueError("negative collinear overflow no longer matches retail")
    print(
        f"Geometry: {len(vectors)} length edges and {len(pairs)} cosine cases pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    check()
