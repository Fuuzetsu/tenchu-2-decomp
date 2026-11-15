#!/usr/bin/env python3
"""Check weather initialization, density, respawning and thunder boundaries.

Reuses the instruction machine, allocator, RNG and guarded-state helpers.
Terrain results, screen drawing and audio are explicit supplied/observed
boundaries. These owned fixtures do not establish rendering or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_actor_thinking import SEED, ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_memory import ALLOCATE, BASE, LAST_ALLOCATION
from check_particle_bursts import integer
from check_sprite_effects import divide
from check_sprite_spawns import half, random15

RAIN, RAIN_DENSITY, RAIN_RESET = 0x8004264C, 0x80042784, 0x80042AFC
ENABLE, DISABLE, CLEAR, THUNDER = 0x80042BFC, 0x80042C0C, 0x80042C18, 0x80042C28
SNOW, SNOW_DENSITY, SNOW_RESET = 0x80042CE0, 0x80042DC4, 0x8004303C
BLOCKS, COUNT, ENABLED, STRIDE, MODE = (
    0x8008E914,
    0x8008E918,
    0x8008E91A,
    0x8008E91C,
    0x8008E91E,
)
DRAW, AFTER, TIME, DELAY = 0x8008EB1C, 0x8008EB24, 0x8008E934, 0x8008E936
SEQUENCE, SEQUENCES, VIEW = 0x8008E9BC, 0x80084B2C, 0x80094608
HEIGHT, CURRENT, FLASH, SOUND, ERROR = (
    0x8002D960,
    0x8008E810,
    0x8003BA58,
    0x80016A14,
    0x80014ACC,
)
TRAPS = (0x800427A8, 0x80042DE8)
HEAP_BYTES, BLOCK_SIZE, MISSING = 0x5000, 252, -0x80000000
PAYLOAD = BASE + 8


class WeatherStop(Exception):
    pass


class WeatherMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.events = []
        self.allocation = None
        self.heights = []
        self.height_index = 0
        self.camera_delta = 0
        for entry in (ALLOCATE, HEIGHT, FLASH, SOUND, ERROR, *TRAPS):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def on_random(self, cpu, address, size, data):
        super().on_random(cpu, address, size, data)
        self.events.append(("random", read(self, SEED, "<I")[0]))

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address in TRAPS or address == ERROR:
            self.events.append(("stop", address))
            raise WeatherStop(address)
        if address == ALLOCATE:
            self.events.append(("allocate", args[0]))
            if self.allocation is None:
                return
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.allocation)
        elif address == HEIGHT:
            self.events.append(
                ("height", tuple(map(signed, args)), read(self, CURRENT, "<I")[0])
            )
            if self.height_index >= len(self.heights):
                raise ValueError("unexpected extra weather terrain query")
            height = self.heights[self.height_index]
            self.height_index += 1
            put(self, CURRENT, struct.pack("<I", 0x80110000 + self.height_index * 16))
            for offset in (12, 20):
                value = signed(read(self, VIEW + offset, "<i")[0] + self.camera_delta)
                put(self, VIEW + offset, struct.pack("<i", value))
            cpu.reg_write(mips.UC_MIPS_REG_V0, height & 0xFFFFFFFF)
        elif address == FLASH:
            self.events.append(("flash", *map(signed, args)))
        else:
            self.events.append(("sound", *args[:2]))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machines, seed=1, sequence=17, kind=0x31):
    expected = {
        base: bytearray((i * 29 + 71) & 255 for i in range(size))
        for base, size in (
            (BASE - 8, HEAP_BYTES + 16),
            (LAST_ALLOCATION - 8, 20),
            (BLOCKS - 8, TIME + 12 - (BLOCKS - 8)),
            (DRAW - 8, 28),
            (SEED - 8, 20),
            (SEQUENCE - 8, 18),
            (VIEW - 8, 48),
            (CURRENT - 8, 20),
        )
    }
    expected[SEQUENCES - 8] = bytearray(get(machines[0], SEQUENCES - 8, 0x1040))
    word(expected, BASE, 0)
    word(expected, BASE + 4, (HEAP_BYTES - 8) // 4)
    word(expected, LAST_ALLOCATION, PAYLOAD)
    word(expected, BLOCKS, PAYLOAD)
    for address, value in (
        (COUNT, 23),
        (ENABLED, -7),
        (STRIDE, 3),
        (MODE, 123),
        (TIME, 17),
        (DELAY, 5),
        (SEQUENCE, sequence),
        (SEQUENCES + sequence * 16, kind),
    ):
        half(expected, address, value)
    word(expected, DRAW, 0x80012340)
    word(expected, AFTER, 0x80012380)
    word(expected, SEED, seed)
    word(expected, CURRENT, 0x80112340)
    patch(expected, VIEW, struct.pack("<8i", 1, 2, 3, 70000, -3000, -80000, 4, 0))
    for machine in machines:
        machine.events.clear()
        machine.random.clear()
        machine.allocation = None
        machine.heights = []
        machine.height_index = 0
        machine.camera_delta = 0
        for base, region in expected.items():
            put(machine, base, bytes(region))
    return expected


def run(machines, expected, entry, args=(), events=(), result=None, stop=None):
    for machine in machines:
        machine.events.clear()
        machine.random.clear()
        try:
            actual = machine.checked_call(entry, *args)
        except WeatherStop as failure:
            if failure.args != (stop,):
                raise ValueError(f"unexpected weather stop: {failure}") from failure
        else:
            if stop is not None or (result is not None and actual != result):
                raise ValueError(f"weather result differs at {entry:#x}")
        if machine.events != list(events):
            index, actual_event, expected_event = next(
                (index, actual, expected)
                for index, (actual, expected) in enumerate(
                    itertools.zip_longest(machine.events, events)
                )
                if actual != expected
            )
            raise ValueError(
                f"weather call {index} differs at {entry:#x}: "
                f"{actual_event} != {expected_event}"
            )
        if len(machine.random) != sum(event[0] == "random" for event in events):
            raise ValueError("weather RNG draw count differs")
        if machine.height_index != len(machine.heights):
            raise ValueError("unused weather terrain query responses")
    verify(machines, expected)


def initialize(expected, entry, density, mode, kind, null):
    count = 8 if entry == RAIN else signed(8 << (density & 31))
    length = count * BLOCK_SIZE & 0xFFFFFFFF
    if entry == RAIN:
        half(expected, MODE, mode)
    word(expected, BLOCKS, 0 if null else PAYLOAD)
    if null:
        return [("allocate", length)]
    end = PAYLOAD + length
    word(expected, BASE, end)
    word(expected, BASE + 4, 0x80000000 | (length // 4))
    word(expected, end, 0)
    word(expected, end + 4, (HEAP_BYTES - length - 16) // 4)
    word(expected, DRAW, 0x800427D8 if entry == RAIN else 0x80042E18)
    if entry == RAIN:
        word(expected, AFTER, THUNDER if kind & 0xF0 != 0x10 and short(mode) > 0 else 0)
    for i in range(max(0, count)):
        block = PAYLOAD + i * BLOCK_SIZE
        patch(expected, block, bytes(192 + 12))
        for j in range(16):
            time = (i + j - 16) * (2 if entry == RAIN else 8)
            half(
                expected,
                block + 220 + j * 2,
                -4 if entry == RAIN and time <= 0 else time,
            )
    half(expected, COUNT, count)
    half(expected, STRIDE, 1)
    half(expected, ENABLED, 1)
    return [("allocate", length)]


def check_initialization(machines):
    cases = 0
    for mode, kind, null in itertools.product(
        (-32768, -1, 0, 1, 32767, 65536, 65537),
        (0, 0x10, 0x1F, 0x20, 0x31, 0xF010),
        (False, True),
    ):
        expected = setup(machines, sequence=258, kind=kind)
        if null:
            for machine in machines:
                machine.allocation = 0
        events = initialize(expected, RAIN, 0, mode, kind, null)
        run(machines, expected, RAIN, (mode,), events, result=0)
        cases += 1
    for density, null in itertools.product(
        (-32, -1, 0, 1, 2, 3, 28, 29, 30, 31, 32, 33, 0x7FFFFFFF), (False, True)
    ):
        expected = setup(machines)
        if null:
            for machine in machines:
                machine.allocation = 0
        events = initialize(expected, SNOW, density, 0, 0, null)
        run(machines, expected, SNOW, (density,), events, result=0)
        cases += 1
    # Real allocation exhaustion stops before the initializer's null-result branch.
    for entry, argument in ((RAIN, -4), (SNOW, 0)):
        expected = setup(machines)
        word(expected, BASE + 4, 0x80000001, machines)
        if entry == RAIN:
            half(expected, MODE, argument)
        run(
            machines,
            expected,
            entry,
            (argument,),
            (("allocate", 2016), ("stop", ERROR)),
            stop=ERROR,
        )
        cases += 1
    return cases


def check_controls(machines):
    cases, stops = 0, 0
    for entry, count, density in itertools.product(
        (RAIN_DENSITY, SNOW_DENSITY),
        (-32768, -1, 0, 1, 7, 8, 16, 64, 32767),
        (-1, 0, 1, 2, 5, 12, 15, 27, 28, 29, 31, 32, 33),
    ):
        expected = setup(machines)
        half(expected, COUNT, count, machines)
        requested = signed(8 << (density & 31))
        stop, events = None, []
        if count >= requested:
            if requested:
                half(expected, STRIDE, divide(count, requested))
            else:
                stop = TRAPS[entry == SNOW_DENSITY]
                events.append(("stop", stop))
        run(machines, expected, entry, (density,), events, stop=stop)
        cases += stop is None
        stops += stop is not None
    for entry in (ENABLE, DISABLE, CLEAR):
        expected = setup(machines)
        half(expected, ENABLED, int(entry == ENABLE))
        if entry == CLEAR:
            word(expected, BLOCKS, 0)
        run(machines, expected, entry)
        cases += 1
    return cases, stops


def thunder(expected):
    events = []
    time, delay = (integer(expected, at, "<h") for at in (TIME, DELAY))
    if time == 0:
        if random15(expected, events) & 255 == 0:
            events.append(("flash", 128, 0, 1, 4))
            delay = random15(expected, events) & 31
            half(expected, DELAY, delay)
            half(expected, TIME, delay + 4)
    else:
        time = short(time - 1)
        half(expected, TIME, time)
        if time >= delay:
            events.append(("flash", short((time - delay) * 32), 0, 1, 4))
        elif time == 0:
            events.append(("sound", 43, 127))
    return events


def check_thunder(machines):
    cases = 0
    for time, delay in itertools.product(
        (-32768, -1, 0, 1, 2, 4, 5, 31, 32, 35, 32767),
        (-32768, -1, 0, 1, 4, 31, 32767),
    ):
        expected = setup(machines)
        half(expected, TIME, time, machines)
        half(expected, DELAY, delay, machines)
        run(machines, expected, THUNDER, events=thunder(expected))
        cases += 1
    # Keep real state between calls, including the flash and delayed sound.
    for seed in range(256):
        expected = setup(machines, seed=seed)
        half(expected, TIME, 0, machines)
        for _ in range(40):
            run(machines, expected, THUNDER, events=thunder(expected))
            cases += 1
    return cases


def reset_block(
    expected, entry, delay, heights, camera_delta, payload=PAYLOAD, query_offset=0
):
    events = []
    patch(
        expected,
        payload + 192,
        struct.pack("<3i", 0, 480 if entry == RAIN_RESET else 120, 0),
    )
    if entry == RAIN_RESET:
        patch(expected, payload + 204, bytes((16, 24, 24)))
    for i, height in enumerate(heights):
        time = short((i + delay) * (2 if entry == RAIN_RESET else 8))
        x = signed(
            integer(expected, VIEW + 12, "<i")
            + (random15(expected, events) & 16383)
            - 8192
        )
        z = signed(
            integer(expected, VIEW + 20, "<i")
            + (random15(expected, events) & 16383)
            - 8192
        )
        if entry == RAIN_RESET:
            word(expected, CURRENT, 0)
        events.append(
            ("height", (x, -0x40000000, z, 1), integer(expected, CURRENT, "<I"))
        )
        word(expected, CURRENT, 0x80110000 + (query_offset + i + 1) * 16)
        for offset in (12, 20):
            word(
                expected,
                VIEW + offset,
                integer(expected, VIEW + offset, "<i") + camera_delta,
            )
        patch(expected, payload + i * 12, struct.pack("<3i", x, height, z))
        half(expected, payload + 220 + i * 2, -4 if height == MISSING else time)
    return events


def check_respawn(machines):
    cases = 0
    heights = [MISSING, -32768, 0, 32767, 0x7FFFFFFF, -1, 1, -12345678] * 2
    for entry, delay, center, delta, seed in itertools.product(
        (RAIN_RESET, SNOW_RESET),
        (-0x80000000, -32768, -1, 0, 1, 32767, 0x7FFFFFFF),
        (0, 0x7FFFFFFF),
        (0, 17),
        (0, 0xFFFFFFFF),
    ):
        expected = setup(machines, seed=seed)
        for offset in (12, 20):
            word(expected, VIEW + offset, center, machines)
        for machine in machines:
            machine.heights = heights
            machine.camera_delta = delta
        events = reset_block(expected, entry, delay, heights, delta)
        run(machines, expected, entry, (PAYLOAD, delay), events)
        cases += 1
    return cases


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before weather checks")
    machines = [WeatherMachine(original), WeatherMachine(rebuilt)]
    initialization = check_initialization(machines)
    controls, traps = check_controls(machines)
    timing = check_thunder(machines)
    resets = check_respawn(machines)
    print(
        f"Weather: {initialization} initialization/allocation cases, {controls} controls, "
        f"{traps} density traps, {timing} thunder ticks and {resets} respawns pass",
        flush=True,
    )


if __name__ == "__main__":
    main()
