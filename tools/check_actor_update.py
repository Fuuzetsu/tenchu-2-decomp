#!/usr/bin/env python3
"""Check actor update orchestration and replay the existing JP actor-tail oracle.

Physics, input/AI, state control, pose/projection, coordinates and terrain are
supplied boundaries. SDK square root and direction run normally except for
explicit head-angle edge cases. This does not establish ordinary play.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from check_actor_actions import (
    CURRENT,
    MOTION_GLOBAL,
    PLAYER,
    POSITION_GLOBAL,
    ROTATION_GLOBAL,
    STATS_GLOBAL,
    VELOCITY_GLOBAL,
    WORLD_POINT,
)
from check_actor_setup import read, write
from check_geometry import DIRECTION, ROOT, SQRT, Machine, short, signed
from check_graphics import get, put

UPDATE = 0x8001CBB8
PHYSICS = 0x8001D1D8
INPUT = 0x8002FCE4
DISPATCH = 0x8001EE58
COORDINATE = 0x80017FD0
PROJECT = 0x80018030
POSE = 0x8001ACDC
HEIGHT = 0x8002D960
TRACKED = 0x8008E7DC
TRAVEL = 0x8008E7F4
DRAW_COUNT = 0x8008E7D2
DRAW_LIST = 0x800C2EB8
MAP = 0x8008E9C2
AVOID_WATER = 0x8008E808
WATER_BOTTOM = 0x8008EAB4
ACTOR, POSITION, ROTATION, MODEL = 0x801C0000, 0x801C1000, 0x801C1020, 0x801C2000
TARGET, TARGET_POSITION, STATS = 0x801D0000, 0x801D1000, 0x801E1000
FOOT_RESULT = 0x801E2000
CONTEXT = (CURRENT, POSITION_GLOBAL, MOTION_GLOBAL, ROTATION_GLOBAL, VELOCITY_GLOBAL)


class UpdateMachine(Machine):
    def __init__(self, image):
        super().__init__(image)
        self.row = {}
        self.events = []
        self.pose = None
        self.feet = []
        for address in (
            PHYSICS,
            INPUT,
            DISPATCH,
            COORDINATE,
            PROJECT,
            POSE,
            WORLD_POINT,
            HEIGHT,
            DIRECTION,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        result = 0
        if address in (PHYSICS, INPUT, DISPATCH):
            self.events.append((address, read(self, AVOID_WATER, "<h")[0]))
        elif address == COORDINATE:
            self.events.append((address, args[0]))
        elif address == PROJECT:
            self.events.append((address, *args[:2]))
            result = 0 if self.row["visible"] else -1
        elif address == POSE:
            self.events.append((address, *args[:2]))
            self.pose = not bool(args[1])
        elif address == WORLD_POINT:
            part = (args[0] - MODEL - 0x5C) // 0x58
            self.feet.append(part)
            self.events.append((address, part, args[1]))
            points = self.row.get("points")
            if points is None:
                result = POSITION
            else:
                result = FOOT_RESULT
                write(self, result, "<4i", *points[len(self.feet) - 1])
        elif address == HEIGHT:
            self.events.append((address, *(signed(arg) for arg in args)))
            result = -0x80000000 if signed(args[1]) >= 10 else 0
        elif address == DIRECTION:
            self.events.append((address, *(signed(arg) for arg in args[:3])))
            if "direction" not in self.row:
                return
            result = self.row["direction"]
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def case(**changes):
    row = dict(
        action=0x100,
        kind=0x20,
        flags=2,
        health=100,
        player=False,
        visible=True,
        tracked=False,
        target=False,
        target_dead=False,
        target_visible=True,
        position=[0, -2000, 0],
        target_position=[10, -2100, 20],
        yaw=0,
        root_yaw=0,
        torso_yaw=0,
        head=[73, -29, 31],
        velocity=[0, 0, 0],
        travel=0,
        effort=1234,
        material=0,
        water=0,
        map=1,
        incoming_water=0,
        draw_count=0,
    )
    row.update(changes)
    return row


def initialize(machine, row):
    machine.row = row
    machine.events.clear()
    machine.pose = None
    machine.feet.clear()
    put(machine, ACTOR, bytes(360) + b"\x69" * 16)
    put(machine, TARGET, bytes(360))
    put(machine, MODEL, b"\x53" * 0x800)
    put(machine, STATS, b"\x71" * 64)
    put(machine, DRAW_LIST - 4, b"\x45" * 168)
    write(machine, ACTOR, "<I", row["flags"])
    write(machine, ACTOR + 4, "<2B", row["kind"], row["action"] >> 8)
    write(machine, ACTOR + 8, "<h", row["health"])
    write(machine, ACTOR + 0x2C, "<2I", POSITION, ROTATION)
    write(machine, ACTOR + 0x34, "<4h", *row["velocity"], -321)
    write(machine, ACTOR + 0x5C, "<2I", TARGET if row["target"] else 0, MODEL)
    write(machine, ACTOR + 0x78, "<h", row["action"])
    write(machine, ACTOR + 0x114, "<H", row["material"])
    write(machine, POSITION, "<4i", *row["position"], 0)
    write(machine, ROTATION, "<4h", 234, row["yaw"], -234, 345)
    write(machine, TARGET, "<I", 0x100000 if row["target_visible"] else 0)
    write(machine, TARGET + 0x2C, "<I", TARGET_POSITION)
    write(machine, TARGET + 0x7C, "<h", -32768 if row["target_dead"] else 0)
    write(machine, TARGET_POSITION, "<3i", *row["target_position"])
    write(machine, MODEL + 0xAE, "<h", row["root_yaw"])
    write(machine, MODEL + 0x106, "<h", row["torso_yaw"])
    write(machine, MODEL + 0x15C, "<3h", *row["head"])
    for address in CONTEXT:
        write(machine, address, "<I", 0x12345678)
    for address, value in (
        (PLAYER, ACTOR if row["player"] else TARGET),
        (TRACKED, TARGET if row["tracked"] else 0),
        (TRAVEL, row["travel"]),
        (STATS_GLOBAL, STATS),
        (WATER_BOTTOM, row["water"]),
    ):
        write(machine, address, "<I", value & 0xFFFFFFFF)
    write(machine, STATS + 10, "<H", row["effort"])
    for address, value in (
        (DRAW_COUNT, row.get("draw_count", 0)),
        (MAP, row.get("map", 1)),
        (AVOID_WATER, row.get("incoming_water", 0)),
    ):
        write(machine, address, "<h", value)


def run(machines, row):
    snapshots = []
    for machine in machines:
        initialize(machine, row)
        machine.call(UPDATE, ACTOR)
        observation = dict(
            flags=read(machine, ACTOR, "<I")[0],
            head=list(read(machine, MODEL + 0x15C, "<3h")),
            travel=read(machine, TRAVEL, "<i")[0],
            effort=read(machine, STATS + 10, "<H")[0],
            tracked=read(machine, TRACKED, "<I")[0] != 0,
            foot_points=list(read(machine, ACTOR + 0x120, "<8i")),
            pose=machine.pose,
            feet=list(machine.feet),
        )
        snapshots.append(
            (
                observation,
                list(machine.events),
                get(machine, ACTOR, 376),
                get(machine, MODEL, 0x800),
                get(machine, STATS, 64),
                get(machine, DRAW_LIST - 4, 168),
                tuple(read(machine, address, "<I")[0] for address in CONTEXT),
                read(machine, DRAW_COUNT, "<h"),
                read(machine, AVOID_WATER, "<h"),
            )
        )
    if snapshots[0] != snapshots[1]:
        raise ValueError(
            f"original/rebuilt actor update state or call order differs: {row}"
        )
    return snapshots[0][0], snapshots[0][1]


def check_orchestration(machines):
    count = 0
    for (
        suspended,
        player,
        health,
        map_id,
        action,
        material,
        incoming,
    ) in itertools.product(
        (False, True),
        (False, True),
        (0, -1),
        (0, 1, 9, 16, 18),
        (0x600, 0x606),
        (0, 0x200),
        (0, -1),
    ):
        row = case(
            flags=8 if suspended else 0,
            player=player,
            health=health,
            map=map_id,
            action=action,
            material=material,
            incoming_water=incoming,
        )
        observation, events = run(machines, row)
        expected_water = (
            1
            if not player
            and health
            and map_id == 1
            and action != 0x606
            and not material
            else incoming
        )
        if suspended:
            if events or observation["pose"] is not None:
                raise ValueError("suspended actor called a subsystem")
        elif events[:4] != [
            (PHYSICS, expected_water),
            (INPUT, 0),
            (DISPATCH, 0),
            (COORDINATE, MODEL + 4),
        ]:
            raise ValueError("physics/water option/input/control/root order differs")
        for machine in machines:
            expected_context = (ACTOR,) + (
                (0x12345678,) * 4
                if suspended
                else (POSITION, ACTOR + 0x78, ROTATION, ACTOR + 0x34)
            )
            if tuple(read(machine, a, "<I")[0] for a in CONTEXT) != expected_context:
                raise ValueError("actor context or suspended retention differs")
            if read(machine, AVOID_WATER, "<h")[0] != (incoming if suspended else 0):
                raise ValueError(
                    "water option was not retained/cleared at the right boundary"
                )
        count += 1
    return count


def check_visibility_and_feet(machines):
    count = 0
    points = ((11, 987, 33, 444), (-55, -678, -77, -888))
    for visible, state, health, kind, material in itertools.product(
        (False, True),
        range(12),
        (0, -1),
        (0x20, 0x1A, 0x70),
        (0, 0x200, 0x300),
    ):
        row = case(
            visible=visible,
            action=state << 8,
            health=health,
            kind=kind,
            material=material,
            flags=0x100042,
            water=1234,
            points=points,
            draw_count=39,
        )
        observation, events = run(machines, row)
        has_feet = visible and health != 0 and kind != 0x70
        expected_feet = (
            [8, 11 if state == 5 or kind == 0x1A else 14] if has_feet else []
        )
        if observation["pose"] != (visible or state in (7, 9, 10, 11)):
            raise ValueError("offscreen pose exception differs")
        if observation["flags"] != (0x100042 if visible else 0x42):
            raise ValueError("visibility changed unrelated flags")
        if observation["feet"] != expected_feet:
            raise ValueError("foot selection or visible/alive/kind gate differs")
        if has_feet:
            expected = []
            for x, y, z, pad in points:
                y = 834 if material == 0x200 else y if material == 0x300 else y - 500
                expected.extend((x, y, z, -0x80000000 if y >= 10 else 0))
            if observation["foot_points"] != expected:
                raise ValueError(
                    "foot coordinates, water offset or height results differ"
                )
            if [e for e in events if e[0] == HEIGHT] != [
                (HEIGHT, *expected[:3], 1),
                (HEIGHT, *expected[4:7], 1),
            ]:
                raise ValueError("terrain queries used the wrong foot position or mode")
        for machine in machines:
            listing = bytearray(b"\x45" * 168)
            if visible:
                listing[160:164] = ACTOR.to_bytes(4, "little")
            if (
                get(machine, DRAW_LIST - 4, 168) != listing
                or read(machine, DRAW_COUNT, "<h")[0] != 39 + visible
            ):
                raise ValueError("visible-list append, count or guard differs")
        count += 1
    return count


def check_travel(machines):
    count = 0
    for velocity, travel in itertools.product(
        ((0, 0, 0), (0, 1, 0), (1, 2, 3), (3000, 4000, 0), (-32768, 32767, -32768)),
        (-2001, 0, 1999, 2000, 2001, 0x7FFFFFFF),
    ):
        distance = machines[0].call(SQRT, signed(sum(v * v for v in velocity)))
        total = signed(travel + distance)
        observation, events = run(
            machines,
            case(
                player=True,
                visible=False,
                velocity=velocity,
                travel=travel,
                effort=65535,
            ),
        )
        if (observation["travel"], observation["effort"]) != (
            total % 2000 if total > 2000 else total,
            0 if total > 2000 else 65535,
        ):
            raise ValueError(
                "travel threshold, one-increment rule or counter/total wrap differs"
            )
        if not observation["pose"] or any(e[0] == PROJECT for e in events):
            raise ValueError("player was projected or skipped pose")
        count += 1
    return count


def check_tracking(machines):
    count = 0
    for angle, delta in itertools.product(
        (-32768, -1800, -1799, -901, -900, 0, 900, 901, 1799, 1800, 32767),
        (-0x80000000, -1001, -1000, -1, 0, 1, 200, 201, 202, 65536, 131072),
    ):
        row = case(
            player=True,
            tracked=True,
            direction=angle,
            position=[0, 0, 0],
            target_position=[100, delta, -200],
            yaw=32767,
            root_yaw=32767,
            torso_yaw=-32768,
        )
        observation, events = run(machines, row)
        head = list(row["head"])
        if abs(angle) < 1800:
            head[1] = max(-900, min(900, angle))
            pitch = short(-(abs(delta) // 2) if delta < 0 else delta // 2)
            if pitch:
                head[0] = max(-500, min(100, pitch))
        if observation["head"] != head or (DIRECTION, 100, -200, 32766) not in events:
            raise ValueError(
                "head cone/clamps, signed narrowing or zero-pitch retention differs"
            )
        count += 1
    for player, tracked, target, dead, visible, action, flags in itertools.product(
        (False, True),
        (False, True),
        (False, True),
        (False, True),
        (False, True),
        (0, 0x100, 0x400, 0x700, 0x900, 0x91F, 0x920),
        (2, 0x42, 0x102),
    ):
        observation, events = run(
            machines,
            case(
                player=player,
                tracked=tracked,
                target=target,
                target_dead=dead,
                target_visible=visible,
                action=action,
                flags=flags,
                direction=300,
            ),
        )
        reset = player and tracked and (dead or not visible)
        state = action >> 8
        track = (
            tracked
            and not reset
            and (state in (0, 1, 4) or (state == 9 and action < 0x920))
            if player
            else target and flags & 0xF03 == 2 and state in (1, 9)
        )
        if observation["tracked"] != (tracked and not reset):
            raise ValueError("tracked actor retirement differs")
        if reset and observation["head"] != [0, 0, 31]:
            raise ValueError("tracked actor retirement did not reset pitch/yaw only")
        if any(e[0] == DIRECTION for e in events) != track:
            raise ValueError("player/tracked or AI/target tracking gate differs")
        count += 1
    return count


def replay(machines, directory):
    count = 0
    with (directory / "jp-actor-tail-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            observation, _ = run(machines, row)
            if observation != row["expected"]:
                raise ValueError(
                    f"saved JP actor-tail record {count} differs: {observation} != {row['expected']}"
                )
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before actor update checks")
    machines = [UpdateMachine(original), UpdateMachine(rebuilt)]
    order = check_orchestration(machines)
    feet = check_visibility_and_feet(machines)
    travel = check_travel(machines)
    tracking = check_tracking(machines)
    print(
        f"Actor update: {order} ordering/context, {feet} visibility/feet, {travel} travel and {tracking} tracking cases pass original/rebuilt instructions"
    )
    if args.private:
        print(
            f"Existing JP actor-tail oracle: {replay(machines, args.private)} cases pass original/rebuilt instructions"
        )


if __name__ == "__main__":
    main()
