#!/usr/bin/env python3
"""Check recovered effect routing and burst tables through relocated consumers.

All fifteen routes are checked with supplied handlers. Carried particle sequences
execute the real pool, constructors, weighted/directed initialization, scratchpad
dispatch, integration and removal. Projection, matrix composition, final tiles
and the campaign map-effect callback remain supplied. This is not ordinary play.
"""

from collections import Counter
import json
import re
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_fixture
from check_actor_setup import read
import check_effect_pool as pool
from check_geometry import ROOT, SOURCE_ARENA
from check_graphics import put
import check_map_effects as dispatch
import check_particle_bursts as bursts
import check_point_effects as points
from check_trial_camera import verified_images
import check_water_effects as water

CODE, DATA = SOURCE_ARENA, SOURCE_ARENA + 0x8000
SIZE = 540
HANDLERS = (
    "DrawWeaponTrail",
    "DrawPointEffect",
    "DrawRectangleEffect",
    "DrawLineTrail",
    "DrawTextureAnimationEffect",
    "InitTextureScrollEffect",
    "DrawTextureScrollEffect",
    "DrawSpriteEffect",
    "DrawProjectedQuadEffect",
    "DrawBloodEffect",
    "DrawBloodPool",
    "DrawFragmentEffect",
    "DrawQuadEffect",
    "DrawWaterRipple",
    "DrawEmptyEffect",
)
DATA_OFFSETS = {
    "EffectDrawFunctions": 0,
    "PointBurstWeights": 60,
    "PointBurstShifts": 252,
    "RectangleBurstWeights": 300,
    "RectangleBurstShifts": 492,
}


def symbols_for(target):
    symbols = (
        dispatch.MAIN_SYMBOLS | bursts.MAIN_SYMBOLS | points.MAIN_SYMBOLS
        if target == "game.exe"
        else {"RandomSeed": 0x800CBE38}
    )
    return symbols | {
        name: int(at, 16)
        for name, at in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / f"config/{target}.symbols.ld").read_text(),
        )
    }


def source_pack(target, symbols, initial):
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    names = {"DrawEffects", "InitPointBurst", "InitRectangleBurst"}
    selected = [unit for unit in units if names.intersection(unit.get("functions", ()))]
    wrapper = ROOT / f".build/fixtures/effect_data_{target.replace('.', '_')}.c"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '#include "../../src/game.exe/effect_dispatch_data.c"\n'
        '#include "../../src/game.exe/particle_burst_data.c"\n'
        + "".join(f'#include "../../{unit["source"]}"\n' for unit in selected)
    )
    gp = sorted({name for unit in selected for name in unit.get("gp_externs", ())})
    code = compile_fixture(wrapper, CODE, gp, data_address=DATA, target=target)
    if code[DATA - CODE :] != initial:
        raise ValueError("independent effect initializer differs from retail")
    linked = {
        name: int(at, 16) & 0xFFFFFFFF
        for at, _, name in (
            line.split()
            for line in subprocess.check_output(
                [PREFIX + "nm", "--defined-only", wrapper.with_suffix(".elf")],
                text=True,
            ).splitlines()
        )
    }
    entries = []
    for unit in selected:
        for name in unit["functions"]:
            assert CODE <= linked[name] < DATA
            entries.append((symbols[name], linked[name] - CODE))
    for name, offset in DATA_OFFSETS.items():
        assert linked[name] == DATA + offset
    result = [(CODE, code, entries)]
    address = CODE + 0x10000
    consumers = {
        "ResetEffects",
        "CreatePointEffect",
        "CreateRectangleEffect",
        "DrawPointEffect",
        "DrawRectangleEffect",
        "SetEffectTransform",
    }
    for unit in units:
        if not consumers.intersection(unit.get("functions", ())):
            continue
        code = compile_fixture(
            ROOT / unit["source"], address, unit.get("gp_externs", ()), target=target
        )
        assert len(code) == unit["size"]
        original = 0x80011800 + int(unit["start"], 0)
        result.append(
            (
                address,
                code,
                [
                    (symbols[name], symbols[name] - original)
                    for name in unit["functions"]
                ],
            )
        )
        address = (address + len(code) + 15) & ~15
    return result


def install_data(machine, original, source):
    if not source:
        return
    start = original["EffectDrawFunctions"]
    put(machine, start, b"\xd3" * SIZE)

    def reject(cpu, access, address, size, value, data):
        raise ValueError(f"relocated effect consumer read original data: {address:#x}")

    for at in (start, start & 0x1FFFFFFF):
        machine.cpu.hook_add(
            unicorn.UC_HOOK_MEM_READ, reject, begin=at, end=at + SIZE - 1
        )


def seed_data(machine, expected, initial):
    at = machine.symbols["EffectDrawFunctions"] - 8
    expected[at] = bytearray(b"\x69" * 8 + initial + b"\x96" * 8)
    put(machine, at, bytes(expected[at]))


