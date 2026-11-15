#!/usr/bin/env python3
"""Check swimming and replay the existing JP swimming instruction records.

Terrain, movement, RNG, medicine, motion selection and recovery execute directly.
Presentation, equipment, attack/jump requests and grapple queries retain the
existing oracle's supplied boundaries. This is not ordinary-play validation.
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
    TANGENTS,
    WORLD_POINT,
    load_actor_motions,
)
from check_actor_input import assert_record, terrain_state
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
from check_actor_thinking import SEED, ThinkingMachine
from check_geometry import ROOT, DIRECTION, MOVE_SPEED, short, signed
from check_graphics import get, put
from check_terrain_height import HeightMachine, NORMAL
from disc import File, volume_files

CONTROL, HEIGHT, SIZE, PUBLISH = 0x800265E4, 0x8002D960, 0x8002F11C, 0x80017FD0
WEAPON, GRIP, JUMP, ATTACK = 0x8001F768, 0x8001FBA8, 0x80022DE4, 0x80023010
VOICE, SOUND, SPLASH, BUBBLES = 0x8001EC68, 0x8001ECB4, 0x8002D63C, 0x8003F2C4
HELD_ON, HELD_OFF, LAUNCH, GRAPPLE = 0x8005353C, 0x80053560, 0x80054404, 0x800547C0
AIR, AIM, OLD_CAMERA, TICK = 0x80055A7C, 0x800C6440, 0x8008EBD8, 0x8008EAA4
ORIGIN, CORNERS, ESCAPE = 0x8008E4E4, 0x8008355C, 0x8008359C
POINT, DIMENSIONS, NODE = 0x801D2000, 0x801D3000, 0x801E0000
FIELDS = {
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "input": (INPUT, "<H"),
    "breath": (ACTOR + 7, "<B"),
    "count": (ACTOR + 0x153, "<B"),
    "height": (ACTOR + 14, "<h"),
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
    "camera": (CAMERA, "<h"),
    "old_camera": (OLD_CAMERA, "<h"),
    "seed": (SEED, "<I"),
    "camera_word": (CAMERA, "<I"),
    "old_camera_word": (OLD_CAMERA, "<I"),
    "position_pad": (POSITION + 12, "<i"),
    "velocity_pad": (ACTOR + 0x3A, "<h"),
}
CHANGES = FIELDS | {
    "water": (CURRENT + 28, "<i"),
    "bottom": (CURRENT + 4, "<i"),
    "surface": (CURRENT + 8, "<i"),
    "kind": (ACTOR + 4, "<B"),
    "turn": (ACTOR + 20, "<h"),
    "selected": (ACTOR + 26, "<B"),
    "aim": (AIM, "<3i"),
    "tick": (TICK, "<i"),
    "duration": (CLIPS + 70 * 128 + 2, "<h"),
}


class SwimmingMachine(ThinkingMachine):
    normal = HeightMachine.normal

    def __init__(self, image):
        super().__init__(image)
        self.row, self.calls, self.events, self.queries = {}, [], [], []
        self.tables = get(self, CORNERS, 0xC0)
        self.table_edits = {}
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMAL, end=NORMAL + 0xF0
        )
        for address in (
            HEIGHT,
            CHANGE,
            RECOVER,
            COMMIT_ROOT,
            TANGENTS,
            WORLD_POINT,
            SIZE,
            PUBLISH,
            WEAPON,
            GRIP,
            JUMP,
            ATTACK,
            VOICE,
            SOUND,
            SPLASH,
            BUBBLES,
            HELD_ON,
            HELD_OFF,
            LAUNCH,
            GRAPPLE,
            MOVE_SPEED,
            DIRECTION,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def mutate(self, event):
        for name, value in self.row.get("on_" + event, {}).items():
            location, fmt = CHANGES[name]
            write(self, location, fmt, *(value if isinstance(value, list) else [value]))

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        result, event = None, None
        if address == HEIGHT:
            self.queries.append([*map(signed, args[:3]), short(args[3])])
            if "samples" not in self.row:
                return
            index = len(self.queries) - 1
            result, material = self.row["samples"][index]
            write(self, TERRAIN + 12, "<I", NODE if material is not None else 0)
            if material is not None:
                write(self, NODE + 12, "<H", material)
            self.mutate("query_" + str(index))
        elif address == CHANGE:
            self.events.append(["change", short(args[0]), short(args[1])])
            if "change_reply" not in self.row:
                return
            result = self.row["change_reply"]
            write(self, ACTOR + 0x7A, "<h", 123)
        elif address == RECOVER:
            self.events.append(["recover"])
            return
        elif address == MOVE_SPEED:
            self.events.append(["move", args[0], *(short(v) for v in args[1:])])
            return
        elif address == DIRECTION:
            self.events.append(["direction", *map(signed, args[:3])])
            if "turn_reply" not in self.row:
                return
            result = self.row["turn_reply"]
        elif address == WORLD_POINT:
            if args[:2] != [MODEL + 0x5C, 0]:
                raise ValueError("swimming queried an unexpected posed root")
            self.calls.append(["point"])
            result, event = POINT, "point"
        elif address == SIZE:
            if args[0] != MODEL:
                raise ValueError("swimming queried unexpected model dimensions")
            self.calls.append(["size"])
            result, event = DIMENSIONS, "size"
        elif address == WEAPON:
            self.calls.append(["weapon", args[0]])
            flags = read(self, ACTOR, "<I")[0]
            write(self, ACTOR, "<I", flags | 0x40 if args[0] == 0 else flags & ~0x40)
            event = "weapon"
        elif address == GRIP:
            self.calls.append(["grip", *args[:3]])
            event = "grip"
        elif address in (ATTACK, JUMP):
            event = "attack" if address == ATTACK else "jump"
            self.calls.append([event])
            write(self, ACTION, "<2h", 0x900 if address == ATTACK else 0x600, 1)
        elif address == COMMIT_ROOT:
            self.calls.append(["root"])
            event = "root"
        elif address == PUBLISH:
            if args[0] != MODEL + 0x5C:
                raise ValueError("swimming grapple published an unexpected part")
            self.calls.append(["publish"])
            event = "publish"
        elif address == VOICE:
            if args[0] != ACTOR:
                raise ValueError("swimming voice used an unexpected actor")
            self.calls.append(["voice", args[1]])
            event = "voice"
        elif address == SOUND:
            self.calls.append(["sound", args[1]])
            self.events.append(["sound_at", args[0]])
            event = "sound"
        elif address == SPLASH:
            self.calls.append(["splash", args[0]])
            event = "splash"
        elif address == LAUNCH:
            if args[0] != ACTOR:
                raise ValueError("swimming grapple used an unexpected actor")
            self.calls.append(["launch", list(read(self, args[1], "<3i"))])
            self.events.append(["aim_pad", read(self, args[1] + 12, "<i")[0]])
            event = "launch"
        elif address == GRAPPLE:
            self.calls.append(["grapple"])
            result, event = self.row["grapple"], "grapple"
        elif address == HELD_ON:
            self.calls.append(["tube", args[0]])
            event = "tube_on"
        elif address == HELD_OFF:
            self.calls.append(["tube", None])
            event = "tube_off"
        elif address == BUBBLES:
            if args[0] != ACTOR:
                raise ValueError("air medicine used an unexpected actor")
            self.calls.append(["bubbles", args[1]])
            event = "bubbles"
        if event:
            self.mutate(event)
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
    write(machine, ACTOR, "<I2BxBh", row["flags"], row["kind"], 5, row["breath"], 100)
    write(machine, ACTOR + 14, "<H", row["height"] & 65535)
    write(machine, ACTOR + 20, "<h", row["turn"])
    write(machine, ACTOR + 26, "<B", row["selected"])
    write(machine, ACTOR + 0x153, "<B", row["count"])
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, ACTOR + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    write(machine, ACTOR + 0x80, "<2I", 0x12345, CLIPS + row["clip"] * 128)
    write(machine, ACTOR + 0x8C, "<I", registry)
    write(machine, ACTOR + 0xF2, "<H", row["previous"])
    write(machine, ACTOR + 0xFC, "<7H", *row["history"])
    write(machine, POSITION, "<3i", *row["position"])
    write(machine, ROTATION, "<3h", *row["rotation"])
    write(machine, POINT, "<4i", *row["root"], row.get("root_pad", 0))
    write(machine, DIMENSIONS, "<4h", 0, row["model_height"], 0, 0)
    write(machine, MODEL + 0xAC, "<3h", 10, 111, 20)
    write(machine, MODEL + 0x74, "<3i", 111, 222, 333)
    write(machine, PLAYER, "<I", ACTOR)
    write(machine, CAMERA_ACTOR, "<I", ACTOR if row["camera_actor"] else 0)
    write(machine, CAMERA, "<I", row["camera"] & 0xFFFFFFFF)
    write(machine, OLD_CAMERA, "<I", row["old_camera"] & 0xFFFFFFFF)
    write(machine, TICK, "<i", row["tick"])
    write(machine, CURRENT + 4, "<2i", row["bottom"], row["surface"])
    write(machine, CURRENT + 28, "<i", row["water"])
    write(
        machine,
        INPUT,
        "<H2h",
        row["input"],
        row.get("request", row["action"]),
        row.get("mode", 0),
    )
    write(machine, AIM, "<4i", *row["aim"], row.get("aim_pad", 0))
    write(machine, SEED, "<I", row["seed"])
    write(machine, ORIGIN, "<4h", *row.get("origin", [0, 0, 0, 0]))
    put(machine, TERRAIN, bytes(28))
    write(machine, TERRAIN, "<I", MAP)
    for address, original in machine.table_edits.items():
        put(machine, address, original)
    machine.table_edits.clear()
    put(machine, CORNERS, machine.tables)
    for mask, direction in row.get("escape", {}).items():
        address = ESCAPE + mask * 4
        machine.table_edits[address] = get(machine, address, 4)
        write(machine, address, "<2h", *direction)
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
            *row.get("speeds", [30, 0]),
        )


def run(machines, row, registry=0, ids=None, entry=CONTROL):
    results = []
    for machine in machines:
        prepare(machine, row, registry)
        result = machine.checked_call(entry, *([] if entry == CONTROL else [ACTOR]))
        if entry == AIR and result != 0:
            raise ValueError("air medicine lost its zero return")
        actual = {}
        for name, (location, fmt) in FIELDS.items():
            values = read(machine, location, fmt)
            actual[name] = values[0] if len(values) == 1 else list(values)
        actual.update(
            clip=read(machine, read(machine, ACTOR + 0x84, "<I")[0], "<h")[0],
            calls=machine.calls[:],
            random=len(machine.random),
            **terrain_state(machine, ids or {0: None, NODE: [-1, 0]}),
        )
        results.append(
            (
                actual,
                (
                    get(machine, ACTOR - 8, 0x4010),
                    get(machine, CURRENT, 48),
                    get(machine, CAMERA, 24),
                    get(machine, AIM, 16),
                    get(machine, TERRAIN, 28),
                    get(machine, POINT, 16),
                    get(machine, DIMENSIONS, 8),
                    machine.queries[:],
                    machine.events[:],
                    machine.random[:],
                    machine.sqrt_inputs[:],
                    result,
                ),
            )
        )
    if results[0] != results[1]:
        raise ValueError(f"retail/rebuilt swimming state or calls differ: {row}")
    return results[0][0]


def case(**changes):
    return (
        dict(
            kind=0,
            clip=70,
            action=0x512,
            frame=2,
            loops=0,
            position=[0, 0, 0],
            rotation=[0, 0, 0],
            root=[100, -400, 100],
            height=1600,
            model_height=1600,
            flags=0,
            velocity=[123, -456, 789],
            input=0,
            previous=0,
            camera_actor=True,
            camera=0,
            old_camera=2,
            water=3,
            surface=0,
            bottom=5000,
            seed=1,
            tick=1,
            turn=40,
            aim=[0, -1000, -4096],
            grapple=0,
            selected=0,
            count=3,
            breath=70,
            history=[0] * 7,
            duration=30,
            change_reply=-1,
        )
        | changes
    )


def owned(machines, row, entry=CONTROL, **expected):
    actual = run(machines, row, entry=entry)
    assert_record({k: actual[k] for k in expected}, expected, f"owned swimming {row}")
    return actual


def trunc(value, divisor):
    return (abs(value) // divisor) * (-1 if value < 0 else 1)


def check_borders(machines):
    count = 0
    for mask, water in itertools.product(range(16), (-1, 0, 1, 2, 3)):
        blocked = water == 2 and mask != 0
        owned(
            machines,
            case(
                water=water,
                input=0x40,
                samples=[(-1 if mask & (1 << i) else 1000, 0x200) for i in range(4)],
                escape={mask: [1000, -1001]},
            ),
            position=[short(50000), 0, short(-50050)] if blocked else [0, 0, 0],
            velocity=[0, -456, 0 if blocked else 30],
            input=0 if blocked else 0x40,
        )
        expected = (
            [
                [x, -500, z, 2]
                for x, z in ((-500, -500), (500, -500), (-500, 500), (500, 500))
            ]
            if water == 2
            else []
        )
        if machines[0].queries != expected:
            raise ValueError("surface border probes changed order, scale or water gate")
        count += 1
    for height, material, blocked in (
        (-2147483648, None, True),
        (-1, 0x200, True),
        (0, 0x200, False),
        (1, 0x300, False),
        (1000, 0x100, True),
        (1000, None, False),
        (1000, 0, True),
    ):
        owned(
            machines,
            case(
                water=2,
                samples=[(height, material)] + [(1000, 0x200)] * 3,
                escape={1: [1, 1]},
            ),
            position=[50, 0, 50] if blocked else [0, 0, 0],
        )
        count += 1
    for mask in (-1, 16, 127):
        owned(
            machines,
            case(
                origin=[11, 22, 33, mask],
                escape={mask: [1000, -1001]},
                position=[2147483647, 0, -2147483648],
                input=0x40,
            ),
            position=[
                signed(2147483647 + short(50000)),
                0,
                signed(-2147483648 + short(-50050)),
            ],
            input=0,
        )
        count += 1
    owned(
        machines,
        case(
            water=2,
            samples=[(1000, 0x200)] * 4,
            on_query_0=dict(position=[100, 100, -100], surface=50),
        ),
        position=[100, 100, -100],
    )
    if machines[0].queries != [
        [-500, -500, -500, 2],
        [600, -450, -600, 2],
        [-400, -450, 400, 2],
        [600, -450, 400, 2],
    ]:
        raise ValueError("surface probes cached callback-side position/surface changes")
    count += 1
    for action, initial, added in itertools.product(
        (0x521, 0x522), range(16), range(16)
    ):
        mask = initial | added
        samples = [(-1 if initial & (1 << i) else 1000, 0x200) for i in range(4)]
        samples += [(0, 0 if added & (1 << i) else 0x200) for i in range(4)]
        owned(
            machines,
            case(action=action, water=2, samples=samples, escape={mask: [1000, -1001]}),
            position=[
                short(100000) if mask else 0,
                150 if action == 0x521 else 0,
                short(-100100) if mask else 0,
            ],
        )
        if len(machines[0].queries) != 8 or machines[0].queries[4:] != [
            [x, -100, z, 2]
            for x, z in ((-1000, -1000), (1000, -1000), (-1000, 1000), (1000, 1000))
        ]:
            raise ValueError(
                "dive probes lost their larger radius or retained border mask"
            )
        count += 1
    return count


def check_surface(machines):
    count = 0
    for action, held, previous, water in itertools.product(
        (0x500, 0x501), (0, 0x10, 0x40, 0x50, 0xC010, 0xC040), (0, 0x8000), (-1, 1, 3)
    ):
        recovering = water < 1 or not held & (0x10 if action == 0x500 else 0x40)
        attack = not recovering and bool(held & 0x8000 and not previous & 0x8000)
        jump = not recovering and not attack and bool(held & 0x4000)
        owned(
            machines,
            case(action=action, input=held, previous=previous, water=water),
            action=0 if recovering else 0x900 if attack else 0x600 if jump else action,
            calls=[["attack"]] if attack else [["jump"]] if jump else [],
        )
        count += 1
    owned(machines, case(action=0x500, request=0x501, input=0x10), action=0)
    count += 1
    for duration, delta in itertools.product(
        (-32768, -3, -1, 0, 1, 3, 32767), (-1, 0, 1)
    ):
        frame = trunc(duration, 2) + delta
        owned(
            machines,
            case(action=0x500, duration=duration, frame=frame, input=0x10, water=1),
            calls=([["splash", 2]] if frame == 0 or delta == 0 else [])
            + ([["splash", 3]] if frame == 0 else []),
        )
        count += 1
    for turn, held in itertools.product(
        (-32768, -81, -1, 0, 81, 32767), (0x20, 0x80, 0xA0)
    ):
        owned(
            machines,
            case(input=held, turn=turn, rotation=[7, 32760, 11]),
            rotation=[7, short(32760 + (turn if held & 0x20 else -turn)), 11],
        )
        count += 1
    for pitch, frame, loops, seed in itertools.product(
        (-32768, -3, -1, 0, 3, 32767), (0, 1, 2), (-1, 0, 1), (0, 1)
    ):
        random = loops <= 0 and frame != 1
        splash = 2 if loops <= 0 and frame == 1 else 3 if random and seed == 0 else None
        owned(
            machines,
            case(
                action=0x510,
                rotation=[pitch, 0, 0],
                frame=frame,
                loops=loops,
                seed=seed,
            ),
            action=0x512 if loops > 0 else 0x510,
            random=int(random),
            rotation=[
                0 if loops > 0 else trunc(pitch, 2) if splash == 3 else pitch,
                0,
                0,
            ],
            calls=[["splash", splash]] if splash else [],
        )
        count += 1
    for depth, held, previous, camera_actor, selected in itertools.product(
        (999, 1000, 1999, 2000),
        (0, 0x10, 0x800, 0x4000, 0x1000, 0x5810),
        (0, 0x1000),
        (False, True),
        (0, 3),
    ):
        action = (
            0x536
            if held & 0x800 and depth >= 1000
            else 0x521
            if held & 0x4000 and depth >= 2000
            else 0x514
            if held & 0x1000
            and not previous & 0x1000
            and camera_actor
            and selected == 0
            else 0x511
            if held & 0x10
            else 0x512
        )
        owned(
            machines,
            case(
                bottom=depth,
                input=held,
                previous=previous,
                camera_actor=camera_actor,
                selected=selected,
                count=0,
            ),
            action=action,
        )
        count += 1
    return count


def check_banks(machines):
    count = 0
    samples = ((-1, 0), (0, 0), (1, 0), (-1, 0x200), (0, None))
    for left, right, held, depth in itertools.product(
        samples, samples, (0, 0x10, 0x4010), (1999, 2000)
    ):
        land = left[1] == right[1] == 0 and left[0] <= 0 and right[0] <= 0
        action = (
            0x520
            if land
            else 0x521
            if held & 0x4000 and depth >= 2000
            else 0x512
            if not held & 0x10
            else 0x511
        )
        owned(
            machines,
            case(action=0x511, samples=[left, right], input=held, bottom=depth),
            action=action,
        )
        if (
            len(machines[0].queries) != 2
            or machines[0].queries[0][0] <= machines[0].queries[1][0]
        ):
            raise ValueError(
                "swim bank probes lost both sides or left-before-right order"
            )
        count += 1
    owned(
        machines,
        case(
            action=0x511,
            samples=[(0, 0), (0, 0)],
            input=0x10,
            on_query_1=dict(position=[0, -1, 0]),
        ),
        action=0x511,
    )
    return count + 1


def check_underwater(machines):
    count = 0
    for held, previous, selected, quantity in itertools.product(
        (0, 0x10, 0x4000, 0x1000, 0x5010), (0, 0x5000), (0, 3), (0, 255)
    ):
        action = (
            0x533
            if held & 0x4000 and not previous & 0x4000
            else 0x537
            if held & 0x1000 and not previous & 0x1000 and selected == 3 and quantity
            else 0x531
            if held & 0xF0
            else 0x530
        )
        owned(
            machines,
            case(
                action=0x530,
                input=held,
                previous=previous,
                selected=selected,
                count=quantity,
            ),
            action=action,
        )
        count += 1
    for action, held, pitch, turn in itertools.product(
        (0x531, 0x533, 0x534),
        range(0, 256, 16),
        (-513, -512, -511, 0, 511, 512, 513),
        (-81, 0, 81),
    ):
        speed = trunc(turn, 2) if action == 0x531 else turn
        yaw, expected_pitch = 32760, pitch
        if held & 0x20:
            yaw = short(yaw + speed)
        if held & 0x80:
            yaw = short(yaw - speed)
        if held & 0x10 and expected_pitch < 512:
            expected_pitch = short(expected_pitch + speed)
        if held & 0x40 and expected_pitch > -512:
            expected_pitch = short(expected_pitch - speed)
        velocity = (
            [-16384, -1, 16383]
            if action == 0x531
            else [0, 0, 0]
            if held
            else [-32768, -3, 32767]
        )
        owned(
            machines,
            case(
                action=action,
                input=held,
                rotation=[pitch, 32760, 29],
                turn=turn,
                velocity=[-32768, -3, 32767],
                speeds=[0, 0],
            ),
            rotation=[expected_pitch, yaw, 29],
            velocity=velocity,
            action=0x530 if action == 0x531 and not held else action,
        )
        count += 1
    for action, loops, bits in itertools.product(
        (0x533, 0x534), (-32768, -31, -30, -1, 0, 1, 2), range(128)
    ):
        kicks = bits.bit_count()
        next_action, next_loop = action, loops
        if action == 0x533:
            if loops > 0:
                next_loop = -1
            elif loops < 0:
                next_loop = short(loops - 1)
                if next_loop <= -31:
                    next_action = 0x530
                elif kicks >= 3:
                    next_action = 0x534
                elif kicks:
                    next_loop = 0
        elif loops >= 2:
            next_action = 0x533
        elif loops and kicks >= 3:
            next_loop = 0
        owned(
            machines,
            case(
                action=action,
                loops=loops,
                history=[0x4000 if bits & (1 << i) else 0x8000 for i in range(7)],
            ),
            action=next_action,
            loops=next_loop,
        )
        count += 1
    for action, loops, held in itertools.product(
        (0x533, 0x534), (-30, -1, 2), (0x4000, 0x4800, 0x48F0)
    ):
        result = owned(
            machines,
            case(
                action=action,
                loops=loops,
                input=held,
                speeds=[0, 0],
                history=[0x4000] * 7,
            ),
        )
        if held & 0x800:
            assert_record(result["action"], 0x532, "dive input overrides kick requests")
        else:
            assert_record(
                result["velocity"], [0, 0, 0], "jump alone applies swim velocity"
            )
        count += 1
    return count


def check_grapple(machines):
    count = 0
    for frame, loops, held in itertools.product(
        (1, 2), (-1, 0, 1), (0, 0x1000, 0x8000, 0x9000)
    ):
        action = (
            0x515
            if frame != 1 and loops <= 0 and not held & 0x1000
            else 0x512
            if frame != 1 and loops <= 0 and held == 0x9000
            else 0x514
        )
        owned(
            machines,
            case(
                action=0x514,
                frame=frame,
                loops=loops,
                input=held,
                camera=0x10014,
                old_camera=0x20013,
            ),
            action=action,
            camera_word=20 if frame == 1 else 0x20013 if action == 0x512 else 0x10014,
            old_camera_word=0x10014 if frame == 1 else 0x20013,
            loops=-1 if frame != 1 and loops > 0 else loops,
            count=3,
            calls=[["voice", 32]]
            if frame == 1
            else [["sound", 6]]
            if action == 0x512
            else [],
        )
        count += 1
    for status, turn in itertools.product(
        (-1, 0, 1, 2, 0x10000), (-32768, -1501, -1, 0, 1500, 1501, 32767, 0x105DC)
    ):
        delta = short(turn)
        owned(
            machines,
            case(
                action=0x515,
                frame=1,
                grapple=status,
                turn_reply=turn,
                rotation=[17, 32760, 29],
                tick=0,
                water=1,
                aim_pad=12345,
            ),
            action=0x512 if status < 0 else 0x515,
            rotation=[
                17,
                32760 if status < 0 or delta > 1500 else short(32760 + delta),
                29,
            ],
            camera_word=2 if status < 0 else 19,
            calls=[["launch", [0, -1000, -4096]], ["grapple"]]
            + ([] if status < 0 else [["voice", 33], ["splash", 3]]),
        )
        if [e for e in machines[0].events if e[0] == "aim_pad"] != [["aim_pad", 12345]]:
            raise ValueError("swimming grapple lost aim padding")
        count += 1
    for status, loops in itertools.product((-1, 0, 1, 2, 0x10001), (-1, 0, 1)):
        owned(
            machines,
            case(
                action=0x515,
                grapple=status,
                loops=loops,
                tick=0,
                water=1,
                aim=[0, -1000, -1000],
            ),
            action=0x804 if status == 1 else 0x515 if status == 0 else 0x512,
            root_rotation=[511, 0, 0] if status == 1 else [10, 111, 20],
            calls=[["grapple"]]
            + (
                [["publish"], ["voice", 22], ["splash", 1], ["splash", 3]]
                if status == 1
                else []
                if status == 0
                else [["splash", 3]]
            ),
        )
        count += 1
    owned(
        machines,
        case(action=0x515, grapple=1, on_grapple=dict(aim=[0, -1000, -1000])),
        root_rotation=[511, 0, 0],
    )
    owned(
        machines,
        case(
            action=0x514,
            frame=1,
            loops=2,
            input=0x9000,
            on_voice=dict(camera_word=0x10013),
        ),
        camera_word=0x10013,
        action=0x514,
    )
    return count + 2


def check_transitions(machines):
    count = 0
    for action, frame, loops, kind in itertools.product(
        (0x513, 0x522), (1, 2), (-1, 0, 1), (0, 2)
    ):
        calls = []
        if frame == 1:
            calls.append(["splash", 1])
            if action == 0x513 and kind != 2:
                calls.append(["weapon", 0])
            elif action == 0x522 and kind == 2:
                calls.append(["grip", 0, 3, 1])
        if action == 0x513 and loops > 0:
            calls += [["root"], ["voice", 21], ["voice", 11]]
        result = owned(
            machines,
            case(
                action=action,
                frame=frame,
                loops=loops,
                kind=kind,
                flags=0x200000,
                input=0x8000,
                mode=-7,
                rotation=[-3, 0, 29],
                samples=[(1000, 0x200)] * 4,
            ),
            calls=calls,
        )
        if action == 0x513 and loops > 0:
            assert_record(
                [
                    result[k]
                    for k in (
                        "action",
                        "mode",
                        "frame",
                        "motion",
                        "position",
                        "velocity",
                    )
                ],
                [0x606, -7, 5, 0x513, [0, -80, 0], [0, -456, -150]],
                "failed leap selection retains forced frame and request mode",
            )
        count += 1
    for height, kind in itertools.product(
        (-32768, -201, -200, -199, -1, 0, 32767), (0, 2)
    ):
        owned(
            machines,
            case(
                action=0x521,
                loops=1,
                bottom=999,
                model_height=height,
                kind=kind,
                samples=[(1000, 0x200)] * 4,
                root_pad=12345,
                flags=0x40,
            ),
            action=0x530,
            mode=1,
            height=trunc(height + 200, 2),
            position=[100, -400, 100],
            position_pad=12345,
            rotation=[0, 0, 0],
            calls=([["weapon", 1]] if kind != 2 else [])
            + [["point"], ["size"], ["root"]],
        )
        count += 1
    owned(
        machines,
        case(
            action=0x513,
            frame=1,
            loops=1,
            input=0x8000,
            on_splash=dict(loops=0, kind=2),
        ),
        calls=[["splash", 1]],
        action=0x513,
    )
    owned(
        machines,
        case(
            action=0x522,
            frame=1,
            samples=[(1000, 0x200)] * 4,
            on_splash=dict(kind=2, flags=0x200000),
        ),
        calls=[["splash", 1], ["grip", 0, 3, 1]],
    )
    count += 2
    for water, frame, loops in itertools.product(
        (-1, 0, 1, 3), (1, 39, 40, 32767), (-1, 0, 1)
    ):
        owned(
            machines,
            case(action=0x520, frame=frame, loops=loops, water=water),
            action=0 if frame != 1 and loops > 0 else 0x520,
            velocity=[0, -456 if water == -1 else -15, -20 if water == -1 else -45]
            if frame >= 40
            else [123, -456, 789],
            calls=[["splash", 2]] if frame == 1 else [],
        )
        count += 1
    owned(
        machines,
        case(action=0x520, frame=1, loops=1, on_splash=dict(frame=40, water=-1)),
        action=0x520,
        velocity=[0, -456, -20],
    )
    count += 1
    for pitch, frame, loops in itertools.product(
        (-32768, -3, -1, 0, 3, 32767), (1, 2), (-1, 0, 1)
    ):
        flips = frame != 1 and loops > 0
        owned(
            machines,
            case(action=0x532, frame=frame, loops=loops, rotation=[pitch, 32760, 29]),
            action=0x530 if flips else 0x532,
            rotation=[trunc(pitch, 2), short(32760 + 2048) if flips else 32760, 29],
            root_rotation=[10, 0 if flips else 111, 20],
            calls=[["voice", 26]] if frame == 1 else [["splash", 5]] if flips else [],
        )
        count += 1
    for loops in (-32768, -1, 0, 1, 32767):
        owned(
            machines,
            case(action=0x535, loops=loops),
            action=0x530 if loops > 0 else 0x535,
        )
        count += 1
    owned(
        machines,
        case(
            action=0x521,
            frame=1,
            water=2,
            samples=[(1000, 0x200)] * 8,
            on_splash=dict(bottom=0, surface=500, position=[0, 2147483647, 0]),
        ),
        action=0x512,
        position=[0, -2147483499, 0],
        calls=[["splash", 2]],
    )
    count += 1
    for water, tick, loops, frame in itertools.product(
        (-1, 3), (-2147483648, -31, -30, -1, 0, 1, 29, 30, 2147483647), (-1, 0), (0, 2)
    ):
        splash = water != 3 and (loops >= 0 and frame == 0 or tick % 30 == 0)
        owned(
            machines,
            case(action=-1, water=water, tick=tick, loops=loops, frame=frame),
            calls=[["splash", 3]] if splash else [],
        )
        count += 1
    return count


def check_breath(machines):
    count = 0
    for breath in (0, 1, 99, 100, 101, 255):
        owned(machines, case(breath=breath), entry=AIR, breath=100, calls=[])
        count += 1
    for duration, delta, loops, quantity in itertools.product(
        (-32768, -3, -1, 0, 1, 2, 3, 30, 32767), (-1, 0, 1), (-1, 0, 1), (0, 1, 255)
    ):
        frame = trunc(duration, 2) + delta
        used = loops <= 0 and frame != 1 and delta == 0
        owned(
            machines,
            case(
                action=0x537,
                duration=duration,
                frame=frame,
                loops=loops,
                count=quantity,
            ),
            action=0x530 if loops > 0 else 0x537,
            count=(quantity - 1) & 255 if loops <= 0 and frame == 1 else quantity,
            breath=100 if used else 70,
            calls=[["bubbles", 2]] if used else [],
        )
        count += 1
    for held, frame, seed, request, turn in itertools.product(
        (0, 0x800, 0x820, 0x8A0),
        (1, 2),
        (0, 1),
        (0x536, 0x512),
        (-32768, -1, 81, 32767),
    ):
        action = request if held & 0x800 else 0x512
        calls = ([["tube", 23]] if frame == 1 else []) + (
            [["tube", None]] if action != 0x536 else []
        )
        if seed == 0:
            calls.append(["splash", 3])
        owned(
            machines,
            case(
                action=0x536,
                request=request,
                input=held,
                frame=frame,
                seed=seed,
                turn=turn,
            ),
            action=action,
            calls=calls,
            random=1,
            rotation=[0, trunc(turn, 3) if held & 0xA0 else 0, 0],
        )
        count += 1
    owned(
        machines,
        case(action=0x536, frame=1, input=0x800, on_tube_on=dict(action=0x512)),
        calls=[["tube", 23], ["tube", None]],
    )
    return count + 1


def replay(machines, directory, volume):
    registries = load_actor_motions(machines, directory, CLIPS)
    files = volume_files(File(volume))
    map_id, ids, counts = None, None, Counter()
    with (directory / "jp-swimming-oracle.jsonl").open() as records:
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
                f"JP swimming {map_id}:{counts[map_id]}",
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
        raise ValueError("run the exact GAME.EXE build before swimming checks")
    machines = [SwimmingMachine(original), SwimmingMachine(rebuilt)]
    for name, check in (
        ("borders", check_borders),
        ("surface", check_surface),
        ("banks", check_banks),
        ("underwater", check_underwater),
        ("grapple", check_grapple),
        ("transitions", check_transitions),
        ("breath", check_breath),
    ):
        print(
            f"Swimming {name}: {check(machines)} owned cases pass original/rebuilt instructions",
            flush=True,
        )
    if args.private:
        counts = replay(machines, args.private, args.volume)
        print(
            f"Existing JP swimming oracle: {sum(counts.values())} records across {len(counts)} maps pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
