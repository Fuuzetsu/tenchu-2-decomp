#!/usr/bin/env python3
"""Check complete map view-window/distance culling with owned cached models.

Nearby marking, trigonometry and length instructions execute. GTE matrix writes
are observed; the screen-projection predicate is supplied. This checks selection,
state, call order and ABI, not projected pixels or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, word
from check_geometry import ATAN, ROOT, SQRT, short, signed
from check_graphics import put
from check_map_visibility import (
    HEADERS,
    HEIGHT,
    NEARBY,
    POSITION,
    SLOTS,
    expect_nearby,
    owned,
    prepare_nearby,
)
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

CULL, LENGTH, SCREEN = 0x8004B53C, 0x8004B46C, 0x8004A160
WINDOWS, ROTATION, VIEW, CAMERA_ACTOR = 0x80083CA4, 0x800CEEF8, 0x80094608, 0x8008EBD4
ACTOR, DEPTH, ALTERNATE = 0x801A0008, 0x8008EA98, 0x8008EB7A
WIDTH, LENGTH_Z, LIMIT_X, LIMIT_Y = 0x8008EB70, 0x8008EB78, 0x8008EB64, 0x8008EB60
MIN_X, MAX_X, MIN_Z, MAX_Z, MIN_Y, MAX_Y = (
    0x8008EB34,
    0x8008EB36,
    0x8008EB38,
    0x8008EB3A,
    0x8008EB3C,
    0x8008EB3E,
)
DEFAULT_WINDOWS = (
    (-2, -3, 2, 3),
    (-1, -2, 3, 2),
    (-3, -1, 1, 3),
    (0, -2, 2, 1),
    (-2, 0, 1, 2),
    (-1, -1, 1, 1),
    (-3, -3, 0, 0),
    (0, 0, 3, 3),
)
ALL_WINDOWS = ((-8, -8, 8, 8),) * 8
MATRIX = struct.pack("<9h2x3i", 4096, -12, 23, 34, 4088, -56, 67, 78, 4072, 11, -22, 33)


class CullingMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.events = []
        self.replies = (0, 1)
        self.probes = 0
        self.control = [0x12345678 + i for i in range(32)]
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.matrix, begin=CULL, end=CULL + 1923
        )
        for entry in (NEARBY, LENGTH, SCREEN):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def matrix(self, cpu, address, size, data):
        instruction = read(self, address, "<I")[0]
        if instruction >> 26 != 0x12:
            return
        operation, rt, rd = (
            (instruction >> 21) & 31,
            (instruction >> 16) & 31,
            (instruction >> 11) & 31,
        )
        if operation != 6:
            raise ValueError("unexpected GTE operation in map visibility")
        value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
        self.control[rd] = value
        self.events.append(("matrix", rd, value))
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def boundary(self, cpu, address, size, data):
        arguments = tuple(
            signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(3)
        )
        if address == NEARBY:
            self.events.append(("nearby", arguments[0] & 0xFFFFFFFF))
            for index in range(128):
                if read(self, SLOTS + index * 184 + 180, "<h")[0] != -1:
                    if read(self, HEADERS + index * 64, "<I")[0] != 0:
                        raise ValueError(
                            "nearby marking ran before all active headers were cleared"
                        )
        elif address == LENGTH:
            self.events.append(("distance", arguments))
        else:
            self.events.append(
                (
                    "screen",
                    arguments,
                    read(self, LIMIT_X, "<h")[0],
                    read(self, LIMIT_Y, "<h")[0],
                )
            )
            cpu.reg_write(
                mips.UC_MIPS_REG_V0,
                self.replies[self.probes % len(self.replies)] & 0xFFFFFFFF,
            )
            self.probes += 1
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def culling_case(
    machines,
    math,
    *,
    resident=0,
    alternate=0,
    actor=(32000, -8000, 32000),
    camera=(0, -8000, -24000),
    target=(0, -8000, 16000),
    origin=(0, 0, 0),
    dimensions=(4, 4, 4),
    depth=2200,
    pattern=0,
    windows=DEFAULT_WINDOWS,
    replies=(0, 1, -1, 0x8001, 0x10001),
    isolated=None,
    count=None,
):
    width, height, length = dimensions
    plane = short(height * length)
    count = width * height * length if count is None else count
    expected, cells, pages = prepare_nearby(
        (),
        position=actor,
        origin=origin,
        resident=resident,
        height=height,
        plane=plane,
        count=count,
        pattern=pattern,
    )
    expected.update(
        owned(
            (),
            (
                (ACTOR - 8, 80),
                (CAMERA_ACTOR - 8, 20),
                (VIEW - 8, 48),
                (ROTATION - 8, 48),
                (WINDOWS - 8, 144),
                (DEPTH - 8, 20),
            ),
        )
    )
    word(expected, CAMERA_ACTOR, ACTOR)
    word(expected, ACTOR + 44, POSITION)
    patch(expected, VIEW, struct.pack("<6i", *camera, *target))
    patch(expected, ROTATION, MATRIX)
    patch(expected, WINDOWS, b"".join(struct.pack("<4i", *row) for row in windows))
    word(expected, DEPTH, depth)
    for address, value in (
        (WIDTH, width),
        (HEIGHT, height),
        (LENGTH_Z, length),
        (ALTERNATE, alternate),
    ):
        half(expected, address, value)
    for index in range(128):
        x, remainder = divmod(index, plane)
        z, y = divmod(remainder, height)
        location = (
            (origin[0] + x * 16 + 8) * 1000,
            (origin[1] - y * (6 if short(resident) == 4 else 16) - 3) * 1000,
            (origin[2] + z * 16 + 8) * 1000,
        )
        if isolated is not None:
            pages[index] = 0 if index == 0 else -1
            half(expected, SLOTS + index * 184 + 180, pages[index])
            if index == 0:
                location = tuple(signed(camera[i] + isolated[i]) for i in range(3))
        patch(expected, SLOTS + index * 184 + 28, struct.pack("<3i", *location))
    for machine in machines:
        machine.replies, machine.probes = replies, 0
        machine.control = [0x12345678 + i for i in range(32)]
        for address, region in expected.items():
            put(machine, address, bytes(region))

    for index, page in enumerate(pages):
        if page != -1:
            word(expected, HEADERS + index * 64, 0)
    control = [0x12345678 + i for i in range(32)]
    control[:8] = [*struct.unpack("<5I", MATRIX[:20]), 0, 0, 0]
    events = [("matrix", i, control[i]) for i in (5, 6, 7, 0, 1, 2, 3, 4)]
    focus = target if short(alternate) else actor
    events.append(("nearby", VIEW + 12 if short(alternate) else POSITION))
    expect_nearby(expected, cells, pages, focus)
    yaw = math.call(ATAN, signed(target[0] - camera[0]), signed(target[2] - camera[2]))
    sector = ((yaw + 0x700) & 0xFFF) >> 9
    center_x = signed(divide(focus[0], 1000) - short(origin[0])) >> 4
    center_z = signed(divide(focus[2], 1000) - short(origin[2])) >> 4
    vertical = signed(short(origin[1]) - divide(focus[1], 1000))
    layer = divide(vertical, 6) if short(resident) == 4 else vertical >> 4
    row = windows[sector]
    min_x, min_z = max(signed(center_x + row[0]), 0), max(signed(center_z + row[1]), 0)
    max_x, max_z = (
        min(signed(center_x + row[2]), short(width) - 1),
        min(signed(center_z + row[3]), short(length) - 1),
    )
    for address, value in (
        (MIN_X, min_x),
        (MAX_X, max_x),
        (MIN_Z, min_z),
        (MAX_Z, max_z),
    ):
        half(expected, address, value)
    if short(resident) != 4:
        min_y, max_y = layer - 1, layer + 1
        if short(resident) == 9 and max_y < 4:
            min_y = 0
        limit = signed(depth * 16 + 11400)
    else:
        limit = signed(depth * 16 + 6000)
        if layer >= 3:
            min_y, max_y = (4 if layer == 5 else layer), layer + 1
            if min_y == 4 and not short(alternate) and actor[1] > -19000:
                min_y, max_y = 3, 4
        elif not short(alternate) and actor[1] < -11800:
            min_y, max_y = 3, 4
        elif layer == 1 and actor[1] < camera[1]:
            min_y = max_y = 0
        else:
            min_y = max_y = layer
    half(expected, MIN_Y, max(short(min_y), 0))
    half(expected, MAX_Y, min(short(max_y + (short(resident) == 4)), short(height) - 1))
    min_y = max(min_y, 0)
    # The local scan uses >; the published streaming upper bound uses >=.
    if max_y > short(height):
        max_y = short(height) - 1
    probes = 0
    for y, x, z in itertools.product(
        range(min_y, max_y + 1), range(min_x, max_x + 1), range(min_z, max_z + 1)
    ):
        cell = signed(x * plane + z * short(height) + y)
        if not 0 <= cell < short(count) or cells[cell] & 0xF000:
            continue
        slot = cells[cell]
        if (
            pages[slot] == -1
            or struct.unpack("<I", peek(expected, HEADERS + slot * 64, 4))[0]
        ):
            continue
        location = struct.unpack("<3i", peek(expected, SLOTS + slot * 184 + 28, 12))
        vector = tuple(signed(location[i] - camera[i]) for i in range(3))
        if any(signed(abs(v)) > limit for v in vector):
            continue
        events.append(("distance", vector))
        rescale = any(signed(abs(v)) > 32767 for v in vector)
        square = sum((v >> 8 if rescale else v) ** 2 for v in vector) & 0xFFFFFFFF
        distance = signed(math.call(SQRT, square) << (8 if rescale else 0))
        if distance > limit:
            continue
        if distance < 8192:
            sx, sy = 400, 300
        elif distance > 32767:
            sx, sy = 200, 150
        else:
            shrink = (((distance >> 12) & 7) - 1) * 32
            sx, sy = 400 - shrink, 300 - shrink
        half(expected, LIMIT_X, sx)
        half(expected, LIMIT_Y, sy)
        events.append(("screen", tuple(short(v) for v in vector), sx, sy))
        word(expected, HEADERS + slot * 64, short(replies[probes % len(replies)]))
        probes += 1
    run(machines, expected, CULL, events=events)
    for machine in machines:
        if machine.control != control or machine.probes != probes:
            raise ValueError(
                "GTE matrix state, retained controls or projection count differs"
            )


def check_culling(machines, math):
    cases = []
    for resident, alternate, direction in itertools.product(
        (0, 4, 9),
        (0, 1, -1, 65536),
        (
            (0, 32000),
            (32000, 32000),
            (32000, 0),
            (32000, -32000),
            (0, -32000),
            (-32000, -32000),
            (-32000, 0),
            (-32000, 32000),
        ),
    ):
        cases.append(
            dict(
                resident=resident,
                alternate=alternate,
                target=(direction[0], -8000, direction[1]),
                camera=(0, -4000, 0),
                pattern=(resident + alternate) % 8,
            )
        )
    for alternate, y, camera_y in itertools.product(
        (0, 1),
        (
            -36000,
            -30000,
            -24000,
            -19001,
            -19000,
            -18999,
            -18000,
            -12000,
            -11801,
            -11800,
            -11799,
            -6000,
            -5999,
            0,
            1000,
        ),
        (-20000, 0),
    ):
        cases.append(
            dict(
                resident=4,
                alternate=alternate,
                actor=(32000, y, 32000),
                target=(16000, y, 32000),
                camera=(0, camera_y, 0),
                dimensions=(4, 6, 4),
                windows=ALL_WINDOWS,
                pattern=3,
            )
        )
    for distance in (
        0,
        1,
        8191,
        8192,
        8193,
        12287,
        12288,
        16384,
        28672,
        32767,
        32768,
        32769,
        40000,
        65536,
        17400,
        17401,
    ):
        cases.append(
            dict(
                isolated=(distance, 0, 0),
                camera=(0, 0, 0),
                depth=10000,
                windows=ALL_WINDOWS,
            )
        )
    for vector, depth in itertools.product(
        (
            (17400, 0, 0),
            (17401, 0, 0),
            (15000, 15000, 0),
            (10000, 10000, 10000),
            (-2147483648, 0, 0),
            (2147483647, 0, 0),
        ),
        (375, -1000, 2147483647),
    ):
        cases.append(
            dict(isolated=vector, camera=(0, 0, 0), depth=depth, windows=ALL_WINDOWS)
        )
    for resident, y in itertools.product(
        (0, 4, 9), (-64000, -48000, -32000, -16000, 0, 16000)
    ):
        cases.append(
            dict(
                resident=resident,
                actor=(32000, y, 32000),
                target=(0, y, 32000),
                windows=ALL_WINDOWS,
                pattern=0,
            )
        )
    cases += [
        dict(origin=(-31, 13, -17), actor=(-7999, -5999, -8001)),
        dict(count=-1),
        dict(count=0),
        dict(count=27),
        dict(actor=(2147483647, -2147483648, -2147483648), windows=ALL_WINDOWS),
    ]
    for options in cases:
        try:
            culling_case(machines, math, **options)
        except Exception as error:
            raise ValueError(f"map culling case failed: {options}") from error
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before culling checks")
    machines = [CullingMachine(original), CullingMachine(rebuilt)]
    print(
        f"Map culling: {check_culling(machines, ThinkingMachine(original))} complete view/selection cases pass retail and rebuilt"
    )


if __name__ == "__main__":
    main()
