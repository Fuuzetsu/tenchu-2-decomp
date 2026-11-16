#!/usr/bin/env python3
"""Compare retail/rebuilt physics and independent C with existing JP oracles.

The independent machine runs the physics draft with matching C terrain height,
probe and collision iteration. RNG, direction and velocity execute normally.
World transforms, defeat statistics/audio and knockback motion selection are
supplied boundaries. Private terrain replay uses the user's MCD resources;
private body replay uses the prior oracle's flat cell and ordered contacts.
This does not establish ordinary play or byte matching of the physics draft.
"""

import argparse
import hashlib
import itertools
import json
import struct
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_actions import (
    CURRENT,
    MOTION_GLOBAL,
    PLAYER,
    POSITION_GLOBAL,
    ROTATION_GLOBAL,
    VELOCITY_GLOBAL,
    WORLD_POINT,
)
from check_actor_setup import COLLISION_COUNT, COLLISIONS, read, write
from check_geometry import ROOT, Machine, short, signed
from check_graphics import get, put
from disc import File, name_hash, volume_files

PHYSICS, DRAFT = 0x8001D1D8, 0x80190000
TERRAIN, TERRAIN_SCRATCH, MAP = 0x8008E804, 0x800C3008, 0x80100000
CONTACTS, CONTACT_CURSOR, CONTACT_DISTANCE = 0x8002EDC4, 0x8008EAE0, 0x8008EAF0
EFFECT, DEFEAT_STATS, VOICE = 0x8005E1B8, 0x8002D4F8, 0x8001EC68
MUSIC, MUSIC_START, CHANGE = 0x80016B9C, 0x80016C68, 0x8001F304
CAMERA, MAP_STREAMING, SEED = 0x8008EBC8, 0x8008EB66, 0x800D05E0
ACTOR, POSITION, ROTATION = 0x801B0000, 0x801B1000, 0x801B1020
MODEL, CLIP, POINT = 0x801B2000, 0x801B5000, 0x801B6000
GP_EXTERNS = (
    "CurrentActor",
    "CurrentActorPosition",
    "CurrentActorMotion",
    "CurrentActorRotation",
    "CurrentActorVelocity",
    "CurrentWaterDepth",
    "CurrentWaterSurface",
    "CurrentWaterBottom",
)
SOURCE_HELPERS = {
    0x8002D960: ("terrain_height", 0x801A0000),
    0x8002DED0: ("terrain_probe", 0x801A1000),
    CONTACTS: ("collision_iterator", 0x801A2000),
}


class PhysicsMachine(Machine):
    def __init__(self, image, entry, source=False):
        super().__init__(image)
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.entry = entry
        self.source = source
        self.row = {}
        self.events = []
        self.voices = []
        self.observed = {}
        for address in (
            WORLD_POINT,
            EFFECT,
            CONTACTS,
            DEFEAT_STATS,
            VOICE,
            MUSIC,
            MUSIC_START,
            CHANGE,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )
        if source:
            for address in SOURCE_HELPERS:
                if address != CONTACTS:
                    self.cpu.hook_add(
                        unicorn.UC_HOOK_CODE,
                        self.source_helper,
                        begin=address,
                        end=address,
                    )

    def source_helper(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, SOURCE_HELPERS[address][1])

    def boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        self.events.append(
            (address, args if address not in (EFFECT, MUSIC_START) else args[:1])
        )
        result = 0
        if address == WORLD_POINT:
            self.observed["roots"] += 1
            if "root_offset" in self.row:
                point = [
                    signed(a + b)
                    for a, b in zip(
                        read(self, POSITION, "<3i"), self.row["root_offset"]
                    )
                ]
                write(self, POINT, "<3i", *point)
                result = POINT
            else:
                result = POSITION
        elif address == EFFECT:
            self.observed["effects"] += 1
            result = self.row.get("effect", 0)
        elif address == CONTACTS:
            if "slots" in self.row:
                if self.source:
                    self.source_helper(cpu, address, size, data)
                return
            result = -1
        elif address == DEFEAT_STATS:
            # The existing oracle names the defeat-recording call "death".
            self.observed["death"] = True
        elif address in (VOICE, MUSIC, MUSIC_START):
            self.observed["sounds"] += 1
            if address == VOICE:
                self.voices.append(args[1])
        else:
            action = args[0] & 65535
            if action not in (0xA21, 0xA22) or args[1] != 0:
                raise ValueError(f"unexpected knockback request: {args}")
            write(self, ACTOR + 0x78, "<3h", action, -2, 0)
            write(self, ACTOR + 0x84, "<I", CLIP + (0x20 if action == 0xA21 else 0x40))
            write(self, ACTOR + 5, "<B", 10)
            write(
                self, ACTOR + 0x80, "<I", read(self, ACTOR + 0x80, "<I")[0] | 0x80000000
            )
            result = action
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def owner_address(index):
    return ACTOR if index == 0 else 0x80170000 + index * 0x200


