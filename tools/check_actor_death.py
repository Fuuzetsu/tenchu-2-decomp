#!/usr/bin/env python3
"""Check death playback and reuse the existing JP death instruction records.

Private replay executes terrain, movement, motion selection and RNG. Posed
points, presentation, equipment and collision setup keep the saved oracle's
supplied boundaries. Owned cases also exercise the corpse blood-pool wrapper.
These are instruction fixtures, not ordinary-play validation.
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
    CONTACTS,
    CURRENT,
    PLAYER,
    TANGENTS,
    VELOCITY,
    WORLD_POINT,
    load_actor_motions,
)
from check_actor_idle import next_random
from check_actor_helpers import load_campaign_data
from check_actor_input import assert_record, terrain_state
from check_actor_ledge import ACTOR, CLIPS, MODEL, POSITION, ROTATION, initialize
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_recovery import ACTION, CURRENT_MAP, INPUT, SPEED
from check_actor_setup import read, write
from check_actor_thinking import SEED, ThinkingMachine
from check_geometry import DIRECTION, MOVE_SPEED, ROOT, short, signed
from check_graphics import get, put
from check_terrain_height import HeightMachine, NORMAL
from disc import File, volume_files

CONTROL, POOL, POOL_EFFECT = 0x8002C394, 0x8004192C, 0x80041988
VOICE, SOUND, RUMBLE = 0x8001EC68, 0x8001ECB4, 0x8001FCBC
BLOOD, RIPPLE, PARTICLES, SPLASH = 0x80042104, 0x8004518C, 0x8003DB48, 0x8002D63C
HIDE, WEAPON, GRIP, ALIGN = 0x80053560, 0x8001F768, 0x8001FBA8, 0x8002D354
HEIGHT, PART, BODY, COLLISIONS = 0x8002D960, 0x8002E8F8, 0x8001EB44, 0x800C3038
TICK, EVENT_POINTER, FOCUS, EVENT_TABLE = (
    0x8008EAA4,
    0x8008E7F8,
    0x8008E7FC,
    0x800D7430,
)
B, BP, BR, BM = 0x801D0000, 0x801D1000, 0x801D1020, 0x801D5000
POINT, OTHER, NODE, EVENT = 0x801E0000, 0x801E1000, 0x801E2000, 0x801E3000
CORNERS, ESCAPE, MISSING = 0x8008356C, 0x8008359C, -2147483648
POINTERS = {None: 0, 5: ACTOR, 0: B, 9: OTHER}
IDS = {pointer: identity for identity, pointer in POINTERS.items()}
FIELDS = {
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "height": (ACTOR + 14, "<h"),
    "width": (ACTOR + 12, "<h"),
    "flags": (ACTOR, "<I"),
    "position": (POSITION, "<3i"),
    "velocity": (ACTOR + 0x34, "<3h"),
    "rotation": (ROTATION, "<3h"),
    "root_rotation": (MODEL + 0xAC, "<3h"),
    "root_position": (MODEL + 0x74, "<3i"),
    "mask": (ACTOR + 0x80, "<I"),
    "motion": (ACTOR + 0x78, "<h"),
    "frame": (ACTOR + 0x7A, "<h"),
    "loops": (ACTOR + 0x7C, "<h"),
    "state": (ACTOR + 5, "<B"),
    "body_flags": (COLLISIONS + 0x1A, "<H"),
    "body_size": (COLLISIONS + 0x1C, "<3h"),
    "point": (POINT, "<3i"),
    "seed": (SEED, "<I"),
}
CHANGES = FIELDS | {
    "surface": (CURRENT + 8, "<i"),
    "water": (CURRENT + 28, "<i"),
    "map": (CURRENT_MAP, "<h"),
    "kind": (ACTOR + 4, "<B"),
    "player_turn": (B + 20, "<h"),
    "player_yaw": (BR + 2, "<h"),
    "model": (ACTOR + 0x60, "<I"),
    "collision_index": (MODEL + 0xB2, "<h"),
    "event_parameter": (EVENT + 3, "<B"),
    "event_pointer": (EVENT_POINTER, "<I"),
    "current_actor": (CURRENT, "<I"),
}


def trunc(value, divisor):
    return abs(value) // divisor * (-1 if value < 0 else 1)


class DeathMachine(ThinkingMachine):
    normal = HeightMachine.normal

    def __init__(self, image):
        super().__init__(image)
        self.row, self.calls, self.events, self.queries = {}, [], [], []
        self.escape = get(self, ESCAPE, 64)
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMAL, end=NORMAL + 0xF0
        )
        for address in (
            CHANGE,
            VELOCITY,
            MOVE_SPEED,
            DIRECTION,
            HEIGHT,
            WORLD_POINT,
            TANGENTS,
            VOICE,
            SOUND,
            RUMBLE,
            BLOOD,
            RIPPLE,
            PARTICLES,
            SPLASH,
            HIDE,
            WEAPON,
            GRIP,
            ALIGN,
            POOL,
            POOL_EFFECT,
            PART,
            BODY,
            CONTACTS,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def mutate(self, event):
        index = sum(item[0] == event for item in self.events) - 1
        for key in (event, f"{event}_{index}"):
            for name, value in self.row.get("mutations", {}).get(key, {}).items():
                address, fmt = CHANGES[name]
                write(
                    self, address, fmt, *(value if isinstance(value, list) else [value])
                )

    def on_random(self, cpu, address, size, data):
        super().on_random(cpu, address, size, data)
        self.events.append(["random", self.random[-1]])
        self.mutate("random")

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        result, supplied, historical = None, True, True
        if address == CHANGE:
            event = ["change", short(args[0]), short(args[1])]
            result = self.row.get("change_reply")
            supplied, historical = result is not None, False
        elif address == VELOCITY:
            event = ["velocity", short(args[0])]
            supplied, historical = False, False
        elif address == MOVE_SPEED:
            event = ["move", args[0], *(short(v) for v in args[1:])]
            supplied, historical = False, False
        elif address == DIRECTION:
            event = ["direction", *map(signed, args[:3])]
            result = self.row.get("direction_reply")
            supplied, historical = result is not None, False
        elif address == HEIGHT:
            event = ["height", *map(signed, args[:3]), short(args[3])]
            self.queries.append(event[1:])
            historical = False
            supplied = "samples" in self.row
            if supplied:
                result, material = self.row["samples"][len(self.queries) - 1]
                write(self, TERRAIN + 12, "<I", NODE if material is not None else 0)
                if material is not None:
                    write(self, NODE + 12, "<H", material)
        elif address == WORLD_POINT:
            which, model = ("player", BM) if args[0] >= BM else ("actor", MODEL)
            part, remainder = divmod(args[0] - model - 0x5C, 0x58)
            if remainder or not 0 <= part < 64 or args[1] != 0:
                raise ValueError("death queried an unexpected posed point")
            event, result = ["point", which, part], POINT
        elif address == VOICE:
            if args[0] not in (ACTOR, B):
                raise ValueError("death voice used an unexpected actor")
            event = ["voice", args[0] == B, args[1]]
        elif address == SOUND:
            if args[0] != 0:
                raise ValueError("stealth sound unexpectedly has an actor")
            event = ["sound", args[1]]
        elif address == BLOOD:
            if args[0] != POINT:
                raise ValueError("death blood lost its posed point")
            event = ["blood", list(read(self, args[0], "<3i")), short(args[1])]
        elif address == RIPPLE:
            event = ["ripple", list(read(self, args[0], "<3i")), args[1]]
        elif address == PARTICLES:
            if args[:2] != [POSITION, ACTOR + 0x34]:
                raise ValueError("death particles used unexpected state")
            event = ["bubbles", args[2]]
        elif address == RUMBLE:
            if args[0] != read(self, PLAYER, "<I")[0]:
                raise ValueError("death rumble lost its player")
            event = ["rumble", *args[1:3]]
        elif address == GRIP:
            self.events.append(
                [
                    "grip_context",
                    *read(self, CURRENT, "<I"),
                    *read(self, CURRENT + 12, "<4I"),
                ]
            )
            event = ["grip", *args[:3]]
        elif address == PART:
            event = ["remove", (args[0] - MODEL - 0x5C) // 0x58, args[1]]
        elif address == BODY:
            if args[:2] != [ACTOR, 1]:
                raise ValueError("death body setup used unexpected arguments")
            event = ["body", args[1]]
            # Preserve the saved oracle's supplied body-setup side effects.
            write(self, COLLISIONS + 0x1A, "<H", 0x2000)
            width, height = read(self, ACTOR + 12, "<2h")
            write(
                self,
                COLLISIONS + 0x1C,
                "<3h",
                trunc(width, 2),
                trunc(height, 8),
                trunc(width, 2),
            )
        elif address == CONTACTS:
            if args[0] != ACTOR:
                raise ValueError("death contacts lost their actor")
            event = ["contacts", args[1]]
        elif address == POOL:
            if args[0] != ACTOR:
                raise ValueError("corpse pool lost its actor")
            event = ["pool"]
            supplied = not self.row.get("execute_pool", False)
        elif address == POOL_EFFECT:
            event = ["pool_at", list(read(self, args[0], "<4i"))]
        elif address == TANGENTS:
            event, historical = ["tangents", args[0]], False
        elif address in (SPLASH, WEAPON):
            event = ["splash" if address == SPLASH else "weapon", args[0]]
        else:
            event = [{HIDE: "hide", ALIGN: "align"}[address]]
        self.events.append(event)
        if historical:
            self.calls.append(event)
        self.mutate(event[0])
        if not supplied:
            return
        if result is not None:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def prepare(machine, row, registry):
    initialize(machine)
    machine.row = row
    for sequence in (
        machine.calls,
        machine.events,
        machine.queries,
        machine.random,
        machine.sqrt_inputs,
    ):
        sequence.clear()
    put(machine, B - 8, b"\x69" * 8 + bytes(0x7000) + b"\x96" * 8)
    put(machine, OTHER, bytes(0x200))
    put(machine, COLLISIONS - 64, b"\x69" * 8 + bytes(0x438) + b"\x96" * 8)
    for address, pointer in ((B + 0x2C, BP), (B + 0x30, BR), (B + 0x60, BM)):
        write(machine, address, "<I", pointer)
    write(machine, ACTOR, "<I2B2xh", row["flags"], row["kind"], 11, 0)
    write(machine, ACTOR + 12, "<2h", row["width"], row["height"])
    write(machine, ACTOR + 20, "<h", row["turn"])
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, ACTOR + 0x5C, "<I", POINTERS[row["target"]])
    write(machine, ACTOR + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    write(machine, ACTOR + 0x80, "<2I", 0x12345, CLIPS + row["clip"] * 128)
    write(machine, ACTOR + 0x8C, "<I", registry)
    write(machine, ACTOR + 0x116, "<h", row["blocked"])
    write(machine, POSITION, "<3i", *row["position"])
    write(machine, ROTATION, "<3h", *row["rotation"])
    write(machine, MODEL + 0xAC, "<4h", 10, 111, 20, row.get("collision_index", 0))
    write(machine, MODEL + 0x74, "<3i", 111, 222, 333)
    write(machine, POINT, "<4i", *row["point"], row.get("point_pad", -7654321))
    write(machine, B + 0x34, "<3h", *row["player_velocity"])
    write(machine, B + 20, "<h", row["player_turn"])
    write(machine, B + 0x78, "<h", row["player_action"])
    write(machine, B + 0x5C, "<I", POINTERS[row["player_target"]])
    write(machine, BP, "<4i", *row["player_position"], -987654)
    write(machine, BR, "<4h", 0, row["player_yaw"], 0, 0x2345)
    write(machine, PLAYER, "<I", ACTOR if row["player"] else B)
    write(machine, TICK, "<i", row["tick"])
    write(machine, CURRENT + 8, "<i", row["surface"])
    write(machine, CURRENT + 28, "<i", row["water"])
    write(
        machine, INPUT, "<H2h", 0, row.get("request", row["action"]), row.get("mode", 0)
    )
    write(machine, CURRENT_MAP, "<h", row["map"])
    write(machine, SEED, "<I", row["seed"])
    write(machine, FOCUS, "<I", POINTERS[row["focus"]])
    write(machine, COLLISIONS + 0x1A, "<H3h", row["body_flags"], 250, 800, 250)
    put(machine, TERRAIN, bytes(28))
    write(machine, TERRAIN, "<I", MAP)
    put(machine, ESCAPE, machine.escape)
    for mask, direction in row.get("escape", {}).items():
        write(machine, ESCAPE + mask * 4, "<2h", *direction)
    if "event" in row:
        machine.event_base = EVENT
        put(machine, EVENT, bytes(32))
        write(machine, EVENT, "<hBB", *row["event"])
        write(machine, EVENT + 4, "<hBB", row["event"][0], 0, 23)
    else:
        machine.event_base = read(
            machine, EVENT_TABLE + (row["hero"] * 7 + row["style"]) * 4, "<I"
        )[0]
    write(machine, EVENT_POINTER, "<I", machine.event_base + row["next"] * 4)
    if "duration" in row:
        clip = CLIPS + row["clip"] * 128
        put(machine, clip, bytes(128))
        write(machine, clip, "<6h", row["clip"], row["duration"], 20, 10, 0, 0)
        write(machine, clip + 0x10, "<I", clip + 0x60)
        write(machine, clip + 0x60, "<4h", *row.get("key", [11, -22, 33, 44]))


def snapshot(machine, ids=None):
    actual = {}
    for name, (address, fmt) in FIELDS.items():
        value = read(machine, address, fmt)
        actual[name] = value[0] if len(value) == 1 else list(value)
    actual.update(
        target=IDS[read(machine, ACTOR + 0x5C, "<I")[0]],
        focus=IDS[read(machine, FOCUS, "<I")[0]],
        next=(read(machine, EVENT_POINTER, "<I")[0] - machine.event_base) // 4,
        clip=read(machine, read(machine, ACTOR + 0x84, "<I")[0], "<h")[0],
        calls=machine.calls[:],
        random=len(machine.random),
        **terrain_state(machine, ids or {0: None, NODE: [-1, 0]}),
    )
    return (
        actual,
        (
            get(machine, ACTOR - 8, 0x4010),
            get(machine, B - 8, 0x7010),
            get(machine, OTHER, 0x200),
            get(machine, CURRENT, 48),
            get(machine, COLLISIONS - 64, 0x448),
            get(machine, POINT, 16),
            get(machine, EVENT, 32),
            get(machine, EVENT_POINTER, 8),
            get(machine, TERRAIN, 28),
            machine.events[:],
            machine.queries[:],
            machine.random[:],
            machine.sqrt_inputs[:],
        ),
    )


def run(machines, row, registry=0, ids=None, entry=CONTROL):
    results = []
    for machine in machines:
        prepare(machine, row, registry)
        machine.checked_call(entry, *([ACTOR] if entry == POOL else []))
        results.append(snapshot(machine, ids))
    if results[0] != results[1]:
        raise ValueError(f"retail/rebuilt death state or calls differ: {row}")
    return results[0][0]


def case(**changes):
    return (
        dict(
            kind=0,
            clip=70,
            action=0xB00,
            frame=2,
            loops=0,
            position=[1000, -2000, 3000],
            rotation=[10, 0, 20],
            velocity=[1, -5, -1],
            height=1600,
            width=500,
            flags=0,
            player=False,
            player_position=[1200, -2000, 3300],
            player_velocity=[0, 0, 0],
            player_yaw=0,
            player_turn=40,
            player_action=0x120,
            player_target=5,
            target=0,
            point=[123, 456, 789],
            seed=1,
            tick=1,
            water=0,
            surface=-1000,
            turn=41,
            blocked=0,
            event=[6, 0, 13],
            next=0,
            focus=5,
            body_flags=0xA000,
            map=0,
            duration=31,
            change_reply=0,
        )
        | changes
    )


def owned(machines, row, entry=CONTROL, **expected):
    actual = run(machines, row, entry=entry)
    assert_record({k: actual[k] for k in expected}, expected, f"owned death {row}")
    return actual


def check_carry(machines):
    count = 0
    for width, moving, loops in itertools.product(
        (-32768, -501, -3, -1, 0, 1, 3, 501, 32767),
        (False, True),
        (-32768, -1, 0, 1),
    ):
        point = [123, 456, 789 + trunc(width, 2)]
        owned(
            machines,
            case(
                action=0xB09,
                width=width,
                loops=loops,
                player_velocity=[100 if moving else 0, 0, 0],
                direction_reply=0,
            ),
            position=[point[0], -2000, point[2]] if moving else [1000, -2000, 3000],
            point=point,
            rotation=[10, 0, 20],
            loops=0
            if moving and loops < 0
            else -1
            if not moving and loops >= 0
            else loops,
            calls=[["point", "player", 5]],
            random=0,
        )
        count += 1
    for delta, turn, yaw in itertools.product(
        (-32768, -41, -40, -1, 0, 1, 40, 41, 32767),
        (-32768, -41, -1, 0, 1, 40, 32767),
        (-32760, 32760),
    ):
        change = (-turn if delta <= 0 else turn) if abs(delta) > turn else 0
        owned(
            machines,
            case(
                action=0xB09,
                player_velocity=[0, 0, 100],
                player_turn=turn,
                direction_reply=delta,
                rotation=[10, yaw, 20],
            ),
            rotation=[10, short(yaw + change), 20],
            position=[123, -2000, 1039],
            calls=[["point", "player", 5]],
        )
        count += 1
    for dy, target, action, blocked in (
        (500, 5, 0x120, 0),
        (-500, 5, 0x120, 0),
        (501, 5, 0x120, 0),
        (-501, 5, 0x120, 0),
        (0, None, 0x120, 0),
        (0, 9, 0x120, 0),
        (0, 5, 0x121, 0),
        (0, 5, 0x120, 1),
        (0, 5, 0x120, -1),
    ):
        stays = abs(dy) == 500
        owned(
            machines,
            case(
                action=0xB09,
                player_position=[1200, -2000 + dy, 3300],
                player_target=target,
                player_action=action,
                blocked=blocked,
                flags=0x180,
                change_reply=-1,
            ),
            action=0xB09 if stays else 0xA25,
            frame=2 if stays else -10,
            mode=0 if stays else 1,
            flags=0x180 if stays else 0x100,
            root_rotation=[10, 111, 20] if stays else [11, -22, 33],
            body_flags=0xA000 if stays else 0x2000,
            calls=[["point", "player", 5]] + ([] if stays else [["align"]]),
        )
        count += 1
    for yaw in (-32768, -8193, -6145, -6144, -2049, -2048, -1, 0, 32767):
        after = yaw + 2048
        after -= trunc(after, 4096) * 4096
        owned(
            machines,
            case(
                action=0xB09,
                rotation=[10, yaw, 20],
                player_action=0,
                collision_index=3,
                mutations={"align": {"model": BM}},
            ),
            rotation=[10, after, 20],
            root_rotation=[11, -22, 33],
            frame=-10,
            velocity=[0, -5, 0],
            calls=[["point", "player", 5], ["align"]],
        )
        assert read(machines[0], MODEL + 0xB2, "<h")[0] == 3
        assert read(machines[0], BM + 0xAC, "<3h") == (0, 0, 0)
        count += 1
    return count


def check_frozen(machines):
    count = 0
    for request, water, tick, seed in itertools.product(
        (0xB08, 0xB0A),
        (-1, 0, 3),
        (-2147483648, -20, -1, 0, 1, 10, 2147483647),
        (0, 1, 3, 0xFFFFFFFF),
    ):
        after, random = next_random(seed)
        consumes = water != 3 and tick % 10 == 0
        owned(
            machines,
            case(
                action=0xB01,
                request=request,
                loops=-32768,
                water=water,
                tick=tick,
                seed=seed,
            ),
            position=[1000, -2010 if water == 3 else -2000, 3000],
            velocity=[1, 0 if water == 3 else -5, -1],
            loops=-32768,
            calls=[["splash", 3]] if consumes and random % 3 == 0 else [],
            random=int(consumes),
            seed=after if consumes else seed,
        )
        count += 1
    for target, action in itertools.product((None, 5, 9), (0, 0x120, 0x920)):
        pickup = target == 5 and action == 0x120
        owned(
            machines,
            case(
                action=0xB01,
                loops=-32768,
                player_target=target,
                player_action=action,
                player_yaw=-12345,
                change_reply=-1,
                body_flags=0x2000,
            ),
            action=0xB09 if pickup else 0xB01,
            mode=-1 if pickup else 0,
            frame=0 if pickup else 2,
            loops=-32768,
            rotation=[0, -12345, 20] if pickup else [10, 0, 20],
            body_flags=0xA000 if pickup else 0x2000,
            calls=[],
            random=0,
        )
        assert [e for e in machines[0].events if e[0] == "change"] == (
            [["change", 0xB09, -1]] if pickup else []
        )
        count += 1
    return count


def check_drowning(machines):
    count = 0
    for mask, material in itertools.product(range(16), (None, 0x200, 0x300)):
        samples = [(MISSING if mask & (1 << i) else -2000, material) for i in range(4)]
        # Large supplied directions distinguish int displacement from short wrapping.
        direction = [32767, -32768] if mask == 15 else [mask - 8, 8 - mask]
        owned(
            machines,
            case(action=0xB08, samples=samples, escape={mask: direction}),
            position=[1000 + direction[0] * 500, -2000, 3000 + direction[1] * 500],
            velocity=[1, 0, -1],
            rotation=[10, 0, 20],
            calls=[],
            random=0,
        )
        corners = [read(machines[0], CORNERS + i * 4, "<2h") for i in range(4)]
        assert machines[0].queries == [
            [1000 + x * 500, -1500, 3000 + z * 500, 2] for x, z in corners
        ]
        count += 1
    for material, floor in itertools.product(
        (0x100, 0x400, 0xF00), (-2000, 0, 2147483647)
    ):
        owned(
            machines,
            case(
                action=0xB08,
                samples=[(floor, material)] * 4,
                escape={15: [-32768, 32767]},
            ),
            position=[-16383000, -2000, 16386500],
            random=0,
        )
        count += 1
    for turn, pitch in itertools.product(
        (-32768, -41, -1, 0, 1, 41, 32767), (-32768, -21, -20, -1, 0, 1, 20, 21, 32767)
    ):
        half = trunc(turn, 2)
        after = (
            pitch - half if pitch > half else pitch + half if pitch < -half else pitch
        )
        owned(
            machines,
            case(action=0xB0A, turn=turn, rotation=[pitch, -123, 99]),
            rotation=[short(after), -123, 99],
            velocity=[1, 0, -1],
            random=0,
        )
        count += 1
    for water, frame, seed in itertools.product(
        (0, 3), (-32768, -15, -5, -3, 0, 1, 3, 5, 15, 32767), (0, 1, 3, 0xFFFFFFFF)
    ):
        row = case(
            action=0xB0A,
            water=water,
            frame=frame,
            seed=seed,
            position=[2147483647, -2147483648, -2147483648],
        )
        randoms, after = [], seed
        calls = []
        if frame % (5 if water == 3 else 3) == 0:
            after, first = next_random(after)
            randoms.append(first)
            if first & 1:
                if water == 3:
                    calls = [["voice", False, 27], ["bubbles", 2]]
                else:
                    for _ in range(3):
                        after, value = next_random(after)
                        randoms.append(value)
                    calls = [
                        [
                            "ripple",
                            [
                                signed(2147483647 + randoms[1] % 1000 - 500),
                                -1000,
                                signed(-2147483648 + randoms[2] % 1000 - 500),
                            ],
                            512,
                        ]
                    ]
                    if randoms[3] & 1:
                        calls.append(["splash", 2])
        if frame == 1:
            calls.append(["weapon", 3])
        owned(
            machines,
            row,
            position=[
                2147483647,
                signed(-2147483648 - (50 if water == 3 else 0)),
                -2147483648,
            ],
            calls=calls,
            random=len(randoms),
            seed=after,
        )
        count += 1
    return count


def check_cleanup(machines):
    count = 0
    for width, height, request, map_id in itertools.product(
        (-32768, -501, -1, 0, 501, 32767),
        (-32768, -1603, -7, 7, 1603, 32767),
        (0xB00, 0xB01, 0xB05, 0xB06),
        (0, 2, 12),
    ):
        pool = 0xB01 <= request <= 0xB05 and map_id == 2
        size = [trunc(width, 2), trunc(height, 8), trunc(width, 2)]
        owned(
            machines,
            case(width=width, height=height, request=request, map=map_id, loops=1),
            width=size[0],
            height=size[1],
            body_size=size,
            body_flags=0x2000,
            focus=None,
            loops=-32768,
            velocity=[0, -5, 0],
            calls=([["pool"]] if pool else [])
            + [["remove", 1, 0], ["body", 1], ["contacts", 1], ["align"]],
            random=0,
        )
        count += 1
    for player, loops, kind, map_id in itertools.product(
        (False, True), (-32767, 0, 1, 32767), (0, 0x20, 0xF0), (0, 2, 12)
    ):
        consumes = kind == 0x20 and map_id != 12
        owned(
            machines,
            case(frame=1, loops=loops, player=player, kind=kind, map=map_id),
            loops=loops,
            width=500,
            height=1600,
            focus=5,
            calls=([["hide"]] if player else []) + [["weapon", 3]],
            random=int(consumes),
        )
        count += 1
    for map_id, kind, seed in itertools.product(
        (0, 2, 12), (0, 0x20, 0xF0), (0, 1, 3, 0xFFFFFFFF)
    ):
        after, first = next_random(seed)
        blood = map_id == 2 and first % 5 == 0
        final, angle = next_random(after)
        owned(
            machines,
            case(frame=5, map=map_id, kind=kind, seed=seed),
            calls=[["point", "actor", 0], ["blood", [123, 456, 789], angle]]
            if blood
            else [],
            random=1 + int(blood) if map_id == 2 else 0,
            seed=final if blood else after if map_id == 2 else seed,
        )
        count += 1
    for y, pad in itertools.product(
        (-2147483648, -1024, 0, 1024, 2147483647), (-2147483648, -1, 0, 2147483647)
    ):
        owned(
            machines,
            case(point=[123, y, 789], point_pad=pad, execute_pool=True),
            entry=POOL,
            point=[123, y, 789],
            calls=[
                ["pool"],
                ["point", "actor", 1],
                ["pool_at", [123, signed(y - 1024), 789, pad]],
            ],
        )
        assert read(machines[0], POINT + 12, "<i")[0] == pad
        count += 1
    return count


def stealth_effect(effect, parameter, yaw):
    wanted = dict(calls=[])
    if effect == 0:
        wanted["calls"] = [["voice", False, parameter]]
    elif effect == 1:
        wanted["calls"] = [
            ["voice", False, 30],
            ["point", "actor", parameter & 63],
            ["blood", [123, 456, 789], short(yaw + (parameter >> 6) * 1024)],
        ]
    elif effect == 2:
        wanted["calls"] = (
            [["voice", True, parameter]] if parameter < 12 else [["sound", parameter]]
        )
        if parameter in (12, 13, 14, 15):
            wanted["calls"].append(
                [
                    "rumble",
                    *{12: (4, 1), 13: (3, 2), 14: (4, 1), 15: (2, 3)}[parameter],
                ]
            )
    elif effect == 4:
        low = parameter & 15
        if low in (1, 2):
            wanted["calls"] = [["grip", 0, 3, 3 - low]]
        if low == 3:
            wanted.update(mask=0xFFFFFFFE, velocity=[0, -5, 0])
        if low == 4:
            wanted["loops"] = 1
        if low == 5:
            wanted["focus"] = 5
    return wanted


def check_stealth(machines):
    count = 0
    for action, dy, target, flags in itertools.product(
        (0xB10, 0xB14, 0xB16), (0, 1), (None, 5, 9), (0, 0x1000, 0x10000, 0x20000)
    ):
        abort = target is None or dy != 0 and action != 0xB14 or flags & 0x2F000
        after, choice = next_random(1)
        _, voice = next_random(after)
        owned(
            machines,
            case(
                action=action,
                flags=flags,
                player_target=target,
                player_position=[1200, -2000 + dy, 3300],
            ),
            action=0xB01 + choice % 5 if abort else action,
            target=None if abort else 0,
            mask=0xFFFFFFFF if abort else 0x12345,
            mode=1 if abort else 0,
            calls=[["voice", False, 13 + (voice & 1)], ["rumble", 4, 2]]
            if abort
            else [],
            random=2 if abort else 0,
            next=0,
        )
        count += 1
    for action, loops in itertools.product(range(0xB10, 0xB17), (1, 32767)):
        owned(
            machines,
            case(action=action, loops=loops, frame=6),
            loops=-32768,
            focus=None,
            mask=0xFFFFFFFF,
            next=0,
            height=1600,
            width=500,
            velocity=[0, -5, 0],
            calls=[["body", 1]],
        )
        count += 1
    for effect, parameter in itertools.product(
        (0, 1, 2, 3, 4, 255), (0, 1, 2, 3, 4, 5, 11, 12, 13, 14, 15, 0xC2, 255)
    ):
        row = case(
            action=0xB10,
            frame=6,
            event=[6, effect, parameter],
            rotation=[10, 32760, 20],
            focus=9,
        )
        wanted = dict(calls=[], next=1, loops=0, focus=9, mask=0x12345)
        wanted.update(stealth_effect(effect, parameter, 32760))
        owned(machines, row, **wanted)
        if effect == 4 and parameter & 15 in (1, 2):
            assert [e for e in machines[0].events if e[0] == "grip_context"] == [
                ["grip_context", B, POSITION, ACTOR + 0x78, ROTATION, ACTOR + 0x34]
            ]
            assert read(machines[0], CURRENT, "<I")[0] == ACTOR
        count += 1
    for frame in (-32768, -1, 0, 1, 5, 7, 32767):
        owned(machines, case(action=0xB10, frame=frame), calls=[], next=0)
        count += 1
    return count


def check_retail_event_tables(machines):
    load_campaign_data(machines)
    pointers = read(machines[0], EVENT_TABLE, "<21I")
    if len(set(pointers)) != 20 or pointers[14] != pointers[18]:
        raise ValueError("retail stealth sequence sharing differs")
    programs = {}
    for at in sorted({*pointers, 0x800D741C}):
        events = []
        for index in range(64):
            event = read(machines[0], at + index * 4, "<hBB")
            events.append(event)
            if event[0] == -1:
                break
        if events[-1] != (-1, 0, 0) or any(
            first[0] >= second[0] for first, second in zip(events[:-2], events[1:-1])
        ):
            raise ValueError("stealth sequence frames or marker differ")
        programs[at] = events
    if sum(map(len, programs.values())) != 184:
        raise ValueError("retail stealth record count differs")
    styles = (0xB16, 0xB14, 0xB15, 0xB10, 0xB11, 0xB12, 0xB13)
    cases = [(index // 7, index % 7, at) for index, at in enumerate(pointers)]
    cases += [(2, style, 0x800D741C) for style in range(7)]
    frames, events_seen, gates = 0, 0, 0
    for hero, style, at in cases:
        events = programs[at]
        row = case(
            hero=hero,
            style=style,
            action=styles[style],
            frame=0,
            rotation=[10, 32760, 20],
            focus=9,
        )
        row.pop("event")
        for machine in machines:
            # The map-twelve mission replaces all seven Tatsumaru pointers.
            if at == 0x800D741C:
                put(machine, EVENT_TABLE + 14 * 4, struct.pack("<7I", *([at] * 7)))
            prepare(machine, row, 0)
        table_before = get(machines[0], 0x800D7150, 820)
        expected = snapshot(machines[0])[0]
        next_event = 0
        for frame in range(events[-2][0] + 3):
            # Supply natural motion completion after the last cue, unless the
            # event sequence itself requests completion first.
            if frame == events[-2][0] + 2 and expected["loops"] == 0:
                expected["loops"] = 1
                for machine in machines:
                    write(machine, ACTOR + 0x7C, "<h", 1)
            expected.update(frame=frame, calls=[], random=0)
            if expected["loops"] > 0:
                expected.update(
                    loops=-32768,
                    focus=None,
                    mask=0xFFFFFFFF,
                    velocity=[0, -5, 0],
                    body_flags=0x2000,
                    body_size=[250, 200, 250],
                    calls=[["body", 1]],
                )
            elif events[next_event][0] == frame:
                _, effect, parameter = events[next_event]
                expected.update(stealth_effect(effect, parameter, 32760))
                next_event += 1
                expected["next"] = next_event
                events_seen += 1
            results = []
            for machine in machines:
                for sequence in (
                    machine.calls,
                    machine.events,
                    machine.queries,
                    machine.random,
                    machine.sqrt_inputs,
                ):
                    sequence.clear()
                write(machine, ACTOR + 0x7A, "<h", frame)
                machine.checked_call(CONTROL)
                results.append(snapshot(machine))
                if read(machine, EVENT_POINTER, "<I")[0] != at + next_event * 4:
                    raise ValueError("retail stealth event cursor differs")
                if get(machine, 0x800D7150, 820) != table_before:
                    raise ValueError("death controller changed its event tables")
            if results[0] != results[1]:
                raise ValueError("carried retail stealth state/callbacks differ")
            assert_record(
                results[0][0], expected, f"retail stealth {hero, style, frame}"
            )
            frames += 1
            if expected["loops"] == -32768:
                break
        if next_event != len(events) - 1 or expected["loops"] != -32768:
            raise ValueError("retail stealth sequence did not reach cleanup")
        for skipped in (events[0][0] + 1, events[-2][0] + 1):
            owned(machines, row | dict(frame=skipped), calls=[], next=0)
            gates += 1
        # The controller does not check the -1 marker: a negative blend count
        # of -1 plays voice zero and advances past it. Preserve that behavior.
        owned(
            machines,
            row | dict(frame=-1, next=len(events) - 1),
            calls=[["voice", False, 0]],
            next=len(events),
        )
        gates += 1
    return frames, events_seen, gates


def check_callbacks(machines):
    cases = [
        (
            case(
                action=0xB09,
                player_velocity=[100, 0, 0],
                direction_reply=50,
                mutations={"point": {"width": -501}, "direction": {"player_turn": 51}},
            ),
            dict(
                point=[123, 456, 539], position=[123, -2000, 539], rotation=[10, 0, 20]
            ),
        ),
        (
            case(
                action=0xB07, frame=1, mutations={"point": {"rotation": [1, -12345, 2]}}
            ),
            dict(
                calls=[
                    ["point", "actor", 2],
                    ["blood", [123, 456, 789], -12345],
                    ["weapon", 3],
                ]
            ),
        ),
        (
            case(
                action=0xB10,
                frame=6,
                event=[6, 1, 0],
                mutations={
                    "voice": {"event_parameter": 0xC2, "rotation": [1, 100, 2]},
                    "point": {"rotation": [1, -12345, 2], "event_pointer": EVENT + 4},
                },
            ),
            dict(
                calls=[
                    ["voice", False, 30],
                    ["point", "actor", 2],
                    ["blood", [123, 456, 789], 3172],
                ],
                next=2,
            ),
        ),
        (
            case(
                action=0xB10,
                frame=6,
                event=[6, 2, 12],
                mutations={"sound": {"event_parameter": 13}},
            ),
            dict(calls=[["sound", 12], ["rumble", 3, 2]], next=1),
        ),
        (
            case(
                action=0xB10,
                frame=6,
                event=[6, 4, 1],
                mutations={"grip": {"current_actor": OTHER}},
            ),
            dict(calls=[["grip", 0, 3, 2]], next=1),
        ),
        (
            case(
                loops=1,
                mutations={
                    "body": {
                        "width": -501,
                        "height": -1603,
                        "collision_index": 3,
                        "model": BM,
                    }
                },
            ),
            dict(width=-250, height=-200, body_size=[250, 200, 250], loops=-32768),
        ),
        (
            case(frame=5, map=2, seed=0, mutations={"point": {"seed": 1}}),
            dict(
                calls=[["point", "actor", 0], ["blood", [123, 456, 789], 16838]],
                random=2,
            ),
        ),
        (
            case(
                action=0xB08,
                samples=[(0, 0x200)] * 4,
                mutations={
                    "height_0": {
                        "position": [2147483647, -3000, -2147483648],
                        "surface": -2147483648,
                    }
                },
            ),
            dict(position=[2147483647, -3000, -2147483648]),
        ),
    ]
    for row, expected in cases:
        owned(machines, row, **expected)
        if "grip" in row.get("mutations", {}):
            assert read(machines[0], CURRENT, "<I")[0] == ACTOR
        if "body" in row.get("mutations", {}):
            assert read(machines[0], COLLISIONS + 3 * 48 + 0x1C, "<3h") == (
                -250,
                -200,
                -250,
            )
        if "height_0" in row.get("mutations", {}):
            x, z = read(machines[0], CORNERS + 4, "<2h")
            assert machines[0].queries[1] == [
                signed(2147483647 + x * 500),
                signed(-2147483648 - 500),
                signed(-2147483648 + z * 500),
                2,
            ]
    return len(cases)


def replay(machines, directory, volume):
    registries = load_actor_motions(machines, directory, CLIPS)
    clips = json.loads((directory / "jp-motion-library.json").read_text())
    for machine in machines:
        for identity, clip in clips.items():
            address = CLIPS + int(identity) * 128
            write(machine, address + 0x10, "<I", address + 0x60)
            write(machine, address + 0x60, "<4h", *clip["tracks"][1][0])
    files = volume_files(File(volume))
    map_id, ids, counts = None, None, Counter()
    with (directory / "jp-death-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
            actual = run(machines, row, registries[row["kind"]], ids)
            expected = row["expected"]
            assert_record(
                {k: actual[k] for k in expected},
                expected,
                f"JP death {map_id}:{counts[map_id]}",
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
        raise ValueError("run the exact GAME.EXE build before death checks")
    machines = [DeathMachine(original), DeathMachine(rebuilt)]
    for name, check in (
        ("carry", check_carry),
        ("frozen", check_frozen),
        ("drowning", check_drowning),
        ("cleanup", check_cleanup),
        ("stealth", check_stealth),
        ("callbacks", check_callbacks),
    ):
        print(
            f"Death {name}: {check(machines)} owned cases pass retail/rebuilt instructions",
            flush=True,
        )
    frames, events, gates = check_retail_event_tables(machines)
    print(
        f"Retail stealth: 28 sequences / {frames} carried frames / {events} cues / "
        f"{gates} skip/marker checks pass original/rebuilt instructions",
        flush=True,
    )
    if args.private:
        counts = replay(machines, args.private, args.volume)
        print(
            f"Existing JP death oracle: {sum(counts.values())} records across {len(counts)} maps pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
