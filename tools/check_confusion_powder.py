#!/usr/bin/env python3
"""Check powder placement, cached emission and the complete collision lifetime.

Actual item/collision ownership and SDK trigonometry execute. Owned cases supply
terrain replies; private records use real MCD terrain. World attachment and final
particle emission are boundaries. These are instruction checks, not play proof.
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
from check_actor_physics import MAP, TERRAIN as TERRAIN_STATE, load_map
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_caltrops import ROTATION
from check_effect_pool import patch, run, word
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_mine import ExpectedMine, MineMachine, prepare as mine_inputs
from check_item_motion import CURRENT, NODE
from check_item_pool import ACTOR, MODEL, MOVE, POOL, TERRAIN, WORLD_RESULT
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL, POWDER, CODE = 0x80058918, 0x80058A90, 0x8004547C, 0x801A0000


class PowderMachine(MineMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        if code is not None:
            put(self, CODE, code)
            for entry in (LAUNCH, CONTROL):
                target = CODE + entry - LAUNCH
                self.routes[entry] = target
                self.canonical[target] = entry
        for entry in (LAUNCH, CONTROL, POWDER, *self.routes.values()):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (LAUNCH, CONTROL) or (entry == TERRAIN and self.real_motion):
            return
        if entry not in (MOVE, POWDER):
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        event = (
            ("move", *map(short, args[1:]))
            if entry == MOVE
            else ("powder", args[0], get(self, args[0], 16), signed(args[1]))
        )
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if entry == POWDER:
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedPowder(ExpectedMine):
    def launch(self):
        slot = self.allocate()
        self.emit("world", self.read(ACTOR + 96, "<I") + 268, 0)
        patch(self.state, WORLD_RESULT, struct.pack("<4i", *self.attachments[0]))
        half(self.state, slot, 14)
        half(self.state, slot + 2, 11)
        self.register(slot)
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        word(self.state, slot + 128, ACTOR)
        xyz = struct.unpack("<3i", peek(self.state, slot + 40, 12))
        word(self.state, CURRENT, NODE)
        half(self.state, NODE + 12, self.material)
        self.emit("terrain", *xyz, 1)
        word(self.state, slot + 140, self.height)
        word(self.state, slot + 44, self.height)
        yaw = self.read(self.read(ACTOR + 48, "<I") + 2, "<h")
        self.emit("move", 1, 0, yaw)
        self.emit("sin", yaw)
        x = -self.math.call(SIN, yaw)
        self.emit("cos", yaw)
        z = -self.math.call(COS, yaw)
        for axis, value in enumerate((x, 0, z)):
            at = slot + 40 + axis * 4
            word(self.state, at, self.read(at) + (value >> 3))
        half(self.state, slot + 102, -1)
        index = self.collision(slot + 16, 1)
        patch(
            self.state,
            COLLISIONS + index * 48 + 28,
            struct.pack("<3h", 1500, 4000, 1500),
        )
        word(self.state, COLLISIONS + index * 48 + 36, ACTOR)
        half(self.state, COLLISIONS + index * 48 + 26, 0x500E)
        self.emit(
            "powder",
            WORLD_RESULT,
            peek(self.state, WORLD_RESULT, 16),
            self.read(self.read(ACTOR + 48, "<I") + 2, "<h"),
        )
        return slot + 8

    def control(self):
        age = self.read(POOL + 8)
        word(self.state, POOL + 8, age + 1)
        if age > 30:
            self.collision(POOL + 16, 0)
            self.remove(POOL)


def prepare(machines, math, *, launch=False, attachments=None, **settings):
    prior = mine_inputs((), math, place=launch, **settings)
    state = prior.state
    expected = ExpectedPowder(state, math, settings.get("changes"))
    expected.height, expected.material = prior.height, prior.material
    expected.attachments = attachments or ((111, -222, 333, -444),)
    if not launch:
        half(state, POOL, 14)
        half(state, POOL + 2, 11)
        half(state, COLLISIONS + 48 + 26, 0x500E)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.attachments, machine.mutations = (
            expected.attachments,
            settings.get("changes") or {},
        )
        machine.real_motion = False
        machine.indices.clear()
    return expected


def step(machines, expected, entry):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
    result = expected.launch() if entry == LAUNCH else expected.control()
    run(
        machines,
        expected.state,
        entry,
        (ACTOR if entry == LAUNCH else POOL,),
        result,
        expected.events,
    )


def checks(machines, math):
    counts = [0, 0]
    for height, material, yaw in itertools.product(
        (-2147483648, -1, 0, 2147483647),
        (0, 0x100, 0x200, 0xFFFF),
        (-32768, -1, 0, 1024, 1234, 32767),
    ):
        expected = prepare(
            machines, math, launch=True, height=height, material=material, yaw=yaw
        )
        step(machines, expected, LAUNCH)
        counts[0] += 1
    for age, collision in itertools.product(
        (-2147483648, -1, 0, 1, 29, 30, 31, 32, 33, 2147483647),
        (-1, 0, 1, 63),
    ):
        expected = prepare(machines, math, ticks=age)
        half(expected.state, POOL + 102, collision, machines)
        step(machines, expected, CONTROL)
        counts[1] += 1
    for xyz, yaw in itertools.product(
        (
            (-2147483648, 2147483647, -2147483648, -1),
            (2147483647, -2147483648, 2147483647, -2147483648),
        ),
        (0, 1024, 2048, 3072),
    ):
        expected = prepare(machines, math, launch=True, attachments=(xyz,), yaw=yaw)
        step(machines, expected, LAUNCH)
        counts[0] += 1
    for entry, key, changes in (
        (LAUNCH, "allocate", [(ACTOR + 96, struct.pack("<I", MODEL + 4))]),
        (
            LAUNCH,
            "register",
            [(WORLD_RESULT, struct.pack("<4i", -1111, 2222, -3333, 4444))],
        ),
        (
            LAUNCH,
            "terrain",
            [
                (WORLD_RESULT, struct.pack("<4i", 101, -202, 303, -404)),
                (ROTATION + 2, struct.pack("<h", -2345)),
            ],
        ),
        (
            LAUNCH,
            "move",
            [
                (POOL + 40, struct.pack("<4i", 2147483647, -123, -2147483648, 456)),
                (ROTATION + 2, struct.pack("<h", 2345)),
            ],
        ),
        (LAUNCH, "sin", [(ROTATION + 2, struct.pack("<h", 0))]),
        (
            LAUNCH,
            "cos",
            [(WORLD_RESULT, struct.pack("<4i", -1001, 2002, -3003, 4004))],
        ),
        (
            LAUNCH,
            "collision",
            [
                (ROTATION + 2, struct.pack("<h", -32768)),
                (WORLD_RESULT, struct.pack("<4i", 909, -808, 707, -606)),
            ],
        ),
        (LAUNCH, "powder", [(POOL + 8, struct.pack("<i", 31))]),
        (CONTROL, "collision", [(POOL + 8, struct.pack("<i", -1))]),
        (CONTROL, "remove", [(POOL + 8, struct.pack("<i", 30))]),
    ):
        expected = prepare(
            machines,
            math,
            launch=entry == LAUNCH,
            ticks=31,
            changes={key: changes},
        )
        step(machines, expected, entry)
        counts[int(entry == CONTROL)] += 1
    return counts


def lifecycle(machines, math):
    expected = prepare(machines, math, launch=True)
    step(machines, expected, LAUNCH)
    for age in range(1, 34):
        step(machines, expected, CONTROL)
        if expected.read(POOL + 8) != age or (("remove", POOL) in expected.events) != (
            age >= 32
        ):
            raise ValueError("confusion powder changed its full expiry schedule")
        if expected.read(POOL + 102, "<h") != (0 if age < 32 else -1):
            raise ValueError("confusion powder changed collision lifetime")
    step(machines, expected, LAUNCH)
    if expected.read(POOL + 8) != 0:
        raise ValueError("reused powder retained its previous age")
    expected = prepare(machines, math, launch=True)
    for _ in range(33):
        step(machines, expected, LAUNCH)
    return 68


def item_state(machine):
    return {
        "owner": 0,
        "position": dict(
            zip(("x", "y", "z"), read(machine, POOL + 40, "<3i"), strict=True)
        ),
        "floor": read(machine, POOL + 140, "<i")[0],
        "age": read(machine, POOL + 8, "<i")[0],
    }


def replay(machines, math, directory, volume):
    files = volume_files(File(volume))
    map_id, map_bytes, count = None, None, 0
    with (directory / "jp-powder-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare(machines, math, launch=True, yaw=row["yaw"])
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, COLLISIONS + 48, bytes(48), machines)
            word(state, TERRAIN_STATE, MAP, machines)
            patch(state, TERRAIN_STATE + 4, bytes(28), machines)
            half(state, COLLISION_COUNT, 1, machines)
            if map_id != row["map"]:
                map_id = row["map"]
                resource = files[
                    (
                        name_hash(r"o:\cdimage\game\stage\map" + str(map_id)),
                        name_hash("map.mcd"),
                    )
                ]
                if MAP + resource.size >= POOL - 8:
                    raise ValueError("powder map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            for entry in (LAUNCH, CONTROL):
                snapshots, calls = None, None
                for machine in machines:
                    machine.real_motion = True
                    machine.attachments = (tuple(row["origin"]) + (0,),)
                    if entry == CONTROL:
                        put(machine, POOL + 8, struct.pack("<i", row["before"]["age"]))
                        if item_state(machine) != row["before"]:
                            raise ValueError(f"powder record {number} changed input")
                    machine.events.clear()
                    machine.indices.clear()
                    value = machine.checked_call(
                        entry, ACTOR if entry == LAUNCH else POOL
                    )
                    if entry == LAUNCH:
                        cues = [
                            [list(struct.unpack("<3i", event[2][:12])), event[3]]
                            for event in machine.events
                            if event[0] == "powder"
                        ]
                        if (
                            value & 0xFFFFFFFF != POOL + 8
                            or item_state(machine) != row["launch"]
                            or cues != row["cues"]
                            or read(machine, COLLISIONS + 48 + 26, "<H")[0]
                            != row["flags"]
                            or list(read(machine, COLLISIONS + 48 + 28, "<3h"))
                            != row["size"]
                            or read(machine, COLLISIONS + 48 + 36, "<I")[0] != ACTOR
                        ):
                            raise ValueError(
                                f"powder record {number} changed launch: "
                                f"value={value:#x}, state={item_state(machine)}, "
                                f"cues={cues}, collision={read(machine, COLLISIONS + 48 + 26, '<H3h')}, "
                                f"owner={read(machine, COLLISIONS + 48 + 36, '<I')}"
                            )
                    elif (
                        item_state(machine) != row["after"]
                        or (("remove", POOL) not in machine.events) != row["alive"]
                    ):
                        raise ValueError(f"powder record {number} changed update")
                    current = {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    }
                    if snapshots is None:
                        snapshots, calls = current, list(machine.events)
                    elif snapshots != current or machine.events != calls:
                        raise ValueError(
                            f"powder record {number} changed guarded state or callbacks"
                        )
                    if get(machine, MAP, len(map_bytes)) != map_bytes:
                        raise ValueError("powder replay modified terrain")
            count += 1
    if not count:
        raise ValueError("powder replay received no records")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private replay requires both --private and --volume")
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before confusion-powder checks")
    code = compile_fixture(ROOT / "src/game.exe/confusion_powder.c", CODE)
    machines = [
        PowderMachine(original),
        PowderMachine(rebuilt),
        PowderMachine(original, code),
    ]
    math = GrappleMath(original)
    launches, controls = checks(machines, math)
    print(
        f"Confusion powder: {launches} launches, {controls} controls and {lifecycle(machines, math)} lifetime/recycling steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP powder records: {replay(machines, math, args.private, args.volume)} pass terrain placement, expiry and guarded state/callbacks",
            flush=True,
        )


if __name__ == "__main__":
    main()
