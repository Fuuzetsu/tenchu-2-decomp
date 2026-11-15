#!/usr/bin/env python3
"""Check poisoned-rice launch, targeting, flight and collection against JP code."""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, TERRAIN as TERRAIN_STATE, load_map
from check_actor_setup import ACTORS, COUNT, COLLISIONS, COLLISION_COUNT, read
from check_colored_rice import (
    RiceMachine as PickupMachine,
    ExpectedRice,
    prepare as pickup_state,
)
from check_effect_pool import patch, run, word
from check_explosives import (
    ROOT_POSITION,
    prepare as launch_state,
    recorded_cues,
    step as item_step,
)
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_pool import ACTOR, IDENTITY, POOL, POSITION, WORLD_RESULT
from check_item_motion import TRAVERSE
from check_map_models import owned
from check_pickup_control import CURRENT, ROTATION, ACTOR_MOTION, ACTOR_B
from check_sprite_spawns import half
from check_water_effects import peek
from check_caltrops import VIEW
from disc import File, name_hash, volume_files

LAUNCH, TARGET, CONTROL = 0x80057B00, 0x80057E3C, 0x80057FE4
UPDATE, NORMAL_S = 0x80017FD0, 0x8006FDDC
SET_BAIT, RESTORE = 0x80032AA0, 0x80032AD4
TICKS, MAP_ID = 0x8008EAA4, 0x8008E9C2
SCRATCH, CODE = 0x801E0000, 0x801A0000
QUERY_ACTORS = 0x80180008