def initialize(machine, row):
    machine.row = row
    machine.events.clear()
    machine.voices.clear()
    machine.observed = dict(roots=0, effects=0, death=False, sounds=0)
    for address, size in (
        (ACTOR, 360),
        (POSITION, 16),
        (ROTATION, 8),
        (MODEL, 0x200),
        (CLIP, 0x60),
        (POINT, 16),
        (TERRAIN_SCRATCH, 16),
        (COLLISIONS, 64 * 48),
        (TERRAIN, 28),
        (CURRENT, 0x30),
        (CONTACT_CURSOR, 2),
        (CONTACT_DISTANCE, 8),
    ):
        put(machine, address, bytes(size))
    put(machine, ACTOR - 8, b"\x69" * 8)
    put(machine, ACTOR + 360, b"\x96" * 8)
    for address, value in (
        (CURRENT, ACTOR),
        (POSITION_GLOBAL, POSITION),
        (MOTION_GLOBAL, ACTOR + 0x78),
        (ROTATION_GLOBAL, ROTATION),
        (VELOCITY_GLOBAL, ACTOR + 0x34),
        (TERRAIN, MAP),
        (SEED, row.get("seed", 0)),
    ):
        write(machine, address, "<I", value)
    player = (
        (ACTOR if row["is_player"] else 0)
        if "is_player" in row
        else (owner_address(row["player"]) if row["player"] >= 0 else 0)
    )
    write(machine, PLAYER, "<I", player)
    write(machine, CAMERA, "<i", 0)
    # Preserve the saved oracle's key for the subsequently identified global.
    write(machine, MAP_STREAMING, "<h", row.get("death_mode", 0))
    write(machine, ACTOR, "<I", row["flags"])
    write(machine, ACTOR + 4, "<2B", row.get("kind", 0), row["state"])
    write(machine, ACTOR + 8, "<h", row["health"])
    write(machine, ACTOR + 0xC, "<2h", row["width"], row["height"])
    write(machine, ACTOR + 0x14, "<h", row["turn"])
    write(machine, ACTOR + 0x1C, "<4i", *row.get("previous", row["position"]), 0)
    write(machine, ACTOR + 0x2C, "<2I", POSITION, ROTATION)
    write(machine, ACTOR + 0x34, "<4h", *row["velocity"], 0)
    write(machine, ACTOR + 0x60, "<I", MODEL)
    write(machine, ACTOR + 0x78, "<3h", row["action"], row.get("frame", 0), 0)
    write(machine, ACTOR + 0x80, "<2I", 0xFFFFFFFF, CLIP)
    write(machine, ACTOR + 0x10C, "<ii4H", *row.get("probe", [0] * 6))
    write(machine, POSITION, "<4i", *row["position"], 0)
    write(machine, ROTATION, "<4h", 0, row["yaw"], 0, 0)
    write(machine, CLIP, "<6h", 61, 30, 16, 4, row["forward"], row["side"])
    write(machine, CLIP + 0x20, "<6h", 51, 18, 16, 2, -130, 0)
    write(machine, CLIP + 0x40, "<6h", 52, 18, 16, 2, 132, 0)
    write(machine, TERRAIN_SCRATCH, "<ii4H", *row.get("scratch", [0] * 6))
    write(machine, TERRAIN + 4, "<I", int(row.get("avoid", False)))
    write(machine, TERRAIN + 20, "<I", int(row.get("ignore", False)))
    slots = row.get("slots", [])
    write(machine, COLLISION_COUNT, "<h", len(slots))
    for index, slot in enumerate(slots):
        address = COLLISIONS + index * 48
        part = MODEL + 0x5C if slot["model"] == 0 else 0x80160000 + index * 0x80
        write(machine, address, "<I3i", part, *slot["position"])
        write(machine, address + 0x1A, "<H3h", slot["flags"], *slot["size"])
        if slot["owner"] is not None:
            write(machine, address + 0x24, "<I", owner_address(slot["owner"]))
    if slots:
        write(machine, COLLISIONS + 0x10, "<I", len(slots) - 1)
        write(machine, COLLISIONS + 0x28, "<Q", (1 << len(slots)) - 2)
    for other in row.get("others", []):
        if other["id"] != 0:
            address = owner_address(other["id"])
            put(machine, address, bytes(0x200))
            write(machine, address + 0x2C, "<I", address + 0x180)
            write(machine, address + 0x180, "<3i", *other["position"])
            write(machine, address + 0x78, "<h", other["action"])


