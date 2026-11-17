#!/usr/bin/env python3
"""Check trial blood, impact and water effects with the existing owned fixtures.

Real allocation, RNG, movement, transforms, contact logic and removal execute.
Terrain replies, projection/matrix composition, final drawing and sound remain
supplied boundaries. These checks do not establish pixels or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

import check_blood_effects as blood
import check_blood_spawns as spawns
import check_effect_pool as pool
from check_geometry import ROOT, signed
from check_graphics import get, put
from check_map_effects import SCRATCH
from check_particle_bursts import integer
import check_point_effects as points
import check_surface_effects as surface
from check_trial_engine import bindings, independent_sources
import check_water_effects as water

ACTOR, MODEL, WORLD_POINT = 0x80170008, 0x80171008, 0x80172008
POINT_PROJECTIONS = [(((17, -23), (-31, 47), (61, -73)), 400)] * 4
HANDLERS = {
    1: "DrawPointEffect",
    9: "DrawBloodEffect",
    10: "DrawBloodPool",
    13: "DrawWaterRipple",
}


class SurfaceFrameMachine(spawns.BloodSpawnMachine):
    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.handler = None
        self.pool_build = False
        self.dispatching = False
        self.frame_entries = {
            self.redirects.get(symbols[name], symbols[name]): kind
            for kind, name in HANDLERS.items()
        }
        for entry in self.frame_entries:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.enter, begin=entry, end=entry)
        self.construction_entries = {
            self.redirects.get(symbols[name], symbols[name]): name
            for name in ("SpawnBloodPool", "GetModelWorldPoint")
        }
        for entry in self.construction_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.construct, begin=entry, end=entry
            )

    def enter(self, cpu, address, size, data):
        self.handler = self.frame_entries[address]
        self.record = cpu.reg_read(mips.UC_MIPS_REG_A0)
        self.origin = dict(
            zip("xyz", struct.unpack("<3i", get(self, self.record + 12, 12)))
        )
        self.project_index = 0
        self.projections = POINT_PROJECTIONS if self.handler == 1 else blood.VISIBLE * 4
        self.projection = (400, (11, -13))
        if self.dispatching:
            if cpu.reg_read(mips.UC_MIPS_REG_SP) != SCRATCH + 0x3E4:
                raise ValueError(
                    "trial surface handler did not use the scratchpad stack"
                )
            self.events.append(("handler", HANDLERS[self.handler], self.record))

    def construct(self, cpu, address, size, data):
        name = self.construction_entries[address]
        arg = cpu.reg_read(mips.UC_MIPS_REG_A0)
        if name == "SpawnBloodPool":
            self.pool_build = True
            self.events.append(("pool_position", get(self, arg, 16)))
            return
        if arg != MODEL + 0xB4 or cpu.reg_read(mips.UC_MIPS_REG_A1) != 0:
            raise ValueError("corpse pool did not select the first posed model part")
        self.events.append(("world_point", arg, 0))
        cpu.reg_write(mips.UC_MIPS_REG_V0, WORLD_POINT)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def boundary(self, cpu, address, size, data):
        if self.pool_build or self.handler in (10, 13):
            surface.SurfaceMachine.boundary(self, cpu, address, size, data)
        elif self.handler == 1:
            points.PointMachine.boundary(self, cpu, address, size, data)
        else:
            blood.BloodMachine.boundary(self, cpu, address, size, data)


def check_corpses(machines, symbols):
    count = 0
    for initial, y, pad, height in itertools.product(
        (0, 61, 62),
        (-2147483648, -1024, 0, 1024, 2147483647),
        (-2147483648, -1, 0, 2147483647),
        (blood.MISSING, -1234, 0),
    ):
        expected, active = spawns.setup(machines, initial, symbols=symbols)
        original = struct.pack("<4i", 123, y, 789, pad)
        lowered = struct.pack("<4i", 123, signed(y - 1024), 789, pad)
        for address, size in ((ACTOR, 0x64), (MODEL, 0x110), (WORLD_POINT, 16)):
            expected[address - 8] = bytearray(b"\x69" * 8 + bytes(size) + b"\x96" * 8)
        pool.word(expected, ACTOR + 0x60, MODEL)
        pool.patch(expected, WORLD_POINT, original)
        pool.patch(expected, water.POSITION, lowered)
        _, _, changes = blood.response(height, (0, 0x8200, 0xC300)[count % 3])
        for address, data in changes.items():
            pool.patch(expected, address, data)
        for machine in machines:
            machine.handler = None
            machine.pool_build = False
            machine.terrain_height = height
            machine.terrain_changes = {}
            for base, region in expected.items():
                put(machine, base, bytes(region))
        events = [("world_point", MODEL + 0xB4, 0), ("pool_position", lowered)]
        surface.expected_pool_spawn(
            expected, active, water.POSITION, height, {}, events, symbols
        )
        pool.run(
            machines, expected, symbols["SpawnCorpseBloodPool"], (ACTOR,), events=events
        )
        count += 1
    return count


def extend_region(machines, expected, base, size):
    end = base + size
    overlaps = []
    for at, region in sorted(expected.items()):
        if at < end and base < at + len(region):
            overlaps.append((at, region))
            base, end = min(base, at), max(end, at + len(region))
    merged = bytearray((i * 31 + 79) & 255 for i in range(end - base))
    for at, region in overlaps:
        merged[at - base : at - base + len(region)] = region
        del expected[at]
    expected[base] = merged
    for machine in machines:
        put(machine, base, bytes(merged))


class ContactOracle(blood.BloodOracle):
    def __init__(self, *args, contact_case, **kwargs):
        super().__init__(*args, **kwargs)
        self.contact_case = contact_case
        self.provided = []

    def callback(self, mode, index):
        self.particle, self.queries = index, 0
        super().callback(mode, index)

    def height(self, x, y, z):
        contact = (self.particle + self.contact_case) % 4
        if contact == 0:
            height, material = (blood.MISSING if self.queries == 0 else 0), 0
        elif contact == 1:
            height, material = signed(y - 1000), 0x8000
        elif contact == 2:
            height, material = signed(y - 1000), 0xC200
        else:
            height, material = signed(y + 10000), 0x300
        reply = blood.response(height, material)
        self.provided.append(reply)
        self.responses = iter([reply])
        self.queries += 1
        return super().height(x, y, z)


def spawn_carried(machines, expected, active, symbols, math_machine, name, argument=0):
    events = []
    for machine in machines:
        machine.handler = None
        machine.pool_build = False
    if name == "SpawnBlood":
        args = (water.POSITION, argument, 100, 20)
        spawns.blood(expected, active, *args, events, math_machine, symbols)
    elif name == "SpawnBloodPool":
        args = (water.POSITION,)
        position = water.peek(expected, water.POSITION, 16)
        events.append(("pool_position", position))
        height = struct.unpack_from("<i", position, 4)[0]
        surface.expected_pool_spawn(
            expected, active, water.POSITION, height, {}, events, symbols
        )
        for machine in machines:
            machine.terrain_height, machine.terrain_changes = height, {}
    elif name == "SpawnWaterRipple":
        args = (water.POSITION, 20)
        water.ripple(expected, active, *args, events, symbols)
    elif name == "SpawnWaterSpray":
        args = (water.POSITION, 1024)
        water.spray(expected, active, *args, events, symbols)
    else:
        args = (water.POSITION, spawns.DIRECTION, 0x80000080, 17)
        spawns.impact(
            expected,
            active,
            args[0],
            args[1],
            symbols[name],
            args[2],
            args[3],
            events,
            math_machine,
            symbols,
        )
    spawns.run(machines, expected, symbols[name], args, events)
    for machine in machines:
        machine.pool_build = False


def check_carried(machines, symbols, math_machine):
    count, submissions, contacts = 0, 0, set()
    table = get(machines[0], symbols["EffectDrawFunctions"], 60)
    for kind, name in HANDLERS.items():
        if struct.unpack_from("<I", table, kind * 4)[0] != symbols[name]:
            raise ValueError("trial surface handler table changed")
    for contact_case in range(4):
        expected, active = spawns.setup(machines, 0, seed=contact_case, symbols=symbols)
        for machine in machines:
            machine.dispatching = False
        extend_region(machines, expected, symbols["FlameSprites"] - 8, 196)
        extend_region(machines, expected, symbols["GameTick"] - 8, 20)
        _, _, changes = blood.response(0, 0x8000)
        for at, data in changes.items():
            pool.patch(expected, at, data, machines)
        pool.word(expected, water.POSITION + 4, -2000, machines)
        for name in (
            "SpawnBlood",
            "SpawnBloodPool",
            "SpawnWaterRipple",
            "SpawnWaterSpray",
            "SpawnDirectionalBlood",
        ):
            spawn_carried(machines, expected, active, symbols, math_machine, name)
            count += 1
        for tick in range(330):
            if tick in (8, 40):
                spawn_carried(
                    machines,
                    expected,
                    active,
                    symbols,
                    math_machine,
                    "SpawnBlood" if tick == 8 else "SpawnWaterRipple",
                    1024,
                )
                count += 1
            pool.word(expected, symbols["GameTick"], 0x7FFFFFFE + tick, machines)
            events, responses = [], []
            record = integer(expected, symbols["EffectList"] + 8, "<I")
            while record:
                kind = integer(expected, record + 4, "<i")
                events.append(("handler", HANDLERS[kind], record))
                if kind == 1:
                    events.extend(
                        points.expected_update(
                            expected,
                            active,
                            record,
                            False,
                            POINT_PROJECTIONS,
                            100,
                            symbols,
                        )
                    )
                elif kind == 9:
                    oracle = ContactOracle(
                        expected,
                        active,
                        record,
                        (400, (11, -13)),
                        blood.VISIBLE,
                        100,
                        (),
                        symbols,
                        contact_case=contact_case,
                    )
                    oracle.dispatch()
                    events.extend(oracle.events)
                    responses.extend(oracle.provided)
                    contacts.update(water.peek(expected, record + 12 + 0x60, 4))
                else:
                    update = (
                        surface.expected_pool_update
                        if kind == 10
                        else surface.expected_update
                    )
                    calls, trap = update(
                        expected, active, record, blood.VISIBLE * 4, 100, symbols
                    )
                    if trap is not None:
                        raise ValueError("unexpected carried surface division trap")
                    events.extend(calls)
                record = integer(expected, record + 8, "<I")
            flame = symbols["FlameSprites"]
            pool.patch(
                expected,
                flame + 4 * 36 + 14,
                water.peek(expected, flame + ((tick + 2) & 3) * 36 + 14, 2),
            )
            for machine in machines:
                machine.handler = None
                machine.pool_build = False
                machine.dispatching = True
                machine.responses = responses
                machine.response_index = 0
                machine.cpu.mem_write(SCRATCH, b"\xad" * 1024)
            pool.run(machines, expected, symbols["DrawEffects"], events=events)
            for machine in machines:
                machine.dispatching = False
                if machine.response_index != len(responses):
                    raise ValueError("carried blood terrain query count differs")
                if (
                    machine.cpu.mem_read(SCRATCH, 512) != b"\xad" * 512
                    or struct.unpack("<I", machine.cpu.mem_read(SCRATCH + 0x3FC, 4))[0]
                    != 0x801FEFE0
                ):
                    raise ValueError(
                        "carried surface dispatch damaged scratchpad guards"
                    )
            submissions += sum(
                event[0] in ("quad", "sprite", "tile") for event in events
            )
            count += 1
        if active:
            raise ValueError("carried trial surface effects did not retire naturally")
    if not {1, 2, 3, 4} <= contacts:
        raise ValueError("carried trial blood missed a contact transition")
    print(
        f"Trial carried surfaces: 28 spawns / 1320 ticks / {submissions} submissions; wall/ground/water/submerged transitions and natural removal pass",
        flush=True,
    )
    return count


def check():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before surface checks")
    symbols = bindings()
    symbols["RandomSeed"] = 0x800CBE38
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (rebuilt, sources))
    counts = {}
    machines = [
        water.WaterMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["water constructors"] = water.check_construction(machines, symbols)
    counts["ripple spawns"], counts["sprays"] = water.check_spawns(machines, symbols)
    counts["splashes"] = water.check_splashes(machines, symbols)
    counts["water aliases"] = water.check_aliases(machines, symbols)
    print(f"Trial water construction: {counts}", flush=True)
    machines = [
        surface.SurfaceMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["ripple updates"], counts["ripple traps"] = surface.check_owned(
        machines, symbols
    )
    counts["pool construction"] = surface.check_pool_construction(machines, symbols)
    counts["pool updates"] = surface.check_pool_updates(machines, symbols)
    print(f"Trial surface updates: {counts}", flush=True)
    machines = [
        blood.BloodMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["blood updates"], counts["blood stops"] = blood.check_owned(
        machines, symbols
    )
    machines = [
        spawns.BloodSpawnMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    math_machine = spawns.BloodSpawnMachine(original, symbols=symbols, gp=gp)
    counts["blood spawns"], counts["blood zero-speed stops"] = spawns.check_owned(
        machines, math_machine, symbols
    )
    machines = [
        SurfaceFrameMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["corpse pools"] = check_corpses(machines, symbols)
    counts["carried operations"] = check_carried(machines, symbols, math_machine)
    print(
        f"Trial surfaces: {sum(counts.values())} retail/rebuilt/independent cases pass; {counts}",
        flush=True,
    )


if __name__ == "__main__":
    check()