class RiceMachine(PickupMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.target_reply, self.ray_reply = 0, 0
        self.ray_replies = (0,)
        if code is not None:
            put(self, CODE, code)
            for entry in (LAUNCH, TARGET, CONTROL):
                self.routes[entry] = CODE + entry - LAUNCH
                self.canonical[CODE + entry - LAUNCH] = entry
        for entry in (
            LAUNCH,
            TARGET,
            CONTROL,
            UPDATE,
            NORMAL_S,
            TRAVERSE,
            SET_BAIT,
            RESTORE,
            *self.routes.values(),
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (LAUNCH, CONTROL):
            return
        if (
            entry in (SIN, COS)
            and 0x80070490 <= cpu.reg_read(mips.UC_MIPS_REG_RA) < 0x80070720
        ):
            return
        if entry not in (TARGET, UPDATE, NORMAL_S, TRAVERSE, SET_BAIT, RESTORE):
            return super().boundary(cpu, address, size, data)
        a, b, c = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if entry == UPDATE:
            event = ("update", get(self, a, 88))
        elif entry == NORMAL_S:
            event = ("normal_short", read(self, a, "<3i"))
        elif entry == TRAVERSE:
            event = ("ray", read(self, a, "<3i"), read(self, b, "<3h"), short(c))
            self.ray_reply = self.ray_replies[
                min(self.indices["ray"], len(self.ray_replies) - 1)
            ]
        elif entry in (TARGET, SET_BAIT):
            event = ("find" if entry == TARGET else "bait", a, read(self, b, "<3i"))
        else:
            event = ("restore", a)
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if (
            entry in (UPDATE, NORMAL_S)
            or (entry == TARGET and self.target_reply is None)
            or (entry == TRAVERSE and self.real_motion)
        ):
            return
        value = (
            self.target_reply
            if entry == TARGET
            else self.ray_reply
            if entry == TRAVERSE
            else 0
        )
        cpu.reg_write(mips.UC_MIPS_REG_V0, value)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedPoisonRice(ExpectedRice):
    def find(self, owner, position):
        def xyz():
            return struct.unpack("<3i", peek(self.state, position, 12))

        self.emit("find", owner, xyz())
        nearest, best, i = 0, 2147483647, 0
        while i < self.read(COUNT, "<h"):
            actor = self.read(ACTORS + i * 4, "<I")
            i += 1
            if (
                actor == owner
                or self.read(actor) & 8
                or self.read(actor + 5, "<B") in (10, 11)
            ):
                continue
            root = self.read(actor + 44, "<I")
            delta = tuple(
                signed(self.read(root + axis * 4) - value)
                for axis, value in enumerate(xyz())
            )
            if any(
                signed(abs(delta[axis])) > limit
                for axis, limit in ((1, 4000), (0, 8000), (2, 8000))
            ):
                continue
            self.emit("normal_short", delta)
            put(self.math, SCRATCH, struct.pack("<4i", *delta, 0))
            distance = signed(self.math.call(NORMAL_S, SCRATCH, SCRATCH + 16))
            direction = read(self.math, SCRATCH + 16, "<3h")
            reply = self.ray_replies[
                min(self.indices["ray"], len(self.ray_replies) - 1)
            ]
            self.emit("ray", xyz(), direction, 0)
            if not reply and distance < best:
                nearest, best = actor, distance
        return nearest

    def update(self, slot):
        part = slot + 16
        self.emit("update", peek(self.state, part, 88))
        put(self.math, SCRATCH, peek(self.state, part, 88))
        self.math.call(UPDATE, SCRATCH)
        patch(self.state, part, get(self.math, SCRATCH, 88))

    def launch(self):
        slot = self.allocate()
        half(self.state, slot, 11)
        half(self.state, slot + 2, 5)
        self.register(slot)
        word(self.state, slot + 128, ACTOR)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        action = self.read(ACTOR + 120, "<H")
        special = action in (0x310, 0x311)
        if special:
            x, z = (
                signed(self.read(VIEW + 12 + axis * 4) - self.read(VIEW + axis * 4))
                for axis in (0, 2)
            )
        index = self.indices["world"]
        self.emit(
            "world",
            self.read(ACTOR + 96, "<I") + 92 + (5 if action == 0x310 else 11) * 88,
            0,
        )
        patch(
            self.state,
            WORLD_RESULT,
            struct.pack(
                "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
            ),
        )
        if special:
            sign = -1 if action == 0x310 else 1
            x = signed(x + sign * (z >> 2))
            z = signed(z - sign * (x >> 2))
            patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
            for axis in (0, 2):
                root = self.read(ACTOR + 44, "<I")
                at = slot + 40 + axis * 4
                word(
                    self.state,
                    at,
                    self.read(at)
                    + signed(
                        self.read(WORLD_RESULT + axis * 4) - self.read(root + axis * 4)
                    ),
                )
            velocity = self.normal((x, 0, z))
            patch(self.state, slot + 104, struct.pack("<3i", *velocity))
        else:
            yaw = self.read(self.read(ACTOR + 48, "<I") + 2, "<h")
            self.emit("move", slot + 104, 1, 0, yaw)
            self.emit("sin", yaw)
            x = -self.math.call(SIN, yaw)
            self.emit("cos", yaw)
            z = -self.math.call(COS, yaw)
            patch(self.state, slot + 104, struct.pack("<3i", x, 0, z))
        word(self.state, slot + 136, 200)
        if not special:
            patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        height = self.terrain(slot, 0 if special else -500)
        if height == -2147483648:
            patch(
                self.state, slot + 40, peek(self.state, self.read(ACTOR + 44, "<I"), 16)
            )
        elif not special:
            word(self.state, slot + 140, height)
            word(self.state, slot + 44, height)
        half(self.state, slot + 98, self.read(self.read(ACTOR + 48, "<I") + 2, "<h"))
        self.update(slot)
        half(self.state, slot + 102, -1)
        collision = COLLISIONS + self.collision(slot + 16, 1) * 48
        patch(self.state, collision + 28, struct.pack("<3h", 400, 400, 400))
        word(self.state, collision + 36, ACTOR)
        half(self.state, collision + 26, 0x500B)
        return slot + 8

    def control(self, result):
        word(self.state, POOL + 44, self.read(POOL + 44) - 150)
        self.emit("motion", peek(self.state, POOL + 8, 140))
        if result < 0:
            self.collision(POOL + 16, 0)
            self.remove(POOL)
            return
        word(self.state, POOL + 44, self.read(POOL + 44) + 150)
        if self.read(POOL + 136) > 0:
            half(self.state, POOL + 96, self.read(POOL + 96, "<h") + 341)
            self.update(POOL)
        floor = self.read(POOL + 140)
        y = self.read(POOL + 44)
        if y < floor:
            word(self.state, POOL + 116, self.read(POOL + 116) + 16)
        else:
            speed = signed(self.read(POOL + 136) - (signed(y - floor) >> 5))
            word(self.state, POOL + 136, speed)
            word(self.state, POOL + 44, floor)
            if speed > 0:
                speed = signed(speed - 4)
                word(self.state, POOL + 136, speed)
            if speed <= 0:
                word(self.state, POOL + 136, 0)
                word(self.state, COLLISIONS + self.read(POOL + 102, "<h") * 48 + 36, 0)
        if self.read(TICKS) & 15 == ((POOL + 8) >> 2) & 15:
            target = self.read(POOL + 132, "<I")
            if target:
                if self.read(target + 5, "<B") == 11 or self.read(target) & 3:
                    self.emit("restore", target)
                    word(self.state, POOL + 132, 0)
            elif self.terrain(POOL, 0) != -2147483648 and not self.wet():
                self.emit(
                    "find",
                    self.read(POOL + 128, "<I"),
                    struct.unpack("<3i", peek(self.state, POOL + 40, 12)),
                )
                target = self.target_reply
                word(self.state, POOL + 132, target)
                if (
                    target
                    and self.read(target + 5, "<B") != 11
                    and not self.read(target) & 3
                ):
                    self.emit(
                        "bait",
                        target,
                        struct.unpack("<3i", peek(self.state, POOL + 40, 12)),
                    )
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))
        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
        if not self.read(own + 16):
            return
        self.query(True)
        while (index := self.query()) >= 0:
            contact = COLLISIONS + index * 48
            flags = self.read(contact + 26, "<H")
            if not flags & 0x2000:
                if not flags & 0x200:
                    word(self.state, POOL + 136, 0)
                continue
            target = self.read(POOL + 132, "<I")
            if target:
                self.emit("restore", target)
            actor = self.read(contact + 36, "<I")
            word(self.state, CURRENT, actor)
            if (
                self.read(actor) & 0xF00
                or self.read(actor + 5, "<B") >= 6
                or self.read(actor + 120, "<h") == 0x513
                or (self.read(actor) & 3 and actor != self.read(POOL + 128, "<I"))
            ):
                word(self.state, POOL + 136, 0)
                continue
            word(self.state, ROTATION, self.read(actor + 48, "<I"))
            word(self.state, ACTOR_MOTION, actor + 120)
            kind = self.read(actor + 4, "<B")
            if not self.read(actor) & 0x1000 and not 0x72 <= kind <= 0x75:
                action = (
                    0x70F
                    if kind & 0xF8 == 0x78
                    else 0x535
                    if 0x533 <= self.read(actor + 120, "<H") <= 0x535
                    else 0x800
                )
                self.emit("action", action, 1)
            actor = self.read(CURRENT, "<I")
            if actor == self.read(POOL + 128, "<I"):
                item = self.read(POOL, "<h")
                patch(
                    self.state,
                    actor + 0x150 + item,
                    bytes([(self.read(actor + 0x150 + item, "<B") + 1) & 255]),
                )
                self.notify(self.read(POOL, "<h"))
                self.refresh(self.read(CURRENT, "<I"))
                self.sound(7)
            else:
                word(
                    self.state,
                    actor,
                    self.read(actor)
                    | (0x200 if self.read(MAP_ID, "<h") == 12 else 0x100),
                )
            self.collision(POOL + 16, 0)
            self.remove(POOL)