def state(machine):
    return dict(
        position=list(read(machine, POSITION, "<3i")),
        velocity=list(read(machine, ACTOR + 0x34, "<3h")),
        yaw=read(machine, ROTATION + 2, "<h")[0],
        flags=read(machine, ACTOR, "<I")[0],
        health=read(machine, ACTOR + 8, "<h")[0],
    )


def terrain_state(machine, ids):
    return dict(
        **state(machine),
        previous=list(read(machine, ACTOR + 0x1C, "<3i")),
        last_vy=read(machine, ACTOR + 0x16, "<h")[0],
        probe=list(read(machine, ACTOR + 0x10C, "<ii4H")),
        scratch=list(read(machine, TERRAIN_SCRATCH, "<ii4H")),
        motion_mask=read(machine, ACTOR + 0x80, "<I")[0],
        water=[read(machine, CURRENT + offset, "<i")[0] for offset in (28, 8, 4)],
        current=ids[read(machine, TERRAIN + 12, "<I")[0]],
        last=ids[read(machine, TERRAIN + 8, "<I")[0]],
        material=read(machine, TERRAIN + 16, "<H")[0],
        index=read(machine, TERRAIN + 24, "<H")[0],
        **machine.observed,
    )


def body_state(machine):
    return dict(
        **state(machine),
        hit=read(machine, ACTOR + 6, "<B")[0],
        floor=read(machine, ACTOR + 0x10C, "<i")[0],
        clearance=read(machine, ACTOR + 0x110, "<i")[0],
        action=read(machine, ACTOR + 0x78, "<h")[0],
        frame=read(machine, ACTOR + 0x7A, "<h")[0],
        state=read(machine, ACTOR + 5, "<B")[0],
        seed=read(machine, SEED, "<I")[0],
        voices=machine.voices[:],
    )


def run(machines, row, ids=None):
    results, snapshots = [], []
    for machine in machines:
        initialize(machine, row)
        machine.call(machine.entry)
        results.append(
            body_state(machine) if ids is None else terrain_state(machine, ids)
        )
        snapshots.append(
            (
                tuple(
                    get(machine, address, size)
                    for address, size in (
                        (ACTOR - 8, 376),
                        (POSITION, 16),
                        (ROTATION, 8),
                        (MODEL, 0x200),
                        (CLIP, 0x60),
                        (POINT, 16),
                        (TERRAIN_SCRATCH, 16),
                        (COLLISIONS, 64 * 48),
                        (TERRAIN, 28),
                        (CURRENT, 0x30),
                        (CONTACT_CURSOR, 2),
                        (CONTACT_DISTANCE, 8),
                        (CAMERA, 4),
                        (SEED, 4),
                    )
                ),
                machine.events[:],
            )
        )
    for index in range(1, len(machines)):
        if results[0] != results[index] or snapshots[0] != snapshots[index]:
            differences = {
                key: (results[0][key], results[index][key])
                for key in results[0]
                if results[0][key] != results[index][key]
            }
            raise ValueError(
                f"physics machine {index} differs: {differences}; input: {row}"
            )
    return results[0]


def flat_map(machines, levels=((0, 0),)):
    for machine in machines:
        write(machine, MAP, "<I6h", 0xA0000000, -10000, -10000, 1, 1, 20000, 1)
        write(
            machine,
            MAP + 16,
            "<2h4HI",
            min(y for y, _ in levels),
            max(y for y, _ in levels),
            len(levels),
            0,
            0,
            0,
            MAP + 32,
        )
        for index, (y, material) in enumerate(levels):
            write(
                machine,
                MAP + 32 + index * 16,
                "<6h2H",
                y,
                0,
                -10000,
                -10000,
                10000,
                10000,
                material,
                65535,
            )
    return {0: None} | {
        MAP + 32 + index * 16: [0, index] for index in range(len(levels))
    }


