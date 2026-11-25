#!/usr/bin/env python3
"""Check T2 scalar geometry edges against original instructions and rebuilt C.

The bounded Unicorn/GTE leading-zero hook follows the PC port's existing
private/tenchu2-campaign-20261108/math-oracle.py. This is an isolated instruction
check, not an input replay, GTE renderer or ordinary-play validation.
"""

import hashlib
import itertools
import json
from pathlib import Path
import random
import struct

import unicorn
from unicorn import mips_const as mips

from gte_matrix import BODIES as SDK_MATRIX_BODIES, matrix_cop2

ROOT = Path(__file__).resolve().parent.parent
LENGTH = 0x8005EEC0
MAP_LENGTH = 0x8004B46C
COSINE = 0x8005EF90
SQRT = 0x8006FCC0
MOVE_SPEED = 0x8002F2AC
DIRECTION = 0x8002F4AC
DISTANCE_DIRECTION = 0x8002F50C
SIN = 0x8006FB50
COS = 0x8006FC20
ATAN = 0x80070B50
RETURN = 0x80010000
SOURCE_ARENA = 0x81000000
SOURCE_CAPACITY = 0x100000
# Complete, reviewed GAME/TRIAL SDK bodies. Public vector entries contain only
# CPU instructions; their shared helper owns the SQR/GPF transfers.
SDK_MATH_BODIES = {
    0x8006FCC0: ("root", 132),
    0x8006FD50: ("inverse", 140),
    0x8006FE50: ("normal", 192),
    0x80062030: ("root", 132),
    0x800620C0: ("inverse", 140),
    0x800621C0: ("normal", 192),
}


def memory_address(address):
    """Preserve scratchpad/source storage alongside the fixture's RAM aliases."""
    physical = address & 0x1FFFFFFF
    source = SOURCE_ARENA & 0x1FFFFFFF
    return (
        physical
        if source <= physical < source + SOURCE_CAPACITY
        or 0x1F800000 <= physical < 0x1F800400
        else address & 0x1FFFFF
    )


def signed(value):
    value &= 0xFFFFFFFF
    return value if value < 0x80000000 else value - 0x100000000


def short(value):
    return ((value + 32768) & 65535) - 32768


def check_clamp(original, rebuilt):
    from build import compile_fixture

    entry, source = 0x8002F604, 0x801F0000
    code = compile_fixture(ROOT / "nonmatching/game.exe/clamp_int.c", source)
    machines = [Machine(original), Machine(rebuilt), Machine(original)]
    machines[2].cpu.mem_write(source & 0x1FFFFF, code)
    writes = []

    def on_write(cpu, access, address, size, value, data):
        writes.append((address, size, value))

    for machine in machines:
        machine.cpu.hook_add(unicorn.UC_HOOK_MEM_WRITE, on_write)
    edges = (
        -2147483648,
        -2147483647,
        -65536,
        -512,
        -1,
        0,
        1,
        255,
        512,
        65535,
        2147483646,
        2147483647,
    )
    cases = list(itertools.product(edges, repeat=3))
    rng = random.Random(entry)
    cases += [tuple(rng.getrandbits(32) for _ in range(3)) for _ in range(1024)]
    registers = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]
    saved = [0x12340000 + i * 17 for i in range(len(registers))]
    for minimum, maximum, value in cases:
        from_minimum = signed(value - minimum)
        to_maximum = signed(maximum - value)
        expected = signed(
            minimum if from_minimum <= 0 else maximum if to_maximum <= 0 else value
        )
        for i, machine in enumerate(machines):
            for register, initial in zip(registers, saved):
                machine.cpu.reg_write(register, initial)
            actual = machine.call(source if i == 2 else entry, minimum, maximum, value)
            if actual != expected:
                raise ValueError(
                    f"wrapped clamp differs: {minimum, maximum, value}; {actual} != {expected}"
                )
            if (
                machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
                or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != 0x8008E464
                or [machine.cpu.reg_read(register) for register in registers] != saved
                or writes
            ):
                raise ValueError("clamp changed memory or failed returning ABI")
    return len(cases)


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


