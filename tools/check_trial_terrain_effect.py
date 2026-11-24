#!/usr/bin/env python3
"""Check trial surface triggers, actual trap construction and cooldown/retrigger.

Reuses the established item/collision ownership and SDK arithmetic oracles.
Sound is supplied; owned probe records are inputs. No ordinary-play claim.
"""

from collections import Counter
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

import check_arrows as arrows
from check_effect_pool import patch, run, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_pool import ACTOR, POSITION, POOL, STRIDE, initial
from check_spear_traps import ExpectedSpear
from check_sprite_spawns import half
from check_status_cloud import ExpectedCloud
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
from check_trial_surfaces import extend_region
from check_water_effects import peek

ROWS, OTHER_ROWS, OBJECTS, OTHER_OBJECTS, PROBE = (
    0x80170008,
    0x80171008,
    0x80172008,
    0x80173008,
    0x80174008,
)
OTHER_ACTOR, OTHER_POSITION, DIRECTION = 0x80175008, 0x80176008, 0x801FEFE0
NODES, SCRATCHPAD = 0x80178008, 0x1F800000
SHOTS = ("SpawnArrow", "SpawnSpearTrap", "SpawnSmokeTrap")


class SurfaceMachine(arrows.ArrowMachine):
    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.real_shots, self.in_actions = False, False
        self.real_terrain = False
        self.cpu.mem_map(SCRATCHPAD, 0x1000)
        self.surface_totals = Counter()
        for name in ("GetTerrainEffect", "UpdateMapObjectActions", *SHOTS):
            entry = self.redirects.get(symbols[name], symbols[name])
            # ArrowMachine already observes SpawnArrow through this override.
            if name != "SpawnArrow":
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
                )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            return super().boundary(cpu, address, size, data)
        entry, s = self.canonical.get(address, address), self.symbols
        if entry in (s["GetTerrainEffect"], s["UpdateMapObjectActions"]):
            self.in_actions = entry == s["UpdateMapObjectActions"]
            self.surface_totals["cooldown" if self.in_actions else "activate"] += 1
            return
        if entry == s["memset"] and self.in_actions:
            return
        if entry == s["GetTerrainHeight"] and self.real_terrain:
            self.surface_totals["height"] += 1
            return
        if entry in (s["GetTerrainHeight"], s["rand"]):
            raise ValueError(
                "trial trigger/constructor unexpectedly queries terrain or RNG"
            )
        if entry not in (s[name] for name in SHOTS):
            return super().boundary(cpu, address, size, data)
        origin, direction = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        event = (
            "shoot",
            entry,
            origin,
            get(self, origin, 16),
            get(self, direction, 16),
        )
        self.events.append(event)
        index = self.indices["shoot"]
        self.indices["shoot"] += 1
        self.surface_totals["launch"] += 1
        for at, contents in self.mutations.get(("shoot", index), ()):
            put(self, at, contents)
        if not self.real_shots:
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedSurface(arrows.ExpectedArrow):
    def action(self, index):
        return self.read(self.symbols["MapObjectActions"], "<I") + index * 112

    def activate(self):
        state, value, s = self.state, self.read, self.symbols
        material = value(PROBE + 8, "<H")
        if value(s["TerrainEffectsDisabled"], "<h") or material & 0xF00 != 0x400:
            return -1
        index = material & 255
        if index >= value(s["MapObjectActionCount"], "<h"):
            return -1
        row = self.action(index)
        kind = value(row + 104, "<h")
        if kind == -1:
            return -1
        actor = value(s["CurrentActor"], "<I")
        focused = actor == value(s["CameraActor"], "<I")
        health = value(actor + 8, "<h")
        if kind == 19:
            if focused and health <= 0 and value(actor + 4, "<B") not in (16, 17):
                word(state, s["CameraMode"], 19)
            return kind
        if health <= 0 or (not focused and not value(actor, "<I") & 0x100000):
            return -1
        position = value(actor + 44, "<I")
        floor, height, y = value(PROBE), value(PROBE + 4), value(position + 4)
        end = signed(floor + height) if material & 0xC000 else floor
        if not min(floor, end) <= y <= max(floor, end):
            return -1
        active = value(row + 108, "<H") & 0x8000
        if kind in (6, 7):
            if not active:
                half(state, row + 108, value(row + 108, "<H") | 0x8000)
            if not active or focused:
                target = value(row + 106, "<h")
                objects = value(s["MapDynamicObjects"], "<I")
                word(state, objects + target * 120 + 108, actor)
        elif 10 <= kind <= 15:
            if active:
                return -1
            half(state, row + 108, 0x8000)
            word(state, DIRECTION + 4, 0)
            for name, offset in (("rsin", 0), ("rcos", 8)):
                angle = signed(value(self.action(index) + 100) << 4)
                self.emit("sin" if offset == 0 else "cos", angle)
                result = self.math.call(s[name], angle)
                if kind < 12:
                    result = ((-result >> 7) * 1000) >> 5
                elif kind < 14:
                    result = ((result >> 7) * 1000) >> 5
                else:
                    result = ((result >> 7) * 5) >> 4
                word(state, DIRECTION + offset, result)
            if kind in (12, 13):
                word(state, DIRECTION + 12, 1)
            if kind < 14:
                at = self.action(index) + 88
                self.emit("sound", at, 63 if kind < 12 else 61, peek(state, at, 16))
            name = SHOTS[1] if kind < 12 else SHOTS[0] if kind < 14 else SHOTS[2]
            self.origin, self.source = self.action(index) + 88, DIRECTION
            self.emit(
                "shoot",
                s[name],
                self.origin,
                peek(state, self.origin, 16),
                peek(state, DIRECTION, 16),
            )
            if self.real_shots:
                if name == "SpawnArrow":
                    arrows.ExpectedArrow.launch(self)
                elif name == "SpawnSpearTrap":
                    ExpectedSpear.launch(self)
                else:
                    ExpectedCloud.spawn(self, s[name], self.origin, self.source)
        return kind