def prepare(
    machines,
    math,
    *,
    launch=False,
    speed=200,
    floor=1000,
    tick=3,
    map_id=1,
    target=0,
    target_reply=0,
    kind=1,
    **settings,
):
    if launch:
        prior = launch_state((), math, launch=True, **settings)
    else:
        prior = pickup_state((), math, **settings)
    state = prior.state
    # The current-actor guard begins immediately after GameTick.
    state.update(owned((), ((TICKS, 4),)))
    expected = ExpectedPoisonRice(state, math, settings.get("changes"))
    expected.height, expected.material = prior.height, prior.material
    expected.target_reply = target_reply
    word(state, TICKS, tick)
    half(state, MAP_ID, map_id)
    if not launch:
        half(state, POOL, 11)
        half(state, POOL + 2, 5)
        word(state, POOL + 132, target)
        word(state, POOL + 136, speed)
        word(state, POOL + 140, floor)
        half(state, COLLISIONS + 48 + 26, 0x500B)
        for actor in (ACTOR, ACTOR_B):
            patch(state, actor + 4, bytes([kind]))
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.attachments, machine.mutations = (
            expected.attachments,
            settings.get("changes") or {},
        )
        machine.target_reply, machine.real_motion = target_reply, False
    return expected


def step(machines, expected, entry, result=0):
    return item_step(
        machines, expected, entry, result, launch_entry=LAUNCH, launch_args=(ACTOR,)
    )


