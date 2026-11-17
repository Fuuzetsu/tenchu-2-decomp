#!/usr/bin/env python3
"""Check trial sprite construction, motion and carried scratchpad dispatch.

Uses existing pool, RNG and sprite expectations. Actual construction, callbacks,
rotation, dispatcher and removal execute; projection and final sprite submission
are supplied. Trial's empty smoke motion is preserved, including stalled aging.
These instruction/state checks do not establish pixels or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

import check_effect_pool as pool
from check_geometry import ROOT
from check_graphics import get, put
from check_map_effects import SCRATCH
import check_sprite_effects as sprites
import check_sprite_spawns as spawns
from check_trial_engine import bindings, independent_sources
import check_water_effects as water


class TrialSpriteMachine(sprites.SpriteMachine, water.WaterMachine):
    sound = spawns.SpriteSpawnMachine.sound

    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(
            image,
            symbols=symbols,
            gp=gp,
            sources=sources,
            empty_motions=(symbols["DrawSmokeSpriteEffect"],),
        )
        self.cpu.mem_map(SCRATCH, 0x1000)
        self.dispatching = False
        entry = self.redirects.get(
            symbols["DrawSpriteEffect"], symbols["DrawSpriteEffect"]
        )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.dispatch_entry, begin=entry, end=entry
        )
        entry = self.redirects.get(symbols["PlayActorSound"], symbols["PlayActorSound"])
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.sound, begin=entry, end=entry)

    def dispatch_entry(self, cpu, address, size, data):
        self.record = cpu.reg_read(mips.UC_MIPS_REG_A0)
        if self.dispatching and cpu.reg_read(mips.UC_MIPS_REG_SP) != SCRATCH + 0x3E4:
            raise ValueError("trial sprite handler did not use the scratchpad stack")


def setup(machines, symbols, initial=0, seed=1, case=0):
    positions = (
        (0, 0, 0, 17),
        (-1, -32768, -5, -19),
        (2147483647, -2147483648, -17, 0x12345678),
    )
    expected, active = water.prepare(
        machines, initial, positions[case % 3], seed, symbols
    )
    del expected[symbols["WaterSplashSprite"] - 8]
    templates = [
        symbols[name]
        for name in (
            "FlameSprites",
            "DustSprite",
            "SmokeSprite",
            "SmallSmokeSprite",
            "SmokePuffSprite",
            "WaterSplashSprite",
            "BubbleSprite",
            "HitSparkSprite",
            "WeaponSparkSprite",
            "ExplosionSprites",
            "EmberSprite",
        )
    ]
    for base, size in (
        (min(templates), max(templates) + 36 - min(templates)),
        (spawns.VELOCITY, 16),
    ):
        value = b"\x69" * 8 + bytes((i * 37 + 19) & 255 for i in range(size))
        value += b"\x96" * 8
        expected[base - 8] = bytearray(value)
        for machine in machines:
            put(machine, base - 8, value)
    return expected, active


def spawn(machines, expected, active, symbols, name, args):
    events = []
    for machine in machines:
        machine.random.clear()
    predict = {
        "SpawnMovementTrail": spawns.trail,
        "SpawnSmoke": spawns.smoke,
        "SpawnFlame": spawns.flame,
        "SpawnDispersingSmoke": spawns.dispersing,
        "SpawnHitSparks": spawns.sparks,
        "SpawnExplosion": spawns.explosion,
    }[name]
    if name in ("SpawnSmoke", "SpawnExplosion"):
        predict(expected, active, *args, events, machines[0], symbols)
    else:
        predict(expected, active, *args, events, symbols)
    pool.run(machines, expected, symbols[name], args, events=events)
    randoms = sum(event[0] == "random" for event in events)
    if any(len(machine.random) != randoms for machine in machines):
        raise ValueError("trial sprite constructor RNG count differs")


def check_spawns(machines, symbols):
    counts = dict(constructors=0, trails=0, smoke=0, flames=0, dispersing=0, aliases=0)
    for initial in (0, 61, 62):
        expected, active = setup(machines, symbols, initial)
        events = []
        record = water.construct(expected, active, 6, 7, events, symbols)
        pool.run(
            machines,
            expected,
            symbols["CreateSpriteEffect"],
            result=record + 12,
            events=events,
        )
        counts["constructors"] += 1
    velocities = ((1, -2, 3, 17), (-32768, 32767, -1, -19), (32767, -32768, -32768, 31))
    for initial, seed, kind, weather, velocity in itertools.product(
        (0, 61, 62),
        (0, 1, 0xFFFFFFFF),
        (-2147483648, -1, 0, 1, 2, 65536, 2147483647),
        (-1, 0, 1),
        velocities,
    ):
        expected, active = setup(machines, symbols, initial, seed, counts["trails"])
        spawns.half(expected, symbols["WeatherEnabled"], weather, machines)
        pool.patch(expected, spawns.VELOCITY, struct.pack("<4h", *velocity), machines)
        spawn(
            machines,
            expected,
            active,
            symbols,
            "SpawnMovementTrail",
            (water.POSITION, spawns.VELOCITY, kind),
        )
        counts["trails"] += 1
    for initial, seed, kind, weather in itertools.product(
        (0, 61, 62), (0, 1, 0xFFFFFFFF), (-1, 0, 1, 2, 3, 4, 5, 65536), (-1, 0, 1)
    ):
        expected, active = setup(machines, symbols, initial, seed, counts["smoke"])
        spawns.half(expected, symbols["WeatherEnabled"], weather, machines)
        spawn(machines, expected, active, symbols, "SpawnSmoke", (water.POSITION, kind))
        counts["smoke"] += 1
    for initial, size, lifetime in itertools.product(
        (0, 61, 62),
        (-32769, -1, 0, 1, 1024, 32767, 65536),
        (-32769, -1, 0, 1, 8, 32767, 65535, 65536, 2147483647),
    ):
        expected, active = setup(machines, symbols, initial, case=counts["flames"])
        spawn(
            machines,
            expected,
            active,
            symbols,
            "SpawnFlame",
            (water.POSITION, size, lifetime),
        )
        counts["flames"] += 1
    for initial, seed, kind, velocity in itertools.product(
        (0, 61, 62),
        (0, 1, 0xFFFFFFFF),
        (-1, 0, 1, 2, 3, 4, 2147483647),
        (
            (1, -2, 3, 17),
            (2147483647, -2147483648, -32769, -1),
            (65536, -65537, 32768, 29),
        ),
    ):
        expected, active = setup(machines, symbols, initial, seed, counts["dispersing"])
        pool.patch(expected, spawns.VELOCITY, struct.pack("<4i", *velocity), machines)
        spawn(
            machines,
            expected,
            active,
            symbols,
            "SpawnDispersingSmoke",
            (water.POSITION, spawns.VELOCITY, kind),
        )
        counts["dispersing"] += 1
    for name, value, initial, source in itertools.product(
        ("SpawnMovementTrail", "SpawnSmoke", "SpawnDispersingSmoke", "SpawnFlame"),
        (-1, 0, 1, 2, 3, 4),
        (0, 62),
        (water.POOL + 12, water.POOL + 4 * pool.STRIDE + 12),
    ):
        expected, active = setup(machines, symbols, initial, 0xFFFFFFFF, 2)
        args = (
            (source, value)
            if name == "SpawnSmoke"
            else (source, value, -1)
            if name == "SpawnFlame"
            else (source, source + 8, value)
        )
        spawn(machines, expected, active, symbols, name, args)
        counts["aliases"] += 1
    for name, args, weather in (
        ("SpawnMovementTrail", (0, 0, 0), 1),
        ("SpawnMovementTrail", (water.POSITION, 0, -1), 0),
        ("SpawnMovementTrail", (water.POSITION, 0, 65536), 0),
        ("SpawnSmoke", (0, -1), 0),
        ("SpawnSmoke", (0, 5), 0),
        ("SpawnSmoke", (0, 0), 1),
    ):
        expected, active = setup(machines, symbols)
        spawns.half(expected, symbols["WeatherEnabled"], weather, machines)
        spawn(machines, expected, active, symbols, name, args)
        counts["aliases"] += 1
    return counts


def check_carried(machines, symbols):
    table = get(machines[0], symbols["EffectDrawFunctions"], 60)
    if struct.unpack_from("<I", table, 7 * 4)[0] != symbols["DrawSpriteEffect"]:
        raise ValueError("retail trial sprite handler changed")
    expected, active = setup(machines, symbols)
    for base, value in (
        (symbols["EffectDrawFunctions"] - 8, b"\x69" * 8 + table + b"\x96" * 8),
        (symbols["GameTick"] - 8, b"\x69" * 8 + bytes(4) + b"\x96" * 8),
    ):
        expected[base] = bytearray(value)
        for machine in machines:
            put(machine, base, value)
    pool.patch(expected, spawns.VELOCITY, struct.pack("<4i", 1, -2, 3, 17), machines)
    calls = (
        [
            ("SpawnMovementTrail", (water.POSITION, spawns.VELOCITY, kind))
            for kind in (0, 1, 2)
        ]
        + [("SpawnSmoke", (water.POSITION, kind)) for kind in (0, 1, 2, 3)]
        + [
            ("SpawnDispersingSmoke", (water.POSITION, spawns.VELOCITY, 0)),
            ("SpawnFlame", (water.POSITION, 1024, 10)),
            ("SpawnHitSparks", (water.POSITION, 0)),
            ("SpawnHitSparks", (water.POSITION, 1)),
            ("SpawnExplosion", (water.POSITION, 0)),
            ("SpawnExplosion", (water.POSITION, 1)),
            ("SpawnExplosion", (water.POSITION, 2)),
        ]
    )
    for name, args in calls:
        spawn(machines, expected, active, symbols, name, args)
    empty = (symbols["DrawSmokeSpriteEffect"],)
    frozen = {
        record: water.peek(expected, record + 12, 236)
        for record in active
        if sprites.integer(expected, record + 12 + 0xDC, "<I") in empty
    }
    if len(frozen) != 2:
        raise ValueError("carried trial cases did not construct both empty smoke modes")
    submissions = 0
    for tick in range(112):
        if tick == 95:
            if set(active) != set(frozen) or any(
                water.peek(expected, record + 12, 236) != state
                for record, state in frozen.items()
            ):
                raise ValueError(
                    "trial empty smoke callbacks did not retain their payloads"
                )
        if tick == 96:
            for record in frozen:
                payload = record + 12
                count = sprites.integer(expected, payload + 0x12, "<h")
                lifetime = sprites.integer(expected, payload + 0xCC, "<h")
                spawns.half(
                    expected, payload + 0xBC + (count - 1) * 2, lifetime, machines
                )
        pool.word(expected, symbols["GameTick"], 0x7FFFFFFE + tick, machines)
        events, draws = [], []
        for record in list(active):
            next_events, next_draws, trap = sprites.expected_update(
                expected,
                active,
                record,
                (16, (17, -19)),
                {},
                symbols=symbols,
                empty_motions=empty,
            )
            if trap is not None:
                raise ValueError("unexpected trap in carried trial sprite sequence")
            events += next_events
            draws += next_draws
        flame = symbols["FlameSprites"]
        pool.patch(
            expected,
            flame + 4 * 36 + 14,
            water.peek(expected, flame + ((tick + 2) & 3) * 36 + 14, 2),
        )
        for machine in machines:
            machine.dispatching = True
            machine.projection = (16, (17, -19))
            machine.draws.clear()
            machine.cpu.mem_write(SCRATCH, b"\xad" * 1024)
        pool.run(machines, expected, symbols["DrawEffects"], events=events)
        for machine in machines:
            machine.dispatching = False
            if machine.draws != draws:
                raise ValueError("carried trial sprite submissions differ")
            if (
                machine.cpu.mem_read(SCRATCH, 512) != b"\xad" * 512
                or struct.unpack("<I", machine.cpu.mem_read(SCRATCH + 0x3FC, 4))[0]
                != 0x801FEFE0
            ):
                raise ValueError("trial sprite dispatch damaged its scratchpad guards")
        submissions += len(draws)
    if active:
        raise ValueError("trial empty callbacks bypassed dispatcher lifetime removal")
    print(
        f"Trial carried sprites: {len(calls)} spawns / 112 ticks / {submissions} submissions; empty smoke retention/removal pass",
        flush=True,
    )
    return len(calls) + 112


def check_explosions(machines, symbols):
    count = 0
    kinds = (-2147483648, -1, 0, 1, 2, 3, 65536, 65538, 2147483647)
    for initial, seed, kind, position in itertools.product(
        (0, 56, 61, 62), (0, 1, 0xFFFFFFFF), kinds, range(3)
    ):
        expected, active = setup(machines, symbols, initial, seed, position)
        spawn(
            machines,
            expected,
            active,
            symbols,
            "SpawnExplosion",
            (water.POSITION, kind),
        )
        if any(
            len(machine.random) != (96 if kind == 0 else 30) for machine in machines
        ):
            raise ValueError("trial explosion RNG count differs")
        count += 1
    for kind, (initial, source) in itertools.product(
        (0, 1, 2),
        (
            (0, water.POOL),
            (0, water.POOL + 12),
            (61, water.POOL + 60 * pool.STRIDE),
            (62, water.POOL + 4 * pool.STRIDE + 12),
            (0, symbols["RandomSeed"] - 4),
            (62, symbols["RandomSeed"] - 4),
        ),
    ):
        expected, active = setup(machines, symbols, initial, case=2)
        spawn(machines, expected, active, symbols, "SpawnExplosion", (source, kind))
        count += 1
    for victim, kind in itertools.product((0, 61), (0, 1, 2)):
        expected, active = setup(machines, symbols, 62)
        for i, record in enumerate(active):
            pool.word(expected, record, 4 if i == victim else i % 4, machines)
        spawn(
            machines,
            expected,
            active,
            symbols,
            "SpawnExplosion",
            (water.POSITION, kind),
        )
        count += 1
    return count


def check():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before sprite checks")
    symbols = bindings()
    symbols["RandomSeed"] = 0x800CBE38
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    machines = [
        TrialSpriteMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in ((original, ()), (rebuilt, ()), (rebuilt, sources))
    ]
    counts = check_spawns(machines, symbols)
    counts["explosions"] = check_explosions(machines, symbols)
    print(f"Trial sprite construction: {counts}", flush=True)
    counts["motion returns"], counts["motion traps"] = sprites.check_owned(
        machines, symbols, (symbols["DrawSmokeSpriteEffect"],)
    )
    print(
        f"Trial sprite motion: {counts['motion returns']} returns / {counts['motion traps']} traps",
        flush=True,
    )
    counts["carried operations"] = check_carried(machines, symbols)
    print(
        f"Trial sprites: {sum(counts.values())} retail/rebuilt/independent cases pass; {counts}",
        flush=True,
    )


if __name__ == "__main__":
    check()