def prepare(
    machines,
    math,
    s,
    *,
    kind=12,
    phase=0,
    index=0,
    count=2,
    material=None,
    disabled=0,
    health=100,
    actor_kind=0,
    focused=True,
    visible=False,
    position=(0, 0, 0),
    floor=0,
    height=1000,
    angle=23,
    target=0,
    pad=-111,
    real_shots=False,
    changes=None,
):
    state = initial((), symbols=s)
    expected = ExpectedSurface(state, math, changes, s)
    expected.reset()
    for at, size in (
        (s["TerrainEffectsDisabled"] - 8, 20),
        (s["CurrentActor"] - 8, 20),
        (s["CameraMode"] - 8, 32),
        (s["MapObjectActionCount"] - 8, 32),
        (ROWS - 8, 240),
        (OTHER_ROWS - 8, 240),
        (OBJECTS - 8, 256),
        (OTHER_OBJECTS - 8, 256),
        (PROBE - 8, 32),
        (OTHER_ACTOR - 8, 376),
        (OTHER_POSITION - 8, 32),
        (DIRECTION, 16),
    ):
        extend_region((), state, at, size)
    word(state, s["TerrainEffectsDisabled"], disabled)
    word(state, s["CurrentActor"], ACTOR)
    word(state, s["CameraActor"], ACTOR if focused else OTHER_ACTOR)
    word(state, s["CameraMode"], 7)
    half(state, s["MapObjectActionCount"], count)
    word(state, s["MapObjectActions"], ROWS - index * 112)
    word(state, s["MapDynamicObjects"], OBJECTS - target * 120)
    patch(
        state,
        PROBE,
        struct.pack(
            "<iiHhI",
            floor,
            height,
            (0x400 | index) if material is None else material,
            -3,
            0x12345678,
        ),
    )
    patch(state, DIRECTION, struct.pack("<4i", 123, -234, 345, signed(pad)))
    for actor, at in ((ACTOR, POSITION), (OTHER_ACTOR, OTHER_POSITION)):
        word(state, actor, 0x100000 if visible else 0)
        patch(state, actor + 4, bytes([actor_kind]))
        half(state, actor + 8, health)
        word(state, actor + 44, at)
        patch(state, at, struct.pack("<4i", *position, -777))
    for at in (ROWS, OTHER_ROWS):
        patch(state, at + 88, struct.pack("<4i", 1000, 0, 1000, signed(angle)))
        patch(
            state,
            at + 104,
            struct.pack("<4h", short(kind), short(target), short(phase), -123),
        )
        half(state, at + 112 + 104, -1)
    for at in (OBJECTS, OTHER_OBJECTS):
        word(state, at + 108, OTHER_ACTOR)
    expected.fire_variant = True
    expected.real_shots = real_shots
    for machine in machines:
        for at, contents in state.items():
            put(machine, at, bytes(contents))
        machine.events.clear()
        machine.indices.clear()
        machine.normal_address = None
        machine.mutations = expected.mutations
        machine.real_shots = real_shots
        machine.real_terrain = False
        machine.in_actions = False
    return expected