def target_state(
    machines,
    math,
    actors,
    *,
    owner=0,
    position=(0, 0, 0),
    replies=(0,),
    count=None,
    changes=None,
):
    expected = prepare((), math, launch=True, changes=changes)
    state = expected.state
    state.update(
        owned(
            (), ((COUNT - 8, 20), (ACTORS - 8, 176), (QUERY_ACTORS - 8, 8 * 512 + 16))
        )
    )
    half(state, COUNT, len(actors) if count is None else count)
    patch(state, POSITION, struct.pack("<4i", *position, 0))
    for i, actor in enumerate(actors):
        address = QUERY_ACTORS + i * 512
        word(state, ACTORS + i * 4, address)
        word(state, address, actor.get("flags", 0))
        patch(state, address + 5, bytes([actor.get("state", 0)]))
        word(state, address + 44, address + 384)
        patch(state, address + 384, struct.pack("<4i", *actor["position"], 0))
    expected.ray_replies = replies
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.mutations = changes or {}
        machine.target_reply, machine.real_motion = None, False
        machine.ray_replies = replies
        machine.indices.clear()
    return expected, (QUERY_ACTORS + owner * 512 if owner is not None else 0, POSITION)


def target_checks(machines, math):
    cases = []
    for axis, values in (
        (0, (-8001, -8000, 0, 8000, 8001, -2147483648)),
        (1, (-4001, -4000, 0, 4000, 4001)),
        (2, (-8001, -8000, 0, 8000, 8001)),
    ):
        for value in values:
            position = [100, 200, 300]
            position[axis] = value
            cases.append(
                dict(
                    actors=[{"position": [0, 0, 0]}, {"position": position}],
                    replies=(0,),
                )
            )
    for flags, state, reply in itertools.product(
        (0, 1, 2, 8, 9), (0, 5, 10, 11), (0, 0x800C3028)
    ):
        cases.append(
            dict(
                actors=[
                    {"position": [0, 0, 0]},
                    {"position": [100, 200, 300], "flags": flags, "state": state},
                ],
                replies=(reply,),
            )
        )
    for replies in ((0,), (0x800C3028, 0), (0, 0x800C3028)):
        cases.append(
            dict(
                actors=[
                    {"position": [0, 0, 0]},
                    {"position": [1000, 0, 0]},
                    {"position": [-1000, 0, 0]},
                    {"position": [999, 0, 0]},
                ],
                replies=replies,
            )
        )
    cases += [
        dict(actors=[], owner=None),
        dict(actors=[], count=-1),
        dict(actors=[{"position": [0, 0, 0]}], owner=None),
    ]
    cases.append(
        dict(
            actors=[
                {"position": [0, 0, 0]},
                {"position": [100, 0, 0]},
                {"position": [0, 0, 0]},
            ],
            changes={"ray": [(COUNT, struct.pack("<h", 2))]},
        )
    )
    for case in cases:
        expected, args = target_state(machines, math, **case)
        value = expected.find(*args)
        run(machines, expected.state, TARGET, args, value, expected.events)
    return len(cases)


