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

from check_effect_pool import MEMSET, patch, word
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import put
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
    MAIN_SYMBOLS as WEATHER_SYMBOLS,
    BLOCK_SIZE,
    COUNT,
    MISSING,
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


MAIN_SYMBOLS = {
    **WEATHER_SYMBOLS,
    "DrawRain": RAIN,
    "DrawSnow": SNOW,
    "RainSplashSprite": RAIN_IMAGE,
    "SnowSprite": SNOW_IMAGE,
    "DrawGouraudLine": LINE,
    "GetMoveVector": MOVE,
    "memset": MEMSET,
    "SetEffectTransform": TRANSFORM,
    "UpdateModelPart": UPDATE,
    "GsGetLs": GET_LS,
    "GsSetLsMatrix": SET_LS,
    "RotTransPers3": PROJECT_LINE,
    "ProjectModelPoint": PROJECT,
    "DrawSprite": SUBMIT,
    "ResetRainBlock": RAIN_RESET,
    "ResetSnowBlock": SNOW_RESET,
    "WeatherBlockCount": COUNT,
    "WeatherCountStep": STRIDE,
    "ModelDepthLimit": DEPTH_LIMIT,
    "rsin": SIN,
    "rcos": COS,
}


def drawing_traps(symbols):
    return {
        symbols["DrawRain"]: symbols["DrawRain"] + 640,
        symbols["DrawSnow"]: symbols["DrawSnow"] + 384,
    }


def drawing_bytes(machine, address, size):
    # Weather can run on the dispatcher scratchpad stack or the regular RAM stack.
    return bytes(machine.cpu.mem_read(address & 0x1FFFFFFF, size))


def drawing_read(machine, address, fmt):
    return struct.unpack(fmt, drawing_bytes(machine, address, struct.calcsize(fmt)))


def drawing_put(machine, address, value):
    machine.cpu.mem_write(address & 0x1FFFFFFF, value)


