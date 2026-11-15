#!/usr/bin/env python3
"""Check attack control against the saved JP combat, sequence and stealth records.

Motion selection, collision iteration, contacts, status, RNG and SDK math execute
directly except for the supplied boundaries explicitly retained by each oracle.
Sequence records stop before completion logic; other cases return through the ABI.
These are instruction fixtures, not ordinary-play validation.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_actions import (
    CHANGE,
    COMMIT_ROOT,
    CONTACTS,
    CURRENT,
    PLAYER,
    TANGENTS,
    WORLD_POINT,
    load_actor_motions,
)
from check_actor_equipment import ATTACK_POINTER, WEAPON_TABLE
from check_actor_input import assert_record as compare_record
from check_actor_ledge import ACTOR, CLIPS, MODEL, POSITION, ROTATION, initialize
from check_actor_recovery import ACTION, CURRENT_MAP, INPUT, RECOVER, SPEED
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read, write
from check_actor_thinking import DISABLED, SEED, ThinkingMachine
from check_geometry import DIRECTION, MOVE_SPEED, ROOT, short, signed
from check_graphics import get, put
from check_motion import SELECT

CONTROL, DRAFT = 0x8002A450, 0x801A0000
SEQUENCE, FINISH, EPILOGUE = 0x8002A980, 0x8002B47C, 0x8002B9F8
STATUS, FIND, VELOCITY = 0x8001FD24, 0x8001C4C8, 0x8001F564
VOICE, RUMBLE, GRIP = 0x8001EC68, 0x8001FCBC, 0x8001FBA8
TRAIL, END_TRAIL, SPARKS = 0x8003C848, 0x8003C888, 0x8003EB88
DISTANCE, MOVE_VECTOR, DIFFERENCE = 0x8002F428, 0x8002F374, 0x8002F5C4
ARROW, GUN, KUNAI, FIRE = 0x8005C304, 0x8005D1D4, 0x80053D64, 0x80056B10
RIPPLE, DUST, ALERT, FALL, TINT = (
    0x8004518C,
    0x8003DDEC,
    0x800315BC,
    0x80028704,
    0x8003B3DC,
)
STATUS_EFFECTS = (0x8002D4F8, 0x80016B9C, 0x80016C68, 0x80062264)
TRACKED, ORIGIN = 0x8008E7DC, 0x800C2FF8
ATTACKS, WEAPONS, SYNTH = 0x80190000, 0x80192000, 0x801B0000
TARGET, TARGET_POSITION, POINT, TRAILS = (
    0x801D0000,
    0x801D1000,
    0x801D2000,
    0x80150000,
)
FIELDS = {
    "flags": (ACTOR, "<I"),
    "health": (ACTOR + 8, "<h"),
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "motion": (ACTOR + 0x78, "<h"),
    "state": (ACTOR + 5, "<B"),
    "frame": (ACTOR + 0x7A, "<h"),
    "loops": (ACTOR + 0x7C, "<h"),
    "attack": (ACTOR + 0x18, "<B"),
    "yaw": (ROTATION + 2, "<h"),
    "root_yaw": (MODEL + 0xAE, "<h"),
    "velocity": (ACTOR + 0x34, "<3h"),
    "mask": (ACTOR + 0x80, "<I"),
    "seed": (SEED, "<I"),
    "arrow_slot": (ACTOR + 0x68, "<I"),
    "position": (POSITION, "<4i"),
    "rotation": (ROTATION, "<3h"),
    "root_rotation": (MODEL + 0xAC, "<3h"),
    "root_position": (MODEL + 0x74, "<3i"),
}


def assert_record(actual, expected, label):
    compare_record({key: actual[key] for key in expected}, expected, label)


def unique_marker(code, original, address, size):
    pattern = original[address - 0x80011800 : address - 0x80011800 + size]
    if code.count(pattern) != 1:
        raise ValueError(f"review attack fragment marker {address:#x}")
    return DRAFT + code.index(pattern)


class AttackMachine(ThinkingMachine):
    def __init__(self, image, entry=CONTROL, markers=(SEQUENCE, FINISH, EPILOGUE)):
        super().__init__(image)
        self.entry = entry
        self.sequence, self.finish, self.epilogue = markers
        self.row = {}
        self.calls, self.events = [], []
        self.counts = Counter()
        self.reached = False
        self.trail_parts = []
        for address in (
            self.sequence,
            self.finish,
            CHANGE,
            COMMIT_ROOT,
            CONTACTS,
            RECOVER,
            TANGENTS,
            WORLD_POINT,
            STATUS,
            FIND,
            VELOCITY,
            VOICE,
            RUMBLE,
            GRIP,
            TRAIL,
            END_TRAIL,
            SPARKS,
            DISTANCE,
            DIRECTION,
            MOVE_SPEED,
            MOVE_VECTOR,
            DIFFERENCE,
            ARROW,
            GUN,
            KUNAI,
            FIRE,
            RIPPLE,
            DUST,
            ALERT,
            FALL,
            TINT,
            *STATUS_EFFECTS,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def mutate(self, event):
        index = self.counts[event]
        self.counts[event] += 1
        for key in (event, f"{event}_{index}"):
            for address, fmt, values in self.row.get("patches", {}).get(key, []):
                write(self, address, fmt, *values)

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        mode, result, event = self.row.get("mode_name"), 0, None
        if address == self.sequence:
            self.reached = True
            update_trail_parts(self)
            if mode == "attack":
                write(self, ACTION, "<h", self.row["next"])
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.finish)
            return
        if address == self.finish:
            if mode == "sequence" or self.row.get("sequence_only"):
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.epilogue)
            return
        if address == DIFFERENCE:
            self.events.append([address, *args[:2]])
            return
        if address in (MOVE_SPEED, MOVE_VECTOR):
            self.events.append(
                [
                    address,
                    "direction" if address == MOVE_VECTOR else args[0],
                    *args[1:3],
                    args[3],
                ]
            )
            return
        if address == CHANGE:
            self.events.append(["change", short(args[0]), short(args[1])])
            if "change_reply" not in self.row:
                return
            result, event = self.row["change_reply"], "change"
        elif address == RECOVER:
            self.events.append(["recover"])
            if mode == "stealth":
                self.calls.append(["normal"])
            if "recover_request" not in self.row:
                return
            write(self, ACTION, "<2h", self.row["recover_request"], 1)
            event = "recover"
        elif address == CONTACTS:
            self.events.append(["contacts", args[0], short(args[1])])
            if mode != "stealth" and not self.row.get("supply_contacts"):
                return
            self.calls.append(["contacts", short(args[1])])
            event = "contacts"
        elif address == STATUS:
            self.events.append(["status_check"])
            if "status_reply" not in self.row:
                return
            result, event = self.row["status_reply"], "status_check"
        elif address == VELOCITY:
            self.events.append(["velocity", short(args[0])])
            if mode != "sequence" and not self.row.get("supply_velocity"):
                return
            event = "velocity"
        elif address == DIRECTION:
            self.events.append(["direction", *map(signed, args[:3])])
            if mode != "sequence" and "turn_reply" not in self.row:
                return
            result = self.row.get("turn_reply", 0)
        elif address == DISTANCE:
            self.events.append(["distance", *args[:2]])
            if mode != "sequence" and "distance_reply" not in self.row:
                return
            result = self.row.get("distance_reply", 1000)
        elif address == TANGENTS:
            return self.stub_return(cpu, 0)
        elif address == COMMIT_ROOT:
            self.calls.append(["root"])
            if mode == "stealth":
                x, _, z = self.row["published"]
                write(self, POSITION, "<i", x)
                write(self, POSITION + 8, "<i", z)
            event = "root"
        elif address == WORLD_POINT:
            self.events.append(["point", *args[:2]])
            result, event = POINT, "point"
        elif address == FIND:
            self.events.append(["find", args[0], signed(args[1])])
            result, event = TARGET if self.row["target"] is not None else 0, "find"
        elif address == VOICE:
            self.calls.append(["voice", short(args[1])])
            self.events.append(
                [
                    "voice_state",
                    read(self, ACTOR, "<I")[0],
                    list(read(self, COLLISIONS + 0x1A, "<H")),
                ]
            )
            event = "voice"
        elif address == RUMBLE:
            self.calls.append(["rumble", *map(short, args[1:3])])
            event = "rumble"
        elif address == GRIP:
            self.calls.append(["grip", *map(short, args[:3])])
            event = "grip"
        elif address == END_TRAIL:
            if args[1]:
                raise ValueError("attack unexpectedly appended a trail point")
            self.calls.append(["end", (args[0] - TRAILS) // 4])
            event = "end"
        elif address == TRAIL:
            slot = self.counts["trail"]
            part = self.trail_parts[slot] if slot < len(self.trail_parts) else -1
            self.calls.append(["trail", slot, part])
            result, event = TRAILS + slot * 4, "trail"
        elif address == SPARKS:
            other = cpu.reg_read(mips.UC_MIPS_REG_S0)
            # Owner attribution is recovered from the collision being marked;
            # the record's original S0 observation is cross-checked against it.
            if not COLLISIONS <= other < COLLISIONS + 3072 or (other - COLLISIONS) % 48:
                raise ValueError(
                    "review spark observation after draft register changes"
                )
            owner = (read(self, other + 0x24, "<I")[0] - ACTOR) // 0x200
            self.calls.append(["clash", owner, list(read(self, args[0], "<3i"))])
            event = "clash"
        elif address in (ARROW, GUN, KUNAI, FIRE):
            event = {ARROW: "arrow", GUN: "gun", KUNAI: "ice", FIRE: "fire"}[address]
            self.calls.append([event])
            vector = args[2] if address == GUN else args[1]
            self.events.append([event, args[0], list(read(self, vector, "<4i"))])
            if address == GUN:
                self.events.append(["gun_target", args[1]])
            result = 0x801D3000
        elif address in (RIPPLE, DUST, ALERT):
            event = {RIPPLE: "water", DUST: "dust", ALERT: "alert"}[address]
            self.calls.append([event, args[0] if address == ALERT else args[1]])
        elif address == FALL:
            self.calls.append(["special"])
            event = "special"
        elif address == TINT:
            self.calls.append(["tint", *args])
            event = "tint"
        elif address in STATUS_EFFECTS:
            self.calls.append(["status", STATUS_EFFECTS.index(address)])
        else:
            raise ValueError(f"unexpected attack boundary {address:#x}")
        if event:
            self.mutate(event)
        self.stub_return(cpu, result)

    def stub_return(self, cpu, result):
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def case(**changes):
    return (
        dict(
            kind=0,
            action=0x900,
            clip=70,
            frame=2,
            loops=0,
            flags=0x40,
            health=100,
            skill=3,
            input=0,
            previous=0,
            player=False,
            enabled=True,
            seed=1,
            yaw=0,
            root_yaw=0,
            velocity=[100, -200, 300],
            turn=32,
            ground=0,
            material=0,
            trails=0,
            target=[1000, -1000, 2000],
            attack=0,
            position=[0, -1000, 0],
            collision=[],
            definition=[70, 20, 0, 12, 5, 9, 6, 10, 0xFFFFFFFF],
        )
        | changes
    )


def prepare(machine, row, registry=0):
    initialize(machine)
    machine.row = row
    machine.calls.clear()
    machine.events.clear()
    machine.random.clear()
    machine.counts.clear()
    machine.reached = False
    put(machine, 0x801FEF00, b"\x69" * 256)
    put(machine, MODEL, bytes(0x2000))
    write(machine, MODEL, "<I", MODEL + 0x1000)
    write(machine, MODEL + 0x1006, "<h", row.get("parts", 20))
    for i in range(64):
        write(machine, MODEL + 0xB2 + i * 88, "<h", -1)
    put(machine, TARGET - 8, b"\x69" * 8 + bytes(360) + b"\x96" * 8)
    write(machine, TARGET + 0x2C, "<I", TARGET_POSITION)
    write(machine, TARGET + 0x5C, "<I", ACTOR if row.get("victim_target", True) else 0)
    write(machine, TARGET_POSITION, "<4i", *(row["target"] or [0, 0, 0]), 4567)
    write(machine, POINT, "<4i", *row.get("published", [0, 0, 0]), 12345)
    write(machine, ACTOR, "<I", row["flags"])
    write(machine, ACTOR + 4, "<2B", row["kind"], row.get("state", 9))
    write(machine, ACTOR + 8, "<h", row["health"])
    write(machine, ACTOR + 14, "<H", row.get("height", 1800) & 65535)
    write(machine, ACTOR + 18, "<2h", row["skill"], row["turn"])
    write(machine, ACTOR + 24, "<B", row["attack"])
    write(machine, ACTOR + 0x5C, "<I", TARGET if row["target"] is not None else 0)
    write(machine, ACTOR + 0xE0, "<I", DISABLED + 8 * row["enabled"])
    write(machine, ACTOR + 0xF2, "<H", row["previous"])
    write(machine, ACTOR + 0x110, "<iH", row["ground"], row["material"])
    write(machine, ACTOR + 0x11C, "<I", row.get("weapon", WEAPONS))
    write(
        machine, ACTOR + 0x64, "<5I", 0x11110000, 0x12345678, 0, 0x12345690, 0x22220000
    )
    write(
        machine,
        ACTOR + 0x140,
        "<4I",
        *(TRAILS + i * 4 if row["trails"] & (1 << i) else 0 for i in range(4)),
    )
    write(machine, ATTACK_POINTER, "<I", ATTACKS)
    if "definition" in row:
        motion, power, steer, combo, start, end, trail_start, trail_end, mask = row[
            "definition"
        ]
        put(machine, ATTACKS, bytes(16 * 300))
        write(
            machine,
            ATTACKS,
            "<h7B3xI",
            motion,
            power,
            steer,
            combo,
            start,
            end,
            trail_start,
            trail_end,
            mask,
        )
        write(machine, ATTACKS + 16, "<h", -1)
        for index, motion in enumerate(row.get("scan", [])):
            put(machine, ATTACKS + index * 16, bytes(16))
            write(machine, ATTACKS + index * 16, "<h", motion)
        put(machine, WEAPONS, bytes(36 * 16))
        for i, (kind, part, radius) in enumerate(
            row.get("weapons", [(0, 0, 10), (-1, 0, 0)])
        ):
            write(machine, WEAPONS + i * 36, "<h", kind)
            write(machine, WEAPONS + i * 36 + 14, "<h", part)
            write(machine, WEAPONS + i * 36 + 30, "<h", radius)
        clip = SYNTH
        put(machine, SYNTH, bytes(0x200))
        write(
            machine,
            clip,
            "<6h5I",
            row["clip"],
            row.get("duration", 30),
            1,
            row.get("blend", 10),
            30,
            0,
            clip + 96,
            clip + 104,
            0,
            0,
            0,
        )
        write(machine, clip + 104, "<4h", 0, row.get("start_yaw", 0), 0, 0)
        registry = SYNTH + 128
        for i, action in enumerate((0, 0x100, 0x200, 0x900, 0x901, 0xB00, -1)):
            write(machine, registry + i * 8, "<2hI", action, row["clip"], clip)
        write(machine, 0x8008E4F8, "<I", registry)
    else:
        clip = CLIPS + row["clip"] * 128
    write(
        machine,
        ACTOR + 0x78,
        "<4h5I",
        row["action"],
        row["frame"],
        row["loops"],
        20,
        row.get("mask", 0xFFFFFFFF),
        clip,
        MODEL,
        registry,
        MODEL + 0x1800,
    )
    if row.get("select_initial"):
        write(machine, ACTOR + 0x78, "<h", -2)
        machine.call(SELECT, ACTOR + 0x78, row["action"])
        write(machine, ACTOR + 0x7A, "<2h", row["frame"], row["loops"])
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, POSITION, "<4i", *row["position"], row.get("position_pad", -1234567))
    write(machine, ROTATION, "<3h", *row.get("rotation", [0, row["yaw"], 0]))
    write(
        machine, MODEL + 0xAC, "<3h", *row.get("root_rotation", [0, row["root_yaw"], 0])
    )
    write(machine, MODEL + 0x74, "<3i", *row.get("root_position", [0, 0, 0]))
    write(
        machine,
        ORIGIN,
        "<4i",
        *row.get("origin", [0, 0, 0]),
        row.get("origin_pad", 8765),
    )
    write(machine, PLAYER, "<I", ACTOR if row["player"] else 0)
    write(machine, TRACKED, "<I", 0)
    write(
        machine,
        INPUT,
        "<H2h",
        row["input"],
        row.get("request", row["action"]),
        row.get("speed", 0),
    )
    write(machine, CURRENT_MAP, "<h", row.get("map", 0))
    write(machine, SEED, "<I", row["seed"])
    put(machine, COLLISIONS - 8, b"\x69" * 8 + bytes(3072) + b"\x96" * 8)
    slots = row["collision"]
    write(machine, COLLISION_COUNT, "<h", len(slots))
    for i, slot in enumerate(slots):
        part = MODEL + 0x5C + i * 88 if slot["owner"] == 0 else TARGET + 0x2000 + i * 88
        at = COLLISIONS + i * 48
        write(machine, at, "<I3i", part, *slot["position"])
        write(machine, at + 0x1A, "<H3h", slot["flags"], 60, 60, 60)
        write(machine, at + 0x24, "<I", ACTOR + slot["owner"] * 0x200)
        write(machine, part + 0x56, "<h", i)
        if slot["owner"]:
            write(machine, ACTOR + slot["owner"] * 0x200 + 0x7C, "<h", 0)
        mask = slot.get(
            "contacts",
            sum(
                1 << j
                for j, other in enumerate(slots)
                if not slot["flags"] & 0x8000
                and not other["flags"] & 0x8000
                and slot["owner"] != other["owner"]
                and all(
                    abs(a - b) <= 120
                    for a, b in zip(slot["position"], other["position"])
                )
            ),
        )
        write(machine, at + 0x10, "<I", mask.bit_count())
        write(machine, at + 0x28, "<Q", mask)
    machine.calls.clear()
    machine.events.clear()
    machine.random.clear()


def update_trail_parts(machine):
    machine.trail_parts = []
    row = machine.row
    weapon = row.get("weapon", WEAPONS)
    kind = read(machine, weapon, "<h")[0]
    mask = read(machine, ATTACKS + read(machine, ACTOR + 24, "<B")[0] * 16 + 12, "<I")[
        0
    ]
    for i in range(16):
        at = weapon + i * 36
        if read(machine, at, "<h")[0] != kind:
            break
        part, radius = read(machine, at + 14, "<h")[0], read(machine, at + 30, "<h")[0]
        if radius and mask & (1 << (part & 31)):
            machine.trail_parts.append((at - WEAPON_TABLE) // 36)


def observation(machine):
    actual = {}
    for name, (address, fmt) in FIELDS.items():
        values = read(machine, address, fmt)
        actual[name] = values[0] if len(values) == 1 else list(values)
    actual.update(
        clip=read(machine, read(machine, ACTOR + 0x84, "<I")[0], "<h")[0],
        target=bool(read(machine, ACTOR + 0x5C, "<I")[0]),
        trails=sum(
            1 << i for i in range(4) if read(machine, ACTOR + 0x140 + i * 4, "<I")[0]
        ),
        collision=[
            read(machine, COLLISIONS + i * 48 + 0x1A, "<H")[0]
            for i in range(len(machine.row["collision"]))
        ],
        others=[read(machine, ACTOR + i * 0x200 + 0x7C, "<h")[0] for i in range(1, 5)],
        calls=machine.calls[:],
        roots=machine.calls.count(["root"]),
        retarget=bool(read(machine, TRACKED, "<I")[0])
        or any(e[0] == "find" for e in machine.events),
        random=len(machine.random),
        interrupted=not machine.reached,
        finished=["special"] in machine.calls,
    )
    return actual


def run(machines, row, registry=0):
    snapshots = []
    for machine in machines:
        prepare(machine, row, registry)
        machine.checked_call(machine.entry)
        snapshots.append(
            (
                observation(machine),
                [
                    get(machine, address, size)
                    for address, size in (
                        (ACTOR - 8, 0x4010),
                        (TARGET - 8, 376),
                        (TARGET_POSITION, 16),
                        (COLLISIONS - 8, 3088),
                        (CURRENT, 48),
                        (ORIGIN, 16),
                        (POINT, 16),
                        (WEAPONS, 36 * 16),
                        (ATTACKS, 16 * 300),
                    )
                ],
                machine.events[:],
                machine.random[:],
                machine.sqrt_inputs[:],
            )
        )
    if snapshots[0] != snapshots[1]:
        raise ValueError(
            f"retail/draft attack state or call order differs: {row}\n{snapshots[0][0]}\n{snapshots[1][0]}"
        )
    return snapshots[0][0]


def replay(machines, directory):
    registries = load_actor_motions(machines, directory, CLIPS)
    definitions = json.loads((directory / "jp-characters.json").read_text())
    clips = json.loads((directory / "jp-motion-library.json").read_text())
    attacks = (directory / "jp-attacks.bin").read_bytes()
    if len(attacks) > 16 * 300 or len(attacks) % 16:
        raise ValueError("attack table exceeds the replay reservation")
    groups = {}
    for i in range(512):
        at = WEAPON_TABLE + i * 36
        kind = read(machines[0], at, "<h")[0]
        if kind == -1:
            break
        groups.setdefault(kind, at)
    weapons = {d["kind"]: groups[int(d["fields"][3], 16) & 65535] for d in definitions}
    for machine in machines:
        put(machine, ATTACKS, attacks)
        for identity, clip in clips.items():
            at = CLIPS + int(identity) * 128
            for i in range(clip["bones"] + 1):
                write(machine, at + 12 + i * 4, "<I", at + (104 if i else 96))
            write(machine, at + 96, "<4h", *clip["tracks"][0][0])
            write(machine, at + 104, "<4h", *clip["tracks"][1][0])
    for mode in ("attack", "sequence", "stealth"):
        name = "stealth-update" if mode == "stealth" else mode
        count = 0
        with (directory / f"jp-{name}-oracle.jsonl").open() as records:
            for line in records:
                saved = json.loads(line)
                row = case()
                del row["definition"]
                if mode == "stealth":
                    a = saved["actor"]
                    row.update(
                        a,
                        action=a["motion"],
                        loops=a["loops"],
                        kind=saved["hero"],
                        yaw=a["rotation"][1],
                        root_yaw=a["root_rotation"][1],
                        player=True,
                        target=saved["victim_position"],
                        victim_target=saved["victim_target"],
                        input=saved["input"],
                        ground=saved["ground"],
                        origin=saved["origin"],
                        published=saved["published"],
                    )
                else:
                    row.update(saved)
                row.update(
                    mode_name=mode,
                    weapon=weapons[row["kind"]],
                    select_initial=mode == "attack",
                )
                actual = run(machines, row, registries[row["kind"]])
                if mode == "attack":
                    actual["calls"] = [c for c in actual["calls"] if c != ["root"]]
                elif mode == "stealth":
                    actor = {key: actual[key] for key in saved["expected"]["actor"]}
                    actor["position"] = actor["position"][:3]
                    actual = dict(
                        actor=actor,
                        action=actual["action"],
                        mode=actual["mode"],
                        calls=actual["calls"],
                    )
                assert_record(actual, saved["expected"], f"JP {mode} record {count}")
                count += 1
        print(
            f"Existing JP {name}: {count} records pass retail/draft instructions",
            flush=True,
        )


def owned(machines):
    count = 0
    for action, clip, frame in (
        (action, clip, frame)
        for action, clip, frames in (
            (0x900, 0x205, (8, 9, 10, 48, 49, 50)),
            (0x900, 0x2BC, (5, 6, 7, 39, 40, 41)),
            (0x900, 0x418, (21, 22, 23)),
            (0x915, 0x177, (15, 16, 17)),
            (0x915, 0x48F, (9, 10, 23, 40, 41)),
            (0x907, 0x510, (14, 15, 16)),
            (0x90A, 0x176, (14, 15, 16)),
        )
        for frame in frames
    ):
        for yaw, target in itertools.product(
            (-32768, -1, 0, 32767), ([1000, -1000, 2000], [32767, 10000, -32768])
        ):
            row = case(
                action=action,
                clip=clip,
                frame=frame,
                yaw=yaw,
                target=target,
                definition=[clip, 20, 0, 255, 250, 251, 252, 253, 0],
                sequence_only=True,
            )
            actual = run(machines, row)
            expected = []
            if action == 0x900 and (clip, frame) in ((0x205, 9), (0x2BC, 6)):
                expected = [["voice", 3]]
                assert actual["arrow_slot"] == 0x12345690
            elif action == 0x900 and (clip, frame) in ((0x205, 49), (0x2BC, 40)):
                expected = [["voice", 2], ["arrow"]]
                assert actual["arrow_slot"] == 0
            elif (clip, frame) in ((0x418, 22), (0x48F, 23)):
                expected = [["gun"]]
            elif (clip, frame) == (0x177, 16):
                expected = [["ice"]] * 4 + [["voice", 33]]
            elif (clip, frame) in ((0x510, 15), (0x176, 15)):
                expected = [["ice"], ["voice", 33]]
            elif clip == 0x48F and frame in (10, 40):
                expected = [["grip", 1, 4, 2 if frame == 10 else 1]]
            assert_record(actual, dict(calls=expected), f"owned projectile {row}")
            count += 1
    for action, bits, previous, frame in itertools.product(
        (0x900, 0x901, 0x902, 0x903, 0x904, 0x905, 0x907, 0x90A),
        (0, 0x8000, 0x8020, 0x8080, 0x80A0),
        (0, 0x8000),
        (8, 9, 12, 15, 16),
    ):
        row = case(
            action=action,
            input=bits,
            previous=previous,
            frame=frame,
            sequence_only=True,
        )
        actual = run(machines, row)
        next_action = action
        if abs(frame - 12) < 4 and bits & ~previous & 0x8000:
            if action == 0x900:
                next_action = 0x902 if bits & 0x20 else 0x903 if bits & 0x80 else 0x901
            elif action in (0x901, 0x902, 0x903):
                next_action = 0x904
            elif action in (0x904, 0x905):
                next_action = action + 1
            elif action == 0x907:
                next_action = 0x908 if bits & 0x20 else 0x909 if bits & 0x80 else action
            elif action == 0x90A:
                next_action = 0x90B if bits & 0x80 else 0x90C if bits & 0x20 else action
        assert_record(
            actual,
            dict(action=next_action, mode=int(next_action != action)),
            "owned combo",
        )
        count += 1
    for loop, action in itertools.product(
        (-32768, -5, -2, -1, 0, 1, 32767), (0x900, 0x911, 0x916)
    ):
        row = case(
            action=action,
            loops=loop,
            ground=3000,
            recover_request=action,
            definition=[-1, 20, 0, 12, 5, 9, 6, 10, 0],
        )
        actual = run(machines, row)
        expected_loop = (
            -1
            if action == 0x911 and loop > 0
            else loop
            if action == 0x911 or loop == 0
            else short(loop + 1)
        )
        assert_record(actual, dict(loops=expected_loop), "owned loop wrap")
        count += 1
    for map_id, kind, seed in itertools.product(
        (3, 4, 5, 6, 7, 16, 17, 18, 20, 21, 22), (0x40, 0x4F, 0x50), (0, 1)
    ):
        row = case(
            map=map_id,
            kind=kind,
            seed=seed,
            clip=0x205,
            frame=49,
            target=[1000, 200, 0],
            sequence_only=True,
        )
        actual = run(machines, row)
        eligible = map_id in (4, 5, 6, 17, 21) and kind & 0xF0 == 0x40
        fired = eligible and seed == 0
        assert actual["calls"] == ([["fire"]] if fired else [["voice", 2], ["arrow"]])
        assert actual["random"] == int(eligible)
        for machine in machines:
            projectile = next(e for e in machine.events if e[0] in ("arrow", "fire"))
            assert projectile[2][3] == 999
        count += 1
    row = case(
        action=0x915,
        clip=0x177,
        frame=16,
        sequence_only=True,
        patches={"ice_0": [(0x800C3C48 + 4, "<i", [-1234])]},
    )
    run(machines, row)
    for machine in machines:
        assert [e[2][1] for e in machine.events if e[0] == "ice"] == [
            0,
            -1234,
            -1234,
            -1234,
        ]
    count += 1
    return count


def owned_contacts(machines):
    count = 0
    for own_flags, other_flags, positions in itertools.product(
        (0x4000, 0x4001, 0xC000),
        (0x4000, 0x4001, 0x2000, 0xC000),
        (([0, -1, 0], [-1, -2, 1]), ([2147483647, -2147483648, 100], [1, -1, -101])),
    ):
        slots = [
            dict(flags=own_flags, owner=0, position=positions[0], contacts=2),
            dict(flags=other_flags, owner=1, position=positions[1], contacts=1),
        ]
        row = case(frame=6, collision=slots)
        actual = run(machines, row)
        hit = own_flags == other_flags == 0x4000
        midpoint = []
        for a, b in zip(*positions):
            total = signed(a + b)
            midpoint.append(abs(total) // 2 * (-1 if total < 0 else 1))
        assert_record(
            actual,
            dict(
                loops=-5 if hit else 0,
                others=[-5 if hit else 0, 0, 0, 0],
                trails=1,
                collision=[
                    own_flags | (0x8000 if hit else 0),
                    other_flags | (0x8000 if hit else 0),
                ],
            ),
            "owned clash flags/freeze",
        )
        assert [c for c in actual["calls"] if c[0] == "clash"] == (
            [["clash", 1, midpoint]] if hit else []
        )
        count += 1
    row = case(
        frame=6,
        collision=[
            dict(flags=0x4000, owner=0, position=[1, 2, 3]),
            dict(flags=0x4000, owner=1, position=[4, 5, 6]),
        ],
        patches={
            "voice_0": [(COLLISIONS + 4, "<3i", [100, 101, 102])],
            "clash": [(COLLISIONS + 48 + 0x24, "<I", [ACTOR + 0x400])],
        },
    )
    actual = run(machines, row)
    assert [c for c in actual["calls"] if c[0] == "clash"] == [
        ["clash", 1, [52, 53, 54]]
    ]
    assert actual["others"] == [0, -5, 0, 0]
    # The voice sees both slots disabled, before the position is reread for sparks.
    for machine in machines:
        event = next(e for e in machine.events if e[0] == "voice_state")
        assert event[2] == [0xC000]
    count += 1
    for frame, request, confused in itertools.product(
        (5, 9), (0x900, 0x911, 0x912), (0, 0x400)
    ):
        row = case(
            action=request,
            frame=frame,
            flags=0x40 | confused,
            ground=3000,
            definition=[70, 20, 0, 12, 5, 9, 50, 51, 0xFFFFFFFF],
        )
        actual = run(machines, row)
        contacts = [e[2] for e in machines[0].events if e[0] == "contacts"]
        assert contacts == ([0] if frame == 5 else [] if request == 0x911 else [2])
        if frame == 5:
            assert actual["calls"][0] == ["rumble", 1, 2]
            if request == 0x912:
                assert actual["calls"] == [["rumble", 1, 2]]
        count += 1
    row = case(frame=5, definition=[70, 20, 0, 12, 5, 5, 50, 51, 0])
    run(machines, row)
    assert [e[2] for e in machines[0].events if e[0] == "contacts"] == [0]
    count += 1
    for part_mask, radii in itertools.product(
        (0, 1, 0x80000000, 0xFFFFFFFF), ((0, 1, -1, 1, 1), (1, 1, 1, 1, 1))
    ):
        parts = (0, 31, 32, -1, 4)
        row = case(
            frame=6,
            trails=15,
            definition=[70, 20, 0, 12, 5, 9, 6, 10, part_mask],
            weapons=[(0, p, r) for p, r in zip(parts, radii)] + [(-1, 0, 0)],
        )
        actual = run(machines, row)
        qualifying = sum(
            bool(r and part_mask & (1 << (p & 31))) for p, r in zip(parts, radii)
        )
        assert len([c for c in actual["calls"] if c[0] == "trail"]) == qualifying
        if qualifying == 5:
            for machine in machines:
                assert read(machine, ACTOR + 0x150, "<I")[0] == TRAILS + 16
        count += 1
    # The weapon pointer is captured on entry, before a voice changes the actor's weapon.
    row = case(
        frame=5,
        definition=[70, 20, 0, 12, 5, 9, 5, 10, 0xFFFFFFFF],
        patches={"voice": [(ACTOR + 0x11C, "<I", [WEAPONS + 36])]},
    )
    actual = run(machines, row)
    assert not any(c[0] == "trail" for c in actual["calls"])
    count += 1
    for turn, reply in itertools.product(
        (-32768, -32, 0, 32, 32767), (-32768, -33, -32, 0, 32, 33, 32767, 65536)
    ):
        row = case(
            turn=turn,
            turn_reply=reply,
            yaw=32760,
            supply_velocity=True,
            definition=[70, 20, 30, 12, 5, 9, 6, 10, 0],
        )
        actual = run(machines, row)
        delta = short(reply)
        expected = short(
            32760 + (turn if delta > turn else -turn if delta < -turn else 0)
        )
        assert actual["yaw"] == expected
        assert [e for e in machines[0].events if e[0] == "velocity"] == [
            ["velocity", 1]
        ]
        count += 1
    for seed, reply, request in itertools.product(
        range(6), (0, 1, -1, 65536), (0x900, 0x916)
    ):
        row = case(
            frame=1,
            blend=0,
            flags=0x100,
            seed=seed,
            action=request,
            status_reply=reply,
            definition=[70, 20, 0, 12, 5, 9, 6, 10, 0],
        )
        actual = run(machines, row)
        random = ((seed * 0x41C64E6D + 12345) & 0xFFFFFFFF) >> 16 & 1
        assert actual["interrupted"] == bool(
            request != 0x916 and random and short(reply)
        )
        assert actual["random"] == int(request != 0x916)
        count += 1
    for index in (0, 1, 255, 256, 257, 298):
        row = case(
            frame=1, blend=0, player=True, target=None, scan=[0] * index + [70, -1]
        )
        actual = run(machines, row)
        assert actual["attack"] == index & 255
        assert actual["retarget"] and not actual["target"]
        count += 1
    return count


def owned_stealth(machines):
    count = 0
    for action, frame, loop, flags, y, target in itertools.product(
        (0x920, 0x924, 0x926),
        (0, 1, 2, 19, 20, 29),
        (0, 1),
        (0, 0x1000, 0x2000),
        (-1000, 0),
        (False, True),
    ):
        row = case(
            action=action,
            frame=frame,
            loops=loop,
            flags=flags,
            kind=2,
            target=[0, y, 0],
            victim_target=target,
            origin=[10, 20, 30],
            change_reply=-1,
            recover_request=0x100,
            root_yaw=32767,
            yaw=32767,
            start_yaw=-32768,
            root_position=[111, 222, 333],
        )
        actual = run(machines, row)
        aborted = (
            (y != -1000 and action != 0x924)
            or not target
            or bool(flags & (0x2E000 if action == 0x924 else 0x2F000))
        )
        finished = frame == 29 or loop > 0
        expected = []
        if aborted:
            if frame < 20:
                expected.append(["voice", 5])
            expected.append(["grip", 0, 3, 1])
        if finished:
            expected.append(["root"])
        elif frame >= 2:
            expected.append(["tint", 0x90, 0, 0, 1])
        assert actual["calls"] == expected
        assert actual["target"] == (not aborted)
        if aborted:
            assert actual["position"] == [10, 20, 30, 8765]
        if finished:
            assert actual["root_position"] == [0, 222, 0]
            assert actual["yaw"] == 32766
            assert actual["frame"] == actual["mode"] == 0
        count += 1
    # Full-width duration arithmetic precedes the final signed-short state stores.
    for duration, frame in itertools.product(
        (-32768, -1, 0, 32767), (-32768, -1, 0, 32767)
    ):
        row = case(
            action=0x920,
            duration=duration,
            frame=frame,
            target=[0, 0, 0],
            recover_request=0x100,
            change_reply=-1,
        )
        actual = run(machines, row)
        threshold = abs(duration * 2) // 3 * (-1 if duration < 0 else 1)
        assert (["voice", 5] in actual["calls"]) == (frame < threshold)
        count += 1
    return count


def check_distance(machines):
    cases = [
        (0, 0, 0),
        (3, 4, 5),
        (1000, 0, 999),
        (32766, 0, 32700),
        (32767, 0, 32767),
        (-32767, 0, 32767),
        (-2147483648, 0, 0),
        (-2147483648, 1000, 999),
        (32766, 32766, 46152),
    ]
    for dx, dz, expected in cases:
        for x, z in ((0, 0), (2147483647, -2147483648)):
            for machine in machines:
                write(machine, POSITION, "<4i", x, -100, z, 17)
                write(machine, POINT, "<4i", signed(x + dx), 100, signed(z + dz), 19)
                before = get(machine, POSITION, 16), get(machine, POINT, 16)
                assert machine.checked_call(DISTANCE, POSITION, POINT) == expected
                assert before == (get(machine, POSITION, 16), get(machine, POINT, 16))
    return len(cases) * 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before attack checks")
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/actor_attack.c",
        DRAFT,
        ["CurrentAction", "CurrentActionSpeed", "CurrentInput"],
        DRAFT + 0x8000,
    )
    sequence = unique_marker(code, original, SEQUENCE, 24)
    finish = unique_marker(code, original, FINISH, 20)
    returns = [i for i in range(0, 0x8000, 4) if code[i : i + 4] == b"\x08\x00\xe0\x03"]
    if len(returns) != 1:
        raise ValueError("review attack draft epilogue")
    epilogue = DRAFT + returns[0] - 40
    machines = [
        AttackMachine(original),
        AttackMachine(rebuilt, DRAFT, (sequence, finish, epilogue)),
    ]
    put(machines[1], DRAFT, code)
    print(
        f"Horizontal distance: {check_distance(machines)} arithmetic cases pass",
        flush=True,
    )
    for name, check in (
        ("sequence", owned),
        ("contacts/steering/status", owned_contacts),
        ("stealth", owned_stealth),
    ):
        print(
            f"Attack {name}: {check(machines)} owned cases pass retail/draft instructions",
            flush=True,
        )
    if args.private:
        replay(machines, args.private)


if __name__ == "__main__":
    main()
