#!/usr/bin/env python3
"""Check fire-arrow aiming, orientation, flame submission and blast lifetimes.

Real SDK math, model updates, item/collision ownership and alert publication run.
Owned motion, aim replies, world points and projection/presentation are bounded.
Private replay preserves the ranged oracle's model-update/removal boundaries,
then also checks its inputs with real model updates and collision removal.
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

from build import compile_fixture
from check_actor_physics import MAP, TERRAIN as TERRAIN_STATE, load_map
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_actor_thinking import SEED
from check_blade_control import PARTS
from check_collision_iterator import ALLOCATE as COLLISION
from check_effect_pool import patch, verify, word
from check_explosives import (
    CODE,
    ROOT_POSITION,
    ExpectedGrenade,
    prepare as explosive_state,
    recorded_cues,
    step as explosive_step,
)
from check_geometry import ROOT, SQRT, SIN, COS, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_motion import CURRENT, NODE
from check_item_pool import ACTOR, IDENTITY, POOL, POSITION, WORLD_RESULT
from check_map_models import owned
from check_map_object_contacts import (
    ALERT_DURATIONS,
    ALERT_TIMER,
    DIFFICULTY,
    NOTICE,
    PLAYER,
)
from check_pickup_control import ACTOR_B
from check_smoke_bombs import SmokeMachine
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL, AIM, DISTANCE = 0x80056B10, 0x80057000, 0x8001C738, 0x8002F428
UPDATE, PROJECT, SPRITE = 0x80017FD0, 0x80018030, 0x80017944
TICKS, SPRITES = 0x8008EAA4, 0x800C5138
TARGET_POSITION, SCRATCH = 0x80156008, 0x801E0000


class FireArrowMachine(SmokeMachine):
    def __init__(self, image, codes=()):
        super().__init__(image, codes)
        self.aim_reply, self.flame_depth, self.flame_xy = 0, 400, (123, -456)
        self.stub_update = False
        self.capture_removal = False
        self.projection_trap = False
        start = CONTROL - 0x80011800
        bodies = [(CONTROL, image[start : start + 1092])]
        bodies.extend(
            (target, code) for entry, target, code in codes if entry == CONTROL
        )
        for base, code in bodies:
            for offset, (instruction,) in enumerate(struct.iter_unpack("<I", code)):
                if instruction == 0x0007000D:
                    address = base + offset * 4
                    self.cpu.hook_add(
                        unicorn.UC_HOOK_CODE,
                        self.divide_trap,
                        begin=address,
                        end=address,
                    )
        for entry in (LAUNCH, CONTROL, AIM, DISTANCE, SQRT, UPDATE, PROJECT, SPRITE):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def divide_trap(self, cpu, address, size, data):
        self.projection_trap = True

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (LAUNCH, CONTROL):
            return
        ra = cpu.reg_read(mips.UC_MIPS_REG_RA)
        if entry in (SIN, COS) and 0x80070490 <= ra < 0x80070720:
            return
        if entry == SQRT and DISTANCE <= ra < 0x8002F4AC:
            return
        if (
            entry == COLLISION
            and self.capture_removal
            and cpu.reg_read(mips.UC_MIPS_REG_A1) == 0
        ):
            part = cpu.reg_read(mips.UC_MIPS_REG_A0)
            index = read(self, part + 86, "<h")[0]
            self.events.append(("collision", part, 0))
            self.indices["collision"] += 1
            own = COLLISIONS + index * 48
            put(
                self, own + 26, struct.pack("<H", read(self, own + 26, "<H")[0] | 0x400)
            )
            # The existing recorder marks the collision disabled but keeps its
            # index. Reproduce that boundary only for captured-state comparison.
            cpu.reg_write(mips.UC_MIPS_REG_V0, index)
            cpu.reg_write(mips.UC_MIPS_REG_PC, ra)
            return
        if entry not in (AIM, DISTANCE, SQRT, UPDATE, PROJECT, SPRITE):
            return super().boundary(cpu, address, size, data)
        a, b = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if entry == AIM:
            event = ("aim", a, read(self, b, "<3i"))
        elif entry == DISTANCE:
            event = ("distance", a, b, read(self, a, "<3i"), read(self, b, "<3i"))
        elif entry == SQRT:
            event = ("sqrt", signed(a))
        elif entry == UPDATE:
            event = ("update", get(self, a, 88))
        elif entry == PROJECT:
            event = ("flame_project", a, b, get(self, a, 88))
        else:
            event = ("sprite", a, short(b), get(self, a, 36))
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if entry in (DISTANCE, SQRT) or (entry == UPDATE and not self.stub_update):
            return
        if entry == AIM:
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.aim_reply)
        elif entry == PROJECT:
            put(self, b, struct.pack("<2h", *self.flame_xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.flame_depth & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, ra)


class ExpectedFireArrow(ExpectedGrenade):
    def sqrt(self, value):
        value = signed(value)
        self.emit("sqrt", value)
        return self.math.call(SQRT, value)

    def distance(self, a, b):
        self.emit(
            "distance",
            a,
            b,
            struct.unpack("<3i", peek(self.state, a, 12)),
            struct.unpack("<3i", peek(self.state, b, 12)),
        )
        put(self.math, SCRATCH, peek(self.state, a, 16))
        put(self.math, SCRATCH + 16, peek(self.state, b, 16))
        return self.math.call(DISTANCE, SCRATCH, SCRATCH + 16)

    def basis(self, slot, backward, velocity):
        up = (
            (0, 0, signed(-velocity[1]))
            if velocity[0] == velocity[2] == 0
            else (0, -4096, 0)
        )
        along = self.normal(self.cross(up, backward))
        up = self.normal(self.cross(backward, along))
        for column, vector in enumerate((along, up, backward)):
            for row, value in enumerate(vector):
                half(self.state, slot + 20 + (row * 3 + column) * 2, value)

    def launch(self):
        slot = self.allocate()
        self.emit("world", self.read(ACTOR + 96, "<I") + 1060, 0)
        patch(self.state, WORLD_RESULT, struct.pack("<4i", *self.attachments[0]))
        half(self.state, slot, 9)
        half(self.state, slot + 2, 7)
        self.register(slot)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        velocity = self.normal(struct.unpack("<3i", peek(self.state, self.source, 12)))
        patch(self.state, slot + 104, struct.pack("<3i", *velocity))
        word(self.state, slot + 116, 4)
        word(self.state, slot + 128, ACTOR)
        word(self.state, CURRENT, NODE)
        half(self.state, NODE + 12, self.material)
        self.emit(
            "terrain", *struct.unpack("<3i", peek(self.state, WORLD_RESULT, 12)), 1
        )
        if self.height == -2147483648:
            word(self.state, slot + 136, 0)
            patch(self.state, slot + 104, bytes(12))
        else:
            backward = tuple(
                signed(-x)
                for x in struct.unpack("<3i", peek(self.state, slot + 104, 12))
            )
            word(self.state, slot + 136, 400)
            distance = self.read(self.source + 12)
            player = self.read(PLAYER, "<I") == ACTOR
            if player:
                self.emit(
                    "aim", ACTOR, struct.unpack("<3i", peek(self.state, slot + 104, 12))
                )
                word(self.state, slot + 132, self.aim_reply)
            speed = self.read(slot + 136)
            for axis in range(3):
                at = slot + 104 + axis * 4
                word(self.state, at, signed(self.read(at) * speed) >> 12)
            if player and (target := self.read(slot + 132, "<I")):
                owner = self.read(slot + 128, "<I")
                distance = max(
                    0,
                    signed(
                        self.distance(
                            self.read(owner + 44, "<I"), self.read(target + 44, "<I")
                        )
                        - 500
                    ),
                )
            if distance < 0:
                word(self.state, slot + 108, self.read(slot + 108) - 100)
            elif player or distance > 2048:
                if not player:
                    distance = signed(distance - (self.random() & 8191))
                x, _, z = struct.unpack("<3i", peek(self.state, slot + 104, 12))
                horizontal = self.sqrt(x * x + z * z)
                if horizontal:
                    numerator = signed((distance - (0 if player else 2000)) << 4) >> 3
                    word(
                        self.state,
                        slot + 108,
                        self.read(slot + 108) - divide(numerator, horizontal),
                    )
            self.basis(
                slot, backward, struct.unpack("<3i", peek(self.state, slot + 104, 12))
            )
        half(self.state, slot + 102, -1)
        own = COLLISIONS + self.collision(slot + 16, 1) * 48
        patch(self.state, own + 28, struct.pack("<3h", 400, 200, 400))
        word(self.state, own + 36, ACTOR)
        half(self.state, own + 26, 0x5049)
        self.emit("smoke", peek(self.state, slot + 40, 16), 4)
        self.emit("sound", slot + 40, 52, peek(self.state, slot + 40, 16))
        return slot + 8

    def alert(self, cause, position=POOL + 40):
        self.emit("alert", cause, position, peek(self.state, position, 16))
        duration = self.read(
            ALERT_DURATIONS + (self.read(DIFFICULTY, "<h") - 1) * 2, "<h"
        )
        duration = (
            duration >> 1
            if cause == 1
            else duration * 3 >> 2
            if cause == 2
            else duration
        )
        half(self.state, ALERT_TIMER, duration)
        patch(self.state, NOTICE, peek(self.state, position, 12))
        word(self.state, NOTICE + 12, 1)

    def update(self):
        self.emit("update", peek(self.state, POOL + 16, 88))
        if not self.stub_update:
            put(self.math, SCRATCH, peek(self.state, POOL + 16, 88))
            self.math.call(UPDATE, SCRATCH)
            patch(self.state, POOL + 16, get(self.math, SCRATCH, 88))

    def control(self, result):
        if self.read(POOL + 8):
            for axis in range(3):
                own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                half(self.state, own + 28 + axis * 2, self.read(POOL + 8, "<H") << 9)
            word(self.state, POOL + 8, self.read(POOL + 8) + 1)
            if self.read(POOL + 8) >= 5:
                self.collision(POOL + 16, 0)
                self.remove(POOL)
            return
        self.emit("motion", peek(self.state, POOL + 8, 140))
        if result < 0:
            self.collision(POOL + 16, 0)
            self.remove(POOL)
            return
        if self.read(POOL + 12) & 1:
            half(self.state, POOL + 2, 16)
        if result or not self.read(POOL + 136):
            if not self.read(POOL + 12) & 1:
                word(self.state, POOL + 12, self.read(POOL + 12) | 1)
                word(self.state, POOL + 8, 1)
                own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                half(self.state, own + 26, self.read(own + 26, "<H") | 0x100)
                self.emit("explosion", peek(self.state, POOL + 40, 16), 1)
                self.alert(3)
            else:
                self.collision(POOL + 16, 0)
                self.remove(POOL)
        backward = tuple(signed(-x) for x in self.normal(self.velocity()))
        self.basis(POOL, backward, backward)
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))
        sprite = SPRITES + (self.read(TICKS) & 3) * 36
        self.update()
        self.emit(
            "flame_project", POOL + 16, sprite + 4, peek(self.state, POOL + 16, 88)
        )
        patch(self.state, sprite + 4, struct.pack("<2h", *self.flame_xy))
        if self.flame_depth > 0:
            scale = divide(0x258000, signed(self.flame_depth << 2))
            word(self.state, sprite + 32, 0)
            patch(
                self.state, sprite + 28, struct.pack("<2h", short(scale), short(scale))
            )
            self.emit(
                "sprite", sprite, short(self.flame_depth), peek(self.state, sprite, 36)
            )
        if not self.read(TICKS) & 3:
            self.emit("smoke", peek(self.state, POOL + 40, 16), 3)
        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
        if self.read(own + 16):
            self.query(True)
            while (index := self.query()) >= 0:
                if not self.read(COLLISIONS + index * 48 + 26, "<H") & 0x200:
                    self.emit("explosion", peek(self.state, POOL + 40, 16), 1)
                    own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                    half(self.state, own + 26, self.read(own + 26, "<H") | 0x100)
                    word(self.state, POOL + 8, 1)
                    self.alert(2)


def prepare(
    machines,
    math,
    *,
    launch=False,
    player=False,
    target=0,
    target_position=(9000, -5000, 7000),
    distance=5000,
    tick=0,
    depth=400,
    source=POSITION,
    velocity=(123, -57, -234),
    **settings,
):
    prior = explosive_state((), math, launch=launch, **settings)
    state = prior.state
    state.update(
        owned(
            (),
            (
                (ACTOR_B - 8, 376),
                (TARGET_POSITION - 8, 32),
                (TICKS - 8, 20),
                (SPRITES - 8, 5 * 36 + 16),
            ),
        )
    )
    regions = sorted(
        (address, address + len(contents)) for address, contents in state.items()
    )
    if any(a[1] > b[0] for a, b in zip(regions, regions[1:])):
        raise ValueError("fire-arrow fixture has overlapping owned regions")
    expected = ExpectedFireArrow(state, math, settings.get("changes"))
    expected.height, expected.material = prior.height, prior.material
    expected.source, expected.aim_reply = source, target
    expected.flame_depth, expected.flame_xy = depth, (123, -456)
    expected.stub_update = False
    word(state, PLAYER, ACTOR if player else ACTOR_B)
    word(state, ACTOR_B + 44, TARGET_POSITION)
    patch(state, TARGET_POSITION, struct.pack("<4i", *target_position, -1111))
    word(state, TICKS, tick)
    if launch:
        if source != POSITION:
            patch(state, source, peek(state, POSITION, 16))
        word(state, source + 12, distance)
    else:
        half(state, POOL, 9)
        half(state, POOL + 2, 7)
        patch(state, POOL + 104, struct.pack("<4i", *velocity, 4))
        half(state, COLLISIONS + 48 + 26, 0x5049)
        patch(state, COLLISIONS + 48 + 28, struct.pack("<3h", 400, 200, 400))
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.terrain_replies = ((expected.height, expected.material),)
        machine.attachments, machine.mutations = (
            expected.attachments,
            settings.get("changes") or {},
        )
        machine.aim_reply = target
        machine.flame_depth, machine.flame_xy = expected.flame_depth, expected.flame_xy
        machine.real_motion, machine.stub_update = False, False
        machine.capture_removal = False
    return expected


def step(machines, expected, entry, result=0):
    try:
        return int(
            explosive_step(
                machines,
                expected,
                entry,
                result,
                launch_entry=LAUNCH,
                launch_args=(ACTOR, expected.source),
            )
        )
    except ZeroDivisionError:
        for machine in machines:
            machine.events.clear()
            machine.projection_trap = False
            try:
                machine.checked_call(entry, POOL)
            except unicorn.UcError as error:
                if error.errno != unicorn.UC_ERR_EXCEPTION:
                    raise
                if not machine.projection_trap:
                    raise ValueError(
                        "fire-arrow projection changed its divide-by-zero trap"
                    ) from error
            else:
                raise ValueError("fire-arrow projection stopped trapping")
            if machine.events != expected.events:
                raise ValueError("fire-arrow projection trap changed callbacks")
        verify(machines, expected.state)
        return 1


def checks(machines, math):
    counts, traps = [0, 0], 0
    for player, distance, height, direction in itertools.product(
        (False, True),
        (-2147483648, -1, 0, 2048, 2049, 5000, 134217728, 2147483647),
        (-2147483648, 1000),
        ((0, 4096, 0), (1200, -2400, 3600), (-32768, 0, -32768)),
    ):
        expected = prepare(
            machines,
            math,
            launch=True,
            player=player,
            distance=distance,
            height=height,
            direction=direction,
        )
        traps += step(machines, expected, LAUNCH)
        counts[0] += 1
    for position in (
        (-123, 456, -789),
        (0, 0, 0),
        (9000, -5000, 7000),
        (-2147483648, 0, 2147483647),
    ):
        expected = prepare(
            machines,
            math,
            launch=True,
            player=True,
            target=ACTOR_B,
            target_position=position,
        )
        traps += step(machines, expected, LAUNCH)
        counts[0] += 1
    for source in (WORLD_RESULT, POOL + 40, POOL + 104):
        expected = prepare(machines, math, launch=True, source=source)
        traps += step(machines, expected, LAUNCH)
        counts[0] += 1
    for age, result, speed, wet in itertools.product(
        (-2147483648, -1, 0, 1, 3, 4, 5, 2147483647),
        (-1, 0, 1),
        (0, 1, 400),
        (False, True),
    ):
        expected = prepare(machines, math, ticks=age, speed=speed, wet=wet)
        traps += step(machines, expected, CONTROL, result)
        counts[1] += 1
    for tick, depth in itertools.product(
        (0, 1, 2, 3, 2147483647),
        (-2147483648, -1, 0, 1, 32767, 32768, 536870912, 1073741824, 1073741825),
    ):
        expected = prepare(machines, math, tick=tick, depth=depth)
        traps += step(machines, expected, CONTROL)
        counts[1] += 1
    for flags in (0, 0x100, 0x200, 0x1200, 0x2000, 0x4000, 0x5044, 0xFFFF):
        expected = prepare(
            machines,
            math,
            contacts=((0, flags, ACTOR), (2, 0x2000, ACTOR_B), (3, 0x200, ACTOR_B)),
        )
        traps += step(machines, expected, CONTROL)
        counts[1] += 1
    for velocity in (
        (0, 0, 0),
        (0, -4096, 0),
        (-32768, 0, -32768),
        (-2147483648, 2147483647, -1),
    ):
        expected = prepare(machines, math, velocity=velocity)
        traps += step(machines, expected, CONTROL)
        counts[1] += 1
    for entry, key, changes in (
        (LAUNCH, "register", [(WORLD_RESULT, struct.pack("<4i", 99, -88, 77, -66))]),
        (LAUNCH, "normal", [(WORLD_RESULT, struct.pack("<4i", 100, 200, 300, 400))]),
        (
            LAUNCH,
            "aim",
            [
                (POSITION + 12, struct.pack("<i", -1)),
                (POOL + 136, struct.pack("<i", 65536)),
            ],
        ),
        (LAUNCH, "distance", [(TARGET_POSITION, struct.pack("<3i", -123, 456, -789))]),
        (LAUNCH, "random", [(POOL + 104, struct.pack("<3i", 0, -123, 0))]),
        (
            CONTROL,
            "motion",
            [(POOL + 136, bytes(4)), (POOL + 12, struct.pack("<I", 1))],
        ),
        (CONTROL, "draw", [(TICKS, struct.pack("<i", 2))]),
        (CONTROL, "update", [(TICKS, struct.pack("<i", 1))]),
        (CONTROL, "flame_project", [(TICKS, struct.pack("<i", 0))]),
        (CONTROL, "sprite", [(POOL + 40, struct.pack("<3i", 1000, -2000, 3000))]),
        (
            CONTROL,
            "explosion",
            [(POOL + 102, struct.pack("<h", 3)), (POOL + 8, bytes(4))],
        ),
    ):
        expected = prepare(
            machines,
            math,
            launch=entry == LAUNCH,
            player=key in ("aim", "distance"),
            target=ACTOR_B if key == "distance" else 0,
            changes={key: changes},
            contacts=((2, 0x2000, ACTOR_B),),
        )
        traps += step(machines, expected, entry)
        counts[int(entry == CONTROL)] += 1
    return counts, traps


def lifecycle(machines, math):
    count = 0
    for wet in (False, True):
        expected = prepare(machines, math, launch=True)
        step(machines, expected, LAUNCH)
        count += 1
        for tick in range(12):
            word(expected.state, TICKS, tick, machines)
            step(machines, expected, CONTROL)
            count += 1
        word(expected.state, POOL + 12, int(wet), machines)
        step(machines, expected, CONTROL, 1)
        count += 1
        if not wet:
            for _ in range(4):
                step(machines, expected, CONTROL)
                count += 1
        if ("remove", POOL) not in expected.events:
            raise ValueError("fire-arrow lifecycle retained the removed item")
    return count


def arrow_state(machine):
    def vector(address):
        return dict(zip(("x", "y", "z"), read(machine, address, "<3i"), strict=True))

    handler, age = read(machine, POOL + 2, "<h")[0], read(machine, POOL + 8, "<i")[0]
    return {
        "owner": 0,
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
        "rotation": list(read(machine, POOL + 120, "<3h")),
        "phase": {"Exploding": age}
        if handler == 7 and age
        else "Flaming"
        if handler == 7
        else "Flying",
        "fire_model": read(machine, POOL, "<h")[0] == 9,
        "flame": any(event[0] == "flame_project" for event in machine.events),
    }


def replay(machines, math, directory, volume):
    files = volume_files(File(volume))
    map_id, map_bytes, counts = None, None, Counter()
    with (directory / "jp-ranged-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            if row["kind"] not in ("Fire", "FirePlayer"):
                continue
            expected = prepare(
                machines,
                math,
                launch=True,
                player=row["kind"] == "FirePlayer",
                direction=row["direction"],
                distance=row["distance"],
                seed=row["seed"],
                tick=row["tick"],
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, COLLISIONS + 48, bytes(48), machines)
            patch(state, ROOT_POSITION, struct.pack("<4i", *row["origin"], 0), machines)
            word(state, TERRAIN_STATE, MAP, machines)
            patch(state, TERRAIN_STATE + 4, bytes(28), machines)
            half(state, COLLISION_COUNT, 1, machines)
            if map_id != row["map"]:
                map_id = row["map"]
                resource = files[
                    (
                        name_hash(r"o:\cdimage\game\stage\map" + str(map_id)),
                        name_hash("map.mcd"),
                    )
                ]
                if MAP + resource.size >= POOL - 8:
                    raise ValueError("fire-arrow map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            launched = None
            for stage in ("launch", "captured", "actual"):
                launching = stage == "launch"
                snapshots, calls = None, None
                for machine in machines:
                    machine.real_motion = True
                    machine.stub_update = machine.capture_removal = stage == "captured"
                    machine.attachments = (tuple(row["origin"]) + (0,),)
                    if not launching:
                        for address, contents in launched.items():
                            put(machine, address, contents)
                        machine.events.clear()
                        before = row["before"]
                        phase, flight = before["phase"], before["flight"]
                        put(
                            machine,
                            POOL + 8,
                            struct.pack(
                                "<i",
                                phase["Exploding"] if isinstance(phase, dict) else 0,
                            ),
                        )
                        put(
                            machine,
                            POOL + 12,
                            struct.pack("<I", int(flight["submerged"])),
                        )
                        put(machine, POOL + 116, struct.pack("<i", flight["gravity"]))
                        put(
                            machine,
                            POOL + 136,
                            struct.pack("<2i", flight["speed"], flight["floor"]),
                        )
                        other = row["other_index"]
                        contact, part = COLLISIONS + other * 48, PARTS + other * 88
                        put(machine, contact, struct.pack("<I", part))
                        put(
                            machine, contact + 26, struct.pack("<H", row["other_flags"])
                        )
                        put(machine, contact + 36, struct.pack("<I", ACTOR_B))
                        put(
                            machine,
                            part + 24,
                            struct.pack("<3i", *row["other_position"]),
                        )
                        put(
                            machine,
                            COLLISIONS + 48 + 16,
                            struct.pack("<I", int(bool(row["other_flags"]))),
                        )
                        put(
                            machine,
                            COLLISIONS + 48 + 40,
                            struct.pack("<Q", 1 << other if row["other_flags"] else 0),
                        )
                        if arrow_state(machine) != before:
                            raise ValueError(
                                f"fire-arrow record {number} changed pre-control state"
                            )
                    machine.events.clear()
                    machine.indices.clear()
                    machine.checked_call(
                        LAUNCH if launching else CONTROL,
                        *((ACTOR, POSITION) if launching else (POOL,)),
                    )
                    actual, cues = arrow_state(machine), recorded_cues(machine.events)
                    if stage != "actual" and (
                        actual != row["launch" if launching else "after"]
                        or cues != row["launch_cues" if launching else "cues"]
                    ):
                        raise ValueError(
                            f"saved JP fire-arrow record {number} differs: {actual=}, {cues=}"
                        )
                    if launching:
                        if read(machine, SEED, "<I")[0] != row["launch_seed"]:
                            raise ValueError(
                                f"fire-arrow record {number} changed launch RNG"
                            )
                    elif stage == "captured":
                        alive = ("remove", POOL) not in machine.events
                        flags = read(machine, COLLISIONS + 48 + 26, "<H")[0]
                        size = list(read(machine, COLLISIONS + 48 + 28, "<3h"))
                        owner = (
                            0 if read(machine, COLLISIONS + 48 + 36, "<I")[0] else None
                        )
                        if (alive, flags, size, owner) != (
                            row["alive"],
                            row["flags"],
                            row["size"],
                            row["owner"],
                        ):
                            raise ValueError(
                                f"fire-arrow record {number} changed collision/removal: {alive=}, {flags=}, {size=}, {owner=}"
                            )
                    current = {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    }
                    if snapshots is None:
                        snapshots, calls = current, list(machine.events)
                    elif snapshots != current or machine.events != calls:
                        raise ValueError(
                            f"fire-arrow record {number} changes full owned state or callbacks"
                        )
                    if get(machine, MAP, len(map_bytes)) != map_bytes:
                        raise ValueError("fire-arrow replay modified terrain")
                if launching:
                    launched = snapshots
            counts[row["kind"]] += 1
    if not counts:
        raise ValueError("fire-arrow replay received no records")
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
        raise ValueError("run exact GAME.EXE build before fire-arrow checks")
    codes = (
        (
            LAUNCH,
            CODE,
            compile_fixture(ROOT / "src/game.exe/fire_arrow_launch.c", CODE),
        ),
        (
            CONTROL,
            CODE + 0x1000,
            compile_fixture(ROOT / "src/game.exe/fire_arrow_control.c", CODE + 0x1000),
        ),
    )
    machines = [
        FireArrowMachine(original),
        FireArrowMachine(rebuilt),
        FireArrowMachine(original, codes),
    ]
    math = GrappleMath(original)
    (launches, controls), traps = checks(machines, math)
    print(
        f"Fire arrows: {launches} launches, {controls} controls ({traps} SDK/division traps) and {lifecycle(machines, math)} lifecycle steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP fire-arrow records: {dict(replay(machines, math, args.private, args.volume))} pass launch/update, RNG, cues and full owned state",
            flush=True,
        )


if __name__ == "__main__":
    main()