def case(**changes):
    row = dict(
        position=[0, 0, 0],
        velocity=[0, 0, 0],
        width=450,
        height=1800,
        yaw=0,
        turn=32,
        health=30,
        state=0,
        action=0,
        frame=0,
        flags=0,
        forward=0,
        side=0,
        seed=1,
        slots=[],
        others=[],
        player=-1,
    )
    row.update(changes)
    return row


def contact_row(contacts, **changes):
    row = case(**changes)
    row["slots"] = [
        dict(
            model=0,
            position=row["position"],
            size=[450, 1800, 450],
            flags=0x2000,
            owner=0,
        )
    ]
    for index, contact in enumerate(contacts, 1):
        row["slots"].append(
            dict(
                model=index,
                position=contact.get("position", [0, 0, 0]),
                size=contact.get("size", [1000, 1000, 1000]),
                flags=contact["flags"],
                owner=index if contact["flags"] & 0x2000 else None,
            )
        )
        if contact["flags"] & 0x2000:
            row["others"].append(
                dict(
                    id=index,
                    position=contact.get("other_position", [0, 0, 0]),
                    action=contact.get("action", 0),
                )
            )
    return row


def check_edges(machines):
    count = 0
    flat_map(machines)
    for flags, hit in (
        ([0x4000, 0x5000], 1),
        ([0x5000, 0x4000], 2),
        ([0x4000, 0x4000, 0x5000], 2),
        ([0x200], 255),
    ):
        for health in (-1, 0, 30):
            row = contact_row([dict(flags=f) for f in flags], health=health)
            result = run(machines, row)
            if result["hit"] != (255 if health < 0 else hit):
                raise ValueError("weapon precedence or negative-health gate differs")
            count += 1
    landing = dict(flags=0, position=[0, 500, 0])
    side = dict(flags=0, position=[1000, 0, 1000], size=[10, 10, 10])
    for contacts, expected in (
        ([side], [0, 0, 0]),
        ([landing, side], [-56, -300, -56]),
        ([landing, side | dict(flags=0x200)], [0, -300, 0]),
    ):
        result = run(machines, contact_row(contacts))
        if result["position"] != expected:
            raise ValueError("landing-before-prop-push order differs")
        count += 1
    for owner_x, expected in ((-1, [-2, 0, 0]), (1000, [-1, 0, 1])):
        row = contact_row(
            [
                dict(
                    flags=0x2000,
                    position=[0, 0, -100],
                    other_position=[owner_x, 0, -1000],
                    action=0xA21,
                ),
                side,
            ],
            width=8,
            turn=0,
        )
        result = run(machines, row)
        if result["position"] != expected or result["health"] != 25:
            raise ValueError("knockback angle no longer controls the later prop push")
        count += 1
    # Use actual direction/RNG/clip-velocity instructions at signed scalar edges.
    for width, turn, health, yaw in itertools.product(
        (-32768, -451, -7, 0, 7, 451, 32767),
        (-32768, -1, 0, 32767),
        (0, 3, 5, 32767),
        (0, 2048),
    ):
        run(
            machines,
            contact_row(
                [
                    landing,
                    dict(flags=0x2000, position=[-500, 0, 500], action=0xA21),
                    side,
                ],
                width=width,
                turn=turn,
                health=health,
                yaw=yaw,
            ),
        )
        count += 1
    for kind in (0, 0x70, 0x71, 0x74, 0x75, 0x76, 0xE5, 0xE6):
        run(machines, case(kind=kind, state=9, action=0x900))
        calls = [args[0] for address, args in machines[0].events if address == CONTACTS]
        expected_part = MODEL + (0xB4 if kind in (0x71, 0x75, 0xE5) else 0x5C)
        if calls != [0, expected_part]:
            raise ValueError("actor kind selected a different collision body")
        count += 1
    for bottom in (None, 49, 50, 51, 100, 101, 3276, 3277, 6553, 6554):
        ids = flat_map(
            machines, ((0, 0x200),) + (() if bottom is None else ((bottom, 0),))
        )
        result = run(machines, case(is_player=True), ids)
        depth = 0 if bottom is None else short(bottom * 10)
        expected = 0 if depth <= 500 else 1 if depth <= 1000 else 2
        if result["water"] != [expected, 0, (bottom or 0) * 10]:
            raise ValueError("water-depth narrowing or missing-bottom fallback differs")
        count += 1
    for height, vy, player, mode in itertools.product(
        (24999, 25000, 25999, 26000),
        (379, 380, 400),
        (False, True),
        (0, 1),
    ):
        ids = flat_map(machines)
        row = case(
            position=[0, 1800 - vy - height, 0],
            velocity=[0, vy, 0],
            state=7,
            action=0x702,
            is_player=player,
            death_mode=mode,
        )
        result = run(machines, row, ids)
        death = 25000 <= height < 26000 and vy >= 380
        if result["death"] != death or result["health"] != (0 if death else 30):
            raise ValueError("fatal-fall height/velocity threshold differs")
        if read(machines[0], CAMERA, "<i")[0] != (19 if death and player else 0):
            raise ValueError("fatal-fall player camera differs")
        count += 1
    for player, mode, health, effect in itertools.product(
        (False, True),
        (0, 1),
        (-1, 0, 30),
        (0, 19),
    ):
        ids = flat_map(machines, ((0, 0x400),))
        result = run(
            machines,
            case(is_player=player, death_mode=mode, health=health, effect=effect),
            ids,
        )
        death = health != 0 and effect == 19
        if (
            result["death"] != death
            or result["sounds"] != (2 if player and mode == 0 else 1) * death
        ):
            raise ValueError("hazard death or player/NPC audio selection differs")
        count += 1
    return count


