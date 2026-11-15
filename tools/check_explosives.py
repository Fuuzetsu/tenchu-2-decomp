#!/usr/bin/env python3
"""Check grenade construction/control and replay existing JP grenade/mine records.

Real item/collision ownership, contact iteration, alert, RNG and SDK math run.
Owned motion/terrain replies and world/effect/drawing/audio are explicit boundaries;
private replay executes actual terrain/motion. This is not ordinary-play evidence.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_idle import next_random
from check_actor_physics import MAP, TERRAIN as TERRAIN_STATE, load_map
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_actor_thinking import SEED
from check_blade_control import PARTS
from check_caltrops import VIEW
from check_effect_pool import patch, run, verify, word
from check_geometry import ROOT, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_mine import (
    PLACE as MINE,
    CONTROL as MINE_CONTROL,
    ExpectedMine,
    MineMachine,
    prepare as mine_state,
)
from check_item_motion import CURRENT, MOTION, NODE, SCALED
from check_item_pool import ACTOR, IDENTITY, POOL, POSITION, TERRAIN, WORLD_RESULT
from check_map_models import owned
from check_map_object_contacts import ALERT_DURATIONS, ALERT_TIMER, DIFFICULTY, NOTICE
from check_pickup_control import ACTOR_B
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL, FUSE = 0x80055A8C, 0x80055D90, 0x80041F58
SMOKE_LAUNCH, SMOKE_CONTROL = 0x80057444, 0x80057870
CODE, ROOT_POSITION = 0x801A0000, 0x80155008


class ExplosiveMachine(MineMachine):
    def __init__(self, image, codes=()):
        super().__init__(image)
        for entry, target, code in codes:
            self.routes[entry] = target
            self.canonical[target] = entry
            put(self, target, code)
        for entry in (LAUNCH, CONTROL, MOTION, FUSE, *self.routes.values()):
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
        if entry == FUSE:
            position = cpu.reg_read(mips.UC_MIPS_REG_A0)
            event = ("fuse", get(self, position, 16))
            index = self.indices["fuse"]
            self.events.append(event)
            self.indices["fuse"] += 1
            for target, contents in self.mutations.get(
                ("fuse", index), self.mutations.get("fuse", ())
            ):
                put(self, target, contents)
            # Reproduce the existing oracle's bounded fuse effect and four RNG draws.
            seed = read(self, SEED, "<I")[0]
            for _ in range(4):
                seed, _ = next_random(seed)
            put(self, SEED, struct.pack("<I", seed))
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
            return
        return super().boundary(cpu, SCALED if entry == MOTION else address, size, data)


class ExpectedGrenade(ExpectedMine):
    def random(self):
        self.emit("random", self.read(SEED, "<I"))
        seed, value = next_random(self.read(SEED, "<I"))
        word(self.state, SEED, seed)
        return value

    def terrain(self, slot, offset, mode=2):
        xyz = list(struct.unpack("<3i", peek(self.state, slot + 40, 12)))
        xyz[1] = signed(xyz[1] + offset)
        word(self.state, CURRENT, NODE)
        half(self.state, NODE + 12, self.material)
        self.emit("terrain", *xyz, mode)
        return self.height

    def launch(
        self,
        direction=POSITION,
        *,
        item=6,
        handler=3,
        gravity=16,
        flags=0x5006,
        reset_ticks=False,
    ):
        slot = self.allocate()
        half(self.state, slot, item)
        half(self.state, slot + 2, handler)
        self.register(slot)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        action = self.read(ACTOR + 120, "<H")
        special = action in (0x310, 0x311)
        if special:
            x, z = (
                signed(self.read(VIEW + i * 4 + 12) - self.read(VIEW + i * 4))
                for i in (0, 2)
            )
        index = self.indices["world"]
        self.emit(
            "world",
            self.read(ACTOR + 96, "<I") + 92 + (5 if action == 0x310 else 11) * 88,
            0,
        )
        patch(
            self.state,
            WORLD_RESULT,
            struct.pack(
                "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
            ),
        )
        if special:
            sign = -1 if action == 0x310 else 1
            x = signed(x + sign * (z >> 2))
            z = signed(z - sign * (x >> 2))
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        if special:
            for axis in (0, 2):
                at = slot + 40 + axis * 4
                root = self.read(ACTOR + 44, "<I")
                word(
                    self.state,
                    at,
                    self.read(at)
                    + signed(
                        self.read(WORLD_RESULT + axis * 4) - self.read(root + axis * 4)
                    ),
                )
            velocity = self.normal((x, 0, z))
        else:
            velocity = self.normal(
                struct.unpack("<3i", peek(self.state, direction, 12))
            )
        patch(self.state, slot + 104, struct.pack("<3i", *velocity))
        word(self.state, slot + 136, 150 if special else 300)
        if self.terrain(slot, 0, 1) == -2147483648:
            patch(
                self.state, slot + 40, peek(self.state, self.read(ACTOR + 44, "<I"), 16)
            )
        speed = self.read(slot + 136)
        for axis in range(3):
            at = slot + 104 + axis * 4
            word(self.state, at, signed(self.read(at) * speed) >> 12)
        word(self.state, slot + 128, ACTOR)
        if reset_ticks:
            word(self.state, slot + 8, 0)
        word(self.state, slot + 116, gravity)
        half(self.state, slot + 102, -1)
        collision = COLLISIONS + self.collision(slot + 16, 1) * 48
        patch(self.state, collision + 28, struct.pack("<3h", 400, 400, 400))
        word(self.state, collision + 36, ACTOR)
        half(self.state, collision + 26, flags)
        return slot + 8

    def explode(self):
        word(self.state, POOL + 8, 256)
        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
        half(self.state, own + 26, self.read(own + 26, "<H") | 0x100)
        self.emit("explosion", peek(self.state, POOL + 40, 16), 1)
        self.emit("alert", 2, POOL + 40, peek(self.state, POOL + 40, 16))
        half(
            self.state,
            ALERT_TIMER,
            (
                self.read(ALERT_DURATIONS + (self.read(DIFFICULTY, "<h") - 1) * 2, "<h")
                * 3
            )
            >> 2,
        )
        patch(self.state, NOTICE, peek(self.state, POOL + 40, 12))
        word(self.state, NOTICE + 12, 1)

    def control(self, result):
        self.emit("motion", peek(self.state, POOL + 8, 140))
        if result < 0:
            self.collision(POOL + 16, 0)
            self.remove(POOL)
            return
        ticks = self.read(POOL + 8)
        if ticks >= 256:
            size = signed((ticks - 255) * 512)
            for axis in range(3):
                own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                half(self.state, own + 28 + 2 * axis, size)
            word(self.state, POOL + 8, self.read(POOL + 8) + 1)
            if self.read(POOL + 8) >= 260:
                self.collision(POOL + 16, 0)
                self.remove(POOL)
            return
        word(self.state, POOL + 8, ticks + 1)
        if not ticks & 3:
            self.emit("fuse", peek(self.state, POOL + 40, 16))
            for _ in range(4):
                seed, _ = next_random(self.read(SEED, "<I"))
                word(self.state, SEED, seed)
        if result:
            if self.read(POOL + 136) and not self.read(POOL + 12) & 1:
                word(self.state, POOL + 136, self.read(POOL + 136) >> 1)
                word(self.state, POOL + 116, 16)
                for axis in range(3):
                    at = POOL + 104 + 4 * axis
                    word(
                        self.state, at, (self.read(at) >> 1) * (-1 if axis == 1 else 1)
                    )
            else:
                own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                word(self.state, own + 36, 0)
                if not self.read(POOL + 12) & 1 and self.random() & 3:
                    self.explode()
                else:
                    half(self.state, POOL + 2, 24)
                    word(self.state, POOL + 8, 0)
                    own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                    half(self.state, own + 26, self.read(own + 26, "<H") & ~0x4000)
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))
        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
        if self.read(own + 16):
            self.query(True)
            while (index := self.query()) >= 0:
                flags = self.read(COLLISIONS + index * 48 + 26, "<H")
                if flags & 0x2100:
                    self.explode()
                elif not flags & 0x200:
                    word(self.state, POOL + 136, 0)


def prepare(
    machines,
    math,
    *,
    launch=False,
    action=0x603,
    direction=(1200, -2400, 3600),
    view=(2000, -3000),
    seed=0,
    speed=300,
    wet=False,
    result=0,
    **settings,
):
    prior = mine_state((), math, place=launch, **settings)
    state = prior.state
    state.update(owned((), ((VIEW - 8, 48), (ROOT_POSITION - 8, 32))))
    expected = ExpectedGrenade(state, math, settings.get("changes"))
    expected.height, expected.material = prior.height, prior.material
    half(state, ACTOR + 120, action)
    word(state, ACTOR + 44, ROOT_POSITION)
    patch(state, ROOT_POSITION, struct.pack("<4i", -123, 456, -789, 1357))
    patch(state, POSITION, struct.pack("<4i", *direction, -8642))
    patch(
        state,
        VIEW,
        struct.pack(
            "<6i", 100, -200, 300, signed(view[0] + 100), -400, signed(view[1] + 300)
        ),
    )
    word(state, SEED, seed)
    if not launch:
        half(state, POOL, 6)
        half(state, POOL + 2, 3)
        word(state, POOL + 136, speed)
        word(state, POOL + 12, int(wet))
        half(state, COLLISIONS + 48 + 26, 0x5006)
        word(state, COLLISIONS + 48 + 36, ACTOR)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.attachments, machine.mutations = (
            expected.attachments,
            settings.get("changes") or {},
        )
        machine.real_motion, machine.motion_result = False, result
        machine.indices.clear()
        machine.normal_address = None
    return expected


def step(
    machines,
    expected,
    entry,
    result=0,
    *,
    launch_entry=LAUNCH,
    launch_args=(ACTOR, POSITION),
):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
        machine.normal_address = None
        machine.height, machine.material = expected.height, expected.material
        machine.motion_result = result
    args = launch_args if entry == launch_entry else (POOL,)
    try:
        value = expected.launch() if entry == launch_entry else None
        if entry != launch_entry:
            expected.control(result)
    except unicorn.UcError as fault:
        if fault.errno != unicorn.UC_ERR_EXCEPTION:
            raise
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(entry, *args)
            except unicorn.UcError as actual:
                if (
                    actual.errno != fault.errno
                    or machine.normal_address != expected.math.normal_address
                ):
                    raise ValueError(
                        "grenade normalization changed its SDK trap"
                    ) from actual
            else:
                raise ValueError("grenade normalization stopped trapping")
            if machine.events != expected.events:
                raise ValueError("grenade trap changed call order")
        verify(machines, expected.state)
        return True
    run(machines, expected.state, entry, args, value, expected.events)
    return False


def checks(machines, math):
    counts, traps = [0, 0], 0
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
        counts[0] += 1
    for ticks, result, speed, wet, seed in itertools.product(
        (-2147483648, -1, 0, 1, 3, 4, 254, 255, 256, 259, 260, 2147483647),
        (-1, 0, 1),
        (0, 1, -1, 300),
        (False, True),
        (0, 1),
    ):
        expected = prepare(
            machines, math, ticks=ticks, result=result, speed=speed, wet=wet, seed=seed
        )
        step(machines, expected, CONTROL, result)
        counts[1] += 1
    for flags in (
        0,
        0x40,
        0x100,
        0x140,
        0x200,
        0x1000,
        0x1200,
        0x2000,
        0x4000,
        0x5006,
        0xFFFF,
    ):
        expected = prepare(
            machines,
            math,
            contacts=((0, flags, ACTOR), (2, 0x2000, ACTOR_B), (3, 0x100, ACTOR_B)),
        )
        step(machines, expected, CONTROL)
        counts[1] += 1
    for entry, key, changes in (
        (LAUNCH, "world", [(ACTOR + 120, struct.pack("<h", 0x310))]),
        (LAUNCH, "normal", [(POOL + 104, struct.pack("<3i", -11, -13, -17))]),
        (
            LAUNCH,
            "terrain",
            [
                (ACTOR + 44, struct.pack("<I", WORLD_RESULT)),
                (POOL + 136, struct.pack("<i", 2147483647)),
            ],
        ),
        (CONTROL, "fuse", [(POOL + 136, bytes(4)), (POOL + 12, struct.pack("<I", 1))]),
        (CONTROL, "random", [(POOL + 102, struct.pack("<h", 3))]),
        (CONTROL, "draw", [(POOL + 136, bytes(4))]),
        (
            CONTROL,
            "explosion",
            [(POOL + 8, struct.pack("<i", 0)), (POOL + 102, struct.pack("<h", 3))],
        ),
    ):
        expected = prepare(
            machines,
            math,
            launch=entry == LAUNCH,
            height=-2147483648,
            speed=0,
            ticks=1 if key == "random" else 0,
            changes={key: changes},
            contacts=((0, 0x2000, ACTOR_B),),
        )
        traps += step(machines, expected, entry, 1)
        counts[int(entry == CONTROL)] += 1
    return counts, traps


def lifecycle(machines, math):
    count = 0
    expected = prepare(machines, math, launch=True)
    step(machines, expected, LAUNCH)
    own = COLLISIONS + expected.read(POOL + 102, "<h") * 48
    word(expected.state, own + 16, 1, machines)
    patch(expected.state, own + 40, struct.pack("<Q", 1 << 2), machines)
    half(expected.state, COLLISIONS + 2 * 48 + 26, 0x2000, machines)
    for _ in range(5):
        step(machines, expected, CONTROL)
    count += 6
    for seed in (0, 1):
        expected = prepare(machines, math, seed=seed, speed=4, ticks=1)
        for _ in range(4):
            step(machines, expected, CONTROL, 1)
        count += 4
    return count


def explosive_state(machine, kind, visible):
    def vector(address):
        return dict(zip(("x", "y", "z"), read(machine, address, "<3i"), strict=True))

    result = {
        "owner": 0,
        "transform": {
            "rotation": [
                list(read(machine, POOL + 20 + i * 6, "<3h")) for i in range(3)
            ],
            "translation": vector(POOL + 40),
        },
        "age": read(machine, POOL + 8, "<i")[0],
    }
    if kind == "Mine":
        result["floor"] = read(machine, POOL + 140, "<i")[0]
    else:
        result["flight"] = {
            "position": vector(POOL + 40),
            "velocity": vector(POOL + 104),
            "gravity": read(machine, POOL + 116, "<i")[0],
            "speed": read(machine, POOL + 136, "<i")[0],
            "floor": read(machine, POOL + 140, "<i")[0],
            "submerged": bool(read(machine, POOL + 12, "<I")[0] & 1),
        }
        if kind == "Grenade":
            result["phase"] = {3: "Flying", 24: "Resting", 25: "Falling"}[
                read(machine, POOL + 2, "<h")[0]
            ]
            result["visible"] = visible
    return result


def recorded_cues(events):
    cues = []
    for event in events:
        if event[0] in ("explosion", "fuse"):
            cue = [
                "explode" if event[0] == "explosion" else "fuse",
                list(struct.unpack("<3i", event[1][:12])),
            ]
            if event[0] == "explosion":
                cue.append(event[2])
            cues.append(cue)
        elif event[0] == "sound":
            cues.append(["sound", list(struct.unpack("<3i", event[3][:12])), event[2]])
        elif event[0] == "alert":
            cues.append(["alert", list(struct.unpack("<3i", event[3][:12])), event[1]])
        elif event[0] == "splash":
            cues.append(["splash", list(event[1])])
        elif event[0] == "impact":
            cues.append(["impact", list(event[1]), list(event[2])])
        elif event[0] == "smoke":
            cues.append(["smoke", list(struct.unpack("<3i", event[1][:12])), event[2]])
    return cues


def replay(machines, math, directory, volume, kinds=("Grenade", "Mine")):
    files = volume_files(File(volume))
    map_id, map_bytes, counts = None, None, Counter()
    with (directory / "jp-explosive-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            kind = row["kind"]
            if kind not in kinds:
                continue
            expected = prepare(
                machines,
                math,
                launch=True,
                action=row["action"],
                direction=row["direction"],
                yaw=row["yaw"],
                seed=row["seed"],
                view=(row["direction"][0], row["direction"][2]),
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, COLLISIONS + 48, bytes(48), machines)
            patch(state, ROOT_POSITION, struct.pack("<4i", *row["actor"], 0), machines)
            patch(state, ACTOR + 0x157, bytes([10]), machines)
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
                    raise ValueError("explosive map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            stages = (True, False) if row["launch"] is not None else (True,)
            for launching in stages:
                snapshots, calls = None, None
                for machine in machines:
                    machine.real_motion = True
                    machine.attachments = (tuple(row["origin"]) + (0,),)
                    entry = {
                        "Grenade": (LAUNCH, CONTROL),
                        "Mine": (MINE, MINE_CONTROL),
                        "Smoke": (SMOKE_LAUNCH, SMOKE_CONTROL),
                    }[kind][int(not launching)]
                    if not launching:
                        before = row["before"]
                        put(machine, POOL + 8, struct.pack("<i", before["age"]))
                        if kind != "Mine":
                            flight = before["flight"]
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
                        contact = COLLISIONS + other * 48
                        part = PARTS + other * 88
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
                        if explosive_state(machine, kind, True) != before:
                            raise ValueError(
                                f"explosive record {number} changed construction/pre-control state"
                            )
                    machine.events.clear()
                    machine.indices.clear()
                    machine.checked_call(
                        entry, *((ACTOR, POSITION) if launching else (POOL,))
                    )
                    alive = ("remove", POOL) not in machine.events
                    visible = launching or any(
                        event[0] == "draw" for event in machine.events
                    )
                    actual = (
                        explosive_state(machine, kind, visible)
                        if alive or not launching
                        else None
                    )
                    cues = recorded_cues(machine.events)
                    seed = read(machine, SEED, "<I")[0]
                    if launching:
                        if (
                            actual != row["launch"]
                            or cues != row["launch_cues"]
                            or seed != row["launch_seed"]
                        ):
                            raise ValueError(
                                f"saved JP explosive launch {number} differs: {actual=}, {cues=}, {seed=}"
                            )
                        if (
                            kind == "Mine"
                            and not alive
                            and read(machine, ACTOR + 0x157, "<B")[0] != 11
                        ):
                            raise ValueError(
                                "rejected recorded mine lost its inventory refund"
                            )
                    else:
                        flags = read(machine, COLLISIONS + 48 + 26, "<H")[0]
                        size = list(read(machine, COLLISIONS + 48 + 28, "<3h"))
                        owner = (
                            None
                            if not read(machine, COLLISIONS + 48 + 36, "<I")[0]
                            else 0
                        )
                        if (
                            actual != row["after"]
                            or cues != row["cues"]
                            or seed != row["after_seed"]
                            or alive != row["alive"]
                            or flags != row["flags"]
                            or size != row["size"]
                            or owner != row["owner"]
                        ):
                            raise ValueError(
                                f"saved JP explosive update {number} differs: {actual=}, {cues=}, {seed=}, {alive=}, {flags=}, {size=}, {owner=}"
                            )
                    current = {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    }
                    if snapshots is None:
                        snapshots, calls = current, list(machine.events)
                    elif snapshots != current or machine.events != calls:
                        raise ValueError(
                            f"explosive record {number} changes complete owned state or callback order"
                        )
                    if get(machine, MAP, len(map_bytes)) != map_bytes:
                        raise ValueError(
                            "explosive replay modified the terrain resource"
                        )
            counts[kind] += 1
    if not counts:
        raise ValueError("explosive replay received no selected item records")
    return counts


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
        raise ValueError("run exact GAME.EXE build before explosive checks")
    mine = compile_fixture(ROOT / "src/game.exe/item_mine.c", CODE + 0x2000)
    codes = (
        (LAUNCH, CODE, compile_fixture(ROOT / "src/game.exe/grenade_launch.c", CODE)),
        (
            CONTROL,
            CODE + 0x1000,
            compile_fixture(
                ROOT / "nonmatching/game.exe/grenade_control.c", CODE + 0x1000
            ),
        ),
        (MINE, CODE + 0x2000, mine),
        (MINE_CONTROL, CODE + 0x2200, b""),
    )
    machines = [
        ExplosiveMachine(original),
        ExplosiveMachine(rebuilt),
        ExplosiveMachine(original, codes),
    ]
    math = GrappleMath(original)
    (launches, controls), trapped = checks(machines, math)
    print(
        f"Grenades: {launches} launch cases ({trapped} SDK traps), {controls} control cases and {lifecycle(machines, math)} lifecycle steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP explosive records: {dict(replay(machines, math, args.private, args.volume))} pass launch/update, RNG and complete owned state",
            flush=True,
        )


if __name__ == "__main__":
    main()