def seed_frame(machine, expected):
    s = machine.symbols
    first = min(s["GameTick"], s["ModelDepthLimit"]) - 8
    end = max(s["GameTick"], s["ModelDepthLimit"]) + 12
    for at, size in ((s["FlameSprites"] - 8, 196), (first, end - first)):
        expected[at] = bytearray((i * 31 + 79) & 255 for i in range(size))
        put(machine, at, bytes(expected[at]))
    if "CurrentMap" in s:
        at = s["CurrentMap"] - 8
        expected[at] = bytearray(b"\x69" * 8 + b"\x03\0" + b"\x96" * 8)
        put(machine, at, bytes(expected[at]))


def finish_frame(machine, expected, tick, events):
    s = machine.symbols
    pool.word(expected, s["GameTick"], tick, [machine])
    flame = s["FlameSprites"]
    pool.patch(
        expected,
        flame + 4 * 36 + 14,
        water.peek(expected, flame + (tick & 3) * 36 + 14, 2),
    )
    if "UpdateMapEffects" in s:
        events.append(("map", 3, 0x801FEFE0))
    machine.cpu.mem_write(dispatch.SCRATCH, b"\xad" * 1024)
    pool.run([machine], expected, s["DrawEffects"], events=events)
    assert machine.cpu.mem_read(dispatch.SCRATCH, 512) == b"\xad" * 512
    assert read(machine, dispatch.SCRATCH + 0x3FC, "<I")[0] == 0x801FEFE0


