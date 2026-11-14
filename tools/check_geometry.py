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
MOVE_SPEED = 0x8002F2AC
DIRECTION = 0x8002F4AC
SIN = 0x8006FB50
COS = 0x8006FC20
ATAN = 0x80070B50
RETURN = 0x80010000


def signed(value):
    value &= 0xFFFFFFFF
    return value if value < 0x80000000 else value - 0x100000000


def short(value):
    return ((value + 32768) & 65535) - 32768


def check_movement(machines, rng):
    inputs = [
        (forward, side, angle)
        for forward, side in ((0, 0), (4096, 0), (0, 4096), (-32768, 32767))
        for angle in (-32768, -4096, -2048, -1, 0, 1024, 2048, 4095, 32767)
    ]
    inputs += [
        tuple(rng.randrange(-32768, 32768) for _ in range(3)) for _ in range(300)
    ]
    for forward, side, angle in inputs:
        sine = short(-machines[0].call(SIN, angle))
        cosine = short(-machines[0].call(COS, angle))
        expected = struct.pack(
            "<4h",
            short(signed(sine * forward - cosine * side) >> 12),
            -23456,
            short(signed(cosine * forward + sine * side) >> 12),
            0x4321,
        )
        for machine in machines:
            machine.cpu.mem_write(
                0x1F0000, struct.pack("<4h", 111, -23456, 222, 0x4321)
            )
            machine.call(MOVE_SPEED, 0x801F0000, forward, side, angle)
            if machine.cpu.mem_read(0x1F0000, 8) != expected:
                raise ValueError(
                    f"movement speed/untouched fields differ: {forward, side, angle}"
                )
    directions = [
        (dx, dz, rotation)
        for dx, dz in ((0, 0), (0, 4096), (4096, 0), (-4096, 0), (0, -4096))
        for rotation in (
            -0x80000000,
            -32768,
            -2048,
            -1,
            0,
            2048,
            4096,
            32767,
            0x7FFFFFFF,
        )
    ]
    directions += [
        (
            rng.randrange(-32768, 32768),
            rng.randrange(-32768, 32768),
            rng.randrange(-100000, 100000),
        )
        for _ in range(300)
    ]
    for dx, dz, rotation in directions:
        difference = signed(machines[0].call(ATAN, dx, dz) + 2048 - rotation)
        folded = short(difference)
        if folded > 2048:
            folded = short(difference - 4096)
        elif folded <= -2048:
            folded = short(difference + 4096)
        for machine in machines:
            if machine.call(DIRECTION, dx, dz, rotation) != folded:
                raise ValueError(f"relative direction differs: {dx, dz, rotation}")
    return len(inputs), len(directions)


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

    def call(self, address, *arguments, instruction_limit=100000):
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
        cpu.emu_start(address, RETURN, count=instruction_limit)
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
    movement, directions = check_movement(machines, rng)
    print(
        f"Geometry: {len(vectors)} length, {len(pairs)} cosine, {movement} movement and "
        f"{directions} direction cases pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    check()