def check_distance_direction(machines):
    pairs = [
        (0, 0),
        (3, 4),
        (-3, -4),
        (1000, 0),
        (32766, 32766),
        (32767, 0),
        (-32767, 0),
        (0, -32768),
        (-2147483648, 1000),
        (2147483647, -2147483648),
    ]
    rotations = (-32768, -2048, -1, 0, 2048, 32767, 0x10000, 0x18000, 0x7FFFFFFF)
    base = 0x801F0000
    saved = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]
    saved_values = [0x12340000 + i * 17 for i in range(len(saved))]
    count = 0
    for dx, dz in pairs:
        saturated = signed(abs(dx)) >= 32767 or signed(abs(dz)) >= 32767
        square = (dx * dx + dz * dz) & 0xFFFFFFFF
        distance = 32767 if saturated else machines[0].call(SQRT, square)
        for rotation in rotations:
            angle = signed(machines[0].call(ATAN, dx, dz) + 2048 - short(rotation))
            direction = short(angle)
            if direction > 2048:
                direction = short(angle - 4096)
            elif direction <= -2048:
                direction = short(angle + 4096)
            for x, z in ((0, 0), (2147483647, -2147483648)):
                before = bytearray((i * 29 + 71) & 255 for i in range(96))
                struct.pack_into("<4i", before, 8, x, -123456, z, 17)
                struct.pack_into(
                    "<4i", before, 40, signed(x + dx), 654321, signed(z + dz), -19
                )
                # Aliased outputs must not alter the already sampled X/Z deltas.
                for output in (72, 8, 16, 40, 48):
                    expected = bytearray(before)
                    struct.pack_into("<h", expected, output, direction)
                    for machine in machines:
                        machine.cpu.mem_write(base & 0x1FFFFF, bytes(before))
                        for register, value in zip(saved, saved_values):
                            machine.cpu.reg_write(register, value)
                        actual = machine.call(
                            DISTANCE_DIRECTION,
                            base + 8,
                            base + 40,
                            rotation,
                            base + output,
                        )
                        if (
                            actual != distance
                            or machine.sqrt_inputs != ([] if saturated else [square])
                            or machine.cpu.mem_read(base & 0x1FFFFF, 96) != expected
                        ):
                            raise ValueError(
                                f"distance/direction, bounds or alias differs: {dx, dz, rotation, x, z, output}"
                            )
                        if (
                            machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
                            or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != 0x8008E464
                            or [machine.cpu.reg_read(r) for r in saved] != saved_values
                        ):
                            raise ValueError(
                                "distance/direction did not restore the ABI"
                            )
                    count += 1

    # abs(INT_MIN) stays negative in ratan2, selecting a zero denominator when
    # the other axis is zero. Stop at the SDK's explicit BREAK 7 instruction.
    class SDKArithmeticTrap(Exception):
        pass

    def arithmetic_trap(cpu, address, size, data):
        raise SDKArithmeticTrap(address)

    hooks = [
        [
            machine.cpu.hook_add(
                unicorn.UC_HOOK_CODE, arithmetic_trap, begin=entry, end=entry
            )
            for entry in (0x80070BE0, 0x80070C68)
        ]
        for machine in machines
    ]
    try:
        for dx, dz, trap in (
            (-2147483648, 0, 0x80070BE0),
            (0, -2147483648, 0x80070C68),
        ):
            for rotation in (0, 32767, 0x18000):
                for x, z in ((0, 0), (2147483647, -2147483648)):
                    before = bytearray(b"\x5a" * 96)
                    struct.pack_into("<4i", before, 8, x, -123456, z, 17)
                    struct.pack_into(
                        "<4i", before, 40, signed(x + dx), 654321, signed(z + dz), -19
                    )
                    for output in (72, 8):
                        for machine in machines:
                            machine.cpu.mem_write(base & 0x1FFFFF, bytes(before))
                            try:
                                machine.call(
                                    DISTANCE_DIRECTION,
                                    base + 8,
                                    base + 40,
                                    rotation,
                                    base + output,
                                )
                            except SDKArithmeticTrap as failure:
                                if failure.args != (trap,):
                                    raise ValueError(
                                        "unexpected SDK division trap"
                                    ) from failure
                            else:
                                raise ValueError(
                                    "distance/direction bypassed SDK division trap"
                                )
                            if (
                                machine.sqrt_inputs
                                or machine.cpu.mem_read(base & 0x1FFFFF, 96) != before
                            ):
                                raise ValueError(
                                    "distance/direction wrote before the SDK trap"
                                )
                        count += 1
    finally:
        for machine, handles in zip(machines, hooks):
            for handle in handles:
                machine.cpu.hook_del(handle)
    return count