def checks(machines, math):
    counts, trapped = [0, 0], 0
    for action, height, yaw in itertools.product(
        (0x807, 0x310, 0x311), (-2147483648, -1000, 1000), (-32768, 1234, 32767)
    ):
        expected = prepare(
            machines, math, launch=True, action=action, height=height, yaw=yaw
        )
        trapped += step(machines, expected, LAUNCH)
        counts[0] += 1
    for action, view in ((0x310, (-38912, -24576)), (0x311, (-22528, -40960))):
        expected = prepare(machines, math, launch=True, action=action, view=view)
        trapped += step(machines, expected, LAUNCH)
        counts[0] += 1
    for speed, result, floor in itertools.product(
        (-2147483648, -1, 0, 1, 4, 5, 200, 2147483647),
        (-1, 0, 1),
        (-10000, -222, 10000),
    ):
        expected = prepare(machines, math, speed=speed, floor=floor)
        step(machines, expected, CONTROL, result)
        counts[1] += 1
    for kind, flags, state, owner, map_id in itertools.product(
        (0x71, 0x72, 0x75, 0x76, 0x78, 0x7F, 0x80),
        (0, 1, 2, 0x100, 0x1000),
        (0, 5, 6, 11),
        (ACTOR, ACTOR_B),
        (1, 12),
    ):
        expected = prepare(
            machines,
            math,
            kind=kind,
            actor_flags=flags,
            actor_state=state,
            map_id=map_id,
            amount=255,
            contacts=((0, 0x2000, owner),),
        )
        step(machines, expected, CONTROL)
        counts[1] += 1
    for action, flags in itertools.product(
        (0x513, 0x533, 0x534, 0x535, 0x536), (0, 0x200, 0x1000, 0x2000)
    ):
        expected = prepare(
            machines,
            math,
            action=action,
            contacts=((0, flags, ACTOR), (2, 0x2000, ACTOR_B)),
        )
        step(machines, expected, CONTROL)
        counts[1] += 1
    for target, reply, actor_flags, actor_state, height, material in itertools.product(
        (0, ACTOR_B), (0, ACTOR_B), (0, 3), (0, 11), (1000, -2147483648), (0, 0x200)
    ):
        expected = prepare(
            machines,
            math,
            tick=((POOL + 8) >> 2) & 15,
            target=target,
            target_reply=reply,
            actor_flags=actor_flags,
            actor_state=actor_state,
            height=height,
            material=material,
        )
        step(machines, expected, CONTROL)
        counts[1] += 1
    for entry, key, changes in (
        (LAUNCH, "move", [(WORLD_RESULT, struct.pack("<4i", 500, -600, 700, -800))]),
        (
            LAUNCH,
            "terrain",
            [(POOL + 104, struct.pack("<3i", 2147483647, 0, -2147483648))],
        ),
        (CONTROL, "update", [(POOL + 136, bytes(4))]),
        (CONTROL, "find", [(ACTOR_B, struct.pack("<I", 3))]),
        (CONTROL, "restore", [(POOL + 132, bytes(4))]),
        (CONTROL, "action", [(CURRENT, struct.pack("<I", ACTOR_B))]),
    ):
        expected = prepare(
            machines,
            math,
            launch=entry == LAUNCH,
            changes={key: changes},
            tick=((POOL + 8) >> 2) & 15,
            target=ACTOR_B if key == "restore" else 0,
            target_reply=ACTOR_B,
            contacts=((0, 0x2000, ACTOR),),
        )
        trapped += step(machines, expected, entry)
        counts[int(entry == CONTROL)] += 1
    return counts, trapped


