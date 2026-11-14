#!/usr/bin/env python3
"""Check recovery and defeat statistics, with the existing JP scene oracle.

Owned recovery cases supply world points. Private scene replay executes the
original coordinate-cache/SDK routines and matching world-point/root wrappers,
using scene-oracle.py's bounded MVMVA model. This is not a full GTE or play test.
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
    ACTOR,
    COMMIT_ROOT,
    CURRENT,
    MODEL,
    MOTION_GLOBAL,
    PLAYER,
    POSITION,
    POSITION_GLOBAL,
    ROTATION_GLOBAL,
    STATS,
    STATS_GLOBAL,
    WORLD_POINT,
    WORLD_RESULT,
    ActionMachine,
    context,
)
from check_actor_setup import read, write
from check_geometry import ROOT, Machine, short, signed
from check_graphics import get, put

RECOVER, DRAFT, DEFEAT = 0x8001F628, 0x801A0000, 0x8002D4F8
INPUT, ACTION, SPEED = 0x8008EAD8, 0x8008EADA, 0x8008EADC
CURRENT_MAP, SCRIPT = 0x8008E9C2, 0x8008E974
EPOCH, GET_LW = 0x800CEE68, 0x80074550
COORDINATES, SCENE_ACTOR, MATRIX_RESULT = 0x80160004, 0x80180000, 0x80190000


def check_recovery(machines):
    cases = [(state, 30, 0, 0, 1800, 0) for state in range(256)]
    cases += [
        (9, health, flags, held, height, short(height) + delta)
        for health, flags, held, height, delta in itertools.product(
            (-32768, -1, 0, 1),
            (0, 0x40),
            (0, 0x800, 0xFFFF),
            (0, 1800, 32767, 32768, 65535),
            (-1, 0, 1),
        )
    ]
    for state, health, flags, held, height, terrain in cases:
        for machine, entry in machines:
            actor = bytearray(b"\x53" * 360)
            struct.pack_into("<IBBh", actor, 0, flags, 2, state, 0x2345)
            struct.pack_into("<h", actor, 8, health)
            struct.pack_into("<H", actor, 14, height)
            struct.pack_into("<I", actor, 0x60, MODEL)
            struct.pack_into("<i", actor, 0x110, terrain)
            put(machine, ACTOR - 8, b"\x69" * 8 + actor + b"\x96" * 8)
            context(machine)
            write(machine, MODEL + 0x54, "<4h", -32768, 12345, 32767, -77)
            write(machine, POSITION, "<4i", 111, 222, 333, 444)
            write(machine, WORLD_RESULT, "<4i", -2147483648, 987654, 2147483647, -1)
            write(machine, INPUT, "<H3h", held, -1234, -5678, -9876)
            before_context = get(machine, CURRENT, INPUT - CURRENT)
            machine.call(entry)
            struct.pack_into("<I", actor, 0x80, 0xFFFFFFFF)
            rooted = state in (0, 1, 9)
            action = (
                0xB00
                if health == 0
                else 0x200
                if held & 0x800 and terrain <= short(height)
                else 0x100
                if flags & 0x40
                else 0
            )
            if (
                get(machine, ACTOR - 8, 376) != b"\x69" * 8 + actor + b"\x96" * 8
                or read(machine, INPUT, "<H3h") != (held, action, 1, -9876)
                or read(machine, MODEL + 0x54, "<4h") != (0, 12345, 0, -77)
                or read(machine, POSITION, "<4i")
                != (
                    (-2147483648, 222, 2147483647, 444)
                    if rooted
                    else (111, 222, 333, 444)
                )
                or get(machine, CURRENT, INPUT - CURRENT) != before_context
                or machine.events
                != ([(WORLD_POINT, MODEL + 0x5C, 0)] if rooted else [])
            ):
                raise ValueError(
                    f"recovery gate, action, root or retained fields differ: {state, health, flags, held, height, terrain}"
                )
    return len(cases)


def check_defeats(machines):
    victim, player, other = 0x801C0000, 0x801C0400, 0x801C0800
    cases = [
        (kind, False, killer, 0, 2, 12, 255)
        for kind, killer in itertools.product(range(256), (0, player, other))
    ]
    cases += [
        (kind, is_player, player, flags, player_kind, map_id, counter)
        for kind, is_player, flags, player_kind, map_id, counter in itertools.product(
            (0, 0x10, 0x60, 0x70),
            (False, True),
            (0, 0x40),
            (0, 2, 0x82),
            (-32768, 11, 12, 32767),
            (0, 255),
        )
    ]
    for kind, is_player, killer, flags, player_kind, map_id, counter in cases:
        player_pointer = victim if is_player else player
        killer = player_pointer if killer == player else killer
        for machine, _ in machines:
            before = bytearray(b"\x53" * 0xC00)
            struct.pack_into("<I", before, 0, flags)
            before[4] = kind
            before[0x404] = player_kind
            struct.pack_into("<h", before, 8, 0 if counter else -1)
            put(machine, victim - 8, b"\x69" * 8 + before + b"\x96" * 8)
            statistics = bytearray(b"\x57" * 64)
            for index in (5, 6, 7, 9):
                statistics[index] = counter
            put(machine, STATS - 8, b"\x69" * 8 + statistics + b"\x96" * 8)
            write(machine, STATS_GLOBAL, "<I", STATS)
            write(machine, PLAYER, "<I", player_pointer)
            write(machine, CURRENT_MAP, "<h", map_id)
            write(machine, SCRIPT, "<I", 0x12345678)
            changed = []
            reset_script = False
            category = kind & 0xF0
            if category in (0x10, 0x60):
                if killer == player_pointer:
                    changed = [
                        7
                        if (kind if is_player else player_kind) == 2 and map_id >= 12
                        else 9
                    ]
            elif category != 0x70 and not is_player:
                changed = [5]
                if killer == player_pointer:
                    changed.append(7 if flags & 0x40 else 6)
                    reset_script = not flags & 0x40
            # Recording is independent of health and does not deduplicate calls.
            for _ in range(2):
                machine.call(DEFEAT, victim, killer)
                for index in changed:
                    statistics[index] = (statistics[index] + 1) & 255
                if (
                    get(machine, STATS - 8, 80)
                    != b"\x69" * 8 + statistics + b"\x96" * 8
                    or get(machine, victim - 8, len(before) + 16)
                    != b"\x69" * 8 + before + b"\x96" * 8
                    or read(machine, SCRIPT, "<I")[0]
                    != (0 if reset_script else 0x12345678)
                ):
                    raise ValueError(
                        f"defeat category/attribution/count/wrap differs: {kind, is_player, killer, flags, player_kind, map_id, counter}"
                    )
    return len(cases) * 2


class SceneMachine(Machine):
    def __init__(self, image, entry):
        super().__init__(image)
        self.entry = entry
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.controls = [0] * 32
        self.data = [0] * 32
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.cop2, begin=0x8006E000, end=0x80075000
        )

    def cop2(self, cpu, address, size, opaque):
        instruction = read(self, address, "<I")[0]
        op, rs, rt, rd = (
            instruction >> 26,
            (instruction >> 21) & 31,
            (instruction >> 16) & 31,
            (instruction >> 11) & 31,
        )
        if op in (0x32, 0x3A):
            target = (
                cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            ) & 0xFFFFFFFF
            physical = (
                target if 0x1F800000 <= target < 0x1F801000 else target & 0x1FFFFF
            )
            if op == 0x32:
                self.data[rt] = struct.unpack("<I", cpu.mem_read(physical, 4))[0]
            else:
                cpu.mem_write(physical, struct.pack("<I", self.data[rt] & 0xFFFFFFFF))
        elif op == 0x12:
            if rs == 6:
                self.controls[rd] = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            elif rs == 4:
                self.data[rd] = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            elif rs == 2:
                cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.controls[rd])
            elif rs == 0:
                cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.data[rd] & 0xFFFFFFFF)
            elif instruction & 63 == 0x12:
                vector_index, translation = (
                    (instruction >> 15) & 3,
                    (instruction >> 13) & 3,
                )
                if (instruction >> 17) & 3 or translation not in (0, 3):
                    raise ValueError(f"unsupported scene MVMVA mode: {instruction:#x}")
                matrix = [
                    short(value >> bit)
                    for value in self.controls[:5]
                    for bit in (0, 16)
                ][:9]
                vector = (
                    [short(self.data[9 + i]) for i in range(3)]
                    if vector_index == 3
                    else [
                        short(self.data[vector_index * 2]),
                        short(self.data[vector_index * 2] >> 16),
                        short(self.data[vector_index * 2 + 1]),
                    ]
                )
                for axis in range(3):
                    total = (
                        0
                        if translation == 3
                        else signed(self.controls[5 + axis]) * 4096
                    ) + sum(matrix[axis * 3 + i] * vector[i] for i in range(3))
                    total = ((total + (1 << 43)) & ((1 << 44) - 1)) - (1 << 43)
                    total >>= 12 if instruction & (1 << 19) else 0
                    self.data[25 + axis] = total & 0xFFFFFFFF
                    self.data[9 + axis] = (
                        max(0 if instruction & (1 << 10) else -32768, min(32767, total))
                        & 0xFFFFFFFF
                    )
            else:
                raise ValueError(f"unsupported scene COP2: {instruction:#x}")
        else:
            return
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)


def matrix_read(machine, address):
    values = read(machine, address, "<9h2x3i")
    return dict(
        rotation=[list(values[i : i + 3]) for i in (0, 3, 6)],
        translation=dict(zip(("x", "y", "z"), values[9:])),
    )


def matrix_write(machine, address, matrix):
    write(
        machine,
        address,
        "<9h2x3i",
        *sum(matrix["rotation"], []),
        *(matrix["translation"][axis] for axis in ("x", "y", "z")),
    )


def replay_scene(machines, directory):
    identity = dict(
        rotation=[[4096, 0, 0], [0, 4096, 0], [0, 0, 4096]],
        translation=dict(x=0, y=0, z=0),
    )
    coordinates = [COORDINATES + index * 88 for index in range(12)]
    position = COORDINATES + 0x58 + 0x18
    for machine in machines:
        for address, value in (
            (CURRENT, SCENE_ACTOR),
            (POSITION_GLOBAL, position),
            (MOTION_GLOBAL, SCENE_ACTOR + 0x78),
            (ROTATION_GLOBAL, SCENE_ACTOR + 0x300),
            (SCENE_ACTOR + 0x60, COORDINATES + 0x58 - 4),
        ):
            write(machine, address, "<I", value)
    counts = dict(query=0, update=0, translate=0, tick=0, normal=0, root=0)
    with (directory / "jp-scene-oracle.jsonl").open() as records:
        for line in records:
            record = json.loads(line)
            for machine in machines:
                write(machine, EPOCH, "<I", 1)
                for index, address in enumerate(coordinates):
                    put(machine, address, bytes(88))
                    matrix_write(machine, address + 4, record["matrices"][index])
                    matrix_write(machine, address + 0x24, identity)
                    parent = record["parents"][index]
                    write(
                        machine,
                        address + 0x48,
                        "<I",
                        0 if parent is None else coordinates[parent],
                    )
            for event in record["events"]:
                op, address = event["op"], coordinates[event["id"]]
                snapshots = []
                for machine in machines:
                    if op == "tick":
                        write(machine, EPOCH, "<I", read(machine, EPOCH, "<I")[0] + 1)
                    elif op == "update":
                        matrix_write(machine, address + 4, event["matrix"])
                        write(machine, address, "<I", 0)
                    elif op == "translate":
                        write(
                            machine,
                            address + 0x18,
                            "<3i",
                            *(event["position"][axis] for axis in ("x", "y", "z")),
                        )
                    elif op == "query":
                        machine.call(GET_LW, address, MATRIX_RESULT)
                        if matrix_read(machine, MATRIX_RESULT) != event["expected"]:
                            raise ValueError("saved scene matrix query differs")
                    elif op in ("normal", "root"):
                        write(machine, SCENE_ACTOR + 5, "<B", event["state"])
                        write(machine, SCENE_ACTOR + 8, "<h", event["health"])
                        write(machine, SCENE_ACTOR, "<I", event["flags"])
                        write(machine, INPUT, "<H", event["input"])
                        write(machine, SCENE_ACTOR + 14, "<h", event["height"])
                        write(machine, SCENE_ACTOR + 0x110, "<i", event["terrain"])
                        write(machine, SCENE_ACTOR + 0x300, "<3h", *event["rotation"])
                        write(machine, SCENE_ACTOR + 0x80, "<I", event["mask"])
                        machine.call(machine.entry if op == "normal" else COMMIT_ROOT)
                        actual = dict(
                            position=dict(
                                zip(("x", "y", "z"), read(machine, position, "<3i"))
                            ),
                            rotation=list(read(machine, SCENE_ACTOR + 0x300, "<3h")),
                            mask=read(machine, SCENE_ACTOR + 0x80, "<I")[0],
                            action=read(machine, ACTION, "<h")[0],
                            velocity=read(machine, SPEED, "<h")[0],
                        )
                        if actual != event["expected"]:
                            raise ValueError(
                                f"saved scene {op} differs: {actual} != {event['expected']}"
                            )
                    else:
                        raise ValueError(f"unknown scene operation: {op}")
                    cache = [
                        dict(
                            flags=read(machine, at, "<I")[0],
                            matrix=matrix_read(machine, at + 0x24),
                        )
                        for at in coordinates
                    ]
                    if cache != event["cache"]:
                        raise ValueError(f"saved scene cache differs after {op}")
                    snapshots.append(
                        (
                            get(machine, COORDINATES, 12 * 88),
                            get(machine, SCENE_ACTOR, 0x308),
                            get(machine, CURRENT, 48),
                            get(machine, 0x800C3C38, 16),
                            machine.controls[:],
                            machine.data[:],
                        )
                    )
                if snapshots[0] != snapshots[1]:
                    raise ValueError(
                        "original/draft scene buffers or GTE boundary state differ"
                    )
                counts[op] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before recovery checks")
    draft = compile_fixture(
        ROOT / "nonmatching/game.exe/actor_recover.c",
        DRAFT,
        ("CurrentInput", "CurrentAction", "CurrentActionSpeed"),
    )
    machines = [(ActionMachine(original), RECOVER), (ActionMachine(rebuilt), DRAFT)]
    put(machines[1][0], DRAFT, draft)
    print(
        f"Actor recovery: {check_recovery(machines)} state, health, crouch and retained-field cases pass original/draft instructions",
        flush=True,
    )
    print(
        f"Defeat statistics: {check_defeats(machines)} attribution, category, map, repeat and wrap cases pass original/rebuilt instructions",
        flush=True,
    )
    if args.private:
        scenes = [SceneMachine(original, RECOVER), SceneMachine(rebuilt, DRAFT)]
        put(scenes[1], DRAFT, draft)
        counts = replay_scene(scenes, args.private)
        print(
            f"Existing JP scene oracle: {sum(counts.values())} operations pass original/rebuilt/draft instructions: {counts}",
            flush=True,
        )


if __name__ == "__main__":
    main()
