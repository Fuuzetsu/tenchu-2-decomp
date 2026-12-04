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
from check_actor_thinking import RANDOM, SEED, ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, SQRT, short, signed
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
HEAP_BYTES, BLOCK_SIZE, MISSING = 0x5000, 252, -0x80000000
PAYLOAD = BASE + 8


MAIN_SYMBOLS = {
    "InitRain": RAIN,
    "SetRainDensity": RAIN_DENSITY,
    "ResetRainBlock": RAIN_RESET,
    "EnableWeather": ENABLE,
    "DisableWeather": DISABLE,
    "ClearWeather": CLEAR,
    "UpdateThunder": THUNDER,
    "InitSnow": SNOW,
    "SetSnowDensity": SNOW_DENSITY,
    "ResetSnowBlock": SNOW_RESET,
    "WeatherBlocks": BLOCKS,
    "WeatherBlockCount": COUNT,
    "WeatherEnabled": ENABLED,
    "WeatherCountStep": STRIDE,
    "WeatherThunderMode": MODE,
    "WeatherDraw": DRAW,
    "WeatherAfterUpdate": AFTER,
    "ThunderTime": TIME,
    "ThunderDelay": DELAY,
    "CurrentSequence": SEQUENCE,
    "SequenceRecords": SEQUENCES,
    "CameraReferenceView": VIEW,
    "GetTerrainHeight": HEIGHT,
    "TerrainCurrentNode": CURRENT,
    "DrawPatternedScreenBlend": FLASH,
    "PlaySoundEffect": SOUND,
    "SystemOut": ERROR,
    "valloc": ALLOCATE,
    "MemoryBase": BASE,
    "LastAllocation": LAST_ALLOCATION,
    "RandomSeed": SEED,
    "rand": RANDOM,
    "SquareRoot0": SQRT,
    "DrawRain": 0x800427D8,
    "DrawSnow": 0x80042E18,
}


def density_traps(symbols):
    return tuple(symbols[name] + 36 for name in ("SetRainDensity", "SetSnowDensity"))


class WeatherStop(Exception):
    pass


