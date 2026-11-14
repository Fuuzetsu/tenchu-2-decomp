#!/usr/bin/env python3
"""Check action/velocity/context rules and reuse the existing JP actor oracle.

Synthetic call-boundary cases supply selector replies. Private replay executes
the actual selectors with the same tangent/contact boundaries as actor-oracle.py.
World-point queries are supplied; none of this is ordinary-play validation.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read, write
from check_geometry import MOVE_SPEED, ROOT, Machine, short
from check_graphics import get, put
from check_motion import OVERLAY, SELECT, TANGENTS

CHANGE = 0x8001F304
OVERLAY_ACTION = 0x8001F468
SET_ACTION = 0x8001F508
VELOCITY = 0x8001F564
COMMIT_ROOT = 0x8001F5D8
CONTACTS = 0x8001FA14
WORLD_POINT = 0x8002F05C
CURRENT = 0x8008EAB0
POSITION_GLOBAL = 0x8008EABC
MOTION_GLOBAL = 0x8008EAC0
ROTATION_GLOBAL = 0x8008EAC4
VELOCITY_GLOBAL = 0x8008EAC8
OVERLAY_GLOBAL = 0x8008EADA
PLAYER = 0x8008E9C4
STATS_GLOBAL = 0x8008E46C
ACTOR = 0x80180000
STATS = 0x80180800
MODEL = 0x80160000
MANAGER = ACTOR + 0x78
CONTROLS = 0x80171000
CLIPS = 0x80110000
POSITION = 0x801D0000
WORLD_RESULT = 0x801D0100
SPEED_RESULT = 0x801D0200


class ActionMachine(Machine):
    def __init__(self, image):
        super().__init__(image)
        self.replies = None
        self.events = []
        self.cleared = False
        for address in (SELECT, OVERLAY, TANGENTS, CONTACTS, WORLD_POINT):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        result = 0
        if address in (SELECT, OVERLAY):
            self.events.append(
                (
                    address,
                    args[0],
                    short(args[1]),
                    args[2] if address == OVERLAY else None,
                )
            )
            if self.replies is None:
                return
            if not self.replies:
                raise ValueError("unexpected extra motion selection")
            result = self.replies.pop(0) & 0xFFFFFFFF
        elif address == CONTACTS:
            self.events.append((address, args[0], short(args[1])))
            self.cleared |= bool(read(self, args[0], "<I")[0] & 0x40)
        elif address == WORLD_POINT:
            if args[:2] != (MODEL + 0x5C, 0):
                raise ValueError("root commit requested the wrong model part/offset")
            self.events.append((address, *args[:2]))
            result = WORLD_RESULT
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def context(machine, velocity=ACTOR + 0x34, player=True):
    for address, pointer in (
        (CURRENT, ACTOR),
        (POSITION_GLOBAL, POSITION),
        (MOTION_GLOBAL, MANAGER),
        (ROTATION_GLOBAL, MODEL + 0x54),
        (VELOCITY_GLOBAL, velocity),
        (PLAYER, ACTOR if player else ACTOR + 0x400),
        (STATS_GLOBAL, STATS),
    ):
        write(machine, address, "<I", pointer)
    machine.events.clear()
    machine.cleared = False


def speed_expected(machine, velocity, mode, forward, side, angle):
    result = list(velocity)
    if short(mode) < 0:
        result[0] = result[2] = 0
    elif short(mode):
        write(machine, SPEED_RESULT, "<4h", *velocity)
        machine.call(MOVE_SPEED, SPEED_RESULT, forward, side, angle)
        result = read(machine, SPEED_RESULT, "<4h")
    return tuple(result)


def check_changes(machines):
    # old action, requested action, selector replies, weapon drawn, expected result
    scenarios = (
        (0x900, 0x900, (), False, 0x900),
        (0x900, 0x901, (7,), False, 0x901),
        (0x900, 0x901, (-1,), True, -1),
        (0x900, 0x901, (0x8000,), False, -1),
        (0x900, 0x901, (0x10000,), True, 0x901),
        (0x900, 0x110, (-1, 3), False, 0),
        (0x900, 0x110, (-1, -1), False, -1),
        (0x900, 0x110, (-1, 3), True, 0x100),
        (0x900, 0x110, (-1, -1), True, 0x100),
        (0x900, 0x10110, (-1, -1), True, 0x100),
        (0, 0x8000, (3,), False, -32768),
        (0, 0x10000, (), False, 0),
    )
    checked = 0
    for old, action, replies, drawn, result in scenarios:
        for mode, player, loops, counter in (
            (-1, True, -1, 65535),
            (0, False, 0, 32767),
            (1, True, 1, 1234),
            (65535, True, 0, 1234),
        ):
            for entry in (CHANGE, SET_ACTION):
                velocity = (32767, -23456, -32768, 0x4321)
                forward, side, angle = 79, -13, -32767
                expected = bytearray((i * 13 + 31) & 255 for i in range(360))
                struct.pack_into("<I", expected, 0, 0x40 if drawn else 0)
                expected[5] = old >> 8
                struct.pack_into("<II", expected, 0x2C, POSITION, MODEL + 0x54)
                struct.pack_into("<4h", expected, 0x34, *velocity)
                struct.pack_into("<I", expected, 0x60, MODEL)
                struct.pack_into(
                    "<4h5I",
                    expected,
                    0x78,
                    old,
                    2,
                    loops,
                    0,
                    0,
                    CLIPS,
                    MODEL,
                    0,
                    CONTROLS,
                )
                before = bytes(expected)
                accepted = result != -1
                changed = old != short(action) and accepted
                if changed:
                    expected[5] = (result >> 8) & 255
                expected_velocity = (
                    speed_expected(machines[0], velocity, mode, forward, side, angle)
                    if accepted
                    else velocity
                )
                struct.pack_into("<4h", expected, 0x34, *expected_velocity)
                expected_events = []
                if old != short(action):
                    if old >> 8 == 9 and loops < 1:
                        expected_events.append((CONTACTS, ACTOR, 1))
                    expected_events.append((SELECT, MANAGER, short(action), None))
                    if len(replies) == 2:
                        expected_events.append(
                            (SELECT, MANAGER, 0x100 if drawn else 0, None)
                        )
                for machine in machines:
                    put(machine, ACTOR, before)
                    put(machine, STATS, b"\x69" * 64)
                    write(machine, STATS + 10, "<H", counter)
                    write(machine, MODEL + 0x54, "<4h", 123, angle, 456, -1)
                    write(machine, CLIPS, "<6h", 7, 20, 0, 4, forward, side)
                    context(machine, player=player)
                    if entry == SET_ACTION:
                        for address in (
                            CURRENT,
                            MOTION_GLOBAL,
                            ROTATION_GLOBAL,
                            VELOCITY_GLOBAL,
                        ):
                            write(machine, address, "<I", 0x12345678)
                    machine.replies = list(replies)
                    args = (action, mode) if entry == CHANGE else (ACTOR, action, mode)
                    if (
                        machine.call(entry, *args) != result
                        or machine.replies
                        or machine.events != expected_events
                    ):
                        raise ValueError(
                            f"action selection/fallback/contact ordering differs: {old, action, replies, drawn, mode, entry}"
                        )
                    if get(machine, ACTOR, 360) != expected:
                        raise ValueError(
                            "action state, velocity or retained actor fields differ"
                        )
                    expected_stats = (
                        b"\x69" * 10
                        + struct.pack("<H", (counter + (changed and player)) & 65535)
                        + b"\x69" * 52
                    )
                    if get(machine, STATS, 64) != expected_stats:
                        raise ValueError("player-only motion counter/wrap differs")
                    if read(machine, CURRENT, "<I")[0] != ACTOR or read(
                        machine, POSITION_GLOBAL, "<4I"
                    ) != (POSITION, MANAGER, MODEL + 0x54, ACTOR + 0x34):
                        raise ValueError(
                            "actor action wrapper context was not retained"
                        )
                checked += 1
    return checked


def check_overlays(machines):
    count = 0
    for frame in (-32768, -1, 0, 3, 4, 32767):
        for action in (0x901, -32768, 0x10901):
            for reply in (-1, 7):
                for machine in machines:
                    before = bytearray(b"\x73" * 360)
                    struct.pack_into("<4h", before, 0x78, 0x900, frame, -12, 16)
                    put(machine, ACTOR, bytes(before))
                    put(machine, STATS, b"\x69" * 64)
                    write(machine, OVERLAY_GLOBAL, "<h", -1234)
                    context(machine)
                    machine.replies = [reply] if frame < 4 else []
                    success = frame < 4 and reply >= 0
                    result = machine.call(OVERLAY_ACTION, action)
                    expected = bytearray(before)
                    if success:
                        expected[5] = (action >> 8) & 255
                        struct.pack_into("<h", expected, 0x78, short(action))
                        struct.pack_into("<h", expected, 0x7C, 0)
                    if (
                        result != (short(action) if success else -1)
                        or get(machine, ACTOR, 360) != expected
                        or machine.replies
                    ):
                        raise ValueError(
                            "overlay gate/action/state/loop behavior differs"
                        )
                    if (
                        read(machine, OVERLAY_GLOBAL, "<h")[0]
                        != (short(action) if success else -1234)
                        or get(machine, STATS, 64) != b"\x69" * 64
                    ):
                        raise ValueError(
                            "overlay marker or untouched statistics differ"
                        )
                    expected_calls = (
                        [(OVERLAY, MANAGER, short(action), 0xE3E)] if frame < 4 else []
                    )
                    if machine.events != expected_calls:
                        raise ValueError("overlay mask or frame gate differs")
                count += 1
    return count


def check_velocity_and_root(machines):
    count = 0
    for mode in (-32768, -1, 0, 1, 32767, 65536, 65537):
        velocity = (32767, -23123, -32768, 0x4321)
        expected = struct.pack(
            "<4h", *speed_expected(machines[0], velocity, mode, -32768, 32767, 2137)
        )
        for machine in machines:
            context(machine)
            write(machine, ACTOR + 0x34, "<4h", *velocity)
            write(machine, MANAGER + 12, "<I", CLIPS)
            write(machine, MODEL + 0x56, "<h", 2137)
            write(machine, CLIPS + 8, "<2h", -32768, 32767)
            machine.call(VELOCITY, mode)
            if get(machine, ACTOR + 0x34, 8) != expected:
                raise ValueError("signed speed mode or retained Y/pad differs")
        count += 1
    for point in ((1, 2, 3, 4), (-0x80000000, 32768, 0x7FFFFFFF, -1)):
        for machine in machines:
            context(machine)
            write(machine, ACTOR + 0x60, "<I", MODEL)
            write(machine, WORLD_RESULT, "<4i", *point)
            write(machine, POSITION, "<4i", 111, 222, 333, 444)
            machine.call(COMMIT_ROOT)
            if read(machine, POSITION, "<4i") != (
                point[0],
                222,
                point[2],
                444,
            ) or machine.events != [(WORLD_POINT, MODEL + 0x5C, 0)]:
                raise ValueError(
                    "root commit changed vertical position/pad or selected the wrong bone"
                )
        count += 1
    return count


def load_actor_motions(machines, directory, clip_base=CLIPS):
    spec = json.loads((ROOT / "config/images.json").read_text())["game/datamng.bin"]
    original_module = (ROOT / spec["path"]).read_bytes()
    if hashlib.sha256(original_module).hexdigest() != spec["sha256"]:
        raise ValueError("wrong JP data module for actor replay")
    module = bytearray(original_module)
    base = int(spec["load"], 0)
    definitions = json.loads((directory / "jp-characters.json").read_text())
    clips = json.loads((directory / "jp-motion-library.json").read_text())
    registries = {
        definition["kind"]: int(definition["fields"][2], 16)
        for definition in definitions
    }
    for address in set(registries.values()) | {base + 0x2958}:
        offset = address - base
        while struct.unpack_from("<h", module, offset)[0] >= 0:
            identity = struct.unpack_from("<h", module, offset + 2)[0]
            struct.pack_into("<I", module, offset + 4, clip_base + identity * 128)
            offset += 8
    for machine in machines:
        put(machine, base, bytes(module))
        write(machine, 0x8008E4F8, "<I", base + 0x2958)
        for identity, clip in clips.items():
            put(
                machine,
                clip_base + int(identity) * 128,
                struct.pack(
                    "<6h",
                    int(identity),
                    clip["duration"],
                    clip["bones"],
                    clip["blend"],
                    clip["forward"],
                    clip["side"],
                )
                + bytes(100),
            )
    return registries


def replay_actions(machines, directory):
    registries = load_actor_motions(machines, directory)
    for machine in machines:
        machine.replies = None
    count = 0
    with (directory / "jp-actor-oracle.jsonl").open() as records:
        for line in records:
            record = json.loads(line)
            snapshots = []
            for machine in machines:
                put(machine, MODEL + 0x58, bytes(0x1000))
                write(machine, MODEL, "<I", 0x80161000)
                write(machine, 0x80161006, "<h", 20)
                put(machine, ACTOR, bytes(360))
                write(
                    machine,
                    MANAGER,
                    "<4h5I",
                    -2,
                    0,
                    0,
                    0,
                    0xFFFFFFFF,
                    0,
                    MODEL,
                    registries[record["kind"]],
                    CONTROLS,
                )
                machine.call(SELECT, MANAGER, record["old"])
                write(machine, MANAGER + 2, "<2h", record["frame"], record["loops"])
                write(machine, ACTOR, "<I", 0x40 if record["drawn"] else 0)
                write(machine, ACTOR + 5, "<B", record["old"] >> 8)
                write(machine, MODEL + 0x56, "<h", record["angle"])
                write(machine, ACTOR + 0x54, "<3h", *record["velocity"])
                write(machine, STATS + 10, "<h", 1234)
                context(machine, ACTOR + 0x54)
                entry = OVERLAY_ACTION if record["op"] else CHANGE
                result = machine.call(entry, record["target"], record["mode"])
                clip_pointer = read(machine, MANAGER + 12, "<I")[0]
                snapshot = dict(
                    result=result,
                    action=read(machine, MANAGER, "<h")[0],
                    frame=read(machine, MANAGER + 2, "<h")[0],
                    loops=read(machine, MANAGER + 4, "<h")[0],
                    clip=read(machine, clip_pointer, "<h")[0],
                    state=get(machine, ACTOR + 5, 1)[0],
                    velocity=list(read(machine, ACTOR + 0x54, "<3h")),
                    changed=read(machine, STATS + 10, "<h")[0] != 1234,
                    cleared=machine.cleared,
                )
                if snapshot != record["expected"]:
                    raise ValueError(
                        f"saved actor motion oracle differs at {count}: {snapshot} != {record['expected']}"
                    )
                snapshots.append(
                    (
                        get(machine, ACTOR, 360),
                        get(machine, CONTROLS, 21 * 20),
                        get(machine, MODEL, 0x1000),
                    )
                )
            if snapshots[0] != snapshots[1]:
                raise ValueError(
                    "original/rebuilt full actor/model/control state differs"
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
        raise ValueError("run the exact GAME.EXE build before action checks")
    machines = [ActionMachine(original), ActionMachine(rebuilt)]
    changes, overlays, velocity = (
        check_changes(machines),
        check_overlays(machines),
        check_velocity_and_root(machines),
    )
    print(
        f"Actor actions: {changes} change/context, {overlays} overlay and {velocity} velocity/root cases pass original/rebuilt instructions"
    )
    if args.private:
        print(
            f"Existing JP actor oracle: {replay_actions(machines, args.private)} motion transitions pass original/rebuilt instructions"
        )


if __name__ == "__main__":
    main()
