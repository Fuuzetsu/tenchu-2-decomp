#!/usr/bin/env python3
"""Check model fragments with owned geometry, heap, pool and GPU packet state.

Actual allocation, RNG, normalization, matrix stack/rotation/multiplication and
packet accessors execute. The existing bounded COP2 model is extended for the
SDK cross product and matrix multiply; camera composition/projection are supplied
boundaries. These checks establish neither rendered output nor ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_idle import next_random
from check_actor_setup import read
from check_effect_pool import expect_unlink, patch, run, verify, word
from check_geometry import ROOT, short, signed
from check_gpu_packets import integer, link
from check_gpu_packets import MAIN_SYMBOLS as PACKET_SYMBOLS
from check_gpu_packets import setup as packet_setup
from check_graphics import get, put
from check_memory import BASE, expect_layout
from check_memory import MAIN_SYMBOLS as MEMORY_SYMBOLS
from check_model_draw import GET_LS, SET_LS
from check_models import IDENTITY_MATRIX
from check_motion import MotionMachine
from check_sprite_effects import divide
from check_sprite_spawns import half, random15
from check_terrain_height import HeightMachine
from check_water_effects import WaterMachine, construct, peek, prepare
from check_water_effects import MAIN_SYMBOLS as WATER_SYMBOLS

CREATE, UPDATE, INIT, DRAW = 0x80045A84, 0x80045B30, 0x80045B98, 0x80046250
NORMAL, CROSS, ROTATE, MULTIPLY = 0x8006FDF0, 0x80070D00, 0x800709B0, 0x80070150
PUSH, POP, TRIPLE, QUADRUPLE = 0x80070000, 0x800700A4, 0x80070340, 0x800703D0
MATRIX_STACK, IDENTITY = 0x80088CD4, 0x80083D24
MODEL, HEADER, FACES, BOUNDS, VELOCITY = (
    0x80110008,
    0x80110108,
    0x80111008,
    0x80112008,
    0x80112108,
)
SYSTEM, MATH_INPUT = BASE + 8, 0x801C0008
SYSTEM_SIZE, CAPACITY = 8196, 10000
DRAFT = 0x801A0000

MAIN_SYMBOLS = {
    **WATER_SYMBOLS,
    **MEMORY_SYMBOLS,
    **PACKET_SYMBOLS,
    "CreateFragmentEffect": CREATE,
    "DrawFragmentEffect": UPDATE,
    "CreateModelFragments": INIT,
    "DrawModelFragments": DRAW,
    "VectorNormal": NORMAL,
    "OuterProduct12": CROSS,
    "RotMatrixX": ROTATE,
    "MulMatrix": MULTIPLY,
    "PushMatrix": PUSH,
    "PopMatrix": POP,
    "RotTransPers3": TRIPLE,
    "RotTransPers4": QUADRUPLE,
    "SDKMatrixStack": MATRIX_STACK,
    "IdentityMatrix": IDENTITY,
    "GsGetLs": GET_LS,
    "GsSetLsMatrix": SET_LS,
}


class ZeroFaces(Exception):
    pass


class FragmentMachine(WaterMachine):
    normal = HeightMachine.normal

    def __init__(
        self, image, draft=None, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()
    ):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.gte_control = [0] * 32
        self.gte_data = self.gte
        self.projections = []
        self.projection_index = 0
        if draft is not None:
            put(self, DRAFT, draft)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                self.redirect_draft,
                begin=symbols["CreateModelFragments"],
                end=symbols["CreateModelFragments"],
            )
            for offset in range(0, len(draft), 4):
                if struct.unpack_from("<I", draft, offset)[0] == 0x0007000D:
                    self.cpu.hook_add(
                        unicorn.UC_HOOK_CODE,
                        self.zero_faces,
                        begin=DRAFT + offset,
                        end=DRAFT + offset,
                    )
        normal = symbols["VectorNormal"]
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=normal, end=normal + 0x11C
        )
        for begin, end in (
            (symbols["PushMatrix"], symbols["MulMatrix"] + 0x10C),
            (symbols["OuterProduct12"], symbols["OuterProduct12"] + 0x58),
        ):
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.cop2, begin=begin, end=end)
        self.zero_faces_address = symbols["CreateModelFragments"] + 0x620
        self.fragment_entries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in (
                "valloc",
                "vfree",
                "PushMatrix",
                "PopMatrix",
                "VectorNormal",
                "OuterProduct12",
                "RotMatrixX",
                "MulMatrix",
                "GsGetLs",
                "GsSetLsMatrix",
                "RotTransPers3",
                "RotTransPers4",
                "GsGetWorkBase",
                "GsSetWorkBase",
            )
        }
        self.fragment_entries[self.zero_faces_address] = self.zero_faces_address
        for entry in self.fragment_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def redirect_draft(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, DRAFT)

    def zero_faces(self, cpu, address, size, data):
        raise ZeroFaces()

    def source_math_hook(self, cpu, address, size, data):
        # Preserve this recorder's raw control-word convention on both lanes.
        # The shared numerical model narrows RT33; this older fixture retains
        # its upper bits and compares the full saved/restored control bank.
        if data[0] == "matrix":
            self.cop2(cpu, address, size, None)
        else:
            super().source_math_hook(cpu, address, size, data)

    def call(self, address, *arguments):
        # These routines have a fifth o32 argument; preserve its stack slot.
        for index, value in enumerate(arguments[4:]):
            put(self, 0x801FF010 + index * 4, struct.pack("<I", value & 0xFFFFFFFF))
        return super().call(address, *arguments, instruction_limit=300000)

    def observe(self, cpu, address, size, data):
        if (
            self.pool_entries.get(address) == "memset"
            and cpu.reg_read(mips.UC_MIPS_REG_A2) == 80
        ):
            self.events.append(("clear_coordinate", cpu.reg_read(mips.UC_MIPS_REG_A1)))
        else:
            super().observe(cpu, address, size, data)

    def cop2(self, cpu, address, size, data):
        instruction = read(self, address, "<I")[0]
        opcode = instruction >> 26
        rs, rt, rd = ((instruction >> shift) & 31 for shift in (21, 16, 11))
        if opcode == 0x3A:
            target = cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            put(self, target, struct.pack("<I", self.gte_data[rt] & 0xFFFFFFFF))
        elif opcode == 0x12 and rs == 2:
            cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.gte_control[rd])
        elif opcode == 0x12 and rs == 4:
            self.gte_data[rd] = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
        elif instruction == 0x4B78000C:
            first = [short(self.gte_control[i]) for i in (0, 2, 4)]
            second = [short(self.gte_data[i]) for i in (9, 10, 11)]
            for i, value in enumerate(cross(first, second)):
                self.gte_data[25 + i] = value
                self.gte_data[9 + i] = max(-32768, min(32767, value))
        else:
            MotionMachine.cop2(self, cpu, address, size, data)
            if instruction == 0x4A486012:
                for i in range(3):
                    self.gte_data[9 + i] = max(
                        -32768, min(32767, signed(self.gte_data[25 + i]))
                    )
            return
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def boundary(self, cpu, address, size, data):
        address = self.fragment_entries[address]
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address == self.zero_faces_address:
            raise ZeroFaces()
        if address in (self.symbols["valloc"], self.symbols["vfree"]):
            self.events.append(
                (
                    "allocate_heap" if address == self.symbols["valloc"] else "free",
                    args[0],
                )
            )
        elif address in (self.symbols["PushMatrix"], self.symbols["PopMatrix"]):
            self.events.append(
                ("push" if address == self.symbols["PushMatrix"] else "pop",)
            )
        elif address == self.symbols["VectorNormal"]:
            self.events.append(("normal", read(self, args[0], "<3i")))
        elif address == self.symbols["OuterProduct12"]:
            self.events.append(
                ("cross", read(self, args[0], "<3i"), read(self, args[1], "<3i"))
            )
        elif address in (self.symbols["RotMatrixX"], self.symbols["MulMatrix"]):
            self.events.append(
                ("rotate", signed(args[0]), get(self, args[1], 32))
                if address == self.symbols["RotMatrixX"]
                else ("multiply", get(self, args[0], 32), get(self, args[1], 32))
            )
        elif address in (self.symbols["GsGetWorkBase"], self.symbols["GsSetWorkBase"]):
            self.events.append(
                ("get", read(self, self.symbols["SDKWorkBase"], "<I")[0])
                if address == self.symbols["GsGetWorkBase"]
                else ("set", args[0], read(self, self.symbols["SDKWorkBase"], "<I")[0])
            )
        elif address == self.symbols["GsGetLs"]:
            self.events.append(("coordinate", get(self, args[0], 80)))
            put(self, args[1], get(self, args[0] + 4, 32))
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
        elif address == self.symbols["GsSetLsMatrix"]:
            self.events.append(("set_matrix", get(self, args[0], 32)))
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
        else:
            count = 3 if address == self.symbols["RotTransPers3"] else 4
            tail = read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<6I")
            inputs = args[:count]
            outputs = ([args[3]] + list(tail[:2])) if count == 3 else list(tail[:4])
            unused = tail[2:4] if count == 3 else tail[4:6]
            if unused != (0, 0):
                raise ValueError("fragment projection acquired optional outputs")
            self.events.append(("project", tuple(get(self, p, 8) for p in inputs)))
            xy, depth = self.projections[self.projection_index]
            self.projection_index += 1
            for target, point in zip(outputs, xy[:count], strict=True):
                put(self, target, struct.pack("<2h", *point))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def cross(a, b):
    a, b = tuple(map(short, a)), tuple(map(short, b))
    return tuple((a[j] * b[k] - a[k] * b[j]) >> 12 for j, k in ((1, 2), (2, 0), (0, 1)))


def normalize(machine, vector, symbols=MAIN_SYMBOLS):
    put(machine, MATH_INPUT, struct.pack("<4i", *vector, 0))
    machine.call(symbols["VectorNormal"], MATH_INPUT, MATH_INPUT)
    return read(machine, MATH_INPUT, "<3i")


def setup(
    machines,
    seed=1,
    active_count=0,
    face_count=7,
    velocity=(0, -4096, 0),
    symbols=MAIN_SYMBOLS,
):
    expected, active = prepare(
        machines, active_count, (0, 0, 0, 0), seed, symbols=symbols
    )
    for base, size in (
        (symbols["MemoryBase"] - 8, CAPACITY * 4 + 24),
        (symbols["LastAllocation"] - 8, 20),
        (MODEL - 8, 32),
        (HEADER - 8, 48),
        (FACES - 8, 64 * 28 + 16),
        (BOUNDS - 8, 48),
        (VELOCITY - 8, 32),
        (symbols["IdentityMatrix"] - 8, 48),
    ):
        expected[base] = bytearray((i * 23 + 67) & 255 for i in range(size))
    patch(expected, symbols["MemoryBase"], struct.pack("<II", 0, CAPACITY))
    word(expected, symbols["LastAllocation"], (symbols["MemoryBase"] + 8))
    word(expected, MODEL, HEADER)
    word(expected, HEADER + 12, FACES)
    half(expected, HEADER + 10, face_count)
    patch(
        expected,
        BOUNDS,
        struct.pack("<8i", 0x7FFFFF00, -500, -0x7FFFFF00, 19, 8193, -32769, 65537, 23),
    )
    patch(expected, VELOCITY, struct.pack("<4i", *velocity, -911))
    patch(expected, symbols["IdentityMatrix"], IDENTITY_MATRIX)
    for machine in machines:
        for base, data in expected.items():
            put(machine, base, bytes(data))
        put(machine, symbols["SDKMatrixStack"], bytes(4))
        machine.gte_control[:] = [0x12340000 + i * 101 for i in range(32)]
        machine.projection_index = 0
    return expected, active


def allocate(expected, symbols=MAIN_SYMBOLS):
    split = (symbols["MemoryBase"] + 8) + SYSTEM_SIZE
    patch(
        expected,
        symbols["MemoryBase"],
        struct.pack("<II", split, 0x80000000 | (SYSTEM_SIZE // 4)),
    )
    patch(expected, split, struct.pack("<II", 0, CAPACITY - SYSTEM_SIZE // 4 - 2))


def initialize(expected, speed, gravity, events, math_machine, symbols=MAIN_SYMBOLS):
    events.extend([("allocate_heap", SYSTEM_SIZE), ("push",)])
    allocate(expected, symbols=symbols)
    half(expected, (symbols["MemoryBase"] + 8), 64)
    half(expected, (symbols["MemoryBase"] + 8) + 2, gravity)
    bounds = struct.unpack("<8i", peek(expected, BOUNDS, 32))
    velocity = struct.unpack("<3i", peek(expected, VELOCITY, 12))
    face_count = struct.unpack("<h", peek(expected, HEADER + 10, 2))[0]
    face, threshold = 0, 64
    for i in range(64):
        at, source = (symbols["MemoryBase"] + 8) + 4 + i * 128, FACES + face * 28
        texture = peek(expected, source, 28)
        word(expected, at, 0)
        patch(expected, at + 0x4F, b"\x09")
        patch(expected, at + 0x53, b"\x34")
        for start, end in ((4, 6), (5, 7), (6, 8), (7, 9), (8, 4), (9, 5)):
            t = random15(expected, events, symbols=symbols) & 255
            uv = texture[start] + ((texture[end] - texture[start]) * t >> 8)
            patch(expected, at + 0x58, bytes([uv & 255]))
        for j in range(3):
            patch(expected, at + 0x50 + j * 12, bytes([texture[12 + j * 2]]) * 3)
        patch(expected, at + 0x66, texture[2:4])
        patch(expected, at + 0x5A, texture[:2])
        patch(expected, at + 4, peek(expected, symbols["IdentityMatrix"], 32))
        grid = (
            (i & 7) * 2 + 1,
            random15(expected, events, symbols=symbols) & 15,
            (i >> 2) | 1,
        )
        for axis in range(3):
            word(
                expected,
                at + 24 + axis * 4,
                bounds[axis] + (signed(bounds[4 + axis] * grid[axis]) >> 4),
            )
        points = [
            [
                (random15(expected, events, symbols=symbols) & 511) - 256,
                0,
                (random15(expected, events, symbols=symbols) & 511) - 256,
            ]
            for _ in range(3)
        ]
        middle = [divide(sum(point[axis] for point in points), 3) for axis in (0, 2)]
        for j, point in enumerate(points):
            patch(
                expected,
                at + 36 + j * 8,
                struct.pack("<3h", point[0] - middle[0], 0, point[2] - middle[1]),
            )
        direction = tuple(
            signed(value + (random15(expected, events, symbols=symbols) & 1023) - 512)
            for value in velocity
        )
        events.append(("normal", direction))
        direction = normalize(math_machine, direction, symbols=symbols)
        up = (
            (0, 0, -direction[1])
            if direction[0] == direction[2] == 0
            else (0, -4096, 0)
        )
        events.extend([("cross", up, direction), ("normal", cross(up, direction))])
        right = normalize(math_machine, cross(up, direction), symbols=symbols)
        events.extend(
            [("cross", direction, right), ("normal", cross(direction, right))]
        )
        up = normalize(math_machine, cross(direction, right), symbols=symbols)
        patch(
            expected, at + 4, struct.pack("<9h", *map(short, (*right, *up, *direction)))
        )
        patch(
            expected,
            at + 68,
            struct.pack(
                "<4h", *(short(signed(v * short(speed)) >> 12) for v in direction), -22
            ),
        )
        if not face_count:
            raise ZeroFaces()
        if divide(threshold, face_count) < i:
            face += 1
            threshold += 64
    events.append(("pop",))


def check_construction(machines, math_machine, symbols=MAIN_SYMBOLS):
    count = 0
    cases = [
        (seed, faces, speed, gravity)
        for seed, faces, speed, gravity in (
            (1, 1, 64, 5),
            (0, 2, -1, -5),
            (0xFFFFFFFF, 3, 0, 0),
            (7, 7, 32767, 32767),
            (29, 63, -32768, -32768),
            (1, 64, 65537, 65535),
            (19, 65, 211, 13),
            (123, 32767, 57, 91),
            (1, -1, 25, -9),
            (7, -32768, -32, 71),
            (1, 0, 64, 5),
        )
    ]
    cases = [(*case, (0, -4096, 0)) for case in cases]
    seed, samples = 1, []
    for _ in range(16):
        seed, value = next_random(seed)
        samples.append(value)
    for y in (-4096, 0, 4096):
        vertical = tuple(
            target - (value & 1023) + 512
            for target, value in zip((0, y, 0), samples[-3:], strict=True)
        )
        cases.append((1, 7, 64, 5, vertical))
    for seed, faces, speed, gravity, velocity in cases:
        for initial in (0, 61, 62):
            expected, active = setup(
                machines, seed, initial, faces, velocity, symbols=symbols
            )
            events = []
            record = construct(expected, active, 10, 11, events, symbols=symbols)
            try:
                initialize(
                    expected, speed, gravity, events, math_machine, symbols=symbols
                )
                word(expected, record + 32, (symbols["MemoryBase"] + 8))
            except ZeroFaces:
                pass
            for machine in machines:
                machine.events.clear()
                try:
                    result = machine.checked_call(
                        symbols["CreateFragmentEffect"],
                        MODEL,
                        BOUNDS,
                        VELOCITY,
                        speed,
                        gravity,
                    )
                    if not faces or (result & 0xFFFFFFFF) != record + 12:
                        raise ValueError("fragment construction result/trap differs")
                except ZeroFaces:
                    if faces:
                        raise
                if machine.events != events:
                    mismatch = next(
                        (
                            i
                            for i, pair in enumerate(zip(machine.events, events))
                            if pair[0] != pair[1]
                        ),
                        min(len(machine.events), len(events)),
                    )
                    raise ValueError(
                        f"fragment construction sequence differs at {mismatch}: {machine.events[mismatch : mismatch + 2]} != {events[mismatch : mismatch + 2]}"
                    )
                expect_layout(
                    machine, [(2049, True), (CAPACITY - 2051, False)], symbols=symbols
                )
                if faces and (
                    read(machine, symbols["SDKMatrixStack"], "<I")[0] != 0
                    or machine.gte_control[:8]
                    != [0x12340000 + i * 101 for i in range(8)]
                ):
                    raise ValueError(
                        "fragment construction failed to restore the matrix stack"
                    )
            verify(machines, expected)
            count += 1
    return count


def rotation_x(matrix, angle, math_machine, symbols=MAIN_SYMBOLS):
    sine = math_machine.call(symbols["rsin"], angle)
    cosine = math_machine.call(symbols["rcos"], angle)
    values = list(struct.unpack("<9h", matrix[:18]))
    result = bytearray(matrix)
    for j in range(3):
        y, z = values[3 + j], values[6 + j]
        struct.pack_into(
            "<h", result, 6 + j * 2, short(signed(cosine * y - sine * z) >> 12)
        )
        struct.pack_into(
            "<h", result, 12 + j * 2, short(signed(sine * y + cosine * z) >> 12)
        )
    return bytes(result)


def multiply(matrix, right):
    a, b = struct.unpack("<9h", matrix[:18]), struct.unpack("<9h", right[:18])
    values = [
        max(
            -32768, min(32767, sum(a[i * 3 + k] * b[k * 3 + j] for k in range(3)) >> 12)
        )
        for i in range(3)
        for j in range(3)
    ]
    # SDK's final swc2 writes the signed IR3 word, including matrix padding.
    return struct.pack("<8hi", *values[:8], values[8]) + matrix[20:]


def draw(expected, velocity, projections, events, math_machine, symbols=MAIN_SYMBOLS):
    count, gravity = struct.unpack(
        "<2h", peek(expected, (symbols["MemoryBase"] + 8), 4)
    )
    events.append(("clear_coordinate", 0))
    rotation = IDENTITY_MATRIX
    for i in range(max(0, count)):
        at = (symbols["MemoryBase"] + 8) + 4 + i * 128
        matrix = peek(expected, at + 4, 32)
        events.extend(
            [("coordinate", bytes(4) + matrix + bytes(44)), ("set_matrix", matrix)]
        )
        quad = integer(expected, at) != 0
        corners = 4 if quad else 3
        events.append(
            (
                "project",
                tuple(peek(expected, at + 36 + j * 8, 8) for j in range(corners)),
            )
        )
        xy, depth = projections[i]
        for j in range(corners):
            patch(expected, at + 84 + j * 12, struct.pack("<2h", *xy[j]))
        if depth < 8192:
            work, size = integer(expected, symbols["SDKWorkBase"]), 52 if quad else 40
            events.append(("get", work))
            for offset in range(0, size, 16):
                patch(
                    expected,
                    work + offset,
                    peek(expected, at + 76 + offset, min(16, size - offset)),
                )
            link(expected, work, depth >> 2)
            events.append(("set", work + size, work))
            word(expected, symbols["SDKWorkBase"], work + size)
        vx, vy, vz, spin = struct.unpack("<4h", peek(expected, at + 68, 8))
        events.append(("rotate", -spin, rotation))
        rotation = rotation_x(rotation, -spin, math_machine, symbols=symbols)
        events.append(("multiply", matrix, rotation))
        patch(expected, at + 4, multiply(matrix, rotation))
        for axis, delta in enumerate((vx, vy, vz)):
            word(
                expected,
                at + 24 + axis * 4,
                integer(expected, at + 24 + axis * 4)
                + delta
                + struct.unpack("<i", peek(expected, velocity + axis * 4, 4))[0],
            )
        half(expected, at + 70, vy + gravity)


def expected_update(
    expected, active, record, projections, events, math_machine, symbols=MAIN_SYMBOLS
):
    draw(expected, record + 16, projections, events, math_machine, symbols)
    age = signed(integer(expected, record + 12))
    word(expected, record + 12, age + 1)
    if age > 60:
        events.append(("free", symbols["MemoryBase"] + 8))
        patch(expected, symbols["MemoryBase"], struct.pack("<II", 0, CAPACITY))
        expect_unlink(expected, active, record, len(active) - 1, symbols)
        events.append(("remove", record))


def check_drawing(machines, math_machine, symbols=MAIN_SYMBOLS):
    checked = 0
    for count, raw, age, spin in itertools.product(
        (-1, 0, 1, 3),
        (-4, 0, 8191, 8192, 8193),
        (-1, 60, 61, 0x7FFFFFFF),
        (-32768, -22, 32767),
    ):
        expected, active = setup(machines, symbols=symbols)
        expected.update(packet_setup(machines, symbols=symbols))
        events = []
        record = construct(expected, active, 10, 11, [], symbols=symbols)
        allocate(expected, symbols=symbols)
        word(expected, record + 12, age)
        word(expected, record + 32, (symbols["MemoryBase"] + 8))
        patch(
            expected, record + 16, struct.pack("<4i", 0x7FFFFFFF, -0x7FFFFFFF, -17, 123)
        )
        half(expected, (symbols["MemoryBase"] + 8), count)
        half(expected, (symbols["MemoryBase"] + 8) + 2, 32767)
        for i in range(max(0, count)):
            at = (symbols["MemoryBase"] + 8) + 4 + i * 128
            word(expected, at, (0, 1, -1)[i % 3])
            patch(
                expected,
                at + 4,
                struct.pack(
                    "<9h2x3i",
                    4096,
                    -17,
                    29,
                    31,
                    4096,
                    -43,
                    47,
                    53,
                    4096,
                    0x7FFFFFFF,
                    -0x7FFFFFFF,
                    -999,
                ),
            )
            patch(
                expected,
                at + 68,
                struct.pack("<4h", 32767, -32768, -1, short(spin + i)),
            )
        projections = [
            (((17, -31), (-32768, 32767), (81, -97), (-101, 113)), raw)
            for _ in range(max(0, count))
        ]
        for machine in machines:
            for base, data in expected.items():
                put(machine, base, bytes(data))
            machine.projections = projections
        expected_update(
            expected, active, record, projections, events, math_machine, symbols
        )
        run(machines, expected, symbols["DrawFragmentEffect"], (record,), events=events)
        for machine in machines:
            expect_layout(
                machine,
                [(CAPACITY, False)]
                if age > 60
                else [(2049, True), (CAPACITY - 2051, False)],
                symbols=symbols,
            )
        checked += 1
    return checked


def check_lifetime(machines, math_machine, symbols=MAIN_SYMBOLS):
    expected, active = setup(machines, symbols=symbols)
    events = []
    record = construct(expected, active, 10, 11, events, symbols=symbols)
    initialize(expected, 71, 19, events, math_machine, symbols=symbols)
    word(expected, record + 32, (symbols["MemoryBase"] + 8))
    run(
        machines,
        expected,
        symbols["CreateFragmentEffect"],
        (MODEL, BOUNDS, VELOCITY, 71, 19),
        record + 12,
        events,
    )
    for _ in range(62):
        expected.update(packet_setup(machines, symbols=symbols))
        projections = [
            (((i, -i), (i + 1, -i - 2), (i + 3, -i - 4), (0, 0)), 100 + i * 4)
            for i in range(64)
        ]
        for machine in machines:
            machine.projections = projections
            machine.projection_index = 0
        events = []
        expected_update(
            expected, active, record, projections, events, math_machine, symbols
        )
        run(machines, expected, symbols["DrawFragmentEffect"], (record,), events=events)
    for machine in machines:
        expect_layout(machine, [(CAPACITY, False)], symbols=symbols)
    return 62


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before fragment checks")
    draft = compile_fixture(ROOT / "nonmatching/game.exe/fragment_init.c", DRAFT)
    machines = [
        FragmentMachine(original),
        FragmentMachine(rebuilt),
        FragmentMachine(original, draft),
    ]
    math_machine = FragmentMachine(original)
    construction = check_construction(machines, math_machine)
    drawing = check_drawing(machines, math_machine)
    lifetime = check_lifetime(machines, math_machine)
    print(
        f"Model fragments: {construction} construction/exhaustion/trap cases, {drawing} drawing/motion/cleanup cases and {lifetime} full-system lifetime ticks pass retail, rebuilt and initializer draft"
    )


if __name__ == "__main__":
    main()