class WeatherMachine(ThinkingMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        self.symbols = symbols
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.events = []
        self.allocation = None
        self.heights = []
        self.height_index = 0
        self.camera_delta = 0
        self.redirects = {}
        for address, code, entries in sources:
            self.load_source(address, code, entries)
            for original, offset in entries:
                self.redirects[original] = address + offset
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
                )
        self.boundary_entries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in (
                "valloc",
                "GetTerrainHeight",
                "DrawPatternedScreenBlend",
                "PlaySoundEffect",
                "SystemOut",
            )
        }
        for name, trap in zip(
            ("SetRainDensity", "SetSnowDensity"), density_traps(symbols)
        ):
            entry = self.redirects.get(symbols[name], symbols[name]) + 36
            self.boundary_entries[entry] = trap
        for entry in self.boundary_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        if symbols["rand"] != RANDOM:
            entry = symbols["rand"]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.on_random, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def on_random(self, cpu, address, size, data):
        if address != self.symbols["rand"]:
            return
        self.random.append(read(self, self.symbols["RandomSeed"], "<I")[0])
        self.events.append(("random", self.random[-1]))

    def boundary(self, cpu, address, size, data):
        symbols = self.symbols
        address = self.boundary_entries[address]
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address in density_traps(symbols) or address == symbols["SystemOut"]:
            self.events.append(("stop", address))
            raise WeatherStop(address)
        if address == symbols["valloc"]:
            self.events.append(("allocate", args[0]))
            if self.allocation is None:
                return
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.allocation)
        elif address == symbols["GetTerrainHeight"]:
            self.events.append(
                (
                    "height",
                    tuple(map(signed, args)),
                    read(self, symbols["TerrainCurrentNode"], "<I")[0],
                )
            )
            if self.height_index >= len(self.heights):
                raise ValueError("unexpected extra weather terrain query")
            height = self.heights[self.height_index]
            self.height_index += 1
            put(
                self,
                symbols["TerrainCurrentNode"],
                struct.pack("<I", 0x80110000 + self.height_index * 16),
            )
            for offset in (12, 20):
                value = signed(
                    read(self, symbols["CameraReferenceView"] + offset, "<i")[0]
                    + self.camera_delta
                )
                put(
                    self,
                    symbols["CameraReferenceView"] + offset,
                    struct.pack("<i", value),
                )
            cpu.reg_write(mips.UC_MIPS_REG_V0, height & 0xFFFFFFFF)
        elif address == symbols["DrawPatternedScreenBlend"]:
            self.events.append(("flash", *map(signed, args)))
        else:
            self.events.append(("sound", *args[:2]))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machines, seed=1, sequence=17, kind=0x31, symbols=MAIN_SYMBOLS):
    payload = symbols["MemoryBase"] + 8
    expected = {
        base: bytearray((i * 29 + 71) & 255 for i in range(size))
        for base, size in (
            (symbols["MemoryBase"] - 8, HEAP_BYTES + 16),
            (symbols["LastAllocation"] - 8, 20),
            (
                symbols["WeatherBlocks"] - 8,
                symbols["ThunderTime"] + 12 - (symbols["WeatherBlocks"] - 8),
            ),
            (symbols["WeatherDraw"] - 8, 28),
            (symbols["RandomSeed"] - 8, 20),
            (symbols["CurrentSequence"] - 8, 18),
            (symbols["CameraReferenceView"] - 8, 48),
            (symbols["TerrainCurrentNode"] - 8, 20),
        )
    }
    if "SequenceRecords" in symbols:
        expected[symbols["SequenceRecords"] - 8] = bytearray(
            get(machines[0], symbols["SequenceRecords"] - 8, 0x1040)
        )
        half(expected, symbols["SequenceRecords"] + sequence * 16, kind)
    word(expected, symbols["MemoryBase"], 0)
    word(expected, symbols["MemoryBase"] + 4, (HEAP_BYTES - 8) // 4)
    word(expected, symbols["LastAllocation"], payload)
    word(expected, symbols["WeatherBlocks"], payload)
    for address, value in (
        (symbols["WeatherBlockCount"], 23),
        (symbols["WeatherEnabled"], -7),
        (symbols["WeatherCountStep"], 3),
        (symbols["WeatherThunderMode"], 123),
        (symbols["ThunderTime"], 17),
        (symbols["ThunderDelay"], 5),
        (symbols["CurrentSequence"], sequence),
    ):
        half(expected, address, value)
    word(expected, symbols["WeatherDraw"], 0x80012340)
    word(expected, symbols["WeatherAfterUpdate"], 0x80012380)
    word(expected, symbols["RandomSeed"], seed)
    word(expected, symbols["TerrainCurrentNode"], 0x80112340)
    patch(
        expected,
        symbols["CameraReferenceView"],
        struct.pack("<8i", 1, 2, 3, 70000, -3000, -80000, 4, 0),
    )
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


def initialize(
    expected,
    entry,
    density,
    mode,
    kind,
    null,
    symbols=MAIN_SYMBOLS,
    *,
    campaign_thunder=True,
):
    payload = symbols["MemoryBase"] + 8
    count = 8 if entry == symbols["InitRain"] else signed(8 << (density & 31))
    length = count * BLOCK_SIZE & 0xFFFFFFFF
    if entry == symbols["InitRain"]:
        half(expected, symbols["WeatherThunderMode"], mode)
    word(expected, symbols["WeatherBlocks"], 0 if null else payload)
    if null:
        return [("allocate", length)]
    end = payload + length
    word(expected, symbols["MemoryBase"], end)
    word(expected, symbols["MemoryBase"] + 4, 0x80000000 | (length // 4))
    word(expected, end, 0)
    word(expected, end + 4, (HEAP_BYTES - length - 16) // 4)
    word(
        expected,
        symbols["WeatherDraw"],
        symbols["DrawRain"] if entry == symbols["InitRain"] else symbols["DrawSnow"],
    )
    if entry == symbols["InitRain"]:
        word(
            expected,
            symbols["WeatherAfterUpdate"],
            symbols["UpdateThunder"]
            if campaign_thunder and kind & 0xF0 != 0x10 and short(mode) > 0
            else 0,
        )
    for i in range(max(0, count)):
        block = payload + i * BLOCK_SIZE
        patch(expected, block, bytes(192 + 12))
        for j in range(16):
            time = (i + j - 16) * (2 if entry == symbols["InitRain"] else 8)
            half(
                expected,
                block + 220 + j * 2,
                -4 if entry == symbols["InitRain"] and time <= 0 else time,
            )
    half(expected, symbols["WeatherBlockCount"], count)
    half(expected, symbols["WeatherCountStep"], 1)
    half(expected, symbols["WeatherEnabled"], 1)
    return [("allocate", length)]


def check_initialization(machines, symbols=MAIN_SYMBOLS, *, campaign_thunder=True):
    cases = 0
    for mode, kind, null in itertools.product(
        (-32768, -1, 0, 1, 32767, 65536, 65537),
        (0, 0x10, 0x1F, 0x20, 0x31, 0xF010),
        (False, True),
    ):
        expected = setup(machines, sequence=258, kind=kind, symbols=symbols)
        if null:
            for machine in machines:
                machine.allocation = 0
        events = initialize(
            expected,
            symbols["InitRain"],
            0,
            mode,
            kind,
            null,
            symbols,
            campaign_thunder=campaign_thunder,
        )
        run(machines, expected, symbols["InitRain"], (mode,), events, result=0)
        cases += 1
    for density, null in itertools.product(
        (-32, -1, 0, 1, 2, 3, 28, 29, 30, 31, 32, 33, 0x7FFFFFFF), (False, True)
    ):
        expected = setup(machines, symbols=symbols)
        if null:
            for machine in machines:
                machine.allocation = 0
        events = initialize(expected, symbols["InitSnow"], density, 0, 0, null, symbols)
        run(machines, expected, symbols["InitSnow"], (density,), events, result=0)
        cases += 1
    # Real allocation exhaustion stops before the initializer's null-result branch.
    for entry, argument in ((symbols["InitRain"], -4), (symbols["InitSnow"], 0)):
        expected = setup(machines, symbols=symbols)
        word(expected, symbols["MemoryBase"] + 4, 0x80000001, machines)
        if entry == symbols["InitRain"]:
            half(expected, symbols["WeatherThunderMode"], argument)
        run(
            machines,
            expected,
            entry,
            (argument,),
            (("allocate", 2016), ("stop", symbols["SystemOut"])),
            stop=symbols["SystemOut"],
        )
        cases += 1
    return cases


def check_controls(machines, symbols=MAIN_SYMBOLS):
    cases, stops = 0, 0
    for entry, count, density in itertools.product(
        (symbols["SetRainDensity"], symbols["SetSnowDensity"]),
        (-32768, -1, 0, 1, 7, 8, 16, 64, 32767),
        (-1, 0, 1, 2, 5, 12, 15, 27, 28, 29, 31, 32, 33),
    ):
        expected = setup(machines, symbols=symbols)
        half(expected, symbols["WeatherBlockCount"], count, machines)
        requested = signed(8 << (density & 31))
        stop, events = None, []
        if count >= requested:
            if requested:
                half(expected, symbols["WeatherCountStep"], divide(count, requested))
            else:
                stop = density_traps(symbols)[entry == symbols["SetSnowDensity"]]
                events.append(("stop", stop))
        run(machines, expected, entry, (density,), events, stop=stop)
        cases += stop is None
        stops += stop is not None
    for entry in (
        symbols["EnableWeather"],
        symbols["DisableWeather"],
        symbols["ClearWeather"],
    ):
        expected = setup(machines, symbols=symbols)
        half(
            expected, symbols["WeatherEnabled"], int(entry == symbols["EnableWeather"])
        )
        if entry == symbols["ClearWeather"]:
            word(expected, symbols["WeatherBlocks"], 0)
        run(machines, expected, entry)
        cases += 1
    return cases, stops


def thunder(expected, symbols=MAIN_SYMBOLS):
    events = []
    time, delay = (
        integer(expected, at, "<h")
        for at in (symbols["ThunderTime"], symbols["ThunderDelay"])
    )
    if time == 0:
        if random15(expected, events, symbols) & 255 == 0:
            events.append(("flash", 128, 0, 1, 4))
            delay = random15(expected, events, symbols) & 31
            half(expected, symbols["ThunderDelay"], delay)
            half(expected, symbols["ThunderTime"], delay + 4)
    else:
        time = short(time - 1)
        half(expected, symbols["ThunderTime"], time)
        if time >= delay:
            events.append(("flash", short((time - delay) * 32), 0, 1, 4))
        elif time == 0:
            events.append(("sound", 43, 127))
    return events


def check_thunder(machines, symbols=MAIN_SYMBOLS):
    cases = 0
    for time, delay in itertools.product(
        (-32768, -1, 0, 1, 2, 4, 5, 31, 32, 35, 32767),
        (-32768, -1, 0, 1, 4, 31, 32767),
    ):
        expected = setup(machines, symbols=symbols)
        half(expected, symbols["ThunderTime"], time, machines)
        half(expected, symbols["ThunderDelay"], delay, machines)
        run(
            machines,
            expected,
            symbols["UpdateThunder"],
            events=thunder(expected, symbols),
        )
        cases += 1
    # Keep real state between calls, including the flash and delayed sound.
    for seed in range(256):
        expected = setup(machines, seed=seed, symbols=symbols)
        half(expected, symbols["ThunderTime"], 0, machines)
        for _ in range(40):
            run(
                machines,
                expected,
                symbols["UpdateThunder"],
                events=thunder(expected, symbols),
            )
            cases += 1
    return cases


def reset_block(
    expected,
    entry,
    delay,
    heights,
    camera_delta,
    payload=None,
    query_offset=0,
    symbols=MAIN_SYMBOLS,
):
    payload = symbols["MemoryBase"] + 8 if payload is None else payload
    events = []
    patch(
        expected,
        payload + 192,
        struct.pack("<3i", 0, 480 if entry == symbols["ResetRainBlock"] else 120, 0),
    )
    if entry == symbols["ResetRainBlock"]:
        patch(expected, payload + 204, bytes((16, 24, 24)))
    for i, height in enumerate(heights):
        time = short((i + delay) * (2 if entry == symbols["ResetRainBlock"] else 8))
        x = signed(
            integer(expected, symbols["CameraReferenceView"] + 12, "<i")
            + (random15(expected, events, symbols) & 16383)
            - 8192
        )
        z = signed(
            integer(expected, symbols["CameraReferenceView"] + 20, "<i")
            + (random15(expected, events, symbols) & 16383)
            - 8192
        )
        if entry == symbols["ResetRainBlock"]:
            word(expected, symbols["TerrainCurrentNode"], 0)
        events.append(
            (
                "height",
                (x, -0x40000000, z, 1),
                integer(expected, symbols["TerrainCurrentNode"], "<I"),
            )
        )
        word(
            expected,
            symbols["TerrainCurrentNode"],
            0x80110000 + (query_offset + i + 1) * 16,
        )
        for offset in (12, 20):
            word(
                expected,
                symbols["CameraReferenceView"] + offset,
                integer(expected, symbols["CameraReferenceView"] + offset, "<i")
                + camera_delta,
            )
        patch(expected, payload + i * 12, struct.pack("<3i", x, height, z))
        half(expected, payload + 220 + i * 2, -4 if height == MISSING else time)
    return events


def check_respawn(machines, symbols=MAIN_SYMBOLS):
    payload = symbols["MemoryBase"] + 8
    cases = 0
    heights = [MISSING, -32768, 0, 32767, 0x7FFFFFFF, -1, 1, -12345678] * 2
    for entry, delay, center, delta, seed in itertools.product(
        (symbols["ResetRainBlock"], symbols["ResetSnowBlock"]),
        (-0x80000000, -32768, -1, 0, 1, 32767, 0x7FFFFFFF),
        (0, 0x7FFFFFFF),
        (0, 17),
        (0, 0xFFFFFFFF),
    ):
        expected = setup(machines, seed=seed, symbols=symbols)
        for offset in (12, 20):
            word(expected, symbols["CameraReferenceView"] + offset, center, machines)
        for machine in machines:
            machine.heights = heights
            machine.camera_delta = delta
        events = reset_block(expected, entry, delay, heights, delta, symbols=symbols)
        run(machines, expected, entry, (payload, delay), events)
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
