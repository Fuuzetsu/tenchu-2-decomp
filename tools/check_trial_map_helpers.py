#!/usr/bin/env python3
"""Check shared trial map helpers and mission-loading image lifetimes.

Link the complete executable source pack while executing real collision removal,
square root, TIM parsing and allocator free. RTPS results, file acquisition
and GPU upload/sync retain the existing supplied boundaries. These are owned CPU
cases and optional disc-asset lifecycles, not rendered output or ordinary play.
"""

import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import random
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_map_models import owned
from check_map_object_contacts import check_lookup
from check_map_object_presentation import SCRATCH, check_screen
import check_mission_loading as loading
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
from check_water_effects import peek

OBJECT, OTHER = 0x80150008, 0x80151008


class MapMachine(ThinkingMachine):
    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols = symbols
        self.cpu.mem_map(SCRATCH, 4096)
        self.events, self.mutations = [], {}
        self.screen_mutation = None
        self.routes = {}
        for address, contents, entries in sources:
            self.load_source(address, contents, entries)
            self.routes.update((entry, address + offset) for entry, offset in entries)
        self.canonical = {target: entry for entry, target in self.routes.items()}
        for entry, target in self.routes.items():
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, target, begin=entry, end=entry
            )
        self.screen_entry = self.routes.get(
            symbols["IsMapObjectOnScreen"], symbols["IsMapObjectOnScreen"]
        )
        for name in ("SetModelPartCollision", "ProjectVertexGte"):
            entry = self.routes.get(symbols[name], symbols[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, target):
        cpu.reg_write(mips.UC_MIPS_REG_PC, target)

    def boundary(self, cpu, address, size, data):
        entry = self.canonical.get(address, address)
        first, second = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if entry == self.symbols["ProjectVertexGte"]:
            if first != SCRATCH:
                raise ValueError("trial object projection changed its scratch input")
            self.events.append(("project",))
            if self.screen_mutation is not None:
                put(self, SCRATCH + 12, struct.pack("<2h", *self.screen_mutation))
        else:
            self.events.append(("collision", first, short(second)))
            for target, contents in self.mutations.get("collision", ()):
                put(self, target, contents)


def collision_case(machines, symbols, *, index, count, slot, change=None, twice=False):
    index, count, slot = signed(index), short(count), short(slot)
    collisions = symbols["ActorCollisions"]
    expected = owned(
        (),
        (
            (OBJECT - 8, 136),
            (OTHER - 8, 136),
            (symbols["MapDynamicObjectCount"] - 8, 40),
            (symbols["ActorCollisionCount"] - 8, 20),
            (collisions - 8, 64 * 48 + 16),
        ),
    )
    word(expected, symbols["MapDynamicObjects"], OBJECT - index * 120)
    half(expected, symbols["MapDynamicObjectCount"], count)
    half(expected, symbols["ActorCollisionCount"], 64)
    half(expected, OBJECT + 86, slot)
    half(expected, OTHER + 86, 3)
    for i in range(64):
        word(expected, collisions + i * 48, OTHER)
        half(expected, collisions + i * 48 + 26, 0x1234)
    if slot >= 0:
        word(expected, collisions + slot * 48, OBJECT)
    mutations = {}
    if change == "slot":
        mutations["collision"] = ((OBJECT + 86, struct.pack("<h", 3)),)
    elif change == "owner":
        mutations["collision"] = (
            (
                symbols["MapDynamicObjects"],
                struct.pack("<I", (OTHER - index * 120) & 0xFFFFFFFF),
            ),
            (symbols["MapDynamicObjectCount"], struct.pack("<h", -32768)),
        )
    for machine in machines:
        machine.events.clear()
        machine.mutations = mutations
        for at, contents in expected.items():
            put(machine, at, bytes(contents))
    events = []
    for _ in range(2 if twice else 1):
        if index < count and slot != -1:
            events.append(("collision", OBJECT, 0))
            for at, contents in mutations.get("collision", ()):
                patch(expected, at, contents)
            slot = struct.unpack("<h", peek(expected, OBJECT + 86, 2))[0]
            if slot >= 0:
                half(expected, collisions + slot * 48 + 26, 0x1634)
                half(expected, OBJECT + 86, -1)
                slot = -1
        for machine in machines:
            machine.checked_call(symbols["UnregisterMapObjectCollision"], index)
            if machine.events != events:
                raise ValueError(
                    f"trial collision removal calls differ: {index, count, slot, change}"
                )
        verify(machines, expected)


def check_removal(machines, symbols):
    count = 0
    for index, limit, slot in itertools.product(
        (-0x80000000, -2, -1, 0, 1, 2, 32767, 0x7FFFFFFF),
        (-32768, -1, 0, 1, 2, 32767, 65536, 65537),
        (-32768, -2, -1, 0, 3, 63),
    ):
        collision_case(
            machines, symbols, index=index, count=limit, slot=slot, twice=True
        )
        count += 1
    for change in ("slot", "owner"):
        collision_case(machines, symbols, index=-1, count=1, slot=0, change=change)
        count += 1
    return count


def check_lengths(machines, symbols):
    edges = (
        0,
        1,
        -1,
        255,
        -255,
        256,
        -257,
        32767,
        -32767,
        32768,
        -32768,
        -32769,
        0x7FFFFFFF,
        -0x80000000,
    )
    vectors = [
        tuple(value if i == axis else 0 for i in range(3))
        for axis in range(3)
        for value in edges
    ]
    vectors += [(-32769, 32768, -257), (32767, 32767, 32767), (-0x80000000,) * 3]
    rng = random.Random(0x5EEC0)
    vectors += [
        tuple(rng.randrange(-1000000, 1000000) for _ in range(3)) for _ in range(300)
    ]
    for vector in vectors:
        rescale = any(signed(abs(value)) > 32767 for value in vector)
        scaled = [value >> 8 if rescale else value for value in vector]
        square = sum(value * value for value in scaled) & 0xFFFFFFFF
        expected = signed(
            machines[0].checked_call(symbols["SquareRoot0"], square)
            << (8 if rescale else 0)
        )
        for name in ("GetMapVectorLength", "GetVectorLength"):
            for machine in machines:
                result = machine.checked_call(symbols[name], *vector)
                if result != expected or machine.sqrt_inputs != [square]:
                    raise ValueError(f"trial {name} arithmetic differs: {vector}")
    return len(vectors)


class CountLoading(loading.LoadingMachine):
    def __init__(self, image, **options):
        super().__init__(image, **options)
        self.totals = Counter()

    def boundary(self, cpu, address, size, data):
        entry = self.canonical.get(address, address)
        self.totals[entry] += 1
        super().boundary(cpu, address, size, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    symbols = bindings()
    symbols.update(MemoryBase=0x800DB000, MemoryCapacity=0x483FE)
    gp = int(specs["trial.exe"]["gp"], 0)
    sources = independent_sources(symbols)
    options = dict(symbols=symbols, gp=gp)
    machines = [MapMachine(image, **options) for image in (original, rebuilt)]
    machines.append(MapMachine(rebuilt, sources=sources, **options))
    lookup = check_lookup(machines, symbols=symbols)
    screen = check_screen(machines, symbols=symbols)
    removal = check_removal(machines, symbols)
    lengths = check_lengths(machines, symbols)
    print(
        f"Trial map helpers: {lookup} lookup, {screen} screen, {removal} removal "
        f"and {lengths} vectors at each length copy pass original/rebuilt/independent C",
        flush=True,
    )
    del machines
    machines = [CountLoading(image, **options) for image in (original, rebuilt)]
    machines.append(CountLoading(rebuilt, sources=sources, **options))
    count = loading.checks(machines, args.volume, symbols=symbols)
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("trial mission-loading boundary counts differ")
    print(
        f"Trial mission loading: {count} cases pass with all {len(sources)} independent units; "
        f"calls={ {name: machines[0].totals[symbols[name]] for name in ('ShowMissionLoading', 'LoadFile', 'GsGetTimInfo', 'LoadImage', 'DrawSync', 'vfree')} }",
        flush=True,
    )


if __name__ == "__main__":
    main()
