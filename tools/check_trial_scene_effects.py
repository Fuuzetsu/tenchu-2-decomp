#!/usr/bin/env python3
"""Check trial quads, fragments, hit sparks and ambient effects.

Reuses the main owned state fixtures with the trial's calls, globals and heap.
Projection/composition, terrain replies and final quad/sprite submission remain
supplied boundaries. Fragment packets and SDK math execute. These instruction
checks do not establish rendered pixels or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
import check_ambient_effects as ambient
import check_effect_pool as pool
import check_fragment_effects as fragments
from check_geometry import ROOT
import check_gpu_packets as packets
from check_graphics import get, put
from check_map_effects import SCRATCH
import check_quad_effects as quads
import check_sprite_spawns as spawns
from check_trial_engine import bindings, independent_sources
from check_trial_sprites import TrialSpriteMachine, setup as sprite_setup
from check_trial_surfaces import extend_region
import check_water_effects as water


def prepare_dispatch(machines, expected, symbols, kind, name):
    table = get(machines[0], symbols["EffectDrawFunctions"], 60)
    if struct.unpack_from("<I", table, kind * 4)[0] != symbols[name]:
        raise ValueError(f"trial {name} handler table changed")
    extend_region(machines, expected, symbols["EffectDrawFunctions"] - 8, 76)
    pool.patch(expected, symbols["EffectDrawFunctions"], table, machines)
    extend_region(machines, expected, symbols["FlameSprites"] - 8, 196)
    extend_region(machines, expected, symbols["GameTick"] - 8, 20)
    for machine in machines:
        machine.cpu.mem_map(SCRATCH, 0x1000)

        def enter(cpu, address, size, data, machine=machine):
            if cpu.reg_read(mips.UC_MIPS_REG_SP) != SCRATCH + 0x3E4:
                raise ValueError(f"trial {name} did not use the scratchpad stack")
            record = cpu.reg_read(mips.UC_MIPS_REG_A0)
            machine.events.append(("handler", name, record))
            machine.record = record
            machine.project_index = machine.projection_index = 0

        entry = machine.redirects.get(symbols[name], symbols[name])
        machine.cpu.hook_add(unicorn.UC_HOOK_CODE, enter, begin=entry, end=entry)


def run_frame(machines, expected, symbols, tick, events):
    game_tick = 0x7FFFFFFE + tick
    pool.word(expected, symbols["GameTick"], game_tick, machines)
    flame = symbols["FlameSprites"]
    pool.patch(
        expected,
        flame + 4 * 36 + 14,
        water.peek(expected, flame + (game_tick & 3) * 36 + 14, 2),
    )
    for machine in machines:
        put(machine, SCRATCH, b"\xad" * 1024)
    pool.run(machines, expected, symbols["DrawEffects"], events=events)
    for machine in machines:
        if (
            get(machine, SCRATCH, 512) != b"\xad" * 512
            or struct.unpack("<I", get(machine, SCRATCH + 0x3FC, 4))[0] != 0x801FEFE0
        ):
            raise ValueError("trial scene dispatch damaged its scratchpad guards")


def check_carried_fragments(machines, math_machine, symbols):
    expected, active = fragments.setup(machines, seed=29, symbols=symbols)
    prepare_dispatch(machines, expected, symbols, 11, "DrawFragmentEffect")
    events = []
    record = water.construct(expected, active, 10, 11, events, symbols)
    fragments.initialize(expected, -177, 37, events, math_machine, symbols)
    pool.word(expected, record + 32, symbols["MemoryBase"] + 8)
    pool.run(
        machines,
        expected,
        symbols["CreateFragmentEffect"],
        (fragments.MODEL, fragments.BOUNDS, fragments.VELOCITY, -177, 37),
        record + 12,
        events,
    )
    submissions = 0
    for tick in range(64):
        for base, region in packets.setup([], symbols=symbols).items():
            extend_region(machines, expected, base, len(region))
            pool.patch(expected, base, bytes(region), machines)
        projections = [
            (
                ((i, -i), (i + tick, -i - tick), (i + 3, -i - 4), (0, 0)),
                (-4, 0, 2048, 8191, 8192, 8193)[(tick + i) % 6],
            )
            for i in range(64)
        ]
        for machine in machines:
            machine.projections = projections
        events = []
        if active:
            events.append(("handler", "DrawFragmentEffect", record))
            fragments.expected_update(
                expected, active, record, projections, events, math_machine, symbols
            )
        run_frame(machines, expected, symbols, tick, events)
        submissions += sum(event[0] == "get" for event in events)
    if active:
        raise ValueError("trial fragments did not finish their dispatched lifetime")
    for machine in machines:
        fragments.expect_layout(machine, [(fragments.CAPACITY, False)], symbols)
    print(f"Trial carried fragments: 64 ticks / {submissions} packets pass", flush=True)
    return 65


def check_carried_quads(machines, math_machine, symbols):
    expected, active = quads.setup(machines, symbols=symbols)
    quads.install_limit(machines, expected, 100, symbols)
    prepare_dispatch(machines, expected, symbols, 12, "DrawQuadEffect")
    mutations = {}
    for index, (count, age, lifetime, motion) in enumerate(
        ((8, -2, 12, 0), (1, -1, 24, quads.MUTATE))
    ):
        events = []
        record = quads.construct_quad(expected, active, events, symbols)
        pool.run(
            machines,
            expected,
            symbols["CreateQuadEffect"],
            result=record + 12,
            events=events,
        )
        payload = quads.seed_quad(
            machines, expected, record, count, age, lifetime, motion
        )
        if index:
            mutations = {
                quads.TEMPLATE + 4: b"\x12\x34\x56",
                payload + 0xD8: struct.pack("<h", 1),
            }
    submissions = 0
    for tick in range(26):
        projections = [
            (
                ((0, 0), (193, 0), (-192, 152))[i % 3],
                (0, 4, -4, 400, 404)[(i + tick) % 5],
                ((17, -19), (23, -29), (31, -37)),
                400 - i * 8,
            )
            for i in range(8)
        ]
        for machine in machines:
            machine.projections = projections
            machine.mutations = mutations
        events = []
        for record in list(active):
            events.append(("handler", "DrawQuadEffect", record))
            events.extend(
                quads.draw(
                    expected,
                    active,
                    record,
                    projections,
                    100,
                    mutations,
                    math_machine,
                    symbols,
                )
            )
        run_frame(machines, expected, symbols, tick, events)
        submissions += sum(event[0] == "quad" for event in events)
    if active:
        raise ValueError("trial quads did not finish their dispatched lifetimes")
    print(f"Trial carried quads: 26 ticks / {submissions} submissions pass", flush=True)
    return 28


def check_sparks(machines, symbols):
    count = 0
    for initial, impact, source in itertools.product(
        (0, 61, 62),
        (-2147483648, -1, 0, 1, 2, 65536, 2147483647),
        (water.POSITION, water.POOL + 12, water.POOL + pool.STRIDE + 12),
    ):
        expected, active = sprite_setup(machines, symbols, initial, case=count)
        events = []
        spawns.sparks(expected, active, source, impact, events, symbols)
        pool.run(
            machines,
            expected,
            symbols["SpawnHitSparks"],
            (source, impact),
            events=events,
        )
        count += 1
    return count


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before scene-effect checks")
    symbols = bindings()
    symbols.update(
        RandomSeed=0x800CBE38,
        MemoryBase=0x800DB000,
        MemoryCapacity=0x483FE,
        SDKWorkBase=0x800CA848,
    )
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (rebuilt, sources))
    draft = compile_fixture(
        ROOT / "nonmatching/game.exe/fragment_init.c",
        fragments.DRAFT,
        target="trial.exe",
    )
    machines = [
        fragments.FragmentMachine(
            image, draft if code else None, symbols=symbols, gp=gp, sources=code
        )
        for image, code in images
    ]
    math_machine = fragments.FragmentMachine(original, symbols=symbols, gp=gp)
    counts = {
        "fragment construction": fragments.check_construction(
            machines, math_machine, symbols
        ),
        "fragment drawing": fragments.check_drawing(machines, math_machine, symbols),
        "fragment lifetime": fragments.check_lifetime(machines, math_machine, symbols),
    }
    print(f"Trial fragments: {counts}", flush=True)
    counts["carried fragments"] = check_carried_fragments(
        machines, math_machine, symbols
    )
    machines = [
        quads.QuadMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    math_machine = quads.QuadMachine(original, symbols=symbols, gp=gp)
    counts["quad construction"] = quads.check_construction(machines, symbols)
    counts["quad drawing"] = quads.check_drawing(machines, math_machine, symbols)
    counts["carried quads"] = check_carried_quads(machines, math_machine, symbols)
    print("Trial quad construction/drawing pass", flush=True)
    machines = [
        ambient.AmbientMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    math_machine = ambient.BloodSpawnMachine(original, symbols=symbols, gp=gp)
    counts["ambient ripples"] = ambient.check_ripples(machines, symbols)
    counts["ambient impacts"] = ambient.check_impacts(machines, math_machine, symbols)
    print("Trial ambient ripple/impact spawns pass", flush=True)
    machines = [
        TrialSpriteMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["sparks"] = check_sparks(machines, symbols)
    print(
        f"Trial scene effects: {sum(counts.values())} cases/ticks pass original, rebuilt "
        f"and independent source (including the shared fragment initializer draft): {counts}"
    )


if __name__ == "__main__":
    main()