class WeatherDrawingMachine(WeatherMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.line_projection = (400, ((0, 0), (20, 30), (-32768, 32767)))
        self.sprite_projection = (400, (123, -456))
        self.drawing_entries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in (
                "memset",
                "SetEffectTransform",
                "UpdateModelPart",
                "GsGetLs",
                "GsSetLsMatrix",
                "RotTransPers3",
                "ProjectModelPoint",
                "DrawGouraudLine",
                "DrawSprite",
                "GetMoveVector",
                "ResetRainBlock",
                "ResetSnowBlock",
            )
        }
        for entry, trap in drawing_traps(symbols).items():
            self.drawing_entries[self.redirects.get(entry, entry) + trap - entry] = trap
        for entry in self.drawing_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.drawing, begin=entry, end=entry
            )

    def drawing(self, cpu, address, size, data):
        symbols = self.symbols
        address = self.drawing_entries[address]
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address in drawing_traps(symbols).values():
            self.events.append(("stop", address))
            raise WeatherStop(address)
        if address == symbols["memset"]:
            self.events.append(
                (
                    "clear_transform" if args[2] == 88 else "clear_vector",
                    args[1],
                    args[2],
                )
            )
            return
        if address == symbols["SetEffectTransform"]:
            self.events.append(
                ("origin", drawing_bytes(self, args[0], 12), bytes(6), args[1])
            )
            return
        if address == symbols["UpdateModelPart"]:
            self.events.append(("coordinate", drawing_bytes(self, args[0], 88)))
            return
        if address in (symbols["ResetRainBlock"], symbols["ResetSnowBlock"]):
            self.events.append(("reset", address, args[0], signed(args[1])))
            return
        if address == symbols["GetMoveVector"]:
            self.events.append(("move", *map(short, args[1:])))
            return
        if address == symbols["GsGetLs"]:
            self.events.append(("matrix", drawing_bytes(self, args[0], 88)))
            drawing_put(self, args[1], MATRIX_RESULT)
        elif address == symbols["GsSetLsMatrix"]:
            self.events.append(("publish", drawing_bytes(self, args[0], 32)))
        elif address == symbols["RotTransPers3"]:
            extra = drawing_read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<4I")
            if args[0] != args[2] or extra != (args[3] + 8, args[3] + 16, 0, 0):
                raise ValueError("rain projection pointers differ")
            self.events.append(
                ("project_line", *(drawing_read(self, at, "<3h") for at in args[:3]))
            )
            depth, points = self.line_projection
            for target, xy in zip((args[3], *extra[:2]), points, strict=True):
                drawing_put(self, target, struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == symbols["ProjectModelPoint"]:
            self.events.append(("project_sprite", drawing_bytes(self, args[0], 88)))
            depth, xy = self.sprite_projection
            drawing_put(self, args[1], struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == symbols["DrawGouraudLine"]:
            self.events.append(
                (
                    "line",
                    drawing_bytes(self, args[0] + 4, 3),
                    drawing_read(self, args[0] + 8, "<2h"),
                    drawing_bytes(self, args[0] + 12, 3),
                    drawing_read(self, args[0] + 16, "<2h"),
                    signed(args[1]),
                    signed(args[2]),
                )
            )
        else:
            self.events.append(
                ("sprite", drawing_bytes(self, args[0], 36), short(args[1]))
            )
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def prepare(
    machines,
    times,
    count=1,
    stride=1,
    velocity=(0, 480, 0),
    seed=1,
    symbols=MAIN_SYMBOLS,
):
    payload = symbols["MemoryBase"] + 8
    expected = setup(machines, seed=seed, symbols=symbols)
    half(expected, symbols["WeatherBlockCount"], count)
    half(expected, symbols["WeatherCountStep"], stride)
    expected[symbols["ModelDepthLimit"] - 8] = bytearray(
        b"\x69" * 8 + struct.pack("<i", 1000) + b"\x96" * 8
    )
    for image in (symbols["RainSplashSprite"], symbols["SnowSprite"]):
        expected[image - 8] = bytearray(
            b"\x69" * 8 + bytes((i * 13 + 37) & 255 for i in range(36)) + b"\x96" * 8
        )
    for block_index in range(8):
        block = payload + block_index * BLOCK_SIZE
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


def expected_tick(
    expected,
    entry,
    line_projection,
    sprite_projection,
    math_machine,
    symbols=MAIN_SYMBOLS,
):
    payload = symbols["MemoryBase"] + 8
    events = [("clear_transform", 0, 88)]
    if entry == symbols["DrawRain"]:
        events.append(("clear_vector", 0, 8))
    color = peek(expected, payload + 204, 3)
    velocity = struct.unpack("<3i", peek(expected, payload + 192, 12))
    line_end = tuple(short(-value * 2) for value in velocity)
    sprite = bytearray(
        peek(
            expected,
            symbols["RainSplashSprite"]
            if entry == symbols["DrawRain"]
            else symbols["SnowSprite"],
            36,
        )
    )
    part = bytearray(88)
    heights = []
    count, stride = (
        integer(expected, at, "<h")
        for at in (symbols["WeatherBlockCount"], symbols["WeatherCountStep"])
    )
    visits = max(0, (count + stride - 1) // stride)
    for block_index in range(visits):
        block = payload + block_index * BLOCK_SIZE
        alive = 0
        for j in range(16):
            old = integer(expected, block + 220 + j * 2, "<h")
            time = short(old - 1)
            half(expected, block + 220 + j * 2, time)
            if old <= 0 and not (entry == symbols["DrawRain"] and time == -3):
                continue
            alive += 1
            x, y, z = struct.unpack("<3i", peek(expected, block + j * 12, 12))
            if entry == symbols["DrawSnow"]:
                angle = random15(expected, events, symbols) & 4095
                events.append(("move", 1, 0, angle))
                dx = -math_machine.call(symbols["rsin"], angle) >> 7
                dz = -math_machine.call(symbols["rcos"], angle) >> 7
                word(expected, block + 192, dx)
                word(expected, block + 200, dz)
                x, z = signed(x - dx), signed(z - dz)
            if old > 0:
                y = signed(y - signed(integer(expected, block + 196, "<i") * time))
            position = struct.pack("<3i", x, y, z)
            if entry == symbols["DrawRain"] and old > 0:
                events.extend(transform_events(position, bytes(6), 0))
                events.append(("project_line", (0, 0, 0), line_end, (0, 0, 0)))
                raw_depth, points = line_projection
                depth = signed(raw_depth) >> 2
                if (
                    depth
                    and depth <= integer(expected, symbols["ModelDepthLimit"], "<i")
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
                        events.append(("stop", drawing_traps(symbols)[entry]))
                        return events, heights, drawing_traps(symbols)[entry]
                    scale = short(
                        divide(
                            (512 if entry == symbols["DrawRain"] else 128) * 9600,
                            divisor,
                        )
                    )
                    struct.pack_into("<2h", sprite, 28, scale, scale)
                    events.append(("sprite", bytes(sprite), short(depth)))
        if not alive:
            reset = (
                symbols["ResetRainBlock"]
                if entry == symbols["DrawRain"]
                else symbols["ResetSnowBlock"]
            )
            events.append(("reset", reset, block, 0))
            values = [MISSING, -12000, 0, 7777] * 4
            events.extend(
                reset_block(expected, reset, 0, values, 0, block, len(heights), symbols)
            )
            heights.extend(values)
    return events, heights, None


def tick(machines, expected, entry, math_machine, symbols=MAIN_SYMBOLS):
    events, heights, stop = expected_tick(
        expected,
        entry,
        machines[0].line_projection,
        machines[0].sprite_projection,
        math_machine,
        symbols,
    )
    for machine in machines:
        machine.heights = heights
        machine.height_index = 0
    run(machines, expected, entry, events=events, stop=stop)
    return stop is not None


def check(machines, math_machine, symbols=MAIN_SYMBOLS):
    cases, stops = 0, 0
    patterns = [[value] for value in (-32768, -4, -3, -2, -1, 0, 1, 2, 32767)]
    patterns.append([-32768, -4, -3, -2, -1, 0, 1, 2, 32767])
    for entry, times, count, stride in itertools.product(
        (symbols["DrawRain"], symbols["DrawSnow"]),
        patterns,
        (-1, 0, 1, 3, 8),
        (1, 2, 3, 8),
    ):
        expected = prepare(
            machines,
            times,
            count,
            stride,
            velocity=(0x1234FFFF, -2147483648, 0x76543210),
            symbols=symbols,
        )
        tick(machines, expected, entry, math_machine, symbols)
        cases += 1
    for raw_depth, limit, xy in itertools.product(
        (-2147483648, -4, 0, 3, 4, 400, 4004, 0x7FFFFFFC),
        (-1, 0, 1000),
        ((192, 152), (-192, -152), (193, 0), (0, -153), (-32768, 32767)),
    ):
        expected = prepare(machines, [7], symbols=symbols)
        word(expected, symbols["ModelDepthLimit"], limit, machines)
        for machine in machines:
            machine.line_projection = (raw_depth, ((32767, -32768), xy, (1, -1)))
        tick(machines, expected, symbols["DrawRain"], math_machine, symbols)
        cases += 1
    for entry, depth in itertools.product(
        (symbols["DrawRain"], symbols["DrawSnow"]),
        (-2147483648, -1, 0, 1, 2, 400, 32768, 0x20000000, 0x40000000, 0x7FFFFFFF),
    ):
        expected = prepare(
            machines, [-2] if entry == symbols["DrawRain"] else [7], symbols=symbols
        )
        for machine in machines:
            machine.sprite_projection = (depth, (-32768, 32767))
        stopped = tick(machines, expected, entry, math_machine, symbols)
        stops += stopped
        cases += not stopped
    # Carry ownership, countdowns, velocities and RNG through complete block lifetimes.
    for entry, stride in itertools.product(
        (symbols["DrawRain"], symbols["DrawSnow"]), (1, 3)
    ):
        expected = prepare(
            machines,
            [j * 2 - 8 for j in range(16)],
            8,
            stride,
            seed=0x76543210,
            symbols=symbols,
        )
        for machine in machines:
            machine.line_projection = (400, ((0, 0), (20, 30), (0, 0)))
            machine.sprite_projection = (400, (17, -19))
        for _ in range(80):
            tick(machines, expected, entry, math_machine, symbols)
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
