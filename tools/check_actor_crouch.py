#!/usr/bin/env python3
"""Check crouching controls and reuse the existing JP crouch/wall/carry records.

Private replay runs the real terrain, command, velocity, recovery, wall and carry
logic with the saved oracle's supplied target, action and presentation boundaries.
Owned cases supply terrain/wall results to isolate arithmetic and input priority.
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

from check_actor_input import InputMachine, assert_record, terrain_state
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import read, write
from check_geometry import ROOT, MOVE_SPEED, short, signed
from check_graphics import get, put
from disc import File, volume_files

CROUCH, WALL, CARRY = 0x80024B40, 0x800227D8, 0x80020150
HEIGHT, FIND, VOICE = 0x8002D960, 0x8001C4C8, 0x8001EC68
PROBE, WALL_ANGLES = 0x8002DED0, 0x8008357C
DIFFERENCE, DELTA, PICKUP, NOTIFICATIONS = (
    0x8002F5C4,
    0x800C3C48,
    0x80051BB0,
    0x800C6A20,
)
A, T, P, R = 0x801B0000, 0x801B0800, 0x801B1000, 0x801B1020
TP, M, TM, C, NODE = 0x801B1800, 0x801B2000, 0x801B3000, 0x801B5000, 0x801B6000
CURRENT, PLAYER, INPUT, ACTION, SPEED = (
    0x8008EAB0,
    0x8008E9C4,
    0x8008EAD8,
    0x8008EADA,
    0x8008EADC,
)
SCRATCH, WALL_ALLOWED, STOCK = 0x800C2FE8, 0x8008E828, 0x80010018
COMMANDS, MINIMUM = 0x80083460, -0x80000000
CLIP, KEY = (70, 30, 20, 0, 0, 0), (0, 777, 0, 0)
BOUNDARIES = {
    0x8001F5D8: "root",
    VOICE: "voice",
    0x8002D63C: "splash",
    0x8001ECB4: "sound",
    0x80051BB0: "pickup",
    FIND: "find",
    0x8001FCBC: "rumble",
    CARRY: "carry",
    0x80023010: "attack",
    0x8002364C: "item",
}
FIELDS = {
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "input": (INPUT, "<H"),
    "position": (P, "<3i"),
    "velocity": (A + 0x34, "<3h"),
    "yaw": (R + 2, "<h"),
    "root_yaw": (M + 0xAE, "<h"),
    "mask": (A + 0x80, "<I"),
    "history": (A + 0xFC, "<7H"),
    "inventory": (A + 0x150, "<20B"),
    "loot": (T + 0x150, "<20B"),
    "scratch": (SCRATCH, "<ii4H"),
}
BUFFERS = (
    (A, 360),
    (T, 360),
    (P, 16),
    (R, 8),
    (TP, 16),
    (M, 0x200),
    (TM, 0x1100),
    (C, 0x208),
    (SCRATCH, 16),
    (STOCK, 90),
)


class CrouchMachine(InputMachine):
    def __init__(self, image):
        super().__init__(image)
        self.mode = "crouch"
        self.arguments = []
        self.queries = []
        self.heights = None
        self.wall_result = None
        self.trap = None
        self.probe = None
        self.probes = []
        self.live_pickup = False
        for address in (
            *[a for a in BOUNDARIES if a not in (FIND, VOICE)],
            HEIGHT,
            WALL,
            PROBE,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )
        for address in (0x8002504C, 0x80025064):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        if address in (0x8002504C, 0x80025064):
            self.trap = address
            return
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + index) for index in range(4)]
        if address == PROBE:
            result = read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<I")[0]
            self.probes.append([*[signed(value) for value in args], result])
            if self.probe is not None:
                write(self, result, "<ii4H", *self.probe)
                # The caller uses the supplied output buffer, ignoring this pointer.
                self.supply(NODE)
            return
        if address == HEIGHT:
            self.queries.append([signed(value) for value in args])
            if self.heights is not None:
                height, node = self.heights.pop(0)
                if node is not None:
                    write(self, NODE, "<8h", *node)
                    write(self, TERRAIN + 12, "<I", NODE)
                self.supply(height)
            return
        if address == WALL:
            if self.wall_result is not None:
                self.supply(self.wall_result)
            return
        if address not in BOUNDARIES:
            return
        name = BOUNDARIES[address]
        self.arguments.append((name, args))
        if name == "find":
            self.supply(T if self.row["found"] else 0)
            return
        call = [name]
        if name in ("voice", "sound"):
            call.append(args[1])
        elif name in ("splash", "pickup"):
            call.append(args[0])
        elif name == "rumble":
            call += args[1:3]
        elif name == "root":
            write(self, P, "<i", self.row["root"][0])
            write(self, P + 8, "<i", self.row["root"][2])
        elif name == "attack":
            write(self, ACTION, "<2h", 0x900, 0)
        elif name == "item":
            write(self, ACTION, "<2h", 0x802, 1)
        self.calls.append(call)
        if name != "carry" and not (name == "pickup" and self.live_pickup):
            # The saved oracle preserves V0 for its void supplied boundaries.
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def context(machine):
    for address, size in BUFFERS:
        put(machine, address - 8, b"\x69" * 8 + bytes(size) + b"\x96" * 8)
    for address, value in (
        (CURRENT, A),
        (CURRENT + 12, P),
        (CURRENT + 16, A + 0x78),
        (CURRENT + 20, R),
        (CURRENT + 24, A + 0x34),
        (A + 0x2C, P),
        (A + 0x30, R),
        (A + 0x60, M),
        (A + 0x84, C),
        (T + 0x2C, TP),
        (T + 0x60, TM),
        (TM, TM + 0x1000),
        (C + 16, C + 0x200),
    ):
        write(machine, address, "<I", value)
    write(machine, TM + 0x1006, "<h", 20)


def setup(machine, row, clip=CLIP, key=KEY):
    machine.row = row
    machine.calls.clear()
    machine.arguments.clear()
    machine.queries.clear()
    machine.probes.clear()
    write(
        machine,
        A,
        "<IBB2xh2xHH",
        row["flags"],
        row["kind"],
        row["state"],
        50,
        row["width"],
        row["height"],
    )
    write(machine, A + 0x14, "<h", row["turn"])
    write(machine, P, "<3i", *row["position"])
    write(machine, R, "<3h", 0, row["yaw"], 0)
    write(machine, A + 0x34, "<3h", *row["velocity"])
    write(
        machine, A + 0x78, "<3h2xI", row["action"], row["frame"], row["loops"], 0x12345
    )
    write(machine, A + 0x110, "<iH", row["ground"], row["material"])
    write(machine, A + 0xF2, "<H", row["previous"])
    write(machine, A + 0xFC, "<7H", *row["history"])
    write(machine, A + 0x150, "<20B", *row["inventory"])
    write(machine, A + 0x5C, "<I", 0)
    write(machine, T + 0x5C, "<I", 0)
    write(
        machine,
        T + 4,
        "<2B2xh",
        row["target_kind"],
        row["target_state"],
        row["target_health"],
    )
    write(machine, T + 0x7C, "<h", row["target_loops"])
    write(machine, T + 0x10C, "<ii4H", *row["target_probe"])
    write(machine, TP, "<3i", *row["target_position"])
    write(machine, T + 0x150, "<20BB", *row["loot"], 255 if row["searched"] else 0)
    for index, live in enumerate(row["parents"]):
        write(machine, TM + 0x5C + index * 0x58 + 0x48, "<I", TM if live else 0)
    write(machine, PLAYER, "<I", A if row["player"] else T)
    hero = row.get("hero", 0)
    write(machine, 0x8008E9BE, "<h", hero)
    write(
        machine,
        STOCK + hero * 30,
        "<20B",
        *(0 if value else 255 for value in row["unlocked"]),
    )
    write(machine, WALL_ALLOWED, "<i", 0 if row["wall"] else -1)
    write(machine, CURRENT + 28, "<i", row["water"])
    write(machine, INPUT, "<H2h", row["input"], row["action"], 0)
    write(machine, C, "<6h", *clip)
    write(machine, C + 0x200, "<4h", *key)
    write(machine, M + 0xAE, "<h", 123)
    write(machine, TM + 0x1006, "<h", row.get("part_count", 20))
    write(machine, SCRATCH, "<ii4H", *row["scratch"])
    write(
        machine, TERRAIN, "<7I", MAP, int(row["avoid"]), 0, 0, 0, int(row["ignore"]), 0
    )


def observation(machine, ids, result=0):
    observed = {}
    for name, (address, fmt) in FIELDS.items():
        values = read(machine, address, fmt)
        observed[name] = values[0] if len(values) == 1 else list(values)
    return dict(
        observed,
        searched=bool(read(machine, T + 0x164, "<B")[0]),
        carried=read(machine, A + 0x5C, "<I")[0] == T
        and read(machine, T + 0x5C, "<I")[0] == A,
        **terrain_state(machine, ids),
        wall_result=bool(result) if machine.row["op"] == "wall" else False,
        calls=machine.calls[:],
    )


def base(**changes):
    return dict(
        dict(
            op="crouch",
            map=0,
            kind=0,
            state=2,
            action=0x200,
            frame=2,
            loops=0,
            flags=0,
            input=0x800,
            previous=0,
            history=[0] * 7,
            position=[1000, -1000, 2000],
            velocity=[111, -222, 333],
            height=1800,
            width=200,
            yaw=0,
            turn=33,
            ground=1800,
            material=0,
            water=-1,
            wall=False,
            avoid=False,
            ignore=False,
            found=False,
            player=True,
            searched=False,
            target_kind=0x20,
            target_health=0,
            target_loops=-32768,
            target_state=11,
            target_probe=[0] * 6,
            target_position=[1000, -1000, 1100],
            parents=[True] * 20,
            inventory=[0] * 20,
            loot=[0] * 20,
            unlocked=[True] * 20,
            scratch=[0, 2000, 0, 0, 3, 7],
            root=[1083, -1100, 1873],
        ),
        **changes,
    )


def owned_case(
    machines,
    row,
    changes,
    *,
    clip=CLIP,
    heights=None,
    queries=None,
    wall=0,
    finds=None,
    entry=CROUCH,
    returns=None,
    probe=None,
    probes=None,
):
    ids = {0: None, NODE: [0, 0]}
    for machine in machines:
        context(machine)
        setup(machine, row, clip)
        write(machine, NODE, "<8h", 0, 0, -100, -100, 100, 100, 0, 0)
        write(machine, TERRAIN + 12, "<I", NODE)
        machine.heights = list(heights if heights is not None else [(MINIMUM, None)])
        machine.wall_result = wall
        machine.probe = probe
        expected = dict(observation(machine, ids), **changes)
        before = [
            bytearray(get(machine, address - 8, size + 16)) for address, size in BUFFERS
        ]
        result = machine.checked_call(entry)
        assert_record(
            observation(machine, ids, result), expected, f"owned crouch {row}"
        )
        if returns is not None and result != returns:
            raise ValueError(
                f"controller helper return differs: {result:#x} != {returns:#x}"
            )
        if probes is not None and machine.probes != probes:
            raise ValueError(f"wall terrain probe arguments differ: {machine.probes}")
        if machine.heights or (queries is not None and machine.queries != queries):
            raise ValueError(
                f"crouch terrain query order/arguments differ: {machine.queries}"
            )
        if (
            finds is not None
            and [args[1] for name, args in machine.arguments if name == "find"] != finds
        ):
            raise ValueError("crouch target search order/ranges differ")
        for (address, size), wanted in zip(BUFFERS, before):
            for name, (field, fmt) in FIELDS.items():
                if address <= field < address + size:
                    value = expected[name]
                    struct.pack_into(
                        fmt,
                        wanted,
                        field - address + 8,
                        *(value if isinstance(value, list) else [value]),
                    )
            if address == T:
                wanted[8 + 0x164] = 255 if expected["searched"] else 0
            if expected["carried"] and address in (A, T):
                struct.pack_into("<I", wanted, 8 + 0x5C, T if address == A else A)
            if get(machine, address - 8, size + 16) != wanted:
                raise ValueError(f"crouch changed unobserved fields at {address:#x}")
        for name, args in machine.arguments:
            if name in ("voice", "rumble", "find") and args[0] != A:
                raise ValueError(f"crouch {name} actor argument differs")
            if name == "sound" and args[0] != P:
                raise ValueError("crouch sound did not use the global position")


def owned(machines):
    count = 0
    for action, direction, turn, yaw, side in itertools.product(
        (0x201, 0x202),
        (0, 1),
        (-32768, -33, -1, 0, 1, 33, 32767),
        (-32768, -1, 0, 32767),
        (0, 0x20, 0x80, 0xA0),
    ):
        held = 0x800 | side | ((0x10 if action == 0x201 else 0x40) if direction else 0)
        changes = {}
        if not direction:
            changes = dict(action=0x200, mode=1)
        elif side:
            half_turn = (abs(turn) // 2) * (-1 if turn < 0 else 1)
            changes = dict(
                yaw=short(yaw + half_turn * (1 if side & 0x20 else -1)),
                velocity=[0, -222, 0],
            )
        if direction:
            changes.update(action=action, mode=1)
        owned_case(
            machines,
            base(action=action, turn=turn, yaw=yaw, input=held),
            changes,
            queries=[[1000, -1100, 2000, 1]],
        )
        count += 1
    return count


def owned_loot(machines):
    count = 0
    for hero, item, amount, unlocked in itertools.product(
        range(3), range(20), (1, 2, 3, 255), (False, True)
    ):
        loot, inventory, available = [0] * 20, [0] * 20, [False] * 20
        loot[item], inventory[item], available[item] = amount, 250, unlocked
        row = base(
            hero=hero,
            frame=1,
            found=True,
            loot=loot,
            inventory=inventory,
            unlocked=available,
        )
        expected_loot, expected_inventory = loot[:], inventory[:]
        taken = amount // 2 if unlocked or item == 15 else 0
        if unlocked or item == 15:
            expected_loot[item] = 0
        expected_inventory[item] = (250 + taken) & 255
        changes = dict(
            loot=expected_loot,
            inventory=expected_inventory,
            searched=True,
            calls=([["pickup", item], ["sound", 7]] if taken else [["sound", 6]]),
        )
        if taken:
            changes.update(action=0x801, mode=1)
        owned_case(machines, row, changes, heights=[], queries=[], finds=[1000])
        count += 1
    for index in range(4):
        command, *history = read(machines[0], COMMANDS + 16 * index, "<8H")
        owned_case(
            machines,
            base(history=history),
            dict(action=command, mode=1, history=[0, *history[1:]]),
            heights=[],
            finds=[],
        )
        count += 1
    command, *history = read(machines[0], COMMANDS, "<8H")
    for gate in (
        dict(found=False),
        dict(target_health=1),
        dict(target_health=-1),
        dict(target_loops=-32767),
        dict(searched=True),
        dict(frame=2),
    ):
        row = base(frame=1, found=True, history=history)
        row.update(gate)
        owned_case(
            machines,
            row,
            dict(action=command, mode=1, history=[0, *history[1:]]),
            heights=[],
        )
        count += 1
    for yaw in (-513, -512, 512, 513):
        row = base(frame=1, found=True, history=history, yaw=yaw, input=0x820)
        if abs(yaw) == 512:
            changes = dict(searched=True, calls=[["sound", 6]])
            heights = []
        else:
            # A valid corpse outside the cone skips the command and lateral turn.
            changes, heights = {}, [(MINIMUM, None)]
        owned_case(machines, row, changes, heights=heights, finds=[1000])
        count += 1
    for blend, frame in ((-32768, -32767), (-32767, -32768), (32767, -32766)):
        row = base(frame=frame, found=True, history=history)
        reaches_body = blend == 32767
        owned_case(
            machines,
            row,
            dict(searched=True, calls=[["sound", 6]])
            if reaches_body
            else dict(action=command, mode=1, history=[0, *history[1:]]),
            clip=(*CLIP[:3], blend, *CLIP[4:]),
            heights=[],
            finds=[1000] if reaches_body else [],
        )
        count += 1
    return count


def owned_rolls(machines):
    count = 0
    for action, loop, armed, attack in itertools.product(
        (0x210, 0x211, 0x212, 0x213, 0x220),
        (-32768, -1, 0, 1, 32767),
        (False, True),
        (False, True),
    ):
        row = base(
            action=action,
            loops=loop,
            flags=0x40 if armed else 0,
            input=0x8800 if attack else 0x800,
            previous=0x8000,
            yaw=32760,
        )
        changes = {}
        calls = []
        if action == 0x220 and loop > 0:
            calls.append(["root"])
            changes.update(
                position=[1083, -1000, 1873], yaw=short(32760 + 2048), root_yaw=KEY[1]
            )
        if loop > 0:
            if armed and attack:
                changes.update(action=0x900, mode=0)
                calls.append(["attack"])
            else:
                changes.update(action=0x200, mode=1)
        changes["calls"] = calls
        owned_case(machines, row, changes, heights=[], queries=[])
        count += 1
    for material, dy, extent in itertools.product(
        (0, 0x4000, 0x8000, 0xC000),
        (-32768, -201, -200, -199, -1, 0, 199, 200, 201, 32767),
        ((-50, 50), (50, -50), (-32768, 32767)),
    ):
        low, high = extent
        node = (0, dy, low, low, high, high, short(material), 0)
        stop = material in (0x8000, 0xC000) and abs(dy) // abs(high - low) > 1
        owned_case(
            machines,
            base(action=0x210, flags=0x20000, ground=1799),
            dict(velocity=[0, -222, 0]) if stop else {},
            heights=[(0, node)],
            queries=[[1000, -2800, 2000, 0]],
        )
        count += 1
    for height, ground, velocity, flags in (
        (1800, 1800, [111, -222, 333], 0x20000),
        (1800, 1799, [0, -222, 0], 0x20000),
        (1800, 1799, [111, -222, 333], 0),
        (32768, -32768, [111, -222, 333], 0x20000),
    ):
        owned_case(
            machines,
            base(
                action=0x210,
                height=height,
                ground=ground,
                velocity=velocity,
                flags=flags,
            ),
            {},
            heights=[],
            queries=[],
        )
        count += 1
    for height in (32768, 65535):
        owned_case(
            machines,
            base(action=0x210, height=height, ground=short(height) - 1, flags=0x20000),
            {},
            heights=[(MINIMUM, None)],
            queries=[[1000, -1000 - short(height), 2000, 0]],
        )
        count += 1
    for material in (0x8000, 0xC000):
        for machine in machines:
            context(machine)
            setup(machine, base(action=0x210, flags=0x20000, ground=1799))
            machine.heights = [(0, (0, 1, 10, 20, 10, 20, short(material), 0))]
            machine.trap = None
            try:
                machine.checked_call(CROUCH)
            except unicorn.UcError:
                if machine.trap != 0x8002504C:
                    raise ValueError(
                        "roll slope trapped outside original division-by-zero site"
                    ) from None
            else:
                raise ValueError("roll slope lost original division-by-zero trap")
        count += 1
    return count


def owned_priority(machines):
    cases = (
        (0xF0F0, 0, dict(action=0, mode=1, mask=0xFFFFFFFF)),
        (0xB810, 0, dict(action=0x900, calls=[["attack"]])),
        (0x3810, 0, dict(calls=[["carry"]])),
        (0x3810, 0x2000, dict(action=0x210, mode=1)),
        (0x38E0, 0x2000, dict(action=0x211, mode=1)),
        (0x38A0, 0x2000, dict(action=0x212, mode=1)),
        (0x3880, 0x2000, dict(action=0x213, mode=1)),
        (0x1800, 0, dict(action=0x802, mode=1, calls=[["item"]])),
        (0x0850, 0, dict(action=0x201, mode=1)),
        (0x0840, 0, dict(action=0x202, mode=1)),
    )
    count = 0
    for held, previous, changes in cases:
        # Non-base crouch action avoids case-0 preliminary turn requests.
        row = base(action=0x205, input=held, previous=previous)
        owned_case(machines, row, changes)
        count += 1
    for frame, water, ground, height in itertools.product(
        (0, 1, 2), (-1, 0), (1799, 1800, 1801), (1800, 65535)
    ):
        calls = []
        if frame == 1:
            calls = (
                [["splash", 2]]
                if water != -1 and ground <= short(height)
                else [["voice", 19]]
            )
        if frame == 0 and water != -1:
            calls.append(["splash", 3])
        owned_case(
            machines,
            base(action=0x205, frame=frame, water=water, ground=ground, height=height),
            dict(calls=calls),
        )
        count += 1
    for width, y, delta, guard in itertools.product(
        (200, 32767, 32768, 65535), (-1000, 0x7FFFFFFF), (-1, 0, 1), (False, True)
    ):
        height = signed(y + short(width) + delta)
        blocked = signed(y + short(width)) < height and not guard
        changes = dict(
            action=0x210 if guard else 0x205 if blocked else 0x201,
            mode=1 if guard or not blocked else 0,
        )
        if blocked:
            changes.update(input=0x800, velocity=[0, -222, 0])
        owned_case(
            machines,
            base(
                action=0x205,
                width=width,
                position=[1000, y, 2000],
                input=0x2810 if guard else 0x810,
                previous=0x2000,
            ),
            changes,
            heights=[(height, None)],
            queries=[[1000, signed(y - 100), 2000, 1]],
        )
        count += 1
    for old, new, guard in itertools.product((0, 0x200), (0, 0x100), (False, True)):
        blocked = old == 0 and new != 0 and not guard
        changes = dict(
            action=0x210 if guard else 0x205 if blocked else 0x201,
            mode=1 if guard or not blocked else 0,
        )
        if blocked:
            changes.update(input=0x800, velocity=[0, -222, 0])
        owned_case(
            machines,
            base(
                action=0x205,
                input=0x2810 if guard else 0x810,
                previous=0x2000,
                material=old,
            ),
            changes,
            heights=[(MINIMUM, (0, 0, -100, -100, 100, 100, new, 0))],
        )
        count += 1
    for result in (1, 0x800C2FE8, 0x80010000):
        owned_case(
            machines,
            base(action=0x205, frame=0, water=0, input=0x1800),
            {},
            wall=result,
        )
        count += 1
    for yaw in (-32768, -1, 0, 1024, 32767):
        for machine in machines:
            machine.call(MOVE_SPEED, NODE, 32767, -32768, yaw)
            x, _, z = read(machine, NODE, "<3h")
            position = [0x7FFFFFFF, MINIMUM, MINIMUM]
            owned_case(
                [machine],
                base(action=0x205, position=position, yaw=yaw),
                {},
                clip=(*CLIP[:4], 32767, -32768),
                queries=[
                    [
                        signed(position[0] + x * 16),
                        signed(position[1] - 100),
                        signed(position[2] + z * 16),
                        1,
                    ]
                ],
            )
        count += 1
    return count


def owned_carry(machines):
    count = 0

    def check(row, allowed, finds=(1500,)):
        changes = dict(calls=[["carry"]])
        if allowed:
            changes.update(
                action=0x120, mode=1, carried=True, calls=[["carry"], ["rumble", 2, 1]]
            )
        owned_case(
            machines,
            row,
            changes,
            entry=CARRY,
            heights=[],
            queries=[],
            finds=list(finds),
        )

    for kind in range(256):
        check(base(op="carry", found=True, target_kind=kind), kind < 0x60)
        count += 1
    for kind, flags in itertools.product((0, 1, 2, 3, 255), (0, 0x40, 0xFFFFFFBF)):
        check(
            base(op="carry", found=True, kind=kind, flags=flags),
            not (flags & 0x40 and kind < 2),
        )
        count += 1
    for gate in (
        dict(player=False),
        dict(found=False),
        dict(target_health=1),
        dict(target_health=-32768),
        dict(target_loops=-32767),
        dict(target_state=10),
    ):
        row = base(op="carry", found=True)
        row.update(gate)
        check(row, False, () if not row["player"] else (1500,))
        count += 1
    for index, value in (
        (2, 0x100),
        (2, 0x8000),
        (3, 1),
        (3, 65535),
        (4, 1),
        (5, 1),
        (4, 65535),
        (5, 65535),
    ):
        probe = [0] * 6
        probe[index] = value
        check(
            base(op="carry", found=True, target_probe=probe),
            index == 2 and value == 0x8000,
        )
        count += 1
    for missing in range(20):
        parents = [True] * 20
        parents[missing] = False
        check(base(op="carry", found=True, parents=parents), missing == 0)
        count += 1
    for parts in (-32768, -1, 0, 1, 2, 19, 20):
        check(
            base(op="carry", found=True, parents=[False] * 20, part_count=parts),
            parts <= 1,
        )
        count += 1
    return count


def owned_walls(machines):
    count = 0
    angles = read(machines[0], WALL_ANGLES, "<16h")
    for slot, state, held, height in itertools.product(
        range(16), (2, 3), (0, 0x800), (MINIMUM, -1000)
    ):
        angle = angles[slot]
        query = angle != -1 and (state == 3 or not angle & 0x200)
        success = query and height == MINIMUM
        probe = [1234, 5678, 0, slot, 9, 11]
        changes = dict(scratch=probe, wall_result=success)
        if success and state != 3 and held:
            changes.update(action=0x300, mode=1)
        if query:
            machines[0].call(MOVE_SPEED, NODE, 300, 0, angle)
            x, _, z = read(machines[0], NODE, "<3h")
            queries = [[1000 - x, -2800, 2000 - z, 0]]
        else:
            queries = []
        owned_case(
            machines,
            base(op="wall", state=state, wall=True, input=held),
            changes,
            entry=WALL,
            wall=None,
            returns=signed(SCRATCH) if success else 0,
            probe=probe,
            probes=[[1000, -2800, 2000, 300, SCRATCH]],
            heights=[(height, None)] if query else [],
            queries=queries,
        )
        count += 1
    for kind in range(3, 256):
        owned_case(
            machines,
            base(op="wall", wall=True, kind=kind),
            {},
            entry=WALL,
            wall=None,
            returns=0,
            heights=[],
            queries=[],
            probes=[],
        )
        count += 1
    for row in (
        base(op="wall", wall=False),
        base(op="wall", wall=True, material=0x100),
        base(op="wall", wall=True, material=0xF00),
    ):
        owned_case(
            machines,
            row,
            {},
            entry=WALL,
            wall=None,
            returns=0,
            heights=[],
            queries=[],
            probes=[],
        )
        count += 1
    for material, sampled in ((0x8000, 0), (0, 0x8000), (0x8000, 0x8000)):
        probe = [1234, 5678, sampled, 1, 9, 11]
        owned_case(
            machines,
            base(op="wall", wall=True, material=material),
            dict(scratch=probe),
            entry=WALL,
            wall=None,
            returns=0,
            probe=probe,
            heights=[],
            queries=[],
        )
        count += 1
    slot = next(index for index, value in enumerate(angles) if value == 0)
    for kind, width, height in itertools.product(
        (0, 1, 2), (0, 32667, 32668, 32768, 65435, 65535), (0, 32768, 65535)
    ):
        position = [0x7FFFFFFF, MINIMUM, MINIMUM]
        probe = [1234, 5678, 0, slot, 9, 11]
        margin = short(width + 100)
        owned_case(
            machines,
            base(
                op="wall",
                wall=True,
                kind=kind,
                width=width,
                height=height,
                position=position,
            ),
            dict(action=0x300, mode=1, scratch=probe, wall_result=True),
            entry=WALL,
            wall=None,
            returns=signed(SCRATCH),
            probe=probe,
            probes=[
                [
                    position[0],
                    signed(position[1] - short(height)),
                    position[2],
                    margin,
                    SCRATCH,
                ]
            ],
            queries=[
                [
                    position[0],
                    signed(position[1] - short(height)),
                    signed(position[2] - short(-margin)),
                    0,
                ]
            ],
        )
        count += 1
    return count


def owned_utilities(machines):
    counts = dict(vector=0, pickup=0)
    for first, second, alias in itertools.product(
        (MINIMUM, -1, 0, 1, 0x7FFFFFFF),
        (MINIMUM, -1, 0, 1, 0x7FFFFFFF),
        (None, "start", "end", "both"),
    ):
        for machine in machines:
            start, end = (
                (DELTA if alias in ("start", "both") else P),
                (DELTA if alias in ("end", "both") else TP),
            )
            for address in (P, TP, DELTA):
                put(machine, address - 8, b"\x69" * 8 + bytes(16) + b"\x96" * 8)
            write(machine, start, "<4i", first, second, first, 0x12345678)
            write(machine, end, "<4i", second, first, second, -1234567)
            before = {
                address: bytearray(get(machine, address - 8, 32))
                for address in (P, TP, DELTA)
            }
            lhs, rhs = read(machine, start, "<3i"), read(machine, end, "<3i")
            struct.pack_into(
                "<3i", before[DELTA], 8, *(signed(b - a) for a, b in zip(lhs, rhs))
            )
            if machine.checked_call(DIFFERENCE, start, end) != signed(DELTA) or any(
                get(machine, address - 8, 32) != wanted
                for address, wanted in before.items()
            ):
                raise ValueError(
                    "vector subtraction lost wrap, static pointer, aliasing or padding"
                )
        counts["vector"] += 1
    for initial, item in itertools.product(
        (
            (-1, -1, -1, -1),
            (5, -32768, 6, -1),
            (5, 6, 7, -2),
            (5, 6, 7, 8),
            (0, 0, 0, 0),
        ),
        (-65537, -32768, -1, 0, 19, 32767, 65535, 65536),
    ):
        slots = list(zip(initial, (-32768, -1, 0, 32767)))
        index = next((i for i, (number, _) in enumerate(slots) if number < 0), 3)
        expected = (
            slots[:]
            if any(number < 0 for number, _ in slots)
            else [*slots[1:], slots[3]]
        )
        expected[index] = (short(item), 60)
        for machine in machines:
            machine.live_pickup = True
            put(
                machine,
                NOTIFICATIONS - 8,
                b"\x69" * 8
                + struct.pack("<8h", *(value for slot in slots for value in slot))
                + b"\x96" * 8,
            )
            result = machine.checked_call(PICKUP, item)
            wanted = (
                b"\x69" * 8
                + struct.pack("<8h", *(value for slot in expected for value in slot))
                + b"\x96" * 8
            )
            if result != index or get(machine, NOTIFICATIONS - 8, 32) != wanted:
                raise ValueError(
                    "pickup queue lost negative-slot/eviction order, timer or narrowed item"
                )
            machine.live_pickup = False
        counts["pickup"] += 1
    return counts


def replay(machines, directory, volume):
    clips = json.loads((directory / "jp-motion-library.json").read_text())
    files = volume_files(File(volume))
    counts = Counter()
    map_id, ids = None, None
    for machine in machines:
        context(machine)
        machine.heights = machine.wall_result = None
        machine.probe = None
    with (directory / "jp-crouch-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
            clip = clips[str(row["clip"])]
            header = (
                row["clip"],
                *(
                    clip[name]
                    for name in ("duration", "bones", "blend", "forward", "side")
                ),
            )
            for machine in machines:
                setup(machine, row, header, clip["tracks"][1][0])
                result = machine.checked_call(
                    {"crouch": CROUCH, "wall": WALL, "carry": CARRY}[row["op"]]
                )
                assert_record(
                    observation(machine, ids, result),
                    row["expected"],
                    f"JP {row['op']} {map_id}/{counts[row['op']]}",
                )
            counts[row["op"]] += 1
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument(
        "--volume",
        type=Path,
        default=Path("/tmp/tenchu2-jp-20261107/files/TENCHU2/VOLUME.DAT"),
    )
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before crouch checks")
    machines = [CrouchMachine(original), CrouchMachine(rebuilt)]
    count = (
        owned(machines)
        + owned_loot(machines)
        + owned_rolls(machines)
        + owned_priority(machines)
    )
    print(f"Crouch: {count} owned cases pass original/rebuilt instructions", flush=True)
    print(
        f"Carry: {owned_carry(machines)} owned cases pass original/rebuilt instructions",
        flush=True,
    )
    print(
        f"Wall entry: {owned_walls(machines)} owned cases pass original/rebuilt instructions",
        flush=True,
    )
    print(
        f"Vector/pickup helpers: {owned_utilities(machines)} owned cases pass original/rebuilt instructions",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP crouch/wall/carry: {replay(machines, args.private, args.volume)} pass original/rebuilt instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
