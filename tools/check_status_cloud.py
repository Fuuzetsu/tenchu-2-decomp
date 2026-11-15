#!/usr/bin/env python3
"""Check spit/trap cloud construction, growth and complete collision lifetimes.

Actual item allocation/recycling/removal and collision ownership execute. Final
dispersing-smoke emission is a boundary. The existing JP cloud records supplement
guarded state, callback and ABI checks; these are not ordinary-play evidence.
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
from check_actor_setup import COLLISIONS
from check_effect_pool import patch, run, word
from check_geometry import ROOT, signed
from check_graphics import get, put
from check_item_pool import (
    IDENTITY,
    LIST,
    POOL,
    POSITION,
    ExpectedItem,
    ItemMachine,
    initial,
)
from check_map_models import owned
from check_pickup_control import ExpectedPickup
from check_sprite_spawns import half
from check_water_effects import peek

SMOKE, POISON, SPIT, CONTROL = 0x8005CE94, 0x8005CED8, 0x8005CF1C, 0x8005D070
EMIT, CODE, DIRECTION = 0x80046630, 0x801A0000, 0x80154008
ENTRIES = (SMOKE, POISON, SPIT, CONTROL)


class CloudMachine(ItemMachine):
    def __init__(self, image, code=None):
        routes = [(entry, CODE + entry - SMOKE) for entry in ENTRIES] if code else ()
        super().__init__(image, routes, ((CODE, code),) if code else ())
        for entry in (*ENTRIES, EMIT):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in ENTRIES:
            return
        if entry != EMIT:
            return super().boundary(cpu, address, size, data)
        position, direction, kind = (
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)
        )
        self.events.append(
            (
                "cloud",
                position,
                get(self, position, 16),
                direction,
                get(self, direction, 16),
                kind,
            )
        )
        for target, contents in self.mutations.get("cloud", ()):
            put(self, target, contents)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedCloud(ExpectedItem):
    read = ExpectedPickup.read

    def spawn(self, entry, position, direction):
        slot = self.allocate()
        half(self.state, slot, 25)
        half(self.state, slot + 2, 20)
        self.register(slot)
        word(self.state, slot + 128, 0)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        patch(self.state, slot + 40, peek(self.state, position, 16))
        word(self.state, slot + 136, 0)
        patch(self.state, slot + 104, peek(self.state, direction, 16))
        half(self.state, slot + 102, -1)
        index = self.collision(slot + 16, 1)
        collider = COLLISIONS + 48 * index
        patch(self.state, collider + 28, struct.pack("<3h", 40, 20, 40))
        word(self.state, collider + 36, 0)
        half(self.state, collider + 26, 0x5012)
        if entry != SPIT:
            collider = COLLISIONS + 48 * self.read(slot + 102, "<h")
            half(self.state, collider + 26, 0x500A if entry == SMOKE else 0x501C)
        return slot + 8

    def control(self, slot):
        word(self.state, slot + 16, 0)
        age = signed(self.read(slot + 8) + 1)
        word(self.state, slot + 8, age)
        if age >= 81:
            self.collision(slot + 16, 0)
            self.remove(slot)
            return
        if age & 63 == 1 and age < 20:
            collider = COLLISIONS + 48 * self.read(slot + 102, "<h")
            kind = self.read(collider + 26, "<H") & 63
            self.emit(
                "cloud",
                slot + 40,
                peek(self.state, slot + 40, 16),
                slot + 104,
                peek(self.state, slot + 104, 16),
                2 if kind == 10 else 1 if kind == 28 else 0,
            )
        if 32 < self.read(slot + 8) < 65:
            for axis in range(3):
                collider = COLLISIONS + 48 * self.read(slot + 102, "<h")
                size = 4000 if axis == 1 else self.read(slot + 8, "<h") << 6
                half(self.state, collider + 28 + axis * 2, size)


def prepare(machines, *, launch=False, age=0, flags=0x5012, changes=None):
    state = initial(())
    state.update(owned((), ((DIRECTION - 8, 32),)))
    patch(state, DIRECTION, struct.pack("<4i", 17, -23, 31, -41))
    expected = ExpectedCloud(state, None)
    expected.reset()
    if not launch:
        expected.spawn(SPIT, POSITION, DIRECTION)
        word(state, POOL + 8, age)
        half(state, COLLISIONS + 26, flags)
        word(state, POOL + 16, -1)
    expected.events.clear()
    expected.mutations = changes or {}
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.mutations = expected.mutations
    return expected


def step(machines, expected, entry, *args):
    expected.events.clear()
    if entry == CONTROL:
        args = args or (POOL,)
        result = expected.control(*args)
    else:
        args = args or (POSITION, DIRECTION)
        result = expected.spawn(entry, *args)
    run(machines, expected.state, entry, args, result, expected.events)


def checks(machines):
    launches = controls = 0
    vectors = (
        (0, 0, 0, 0),
        (-2147483648, 2147483647, -1, -2147483648),
        (2147483647, -2147483648, 1, 2147483647),
    )
    for entry, position, direction in itertools.product(ENTRIES[:3], vectors, vectors):
        expected = prepare(machines, launch=True)
        patch(expected.state, POSITION, struct.pack("<4i", *position), machines)
        patch(expected.state, DIRECTION, struct.pack("<4i", *direction), machines)
        step(machines, expected, entry)
        launches += 1
    for entry, position, direction in itertools.product(
        ENTRIES[:3],
        (POSITION, POOL + 40, IDENTITY),
        (DIRECTION, POOL + 104, POOL + 128),
    ):
        expected = prepare(machines, launch=True)
        step(machines, expected, entry, position, direction)
        launches += 1
    for age, flags, collision in itertools.product(
        (
            -2147483648,
            -129,
            -128,
            -65,
            -64,
            -1,
            0,
            1,
            19,
            31,
            32,
            63,
            64,
            65,
            79,
            80,
            81,
            2147483647,
        ),
        (0x500A, 0x5012, 0x501C, 0xFFFF),
        (-1, 0, 63),
    ):
        expected = prepare(machines, age=age)
        half(expected.state, POOL + 102, collision, machines)
        half(expected.state, COLLISIONS + 48 * collision + 26, flags, machines)
        step(machines, expected, CONTROL)
        controls += 1
    for entry, event, changes in (
        (SPIT, "allocate", [(POSITION, struct.pack("<4i", 9, -8, 7, -6))]),
        (SMOKE, "register", [(DIRECTION, struct.pack("<4i", -5, 4, -3, 2))]),
        (POISON, "register", [(POOL + 8, struct.pack("<i", -123))]),
        (
            SPIT,
            "collision",
            [(POOL + 102, struct.pack("<h", 2)), (POOL + 8, struct.pack("<i", 17))],
        ),
        (CONTROL, "cloud", [(POOL + 8, struct.pack("<i", 33))]),
        (
            CONTROL,
            "cloud",
            [(POOL + 8, struct.pack("<i", 64)), (POOL + 102, struct.pack("<h", -1))],
        ),
        (CONTROL, "cloud", [(POOL + 8, struct.pack("<i", 65))]),
        (CONTROL, "cloud", [(POOL + 8, struct.pack("<i", 81))]),
        (CONTROL, "cloud", [(POOL + 8, struct.pack("<i", -2147483648))]),
        (CONTROL, "collision", [(POOL + 8, struct.pack("<i", -1))]),
        (CONTROL, "remove", [(POOL + 8, struct.pack("<i", 0))]),
    ):
        expected = prepare(
            machines,
            launch=entry != CONTROL,
            age=0 if event == "cloud" else 80,
            changes={event: changes},
        )
        step(machines, expected, entry)
        if entry == CONTROL:
            controls += 1
        else:
            launches += 1
    return launches, controls


def lifecycle(machines):
    count = 0
    for entry in ENTRIES[:3]:
        expected = prepare(machines, launch=True)
        step(machines, expected, entry)
        count += 1
        for age in range(1, 82):
            step(machines, expected, CONTROL)
            count += 1
            if expected.read(POOL + 8) != age or bool(expected.value(LIST + 4)) != (
                age < 81
            ):
                raise ValueError("cloud changed its complete item lifetime")
            if expected.read(POOL + 102, "<h") != (0 if age < 81 else -1):
                raise ValueError("cloud changed its complete collider lifetime")
            clouds = [event for event in expected.events if event[0] == "cloud"]
            if len(clouds) != (age == 1):
                raise ValueError("cloud changed its emission schedule")
        step(machines, expected, entry)
        count += 1
        if expected.read(POOL + 8) != 0:
            raise ValueError("reused cloud retained its old age")
        expected = prepare(machines, launch=True)
        for _ in range(33):
            step(machines, expected, entry)
            count += 1
    return count


def replay(machines, directory):
    rows = updates = 0
    with (directory / "jp-cloud-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare(machines, launch=True)
            state = expected.state
            patch(state, POSITION, struct.pack("<4i", *row["position"], 0), machines)
            patch(state, DIRECTION, struct.pack("<4i", *row["direction"], 0), machines)
            step(machines, expected, SMOKE if row["trap"] else SPIT)
            initial = {
                "flags": expected.read(COLLISIONS + 26, "<H"),
                "size": list(struct.unpack("<3h", peek(state, COLLISIONS + 28, 6))),
            }
            if (
                initial != row["initial"]
                or expected.value(POOL + 128)
                or expected.value(COLLISIONS + 36)
            ):
                raise ValueError(f"cloud record {number} changed launch")
            for tick, recorded in enumerate(row["states"]):
                if recorded["flags"] is not None:
                    half(state, COLLISIONS + 26, recorded["flags"], machines)
                step(machines, expected, CONTROL)
                actual = {
                    "flags": recorded["flags"],
                    "age": expected.read(POOL + 8),
                    "alive": bool(expected.value(LIST + 4)),
                    "size": list(struct.unpack("<3h", peek(state, COLLISIONS + 28, 6))),
                    "cues": [
                        [
                            list(struct.unpack("<3i", event[2][:12])),
                            list(struct.unpack("<3i", event[4][:12])),
                            event[5],
                        ]
                        for event in expected.events
                        if event[0] == "cloud"
                    ],
                }
                if actual != recorded:
                    raise ValueError(
                        f"cloud record {number}, tick {tick} differs: {actual} != {recorded}"
                    )
                updates += 1
            rows += 1
    return rows, updates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before status-cloud checks")
    code = compile_fixture(ROOT / "src/game.exe/status_cloud.c", CODE)
    machines = [
        CloudMachine(original),
        CloudMachine(rebuilt),
        CloudMachine(original, code),
    ]
    launches, controls = checks(machines)
    print(
        f"Status clouds: {launches} launches, {controls} controls and {lifecycle(machines)} lifetime/recycling steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        rows, updates = replay(machines, args.private)
        print(
            f"Existing JP cloud records: all {rows} lifetimes / {updates} updates pass emission, expansion, expiry and guarded state/callbacks",
            flush=True,
        )


if __name__ == "__main__":
    main()
