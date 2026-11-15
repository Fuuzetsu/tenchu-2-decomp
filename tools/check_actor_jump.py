#!/usr/bin/env python3
"""Check the jump controller and reuse the existing JP jump terrain records.

Terrain and SDK movement execute directly in private replay. Motion selection,
attack, voice and rumble retain jump-oracle.py's supplied boundaries. Owned
cases isolate those replies, wrapped arithmetic and the original divide traps.
These instruction fixtures do not establish ordinary-play equivalence.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from check_actor_actions import CHANGE, CURRENT
from check_actor_input import assert_record, terrain_state
from check_actor_ledge import ACTOR, CLIPS, MODEL, POSITION, ROTATION, initialize
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_recovery import ACTION, INPUT, SPEED
from check_actor_setup import read, write
from check_actor_thinking import ThinkingMachine
from check_geometry import ROOT, MOVE_SPEED, short, signed
from check_graphics import get, put
from check_terrain_height import HeightMachine, NORMAL
from disc import File, volume_files

CONTROL, ATTACK, VOICE, RUMBLE = 0x800280CC, 0x80023010, 0x8001EC68, 0x8001FCBC
PROBE, HEIGHT, STOP = 0x8002DED0, 0x8002D960, 0x8001F564
SCRATCH, OPTIONS, NODE, MOVE = 0x800C3008, TERRAIN + 20, 0x801E0000, 0x801E0100
X_ZERO, Z_ZERO = 0x80028650, 0x800286A8
MISSING = -0x80000000
FIELDS = {
    "position": (POSITION, "<3i"),
    "velocity": (ACTOR + 0x34, "<3h"),
    "yaw": (ROTATION + 2, "<h"),
    "root_yaw": (MODEL + 0xAE, "<h"),
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "motion": (ACTOR + 0x78, "<h"),
    "frame": (ACTOR + 0x7A, "<h"),
    "loops": (ACTOR + 0x7C, "<h"),
    "scratch": (SCRATCH, "<ii4H"),
}


class JumpMachine(ThinkingMachine):
    normal = HeightMachine.normal

    def __init__(self, image):
        super().__init__(image)
        self.row = {}
        self.events = []
        self.observed = {}
        self.trap = None
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMAL, end=NORMAL + 0xF0
        )
        for address in (
            PROBE,
            HEIGHT,
            CHANGE,
            ATTACK,
            VOICE,
            RUMBLE,
            MOVE_SPEED,
            STOP,
            X_ZERO,
            Z_ZERO,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def call(self, address, *arguments, instruction_limit=2000000):
        return super().call(address, *arguments, instruction_limit=instruction_limit)

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        result = None
        if address in (X_ZERO, Z_ZERO):
            self.trap = address
            cpu.emu_stop()
            return
        if address == PROBE:
            output = read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<I")[0]
            self.events.append(
                [
                    "probe",
                    *map(signed, args[:3]),
                    short(args[3]),
                    output,
                    read(self, OPTIONS, "<I")[0],
                ]
            )
            if output != 0:
                raise ValueError("jump probe did not use the default result")
            if "blocked" not in self.row:
                return
            write(self, SCRATCH + 10, "<h", self.row["blocked"])
            result = SCRATCH
        elif address == HEIGHT:
            self.events.append(["height", *map(signed, args[:3]), short(args[3])])
            if "floor" not in self.row:
                return
            write(self, NODE, "<8h", 0, self.row["dy"], *self.row["bounds"], 0, 0)
            write(self, TERRAIN + 12, "<I", NODE)
            result = self.row["floor"]
        elif address == CHANGE:
            self.observed["change"] += 1
            self.events.append(
                ["change", short(args[0]), short(args[1]), read(self, OPTIONS, "<I")[0]]
            )
            if args[:2] != [0x605, 0]:
                raise ValueError("unexpected jump motion request")
            result = self.row.get("reply", 0x605)
            if short(result) != -1:
                write(self, ACTOR + 0x78, "<3h", 0x605, 0, 0)
        elif address == ATTACK:
            self.observed["attacks"] += 1
            self.events.append(["attack"])
            if "attack_flags" in self.row:
                write(self, ACTOR, "<I", self.row["attack_flags"])
                write(self, ACTOR + 0x34, "<3h", *self.row["attack_velocity"])
        elif address == VOICE:
            if args[0] != ACTOR:
                raise ValueError("jump voice used an unexpected actor")
            self.observed["voices"].append(args[1])
            self.events.append(["voice", args[1]])
            if "voice_blocked" in self.row:
                write(self, SCRATCH + 10, "<h", self.row["voice_blocked"])
        elif address == RUMBLE:
            if args[:3] != [ACTOR, 2, 1]:
                raise ValueError("jump rumble used an unexpected actor or strength")
            self.observed["wall_jump"] = True
            self.events.append(["rumble", *args[1:3]])
            if "rumble_velocity" in self.row:
                write(self, ACTOR + 0x34, "<3h", *self.row["rumble_velocity"])
        elif address == MOVE_SPEED:
            self.events.append(["move", args[0], *(short(value) for value in args[1:])])
            return
        elif address == STOP:
            self.events.append(["velocity", short(args[0])])
            return
        if result is not None:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def prepare(machine, row):
    initialize(machine)
    machine.row = row
    machine.events.clear()
    machine.random.clear()
    machine.trap = None
    machine.observed = dict(change=0, attacks=0, voices=[], wall_jump=False)
    write(machine, ACTOR, "<I", row["flags"])
    write(machine, ACTOR + 5, "<B", 6)
    write(machine, ACTOR + 12, "<2H", row["width"] & 65535, row["height"] & 65535)
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(
        machine,
        ACTOR + 0x78,
        "<3h",
        row.get("motion", row["action"]),
        row["frame"],
        row["loops"],
    )
    write(machine, ACTOR + 0x84, "<I", CLIPS)
    write(machine, CLIPS, "<6h", 70, row["duration"], 20, 10, 30, 0)
    write(machine, ACTOR + 0xF2, "<H", row["previous"])
    write(machine, ACTOR + 0x110, "<i", row["ground"])
    write(machine, POSITION, "<3i", *row["position"])
    write(machine, ROTATION, "<3h", 0, row["yaw"], 0)
    write(machine, MODEL + 0xAE, "<h", row.get("root_yaw", 0))
    write(machine, INPUT, "<H2h", row["input"], row["action"], 0)
    write(machine, SCRATCH, "<ii4H", *row["scratch"])
    put(machine, TERRAIN, bytes(28))
    write(machine, TERRAIN, "<2I", MAP, int(row["avoid"]))
    write(machine, OPTIONS, "<I", row.get("options", int(row["ignore"])))


def run(machines, row, ids=None):
    results = []
    for machine in machines:
        prepare(machine, row)
        if row.get("trap"):
            try:
                machine.call(CONTROL)
            except ValueError:
                if machine.trap != row["trap"]:
                    raise
            if machine.trap != row["trap"]:
                raise ValueError("expected jump division trap did not occur")
        else:
            machine.checked_call(CONTROL)
        actual = {}
        for name, (address, fmt) in FIELDS.items():
            values = read(machine, address, fmt)
            actual[name] = values[0] if len(values) == 1 else list(values)
        actual.update(
            **terrain_state(machine, ids or {0: None, NODE: "owned"}),
            ignore=read(machine, OPTIONS, "<I")[0] != 0,
            **machine.observed,
        )
        snapshot = (
            get(machine, ACTOR - 8, 0x4010),
            get(machine, CURRENT, 48),
            get(machine, SCRATCH, 16),
            get(machine, TERRAIN, 28),
            machine.events[:],
            machine.random[:],
            machine.trap,
        )
        results.append((actual, snapshot))
    if results[0] != results[1]:
        raise ValueError(f"retail/rebuilt jump state, buffers or calls differ: {row}")
    return results[0][0]


def case(**changes):
    return (
        dict(
            position=[1001, -2345, 6789],
            velocity=[30, 80, -40],
            height=1800,
            width=400,
            yaw=0,
            flags=0,
            frame=-1,
            loops=0,
            action=0x601,
            duration=30,
            input=0,
            previous=0,
            ground=0,
            avoid=False,
            ignore=False,
            scratch=[0, 2000, 0, 0, 0, 0],
            blocked=0,
            floor=MISSING,
            dy=0,
            bounds=[-10, -20, 10, 20],
        )
        | changes
    )


def owned(machines, row, **expected):
    actual = run(machines, row)
    assert_record({key: actual[key] for key in expected}, expected, f"owned jump {row}")
    return actual


def check_motion(machines):
    count = 0
    for action, frame, loops, flags, duration in itertools.product(
        (0x600, 0x607),
        (-32768, -1, 0, 1, 2, 3, 32767),
        (-1, 0, 1),
        (0, 0x10000, 0x4000, 0x14000),
        (-3, 3),
    ):
        landed = loops > 0 or frame >= 2 and flags & 0x10000
        turn = (
            landed
            and action == 0x607
            and (frame > (-1 if duration < 0 else 1) or loops > 0)
        )
        expected_action = 0x703 if landed else 0x702 if flags & 0x4000 else action
        owned(
            machines,
            case(
                action=action,
                frame=frame,
                loops=loops,
                flags=flags,
                duration=duration,
                yaw=32767,
                root_yaw=-32768,
            ),
            action=expected_action,
            yaw=short(32767 + (2048 if turn else 0)),
            root_yaw=short(-32768 + (2048 if turn else 0)),
        )
        count += 1
    for height, ground in itertools.product(
        (-32768, -1, 0, 32767), (-0x80000000, -1, 0, 32767, 0x7FFFFFFF)
    ):
        owned(
            machines,
            case(height=height, ground=ground, loops=1),
            action=0x703 if ground <= height else 0x702,
        )
        count += 1
    for action, frame, duration in itertools.product(
        range(0x600, 0x608), (0, 1, 2, 30, 32767), (-32768, -3, -1, 0, 1, 3, 32767)
    ):
        rate = 10 if action == 0x606 else 20 if action == 0x607 else 15
        owned(
            machines,
            case(action=action, motion=0x603, frame=frame, duration=duration),
            action=action,
            motion=0x603,
            velocity=[30, short((frame - (duration >> 1)) * rate), -40],
        )
        count += 1
    for point, velocity in itertools.product(
        (-0x80000000, -1, 0, 0x7FFFFFFF), (-32768, -1, 0, 32767)
    ):
        owned(
            machines,
            case(position=[point, 777, point], velocity=[velocity, -123, velocity]),
            position=[signed(point - velocity), 777, signed(point - velocity)],
            velocity=[velocity, -123, velocity],
        )
        count += 1
    return count


def check_steering(machines):
    count = 0
    for mask, yaw, velocity in itertools.product(
        range(1, 16),
        (-32768, -513, 0, 511, 1024, 32767),
        (
            (0, 0),
            (90, 90),
            (-90, -90),
            (100, 100),
            (-100, -100),
            (101, 0),
            (0, 101),
            (32767, -32768),
            (110, -110),
        ),
    ):
        held = mask << 4
        forward = -10 if held & 0x40 else 10 if held & 0x10 else 0
        side = -10 if held & 0x20 else 10 if held & 0x80 else 0
        machines[0].call(MOVE_SPEED, MOVE, forward, side, yaw)
        dx, _, dz = read(machines[0], MOVE, "<3h")
        candidate = short(velocity[0] + dx), short(velocity[1] + dz)
        result = candidate if max(map(abs, candidate)) <= 100 else velocity
        owned(
            machines,
            case(input=held, yaw=yaw, velocity=[velocity[0], 80, velocity[1]]),
            velocity=[result[0], 80, result[1]],
        )
        count += 1
    return count


def check_kick(machines):
    count = 0
    for action, vy, held, previous in itertools.product(
        (0x600, 0x605, 0x607), (-1, 0, 1), (0, 0x4000, 0x8000, 0xC000), (0, 0x4000)
    ):
        attempt = bool(
            held & 0x4000
            and not previous & 0x4000
            and vy > 0
            and action not in (0x605, 0x607)
        )
        attack = bool(not attempt and held & 0x8000 and vy > 0 and action != 0x607)
        owned(
            machines,
            case(
                action=action,
                velocity=[30, vy, -40],
                input=held | 0x10,
                previous=previous,
                blocked=0,
            ),
            attacks=int(attack),
            change=0,
        )
        events = machines[0].events
        if sum(e[0] == "probe" for e in events) != int(attempt):
            raise ValueError("wall-kick input edge or action exclusion differs")
        if any(e[0] == "move" for e in events) != (not attempt and not attack):
            raise ValueError("failed kick or attack did not suppress air steering")
        count += 1
    for blocked, reply in itertools.product(
        range(16), (-32768, -2, -1, 0, 0xFFFF, 0x10000)
    ):
        success = blocked != 0 and short(reply) != -1
        owned(
            machines,
            case(input=0xC0F0, blocked=blocked, reply=reply, ignore=True),
            action=0x605 if success else 0x601,
            change=int(blocked != 0),
            attacks=0,
            wall_jump=success,
            voices=[10] if success else [],
            ignore=False,
        )
        names = [e[0] for e in machines[0].events]
        if names[:4] != (
            ["probe", "change", "voice", "rumble"]
            if success
            else ["probe", "change"]
            if blocked
            else ["probe"]
        ):
            raise ValueError("wall-kick request, voice and rumble ordering differs")
        count += 1
    for width, height in itertools.product(
        (0, 32467, 32468, 32767, 65535), (-32768, -3, -1, 0, 1, 3, 32767)
    ):
        owned(
            machines,
            case(input=0x4000, width=width, height=height, options=0x98761234),
            ignore=True,
        )
        probe = machines[0].events[0]
        half = abs(height) // 2 * (-1 if height < 0 else 1)
        if probe != [
            "probe",
            971,
            -2345 - half,
            6829,
            short(width + 300),
            0,
            0x98760001,
        ]:
            raise ValueError(
                f"wall-kick signed height/width or option write differs: {probe}"
            )
        if read(machines[0], OPTIONS, "<I")[0] != 0x98760000:
            raise ValueError("wall-kick did not clear only the low options halfword")
        count += 1
    owned(
        machines,
        case(
            input=0x4000,
            blocked=3,
            voice_blocked=0,
            rumble_velocity=[-32768, 123, 32767],
        ),
        velocity=[-32768, 123, -32767],
        yaw=0,
        wall_jump=True,
    )
    count += 1
    return count


def check_slopes(machines):
    count = 0
    for flags, velocity, ground, floor in itertools.product(
        (0, 0x20000),
        ((0, 99, 0), (1, 99, 0), (0, 99, 1)),
        (1799, 1800, 1801),
        (MISSING, 0),
    ):
        query = flags != 0 and (velocity[0] != 0 or velocity[2] != 0) and ground < 1800
        result = owned(
            machines,
            case(
                flags=flags, velocity=list(velocity), ground=ground, floor=floor, dy=100
            ),
        )
        if sum(e[0] == "height" for e in machines[0].events) != int(query):
            raise ValueError("jump slope query gate differs")
        if result["velocity"] != (
            [0, 99, 0] if query and floor != MISSING else list(velocity)
        ):
            raise ValueError(
                "jump slope stop changed query result handling or vertical speed"
            )
        count += 1
    spans = (
        (1, 1),
        (-1, 1),
        (2, 3),
        (-2, -3),
        (32767, 1),
        (65535, 65535),
        (0, 1),
        (1, 0),
    )
    for dy, (xspan, zspan) in itertools.product(
        (-32768, -3, -2, -1, 0, 1, 2, 3, 32767), spans
    ):
        x1, z1 = (-32768 if xspan == 65535 else 0), (-32768 if zspan == 65535 else 0)

        def quotient(span):
            return abs(dy) // abs(span) * (-1 if (dy < 0) != (span < 0) else 1)

        trap = (
            X_ZERO
            if xspan == 0
            else Z_ZERO
            if abs(quotient(xspan)) < 2 and zspan == 0
            else None
        )
        stop = False if trap else abs(quotient(xspan)) >= 2 or abs(quotient(zspan)) >= 2
        owned(
            machines,
            case(
                flags=0x20000,
                floor=0,
                dy=dy,
                bounds=[x1, z1, x1 + xspan, z1 + zspan],
                trap=trap,
            ),
            velocity=[0, 80, 0] if stop else [30, 80, -40],
        )
        count += 1
    owned(
        machines,
        case(
            input=0x8000,
            attack_flags=0x20000,
            attack_velocity=[10, 99, 20],
            floor=0,
            dy=100,
        ),
        attacks=1,
        velocity=[0, 99, 0],
    )
    count += 1
    return count


def replay(machines, directory, volume):
    files = volume_files(File(volume))
    map_id, ids, counts = None, None, Counter()
    with (directory / "jp-jump-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
            actual = run(machines, row, ids)
            assert_record(actual, row["expected"], f"JP jump {map_id}:{counts[map_id]}")
            counts[map_id] += 1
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
        raise ValueError("run the exact GAME.EXE build before jump checks")
    machines = [JumpMachine(original), JumpMachine(rebuilt)]
    for name, check in (
        ("motion", check_motion),
        ("steering", check_steering),
        ("kick", check_kick),
        ("slopes", check_slopes),
    ):
        print(
            f"Jump {name}: {check(machines)} owned cases pass original/rebuilt instructions",
            flush=True,
        )
    if args.private:
        counts = replay(machines, args.private, args.volume)
        print(
            f"Existing JP jump oracle: {sum(counts.values())} records across {len(counts)} maps pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
