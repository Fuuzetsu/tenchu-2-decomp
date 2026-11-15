#!/usr/bin/env python3
"""Check jump initiation and replay the existing Japanese entry records.

Private replay executes the real motion registry/selector and command routines,
using the saved entry oracle's root, tangent, contacts and audio boundaries.
Owned cases isolate selection replies, request restoration and arithmetic edges.
This is instruction verification, not ordinary-play evidence.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_actions import (
    ACTOR,
    MODEL,
    MANAGER,
    STATS,
    CONTROLS,
    CLIPS,
    CURRENT,
    PLAYER,
    STATS_GLOBAL,
    CHANGE,
    SELECT,
    TANGENTS,
    CONTACTS,
    COMMIT_ROOT,
    load_actor_motions,
)
from check_actor_input import assert_record
from check_actor_setup import read, write
from check_actor_thinking import ThinkingMachine
from check_geometry import ROOT, MOVE_SPEED, short
from check_graphics import get, put

JUMP, VOICE, SPLASH = 0x80022DE4, 0x8001EC68, 0x8002D63C
INPUT, ACTION, SPEED = 0x8008EAD8, 0x8008EADA, 0x8008EADC
COMMANDS, PAD_COMMANDS = 0x800834B0, 0x8008EA48
POSITION, ROTATION = MODEL + 0x1C, MODEL + 0x54
FIELDS = {
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "motion": (MANAGER, "<h"),
    "frame": (MANAGER + 2, "<h"),
    "loops": (MANAGER + 4, "<h"),
    "state": (ACTOR + 5, "<B"),
    "velocity": (ACTOR + 0x34, "<3h"),
    "flags": (ACTOR, "<I"),
    "history": (ACTOR + 0xFC, "<7H"),
}


class StartMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.calls = []
        self.changes = None
        for address in (
            CHANGE,
            COMMIT_ROOT,
            VOICE,
            SPLASH,
            TANGENTS,
            CONTACTS,
            MOVE_SPEED,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + index) for index in range(4)]
        if address == CHANGE:
            self.calls.append(["change", short(args[0]), short(args[1])])
            if self.changes is None:
                return
            result, requested = self.changes.pop(0)
            if requested is not None:
                write(self, ACTION, "<h", requested)
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        elif address == MOVE_SPEED:
            self.calls.append(["move", args[0], *(short(value) for value in args[1:])])
            return
        elif address == COMMIT_ROOT:
            self.calls.append(["root"])
        elif address == VOICE:
            if args[0] != ACTOR:
                raise ValueError("jump voice did not use current actor")
            self.calls.append(["voice", args[1]])
        elif address == SPLASH:
            self.calls.append(["splash", args[0]])
        # The prior oracle's void boundaries leave V0 unchanged.
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def context(machine):
    for address, size in (
        (ACTOR, 360),
        (MODEL, 0x1000),
        (STATS, 64),
        (CONTROLS, 21 * 20),
    ):
        put(machine, address - 8, b"\x69" * 8 + bytes(size) + b"\x96" * 8)
    for address, pointer in (
        (CURRENT, ACTOR),
        (CURRENT + 12, POSITION),
        (CURRENT + 16, MANAGER),
        (CURRENT + 20, ROTATION),
        (CURRENT + 24, ACTOR + 0x34),
        (ACTOR + 0x2C, POSITION),
        (ACTOR + 0x30, ROTATION),
        (ACTOR + 0x60, MODEL),
        (STATS_GLOBAL, STATS),
        (MODEL, MODEL + 0x1000),
    ):
        write(machine, address, "<I", pointer)
    write(machine, MODEL + 0x1006, "<h", 20)


def setup(machine, row):
    write(machine, ACTOR, "<IBB", row["flags"], row["kind"], (row["old"] >> 8) & 255)
    write(machine, ACTOR + 0x0C, "<2H", 450, row.get("height", 1800))
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, ACTOR + 0x110, "<i2xh", row["ground"], row["blocked"])
    write(machine, ACTOR + 0xFC, "<7H", *row["history"])
    write(machine, ROTATION, "<4h", 0, row["angle"], 0, -1234)
    write(machine, POSITION, "<4i", 1000, -1000, 2000, -1234567)
    write(machine, PLAYER, "<I", ACTOR if row["player"] else 0)
    write(machine, INPUT, "<H2h", row["input"], row["action"], row["mode"])
    write(machine, 0x8008E9C2, "<h", row["map"])
    machine.calls.clear()


def observation(machine):
    result = {}
    for name, (address, fmt) in FIELDS.items():
        values = read(machine, address, fmt)
        result[name] = values[0] if len(values) == 1 else list(values)
    clip = read(machine, MANAGER + 12, "<I")[0]
    return dict(
        result,
        clip=read(machine, clip, "<h")[0],
        roots=machine.calls.count(["root"]),
        draw=False,
        voices=[args[1] for args in machine.calls if args[0] == "voice"],
        splash=any(args[0] == "splash" for args in machine.calls),
        stealth=None,
    )


def base(**changes):
    return dict(
        dict(
            kind=0,
            old=0x100,
            action=0x100,
            angle=0,
            velocity=[111, -222, 333],
            flags=0,
            input=0,
            frame=2,
            loops=0,
            player=True,
            blocked=0,
            ground=1800,
            mode=-1,
            map=0,
            history=[0] * 7,
        ),
        **changes,
    )


def owned_case(machines, row, replies, requested, velocity, calls, history=None):
    for machine in machines:
        context(machine)
        setup(machine, row)
        write(
            machine,
            MANAGER,
            "<4h5I",
            row["old"],
            row["frame"],
            row["loops"],
            0,
            0x12345678,
            CLIPS,
            MODEL,
            0,
            CONTROLS,
        )
        write(machine, CLIPS, "<6h", 70, 30, 20, 0, 0, 0)
        before = [
            bytearray(get(machine, address - 8, size + 16))
            for address, size in ((ACTOR, 360), (MODEL, 0x1000), (STATS, 64))
        ]
        expected = dict(
            observation(machine),
            action=requested,
            velocity=velocity,
            history=history if history is not None else row["history"],
            roots=1,
            voices=[args[1] for args in calls if args[0] == "voice"],
            splash=any(args[0] == "splash" for args in calls),
        )
        machine.changes = list(replies)
        machine.checked_call(JUMP)
        assert_record(observation(machine), expected, f"owned jump {row}")
        if machine.calls != calls or machine.changes:
            raise ValueError(f"jump call order differs: {machine.calls} != {calls}")
        for (address, size), wanted in zip(
            ((ACTOR, 360), (MODEL, 0x1000), (STATS, 64)), before
        ):
            for name, (field, fmt) in FIELDS.items():
                if address <= field < address + size:
                    value = expected[name]
                    struct.pack_into(
                        fmt,
                        wanted,
                        field - address + 8,
                        *(value if isinstance(value, list) else [value]),
                    )
            if get(machine, address - 8, size + 16) != wanted:
                raise ValueError(
                    "jump starter changed unobserved actor/model/statistics fields"
                )
        if read(machine, PAD_COMMANDS, "<I")[0] != COMMANDS:
            raise ValueError("jump did not select the jumping command table")


def owned(machines):
    count = 0
    flip = list(read(machines[0], COMMANDS + 18, "<7H"))
    rejected = list(read(machines[0], COMMANDS + 2, "<7H"))
    # Read the two reviewed command IDs instead of assuming their table order.
    if read(machines[0], COMMANDS, "<h")[0] == 0x607:
        flip, rejected = rejected, flip
    for previous, bits, command, yaw in itertools.product(
        (0x100, 0x111, -32768), range(16), (None, "flip", "other"), (0, -32768, 32767)
    ):
        history = (
            flip if command == "flip" else rejected if command == "other" else [0] * 7
        )
        row = base(action=previous, input=bits * 16, history=history, angle=yaw)
        if command == "flip":
            action, forward, side = 0x607, 120, 0
        elif previous == 0x111:
            action, forward, side = 0x606, 150, 0
        else:
            action, forward, side = next(
                (
                    (action, forward, side)
                    for bit, action, forward, side in (
                        (0x10, 0x601, 100, 0),
                        (0x40, 0x602, -100, 0),
                        (0x20, 0x603, 0, -100),
                        (0x80, 0x604, 0, 100),
                    )
                    if row["input"] & bit
                ),
                (0x600, 0, 0),
            )
        machines[0].call(MOVE_SPEED, CONTROLS, forward, side, yaw)
        x, _, z = read(machines[0], CONTROLS, "<3h")
        calls = [["root"], ["change", action, 0]]
        if action != 0x600:
            calls.append(["move", ACTOR + 0x34, forward, side, yaw])
        if action == 0x606:
            calls += [["voice", 0x15], ["voice", 0xC]]
        owned_case(
            machines,
            row,
            [(action, None)],
            action,
            [x, -222, z],
            calls,
            [0, *history[1:]] if command else history,
        )
        count += 1
    for result in (-1, 0x8000):
        row = base(action=0x111, history=flip, flags=0x2000)
        owned_case(
            machines,
            row,
            [(result, None)],
            0x111,
            row["velocity"],
            [["root"], ["change", 0x607, 0]],
            [0, *flip[1:]],
        )
        count += 1
    for request, first, fallback in itertools.product(
        (0x100, 0x111, 0x601), (-1, 0x8000, 0xFFFF8000, 0x10000), (-1, 0, 0x10000)
    ):
        row = base(action=request, input=0x10)
        initial = 0x606 if request == 0x111 else 0x601
        speed = 150 if initial == 0x606 else 100
        replies, calls = [(first, None)], [["root"], ["change", initial, 0]]
        action = initial
        proceed = True
        if short(first) < 0:
            if initial == 0x606:
                action, proceed = request, False
            else:
                replies.append((fallback, None))
                calls.append(["change", 0x600, 0])
                if short(fallback) < 0:
                    action = request
                proceed = action != request
        velocity = row["velocity"]
        if proceed:
            velocity = [0, -222, -speed]
            calls.append(["move", ACTOR + 0x34, speed, 0, 0])
            if action == 0x606:
                calls += [["voice", 0x15], ["voice", 0xC]]
        owned_case(machines, row, replies, action, velocity, calls)
        count += 1
    for player, height, ground, flags in itertools.product(
        (False, True), (1800, 32768, 65535), (-32768, -1, 1799, 1800, 1801), (0, 0x2000)
    ):
        calls = [
            ["root"],
            ["change", 0x606, 0],
            ["move", ACTOR + 0x34, 150, 0, 0],
            ["voice", 0x15],
        ]
        if player:
            calls.append(["voice", 0xC])
        if ground <= short(height) and flags:
            calls.append(["splash", 0])
        owned_case(
            machines,
            base(
                action=0x111, player=player, height=height, ground=ground, flags=flags
            ),
            [(0x606, None)],
            0x606,
            [0, -222, -150],
            calls,
        )
        count += 1
    return count


def replay(machines, directory):
    registries = load_actor_motions(machines, directory)
    for machine in machines:
        context(machine)
        machine.changes = None
    count = 0
    with (directory / "jp-jump-entry-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            snapshots = []
            for machine in machines:
                put(machine, MODEL + 0x58, bytes(0x1000))
                write(machine, MODEL, "<I", MODEL + 0x1000)
                write(machine, MODEL + 0x1006, "<h", 20)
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
                    registries[row["kind"]],
                    CONTROLS,
                )
                machine.checked_call(SELECT, MANAGER, row["old"])
                write(machine, MANAGER + 2, "<2h", row["frame"], row["loops"])
                setup(machine, row)
                machine.checked_call(JUMP)
                assert_record(
                    observation(machine), row["expected"], f"JP jump entry {count}"
                )
                snapshots.append(
                    (
                        get(machine, ACTOR, 360),
                        get(machine, MODEL, 0x1000),
                        get(machine, CONTROLS, 21 * 20),
                        get(machine, STATS, 64),
                        machine.calls[:],
                    )
                )
            if snapshots[0] != snapshots[1]:
                raise ValueError(
                    "original/rebuilt jump actor/model/control state or calls differ"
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
        raise ValueError("run the exact GAME.EXE build before starter checks")
    machines = [StartMachine(original), StartMachine(rebuilt)]
    print(
        f"Jump initiation: {owned(machines)} owned cases pass original/rebuilt instructions",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP jump entry: {replay(machines, args.private)} records pass original/rebuilt instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