def load_map(machines, files, map_id):
    source = files[
        (name_hash(r"o:\cdimage\game\stage\map" + str(map_id)), name_hash("map.mcd"))
    ]
    if source.size > DRAFT - MAP:
        raise ValueError("terrain map overlaps the draft reservation")
    data = bytearray(source.read(0, source.size))
    ids = {0: None}
    for cell in range(struct.unpack_from("<H", data, 14)[0]):
        count = struct.unpack_from("<H", data, 20 + cell * 16)[0]
        offset = struct.unpack_from("<I", data, 28 + cell * 16)[0]
        if offset + count * 16 > len(data):
            raise ValueError("MCD node span exceeds resource")
        struct.pack_into("<I", data, 28 + cell * 16, MAP + offset if offset else 0)
        for index in range(count):
            ids[MAP + offset + index * 16] = [cell, index]
    for machine in machines:
        put(machine, MAP, bytes(data))
    return ids


def replay_terrain(machines, directory, volume):
    files = volume_files(File(volume))
    map_id, ids, count = None, None, 0
    with (directory / "jp-physics-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
            actual = run(machines, row, ids)
            if actual != row["expected"]:
                raise ValueError(
                    f"saved terrain case {count} differs: {actual} != {row['expected']}"
                )
            count += 1
    return count


def replay_bodies(machines, directory):
    flat_map(machines)
    count = 0
    with (directory / "jp-body-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            actual = run(machines, row)
            if actual != row["expected"]:
                raise ValueError(
                    f"saved body case {count} differs: {actual} != {row['expected']}"
                )
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before physics checks")
    draft = compile_fixture(
        ROOT / "nonmatching/game.exe/actor_physics.c", DRAFT, GP_EXTERNS
    )
    machines = [
        PhysicsMachine(original, PHYSICS),
        PhysicsMachine(rebuilt, PHYSICS),
        PhysicsMachine(rebuilt, DRAFT, source=True),
    ]
    put(machines[2], DRAFT, draft)
    units = {
        unit["source"]: unit
        for unit in json.loads((ROOT / "config/units.json").read_text())["game.exe"]
    }
    for name, address in SOURCE_HELPERS.values():
        path = f"src/game.exe/{name}.c"
        code = compile_fixture(ROOT / path, address, units[path].get("gp_externs", ()))
        if len(code) > 0x1000:
            raise ValueError(f"physics helper {name} exceeds its RAM reservation")
        put(machines[2], address, code)
    print(
        f"Actor physics: {check_edges(machines)} arithmetic, ordered-contact, body-selection, water and death edges pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        if args.volume:
            print(
                f"Existing JP physics oracle: {replay_terrain(machines, args.private, args.volume)} terrain updates pass retail/rebuilt/independent C",
                flush=True,
            )
        print(
            f"Existing JP body oracle: {replay_bodies(machines, args.private)} contact responses pass retail/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