def step(machines, expected):
    expected.events.clear()
    expected.indices.clear()
    result = expected.activate()
    for machine in machines:
        machine.indices.clear()
    run(
        machines,
        expected.state,
        expected.symbols["GetTerrainEffect"],
        (PROBE,),
        result & 0xFFFFFFFF,
        expected.events,
    )
    return result


def boundaries(machines, math, s):
    cases = [
        dict(kind=kind, phase=phase)
        for kind, phase in itertools.product(
            (-32768, -2, -1, *range(23), 32767), (0, 1, 0x7FFF, 0x8000, 0xFFFF)
        )
    ]
    cases += [dict(disabled=v) for v in (1, -1, 0xFFFF0000, 0x10000)]
    cases += [
        dict(index=i, count=n)
        for i, n in itertools.product(
            (0, 1, 254, 255), (-32768, -1, 0, 1, 2, 255, 256, 32767)
        )
    ]
    cases += [
        dict(kind=k, health=h, actor_kind=a, focused=f, visible=v)
        for k, h, a, f, v in itertools.product(
            (6, 12, 19),
            (-32768, -1, 0, 1, 32767),
            (0, 15, 16, 17, 18, 255),
            (False, True),
            (False, True),
        )
    ]
    cases += [
        dict(material=m, floor=f, height=h, position=(0, y, 0))
        for m, (f, h), y in itertools.product(
            (0, 0x300, 0x400, 0x4400, 0x8400, 0xC400, 0xF400),
            ((0, 0), (0, 1000), (1000, -1000), (2147483647, 1), (-2147483648, -1)),
            (-2147483648, -1, 0, 1, 1000, 1001, 2147483647),
        )
    ]
    cases += [
        dict(kind=k, angle=a)
        for k, a in itertools.product(
            range(10, 16),
            (-2147483648, -32768, -1025, -1, 0, 1, 1024, 2048, 32767, 2147483647),
        )
    ]
    cases += [
        dict(kind=k, target=t)
        for k, t in itertools.product((6, 7), (-32768, -1, 255, 32767))
    ]
    for kind, boundary in itertools.product(
        range(10, 16), ("sin", "cos", "sound", "shoot")
    ):
        changes = {
            (boundary, 0): [
                (s["MapObjectActions"], struct.pack("<I", OTHER_ROWS)),
                (s["MapDynamicObjects"], struct.pack("<I", OTHER_OBJECTS)),
                (OTHER_ROWS + 88, struct.pack("<4i", -900, -800, -700, -13)),
                (OTHER_ROWS + 104, struct.pack("<h", 21)),
                (s["MapObjectActionCount"], struct.pack("<h", 257)),
                (s["CurrentActor"], struct.pack("<I", OTHER_ACTOR)),
            ]
        }
        cases.append(dict(kind=kind, changes=changes))
    for options in cases:
        try:
            step(machines, prepare(machines, math, s, **options))
        except Exception as error:
            raise ValueError(f"trial surface case failed: {options}") from error
    return len(cases)


