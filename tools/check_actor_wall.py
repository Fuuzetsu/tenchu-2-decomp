#!/usr/bin/env python3
"""Check wall controls and replay the existing JP wall oracle.

Private replay executes terrain, command, inventory, motion and recovery code.
Root publication, audio, item spawning and spline tangents retain the supplied
boundaries of wall-oracle.py. Owned cases isolate corner and arithmetic edges.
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

from check_actor_actions import (
    CHANGE,
    COMMIT_ROOT,
    CURRENT,
    PLAYER,
    SELECT,
    TANGENTS,
    load_actor_motions,
)
from check_actor_crouch import COMMANDS, SCRATCH, WALL, WALL_ALLOWED, WALL_ANGLES
from check_actor_input import assert_record, terrain_state
from check_actor_ledge import ACTOR, CLIPS, MODEL, POSITION, ROTATION, initialize
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_recovery import ACTION, INPUT, SPEED
from check_actor_setup import read, write
from check_actor_thinking import ThinkingMachine
from check_geometry import ROOT, MOVE_SPEED, short
from check_graphics import get, put
from check_terrain_height import HeightMachine, NORMAL
from disc import File, volume_files

CONTROL, CAMERA, CONSUME = 0x80025440, 0x8008EBC8, 0x80051AEC
PUBLISH, VOICE, SOUND, RUMBLE = 0x80017FD0, 0x8001EC68, 0x8001ECB4, 0x8001FCBC
KEYS, EXTRA_MODEL = 0x801A0000, MODEL + 0x800
THROWS = {
    0x80055084: 5,
    0x80055A8C: 6,
    0x80057444: 10,
    0x80057B00: 11,
    0x80059C3C: 18,
}
FIELDS = {
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "input": (INPUT, "<H"),
    "position": (POSITION, "<3i"),
    "velocity": (ACTOR + 0x34, "<3h"),
    "yaw": (ROTATION + 2, "<h"),
    "root_rot": (MODEL + 0xAC, "<3h"),
    "root_pos": (MODEL + 0x74, "<3i"),
    "mask": (ACTOR + 0x80, "<I"),
    "motion": (ACTOR + 0x78, "<h"),
    "frame": (ACTOR + 0x7A, "<h"),
    "loops": (ACTOR + 0x7C, "<h"),
    "state": (ACTOR + 5, "<B"),
    "history": (ACTOR + 0xFC, "<7H"),
    "active": (ACTOR + 0x1B, "<B"),
    "counts": (ACTOR + 0x150, "<20B"),
    "scratch": (SCRATCH, "<ii4H"),
}


class WallMachine(ThinkingMachine):
    normal = HeightMachine.normal

    def __init__(self, image):
        super().__init__(image)
        self.row = {}
        self.calls = []
        self.events = []
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMAL, end=NORMAL + 0xF0
        )
        for address in (
            WALL,
            CHANGE,
            SELECT,
            CONSUME,
            MOVE_SPEED,
            COMMIT_ROOT,
            PUBLISH,
            VOICE,
            SOUND,
            RUMBLE,
            TANGENTS,
            *THROWS,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def call(self, address, *arguments, instruction_limit=2000000):
        return super().call(address, *arguments, instruction_limit=instruction_limit)

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        result = None
        if address == WALL:
            self.events.append(["wall", *read(self, POSITION, "<3i")])
            if "wall_reply" not in self.row:
                return
            result = SCRATCH if self.row["wall_reply"] else 0
            if self.row.get("probe_velocity") is not None:
                write(self, ACTOR + 0x34, "<3h", *self.row["probe_velocity"])
            if self.row.get("probe_yaw") is not None:
                write(self, ROTATION + 2, "<h", self.row["probe_yaw"])
        elif address == CHANGE:
            self.events.append(["change", short(args[0]), short(args[1])])
            if "change_reply" not in self.row:
                return
            result = self.row["change_reply"]
            write(self, ACTOR + 0x7A, "<h", 123)
            if self.row.get("change_model"):
                write(self, ACTOR + 0x60, "<I", EXTRA_MODEL)
        elif address == SELECT:
            if args[0] != ACTOR + 0x78:
                raise ValueError("wall selected an unexpected motion manager")
            self.events.append(["select", short(args[1])])
            if "select_reply" not in self.row:
                return
            result = self.row["select_reply"]
            if short(result) >= 0:
                write(self, ACTOR + 0x78, "<3h", short(args[1]), 1, 0)
        elif address == CONSUME:
            self.events.append(["consume", args[0]])
            if "consume_reply" not in self.row:
                return
            result = self.row["consume_reply"]
        elif address == MOVE_SPEED:
            self.events.append(["move", args[0], *(short(v) for v in args[1:])])
            return
        elif address == PUBLISH:
            if args[0] != MODEL + 0x5C:
                raise ValueError("wall published an unexpected model part")
            self.calls.append(["publish"])
        elif address in THROWS:
            item = THROWS[address]
            if args[0] != ACTOR:
                raise ValueError("wall item call used an unexpected actor")
            direction = list(read(self, args[1], "<3i")) if item in (6, 18) else None
            self.calls.append(["throw", item, direction])
        elif address == COMMIT_ROOT:
            self.calls.append(["root"])
        elif address == VOICE:
            if args[0] != ACTOR:
                raise ValueError("wall voice used an unexpected actor")
            self.calls.append(["voice", args[1]])
        elif address == SOUND:
            self.calls.append(["sound", args[1]])
            self.events.append(["sound_at", args[0]])
            if "sound_active" in self.row:
                write(self, ACTOR + 0x1B, "<B", self.row["sound_active"])
        elif address == RUMBLE:
            self.calls.append(["rumble", *args[1:3]])
        if result is not None:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        # The saved oracle's void stubs preserve V0.
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def prepare(machine, row, clip=None, registry=0):
    initialize(machine)
    machine.row = row
    machine.calls.clear()
    machine.events.clear()
    machine.random.clear()
    write(machine, ACTOR, "<I2B2xh", row["flags"], row["kind"], 3, 50)
    write(machine, ACTOR + 12, "<2H", row["width"], row["height"])
    write(machine, ACTOR + 0x1A, "<2B", row["selected"], row["active"])
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, ACTOR + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    header, key = CLIPS + row["clip"] * 128, KEYS + row["clip"] * 24
    write(machine, ACTOR + 0x80, "<2I", 0xFFFFFFFE, header)
    write(machine, ACTOR + 0x8C, "<I", registry)
    write(machine, ACTOR + 0xF2, "<H", row["previous"])
    write(machine, ACTOR + 0xFC, "<7H", *row["history"])
    write(machine, ACTOR + 0x110, "<iH", row["ground"], row["material"])
    put(machine, ACTOR + 0x150, bytes(row["counts"]))
    write(machine, POSITION, "<3i", *row["position"])
    write(machine, ROTATION, "<3h", 0, row["yaw"], 0)
    write(machine, MODEL + 0x74, "<3i", *row["root_pos"])
    write(machine, MODEL + 0xAC, "<3h", *row["root_rot"])
    write(machine, EXTRA_MODEL + 0x74, "<3i", 101, 202, 303)
    write(machine, INPUT, "<H2h", row["input"], row["action"], 0)
    write(machine, PLAYER, "<I", ACTOR if row["player"] else 0)
    write(machine, CAMERA, "<I", row["camera"] & 0xFFFFFFFF)
    write(machine, WALL_ALLOWED, "<i", 0 if row["wall"] else -1)
    write(machine, SCRATCH, "<ii4H", *row["scratch"])
    put(machine, TERRAIN, bytes(28))
    write(machine, TERRAIN, "<I", MAP)
    if clip is None:
        put(machine, header, bytes(128))
        write(machine, header, "<6h", row["clip"], row["duration"], 20, 10, 30, 0)
        tracks = ([11, 777, -22, 13], [23, 456, 34, 15], [45, -567, 56, 17])
    else:
        tracks = [clip["tracks"][index][0] for index in (0, 1, 3)]
    for offset, pointer in ((12, key), (16, key + 8), (24, key + 16)):
        write(machine, header + offset, "<I", pointer)
    for index, track in enumerate(tracks):
        write(machine, key + index * 8, "<4h", *track)


def run(machines, row, clip=None, registry=0, ids=None):
    results = []
    for machine in machines:
        prepare(machine, row, clip, registry)
        machine.checked_call(CONTROL)
        actual = {}
        for name, (address, fmt) in FIELDS.items():
            values = read(machine, address, fmt)
            actual[name] = values[0] if len(values) == 1 else list(values)
        key = KEYS + row["clip"] * 24
        actual.update(
            clip=read(machine, read(machine, ACTOR + 0x84, "<I")[0], "<h")[0],
            clip_root=list(read(machine, key, "<3h")),
            clip_yaws=[read(machine, key + offset, "<h")[0] for offset in (10, 18)],
            calls=machine.calls[:],
            **terrain_state(machine, ids or {0: None}),
        )
        snapshot = (
            get(machine, ACTOR - 8, 0x4010),
            get(machine, CURRENT, 48),
            get(machine, SCRATCH, 16),
            get(machine, TERRAIN, 28),
            get(machine, key, 24),
            machine.events[:],
            machine.random[:],
        )
        results.append((actual, snapshot))
    if results[0] != results[1]:
        raise ValueError(f"retail/rebuilt wall buffers, calls or state differ: {row}")
    return results[0][0]


def case(**changes):
    return (
        dict(
            kind=0,
            clip=70,
            action=0x300,
            frame=1,
            loops=-1,
            position=[1001, -2345, 6789],
            yaw=0,
            width=400,
            height=1800,
            ground=0,
            material=0,
            velocity=[123, -456, 789],
            input=0x800,
            previous=0,
            history=[0] * 7,
            player=True,
            camera=9,
            wall=True,
            selected=6,
            active=6,
            counts=[3] * 128,
            flags=0,
            root_rot=[17, 2048, 29],
            root_pos=[31, 37, 41],
            scratch=[0, 2000, 0, 12, 0, 0],
            duration=30,
            wall_reply=True,
            change_reply=0,
            select_reply=0,
        )
        | changes
    )


def owned(machines, row, **expected):
    result = run(machines, row)
    assert_record(
        {key: result[key] for key in expected}, expected, f"owned wall case {row}"
    )
    return result


def commands(machine):
    records, address = [], COMMANDS
    while read(machine, address, "<h")[0] != -1:
        records.append(
            (read(machine, address, "<h")[0], list(read(machine, address + 2, "<7H")))
        )
        address += 16
    return records


def check_alignment(machines):
    count = 0
    for blocked, yaw, frame in itertools.product(
        range(16),
        (-32768, -4096, -513, -1, 0, 511, 512, 2048, 3584, 4095, 32767),
        (-32768, -10, -1),
    ):
        row = case(yaw=yaw, frame=frame, scratch=[0, 2000, 0, blocked, 0, 0])
        result = owned(machines, row, action=0x300, frame=frame, calls=[])
        rounded = (yaw & 0xC00) + (1024 if yaw & 512 else 0)
        delta = (
            0
            if blocked == 12 and rounded == 4096
            else short(read(machines[0], WALL_ANGLES + blocked * 2, "<h")[0] - rounded)
        )
        adjusted = short(yaw + 2048) if delta == 0 else yaw
        quotient = abs(rounded - adjusted) // -frame
        expected_yaw = short(
            adjusted + (quotient if rounded >= adjusted else -quotient)
        )
        if result["yaw"] != expected_yaw or result["clip_root"][1] != 777:
            raise ValueError(
                f"wall alignment: blocked={blocked}, yaw={yaw}, frame={frame}, actual={result['yaw']}, expected={expected_yaw}, root={result['clip_root']}"
            )
        count += 1
    owned(
        machines,
        case(frame=-1, wall_reply=False, input=0x8010),
        action=0x200,
        mode=1,
        mask=0xFFFFFFFF,
        calls=[],
    )
    count += 1
    for action, (command, history) in itertools.product(
        (0x300, 0x301, 0x302), commands(machines[0])
    ):
        owned(
            machines,
            case(action=action, history=history, change_reply=-1),
            action=command,
            mode=1,
            mask=0xFFFFFFFF,
            frame=-5,
        )
        if [e for e in machines[0].events if e[0] == "change"] != [
            ["change", command, 1]
        ]:
            raise ValueError("wall command did not run the requested selector")
        count += 1
    for mask in range(1, 16):
        bits = mask << 4
        command = next(
            action
            for bit, action in (
                (0x10, 0x210),
                (0x40, 0x211),
                (0x20, 0x212),
                (0x80, 0x213),
            )
            if bits & bit
        )
        owned(
            machines,
            case(input=0x2800 | bits),
            action=command,
            mode=1,
            frame=-5,
            mask=0xFFFFFFFF,
        )
        count += 1
    return count


def check_slide(machines):
    count = 0
    for action, facing, mask, frame, wall in itertools.product(
        (0x300, 0x301, 0x302), range(4), range(1, 16), (0, 1), (False, True)
    ):
        row = case(
            action=action,
            frame=frame,
            root_rot=[17, facing * 1024, 29],
            input=0x800 | mask << 4,
            wall_reply=wall,
        )
        owned(machines, row)
        count += 1
    for action in (0x301, 0x302):
        # Facing the same input quadrant turns a mismatched wall into release.
        result = owned(
            machines,
            case(
                action=action,
                input=0x810,
                root_rot=[0, 0, 0],
                scratch=[0, 0, 0, 3, 0, 0],
            ),
            input=0,
            action=0,
            mode=1,
            frame=-5,
            mask=0xFFFFFFFF,
        )
        if result["position"] == [1001, -2345, 6789]:
            raise ValueError("corner release incorrectly rolled back movement")
        # Rejection rolls back using velocity reread after the probe.
        owned(
            machines,
            case(
                action=action,
                input=0x810,
                root_rot=[0, 1024, 0],
                wall_reply=False,
                probe_velocity=[7, 8, 9],
            ),
            position=[994, -2345, 6750],
            velocity=[0, 8, 0],
            motion=0x300,
            loops=-1,
            mask=0xFFFFFFFF,
        )
        count += 2
    owned(
        machines,
        case(action=0x301, input=0x810, root_rot=[0, 0, 0], probe_yaw=1024),
        input=0x810,
        action=0x302,
    )
    count += 1
    return count


def check_items(machines):
    count = 0
    for selected, quantity, player in itertools.product(
        range(256), (0, 1, 255), (False, True)
    ):
        amounts = [3] * 128
        if selected < 128:
            amounts[selected] = quantity
        result = owned(
            machines,
            case(selected=selected, counts=amounts, input=0x1800, player=player),
        )
        accepted = selected < 128 and quantity != 0
        action = 0x310 if accepted and selected in THROWS.values() else 0x300
        if result["action"] != action or result["active"] != (
            selected if accepted else 6
        ):
            raise ValueError("wall item acceptance or active selection differs")
        if accepted and selected not in THROWS.values():
            restored = read(machines[0], ACTOR + 0x150 + selected, "<B")[0]
            if restored != ((quantity + 1) & 255 if selected == 0 else quantity):
                raise ValueError(
                    "wall unsupported-item refund changed grapple or byte wrap"
                )
        count += 1
    for camera, facing in itertools.product(
        (0, 9, 10, 11, 12, 13, 0x10009, 0x8000000A), range(4)
    ):
        expected = {9: (2, 0x310), 10: (2, 0x311), 11: (3, 0x310), 12: (1, 0x311)}.get(
            camera
        )
        action = expected[1] if expected and facing == expected[0] else 0x300
        owned(
            machines,
            case(camera=camera, root_rot=[0, facing * 1024, 0], input=0x1800),
            action=action,
        )
        count += 1
    for reply in (-1, 1, 0x10000, 0xFFFF0000):
        owned(machines, case(input=0x1800, consume_reply=reply), action=0x300, calls=[])
        count += 1
    for camera in (0, 13, 0x10009, -1):
        owned(
            machines,
            case(camera=camera, input=0x1000),
            action=0x300,
            frame=1,
            mode=0,
            calls=[],
        )
        count += 1
    result = owned(machines, case(selected=1, input=0x1800, sound_active=8))
    if result["counts"][1] != 2 or result["counts"][8] != 4:
        raise ValueError("wall refund did not reread active selection after sound")
    count += 1
    return count


def check_throws(machines):
    count = 0
    for item, duration, loops, offset in itertools.product(
        (*THROWS.values(), 0, 255),
        (-32768, -3, -1, 0, 1, 2, 3, 32767),
        (-1, 0, 1),
        (-1, 0, 1),
    ):
        middle = abs(duration * 2) // 3 * (-1 if duration < 0 else 1)
        row = case(
            action=0x310 + (item & 1),
            active=item,
            duration=duration,
            frame=short(middle + offset),
            loops=loops,
            input=0,
        )
        calls = []
        if loops <= 0 and offset == 0 and item in THROWS.values():
            calls = [["throw", item, [0, 0, -4096] if item in (6, 18) else None]]
        owned(
            machines,
            row,
            action=0x300 if loops > 0 else row["action"],
            calls=calls,
            mask=0xFFFFFFFF if loops > 0 else 0xFFFFFFFE,
        )
        count += 1
    return count


def check_release(machines):
    count = 0
    for action, camera, held, flags, previous in itertools.product(
        (0x300, 0x301, 0x302, 0x303, 1, 0x103, 0x810, -1),
        (0, 9, 10, 11, 12, 0x1000B, 0x1000C),
        (0, 0x10, 0x800, 0x8800),
        (0, 0x40),
        (0, 0x8000),
    ):
        owned(
            machines,
            case(
                action=action, camera=camera, input=held, flags=flags, previous=previous
            ),
        )
        count += 1
    for reply in (-1, -32768, 0xFFFF, 0, 0x10000):
        result = owned(
            machines,
            case(action=0x303, input=0x8800, change_reply=reply),
            action=0x700,
            mode=1,
        )
        if result["frame"] != (-10 if short(reply) >= 0 else 123):
            raise ValueError("wall weapon-draw result was not narrowed to signed short")
        count += 1
    for action, camera, requested, yaw, root_yaw in (
        (0x301, 0x1000C, 0x113, -1024, 3072),
        (0x302, 0x1000B, 0x114, 1024, 1024),
        (0x300, 0x1000A, 0x113, 0, 2048),
        (0x300, 0x10009, 0x114, 0, 2048),
    ):
        owned(
            machines,
            case(
                action=action,
                frame=-1 if action != 0x300 else 1,
                loops=0,
                camera=camera,
                input=0x10,
                change_model=True,
            ),
            action=requested,
            mode=0,
            frame=-10,
            yaw=yaw,
            root_rot=[17, root_yaw, 29],
            root_pos=[31, 37, 41],
        )
        if read(machines[0], EXTRA_MODEL + 0x74, "<3i") != (0, 202, 0):
            raise ValueError(
                "wall release did not reload the model after action selection"
            )
        count += 1
    return count


def replay(machines, directory, volume):
    registries = load_actor_motions(machines, directory, CLIPS)
    clips = json.loads((directory / "jp-motion-library.json").read_text())
    for machine in machines:
        for identity in clips:
            header, key = CLIPS + int(identity) * 128, KEYS + int(identity) * 24
            for offset, pointer in ((12, key), (16, key + 8), (24, key + 16)):
                write(machine, header + offset, "<I", pointer)
    files = volume_files(File(volume))
    map_id, ids, counts = None, None, Counter()
    with (directory / "jp-wall-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
            actual = run(
                machines, row, clips[str(row["clip"])], registries[row["kind"]], ids
            )
            assert_record(actual, row["expected"], f"JP wall {map_id}:{counts[map_id]}")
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
        raise ValueError("run the exact GAME.EXE build before wall checks")
    machines = [WallMachine(original), WallMachine(rebuilt)]
    for name, check in (
        ("alignment/commands", check_alignment),
        ("sliding", check_slide),
        ("items", check_items),
        ("throws", check_throws),
        ("release", check_release),
    ):
        print(
            f"Wall {name}: {check(machines)} owned cases pass original/rebuilt instructions",
            flush=True,
        )
    if args.private:
        counts = replay(machines, args.private, args.volume)
        print(
            f"Existing JP wall oracle: {sum(counts.values())} records across {len(counts)} maps pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
