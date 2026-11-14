#!/usr/bin/env python3
"""Compare damage instructions with retail and the existing private JP oracle.

Motion selection, terrain, direction, velocity and RNG execute normally in
private replay. Root publication, effects, feedback and defeat handling retain
the existing oracle's supplied boundaries. These are instruction fixtures,
not ordinary-play validation.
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
    MOTION_GLOBAL,
    PLAYER,
    POSITION_GLOBAL,
    ROTATION_GLOBAL,
    STATS_GLOBAL,
    TANGENTS,
    VELOCITY_GLOBAL,
    load_actor_motions,
)
from check_actor_physics import CONTACT_DISTANCE, MAP, TERRAIN, load_map
from check_actor_recovery import ACTION, CURRENT_MAP, INPUT, SPEED
from check_actor_setup import COLLISIONS, read, write
from check_geometry import MOVE_SPEED, ROOT, Machine, short
from check_graphics import get, put
from disc import File, volume_files

DAMAGE, STEALTH = 0x800202BC, 0x800200D4
VOICE, SOUND, RUMBLE = 0x8001EC68, 0x8001ECB4, 0x8001FCBC
DROP, HIDE, CONTACTS, GRIP = 0x8005B774, 0x80053560, 0x8001FA14, 0x8001FBA8
ADVANCE, SPARKS, BURN, CONTACT = 0x8001ACDC, 0x8003EB88, 0x8003F580, 0x8002EDC4
ALERT, DEFEAT, HEAL, REVIVE = 0x80031574, 0x8002D4F8, 0x8003F2C4, 0x8005A21C
HEALTH, MUSIC, TRACK, BLOOD = 0x80062264, 0x80016B9C, 0x80016C68, 0x80042104
WORLD_POINT, RANDOM, RAY = 0x8002F05C, 0x8007FA40, 0x8002E654
STORY, CAMERA, FOCUS, DIFFICULTY = 0x8008E9C8, 0x8008EBC8, 0x8008E7FC, 0x8008E82E
WATER, DEATH_MODE, SEED, ATTACKS_GLOBAL = (
    0x8008EACC,
    0x8008EB66,
    0x800D05E0,
    0x800D74E0,
)
ACTOR, POSITION, ROTATION, MODEL = 0x801C0000, 0x801C1000, 0x801C1020, 0x801C2000
ATTACKER, ATTACKER_POSITION, ATTACKER_ROTATION = 0x801D0000, 0x801D1000, 0x801D1020
CLIPS, ATTACKS, POINT, STATS = 0x80160000, 0x80190000, 0x801E0000, 0x801E1000
STACK = 0x801FF000
SAVED = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]
POINTER_IDS = {0: None, ACTOR: 5, ATTACKER: 8}


def who(pointer):
    return {0: None, ACTOR: "victim", ATTACKER: "attacker"}[pointer]


class DamageMachine(Machine):
    def __init__(self, image):
        super().__init__(image)
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.row = {}
        self.calls = []
        self.events = []
        self.random = 0
        for address in (
            COMMIT_ROOT,
            VOICE,
            TANGENTS,
            HIDE,
            DROP,
            CONTACTS,
            GRIP,
            ADVANCE,
            SPARKS,
            BURN,
            CONTACT,
            ALERT,
            DEFEAT,
            HEAL,
            REVIVE,
            HEALTH,
            MUSIC,
            TRACK,
            SOUND,
            BLOOD,
            RUMBLE,
            WORLD_POINT,
            RANDOM,
            CHANGE,
            MOVE_SPEED,
            STEALTH,
            RAY,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        if address == RANDOM:
            self.random += 1
            self.events.append(("random",))
            return
        if address == CHANGE:
            self.events.append(("change", short(args[0]), short(args[1])))
            return
        if address == MOVE_SPEED:
            self.events.append(("move", args[0], *map(short, args[1:])))
            return
        if address == STEALTH:
            self.events.append(("stealth", args[0]))
            return
        if address == RAY:
            self.events.append(
                (
                    "ray",
                    read(self, args[0], "<3i"),
                    read(self, args[1], "<3h"),
                    short(args[2]),
                )
            )
            if "ray" not in self.row:
                return
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.row["ray"])
        elif address == COMMIT_ROOT:
            self.calls.append(["root"])
            write(self, POSITION, "<i", self.row["published"][0])
            write(self, POSITION + 8, "<i", self.row["published"][2])
        elif address == TANGENTS:
            self.events.append(("tangents", args[0]))
        elif address == HIDE:
            self.calls.append(["hide"])
        elif address == DROP:
            self.calls.append(["drop", args[2]])
            self.events.append(("drop", *args[:3]))
        elif address == CONTACTS:
            self.calls.append(["contacts", args[1]])
            self.events.append(("contacts", *args[:2]))
        elif address == GRIP:
            self.calls.append(["grip", *args[:3]])
        elif address == ADVANCE:
            self.calls.append(["advance", args[1]])
            self.events.append(("advance", *args[:2]))
            if read(self, ACTOR + 0x7C, "<h")[0] >= 0:
                write(
                    self,
                    ACTOR + 0x7A,
                    "<h",
                    short(read(self, ACTOR + 0x7A, "<h")[0] + 1),
                )
        elif address == CONTACT:
            self.calls.append(["contact"])
            self.events.append(("contact", *args[:2]))
            write(self, CONTACT_DISTANCE, "<3h", *self.row["delta"])
        elif address in (SPARKS, BLOOD):
            self.calls.append(
                [
                    "sparks" if address == SPARKS else "blood",
                    list(read(self, args[0], "<3i")),
                    args[1] if address == SPARKS else short(args[1]),
                ]
            )
        elif address == WORLD_POINT:
            self.calls.append(["point", (args[0] - MODEL - 0x5C) // 0x58])
            self.events.append(("point", *args[:2]))
            cpu.reg_write(mips.UC_MIPS_REG_V0, POINT)
        elif address == MUSIC:
            self.events.append(("load_music", *args[:2]))
        elif address in (VOICE, RUMBLE):
            self.calls.append(
                [
                    "voice" if address == VOICE else "rumble",
                    who(args[0]),
                    *args[1 : 2 if address == VOICE else 3],
                ]
            )
        elif address in (DEFEAT, REVIVE):
            self.calls.append(["kill" if address == DEFEAT else "revive", who(args[1])])
            self.events.append((address, *args[:2]))
        elif address in (BURN, HEAL, SOUND):
            self.calls.append(
                [{BURN: "burn", HEAL: "heal", SOUND: "sound"}[address], args[1]]
            )
            self.events.append((address, *args[:2]))
        elif address == TRACK:
            self.calls.append(["music", args[0]])
        elif address == HEALTH:
            self.calls.append(["health"])
            self.events.append(("health", args[0]))
        else:
            self.calls.append([{ALERT: "alert"}[address]])
        self.events.append(("boundary", len(self.calls)))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine):
    for address, size in ((ACTOR, 0x4000), (ATTACKER, 0x1100), (STATS, 64)):
        put(machine, address - 8, b"\x69" * 8 + bytes(size) + b"\x96" * 8)
    for address, pointer in (
        (CURRENT, ACTOR),
        (POSITION_GLOBAL, POSITION),
        (MOTION_GLOBAL, ACTOR + 0x78),
        (ROTATION_GLOBAL, ROTATION),
        (VELOCITY_GLOBAL, ACTOR + 0x34),
        (STATS_GLOBAL, STATS),
        (ATTACKS_GLOBAL, ATTACKS),
        (ACTOR + 0x2C, POSITION),
        (ACTOR + 0x30, ROTATION),
        (ACTOR + 0x60, MODEL),
        (ACTOR + 0x88, MODEL),
        (ACTOR + 0x90, MODEL + 0x1800),
        (MODEL, MODEL + 0x1000),
        (ATTACKER + 0x2C, ATTACKER_POSITION),
        (ATTACKER + 0x30, ATTACKER_ROTATION),
    ):
        write(machine, address, "<I", pointer)
    write(machine, MODEL + 0x1006, "<h", 20)
    write(machine, POSITION + 12, "<i", -1234567)
    write(machine, ROTATION + 6, "<h", 0x1234)
    write(machine, ACTOR + 0x3A, "<h", 0x2345)
    write(machine, POINT + 12, "<i", -7654321)


def prepare(machine, row, registry):
    machine.row = row
    machine.calls.clear()
    machine.events.clear()
    machine.random = 0
    write(machine, ACTOR, "<I4B", row["flags"], row["kind"], row["action"] >> 8, 1, 100)
    write(machine, ACTOR + 8, "<2h", row["health"], row["max_health"])
    write(machine, ACTOR + 0xE, "<h", row["height"])
    write(machine, ACTOR + 0x12, "<h", row["skill"])
    write(machine, ACTOR + 0x1B, "<B", row["active"])
    write(machine, ACTOR + 0x5C, "<I", ATTACKER)
    write(machine, POSITION, "<3i", *row["position"])
    write(machine, ROTATION, "<3h", *row["rotation"])
    write(machine, POINT, "<3i", *row["point"])
    write(machine, MODEL + 0xAC, "<3h", 10, row["root_yaw"], 20)
    write(machine, MODEL + 0x74, "<3i", 111, 222, 333)
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, ACTOR + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    write(machine, ACTOR + 0x80, "<3I", 0x12345, CLIPS + row["clip"] * 128, MODEL)
    write(machine, ACTOR + 0x8C, "<I", registry)
    write(machine, ACTOR + 0xE0, "<I", 0 if row["controls"] else 0x800328C4)
    write(
        machine,
        PLAYER,
        "<I",
        ACTOR if row["player"] else ATTACKER if row["attacker_player"] else 0,
    )
    write(
        machine,
        INPUT,
        "<H2h",
        row["input"],
        row.get("request", row["action"]),
        row.get("speed", 0),
    )
    write(machine, DIFFICULTY, "<h", row["difficulty"])
    write(machine, CURRENT_MAP, "<h", row["map"])
    write(machine, ACTOR + 0x110, "<iH", row["ground"], row["material"])
    write(machine, WATER, "<i", row["water"])
    write(machine, SEED, "<I", row["seed"])
    write(machine, ACTOR + 0x150, "<21B", *row["counts"], row["resurrections"])
    write(machine, ATTACKER + 4, "<2B", 0, 9 if row["attacking"] else 1)
    write(machine, ATTACKER + 8, "<h", row["attacker_health"])
    write(machine, ATTACKER + 0x7C, "<h", 0)
    write(machine, ATTACKER + 0x18, "<B", row["attack"])
    write(machine, ATTACKER_POSITION, "<3i", *row["attacker_position"])
    write(machine, 0x800107BE, "<H", 2 if row["armor"] else 0)
    write(machine, 0x80010008, "<I", 0x80 if row["drain"] else 0)
    write(machine, STATS + 8, "<B", row.get("drain_uses", 0))
    write(machine, CAMERA, "<i", row["camera"])
    write(machine, FOCUS, "<I", 0)
    write(machine, DEATH_MODE, "<h", 0 if row["music"] else 1)
    write(machine, COLLISIONS + 4, "<3i", *row["body"])
    write(machine, COLLISIONS + 0x34, "<3i", *row["contact"])
    write(
        machine,
        COLLISIONS + 0x4A,
        "<H",
        0x4000 if row["hit"] == -1 else 0x1000 | row["hit"],
    )
    write(
        machine,
        COLLISIONS + 0x54,
        "<I",
        ACTOR if row.get("self_hit") else ATTACKER if row["owner"] else 0,
    )
    put(machine, TERRAIN, bytes(28))
    write(machine, TERRAIN, "<I", MAP)
    write(machine, STORY, "<h", row["story"])
    write(machine, STORY + 4, "<i", row.get("story_damage", 0))


def invoke(machine, row, ids, registry):
    prepare(machine, row, registry)
    saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
    for register, value in zip(SAVED, saved):
        machine.cpu.reg_write(register, value)
    machine.call(DAMAGE, instruction_limit=2000000)
    if (
        machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != STACK
        or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != 0x8008E464
        or [machine.cpu.reg_read(register) for register in SAVED] != saved
    ):
        raise ValueError("damage routine failed to restore stack or saved registers")
    current, last = (
        read(machine, TERRAIN + 12, "<I")[0],
        read(machine, TERRAIN + 8, "<I")[0],
    )
    actual = dict(
        action=read(machine, ACTION, "<h")[0],
        mode=read(machine, SPEED, "<h")[0],
        health=read(machine, ACTOR + 8, "<h")[0],
        flags=read(machine, ACTOR, "<I")[0],
        position=list(read(machine, POSITION, "<3i")),
        velocity=list(read(machine, ACTOR + 0x34, "<3h")),
        rotation=list(read(machine, ROTATION, "<3h")),
        root_rotation=list(read(machine, MODEL + 0xAC, "<3h")),
        mask=read(machine, ACTOR + 0x80, "<I")[0],
        motion=read(machine, ACTOR + 0x78, "<h")[0],
        clip=read(machine, read(machine, ACTOR + 0x84, "<I")[0], "<h")[0],
        frame=read(machine, ACTOR + 0x7A, "<h")[0],
        loops=read(machine, ACTOR + 0x7C, "<h")[0],
        state=read(machine, ACTOR + 5, "<B")[0],
        seed=read(machine, SEED, "<I")[0],
        target=POINTER_IDS[read(machine, ACTOR + 0x5C, "<I")[0]],
        focus=POINTER_IDS[read(machine, FOCUS, "<I")[0]],
        camera=read(machine, CAMERA, "<h")[0],
        hit_disabled=bool(read(machine, COLLISIONS + 0x4A, "<H")[0] & 0x8000),
        attacker_health=read(machine, ATTACKER + 8, "<h")[0],
        attacker_recoil=read(machine, ATTACKER + 0x7C, "<h")[0],
        counts=list(read(machine, ACTOR + 0x150, "<20B")),
        resurrections=read(machine, ACTOR + 0x164, "<B")[0],
        story=bool(read(machine, STORY, "<h")[0]),
        story_damage=read(machine, STORY + 4, "<i")[0],
        drain_uses=read(machine, STATS + 8, "<B")[0],
        current=ids[current],
        last=ids[last],
        material=read(machine, TERRAIN + 16, "<H")[0],
        index=read(machine, TERRAIN + 24, "<H")[0],
        calls=machine.calls[:],
        random=machine.random,
    )
    return actual, {
        "victim": get(machine, ACTOR - 8, 0x4010),
        "attacker": get(machine, ATTACKER - 8, 0x1110),
        "stats": get(machine, STATS - 8, 80),
        "context": get(machine, CURRENT, 80),
        "terrain": get(machine, TERRAIN, 28),
        "collisions": get(machine, COLLISIONS, 96),
        "camera": get(machine, CAMERA, 4),
        "story": get(machine, STORY, 8),
        "events": machine.events[:],
    }


def differences(first, second):
    return {
        key: (value, second[key])
        for key, value in first.items()
        if value != second[key]
    }


def run(machines, row, ids, registry):
    original, rebuilt = [invoke(machine, row, ids, registry) for machine in machines]
    if original != rebuilt:
        fields = differences(original[0], rebuilt[0])
        state = differences(original[1], rebuilt[1])
        details = {
            key: [(i, a, b) for i, (a, b) in enumerate(zip(*values)) if a != b][:12]
            if isinstance(values[0], bytes)
            else values
            for key, values in state.items()
        }
        raise ValueError(
            f"damage original/rebuilt differs: {row}; fields={fields}; state={details}"
        )
    return original[0]


REGISTRY = 0x80188000


def damage_case(**changes):
    return (
        dict(
            map=2,
            kind=0x20,
            clip=0,
            action=0x100,
            frame=0,
            loops=0,
            position=[0, 0, 0],
            rotation=[17, 0, 23],
            height=1600,
            flags=0x40,
            velocity=[113, -99, -317],
            input=0,
            player=True,
            controls=True,
            seed=12345,
            health=100,
            max_health=100,
            difficulty=3,
            skill=0,
            ground=0,
            material=0,
            water=-1,
            root_yaw=0,
            point=[127, -551, 193],
            published=[0, 0, 0],
            hit=4,
            owner=False,
            attacker_position=[0, 0, -100],
            delta=[0, 0, -100],
            attacker_player=False,
            attack=0,
            power=15,
            attacker_health=100,
            attacking=False,
            armor=False,
            drain=False,
            resurrections=0,
            counts=list(range(20)),
            body=[10, -500, -20],
            contact=[20, -600, 30],
            camera=6,
            story=False,
            music=False,
            active=7,
            ray=0,
        )
        | changes
    )


def owned(machines, row, **expected):
    actions = (
        [0, 0x100, 0x104, 0x110, 0x501, 0x916]
        + list(range(0xA00, 0xA27))
        + list(range(0xB00, 0xB0B))
    )
    for machine in machines:
        initialize(machine)
        for index, action in enumerate(actions):
            clip = CLIPS + (index + 1) * 128
            write(machine, clip, "<6h", index + 1, 60, 0, 4, 79, -13)
        selected = [
            action for action in actions if action not in row.get("missing", ())
        ]
        for index, action in enumerate(selected):
            identity = actions.index(action) + 1
            write(
                machine,
                REGISTRY + index * 8,
                "<2hI",
                action,
                identity,
                CLIPS + identity * 128,
            )
        write(machine, REGISTRY + len(selected) * 8, "<2hI", -1, -1, 0)
        write(machine, 0x8008E4F8, "<I", 0)
        write(machine, CLIPS, "<6h", 0, row.get("duration", 60), 0, 4, 79, -13)
        put(machine, ATTACKS, bytes(4096))
        write(machine, ATTACKS + row["attack"] * 16 + 2, "<B", row["power"])
    actual = run(machines, row, {0: None}, REGISTRY)
    if {key: actual[key] for key in expected} != expected:
        raise ValueError(
            f"damage edge differs: {row}; expected={expected}; actual={actual}"
        )
    for machine in machines:
        if (
            get(machine, ACTOR - 8, 8) != b"\x69" * 8
            or get(machine, ACTOR + 0x4000, 8) != b"\x96" * 8
            or get(machine, ATTACKER - 8, 8) != b"\x69" * 8
            or get(machine, ATTACKER + 0x1100, 8) != b"\x96" * 8
            or read(machine, POSITION + 12, "<i")[0] != -1234567
            or read(machine, ROTATION + 6, "<h")[0] != 0x1234
            or read(machine, ACTOR + 0x3A, "<h")[0] != 0x2345
        ):
            raise ValueError("damage operation changed guards or vector pads")
    return actual


def check_stealth(machines):
    count = 0
    for kind, health, flags in itertools.product(
        range(256), (-32768, 0, 1, 32767), (0, 0x40)
    ):
        expected = int(kind >> 4 not in (0, 1, 6, 14, 15) and health > 0 and not flags)
        for machine in machines:
            initialize(machine)
            write(machine, ACTOR, "<IB", flags, kind)
            write(machine, ACTOR + 8, "<h", health)
            before = get(machine, ACTOR - 8, 0x4010)
            if (
                machine.call(STEALTH, ACTOR) != expected
                or get(machine, ACTOR - 8, 0x4010) != before
            ):
                raise ValueError(f"stealth eligibility changed: {kind, health, flags}")
        count += 1
    return count


def check_damage(machines):
    count = 0
    for request, player in itertools.product(
        (0xA22, 0xA23, 0xA24, 0xA25, 0xA26, 0xA27, -32768, 32767), (False, True)
    ):
        blocked = 0xA23 <= request < 0xA26 or request == 0xA26 and player
        owned(
            machines,
            damage_case(hit=63, request=request, player=player, speed=-17),
            action=request,
            mode=-17,
            health=100,
            random=0,
            mask=0x12345 if blocked else 0xFFFFFFFF,
            calls=[] if blocked else [["contacts", 1]],
            rotation=[17, 0, 23] if blocked else [0, 0, 0],
            target=8 if blocked or not player else None,
        )
        count += 1
    for health in (-32768, -1, 0, 32767):
        owned(
            machines,
            damage_case(health=health),
            health=health,
            calls=[],
            mask=0x12345,
            target=8,
        )
        count += 1
    for player in (False, True):
        owned(
            machines,
            damage_case(player=player, controls=False, hit=63),
            calls=[] if player else [["contacts", 1]],
            target=8,
        )
        count += 1
    for kind, slots in (
        (2, [0, 3, 1]),
        (0xED, [0, 3, 1]),
        (0xF5, [0, 3, 1]),
        (0xF1, [1, 4, 1]),
        (0x20, None),
    ):
        owned(
            machines,
            damage_case(kind=kind, flags=0x200000, hit=63),
            calls=([["grip", *slots]] if slots else []) + [["contacts", 1]],
        )
        count += 1
    for duration in (-32768, -1, 0, 1, 2, 41, 32767):
        threshold = int(duration * 2 / 3)
        for frame in (threshold - 1, threshold, threshold + 1):
            owned(
                machines,
                damage_case(action=0x809, duration=duration, frame=frame, hit=63),
                calls=([["drop", 7]] if frame < threshold else [])
                + [["hide"], ["contacts", 1]],
            )
            count += 1
    for hit, power in (
        (4, 15),
        (5, 3),
        (6, 30),
        (7, 35),
        (8, 1),
        (9, 25),
        (22, 5),
        (24, 10),
        (26, 5),
        (27, 10),
        (29, 20),
        (33, 5),
    ):
        for skill in (-32768, -1, 0, 1, 5, 32767):
            owned(
                machines,
                damage_case(hit=hit, skill=skill, flags=0x1040),
                health=100 - (power // 2 if skill else power),
                hit_disabled=False,
            )
            count += 1
    for frame, request in itertools.product((3, 4), (0xA00, 0xA13)):
        suppressed = frame < 4 and request != 0xA13
        owned(
            machines,
            damage_case(action=0xA00, request=request, frame=frame),
            health=100 if suppressed else 85,
            **({"calls": [["contacts", 1]]} if suppressed else {}),
        )
        count += 1
    for hit, action, flags in (
        (10, 0xA10, 0x240),
        (25, 0xA10, 0x240),
        (14, 0xA15, 0x440),
        (18, 0xA13, 0x840),
        (28, 0xA10, 0x140),
    ):
        actual = owned(
            machines,
            damage_case(hit=hit),
            health=100,
            action=action,
            mode=1,
            flags=flags,
            random=1,
        )
        if any(
            call[0] in ("contact", "root", "blood", "alert") for call in actual["calls"]
        ):
            raise ValueError("effect-only hit reached damage resolution")
        count += 1
    for water in (-1, 0, 3):
        actual = owned(
            machines,
            damage_case(hit=6, health=1, resurrections=2, water=water),
            health=0 if water == -1 else 100,
            resurrections=1,
            action=0x100,
        )
        expected_last = ["revive", None] if water == -1 else ["heal", 0]
        if actual["calls"][-2:] != [["kill", None], expected_last]:
            raise ValueError("resurrection did not follow defeat accounting")
        count += 1
    for story in (False, True):
        counts = [127, 128, 129, 255] * 5
        actual = owned(
            machines,
            damage_case(
                map=19,
                position=[-24123, 0, -29456],
                hit=7,
                story=story,
                counts=counts,
                resurrections=255,
            ),
            story=True,
            health=45 if story else 65,
            counts=[127] + ([0] * 19 if story else [(x * 2) & 255 for x in counts[1:]]),
            resurrections=0 if story else 254,
        )
        if sum(call == ["sound", 1] for call in actual["calls"]) != (
            0 if story else 20
        ):
            raise ValueError("map-19 inventory sound count differs")
        count += 1
    for armor, power, skill, difficulty in itertools.product(
        (False, True),
        (0, 1, 2, 3, 20, 21, 255),
        (-32768, -5, -4, -1, 0, 4, 5, 32767),
        (2, 3),
    ):
        scaled = (
            power // 3
            if armor
            else power - int(power * (skill - int(skill / 5) * 5) / 10)
            if difficulty != 3
            else power
        )
        owned(
            machines,
            damage_case(
                hit=-1,
                owner=True,
                armor=armor,
                power=power,
                skill=skill,
                difficulty=difficulty,
                health=1000,
                flags=0,
            ),
            health=1000 - scaled,
            hit_disabled=True,
            focus=5,
        )
        count += 1
    for delta, steps in (
        ([100, -100, 100], 1),
        ([101, 0, 0], 2),
        ([-101, 0, 0], 2),
        ([32767, -32768, 0], 512),
        ([65536, -65536, 0], 1),
    ):
        actual = owned(
            machines,
            damage_case(hit=-1, owner=True, attacker_position=delta, ray=MAP),
            health=100,
            focus=5,
            hit_disabled=False,
            position=[0, 0, 0],
            calls=[["contacts", 1]],
        )
        for machine in machines:
            rays = [event for event in machine.events if event[0] == "ray"]
            if len(rays) != 1 or rays[0][-1] != steps:
                raise ValueError(
                    f"short ray delta or step count differs: {delta}; {rays}"
                )
        count += 1
    for yaw in (-1280, -1279, -768, -767, 0, 767, 768, 1279, 1280):
        for hit in (4, -1):
            parries = abs(yaw) < (768 if hit == 4 else 1280)
            actual = owned(
                machines,
                damage_case(
                    hit=hit, owner=hit == -1, skill=5, seed=0, rotation=[17, yaw, 23]
                ),
                health=100 if parries else 93 if hit == 4 else 85,
                **(
                    dict(action=0x916, mode=0, loops=-15 if hit == 4 else -23, random=1)
                    if parries
                    else {}
                ),
            )
            if parries and actual["calls"][-1] != (
                ["voice", "victim", 3] if hit == 4 else ["rumble", "victim", 2, 2]
            ):
                raise ValueError("parry feedback/order differs")
            count += 1
    actual = owned(
        machines,
        damage_case(hit=4, skill=5, seed=0, missing=[0x916]),
        health=93,
        action=0xA00,
    )
    if any(call[0] == "advance" for call in actual["calls"]):
        raise ValueError("failed parry advanced an unavailable motion")
    count += 1
    for attacker_health in (5, 6):
        owned(
            machines,
            damage_case(
                hit=-1,
                owner=True,
                player=False,
                attacker_player=True,
                attacker_health=attacker_health,
                drain=True,
                drain_uses=255,
            ),
            health=85 if attacker_health == 5 else 0,
            attacker_health=5 if attacker_health == 5 else 1,
            drain_uses=255 if attacker_health == 5 else 0,
        )
        count += 1
    owned(
        machines,
        damage_case(hit=-1, owner=True, self_hit=True, flags=0),
        health=0,
        target=None,
        focus=5,
    )
    count += 1
    for kind, action in (
        (0x20, 0xB00),
        (0x70, 0xB00),
        (0x75, 0xB0A),
        (0xE5, 0xB00),
        (0x1A, 0xB00),
        (0x6B, 0xB00),
    ):
        for map_id in (2, 12):
            actual = owned(
                machines,
                damage_case(kind=kind, hit=4, health=1, map=map_id, music=True),
                health=0,
                action=action,
                mode=1,
            )
            if sum(call[0] == "blood" for call in actual["calls"]) != (
                0 if map_id == 12 else 2
            ):
                raise ValueError("map-12 blood suppression differs")
            if ["music", kind * 2 + 14] not in actual["calls"]:
                raise ValueError("player death track differs")
            count += 1
    for health, material, hit, flags, action in (
        (100, 0x300, 4, 0x40, 0xA04),
        (100, 0, 4, 0x40, 0xA16),
        (1, 0x300, 4, 0x40, 0xB00),
        (1, 0x300, 8, 0, 0xB08),
    ):
        owned(
            machines,
            damage_case(
                action=0x510, material=material, health=health, hit=hit, flags=flags
            ),
            action=action,
            mode=1,
        )
        count += 1
    for kind, action in (
        (0x20, 0xA21),
        (0x70, 0xA00),
        (0x75, 0xA00),
        (0xE5, 0xA00),
        (0x1A, 0xA00),
        (0x6B, 0xA00),
    ):
        owned(machines, damage_case(kind=kind, hit=6), action=action, health=70)
        count += 1
    owned(
        machines,
        damage_case(player=False, hit=29, story_damage=0x7FFFFFFF),
        story_damage=-2147483449,
        health=80,
    )
    count += 1
    return count


def replay_damage(machines, directory, volume):
    registries = load_actor_motions(machines, directory, CLIPS)
    attacks = (directory / "jp-attacks.bin").read_bytes()
    if len(attacks) > 0x10000:
        raise ValueError("attack data exceeds fixture reservation")
    for machine in machines:
        initialize(machine)
        put(machine, ATTACKS, attacks)
    files = volume_files(File(volume))
    map_id, ids, counts = None, None, Counter()
    with (directory / "jp-damage-oracle.jsonl").open() as records:
        for index, line in enumerate(records):
            row = json.loads(line)
            if attacks[row["attack"] * 16 + 2] != row["power"]:
                raise ValueError("attack power differs from saved JP record")
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
                if any(address >= CLIPS for address in ids):
                    raise ValueError("map nodes overlap motion-library reservation")
            actual = run(machines, row, ids, registries[row["kind"]])
            if actual != row["expected"]:
                raise ValueError(
                    f"saved JP damage record {index} differs: {differences(actual, row['expected'])}"
                )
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
        raise ValueError("run the exact GAME.EXE build before damage checks")
    machines = [DamageMachine(original), DamageMachine(rebuilt)]
    print(
        f"Stealth eligibility: {check_stealth(machines)} category, health and weapon cases pass original/rebuilt instructions",
        flush=True,
    )
    print(
        f"Actor damage: {check_damage(machines)} gate, item, armor, arithmetic and transition cases pass original/rebuilt instructions",
        flush=True,
    )
    if args.private:
        counts = replay_damage(machines, args.private, args.volume)
        print(
            f"Existing JP damage oracle: {sum(counts.values())} cases on {len(counts)} maps pass original/rebuilt instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