def lifetimes(machines, math, s):
    counts = Counter()
    for kind, pad in itertools.product(range(10, 16), (-2147483648, -1, 0, 8000)):
        expected = prepare(machines, math, s, kind=kind, pad=pad, real_shots=True)
        step(machines, expected)
        counts["launches"] += 1
        if step(machines, expected) != -1:
            raise ValueError("active trial trap retriggered before cooldown")
        period = 301 if kind >= 14 else 151
        for tick in range(period):
            half(
                expected.state,
                ROWS + 108,
                0 if tick + 1 == period else (tick + 1) | 0x8000,
            )
            run(
                machines,
                {a: b for a, b in expected.state.items() if a != DIRECTION},
                s["UpdateMapObjectActions"],
                events=[],
            )
            counts["cooldown_ticks"] += 1
            if tick + 2 == period:
                # Give uninitialized stack words an explicit, common fixture input.
                patch(
                    expected.state,
                    DIRECTION,
                    struct.pack("<4i", 123, -234, 345, pad),
                    machines,
                )
                if step(machines, expected) != -1:
                    raise ValueError("trial trap cooldown ended one tick early")
        patch(
            expected.state, DIRECTION, struct.pack("<4i", 123, -234, 345, pad), machines
        )
        step(machines, expected)
        counts["launches"] += 1
        for index in range(2):
            slot = POOL + index * STRIDE
            expected.events.clear()
            expected.indices.clear()
            expected.collision(slot + 16, 0)
            for machine in machines:
                machine.indices.clear()
            run(
                machines,
                expected.state,
                s["SetModelPartCollision"],
                (slot + 16, 0),
                events=expected.events,
            )
            expected.events.clear()
            expected.indices.clear()
            expected.remove(slot)
            for machine in machines:
                machine.indices.clear()
            run(
                machines,
                expected.state,
                s["RemoveItem"],
                (slot,),
                events=expected.events,
            )
            counts["releases"] += 1
        if expected.read(s["ItemList"] + 4, "<I"):
            raise ValueError("trial trap items remained after cleanup")
        counts["lifetimes"] += 1
    return dict(counts)