class RoutingMachine(pool.PoolMachine):
    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.cpu.mem_map(dispatch.SCRATCH, 0x1000)
        self.changes = {}
        self.calls = Counter()
        self.routes = {
            self.redirects.get(symbols[name], symbols[name]): name for name in HANDLERS
        }
        if "UpdateMapEffects" in symbols:
            self.routes[symbols["UpdateMapEffects"]] = "map"
        for at in self.routes:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.route, begin=at, end=at)

    def route(self, cpu, address, size, data):
        name = self.routes[address]
        argument = cpu.reg_read(mips.UC_MIPS_REG_A0)
        stack = cpu.reg_read(mips.UC_MIPS_REG_SP)
        self.events.append((name, argument, stack))
        for at, value in self.changes.get((name, self.calls[name]), ()):
            put(self, at, value)
        self.calls[name] += 1
        cpu.reg_write(mips.UC_MIPS_REG_V0, 0xDEADBEEF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def check_routes(machine, initial):
    s = machine.symbols
    count = 0
    cases = [(index,) for index in range(15)] + [
        tuple(range(15)),
        tuple(reversed(range(15))),
    ]
    for mode in range(len(cases) + 3):
        kinds = cases[mode] if mode < len(cases) else (0, 1, 2)
        expected = pool.reset([machine], dispatch.POOL, symbols=s)
        seed_data(machine, expected, initial)
        seed_frame(machine, expected)
        active = pool.seed_list(
            [machine], expected, dispatch.POOL, [4] * len(kinds), symbols=s
        )
        for at, kind in zip(active, kinds):
            pool.word(expected, at + 4, kind, [machine])
        machine.changes, machine.calls = {}, Counter()
        routes = [HANDLERS[kind] for kind in kinds]
        if mode >= len(cases):
            case = mode - len(cases)
            if case == 0:
                at, value = active[1] + 4, struct.pack("<i", 14)
                routes[1] = HANDLERS[14]
            elif case == 1:
                at, value = (
                    s["EffectDrawFunctions"] + 4,
                    struct.pack("<I", s[HANDLERS[14]]),
                )
                routes[1] = HANDLERS[14]
            else:
                at, value = active[0] + 8, struct.pack("<I", active[2])
                active = [active[0], active[2]]
                routes = [routes[0], routes[2]]
            machine.changes[(HANDLERS[0], 0)] = [(at, value)]
            pool.patch(expected, at, value)
        events = [
            (name, at, dispatch.SCRATCH + 0x3E4) for name, at in zip(routes, active)
        ]
        finish_frame(machine, expected, mode, events)
        count += 1
    return count


class ParticleMachine(points.PointMachine):
    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.cpu.mem_map(dispatch.SCRATCH, 0x1000)
        self.invoked = []
        self.frame_projections = []
        self.particles = {
            self.redirects.get(symbols[name], symbols[name]): name
            for name in ("DrawPointEffect", "DrawRectangleEffect")
        }
        for at in self.particles:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.begin_particle, begin=at, end=at
            )
        if "UpdateMapEffects" in symbols:
            at = symbols["UpdateMapEffects"]
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.map_effects, begin=at, end=at)

    def begin_particle(self, cpu, address, size, data):
        self.record = cpu.reg_read(mips.UC_MIPS_REG_A0)
        self.project_index = 0
        self.projections = self.frame_projections
        self.invoked.append((self.particles[address], self.record))
        assert cpu.reg_read(mips.UC_MIPS_REG_SP) == dispatch.SCRATCH + 0x3E4

    def map_effects(self, cpu, address, size, data):
        self.events.append(
            (
                "map",
                cpu.reg_read(mips.UC_MIPS_REG_A0),
                cpu.reg_read(mips.UC_MIPS_REG_SP),
            )
        )
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def check_carried(machine, initial):
    s = machine.symbols
    expected, active = water.prepare([machine], 0, (100, -200, 300, -17), 1, s)
    seed_data(machine, expected, initial)
    seed_frame(machine, expected)
    pool.word(expected, s["ModelDepthLimit"], 100, [machine])
    expected[bursts.CONTROLS - 8] = bytearray(
        b"\x69" * 8
        + struct.pack(
            "<16h",
            32767,
            -32768,
            71,
            1234,
            -61,
            32767,
            -32768,
            -1234,
            -32768,
            -71,
            32767,
            777,
            101,
            -197,
            307,
            -777,
        )
        + b"\x96" * 8
    )
    put(machine, bursts.CONTROLS - 8, bytes(expected[bursts.CONTROLS - 8]))
    cases, constructors, submissions, updates = {}, 0, 0, 0
    for tick in range(32):
        if tick in (0, 16):
            assert not active
            for rectangle in (False, True):
                events = []
                record = water.construct(
                    expected,
                    active,
                    5 if rectangle else 4,
                    2 if rectangle else 1,
                    events,
                    s,
                )
                pool.run(
                    [machine],
                    expected,
                    s["CreateRectangleEffect" if rectangle else "CreatePointEffect"],
                    result=record + 12,
                    events=events,
                )
                payload = record + 12
                constructors += 1
                if tick == 16 and not rectangle:
                    bursts.initialize_directed(
                        expected, payload, water.POSITION, bursts.CONTROLS, -197, s
                    )
                    entry, value = "InitDirectedPointBurst", -197
                    put(machine, 0x801FEE00, b"\x73" * 512)
                else:
                    value = -3 if rectangle else 5
                    bursts.initialize(
                        expected,
                        payload,
                        water.POSITION,
                        bursts.CONTROLS,
                        value,
                        int(rectangle),
                        s,
                    )
                    entry = "InitRectangleBurst" if rectangle else "InitPointBurst"
                pool.run(
                    [machine],
                    expected,
                    s[entry],
                    (payload, water.POSITION, bursts.CONTROLS, value),
                )
                pool.patch(expected, payload + 0xD0, b"\xf0\x20\x80", [machine])
                pool.patch(
                    expected, payload + 0xD4, struct.pack("<3h", 7, -5, 0), [machine]
                )
                pool.patch(
                    expected,
                    payload + 0xDC,
                    struct.pack("<2h", -2 if rectangle else 0, 8 if rectangle else 6),
                    [machine],
                )
                pool.patch(
                    expected,
                    payload + 0xE2,
                    struct.pack("<hI2h", 1, 0, 3, 5),
                    [machine],
                )
                cases[record] = rectangle
        projections = [
            (((0, 0), (-160, -120), (161, 120)), (0, -4, 400, 404)[(tick + group) % 4])
            for group in range(4)
        ]
        machine.frame_projections = projections
        machine.invoked.clear()
        events, invoked = [], []
        for record in active[:]:
            rectangle = cases[record]
            invoked.append(
                ("DrawRectangleEffect" if rectangle else "DrawPointEffect", record)
            )
            events.extend(
                points.expected_update(
                    expected, active, record, rectangle, projections, 100, s
                )
            )
        updates += len(invoked)
        submissions += sum(event[0] == "tile" for event in events)
        finish_frame(machine, expected, tick, events)
        assert machine.invoked == invoked
    assert not active
    assert read(machine, s["EffectFreeCursor"], "<I")[0] == s["EffectFreeSlots"]
    return dict(
        frames=32, constructors=constructors, updates=updates, tiles=submissions
    )


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        s = symbols_for(target)
        gp = int(specs[target]["gp"], 0)
        start = s["EffectDrawFunctions"]
        at = start - int(specs[target]["load"], 0) + specs[target]["header_size"]
        initial = original[at : at + SIZE]
        assert struct.unpack_from("<15I", initial) == tuple(
            s[name] for name in HANDLERS
        )
        for name, offset in DATA_OFFSETS.items():
            assert s[name] == start + offset
        sources = source_pack(target, s, initial)
        results = []
        for image, source in ((original, False), (rebuilt, False), (original, True)):
            bindings = s | (
                {name: DATA + offset for name, offset in DATA_OFFSETS.items()}
                if source
                else {}
            )

            def machine(kind):
                result = kind(
                    image, symbols=bindings, gp=gp, sources=sources if source else ()
                )
                install_data(result, s, source)
                return result

            burst_machine = machine(water.WaterMachine)
            counts = dict(
                weighted=bursts.check_bursts([burst_machine], initial[60:], bindings),
                directed=bursts.check_directed([burst_machine], initial[60:], bindings),
            )
            counts["routes"] = check_routes(machine(RoutingMachine), initial)
            counts["carried"] = check_carried(machine(ParticleMachine), initial)
            results.append(counts)
        assert results == [results[0]] * 3
        print(
            f"{target} relocated effect data: {results[0]}; retail/rebuilt/independent C, original reads rejected, guarded state/calls/ABI",
            flush=True,
        )


if __name__ == "__main__":
    main()
