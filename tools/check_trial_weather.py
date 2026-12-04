#!/usr/bin/env python3
"""Check trial rain, snow and thunder using the existing weather expectations.

Allocation, RNG, transforms, movement, block resets and scratchpad dispatch run
directly, including independently linked C. Terrain heights, matrix/projection,
final line/sprite drawing and thunder audio/flash are supplied boundaries.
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
from check_graphics import put
from check_map_effects import SCRATCH
from check_particle_bursts import integer
from check_sprite_spawns import half
from check_trial_engine import bindings, independent_sources
from check_water_effects import peek
import check_weather as weather
import check_weather_drawing as drawing


class TrialWeatherMachine(drawing.WeatherDrawingMachine):
    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.cpu.mem_map(SCRATCH, 0x1000)
        self.dispatching = False
        self.callbacks = {
            self.redirects.get(symbols[name], symbols[name]): name
            for name in ("DrawRain", "DrawSnow", "UpdateThunder")
        }
        for entry in self.callbacks:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.callback, begin=entry, end=entry
            )

    def callback(self, cpu, address, size, data):
        if not self.dispatching:
            return
        name = self.callbacks[address]
        stack = 0x801FEFE0 if name == "UpdateThunder" else SCRATCH + 0x3E4
        if cpu.reg_read(mips.UC_MIPS_REG_SP) != stack:
            raise ValueError(f"trial weather callback stack differs: {name}")
        self.events.append(("callback", name))


def dispatch_setup(machines, symbols):
    expected = drawing.prepare(machines, [-4], symbols=symbols)
    # Flame animation and weather templates are adjacent; own their shared guards.
    first = symbols["FlameSprites"] - 8
    last = symbols["SnowSprite"] + 36 + 8
    templates = bytearray((i * 31 + 79) & 255 for i in range(last - first))
    for name in ("RainSplashSprite", "SnowSprite"):
        base = symbols[name] - 8
        region = expected.pop(base)
        templates[base - first : base - first + len(region)] = region
    expected[first] = templates
    limit = symbols["ModelDepthLimit"] - 8
    expected[limit].extend(
        bytes(symbols["GameTick"] + 12 - limit - len(expected[limit]))
    )
    expected[symbols["EffectList"] - 8] = bytearray(b"\x69" * 28)
    pool.word(expected, symbols["EffectList"] + 8, 0)
    pool.word(expected, symbols["WeatherAfterUpdate"], 0)
    half(expected, symbols["ThunderTime"], 4)
    half(expected, symbols["ThunderDelay"], 1)
    for machine in machines:
        machine.dispatching = False
        machine.line_projection = (400, ((0, 0), (20, 30), (0, 0)))
        machine.sprite_projection = (400, (17, -19))
        for base, region in expected.items():
            put(machine, base, bytes(region))
    return expected


def dispatch_tick(machines, expected, symbols, math_machine, tick):
    pool.word(expected, symbols["GameTick"], 0x7FFFFFFE + tick, machines)
    events, heights = [], []
    if integer(expected, symbols["WeatherEnabled"], "<h"):
        entry = integer(expected, symbols["WeatherDraw"], "<I")
        name = "DrawRain" if entry == symbols["DrawRain"] else "DrawSnow"
        events.append(("callback", name))
        calls, heights, stop = drawing.expected_tick(
            expected,
            entry,
            machines[0].line_projection,
            machines[0].sprite_projection,
            math_machine,
            symbols,
        )
        if stop is not None:
            raise ValueError("unexpected weather stop in carried trial sequence")
        events.extend(calls)
        after = integer(expected, symbols["WeatherAfterUpdate"], "<I")
        if after:
            if after != symbols["UpdateThunder"]:
                raise ValueError("unowned trial weather callback")
            events.append(("callback", "UpdateThunder"))
            events.extend(weather.thunder(expected, symbols))
    flame = symbols["FlameSprites"]
    pool.patch(
        expected,
        flame + 4 * 36 + 14,
        peek(expected, flame + ((tick + 2) & 3) * 36 + 14, 2),
    )
    for machine in machines:
        machine.dispatching = True
        machine.heights = heights
        machine.height_index = 0
        machine.cpu.mem_write(SCRATCH, b"\xad" * 1024)
    weather.run(machines, expected, symbols["DrawEffects"], events=events)
    for machine in machines:
        machine.dispatching = False
        if (
            machine.cpu.mem_read(SCRATCH, 512) != b"\xad" * 512
            or struct.unpack("<I", machine.cpu.mem_read(SCRATCH + 0x3FC, 4))[0]
            != 0x801FEFE0
        ):
            raise ValueError("trial weather dispatch damaged its scratchpad guards")
    return events


def check_carried(machines, symbols, math_machine):
    count, submissions, flashes, sounds = 0, 0, 0, 0
    for (name, argument), after in itertools.product(
        (("InitRain", 1), ("InitSnow", 0), ("InitSnow", 1)),
        (0, symbols["UpdateThunder"]),
    ):
        expected = dispatch_setup(machines, symbols)
        pool.word(expected, symbols["WeatherAfterUpdate"], after, machines)
        events = weather.initialize(
            expected,
            symbols[name],
            argument,
            argument,
            0x31,
            False,
            symbols,
            campaign_thunder=False,
        )
        weather.run(machines, expected, symbols[name], (argument,), events, result=0)
        count += 1
        for tick in range(160):
            if tick == 32:
                density = "SetRainDensity" if name == "InitRain" else "SetSnowDensity"
                half(
                    expected,
                    symbols["WeatherCountStep"],
                    integer(expected, symbols["WeatherBlockCount"], "<h") // 8,
                )
                weather.run(machines, expected, symbols[density], (0,))
                count += 1
            elif tick in (64, 68, 128):
                control = {
                    64: "DisableWeather",
                    68: "EnableWeather",
                    128: "ClearWeather",
                }[tick]
                half(expected, symbols["WeatherEnabled"], int(tick == 68))
                if tick == 128:
                    pool.word(expected, symbols["WeatherBlocks"], 0)
                weather.run(machines, expected, symbols[control])
                count += 1
            events = dispatch_tick(machines, expected, symbols, math_machine, tick)
            submissions += sum(event[0] in ("line", "sprite") for event in events)
            flashes += sum(event[0] == "flash" for event in events)
            sounds += sum(event[0] == "sound" for event in events)
            count += 1
    if not flashes or not sounds:
        raise ValueError("carried trial thunder missed its flash/audio transition")
    print(
        f"Trial carried weather: 960 dispatcher ticks / {submissions} submissions / "
        f"{flashes} flashes / {sounds} sounds; trial rain suppression and snow callback retention pass",
        flush=True,
    )
    return count


def check():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before weather checks")
    symbols = bindings()
    symbols.update(MemoryBase=0x800DB000, RandomSeed=0x800CBE38)
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (rebuilt, sources))
    machines = [
        weather.WeatherMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts = {}
    counts["initialization"] = weather.check_initialization(
        machines, symbols, campaign_thunder=False
    )
    counts["controls"], counts["density traps"] = weather.check_controls(
        machines, symbols
    )
    counts["thunder ticks"] = weather.check_thunder(machines, symbols)
    counts["respawns"] = weather.check_respawn(machines, symbols)
    print(f"Trial weather state: {counts}", flush=True)
    machines = [
        TrialWeatherMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    math_machine = weather.WeatherMachine(original, symbols=symbols, gp=gp)
    counts["drawing returns"], counts["scale stops"] = drawing.check(
        machines, math_machine, symbols
    )
    print(
        f"Trial weather drawing: {counts['drawing returns']} returns / {counts['scale stops']} stops",
        flush=True,
    )
    counts["carried operations"] = check_carried(machines, symbols, math_machine)
    print(
        f"Trial weather: {sum(counts.values())} retail/rebuilt/independent cases pass; {counts}",
        flush=True,
    )


if __name__ == "__main__":
    check()