def published_maps(machines, math, s):
    """Carry published cell data through real probes, triggers and constructors."""
    checks = 0
    for kind, rotation, width in itertools.product(
        range(10, 16), range(4), (0, 450, 9000)
    ):
        expected = prepare(
            machines,
            math,
            s,
            kind=kind,
            angle=rotation * 64,
            position=(8000, 0, 8000),
            real_shots=True,
        )
        state = expected.state
        for name in (
            "CurrentTerrain",
            "TerrainAvoidWater",
            "TerrainOptions",
            "TerrainCurrentNode",
            "TerrainLastNode",
            "TerrainNodeIndex",
            "TerrainMaterial",
        ):
            extend_region((), state, s[name] - 8, 20)
            word(state, s[name], 0)
        for at, size in ((s["TrialCollisionMap"] - 8, 288), (NODES - 8, 272)):
            extend_region((), state, at, size)
        for row, column in itertools.product(range(4), repeat=2):
            x, z = column * 1600 - 3200, 3200 - row * 1600
            patch(
                state,
                NODES + (row * 4 + column) * 16,
                struct.pack(
                    "<8h",
                    0,
                    0,
                    x,
                    z - 1600,
                    x + 1600,
                    z,
                    0x400,
                    -1,
                ),
            )
        for machine in machines:
            for at, contents in state.items():
                put(machine, at, bytes(contents))
            machine.cpu.mem_write(SCRATCHPAD, b"\x71" * 0x1000)
            machine.real_terrain = True
            if get(machine, s["TerrainCorners"], 16) != struct.pack(
                "<8h", -1, -1, 1, -1, -1, 1, 1, 1
            ):
                raise ValueError("trial terrain corner table changed")
            if get(machine, s["TerrainBlockedTransitions"], 1) != b"\0":
                raise ValueError("trial same-category transition changed")
        expected.events.clear()
        expected.indices.clear()
        expected.clear(s["TrialCollisionMap"], 272)
        patch(
            state,
            s["TrialCollisionMap"],
            struct.pack("<I6h", 0, -3200, -3200, 4, 4, 1600, 16),
        )
        word(state, s["CurrentTerrain"], s["TrialCollisionMap"])
        for row, column in itertools.product(range(4), repeat=2):
            node = NODES + ((3 - row) * 4 + column) * 16
            cell = s["TrialCollisionMap"] + 16 + (row * 4 + column) * 16
            patch(state, cell, struct.pack("<6hI", 0, 0, 1, 0, 0, 0, node))
        watched = {at: contents for at, contents in state.items() if at != DIRECTION}
        run(
            machines,
            watched,
            s["PublishTrialCollisionMap"],
            (NODES, 16),
            events=expected.events,
        )
        # Each corner hits a single flat action surface, including when crossing cells.
        coordinate = (8000 + width) // 10
        row = column = (coordinate + 3200) // 1600
        last = NODES + ((3 - row) * 4 + column) * 16
        for name in ("TerrainCurrentNode", "TerrainLastNode"):
            word(state, s[name], last)
        word(state, s["TerrainNodeIndex"], 0)
        half(state, s["TerrainMaterial"], 0x400)
        patch(state, PROBE, struct.pack("<iiHhI", 0, 0, 0x400, 0, 0))
        for machine in machines:
            put(machine, 0x801FF010, struct.pack("<I", PROBE))
        run(
            machines,
            watched,
            s["ProbeTerrain"],
            (8000, 0, 8000, width),
            PROBE,
            events=[],
        )
        for machine in machines:
            if machine.cpu.mem_read(SCRATCHPAD + 0x100, 0xF00) != b"\x71" * 0xF00:
                raise ValueError(
                    "trial probe exceeded its scratchpad stack reservation"
                )
        patch(state, DIRECTION, struct.pack("<4i", 123, -234, 345, -111), machines)
        step(machines, expected)
        for name, args in (
            ("SetModelPartCollision", (POOL + 16, 0)),
            ("RemoveItem", (POOL,)),
        ):
            expected.events.clear()
            expected.indices.clear()
            if name == "SetModelPartCollision":
                expected.collision(*args)
            else:
                expected.remove(*args)
            for machine in machines:
                machine.indices.clear()
            run(machines, state, s[name], args, events=expected.events)
        checks += 1
    return checks


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    s = bindings()
    s["RandomSeed"] = 0x800CBE38
    sources = independent_sources(s)
    gp = int(specs["trial.exe"]["gp"], 0)
    math = GrappleMath(original, symbols=s, gp=gp)
    machines = [
        SurfaceMachine(image, symbols=s, gp=gp) for image in (original, rebuilt)
    ]
    machines.append(SurfaceMachine(rebuilt, symbols=s, gp=gp, sources=sources))
    print(
        f"Trial terrain effect boundaries: {boundaries(machines, math, s)}", flush=True
    )
    print(f"Trial terrain effect lifetimes: {lifetimes(machines, math, s)}", flush=True)
    print(
        f"Trial published-map probe/trigger handoffs: {published_maps(machines, math, s)}",
        flush=True,
    )
    if any(m.surface_totals != machines[0].surface_totals for m in machines[1:]):
        raise ValueError("trial trigger/constructor totals differ")
    print(
        f"Trial terrain effects: {len(sources)} independent units; calls={dict(machines[0].surface_totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
