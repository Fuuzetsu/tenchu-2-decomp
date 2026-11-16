#!/usr/bin/env python3
"""Check mission effect selection, RNG gates and mutable-list dispatch.

Pool operations and RNG execute directly. Weather allocation and ambient drawing
are observed boundaries, already covered by their own fixtures where recovered.
Owned cases check scratchpad calls and normal-stack restoration, not GPU output
or ordinary-play behavior.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_idle import next_random
from check_actor_setup import read
from check_actor_thinking import SEED
from check_effect_pool import (
    MAIN_SYMBOLS as POOL_SYMBOLS,
    STRIDE,
    WEATHER,
    PoolMachine,
    expect_allocate,
    patch,
    reset,
    run,
    seed_list,
    verify,
    word,
)
from check_geometry import ROOT, short, signed
from check_graphics import get, put

RESET_SYSTEM, INIT, UPDATE, CLEAR, DRAW = (
    0x8003AB40,
    0x8003AB60,
    0x8003AE78,
    0x8003B0DC,
    0x8003B134,
)
EMPTY, ANIMATE, SCROLL, REMOVE_TEXTURE = (
    0x8003C108,
    0x8003C110,
    0x8003C150,
    0x8003C190,
)
RAIN, SNOW, CLEAR_WEATHER = 0x8004264C, 0x80042CE0, 0x80042C18
PATTERN, LEAVES, DEBRIS, RIPPLE, IMPACT = (
    0x8003BA58,
    0x80046CFC,
    0x80046F34,
    0x80047208,
    0x80047334,
)
RESOURCE, MAP, PLAYER, VIEW = 0x8008E9C0, 0x8008E9C2, 0x8008E9C4, 0x80094608
BLOCKS, DRAW_WEATHER, TICK, FLAMES, TABLE = (
    0x8008E914,
    0x8008EB1C,
    0x8008EAA4,
    0x800C5138,
    0x80083734,
)
POOL, ACTOR, POSITION, SCRATCH = 0x80100000, 0x80110000, 0x80110200, 0x1F800000
CALLS = {
    0x801E0000 + i * 16: name
    for i, name in enumerate(("first", "second", "weather", "after", "replacement"))
}
FIRST, SECOND, WEATHER_CALL, AFTER, REPLACEMENT = CALLS


MAIN_SYMBOLS = {
    **POOL_SYMBOLS,
    "ResetEffectSystem": RESET_SYSTEM,
    "InitMapEffects": INIT,
    "UpdateMapEffects": UPDATE,
    "ClearMapEffects": CLEAR,
    "DrawEffects": DRAW,
    "DrawEmptyEffect": EMPTY,
    "CreateTextureAnimationEffect": ANIMATE,
    "CreateTextureScrollEffect": SCROLL,
    "RemoveTextureEffects": REMOVE_TEXTURE,
    "InitRain": RAIN,
    "InitSnow": SNOW,
    "ClearWeather": CLEAR_WEATHER,
    "DrawPatternedScreenBlend": PATTERN,
    "SpawnLeaves": LEAVES,
    "SpawnWindDebris": DEBRIS,
    "SpawnAmbientWaterRipple": RIPPLE,
    "SpawnAmbientImpact": IMPACT,
    "CurrentMap": MAP,
    "WeatherDraw": DRAW_WEATHER,
    "GameTick": TICK,
    "FlameSprites": FLAMES,
    "EffectDrawFunctions": TABLE,
}


class MapMachine(PoolMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.cpu.mem_map(SCRATCH, 0x1000)
        self.dispatch = False
        self.mutations = {}
        self.boundaries = {entry: entry for entry in CALLS}
        for name in (
            "InitRain",
            "InitSnow",
            "ClearWeather",
            "UpdateMapEffects",
            "DrawPatternedScreenBlend",
            "SpawnLeaves",
            "SpawnWindDebris",
            "SpawnAmbientWaterRipple",
            "SpawnAmbientImpact",
        ):
            if name in symbols:
                entry = symbols[name]
                self.boundaries[self.redirects.get(entry, entry)] = entry
        for entry in self.boundaries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def on_random(self, cpu, address, size, data):
        super().on_random(cpu, address, size, data)
        self.events.append(("random", read(self, SEED, "<I")[0]))

    def boundary(self, cpu, address, size, data):
        address = self.boundaries[address]
        symbols = self.symbols
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        stack = cpu.reg_read(mips.UC_MIPS_REG_SP)
        if address == symbols.get("UpdateMapEffects"):
            if not self.dispatch:
                return
            self.events.append(("map", short(args[0]), stack))
        elif address == symbols.get("ClearWeather"):
            self.events.append(("clear_weather",))
            return
        elif address in (symbols.get("InitRain"), symbols.get("InitSnow")):
            self.events.append(
                (
                    "rain" if address == symbols.get("InitRain") else "snow",
                    signed(args[0]),
                )
            )
        elif address == symbols.get("DrawPatternedScreenBlend"):
            self.events.append(("pattern", *map(signed, args)))
        elif address in (symbols.get("SpawnLeaves"), symbols.get("SpawnWindDebris")):
            self.events.append(
                (
                    "leaves" if address == symbols.get("SpawnLeaves") else "debris",
                    read(self, args[0], "<4i"),
                    read(self, args[1], "<3i"),
                    *args[2 : 3 if address == symbols.get("SpawnWindDebris") else 4],
                )
            )
        elif address in (
            symbols.get("SpawnAmbientWaterRipple"),
            symbols.get("SpawnAmbientImpact"),
        ):
            self.events.append(
                (
                    "ripple"
                    if address == symbols.get("SpawnAmbientWaterRipple")
                    else "impact",
                )
            )
        else:
            self.events.append(
                (CALLS[address], args[0] if address in (FIRST, SECOND) else None, stack)
            )
        for target, payload in self.mutations.get(address, ()):
            put(self, target, payload)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machines, seed=0, player=True):
    for machine in machines:
        machine.dispatch = False
        machine.mutations = {}
    expected = reset(machines, POOL)
    for base, size in (
        (RESOURCE - 8, 24),
        (VIEW - 8, 48),
        (SEED - 8, 20),
        (ACTOR - 8, 0x220),
        (TICK - 8, 20),
        (FLAMES - 8, 196),
        (TABLE - 8, 88),
    ):
        expected[base] = bytearray((i * 31 + 79) & 255 for i in range(size))
    word(expected, PLAYER, ACTOR if player else 0)
    word(expected, ACTOR + 0x2C, POSITION)
    word(expected, SEED, seed)
    patch(
        expected,
        POSITION,
        struct.pack("<4i", 0x7FFFFFF0, -0x7FFFFFF0, -0x7FFFFFF0, -193),
    )
    patch(
        expected,
        VIEW,
        struct.pack("<6i", -0x7FFFFFF0, 300, 0x7FFFFFF0, 99999, -700, -99999),
    )
    for machine in machines:
        for base, region in expected.items():
            put(machine, base, bytes(region))
    return expected


def construct(expected, index, kind, symbols=MAIN_SYMBOLS):
    address = POOL + index * STRIDE
    cleared = expect_allocate(expected, address, index + 1, symbols)
    word(expected, address, kind)
    word(expected, address + 4, kind + 3)
    word(
        expected,
        symbols["EffectList"] + 8 if index == 0 else address - STRIDE + 8,
        address,
    )
    return [("allocate",), cleared, ("register", address)]


def check_constructors(machines, symbols=MAIN_SYMBOLS):
    expected = reset(machines, POOL, symbols=symbols)
    run(machines, expected, symbols["ResetEffectSystem"])
    run(machines, expected, symbols["DrawEmptyEffect"], (0xDEADBEEF,))
    for i in range(62):
        kind = i % 2 + 1
        events = construct(expected, i, kind, symbols)
        run(
            machines,
            expected,
            symbols["CreateTextureAnimationEffect"]
            if kind == 1
            else symbols["CreateTextureScrollEffect"],
            result=POOL + i * STRIDE + 12,
            events=events,
        )
    return 64


def check_selection(machines):
    cases = 0
    maps = list(range(-2, 23)) + [-32768, 32767, 0x10000, 0x1000F, -65528]
    for map_id, resource in itertools.product(maps, (-32768, 0, 16, 32767)):
        expected = setup(machines)
        patch(expected, RESOURCE, struct.pack("<h", resource), machines)
        mode, events = short(map_id), []
        if mode == 15 and resource != 16:
            events.append(("snow", 0))
        elif mode in (5, 6, 8, 15):
            events.append(("rain", int(mode == 8)))
        elif mode in (0, 9, 16, 17, 18, 19):
            speeds = {
                0: (-4, -8),
                9: (-4, -12),
                16: (-4, -4),
                17: (-4, -8),
                18: (-1, -3),
                19: (-4, -12),
            }[mode]
            for index, speed in enumerate(speeds):
                events += construct(expected, index, 2)
                patch(
                    expected,
                    POOL + index * STRIDE + 12,
                    struct.pack(
                        "<10h4B",
                        0,
                        0,
                        16,
                        64,
                        384,
                        index * 64,
                        960 + index * 16,
                        256,
                        0,
                        speed,
                        0,
                        0,
                        0,
                        0,
                    ),
                )
        run(machines, expected, INIT, (map_id,), events=events)
        patch(expected, WEATHER, struct.pack("<h", -17), machines)
        word(expected, BLOCKS, 0x80180000, machines)
        clear = mode in (0, 5, 6, 7, 8, 15)
        if clear:
            patch(expected, WEATHER, bytes(2))
            word(expected, BLOCKS, 0)
        run(
            machines,
            expected,
            CLEAR,
            (map_id,),
            events=[("clear_weather",)] if clear else [],
        )
        cases += 2
    return cases


def check_removal(machines, symbols=MAIN_SYMBOLS):
    cases = [
        (),
        (1,),
        (2,),
        (0,),
        (1, 1, 2),
        (4, 1, 2, 4),
        (1, 4, 2, 4),
        (2, 1, 4, 2),
        (-2147483648, -1, 0, 1, 2, 3, 2147483647),
    ]
    for priorities in cases:
        expected = reset(machines, POOL, symbols=symbols)
        active = seed_list(machines, expected, POOL, priorities, symbols=symbols)
        cursor = len(active)
        word(
            expected,
            symbols["EffectFreeCursor"],
            symbols["EffectFreeSlots"] + cursor * 4,
            machines,
        )
        # Use the original node sequence, including predecessors already removed.
        for i, (address, priority) in enumerate(zip(active, priorities)):
            if priority in (1, 2):
                predecessor = active[i - 1] if i else symbols["EffectList"]
                word(
                    expected,
                    predecessor + 8,
                    active[i + 1] if i + 1 < len(active) else 0,
                )
                cursor -= 1
                word(
                    expected,
                    symbols["EffectFreeCursor"],
                    symbols["EffectFreeSlots"] + cursor * 4,
                )
                word(expected, symbols["EffectFreeSlots"] + cursor * 4, address)
        run(machines, expected, symbols["RemoveTextureEffects"])
        if (
            priorities == (1, 1, 2)
            and read(machines[0], symbols["EffectList"] + 8, "<I")[0] != active[1]
        ):
            raise ValueError("adjacent removed node no longer remains linked")
    return len(cases)


def check_updates(machines):
    seeds = {0, 1, 0xFFFFFFFF}
    outcomes = set()
    for seed in range(100000):
        first_seed, first = next_random(seed)
        _, second = next_random(first_seed)
        outcome = (first & 63 == 0, first & 255 == 0, second & 15 == 0)
        if outcome not in outcomes:
            outcomes.add(outcome)
            seeds.add(seed)
    count = 0
    for map_id, seed, player in itertools.product(
        list(range(-1, 21)) + [0x10009, 0x10010, -65532, 32767, -32768],
        sorted(seeds),
        (False, True),
    ):
        expected = setup(machines, seed, player)
        mode, events = short(map_id), []

        def random15():
            nonlocal seed
            events.append(("random", seed))
            seed, value = next_random(seed)
            return value

        if mode in (9, 10):
            events.append(("pattern", 64 if mode == 9 else 96, 0, 1, 4))
        if player and mode in (4, 9, 16):
            value = random15()
            if mode == 4 and value & 63 == 0:
                events.append(("impact",))
            if mode in (9, 16) and value & 255 == 0:
                x, y, z, pad = read(machines[0], POSITION, "<4i")
                eye_x, _, eye_z, look_x, _, look_z = read(machines[0], VIEW, "<6i")
                position = (
                    signed(x + signed(look_x - eye_x)),
                    signed(y - 4096),
                    signed(z + signed(look_z - eye_z)),
                    pad,
                )
                events.append(
                    (
                        "debris" if mode == 9 else "leaves",
                        position,
                        (512, 2048, 0),
                        1,
                        *((0,) if mode == 16 else ()),
                    )
                )
        if player and random15() & 15 == 0:
            events.append(("ripple",))
        word(expected, SEED, seed)
        run(machines, expected, UPDATE, (map_id,), events=events)
        count += 1
    return count


def setup_dispatch(machines, symbols, campaign):
    expected = reset(machines, POOL, symbols=symbols)
    regions = [
        (symbols["GameTick"] - 8, 20),
        (symbols["FlameSprites"] - 8, 196),
        (symbols["EffectDrawFunctions"] - 8, 88),
    ]
    if campaign:
        regions.append((symbols["CurrentMap"] - 8, 18))
    for base, size in regions:
        expected[base] = bytearray((i * 31 + 79) & 255 for i in range(size))
    for machine in machines:
        machine.mutations = {}
        for base, region in expected.items():
            put(machine, base, bytes(region))
    return expected


def check_dispatch(machines, symbols=MAIN_SYMBOLS, campaign=True):
    count = 0
    for mode, weather, after, tick in itertools.product(
        (
            "empty",
            "normal",
            "skip_next",
            "self_remove",
            "replace_weather",
            "replace_after",
            *(("map_tick",) if campaign else ()),
        ),
        (0, 1, -1),
        (0, AFTER),
        (-2147483648, -1, 0, 1, 2, 3, 4, 2147483647),
    ):
        expected = setup_dispatch(machines, symbols, campaign)
        active = seed_list(
            machines, expected, POOL, [] if mode == "empty" else [4, 5], symbols=symbols
        )
        for i, address in enumerate(active):
            word(expected, address + 4, i, machines)
        word(
            expected,
            symbols["EffectDrawFunctions"],
            symbols["RemoveEffect"] if mode == "self_remove" else FIRST,
            machines,
        )
        word(expected, symbols["EffectDrawFunctions"] + 4, SECOND, machines)
        patch(expected, symbols["WeatherEnabled"], struct.pack("<h", weather), machines)
        word(expected, symbols["WeatherDraw"], WEATHER_CALL, machines)
        word(expected, symbols["WeatherAfterUpdate"], after, machines)
        if campaign:
            patch(expected, symbols["CurrentMap"], struct.pack("<h", -123), machines)
        word(expected, symbols["GameTick"], tick, machines)
        mutations, events = {}, []
        scratch_stack, main_stack = SCRATCH + 0x3E4, 0x801FEFE0
        if active:
            if mode == "self_remove":
                events.append(("remove", active[0]))
                word(expected, symbols["EffectList"] + 8, active[1])
                word(
                    expected,
                    symbols["EffectFreeCursor"],
                    symbols["EffectFreeSlots"] + 61 * 4,
                )
                word(expected, symbols["EffectFreeSlots"] + 61 * 4, active[0])
            else:
                events.append(("first", active[0], scratch_stack))
            if mode == "skip_next":
                mutations[FIRST] = [(active[0] + 8, bytes(4))]
                word(expected, active[0] + 8, 0)
            else:
                events.append(("second", active[1], scratch_stack))
            if mode == "replace_weather":
                mutations[FIRST] = [
                    (symbols["WeatherEnabled"], struct.pack("<h", 1)),
                    (symbols["WeatherDraw"], struct.pack("<I", REPLACEMENT)),
                ]
                patch(expected, symbols["WeatherEnabled"], struct.pack("<h", 1))
                word(expected, symbols["WeatherDraw"], REPLACEMENT)
                weather = 1
        if weather:
            events.append(
                (
                    "replacement" if mode == "replace_weather" else "weather",
                    None,
                    scratch_stack,
                )
            )
            if mode == "replace_after":
                mutations[WEATHER_CALL] = [
                    (symbols["WeatherAfterUpdate"], struct.pack("<I", REPLACEMENT))
                ]
                word(expected, symbols["WeatherAfterUpdate"], REPLACEMENT)
                events.append(("replacement", None, main_stack))
            elif after:
                events.append(("after", None, main_stack))
        if campaign:
            events.append(("map", -123, main_stack))
        if mode == "map_tick":
            tick = signed(tick + 1)
            mutations[symbols["UpdateMapEffects"]] = [
                (symbols["GameTick"], struct.pack("<i", tick))
            ]
            word(expected, symbols["GameTick"], tick)
        frame = tick & 3
        patch(
            expected,
            symbols["FlameSprites"] + 4 * 36 + 14,
            get(machines[0], symbols["FlameSprites"] + frame * 36 + 14, 2),
        )
        scratch = bytearray([0xAD] * 1024)
        for machine in machines:
            machine.dispatch = True
            machine.mutations = mutations
            machine.cpu.mem_write(SCRATCH, bytes(scratch))
        run(machines, expected, symbols["DrawEffects"], events=events)
        struct.pack_into("<I", scratch, 0x3FC, main_stack)
        for machine in machines:
            if machine.cpu.mem_read(SCRATCH, 1024) != scratch:
                raise ValueError(
                    "effect dispatch changed scratch outside its saved stack"
                )
        verify(machines, expected)
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before map-effect checks")
    machines = [MapMachine(original), MapMachine(rebuilt)]
    constructors = check_constructors(machines)
    selections = check_selection(machines)
    removals = check_removal(machines)
    updates = check_updates(machines)
    dispatches = check_dispatch(machines)
    print(
        f"Map effects: {constructors} construction/reset cases, {selections} selections/clears, {removals} removal lists, {updates} ambient updates and {dispatches} mutable-list/stack dispatches pass"
    )


if __name__ == "__main__":
    main()
