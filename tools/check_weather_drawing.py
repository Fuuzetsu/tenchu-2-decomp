#!/usr/bin/env python3
"""Check rain/snow ticks, geometry inputs, culling and block respawning.

Reuses weather state/RNG checks and existing model/particle rendering boundaries.
Model updates, transform setup, movement, RNG and respawning execute directly.
SDK matrix composition/projection, submission and terrain heights are explicit
supplied/observed boundaries; this is not GPU or ordinary-play validation.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_effect_pool import MEMSET, patch, word
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_model_draw import DEPTH_LIMIT, GET_LS, SET_LS
from check_models import IDENTITY_MATRIX, UPDATE
from check_particle_bursts import integer
from check_point_effects import (
    MATRIX_RESULT,
    PROJECT as PROJECT_LINE,
    TRANSFORM,
    transform_events,
)
from check_sprite_effects import PROJECT, SUBMIT, divide
from check_sprite_spawns import half, random15
from check_water_effects import peek
from check_weather import (
    BLOCK_SIZE,
    COUNT,
    MISSING,
    PAYLOAD,
    RAIN_RESET,
    SNOW_RESET,
    STRIDE,
    WeatherMachine,
    WeatherStop,
    reset_block,
    run,
    setup,
)

RAIN, SNOW = 0x800427D8, 0x80042E18
RAIN_IMAGE, SNOW_IMAGE = 0x800C51F0, 0x800C5240
LINE, MOVE = 0x80043808, 0x8002F374
TRAPS = {RAIN: 0x80042A58, SNOW: 0x80042F98}


class WeatherDrawingMachine(WeatherMachine):
    def __init__(self, image):
        super().__init__(image)
        self.line_projection = (400, ((0, 0), (20, 30), (-32768, 32767)))
        self.sprite_projection = (400, (123, -456))
        for entry in (
            MEMSET,
            TRANSFORM,
            UPDATE,
            GET_LS,
            SET_LS,
            PROJECT_LINE,
            PROJECT,
            LINE,
            SUBMIT,
            MOVE,
            RAIN_RESET,
            SNOW_RESET,
            *TRAPS.values(),
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.drawing, begin=entry, end=entry
            )

    def drawing(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address in TRAPS.values():
            self.events.append(("stop", address))
            raise WeatherStop(address)
        if address == MEMSET:
            self.events.append(
                (
                    "clear_transform" if args[2] == 88 else "clear_vector",
                    args[1],
                    args[2],
                )
            )
            return
        if address == TRANSFORM:
            self.events.append(("origin", get(self, args[0], 12), bytes(6), args[1]))
            return
        if address == UPDATE:
            self.events.append(("coordinate", get(self, args[0], 88)))
            return
        if address in (RAIN_RESET, SNOW_RESET):
            self.events.append(("reset", address, args[0], signed(args[1])))
            return
        if address == MOVE:
            self.events.append(("move", *map(short, args[1:])))
            return
        if address == GET_LS:
            self.events.append(("matrix", get(self, args[0], 88)))
            put(self, args[1], MATRIX_RESULT)
        elif address == SET_LS:
            self.events.append(("publish", get(self, args[0], 32)))
        elif address == PROJECT_LINE:
            extra = read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<4I")
            if args[0] != args[2] or extra != (args[3] + 8, args[3] + 16, 0, 0):
                raise ValueError("rain projection pointers differ")
            self.events.append(
                ("project_line", *(read(self, at, "<3h") for at in args[:3]))
            )
            depth, points = self.line_projection
            for target, xy in zip((args[3], *extra[:2]), points, strict=True):
                put(self, target, struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == PROJECT:
            self.events.append(("project_sprite", get(self, args[0], 88)))
            depth, xy = self.sprite_projection
            put(self, args[1], struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == LINE:
            self.events.append(
                (
                    "line",
                    get(self, args[0] + 4, 3),
                    read(self, args[0] + 8, "<2h"),
                    get(self, args[0] + 12, 3),
                    read(self, args[0] + 16, "<2h"),
                    signed(args[1]),
                    signed(args[2]),
                )
            )
        else:
            self.events.append(("sprite", get(self, args[0], 36), short(args[1])))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def prepare(machines, times, count=1, stride=1, velocity=(0, 480, 0), seed=1):
    expected = setup(machines, seed=seed)
    half(expected, COUNT, count)
    half(expected, STRIDE, stride)
    expected[DEPTH_LIMIT - 8] = bytearray(
        b"\x69" * 8 + struct.pack("<i", 1000) + b"\x96" * 8
    )
    for image in (RAIN_IMAGE, SNOW_IMAGE):
        expected[image - 8] = bytearray(
            b"\x69" * 8 + bytes((i * 13 + 37) & 255 for i in range(36)) + b"\x96" * 8
        )
    for block_index in range(8):
        block = PAYLOAD + block_index * BLOCK_SIZE
        patch(expected, block + 192, struct.pack("<3i", *velocity))
        patch(
            expected,
            block + 204,
            bytes((16 + block_index, 24 + block_index, 31 - block_index)),
        )
        for j in range(16):
            position = (
                signed(0x7FFFFFFF - j * 7341),
                signed(-2147483648 + j * 9437),
                80000 + block_index * 100 + j,
            )
            patch(expected, block + j * 12, struct.pack("<3i", *position))
            half(expected, block + 220 + j * 2, times[j % len(times)])
    for machine in machines:
        for base, region in expected.items():
            put(machine, base, bytes(region))
    return expected


def expected_tick(expected, entry, line_projection, sprite_projection, math_machine):
    events = [("clear_transform", 0, 88)]
    if entry == RAIN:
        events.append(("clear_vector", 0, 8))
    color = peek(expected, PAYLOAD + 204, 3)
    velocity = struct.unpack("<3i", peek(expected, PAYLOAD + 192, 12))
    line_end = tuple(short(-value * 2) for value in velocity)
    sprite = bytearray(peek(expected, RAIN_IMAGE if entry == RAIN else SNOW_IMAGE, 36))
    part = bytearray(88)
    heights = []
    count, stride = (integer(expected, at, "<h") for at in (COUNT, STRIDE))
    visits = max(0, (count + stride - 1) // stride)
    for block_index in range(visits):
        block = PAYLOAD + block_index * BLOCK_SIZE
        alive = 0
        for j in range(16):
            old = integer(expected, block + 220 + j * 2, "<h")
            time = short(old - 1)
            half(expected, block + 220 + j * 2, time)
            if old <= 0 and not (entry == RAIN and time == -3):
                continue
            alive += 1
            x, y, z = struct.unpack("<3i", peek(expected, block + j * 12, 12))
            if entry == SNOW:
                angle = random15(expected, events) & 4095
                events.append(("move", 1, 0, angle))
                dx = -math_machine.call(SIN, angle) >> 7
                dz = -math_machine.call(COS, angle) >> 7
                word(expected, block + 192, dx)
                word(expected, block + 200, dz)
                x, z = signed(x - dx), signed(z - dz)
            if old > 0:
                y = signed(y - signed(integer(expected, block + 196, "<i") * time))
            position = struct.pack("<3i", x, y, z)
            if entry == RAIN and old > 0:
                events.extend(transform_events(position, bytes(6), 0))
                events.append(("project_line", (0, 0, 0), line_end, (0, 0, 0)))
                raw_depth, points = line_projection
                depth = signed(raw_depth) >> 2
                if (
                    depth
                    and depth <= integer(expected, DEPTH_LIMIT, "<i")
                    and abs(points[1][0]) <= 192
                    and abs(points[1][1]) <= 152
                ):
                    events.append(
                        ("line", color, points[0], bytes(3), points[1], 5, depth)
                    )
            else:
                part[24:36] = position
                events.append(("coordinate", bytes(part)))
                part[4:24] = IDENTITY_MATRIX[:20]
                events.append(("project_sprite", bytes(part)))
                depth, xy = sprite_projection
                struct.pack_into("<2h", sprite, 4, *xy)
                if depth > 0:
                    divisor = signed(depth * 4)
                    if divisor == 0:
                        events.append(("stop", TRAPS[entry]))
                        return events, heights, TRAPS[entry]
                    scale = short(
                        divide((512 if entry == RAIN else 128) * 9600, divisor)
                    )
                    struct.pack_into("<2h", sprite, 28, scale, scale)
                    events.append(("sprite", bytes(sprite), short(depth)))
        if not alive:
            reset = RAIN_RESET if entry == RAIN else SNOW_RESET
            events.append(("reset", reset, block, 0))
            values = [MISSING, -12000, 0, 7777] * 4
            events.extend(
                reset_block(expected, reset, 0, values, 0, block, len(heights))
            )
            heights.extend(values)
    return events, heights, None


def tick(machines, expected, entry, math_machine):
    events, heights, stop = expected_tick(
        expected,
        entry,
        machines[0].line_projection,
        machines[0].sprite_projection,
        math_machine,
    )
    for machine in machines:
        machine.heights = heights
        machine.height_index = 0
    run(machines, expected, entry, events=events, stop=stop)
    return stop is not None


def check(machines, math_machine):
    cases, stops = 0, 0
    patterns = [[value] for value in (-32768, -4, -3, -2, -1, 0, 1, 2, 32767)]
    patterns.append([-32768, -4, -3, -2, -1, 0, 1, 2, 32767])
    for entry, times, count, stride in itertools.product(
        (RAIN, SNOW), patterns, (-1, 0, 1, 3, 8), (1, 2, 3, 8)
    ):
        expected = prepare(
            machines,
            times,
            count,
            stride,
            velocity=(0x1234FFFF, -2147483648, 0x76543210),
        )
        tick(machines, expected, entry, math_machine)
        cases += 1
    for raw_depth, limit, xy in itertools.product(
        (-2147483648, -4, 0, 3, 4, 400, 4004, 0x7FFFFFFC),
        (-1, 0, 1000),
        ((192, 152), (-192, -152), (193, 0), (0, -153), (-32768, 32767)),
    ):
        expected = prepare(machines, [7])
        word(expected, DEPTH_LIMIT, limit, machines)
        for machine in machines:
            machine.line_projection = (raw_depth, ((32767, -32768), xy, (1, -1)))
        tick(machines, expected, RAIN, math_machine)
        cases += 1
    for entry, depth in itertools.product(
        (RAIN, SNOW),
        (-2147483648, -1, 0, 1, 2, 400, 32768, 0x20000000, 0x40000000, 0x7FFFFFFF),
    ):
        expected = prepare(machines, [-2] if entry == RAIN else [7])
        for machine in machines:
            machine.sprite_projection = (depth, (-32768, 32767))
        stopped = tick(machines, expected, entry, math_machine)
        stops += stopped
        cases += not stopped
    # Carry ownership, countdowns, velocities and RNG through complete block lifetimes.
    for entry, stride in itertools.product((RAIN, SNOW), (1, 3)):
        expected = prepare(
            machines, [j * 2 - 8 for j in range(16)], 8, stride, seed=0x76543210
        )
        for machine in machines:
            machine.line_projection = (400, ((0, 0), (20, 30), (0, 0)))
            machine.sprite_projection = (400, (17, -19))
        for _ in range(80):
            tick(machines, expected, entry, math_machine)
            cases += 1
    return cases, stops


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before weather drawing checks")
    machines = [WeatherDrawingMachine(original), WeatherDrawingMachine(rebuilt)]
    cases, stops = check(machines, WeatherMachine(original))
    print(
        f"Rain/snow drawing: {cases} returning ticks and {stops} scale stops pass original/rebuilt",
        flush=True,
    )


if __name__ == "__main__":
    main()
