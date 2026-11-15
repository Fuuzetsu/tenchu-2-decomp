#!/usr/bin/env python3
"""Check sleeping-bomb launches, contacts, gas phases and complete lifetimes.

Reuses item/collision ownership and explosive SDK/terrain fixtures. Owned cases
supply motion/terrain; saved JP records execute real MCD terrain and motion.
World attachments, gas emission, drawing and audio are explicit boundaries.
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
from check_blade_control import PARTS
from check_effect_pool import patch, word
from check_explosives import (
    CODE,
    ROOT_POSITION,
    ExpectedGrenade,
    ExplosiveMachine,
    explosive_state,
    prepare as explosive_prepare,
    recorded_cues,
    step as explosive_step,
)
from check_geometry import ROOT, short
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_pool import ACTOR, POOL, POSITION, WORLD_RESULT
from check_pickup_control import ACTOR_B
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL, GAS = 0x80059C3C, 0x80059F40, 0x80045694


class SleepingBombMachine(ExplosiveMachine):
    def __init__(self, image, codes=()):
        super().__init__(image, codes)
        for entry in (LAUNCH, CONTROL, GAS):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (LAUNCH, CONTROL):
            return
        if entry != GAS:
            return super().boundary(cpu, address, size, data)
        position, phase = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        self.events.append(("gas", get(self, position, 16), short(phase)))
        index = self.indices["gas"]
        self.indices["gas"] += 1
        for target, contents in self.mutations.get(
            ("gas", index), self.mutations.get("gas", ())
        ):
            put(self, target, contents)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedSleepingBomb(ExpectedGrenade):
    def launch(self):
        return super().launch(
            item=18, handler=14, gravity=8, flags=0x1212, reset_ticks=True
        )

    def control(self, result):
        age = self.read(POOL + 8)
        if age == 0:
            self.emit("motion", peek(self.state, POOL + 8, 140))
            if result < 0:
                self.collision(POOL + 16, 0)
                self.remove(POOL)
                return
            if result:
                speed, wet = self.read(POOL + 136), self.read(POOL + 12) & 1
                if speed and not wet:
                    word(self.state, POOL + 136, speed >> 1)
                    word(self.state, POOL + 116, 16)
                    for axis in range(3):
                        at = POOL + 104 + axis * 4
                        word(
                            self.state,
                            at,
                            (self.read(at) >> 1) * (-1 if axis == 1 else 1),
                        )
                else:
                    if not speed and not wet:
                        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                        half(self.state, own + 26, 0x5012)
                    word(self.state, POOL + 8, 1)
            own = COLLISIONS + self.read(POOL + 102, "<h") * 48
            if self.read(own + 16):
                self.query(True)
                while (index := self.query()) >= 0:
                    if not self.read(COLLISIONS + index * 48 + 26, "<H") & 0x200:
                        for offset in (104, 112, 136):
                            word(self.state, POOL + offset, 0)
        elif age > 95:
            self.collision(POOL + 16, 0)
            self.remove(POOL)
            return
        else:
            if not self.read(POOL + 12) & 1:
                if age & 15 == 1:
                    self.emit("gas", peek(self.state, POOL + 40, 16), short(age))
                growing = self.read(POOL + 8) <= 32
                for axis in range(3):
                    own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                    size = (
                        self.read(POOL + 8, "<H") << 7
                        if growing and axis != 1
                        else 4000
                    )
                    half(self.state, own + 28 + axis * 2, size)
            word(self.state, POOL + 8, self.read(POOL + 8) + 1)
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))


def prepare(machines, math, *, launch=False, velocity=None, **settings):
    prior = explosive_prepare((), math, launch=launch, **settings)
    state = prior.state
    expected = ExpectedSleepingBomb(state, math, settings.get("changes"))
    expected.height, expected.material = prior.height, prior.material
    if not launch:
        half(state, POOL, 18)
        half(state, POOL + 2, 14)
        word(state, POOL + 116, 8)
        if velocity is not None:
            patch(state, POOL + 104, struct.pack("<3i", *velocity))
        half(state, COLLISIONS + 48 + 26, 0x1212)
        patch(state, COLLISIONS + 48 + 28, struct.pack("<3h", 400, 400, 400))
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.attachments, machine.mutations = (
            expected.attachments,
            settings.get("changes") or {},
        )
        machine.real_motion = False
    return expected


def step(machines, expected, entry, result=0):
    return explosive_step(machines, expected, entry, result, launch_entry=LAUNCH)


def checks(machines, math):
    count, traps = [0, 0], 0
    for action, height, direction in itertools.product(
        (0x603, 0x30F, 0x310, 0x311, 0x312, 0xFFFF),
        (-2147483648, -1000, 1000),
        ((0, 0, 0), (0, 4096, 0), (1200, -2400, 3600), (-32768, 0, -32768)),
    ):
        expected = prepare(
            machines,
            math,
            launch=True,
            action=action,
            height=height,
            direction=direction,
            view=(direction[0], direction[2]),
        )
        traps += step(machines, expected, LAUNCH)
        count[0] += 1
    for action, view in ((0x310, (-38912, -24576)), (0x311, (-22528, -40960))):
        expected = prepare(machines, math, launch=True, action=action, view=view)
        traps += step(machines, expected, LAUNCH)
        count[0] += 1
    for age, result, speed, wet in itertools.product(
        (
            -2147483648,
            -65535,
            -15,
            -1,
            0,
            1,
            16,
            17,
            31,
            32,
            33,
            49,
            65,
            81,
            95,
            96,
            2147483647,
        ),
        (-1, 0, 1),
        (0, 1, -1, 300),
        (False, True),
    ):
        expected = prepare(machines, math, ticks=age, speed=speed, wet=wet)
        step(machines, expected, CONTROL, result)
        count[1] += 1
    for flags, result in itertools.product(
        (0, 0x40, 0x100, 0x200, 0x1200, 0x1201, 0x2000, 0x4000, 0x5044, 0xFFFF),
        (0, 1),
    ):
        expected = prepare(
            machines,
            math,
            contacts=((0, 0x200, ACTOR), (2, flags, ACTOR_B), (3, 0x200, ACTOR_B)),
            velocity=(-2147483648, -13, 2147483647),
        )
        step(machines, expected, CONTROL, result)
        count[1] += 1
    for entry, key, changes in (
        (LAUNCH, "world", [(ACTOR + 120, struct.pack("<h", 0x310))]),
        (LAUNCH, "normal", [(POOL + 104, struct.pack("<3i", -11, -13, -17))]),
        (
            LAUNCH,
            "terrain",
            [
                (ACTOR + 44, struct.pack("<I", WORLD_RESULT)),
                (POOL + 8, struct.pack("<i", 81)),
                (POOL + 136, struct.pack("<i", 2147483647)),
            ],
        ),
        (
            CONTROL,
            "motion",
            [(POOL + 136, bytes(4)), (POOL + 12, struct.pack("<I", 1))],
        ),
        (
            CONTROL,
            "gas",
            [(POOL + 8, struct.pack("<i", 33)), (POOL + 102, struct.pack("<h", 3))],
        ),
        (
            CONTROL,
            "gas",
            [
                (POOL + 8, struct.pack("<i", 2147483647)),
                (POOL + 12, struct.pack("<I", 1)),
            ],
        ),
        (CONTROL, "draw", [(POOL + 8, struct.pack("<i", 96))]),
    ):
        expected = prepare(
            machines,
            math,
            launch=entry == LAUNCH,
            height=-2147483648,
            ticks=1 if key in ("gas", "draw") else 0,
            changes={key: changes},
        )
        traps += step(machines, expected, entry, 1)
        count[int(entry == CONTROL)] += 1
    return count, traps


def lifecycle(machines, math):
    count = 0
    for wet, contact in ((False, False), (True, False), (False, True)):
        expected = prepare(machines, math, launch=True)
        step(machines, expected, LAUNCH)
        count += 1
        word(expected.state, POOL + 12, int(wet), machines)
        if contact:
            word(expected.state, COLLISIONS + 48 + 16, 1, machines)
            patch(
                expected.state,
                COLLISIONS + 48 + 40,
                struct.pack("<Q", 1 << 2),
                machines,
            )
            half(expected.state, COLLISIONS + 2 * 48 + 26, 0x2000, machines)
        while expected.read(POOL + 8) == 0:
            step(machines, expected, CONTROL, 1)
            count += 1
        for _ in range(96):
            step(machines, expected, CONTROL)
            count += 1
        if ("remove", POOL) not in expected.events:
            raise ValueError("sleeping-bomb lifecycle did not remove its item")
    return count


def replay(machines, math, directory, volume):
    files = volume_files(File(volume))
    map_id, map_bytes, count = None, None, 0
    with (directory / "jp-sleep-bomb-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare(
                machines,
                math,
                launch=True,
                action=row["action"],
                direction=row["direction"],
                view=(row["direction"][0], row["direction"][2]),
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, COLLISIONS + 48, bytes(48), machines)
            patch(state, ROOT_POSITION, struct.pack("<4i", *row["actor"], 0), machines)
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
                    raise ValueError("sleeping-bomb map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            for launching in (True, False):
                snapshots, calls = None, None
                for machine in machines:
                    machine.real_motion = True
                    machine.attachments = (tuple(row["origin"]) + (0,),)
                    if not launching:
                        before = row["before"]
                        flight = before["flight"]
                        put(machine, POOL + 8, struct.pack("<i", before["age"]))
                        put(
                            machine,
                            POOL + 12,
                            struct.pack("<I", int(flight["submerged"])),
                        )
                        put(
                            machine,
                            POOL + 136,
                            struct.pack("<2i", flight["speed"], flight["floor"]),
                        )
                        other = row["other_index"]
                        contact, part = COLLISIONS + other * 48, PARTS + other * 88
                        put(machine, contact, struct.pack("<I", part))
                        put(
                            machine, contact + 26, struct.pack("<H", row["other_flags"])
                        )
                        put(machine, contact + 36, struct.pack("<I", ACTOR_B))
                        put(
                            machine,
                            part + 24,
                            struct.pack("<3i", *row["other_position"]),
                        )
                        put(
                            machine,
                            COLLISIONS + 48 + 16,
                            struct.pack("<I", int(bool(row["other_flags"]))),
                        )
                        put(
                            machine,
                            COLLISIONS + 48 + 40,
                            struct.pack("<Q", 1 << other if row["other_flags"] else 0),
                        )
                        if explosive_state(machine, "SleepingBomb", True) != before:
                            raise ValueError(
                                f"sleeping-bomb record {number} changed pre-control state"
                            )
                    machine.events.clear()
                    machine.indices.clear()
                    machine.checked_call(
                        LAUNCH if launching else CONTROL,
                        *((ACTOR, POSITION) if launching else (POOL,)),
                    )
                    actual = explosive_state(machine, "SleepingBomb", True)
                    if actual != row["launch" if launching else "after"]:
                        raise ValueError(
                            f"saved JP sleeping-bomb state {number} differs: {actual=}"
                        )
                    if not launching:
                        cues = recorded_cues(machine.events)
                        cues.extend(
                            ["gas", list(struct.unpack("<3i", event[1][:12])), event[2]]
                            for event in machine.events
                            if event[0] == "gas"
                        )
                        alive = ("remove", POOL) not in machine.events
                        flags = read(machine, COLLISIONS + 48 + 26, "<H")[0]
                        size = list(read(machine, COLLISIONS + 48 + 28, "<3h"))
                        if (
                            cues != row["cues"]
                            or alive != row["alive"]
                            or flags != row["flags"]
                            or size != row["size"]
                        ):
                            raise ValueError(
                                f"saved JP sleeping-bomb update {number} differs: {cues=}, {alive=}, {flags=}, {size=}"
                            )
                    current = {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    }
                    if snapshots is None:
                        snapshots, calls = current, list(machine.events)
                    elif snapshots != current or machine.events != calls:
                        raise ValueError(
                            f"sleeping-bomb record {number} changes complete owned state or callback order"
                        )
                    if get(machine, MAP, len(map_bytes)) != map_bytes:
                        raise ValueError(
                            "sleeping-bomb replay modified the terrain resource"
                        )
            count += 1
    if not count:
        raise ValueError("sleeping-bomb replay received no records")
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
        raise ValueError("run exact GAME.EXE build before sleeping-bomb checks")
    codes = (
        (
            LAUNCH,
            CODE,
            compile_fixture(ROOT / "src/game.exe/sleeping_bomb_launch.c", CODE),
        ),
        (
            CONTROL,
            CODE + 0x1000,
            compile_fixture(
                ROOT / "nonmatching/game.exe/sleeping_bomb_control.c", CODE + 0x1000
            ),
        ),
    )
    machines = [
        SleepingBombMachine(original),
        SleepingBombMachine(rebuilt),
        SleepingBombMachine(original, codes),
    ]
    math = GrappleMath(original)
    (launches, controls), traps = checks(machines, math)
    print(
        f"Sleeping bombs: {launches} launch cases ({traps} SDK traps), {controls} control cases and {lifecycle(machines, math)} lifecycle steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP sleeping-bomb records: {replay(machines, math, args.private, args.volume)} pass launch/update, gas cues and complete owned state",
            flush=True,
        )


if __name__ == "__main__":
    main()