def lifecycle(machines, math):
    expected = prepare(machines, math, launch=True)
    step(machines, expected, LAUNCH)
    for _ in range(50):
        step(machines, expected, CONTROL)
    own = COLLISIONS + expected.read(POOL + 102, "<h") * 48
    word(expected.state, own + 16, 1, machines)
    patch(expected.state, own + 40, struct.pack("<Q", 1 << 2), machines)
    half(expected.state, COLLISIONS + 2 * 48 + 26, 0x2000, machines)
    word(expected.state, COLLISIONS + 2 * 48 + 36, ACTOR, machines)
    # The launch fixture only owns its actor, so add the pickup globals here.
    for base, contents in pickup_state((), math).state.items():
        if base not in expected.state and base not in (TICKS,):
            if any(
                max(base, first) < min(base + len(contents), first + len(data))
                for first, data in expected.state.items()
            ):
                continue
            expected.state[base] = contents
            for machine in machines:
                put(machine, base, bytes(contents))
    word(expected.state, ACTOR, 0, machines)
    patch(expected.state, ACTOR + 4, bytes([1, 0]), machines)
    half(expected.state, ACTOR + 120, 0, machines)
    patch(expected.state, ACTOR + 26, bytes([11]), machines)
    patch(expected.state, ACTOR + 0x150, bytes([4]) * 21, machines)
    step(machines, expected, CONTROL)
    return 52


def rice_state(machine):
    def vector(address):
        return dict(zip(("x", "y", "z"), read(machine, address, "<3i"), strict=True))

    return {
        "owner": 0,
        "target": None
        if not read(machine, POOL + 132, "<I")[0]
        else read(machine, POOL + 132, "<I")[0],
        "flight": {
            "position": vector(POOL + 40),
            "velocity": vector(POOL + 104),
            "gravity": read(machine, POOL + 116, "<i")[0],
            "speed": read(machine, POOL + 136, "<i")[0],
            "floor": read(machine, POOL + 140, "<i")[0],
            "submerged": bool(read(machine, POOL + 12, "<I")[0] & 1),
        },
        "transform": {
            "rotation": [
                list(read(machine, POOL + 20 + i * 6, "<3h")) for i in range(3)
            ],
            "translation": vector(POOL + 40),
        },
        "rotation": list(read(machine, POOL + 96, "<3h")),
    }


