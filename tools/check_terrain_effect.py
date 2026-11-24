#!/usr/bin/env python3
"""Check surface activation and handoff to real arrow, spear and cloud constructors.

Reuses item ownership, SDK arithmetic and the existing JP object recorder. Terrain
replies and sound are boundaries; these are CPU/state checks, not ordinary play.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_arrows import ExpectedArrow
from check_arrows import MAIN_SYMBOLS as ARROW_SYMBOLS
from check_effect_pool import MEMSET, patch, run, word
from check_fire_arrows import ExpectedFireArrow, FireArrowMachine
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_pool import ACTOR, POSITION, initial
from check_map_models import owned
from check_map_object_actions import CURRENT_NODE, UPDATE
from check_map_object_contacts import LAST_NODE, TERRAIN
from check_map_objects import ACTIONS, COUNT, DYNAMIC
from check_spear_traps import ExpectedSpear
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_status_cloud import SMOKE, ExpectedCloud
from check_status_cloud import MAIN_SYMBOLS as CLOUD_SYMBOLS
from check_water_effects import peek

EFFECT, CODE = 0x8005E1B8, 0x801A0000
ARROW, SPEAR = 0x8005C304, 0x8005CAF0
SHOTS = {ARROW: "Arrow", SPEAR: "Spear", SMOKE: "Smoke"}
DISABLED, ACTOR_POINTER, CAMERA, CAMERA_MODE, ALTERNATE = (
    0x8008E9A0,
    0x8008EAB0,
    0x8008EBD4,
    0x8008EBC8,
    0x8008EB7A,
)
ROWS, OTHER_ROWS, OBJECTS, OTHER_OBJECTS, PROBE, NODE, OTHER_POSITION = (
    0x80170008,
    0x80171008,
    0x80172008,
    0x80173008,
    0x80174008,
    0x80175008,
    0x80176008,
)
OTHER_ACTOR, DIRECTION = 0x80154008, 0x801FEFE0


class SurfaceMachine(FireArrowMachine):
    def __init__(self, image, code=None):
        super().__init__(image, ((EFFECT, CODE, code),) if code else ())
        self.real_shots, self.node, self.floor = False, NODE, 1000
        for entry in (EFFECT, *SHOTS):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry == EFFECT:
            return
        if entry == MEMSET and UPDATE <= cpu.reg_read(mips.UC_MIPS_REG_RA) < EFFECT:
            return
        if entry != TERRAIN and entry not in SHOTS:
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if entry == TERRAIN:
            event = ("terrain", *map(signed, args[:3]), short(args[3]))
        else:
            event = (
                "shoot",
                entry,
                args[0],
                get(self, args[0], 16),
                get(self, args[1], 16),
            )
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get((event[0], index), ()):
            put(self, target, contents)
        if entry == TERRAIN:
            put(self, CURRENT_NODE, struct.pack("<I", self.node))
            put(self, LAST_NODE, struct.pack("<I", self.node))
            put(
                self,
                CURRENT_NODE + 4,
                get(self, self.node + 12, 2) if self.node else bytes(2),
            )
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.floor & 0xFFFFFFFF)
        elif self.real_shots:
            return
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedSurface(ExpectedFireArrow):
    def __init__(self, state, math, changes=None):
        super().__init__(state, math, changes, {**ARROW_SYMBOLS, **CLOUD_SYMBOLS})
        self.fire_variant = True

    def action(self, index):
        return self.read(ACTIONS, "<I") + index * 112

    def object(self, target):
        return self.read(DYNAMIC, "<I") + target * 120

    def trig(self, entry, angle):
        angle = signed(angle)
        self.emit("sin" if entry == SIN else "cos", angle)
        return self.math.call(entry, angle)

    def activate(self):
        state, value = self.state, self.read
        material = value(PROBE + 8, "<H")
        index = material & 255
        if value(DISABLED, "<h") or material & 0xF00 != 0x400:
            return -1
        if index >= value(COUNT + 6, "<h"):
            return -1
        row = self.action(index)
        kind = value(row + 104, "<h")
        if kind == -1:
            return -1
        actor = value(ACTOR_POINTER, "<I")
        focused = actor == value(CAMERA, "<I")
        health = value(actor + 8, "<h")
        if kind == 19:
            if focused and health < 1:
                word(state, CAMERA_MODE, 19)
                half(state, ALTERNATE, 1)
            return kind
        if health < 1 or (not focused and not value(actor, "<I") & 0x100000):
            return -1
        position = value(actor + 44, "<I")
        y, floor, height = value(position + 4), value(PROBE), value(PROBE + 4)
        end = signed(floor + height) if material & 0xC000 else floor
        if y < min(floor, end) or y > max(floor, end):
            return -1
        active = value(row + 108, "<H") & 0x8000
        if kind in (0, 1, 2, 3, 9):
            if active or value(self.object(value(row + 106, "<h")) + 112, "<h") == -1:
                return -1
            if kind == 9:
                self.emit(
                    "terrain", *struct.unpack("<3i", peek(state, row + 88, 12)), 2
                )
                word(state, CURRENT_NODE, self.node)
                word(state, LAST_NODE, self.node)
                half(
                    state,
                    CURRENT_NODE + 4,
                    value(self.node + 12, "<h") if self.node else 0,
                )
                if self.node:
                    half(state, self.node + 12, (value(COUNT + 6, "<H") & 255) | 0x400)
                row = self.action(index)
            half(state, row + 108, 0x8000)
            if kind == 9:
                target = value(row + 106, "<h")
                for entry, offset in ((SIN, 88), (COS, 96)):
                    angle = value(self.object(target) + 114, "<h")
                    speed = (self.trig(entry, angle) >> 12) * -200
                    word(state, self.action(index) + offset, speed)
        elif kind in (6, 7):
            if not active:
                half(state, row + 108, value(row + 108, "<H") | 0x8000)
            if not active or focused:
                word(state, self.object(value(row + 106, "<h")) + 108, actor)
        elif 10 <= kind <= 15:
            if active:
                return -1
            half(state, row + 108, 0x8000)
            if kind in (12, 13):
                for axis in range(3):
                    result = value(position + axis * 4) - value(row + 88 + axis * 4)
                    if axis == 1:
                        result -= divide(value(actor + 14, "<h"), 2)
                    word(state, DIRECTION + axis * 4, result)
                entry, sound = ARROW, 61
            else:
                word(state, DIRECTION + 4, 0)
                for trig, offset in ((SIN, 0), (COS, 8)):
                    result = self.trig(trig, value(self.action(index) + 100) << 4)
                    result = (
                        ((-result >> 7) * 1000) >> 5
                        if kind < 12
                        else ((result >> 7) * 5) >> 4
                    )
                    word(state, DIRECTION + offset, result)
                entry, sound = (SPEAR, 63) if kind < 12 else (SMOKE, None)
            if sound is not None:
                at = self.action(index) + 88
                self.emit("sound", at, sound, peek(state, at, 16))
            self.origin, self.source = self.action(index) + 88, DIRECTION
            self.emit(
                "shoot",
                entry,
                self.origin,
                peek(state, self.origin, 16),
                peek(state, DIRECTION, 16),
            )
            if self.real_shots:
                if entry == ARROW:
                    ExpectedArrow.launch(self)
                elif entry == SPEAR:
                    ExpectedSpear.launch(self)
                else:
                    ExpectedCloud.spawn(self, entry, self.origin, self.source)
        return kind


def prepare(
    machines,
    math,
    *,
    kind=12,
    phase=0,
    index=0,
    count=2,
    material=None,
    disabled=0,
    health=100,
    focused=True,
    visible=False,
    actor_height=1701,
    position=(0, 0, 0),
    floor=0,
    height=1000,
    angle=23,
    yaw=1025,
    model=0,
    target=0,
    node=NODE,
    pad=-111,
    real_shots=False,
    changes=None,
):
    state = initial(())
    del state[COLLISION_COUNT - 8]
    state.update(
        owned(
            (),
            (
                (0x8008E804, 32),
                (DISABLED - 8, 24),
                (ACTOR_POINTER - 8, 32),
                (0x8008EB70, 24),
                (COUNT, 24),
                (0x8008EBC0, 32),
                (ROWS - 8, 240),
                (OTHER_ROWS - 8, 240),
                (OBJECTS - 8, 256),
                (OTHER_OBJECTS - 8, 256),
                (PROBE - 8, 32),
                (NODE - 8, 48),
                (OTHER_POSITION - 8, 32),
                (OTHER_ACTOR - 8, 392),
                (DIRECTION, 16),
            ),
        )
    )
    spans = sorted((at, at + len(data)) for at, data in state.items())
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        raise ValueError("surface fixture regions overlap")
    expected = ExpectedSurface(state, math, changes)
    expected.reset()
    expected.events.clear()
    expected.indices.clear()
    expected.node, expected.real_shots = node, real_shots
    expected.floor = 1000 if node else -2147483648
    half(state, COLLISION_COUNT, 0)
    word(state, DISABLED, disabled)
    word(state, ACTOR_POINTER, ACTOR)
    word(state, CAMERA, ACTOR if focused else OTHER_ACTOR)
    word(state, CAMERA_MODE, 7)
    half(state, ALTERNATE, 0)
    half(state, COUNT + 6, count)
    word(state, ACTIONS, ROWS - index * 112)
    word(state, DYNAMIC, OBJECTS - target * 120)
    word(state, CURRENT_NODE, 0)
    word(state, LAST_NODE, 0)
    patch(
        state,
        PROBE,
        struct.pack(
            "<2iHhI",
            floor,
            height,
            (0x400 | index) if material is None else material,
            -3,
            0x12345678,
        ),
    )
    patch(state, NODE, struct.pack("<8h", 100, 0, -3000, -3000, 3000, 3000, 0x123, -1))
    patch(state, DIRECTION, struct.pack("<4i", 123, -234, 345, signed(pad)))
    for actor, at in ((ACTOR, POSITION), (OTHER_ACTOR, OTHER_POSITION)):
        word(state, actor, 0x100000 if visible else 0)
        half(state, actor + 8, health)
        half(state, actor + 14, actor_height)
        word(state, actor + 44, at)
        patch(state, at, struct.pack("<4i", *position, -777))
    for base in (ROWS, OTHER_ROWS):
        patch(state, base + 88, struct.pack("<4i", 1000, 0, 1000, signed(angle)))
        patch(
            state,
            base + 104,
            struct.pack("<4h", short(kind), short(target), short(phase), -123),
        )
        half(state, base + 112 + 104, -1)
    for base in (OBJECTS, OTHER_OBJECTS):
        for i in range(2):
            at = base + i * 120
            patch(
                state,
                at + 112,
                struct.pack("<4h", short(model), short(yaw), short(kind), -234),
            )
            word(state, at + 108, OTHER_ACTOR)
    for machine in machines:
        install(machine, expected)
    return expected


def install(machine, expected):
    for at, data in expected.state.items():
        put(machine, at, bytes(data))
    machine.events.clear()
    machine.indices.clear()
    machine.normal_address = None
    machine.mutations = expected.mutations
    machine.real_shots, machine.node = expected.real_shots, expected.node
    machine.floor = expected.floor


def step(machines, expected):
    expected.events.clear()
    expected.indices.clear()
    result = expected.activate()
    for machine in machines:
        machine.indices.clear()
    run(
        machines, expected.state, EFFECT, (PROBE,), result & 0xFFFFFFFF, expected.events
    )
    return result


def checks(machines, math):
    cases = [
        dict(kind=kind, phase=phase)
        for kind, phase in itertools.product(
            (-32768, -2, -1, *range(23), 32767), (0, 1, 0x7FFF, 0x8000, 0xFFFF)
        )
    ]
    cases += [dict(disabled=value) for value in (1, -1, 0xFFFF0000, 0x10000)]
    cases += [
        dict(index=index, count=count)
        for index, count in itertools.product(
            (0, 1, 254, 255), (-32768, -1, 0, 1, 2, 255, 256, 32767)
        )
    ]
    cases += [
        dict(kind=kind, health=health, focused=focused, visible=visible)
        for kind, health, focused, visible in itertools.product(
            (6, 12, 19), (-32768, -1, 0, 1, 32767), (False, True), (False, True)
        )
    ]
    cases += [
        dict(material=material, floor=floor, height=height, position=(0, y, 0))
        for material, (floor, height), y in itertools.product(
            (0, 0x300, 0x400, 0x4400, 0x8400, 0xC400, 0xF400),
            ((0, 0), (0, 1000), (1000, -1000), (2147483647, 1), (-2147483648, -1)),
            (-2147483648, -1, 0, 1, 1000, 1001, 2147483647),
        )
    ]
    cases += [
        dict(kind=kind, actor_height=height, position=(2147483647, 0, -2147483648))
        for kind, height in itertools.product((12, 13), (-32768, -1, 0, 1, 32767))
    ]
    cases += [
        dict(kind=kind, angle=angle, yaw=angle)
        for kind, angle in itertools.product(
            (9, 10, 14), (-32768, -1025, -1, 0, 1, 1024, 1025, 2048, 4095, 32767)
        )
    ]
    cases += [
        dict(kind=kind, model=model, target=target)
        for kind, model, target in itertools.product(
            (0, 1, 2, 3, 9), (-32768, -2, -1, 0, 32767), (-32768, -1, 255, 32767)
        )
    ]
    for kind, boundary in itertools.product(
        (9, 10, 12, 14), ("terrain", "sin", "cos", "sound", "shoot")
    ):
        changes = {
            (boundary, 0): [
                (ACTIONS, struct.pack("<I", OTHER_ROWS)),
                (DYNAMIC, struct.pack("<I", OTHER_OBJECTS)),
                (OTHER_OBJECTS + 114, struct.pack("<h", -1025)),
                (OTHER_ROWS + 88, struct.pack("<4i", -900, -800, -700, -13)),
                (OTHER_ROWS + 104, struct.pack("<h", 21)),
                (COUNT + 6, struct.pack("<h", 257)),
                (ACTOR_POINTER, struct.pack("<I", OTHER_ACTOR)),
            ]
        }
        cases.append(dict(kind=kind, changes=changes))
    cases += [dict(kind=9, node=node) for node in (0, NODE)]
    for options in cases:
        try:
            step(machines, prepare(machines, math, **options))
        except Exception as error:
            raise ValueError(f"surface case failed: {options}") from error
    return len(cases)


def integration(machines, math):
    count = 0
    for kind, pad in itertools.product(range(10, 16), (-2147483648, -1, 0, 2049, 8000)):
        expected = prepare(machines, math, kind=kind, pad=pad, real_shots=True)
        step(machines, expected)
        # Re-trigger only after the actual map-action cooldown expires.
        for tick in range(301 if kind >= 14 else 151):
            age = (tick + 1) | 0x8000
            half(
                expected.state,
                ROWS + 108,
                0 if tick == (300 if kind >= 14 else 150) else age,
            )
            run(
                machines,
                {at: data for at, data in expected.state.items() if at != DIRECTION},
                UPDATE,
            )
        # The dispatcher uses the caller's scratch stack too. Give the next
        # activation the same explicitly seeded fourth word as its first call.
        word(expected.state, DIRECTION + 12, pad)
        for machine in machines:
            put(machine, DIRECTION, peek(expected.state, DIRECTION, 16))
        step(machines, expected)
        count += 1
    return count


def recorded(machine, result):
    objects = []
    for i in range(2):
        at = OBJECTS + i * 120
        objects.append(
            dict(
                position=list(read(machine, at + 88, "<3i")),
                coordinate=list(read(machine, at + 24, "<3i")),
                model=read(machine, at + 112, "<h")[0],
                yaw=read(machine, at + 114, "<h")[0],
                roll=read(machine, at + 100, "<i")[0],
                kind=read(machine, at + 116, "<h")[0],
                link=read(machine, at + 104, "<h")[0],
                clock=read(machine, at + 106, "<h")[0],
                actor=read(machine, at + 108, "<I")[0] == ACTOR,
                flags=read(machine, COLLISIONS + i * 48 + 26, "<H")[0],
            )
        )
    events = []
    for event in machine.events:
        if event[0] == "sound":
            events.append(["sound", list(struct.unpack("<4i", event[3])[:3]), event[2]])
        elif event[0] == "shoot":
            events.append(
                [
                    "shoot",
                    SHOTS[event[1]],
                    list(struct.unpack("<4i", event[3])[:3]),
                    list(struct.unpack("<4i", event[4])[:3]),
                ]
            )
    return dict(
        result=result,
        objects=objects,
        trigger_position=list(read(machine, ROWS + 88, "<3i")),
        clock=read(machine, ROWS + 108, "<H")[0],
        node=list(read(machine, NODE, "<8h")),
        background=read(machine, ALTERNATE, "<h")[0] != 0,
        events=events,
    )


def replay(machines, math, directory):
    count = 0
    for line in (directory / "jp-objects-oracle.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["op"] != "surface":
            continue
        trigger = row["trigger"]
        expected = prepare(
            (),
            math,
            kind=trigger["kind"],
            phase=trigger["clock"],
            target=trigger["target"],
            material=row["material"],
            disabled=int(row["hidden"]),
            health=row["health"],
            focused=row["focus"],
            visible=row["visible"],
            actor_height=row["height"],
            position=row["position"],
            floor=row["probe_floor"],
            height=row["probe_height"],
            angle=trigger["angle"],
            node=NODE if row["floor"] is not None else 0,
        )
        state = expected.state
        expected.floor = row["floor"] * 10 if expected.node else -2147483648
        word(state, CAMERA_MODE, 0)
        patch(
            state,
            NODE,
            struct.pack("<8h", row["floor"] or 0, 0, -3000, -3000, 3000, 3000, 0, -1),
        )
        for i, obj in enumerate(row["objects"]):
            at = OBJECTS + i * 120
            patch(state, at + 24, struct.pack("<4i", *obj["coordinate"], 0))
            patch(state, at + 88, struct.pack("<4i", *obj["position"], 0))
            patch(
                state,
                at + 104,
                struct.pack(
                    "<hhIhhhh",
                    obj["link"],
                    obj["clock"],
                    ACTOR,
                    obj["model"],
                    obj["yaw"],
                    obj["kind"],
                    0,
                ),
            )
            half(state, at + 86, i)
            half(state, COLLISIONS + i * 48 + 26, 0x1000)
        for machine in machines:
            install(machine, expected)
        result = step(machines, expected)
        for machine in machines:
            actual = recorded(machine, result)
            if actual != row["expected"]:
                raise ValueError(
                    f"saved surface {count} differs: {actual} != {row['expected']}"
                )
        count += 1
    if count != 5000:
        raise ValueError(f"incomplete saved surface evidence: {count}")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("run the exact GAME.EXE build before surface checks")
    code = compile_fixture(
        ROOT / "src/game.exe/terrain_effect.c",
        CODE,
        ("TerrainEffectsDisabled",),
        CODE + 0x8000,
    )
    machines = [
        SurfaceMachine(original),
        SurfaceMachine(rebuilt),
        SurfaceMachine(rebuilt, code),
    ]
    math = GrappleMath(original)
    count = checks(machines, math)
    launches = integration(machines, math)
    print(
        f"Terrain effects: {count} owned activation cases and {launches} real projectile/cooldown/retrigger sequences pass retail/rebuilt/independent C"
    )
    if args.private:
        count = replay(machines, math, args.private)
        print(
            f"Terrain effects: all {count} existing JP surface records pass with complete guarded state, ordered callbacks and ABI"
        )


if __name__ == "__main__":
    main()
