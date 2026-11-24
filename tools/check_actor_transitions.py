#!/usr/bin/env python3
"""Check transitions/floor alignment and reuse the existing JP special records.

Private replay runs terrain, movement, RNG, motion selection and recovery.
Presentation, equipment, attack and projectile creation retain special-oracle.py's
supplied boundaries. Owned cases exercise callback ordering and arithmetic edges.
These instruction fixtures do not establish ordinary-play equivalence.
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

from check_actor_actions import (
    CHANGE,
    COMMIT_ROOT,
    CURRENT,
    PLAYER,
    TANGENTS,
    WORLD_POINT,
    load_actor_motions,
)
from check_actor_input import assert_record, terrain_state
from check_actor_helpers import load_campaign_data
from check_actor_ledge import (
    ACTOR,
    CAMERA,
    CAMERA_ACTOR,
    CLIPS,
    MODEL,
    POSITION,
    ROTATION,
    initialize,
)
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_recovery import ACTION, INPUT, RECOVER, SPEED
from check_actor_setup import read, write
from check_actor_thinking import DIFFICULTY, SEED, ThinkingMachine
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_terrain_height import HeightMachine, NORMAL
from disc import File, volume_files

CONTROL, FLOOR, HEIGHT = 0x80028704, 0x8002D354, 0x8002D960
WEAPON_CHANGE, ATTACK, VOICE, RUMBLE = 0x8001F768, 0x80023010, 0x8001EC68, 0x8001FCBC
DUST, SPLASH, HEALTH, PUBLISH, SPIT = (
    0x8003DDEC,
    0x8002D63C,
    0x80062264,
    0x80017FD0,
    0x8005CF1C,
)
TABLE, POOL, WATER, ATAN = 0x800D7484, 0x800C3038, 0x8008EACC, 0x80070B50
OTHER, POINT, PROJECTILE, WEAPON = 0x801D0000, 0x801D2000, 0x801D4008, 0x801E0000
MISSING = -0x80000000
FIELDS = {
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "health": (ACTOR + 8, "<h"),
    "flags": (ACTOR, "<I"),
    "position": (POSITION, "<3i"),
    "velocity": (ACTOR + 0x34, "<3h"),
    "rotation": (ROTATION, "<3h"),
    "root_yaw": (MODEL + 0xAE, "<h"),
    "mask": (ACTOR + 0x80, "<I"),
    "motion": (ACTOR + 0x78, "<h"),
    "frame": (ACTOR + 0x7A, "<h"),
    "loops": (ACTOR + 0x7C, "<h"),
    "state": (ACTOR + 5, "<B"),
    "camera": (CAMERA, "<h"),
    "camera_word": (CAMERA, "<I"),
    "seed": (SEED, "<I"),
}


class TransitionMachine(ThinkingMachine):
    normal = HeightMachine.normal

    def __init__(self, image):
        super().__init__(image)
        self.row = {}
        self.calls = []
        self.events = []
        self.queries = []
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMAL, end=NORMAL + 0xF0
        )
        for address in (
            CHANGE,
            RECOVER,
            FLOOR,
            HEIGHT,
            COMMIT_ROOT,
            TANGENTS,
            WORLD_POINT,
            WEAPON_CHANGE,
            ATTACK,
            VOICE,
            RUMBLE,
            DUST,
            SPLASH,
            HEALTH,
            PUBLISH,
            SPIT,
            ATAN,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def call(self, address, *arguments, instruction_limit=2000000):
        return super().call(address, *arguments, instruction_limit=instruction_limit)

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        result = None
        if address == HEIGHT:
            self.queries.append([*map(signed, args[:3]), short(args[3])])
            if "heights" not in self.row:
                return
            index = len(self.queries) - 1
            result = self.row["heights"][index]
            if index == 0 and "query_root" in self.row:
                write(self, POINT, "<3i", *self.row["query_root"])
        elif address == FLOOR:
            self.events.append(["floor"])
            if "floor_changes" not in self.row:
                return
            for name, value in self.row["floor_changes"].items():
                location, fmt = {
                    "health": (ACTOR + 8, "<h"),
                    "last_y": (ACTOR + 0x16, "<h"),
                    "difficulty": (DIFFICULTY, "<h"),
                }[name]
                write(self, location, fmt, value)
        elif address == CHANGE:
            self.events.append(["change", short(args[0]), short(args[1])])
            if "change_reply" not in self.row:
                return
            result = self.row["change_reply"]
            write(self, ACTOR + 0x7A, "<h", 123)
        elif address == RECOVER:
            self.events.append(["recover"])
            return
        elif address == ATAN:
            self.events.append(["pitch", *map(signed, args[:2])])
            return
        elif address == WORLD_POINT:
            if args[1] == 0:
                if args[0] != MODEL + 0x5C:
                    raise ValueError("floor query used an unexpected root part")
                self.calls.append(["point"])
            else:
                self.calls.append(
                    [
                        "attachment",
                        (args[0] - MODEL - 0x5C) // 88,
                        list(read(self, args[1], "<3h")),
                    ]
                )
            result = POINT
        elif address == SPIT:
            if args[0] != POINT:
                raise ValueError("spit did not retain the attachment position")
            self.calls.append(["throw", list(read(self, args[1], "<3i"))])
            result = PROJECTILE
        elif address == WEAPON_CHANGE:
            mode = short(args[0])
            self.calls.append(["weapon", mode])
            flags = read(self, ACTOR, "<I")[0]
            write(self, ACTOR, "<I", flags | 0x40 if mode == 0 else flags & ~0x40)
            if "weapon_name" in self.row:
                write(self, WEAPON + 4, "<I", self.row["weapon_name"])
            if "weapon_loops" in self.row:
                write(self, ACTOR + 0x7C, "<h", self.row["weapon_loops"])
        elif address == ATTACK:
            self.calls.append(["attack"])
            write(self, ACTION, "<2h", 0x900, 1)
        elif address == COMMIT_ROOT:
            self.calls.append(["root"])
        elif address == PUBLISH:
            if args[0] != MODEL + 4:
                raise ValueError("floor alignment published an unexpected root")
            self.calls.append(["publish"])
        elif address == VOICE:
            if args[0] != ACTOR:
                raise ValueError("transition voice used an unexpected actor")
            self.calls.append(["voice", args[1]])
        elif address == RUMBLE:
            if args[0] != ACTOR:
                raise ValueError("transition rumble used an unexpected actor")
            self.calls.append(["rumble", *args[1:3]])
            for name, value in self.row.get("rumble_changes", {}).items():
                location, fmt = {
                    "frame": (ACTOR + 0x7A, "<h"),
                    "input": (INPUT, "<H"),
                    "water": (WATER, "<i"),
                }[name]
                write(self, location, fmt, value)
        elif address == DUST:
            if args[0] != POSITION:
                raise ValueError("landing dust used an unexpected position")
            self.calls.append(["dust", args[1]])
        elif address == SPLASH:
            self.calls.append(["splash", args[0]])
        elif address == HEALTH:
            if args[0] != ACTOR:
                raise ValueError("fall health display used an unexpected actor")
            self.calls.append(["health"])
            if "display_health" in self.row:
                write(self, ACTOR + 8, "<h", self.row["display_health"])
        if result is not None:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        # Match the existing oracle's void stubs, which preserve V0.
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def prepare(machine, row, registry, weapon):
    initialize(machine)
    machine.row = row
    for sequence in (machine.calls, machine.events, machine.queries, machine.random):
        sequence.clear()
    write(machine, ACTOR, "<I2B2xh", row["flags"], row["kind"], 7, row["health"])
    write(machine, ACTOR + 0xE, "<H", row["height"] & 65535)
    write(machine, ACTOR + 0x16, "<h", row["last_y"])
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, ACTOR + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    write(machine, ACTOR + 0x80, "<2I", 0x12345, CLIPS + row["clip"] * 128)
    write(machine, ACTOR + 0x8C, "<I", registry)
    write(machine, ACTOR + 0xF2, "<H", row["previous"])
    write(
        machine, ACTOR + 0x110, "<iHh", row["ground"], row["material"], row["blocked"]
    )
    write(machine, ACTOR + 0x11C, "<I", weapon)
    write(machine, POSITION, "<3i", *row["position"])
    write(machine, ROTATION, "<3h", *row["rotation"])
    write(machine, POINT, "<4i", *row["root"], 123456)
    write(machine, MODEL + 0xAC, "<3h", 0, 111, 0)
    write(machine, PLAYER, "<I", ACTOR if row["player"] else OTHER)
    write(machine, OTHER + 8, "<h", 0 if row["player_dead"] else 100)
    write(machine, CAMERA_ACTOR, "<I", ACTOR if row["camera_actor"] else 0)
    write(machine, CAMERA, "<I", row["camera"] & 0xFFFFFFFF)
    write(machine, DIFFICULTY, "<h", row["difficulty"])
    write(machine, WATER, "<i", row["water"])
    write(machine, INPUT, "<H2h", row["input"], row["request"], 0)
    put(machine, TERRAIN, bytes(28))
    write(machine, TERRAIN, "<I", MAP)
    write(machine, SEED, "<I", row["seed"])
    put(machine, POOL - 56, b"\x61" * 8 + bytes(48 * 6) + b"\x16" * 8)
    put(machine, PROJECTILE - 8, b"\x73" * 112)
    write(machine, PROJECTILE + 0x5E, "<h", row.get("collision", 1))
    if "duration" in row:
        put(machine, CLIPS + row["clip"] * 128, bytes(128))
        write(
            machine,
            CLIPS + row["clip"] * 128,
            "<6h",
            row["clip"],
            row["duration"],
            20,
            10,
            30,
            0,
        )
        put(machine, WEAPON, bytes(36))
        write(machine, WEAPON + 4, "<I", 0x12345678 if row["named"] else 0)
        write(machine, WEAPON + 14, "<h", 2)
        write(machine, WEAPON + 24, "<3h", -11, 22, -33)
        for index, (motion, frame) in enumerate(row["table"]):
            write(machine, TABLE + index * 4, "<2h", motion, frame)


def run(machines, row, registry=0, weapon=WEAPON, ids=None):
    results = []
    for machine in machines:
        prepare(machine, row, registry, weapon)
        machine.checked_call(FLOOR if row["op"] == "floor" else CONTROL)
        actual = {}
        for name, (location, fmt) in FIELDS.items():
            values = read(machine, location, fmt)
            actual[name] = values[0] if len(values) == 1 else list(values)
        actual.update(
            clip=read(machine, read(machine, ACTOR + 0x84, "<I")[0], "<h")[0],
            owner=read(machine, POOL + row.get("collision", 1) * 48 + 0x24, "<I")[0]
            == ACTOR,
            calls=machine.calls[:],
            random=len(machine.random),
            **terrain_state(machine, ids or {0: None}),
        )
        snapshot = (
            get(machine, ACTOR - 8, 0x4010),
            get(machine, CURRENT, 48),
            get(machine, POOL - 56, 48 * 6 + 16),
            get(machine, PROJECTILE - 8, 112),
            get(machine, POINT, 16),
            get(machine, weapon, 36),
            get(machine, TERRAIN, 28),
            machine.events[:],
            machine.queries[:],
            machine.random[:],
        )
        results.append((actual, snapshot))
    if results[0] != results[1]:
        raise ValueError(
            f"retail/rebuilt transition buffers, calls or state differ: {row}"
        )
    return results[0][0]


def case(**changes):
    row = (
        dict(
            op="control",
            kind=0x10,
            clip=70,
            action=0x700,
            frame=1,
            loops=0,
            flags=0,
            health=50,
            height=1600,
            last_y=0,
            ground=1600,
            material=0,
            blocked=0,
            velocity=[123, -456, 789],
            position=[1001, -2345, 6789],
            rotation=[17, 0, 29],
            root=[0, 0, 0],
            player=True,
            player_dead=False,
            camera_actor=True,
            camera=19,
            difficulty=0,
            water=-1,
            input=0,
            previous=0,
            seed=1,
            duration=30,
            named=True,
            table=[(70, 7), (-2, 9), (-1, 0)],
            change_reply=-1,
        )
        | changes
    )
    row.setdefault("request", row["action"])
    return row


def owned(machines, row, **expected):
    result = run(machines, row)
    assert_record(
        {key: result[key] for key in expected}, expected, f"owned transition {row}"
    )
    return result


def check_weapons(machines):
    count = 0
    for action, drawn, loops, named, duration, delta in itertools.product(
        (0x700, 0x701),
        (False, True),
        (-1, 0, 1),
        (False, True),
        (-32768, -4, -1, 0, 2, 32767),
        (-1, 0, 1),
    ):
        middle = (abs(duration) // 3) * (-1 if duration < 0 else 1)
        change = drawn == (action == 0x701) and delta == 0
        mode = action - 0x700
        calls = [["weapon", mode]] if change else []
        if change and named:
            calls.append(["voice", mode])
        owned(
            machines,
            case(
                action=action,
                flags=0x40 if drawn else 0,
                named=named,
                loops=loops,
                duration=duration,
                clip=71,
                frame=middle + delta,
            ),
            action=(0x100 if action == 0x700 else 0) if loops else action,
            mode=1 if loops else 0,
            calls=calls,
        )
        count += 1
    for table, clip, frame in (
        ([(70, 7), (70, 9), (-1, 0)], 70, 7),
        ([(-2, 9), (70, 7), (-1, 0)], 70, 7),
        ([(-1, 0)], 70, 10),
    ):
        owned(
            machines,
            case(table=table, clip=clip, frame=frame),
            calls=[["weapon", 0], ["voice", 0]],
        )
        count += 1
    owned(
        machines,
        case(frame=7, named=False, weapon_name=123, weapon_loops=-1),
        action=0x100,
        calls=[["weapon", 0], ["voice", 0]],
    )
    owned(machines, case(frame=7, weapon_name=0), calls=[["weapon", 0]])
    return count + 2


def check_retail_weapon_frames(machines):
    load_campaign_data(machines)
    before = get(machines[0], TABLE, 23 * 4)
    rows = list(struct.iter_unpack("<hh", before))
    if rows[-1] != (-1, 0) or len({motion for motion, _ in rows}) != 23:
        raise ValueError("retail weapon frame kinds/sentinel differ")
    checked = 0
    for clip, frame in [*rows[:-1], (0, 10)]:
        for action, named, delta in itertools.product(
            (0x700, 0x701), (False, True), (-1, 0, 1)
        ):
            mode = action - 0x700
            calls = [["weapon", mode]] if delta == 0 else []
            if delta == 0 and named:
                calls.append(["voice", mode])
            owned(
                machines,
                case(
                    action=action,
                    flags=0x40 if mode else 0,
                    named=named,
                    duration=31,
                    clip=clip,
                    frame=frame + delta,
                    table=rows,
                ),
                calls=calls,
            )
            if any(get(machine, TABLE, len(before)) != before for machine in machines):
                raise ValueError("weapon transition changed its timing table")
            checked += 1
    return checked


def check_falling(machines):
    count = 0
    for kind, loops, last_y in itertools.product(
        range(0, 256, 16), (-1, 0, 1), (399, 400)
    ):
        hard = kind not in (0xE0, 0xF0) and (kind not in (0, 0x40, 0x50) or loops != 0)
        impact = hard and last_y == 400
        owned(
            machines,
            case(action=0x702, kind=kind, loops=loops, last_y=last_y),
            action=0xA24 if impact else 0x703,
            random=int(impact),
            frame=-5 if impact else 1,
            velocity=[108, -456, 691],
        )
        count += 1
    for health, expected in (
        (-32768, 32758),
        (-1, 0),
        (0, 0),
        (5, 0),
        (10, 0),
        (11, 1),
        (32767, 32757),
    ):
        for player in (False, True):
            dead = expected == 0
            owned(
                machines,
                case(
                    action=0x702,
                    kind=0x70,
                    last_y=400,
                    difficulty=1,
                    health=health,
                    player=player,
                ),
                health=expected,
                action=0xB00 if dead else 0xA24,
                random=0 if dead else 1,
                calls=[] if player else [["health"]],
            )
            count += 1
    for last_y, difficulty, health, damage in (
        (99, 0, 50, False),
        (100, 0, 50, True),
        (100, 3, 50, False),
        (0, 3, 0, True),
        (-32768, 1, 0, True),
        (100, 1, 5, True),
    ):
        owned(
            machines,
            case(
                action=0x702,
                last_y=400,
                floor_changes=dict(last_y=last_y, difficulty=difficulty, health=health),
            ),
            action=0xA24 if damage else 0x703,
            frame=-5 if damage else 1,
            random=int(damage),
        )
        count += 1
    owned(
        machines,
        case(
            action=0x702,
            kind=0x70,
            last_y=400,
            difficulty=1,
            player=False,
            display_health=0,
        ),
        action=0xB00,
        health=0,
        random=0,
    )
    count += 1
    for height, ground, flags, held in itertools.product(
        (-32768, 0, 32767),
        (-32768, -1, 0, 32767, 32768),
        (0, 0x10000),
        (0, 0x8000),
    ):
        landed = flags != 0 or ground <= height
        owned(
            machines,
            case(action=0x702, height=height, ground=ground, flags=flags, input=held),
            action=0x703 if landed else (0x900 if held else 0x702),
            calls=[["attack"]] if held and not landed else [],
        )
        count += 1
    for velocity in ((-32768, 32767, -1), (32767, -32768, 0), (-9, 1, 9)):
        owned(
            machines,
            case(action=0x702, ground=1601, velocity=list(velocity)),
            velocity=[
                velocity[0] - (velocity[0] >> 3),
                velocity[1],
                velocity[2] - (velocity[2] >> 3),
            ],
        )
        count += 1
    return count


def check_landing(machines):
    count = 0
    for blocked, water, loops in itertools.product(range(16), (-1, 0, 3), (-1, 0, 1)):
        owned(
            machines,
            case(action=0x703, blocked=blocked, water=water, loops=loops),
            velocity=[0, 0, 592] if blocked else [93, -456, 592],
            mask=0xFFFFFFFF,
            rotation=[0, 0, 0],
            calls=[["rumble", 2, 1]]
            + ([["dust", 0], ["voice", 23]] if water == -1 else [["splash", 1]]),
        )
        count += 1
    for frame, loops, camera, camera_actor, held, previous in itertools.product(
        (0, 2),
        (-1, 0, 1),
        (19, 0x10013),
        (False, True),
        (0, 0x800, 0x4000, 0x4800),
        (0, 0x4000),
    ):
        flip = held == 0x4800 and previous == 0
        owned(
            machines,
            case(
                action=0x703,
                frame=frame,
                loops=loops,
                camera=camera,
                camera_actor=camera_actor,
                input=held,
                previous=previous,
            ),
            action=0x220
            if flip
            else (0x200 if held & 0x800 else 0)
            if loops > 0
            else 0x703,
            camera_word=0 if loops > 0 and camera_actor and camera == 19 else camera,
            calls=[],
        )
        count += 1
    for changes, calls, action in (
        ({"frame": 2}, [["rumble", 2, 1]], 0x703),
        ({"water": 2}, [["rumble", 2, 1], ["splash", 1]], 0x703),
        ({"input": 0x4800}, [["rumble", 2, 1], ["dust", 0], ["voice", 23]], 0x220),
    ):
        owned(
            machines,
            case(action=0x703, rumble_changes=changes),
            action=action,
            calls=calls,
        )
        count += 1
    row = case(action=0x703, frame=0, blocked=12, position=[0x7FFFFFFF, 0, -0x80000000])
    result = owned(machines, row)
    dx, dz = read(machines[0], 0x8008359C + 12 * 4, "<2h")
    if result["position"] != [
        signed(0x7FFFFFFF + dx * 100),
        0,
        signed(-0x80000000 + dz * 100),
    ]:
        raise ValueError("blocked landing lost wrapped escape displacement")
    return count + 1


def check_recovery(machines):
    count = 0
    for action, request, frame, loops in itertools.product(
        (0x707, 0x708, 0x709, 0x70D),
        (0x707, 0x708, 0x709, 0x70D),
        (0, 1, 2),
        (-1, 0, 1),
    ):
        voice = {0x707: 6, 0x709: 8, 0x70D: 12}.get(request)
        owned(
            machines,
            case(action=action, request=request, frame=frame, loops=loops),
            calls=[["voice", voice]] if frame == 1 and voice is not None else [],
            action=request
            if frame == 1 or loops <= 0
            else (0x700 if request == 0x709 else 0),
        )
        count += 1
    for seed, voice in ((1, 11), (3, 10)):
        owned(
            machines,
            case(action=0x70D, player=False, player_dead=True, seed=seed),
            calls=[["voice", voice]],
            random=1,
        )
        count += 1
    for action, frame, loops, held in itertools.product(
        (0x70A, 0x70C, 0x70F),
        (0, 1, 2),
        (-1, 0, 1),
        (0, 0x8000),
    ):
        result = owned(
            machines, case(action=action, frame=frame, loops=loops, input=held)
        )
        stopped = (loops > 0) if action == 0x70C else frame == 1
        if result["velocity"] != ([0, -456, 0] if stopped else [123, -456, 789]):
            raise ValueError("recovery stopped the wrong velocity components")
        if action == 0x70C:
            expected = (
                (-1, frame, action)
                if loops > 0
                else (loops, -10, 0xA26)
                if held
                else (loops, frame, action)
            )
            if (result["loops"], result["frame"], result["action"]) != expected:
                raise ValueError("recovery input/loop precedence changed")
        count += 1
    for action in (
        -32768,
        -1,
        0,
        0x6FF,
        0x704,
        0x705,
        0x706,
        0x70B,
        0x70E,
        0x710,
        32767,
    ):
        owned(
            machines,
            case(action=action, input=0xFFFF, loops=1),
            action=action,
            calls=[],
            velocity=[123, -456, 789],
            frame=1,
            mode=0,
        )
        count += 1
    for yaw, direction in (
        (0, [0, 0, -4]),
        (1024, [-4, 0, 0]),
        (2048, [0, 0, 4]),
        (3072, [4, 0, 0]),
    ):
        for collision, frame, loops in itertools.product(
            (-1, 0, 1, 3), (19, 20, 21), (0, 1)
        ):
            owned(
                machines,
                case(
                    action=0x70D,
                    clip=0x121,
                    frame=frame,
                    loops=loops,
                    collision=collision,
                    rotation=[17, yaw, 29],
                ),
                owner=frame == 20,
                calls=[["attachment", 2, [-11, 22, -33]], ["throw", direction]]
                if frame == 20
                else [],
            )
            count += 1
    return count


def check_floor(machines):
    count = 0
    for material, flags in itertools.product(
        (0, 0x1FF, 0x200, 0x2FF, 0x300, 0x3FF, 0x400, 0xFFFF), (0, 0x20000)
    ):
        enabled = flags != 0 and material & 0xF00 not in (0x200, 0x300)
        owned(
            machines,
            case(op="floor", material=material, flags=flags, heights=[0, 0]),
            calls=[["point"], ["publish"]] if enabled else [],
            rotation=[17, 0, 29],
        )
        count += 1
    for front, back in itertools.product(
        (MISSING, -1, 0, 1, 500, 999, 1000, 1001, 1500, 0x7FFFFFFF), repeat=2
    ):
        owned(
            machines,
            case(op="floor", flags=0x20000, heights=[front, back]),
            calls=[["point"]] if MISSING in (front, back) else [["point"], ["publish"]],
        )
        machine = machines[0]
        if machine.queries != [[0, -1000, -1000, 1], [0, -1000, 1000, 1]]:
            raise ValueError(
                "floor alignment changed query order, spacing or surface mode"
            )
        pitches = [e for e in machine.events if e[0] == "pitch"]
        expected = []
        if MISSING not in (front, back):
            if 0 < front <= 1000 and back <= 1500 - front:
                expected = [["pitch", front, 1000]]
            elif 0 < back <= 1000 and front <= 1500 - back:
                expected = [["pitch", back, 1000]]
        if pitches != expected:
            raise ValueError(
                "floor pitch bounds or front-before-back precedence changed"
            )
        count += 1
    for heights, pitch in (
        ([1000, 500], 512),
        ([500, 1000], 302),
        ([0, 1000], -512),
        ([1001, 1001], 17),
    ):
        owned(
            machines,
            case(op="floor", flags=0x20000, heights=heights),
            rotation=[pitch, 0, 29],
        )
        count += 1
    owned(
        machines,
        case(
            op="floor", flags=0x20000, heights=[2000, 1000], query_root=[40, 1000, 50]
        ),
        rotation=[512, 0, 29],
    )
    if machines[0].queries != [[0, -1000, -1000, 1], [40, 0, 1050, 1]]:
        raise ValueError("floor alignment cached root coordinates across queries")
    return count + 1


def replay(machines, directory, volume):
    registries = load_actor_motions(machines, directory, CLIPS)
    definitions = json.loads((directory / "jp-characters.json").read_text())
    weapons = {}
    location = 0x80081E5C
    while read(machines[0], location, "<h")[0] != -1:
        weapons.setdefault(read(machines[0], location, "<h")[0], location)
        location += 36
    by_kind = {d["kind"]: weapons[int(d["fields"][3], 16) & 65535] for d in definitions}
    files = volume_files(File(volume))
    map_id, ids, counts = None, None, Counter()
    with (directory / "jp-special-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
            result = run(
                machines, row, registries[row["kind"]], by_kind[row["kind"]], ids
            )
            expected = row["expected"]
            assert_record(
                {key: result[key] for key in expected},
                expected,
                f"JP transitions/floor {map_id}:{counts[(map_id, row['op'])]}",
            )
            counts[(map_id, row["op"])] += 1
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
        raise ValueError("run the exact GAME.EXE build before transition checks")
    machines = [TransitionMachine(original), TransitionMachine(rebuilt)]
    for name, check in (
        ("weapon timing", check_weapons),
        ("retail weapon timing", check_retail_weapon_frames),
        ("falling", check_falling),
        ("landing", check_landing),
        ("recovery/spit", check_recovery),
        ("floor alignment", check_floor),
    ):
        print(
            f"Transitions {name}: {check(machines)} owned cases pass original/rebuilt instructions",
            flush=True,
        )
    if args.private:
        counts = replay(machines, args.private, args.volume)
        for op in ("control", "floor"):
            selected = {m: count for (m, kind), count in counts.items() if kind == op}
            print(
                f"Existing JP {op} oracle: {sum(selected.values())} records across {len(selected)} maps pass",
                flush=True,
            )


if __name__ == "__main__":
    main()
