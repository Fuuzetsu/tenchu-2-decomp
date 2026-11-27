#!/usr/bin/env python3
"""Check ledge entry/control against retail and the existing private JP oracle.

Owned cases supply selected terrain/entry replies. Private replay executes
real terrain queries, motion selection, recovery and movement, retaining the
old oracle's root-position, audio, rumble and tangent boundaries. These are
instruction fixtures, not ordinary-play validation.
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
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_recovery import ACTION, CURRENT_MAP, INPUT, RECOVER, SPEED
from check_actor_setup import read, write
from check_geometry import MOVE_SPEED, ROOT, Machine, short, signed
from check_graphics import get, put
from disc import File, volume_files

ENTRY, CONTROL, DRAFT = 0x80021F5C, 0x80026100, 0x801A0000
HEIGHT, VOICE, SOUND, RUMBLE = 0x8002D960, 0x8001EC68, 0x8001ECB4, 0x8001FCBC
CHECK, TICK, STORY, CAMERA, CAMERA_ACTOR = (
    0x8008E800,
    0x8008EAA4,
    0x8008E9C8,
    0x8008EBC8,
    0x8008EBD4,
)
ACTOR, POSITION, ROTATION, MODEL = 0x801C0000, 0x801C1000, 0x801C1020, 0x801C2000
CLIPS, NODES, STATS = 0x80160000, 0x80190000, ACTOR + 0x800
MISSING, STACK = -0x80000000, 0x801FF000
SAVED = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]


class LedgeMachine(Machine):
    def __init__(self, image, entry=ENTRY):
        super().__init__(image)
        self.entry = entry
        self.row = {}
        self.events = []
        self.calls = []
        self.queries = []
        self.entries = []
        for address in (
            ENTRY,
            HEIGHT,
            MOVE_SPEED,
            CHANGE,
            RECOVER,
            COMMIT_ROOT,
            VOICE,
            RUMBLE,
            SOUND,
            TANGENTS,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        result = 0
        if address == ENTRY:
            self.entries.append(read(self, POSITION + 4, "<i")[0])
            self.events.append(("entry", self.entries[-1]))
            responses = self.row.get("entries")
            if responses is not None:
                index = len(self.entries) - 1
                if index >= len(responses):
                    raise ValueError("unexpected extra ledge check")
                result, changed_y = responses[index]
                if changed_y is not None:
                    write(self, POSITION + 4, "<i", changed_y)
            else:
                if self.entry != ENTRY:
                    cpu.reg_write(mips.UC_MIPS_REG_PC, self.entry)
                return
        elif address == HEIGHT:
            self.queries.append(tuple(map(signed, args)))
            self.events.append(("height", self.queries[-1], get(self, TERRAIN, 28)))
            responses = self.row.get("heights")
            if responses is None:
                return
            index = len(self.queries) - 1
            if index >= len(responses):
                raise ValueError("unexpected extra terrain query")
            response = responses[index]
            result = response["floor"]
            node = NODES + index * 16 if response.get("node", True) else 0
            write(self, TERRAIN + 8, "<2I", read(self, TERRAIN + 12, "<I")[0], node)
            write(self, TERRAIN + 16, "<H", response.get("material", 0))
            write(self, TERRAIN + 24, "<I", index)
        elif address == MOVE_SPEED:
            self.events.append(("move", args[0] == ACTOR + 0x34, *map(short, args[1:])))
            return
        elif address == CHANGE:
            self.events.append(("change", short(args[0]), short(args[1])))
            if not self.row.get("supply_change"):
                return
            result = self.row.get("change_result", short(args[0]))
        elif address == RECOVER:
            self.events.append(("recover",))
            return
        elif address == COMMIT_ROOT:
            self.events.append(("root",))
            self.calls.append(["root"])
        elif address == TANGENTS:
            self.events.append(("tangents", *args[:1]))
        else:
            name, count = {
                VOICE: ("voice", 2),
                RUMBLE: ("rumble", 3),
                SOUND: ("sound", 2),
            }[address]
            self.events.append((name, *args[:count]))
            self.calls.append([name, *args[1:count]])
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine):
    put(machine, ACTOR - 8, b"\x69" * 8 + bytes(0x4000) + b"\x96" * 8)
    for address, pointer in (
        (CURRENT, ACTOR),
        (POSITION_GLOBAL, POSITION),
        (MOTION_GLOBAL, ACTOR + 0x78),
        (ROTATION_GLOBAL, ROTATION),
        (VELOCITY_GLOBAL, ACTOR + 0x34),
        (STATS_GLOBAL, STATS),
        (ACTOR + 0x2C, POSITION),
        (ACTOR + 0x30, ROTATION),
        (ACTOR + 0x60, MODEL),
        (ACTOR + 0x88, MODEL),
        (ACTOR + 0x90, MODEL + 0x1800),
        (MODEL, MODEL + 0x1000),
    ):
        write(machine, address, "<I", pointer)
    write(machine, MODEL + 0x1006, "<h", 20)
    write(machine, POSITION + 12, "<i", -1234567)
    write(machine, ROTATION + 6, "<h", 0x1234)
    write(machine, ACTOR + 0x3A, "<h", 0x2345)


def prepare(machine, row, registry=0):
    machine.row = row
    for sequence in (machine.calls, machine.events, machine.queries, machine.entries):
        sequence.clear()
    write(machine, ACTOR, "<I", row.get("flags", 0))
    write(machine, ACTOR + 4, "<2B", row["kind"], row.get("state", row["action"] >> 8))
    write(machine, ACTOR + 8, "<h", row["health"])
    write(machine, ACTOR + 12, "<2H", row["width"] & 65535, row["height"] & 65535)
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, ACTOR + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    write(machine, ACTOR + 0x80, "<2I", 0x12345, CLIPS + row["clip"] * 128)
    write(machine, ACTOR + 0x8C, "<I", registry)
    write(machine, ACTOR + 0x110, "<iH", row["ground"], row["material"])
    write(machine, POSITION, "<3i", *row["position"])
    write(machine, ROTATION, "<3h", 0, row["yaw"], 0)
    write(machine, INPUT, "<H2h", row["input"], row["request"], row.get("speed", 0))
    write(machine, PLAYER, "<I", ACTOR if row["player"] else 0)
    write(machine, CAMERA_ACTOR, "<I", row.get("camera_actor", ACTOR))
    write(machine, CAMERA, "<i", row["camera"])
    write(machine, CHECK, "<i", row["check"])
    write(machine, TICK, "<i", row["tick"])
    write(machine, CURRENT_MAP, "<h", row["map"])
    write(machine, STORY, "<h", row["trigger"])
    write(machine, 0x80010008, "<I", row.get("unlocked", 0))
    put(machine, TERRAIN, bytes(28))
    write(machine, TERRAIN, "<I", MAP)
    for index, response in enumerate(row.get("heights") or []):
        write(
            machine,
            NODES + index * 16,
            "<8h",
            0,
            0,
            *response.get("bounds", (0, 0, 300, 300)),
            short(response.get("node_material", response.get("material", 0))),
            response.get("division", -1),
        )
    if "duration" in row:
        write(
            machine,
            CLIPS + row["clip"] * 128,
            "<6h",
            row["clip"],
            row["duration"],
            0,
            0,
            79,
            -13,
        )


def invoke(machine, row, ids, registry):
    prepare(machine, row, registry)
    saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
    for register, value in zip(SAVED, saved):
        machine.cpu.reg_write(register, value)
    result = machine.call(
        ENTRY if row["op"] == "entry" else CONTROL, instruction_limit=2000000
    )
    if (
        machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != STACK
        or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != 0x8008E464
        or [machine.cpu.reg_read(register) for register in SAVED] != saved
    ):
        raise ValueError("ledge routine failed to restore stack or saved registers")
    for name, observed in (("heights", machine.queries), ("entries", machine.entries)):
        if row.get(name) is not None and len(row[name]) != len(observed):
            raise ValueError(f"unused {name} responses: {row}")
    current, last = (
        read(machine, TERRAIN + 12, "<I")[0],
        read(machine, TERRAIN + 8, "<I")[0],
    )
    actual = dict(
        action=read(machine, ACTION, "<h")[0],
        mode=read(machine, SPEED, "<h")[0],
        input=read(machine, INPUT, "<H")[0],
        position=list(read(machine, POSITION, "<3i")),
        velocity=list(read(machine, ACTOR + 0x34, "<3h")),
        yaw=read(machine, ROTATION + 2, "<h")[0],
        mask=read(machine, ACTOR + 0x80, "<I")[0],
        motion=read(machine, ACTOR + 0x78, "<h")[0],
        clip=read(machine, read(machine, ACTOR + 0x84, "<I")[0], "<h")[0],
        frame=read(machine, ACTOR + 0x7A, "<h")[0],
        loops=read(machine, ACTOR + 0x7C, "<h")[0],
        state=read(machine, ACTOR + 5, "<B")[0],
        check=read(machine, CHECK, "<i")[0],
        camera=read(machine, CAMERA, "<i")[0] == 19,
        trigger=read(machine, STORY, "<h")[0] != 0,
        unlocked=read(machine, 0x80010008, "<B")[0],
        current=ids[current] if ids else current,
        last=ids[last] if ids else last,
        material=read(machine, TERRAIN + 16, "<H")[0],
        index=read(machine, TERRAIN + 24, "<H")[0],
        result=bool(result) if row["op"] == "entry" else False,
        calls=machine.calls[:],
    )
    return actual, (
        get(machine, ACTOR - 8, 0x4010),
        get(machine, CURRENT, 48),
        get(machine, CHECK, 32),
        get(machine, STORY - 8, 12),
        get(machine, CAMERA, 16),
        get(machine, 0x80010008, 8),
        machine.events[:],
    )


def run(machines, row, ids=None, registry=0):
    results = [invoke(machine, row, ids, registry) for machine in machines]
    if results[0] != results[1]:
        raise ValueError(
            f"original/rebuilt/draft ledge state or calls differ: {row}; {results[0][0]} != {results[1][0]}"
        )
    return results[0][0]


def surface(floor, **changes):
    return dict(floor=floor) | changes


def ledge_case(**changes):
    return (
        dict(
            op="entry",
            map=0,
            kind=0,
            clip=0,
            action=0,
            request=-1234,
            frame=0,
            loops=0,
            health=100,
            position=[0, 0, 0],
            yaw=0,
            width=400,
            height=1800,
            ground=2000,
            material=0,
            velocity=[113, -99, -317],
            input=0,
            player=True,
            camera=19,
            check=0,
            tick=1,
            trigger=0,
            speed=-5678,
            duration=41,
            supply_change=True,
            heights=[surface(1000)] + [surface(-2000) for _ in range(4)],
        )
        | changes
    )


def owned(machines, row, **expected):
    for machine in machines:
        initialize(machine)
    actual = run(machines, row)
    if {key: actual[key] for key in expected} != expected:
        raise ValueError(
            f"ledge edge differs: {row}; expected {expected}; got {actual}"
        )
    for machine in machines:
        if (
            get(machine, ACTOR - 8, 8) != b"\x69" * 8
            or get(machine, ACTOR + 0x4000, 8) != b"\x96" * 8
            or read(machine, POSITION + 12, "<i")[0] != -1234567
            or read(machine, ROTATION + 6, "<h")[0] != 0x1234
            or read(machine, ACTOR + 0x3A, "<h")[0] != 0x2345
        ):
            raise ValueError("ledge operation changed guards or vector pads")
    return actual


def check_entry(machines):
    count = 0
    for changes in (
        dict(health=0),
        dict(health=-1),
        dict(state=10),
        dict(request=0x605),
        dict(request=0x602),
        dict(ground=1799),
        dict(kind=0x11),
        dict(kind=0x1A),
        dict(kind=0x70),
        dict(kind=0x7F),
    ):
        owned(
            machines,
            ledge_case(heights=[], **changes),
            result=False,
            position=[0, 0, 0],
            action=changes.get("request", -1234),
            mode=-5678,
            calls=[],
        )
        count += 1
    for floor in (MISSING, -1, 0):
        owned(machines, ledge_case(heights=[surface(floor)]), result=False, calls=[])
        count += 1
    for kind, health, response in (
        (0, 1, 0x400),
        (0x6F, 32767, -1),
        (0x80, 100, 0x400),
    ):
        owned(
            machines,
            ledge_case(kind=kind, health=health, change_result=response),
            result=True,
            action=0x400,
            mode=-1,
            position=[0, -200, 200],
            calls=[["voice", 20], ["rumble", 2, 1]],
        )
        if [event for event in machines[0].events if event[0] == "move"] != [
            ("move", False, speed, 0, angle)
            for speed, angle in ((900, -448), (700, 0), (900, 448), (200, 0), (-200, 0))
        ]:
            raise ValueError("ledge fan/search/final-offset order differs")
        count += 1

    # Existing hangs adjust height without selecting an action or playing sound.
    for height, delta in itertools.product(
        (-32768, -1, 0, 1599, 1600, 1800, 32767, 32768, 65535),
        (-401, -400, 0, 400, 401),
    ):
        reach = 1800 if short(height) < 1600 else 2000
        floor = -reach + delta
        allowed = abs(delta) <= 400
        owned(
            machines,
            ledge_case(
                action=0x401,
                height=height,
                ground=short(height),
                heights=[surface(1000), surface(floor)],
            ),
            result=allowed,
            position=[0, floor + short(height) if allowed else 0, 0],
            action=-1234,
            mode=-5678,
            calls=[],
        )
        count += 1
    for width in (-32768, -401, -3, -1, 0, 1, 3, 4, 32767, 65535):
        owned(
            machines,
            ledge_case(
                action=0x401, width=width, heights=[surface(1000), surface(-2000)]
            ),
            result=True,
            position=[0, -200, 0],
        )
        quarter = abs(short(width)) // 4 * (-1 if short(width) < 0 else 1)
        if ("move", False, short(quarter * 5), 0, 0) not in machines[0].events:
            raise ValueError("ledge width division/narrowing differs")
        count += 1
    for y in (MISSING, MISSING + 1000, 0x7FFFFFFF):
        allowed = y != 0x7FFFFFFF
        floor = signed(y - 2000)
        responses = [surface(y + 1 if allowed else 0)]
        if allowed:
            responses.append(surface(floor))
        owned(
            machines,
            ledge_case(action=0x401, position=[1, y, -1], heights=responses),
            result=allowed,
            position=[1, signed(floor + 1800) if allowed else y, -1],
        )
        if machines[0].queries[0] != (1, signed(y - 2300), -1, 2):
            raise ValueError("ledge sample-height wrap differs")
        count += 1
    # abs(INT_MIN) remains negative in retail and passes the 400-unit bound.
    owned(
        machines,
        ledge_case(
            action=0x401, heights=[surface(1000), surface(signed(MISSING - 2000))]
        ),
        result=True,
        position=[0, 0x7FFFFF38, 0],
    )
    count += 1

    blocked = {(1, 3), (2, 1), (3, 1), (3, 2)}
    for previous, new in itertools.product(range(4), repeat=2):
        allowed = (previous, new) not in blocked
        for action in (0, 0x401):
            responses = [surface(1000)] + [surface(-2000, material=new << 12)] * (
                1 if action else 3
            )
            if not action and allowed:
                responses.append(surface(-2000))
            owned(
                machines,
                ledge_case(action=action, material=previous << 12, heights=responses),
                result=allowed,
            )
            count += 1
    for material in (0x100, 0x200, 0x800, 0xF00, 0x8001, 0xC0FF):
        allowed = not material & 0xF00
        owned(
            machines,
            ledge_case(
                action=0x401, heights=[surface(1000), surface(-2000, material=material)]
            ),
            result=allowed,
        )
        count += 1

    for node_material, yaw in itertools.product((0, 0x4000, 0x8000, 0xC000), (0, 1024)):
        allowed = node_material < 0x8000 or (node_material == 0x8000) == bool(
            yaw & 0x400
        )
        responses = [
            surface(1000),
            surface(-2000),
            surface(-2000, node_material=node_material),
            surface(-2000),
        ]
        if allowed:
            responses.append(surface(-2000))
        owned(machines, ledge_case(yaw=yaw, heights=responses), result=allowed)
        count += 1
    for failed_side, extent, division, present in itertools.product(
        (0, 2), (199, 200), (-1, 0), (False, True)
    ):
        allowed = extent == 200 and division == -1 and present
        fan = [surface(-2000) for _ in range(3)]
        fan[failed_side] = surface(1)
        fan[1] = surface(
            -2000, bounds=(0, 0, extent, 200), division=division, node=present
        )
        responses = [surface(1000)] + fan + ([surface(-2000)] if allowed else [])
        owned(machines, ledge_case(heights=responses), result=allowed)
        count += 1
    # A failed diagonal fan retries at the next cardinal angle. The retry's
    # centre node is discarded, so its slope cannot replace the outer-height test.
    for side_height, center_height in itertools.product(
        (-2000, -1999), (-2000, MISSING)
    ):
        allowed = side_height == -2000 and center_height != MISSING
        responses = [
            surface(1000),
            surface(MISSING),
            surface(-2000),
            surface(-2000),
            surface(-2000),
            surface(center_height, node_material=0xC000),
            surface(side_height),
        ]
        if allowed:
            responses.append(surface(-2000))
        owned(machines, ledge_case(yaw=512, heights=responses), result=allowed)
        moves = [event for event in machines[0].events if event[0] == "move"]
        if [event[-1] for event in moves[:6]] != [64, 512, 960, 576, 1024, 1472]:
            raise ValueError("diagonal/cardinal fan angles differ")
        count += 1
    for yaw in (-32768, -1, 255, 256, 767, 768, 4095, 32767):
        owned(machines, ledge_case(yaw=yaw), result=True, yaw=(yaw + 256) & 0xE00)
        count += 1
    for floor in (MISSING, -1801, -1800, -1799):
        owned(
            machines,
            ledge_case(
                heights=[surface(1000)] + [surface(-2000)] * 3 + [surface(floor)]
            ),
            result=floor == -1801,
        )
        count += 1
    for steps in (1, 14, 15):
        responses = [surface(1000)] + [surface(-2000)] * 3 + [surface(1000)] * steps
        if steps < 15:
            responses.append(surface(-2000))
        owned(machines, ledge_case(heights=responses), result=steps < 15)
        count += 1
    for x, z in itertools.product(
        (-1000, -999, 0, 999, 1000), (-113000, -112999, -112000, -111999)
    ):
        unlocked = -1000 < x < 1000 and -113000 < z <= -112000
        owned(
            machines,
            ledge_case(width=0, map=23, position=[x, 0, z], unlocked=0x1234565A),
            result=True,
            trigger=unlocked,
            unlocked=0xDA if unlocked else 0x5A,
            calls=[["voice", 20], ["rumble", 2, 1]]
            + ([["sound", 1]] if unlocked else []),
        )
        count += 1
    for trigger, map_id in itertools.product((-32768, -1, 0, 1), (22, 23, 24)):
        unlocked = trigger == 0 and map_id == 23
        owned(
            machines,
            ledge_case(width=0, map=map_id, position=[0, 0, -112000], trigger=trigger),
            result=True,
            trigger=bool(trigger) or unlocked,
            unlocked=0x80 if unlocked else 0,
        )
        count += 1
    return count


def control_case(**changes):
    return ledge_case(op="control", action=0x401, heights=[], entries=[]) | changes


def check_control(machines):
    count = 0
    # Both lateral probes run before either bit is cleared, even when only
    # one direction was held. Unrelated input and the vector pads survive.
    for held, left, right in itertools.product(
        (0x20, 0x80, 0xA0), (MISSING, 0, 1), (MISSING, 0, 1)
    ):
        expected_input = (
            held & ~(0x80 if left <= 0 else 0) & ~(0x20 if right <= 0 else 0)
        )
        owned(
            machines,
            control_case(
                action=0x404,
                input=held | 0x800,
                heights=[surface(left), surface(right)],
            ),
            input=expected_input | 0x800,
            velocity=[113, 0, -317],
            action=-1234,
        )
        if machines[0].queries != [(400, -1800, 0, 1), (-400, -1800, 0, 1)]:
            raise ValueError("lateral ledge probe order or arguments differ")
        count += 1
    for action in (-32768, -1, 0, 0x3FF, 0x404, 0x40F, 0x411, 32767):
        owned(
            machines,
            control_case(action=action, state=4),
            action=-1234,
            mode=-5678,
            velocity=[113, 0, -317],
            calls=[],
        )
        count += 1
    for loops, player, same_camera, mode in itertools.product(
        (-1, 0, 1), (False, True), (False, True), (0, 18, 19)
    ):
        owned(
            machines,
            control_case(
                action=0x400,
                loops=loops,
                player=player,
                camera_actor=ACTOR if same_camera else ACTOR + 0x400,
                camera=mode,
            ),
            action=(0x401 if player else 0x410) if loops > 0 else -1234,
            mode=1 if loops > 0 else -5678,
            camera=mode == 19 and not (loops > 0 and same_camera),
            calls=[],
        )
        count += 1
    for held in range(0, 0x100, 0x10):
        action = (
            0x702
            if held & 0x40
            else 0x410
            if held & 0x10
            else 0x402
            if held & 0x20
            else 0x403
            if held & 0x80
            else -1234
        )
        owned(
            machines,
            control_case(
                input=held,
                heights=[surface(1000)] * 2 if held & 0xA0 else [],
                entries=[(0, None)] if held & 0x40 else [],
            ),
            action=action,
            mode=1 if held else -5678,
            position=[0, 400 if held & 0x40 else 0, 0],
        )
        count += 1
    for check, tick in itertools.product(
        (0, 2, 0x12340002, -65534), (-30, -5, 0, 1, 5, 29, 30)
    ):
        due = tick % (5 if short(check) == 2 else 30) == 0
        owned(
            machines,
            control_case(check=check, tick=tick, entries=[(1, None)] if due else []),
            check=signed((check & 0xFFFF0000) | 1) if due else check,
            action=-1234,
            mode=-5678,
            input=0,
        )
        count += 1
    for result in (0, 0x10000, 1, -1, 0x8000):
        failed = short(result) == 0
        entries = [(result, None)] + ([(0, None)] if failed else [])
        owned(
            machines,
            control_case(check=0x12340002, tick=0, entries=entries),
            check=0x12340000 | (result & 65535),
            input=0x40 if failed else 0,
            action=0x702 if failed else -1234,
            position=[0, 400 if failed else 0, 0],
        )
        count += 1
    for height, y in itertools.product((-32768, 1700, 1701, 65535), (0, 0x7FFFFFFF)):
        distance = 600 if short(height) <= 1700 else 300
        owned(
            machines,
            control_case(
                height=height,
                input=0x40,
                position=[0, y, 0],
                entries=[(1, -9999), (-1, 9999), (0, None)],
            ),
            action=0x702,
            mode=1,
            position=[0, signed(y + distance + 300), 0],
        )
        if machines[0].entries != [
            signed(y + distance + step) for step in (100, 200, 300)
        ]:
            raise ValueError(
                "release loop used adjusted position instead of its local height"
            )
        count += 1
    for action, held, reply, duration, at_middle in itertools.product(
        (0x402, 0x403),
        (False, True),
        (0, 1, 0x10000),
        (-32768, -3, 0, 3, 32767),
        (False, True),
    ):
        middle = abs(duration) // 2 * (-1 if duration < 0 else 1)
        bit = 0x20 if action == 0x402 else 0x80
        owned(
            machines,
            control_case(
                action=action,
                input=bit if held else 0,
                heights=[surface(1000)] * 2 if held else [],
                entries=[(reply, None)],
                duration=duration,
                frame=middle if at_middle else middle + 1,
            ),
            action=0x401 if not held else 0x702 if not short(reply) else -1234,
            mode=1 if not held or not short(reply) else -5678,
            calls=[["voice", 20]] if at_middle else [],
        )
        count += 1
    for health, flags, held, terrain, expected in (
        (0, 0x40, 0x800, 1800, 0xB00),
        (-1, 0, 0x800, 1800, 0x200),
        (100, 0x40, 0x800, 1801, 0x100),
        (100, 0, 0, 2000, 0),
    ):
        owned(
            machines,
            control_case(
                action=0x410,
                loops=1,
                health=health,
                flags=flags,
                input=held,
                ground=terrain,
            ),
            action=expected,
            mode=1,
            mask=0xFFFFFFFF,
            velocity=[113, 0, -317],
            calls=[],
        )
        count += 1
    for frame, loops, ground, yaw in itertools.product(
        (-32768, -1, 0, 39, 40), (-1, 0), (1799, 1800, 1801), (0, 333)
    ):
        forward = 120 if frame >= 40 else 0
        point = 0x801D0200
        write(machines[0], point, "<4h", 0, 0, 0, 0)
        machines[0].call(MOVE_SPEED, point, forward, 0, yaw)
        vx, _, vz = read(machines[0], point, "<3h")
        if ground <= 1800:
            vx, vz = (abs(value) // 2 * (-1 if value < 0 else 1) for value in (vx, vz))
        velocity = [vx, -35 if ground > 1800 else 0, vz] if frame >= 0 else [0, 0, 0]
        owned(
            machines,
            control_case(
                action=0x410, frame=frame, loops=loops, ground=ground, yaw=yaw
            ),
            action=-1234,
            mode=-5678,
            velocity=velocity,
            calls=[],
        )
        count += 1
    return count


def replay_ledge(machines, directory, volume):
    registries = load_actor_motions(machines, directory, CLIPS)
    for machine in machines:
        initialize(machine)
    files = volume_files(File(volume))
    map_id, ids, counts = None, None, Counter()
    with (directory / "jp-ledge-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
                if any(address >= CLIPS for address in ids):
                    raise ValueError("map nodes overlap motion-library reservation")
            row["camera"] = 19 if row["camera"] else 0
            actual = run(machines, row, ids, registries[row["kind"]])
            if actual != row["expected"]:
                raise ValueError(
                    f"saved JP ledge record {sum(counts.values())} differs: {actual} != {row['expected']}"
                )
            counts[row["op"]] += 1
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
        raise ValueError("run the exact GAME.EXE build before ledge checks")
    compiled = compile_fixture(
        ROOT / "src/game.exe/actor_ledge_entry.c",
        DRAFT,
        ("CurrentAction", "CurrentActionSpeed"),
    )
    machines = [LedgeMachine(original), LedgeMachine(rebuilt, DRAFT)]
    put(machines[1], DRAFT, compiled)
    print(
        f"Ledge entry: {check_entry(machines)} gate, terrain, retry, arithmetic and unlock cases pass original/matching C instructions",
        flush=True,
    )
    print(
        f"Ledge control: {check_control(machines)} direction, timer, release, action and climb cases pass original/rebuilt instructions",
        flush=True,
    )
    if args.private:
        counts = replay_ledge(machines, args.private, args.volume)
        print(
            f"Existing JP ledge oracle: {dict(counts)} cases pass original/rebuilt/matching C instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