class Machine:
    def __init__(self, image, *, gp=0x8008E464, sqrt_address=SQRT):
        self.gp = gp
        self.sqrt_address = sqrt_address
        self.cpu = unicorn.Uc(
            unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN
        )
        self.cpu.mem_map(0, 0x200000)
        self.cpu.mem_write(0x12000, image[2048:])
        self.source_mapped = False
        self.math_sources = {}
        self.gte = [0] * 32
        self.gte_data = self.gte
        self.gte_control = [0] * 32
        self.sqrt_inputs = []
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE,
            self.sqrt_hook,
            begin=sqrt_address,
            end=sqrt_address + 0x7C,
        )

    def load_source(self, address, code, entries=()):
        physical = address & 0x1FFFFFFF
        source = SOURCE_ARENA & 0x1FFFFFFF
        if source <= physical < source + SOURCE_CAPACITY:
            if physical + len(code) > source + SOURCE_CAPACITY:
                raise ValueError("independent source exceeds its fixture arena")
            if not self.source_mapped:
                self.cpu.mem_map(source, SOURCE_CAPACITY)
                self.source_mapped = True
        elif not 0 <= physical <= 0x200000 - len(code):
            raise ValueError("independent source is outside fixture code/RAM storage")
        self.cpu.mem_write(physical, code)
        # Explicit original-entry metadata identifies relocated SDK math. This
        # does not inspect arbitrary source bytes or replace a function result.
        for original, offset in entries:
            if original in SDK_MATRIX_BODIES:
                kind, size = "matrix", SDK_MATRIX_BODIES[original]
            elif original in SDK_MATH_BODIES:
                kind, size = SDK_MATH_BODIES[original]
            else:
                continue
            if not 0 <= offset <= len(code) - size:
                raise ValueError("relocated SDK math body exceeds its source span")
            entry = address + offset
            if original in self.math_sources:
                if self.math_sources[original] != entry:
                    raise ValueError("SDK math source entry was loaded twice")
                continue
            self.math_sources[original] = entry
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                self.source_math_hook,
                (kind, entry, original),
                begin=entry,
                end=entry + size - 4,
            )

    def source_math_hook(self, cpu, address, size, data):
        kind, entry, original = data
        if kind == "matrix":
            matrix_cop2(self, cpu, address, size, None)
            return
        if kind != "normal":
            if kind == "root" and address == entry:
                self.sqrt_inputs.append(cpu.reg_read(mips.UC_MIPS_REG_A0))
            Machine.sqrt_hook(self, cpu, address, size, None)
            return
        # Existing aiming/projectile fixtures record the last normalization
        # instruction before an actual CPU overflow. Keep that observation in
        # retail coordinates without changing the executed instruction or PC.
        self.normal_address = original + address - entry
        instruction = struct.unpack("<I", cpu.mem_read(memory_address(address), 4))[0]
        if instruction >> 26 != 0x12:
            return
        rs, rt, rd = ((instruction >> shift) & 31 for shift in (21, 16, 11))
        if rs == 4:
            value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            if rd == 30:
                self.gte[31] = (
                    32
                    - (value if value < 0x80000000 else value ^ 0xFFFFFFFF).bit_length()
                )
            elif rd in (8, 9, 10, 11):
                self.gte[rd] = short(value)
            else:
                raise ValueError("unexpected relocated normalization transfer")
        elif rs == 0:
            cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.gte[rd] & 0xFFFFFFFF)
        elif instruction in (0x4AA00428, 0x4B90003D):
            # Preserve HeightMachine.normal's existing bounded MAC model.
            for index in range(3):
                self.gte[25 + index] = signed(
                    self.gte[9 + index] ** 2
                    if instruction == 0x4AA00428
                    else self.gte[8] * self.gte[9 + index]
                )
        else:
            raise ValueError("unsupported relocated normalization COP2 operation")
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def sqrt_hook(self, cpu, address, size, data):
        if address in self.math_sources:
            # The explicit source redirect will enter its own arithmetic hook.
            return
        if address == self.sqrt_address:
            self.sqrt_inputs.append(cpu.reg_read(mips.UC_MIPS_REG_A0))
        instruction = struct.unpack("<I", cpu.mem_read(memory_address(address), 4))[0]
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
        cpu.reg_write(mips.UC_MIPS_REG_GP, self.gp)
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
    print(
        f"Wrapped clamp: {check_clamp(original, rebuilt)} cases pass retail/rebuilt/independent draft; returns, no memory writes and ABI",
        flush=True,
    )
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
        for entry in (LENGTH, MAP_LENGTH):
            for machine in machines:
                actual = machine.call(entry, *vector)
                if actual != expected or machine.sqrt_inputs != [square]:
                    raise ValueError(
                        f"length edge mismatch at {entry:#x}: {vector}, {actual}, {expected}, {machine.sqrt_inputs}"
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
    distance_directions = check_distance_direction(machines)
    print(
        f"Geometry: {len(vectors)} length cases at each of two entries, {len(pairs)} cosine, {movement} movement and "
        f"{directions} direction and {distance_directions} distance/direction cases "
        "pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    check()