def replay(machines, math, directory, volume):
    files = volume_files(File(volume))
    previous_map, map_bytes = None, None
    counts = []
    for targeting in (False, True):
        count = 0
        name = "jp-rice-target-oracle.jsonl" if targeting else "jp-rice-oracle.jsonl"
        with (directory / name).open() as records:
            for number, line in enumerate(records):
                row = json.loads(line)
                if targeting:
                    expected, args = target_state(
                        machines, math, row["actors"], position=row["position"]
                    )
                else:
                    expected = prepare(
                        machines,
                        math,
                        launch=True,
                        action=row["action"],
                        yaw=row["yaw"],
                        view=(row["direction"][0], row["direction"][2]),
                    )
                state = expected.state
                if not targeting:
                    patch(state, POOL, bytes(148), machines)
                    patch(state, COLLISIONS + 48, bytes(48), machines)
                    patch(
                        state,
                        ROOT_POSITION,
                        struct.pack("<4i", *row["actor"], 0),
                        machines,
                    )
                word(state, TERRAIN_STATE, MAP, machines)
                patch(state, TERRAIN_STATE + 4, bytes(28), machines)
                half(state, COLLISION_COUNT, 1, machines)
                if previous_map != row["map"]:
                    previous_map = row["map"]
                    resource = files[
                        (
                            name_hash(r"o:\cdimage\game\stage\map" + str(previous_map)),
                            name_hash("map.mcd"),
                        )
                    ]
                    if MAP + resource.size >= POOL - 8:
                        raise ValueError("rice map overlaps owned items")
                    load_map(machines, files, previous_map)
                    map_bytes = get(machines[0], MAP, resource.size)
                for entry in (TARGET,) if targeting else (LAUNCH, CONTROL):
                    snapshots, calls = None, None
                    for machine in machines:
                        machine.real_motion = True
                        if not targeting:
                            machine.attachments = (tuple(row["origin"]) + (0,),)
                            args = (ACTOR,) if entry == LAUNCH else (POOL,)
                            if entry == CONTROL:
                                before = row["before"]["flight"]
                                put(
                                    machine,
                                    POOL + 116,
                                    struct.pack("<i", before["gravity"]),
                                )
                                put(
                                    machine,
                                    POOL + 136,
                                    struct.pack(
                                        "<2i", before["speed"], before["floor"]
                                    ),
                                )
                                put(machine, COLLISIONS + 48 + 16, bytes(4))
                                if rice_state(machine) != row["before"]:
                                    raise ValueError(
                                        f"rice record {number} changed launch/pre-control state"
                                    )
                        machine.events.clear()
                        machine.indices.clear()
                        result = machine.checked_call(entry, *args) & 0xFFFFFFFF
                        if targeting:
                            wanted = (
                                0
                                if row["target"] is None
                                else QUERY_ACTORS + row["target"] * 512
                            )
                            if result != wanted:
                                raise ValueError(
                                    f"rice target record {number} differs: {result:#x} != {wanted:#x}"
                                )
                        else:
                            actual = rice_state(machine)
                            if actual != row["launch" if entry == LAUNCH else "after"]:
                                raise ValueError(
                                    f"rice record {number} at {entry:#x} differs: {actual=}"
                                )
                            if entry == CONTROL:
                                cues = recorded_cues(machine.events)
                                alive = ("remove", POOL) not in machine.events
                                flags = read(machine, COLLISIONS + 48 + 26, "<H")[0]
                                owner = (
                                    None
                                    if not read(machine, COLLISIONS + 48 + 36, "<I")[0]
                                    else 0
                                )
                                if (
                                    cues != row["cues"]
                                    or alive != row["alive"]
                                    or flags != row["flags"]
                                    or owner != row["owner"]
                                ):
                                    raise ValueError(
                                        f"rice record {number} changed cues/collision: {cues=}, {alive=}, {flags=}, {owner=}"
                                    )
                        current = {
                            address: get(machine, address, len(contents))
                            for address, contents in state.items()
                        }
                        if snapshots is None:
                            snapshots, calls = current, list(machine.events)
                        elif snapshots != current or machine.events != calls:
                            raise ValueError(
                                f"rice record {number} changes complete owned state/calls"
                            )
                        if get(machine, MAP, len(map_bytes)) != map_bytes:
                            raise ValueError("rice replay modified terrain resources")
                    count += int(entry != LAUNCH)
        if not count:
            raise ValueError(f"rice replay received no {name} records")
        counts.append(count)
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
        raise ValueError("run exact GAME.EXE build before poisoned-rice checks")
    code = compile_fixture(ROOT / "src/game.exe/poisoned_rice.c", CODE)
    machines = [
        RiceMachine(original),
        RiceMachine(rebuilt),
        RiceMachine(original, code),
    ]
    math = GrappleMath(original)
    (launches, controls), trapped = checks(machines, math)
    print(
        f"Poisoned rice: {launches} launches ({trapped} SDK traps), {controls} controls, {target_checks(machines, math)} targeting cases and {lifecycle(machines, math)} lifecycle steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        flight, target = replay(machines, math, args.private, args.volume)
        print(
            f"Existing JP rice records: {flight} launch/update and {target} real-terrain target searches pass complete owned state and ABI",
            flush=True,
        )


if __name__ == "__main__":
    main()
