#!/usr/bin/env python3
"""Check resurrection marker choice, decoy motion, streaming wait and expiry.

Real item ownership, RNG and model rotation execute. Owned terrain replies,
action changes, drawing, fades and final voice/smoke emission are boundaries.
Private records also run actual MCD terrain; these are not ordinary-play proof.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_actions import (
    CURRENT as CURRENT_ACTOR,
    MOTION_GLOBAL,
    ROTATION_GLOBAL,
    STATS_GLOBAL,
)
from check_actor_physics import MAP, TERRAIN as TERRAIN_STATE, load_map
from check_actor_setup import read
from check_actor_thinking import SEED
from check_arrows import prepare as arrow_inputs
from check_caltrops import ROTATION
from check_effect_pool import patch, run, word
from check_fire_arrows import ExpectedFireArrow, FireArrowMachine, UPDATE, SCRATCH
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_invisibility import HEADER, FACES, ALT_MODEL, ALT_HEADER, ALT_FACES, MODE
from check_item_motion import CURRENT, NODE
from check_item_pool import ACTOR, IDENTITY, LIST, MARKERS, MODEL, POOL, POSITION
from check_map_models import owned
from check_map_object_contacts import PLAYER
from check_pickup_control import ACTOR_B
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL, CODE = 0x8005A21C, 0x8005A5F0, 0x801A0000
VOICE, SMOKE, FADE, ACTION = 0x8005D5EC, 0x80046630, 0x8003BA58, 0x8001F304
RETURN_POSITION, VOICE_TICKS, RETURN_TICKS = 0x800C6420, 0x8008E998, 0x8008E99C
MAP_BUSY, MAP_ALTERNATE, XA, CAMERA_MODE, CAMERA_SNAP = (
    0x8008EB66,
    0x8008EB7A,
    0x8008EA70,
    0x8008EBC8,
    0x8008EBD0,
)
ALT_ROTATION, STATS, MARKER_POINTS = 0x80168008, 0x80169008, 0x80174008
GP = ("ConcealmentMode", "ResurrectionVoiceTicks", "ResurrectionReturnTicks")


class ResurrectionMachine(FireArrowMachine):
    def __init__(self, image, code=None):
        codes = ((LAUNCH, CODE, code), (CONTROL, CODE + 980, b"")) if code else ()
        super().__init__(image, codes)
        for entry in (LAUNCH, CONTROL, VOICE, SMOKE, FADE, ACTION):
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
        if entry not in (VOICE, SMOKE, FADE, ACTION):
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if entry == VOICE:
            event = ("voice", args[0], get(self, args[1], 16), short(args[2]))
        elif entry == SMOKE:
            event = (
                "cloud",
                get(self, args[0], 16),
                get(self, args[1], 16),
                signed(args[2]),
            )
        elif entry == FADE:
            event = ("fade", *map(short, args[:3]), signed(args[3]))
        else:
            event = ("action", *map(short, args[:2]))
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedResurrection(ExpectedFireArrow):
    def update(self, slot):
        self.emit("update", peek(self.state, slot + 16, 88))
        put(self.math, SCRATCH, peek(self.state, slot + 16, 88))
        self.math.call(UPDATE, SCRATCH)
        patch(self.state, slot + 16, get(self.math, SCRATCH, 88))

    def faces(self, model, enabled):
        face = self.read(self.read(model, "<I") + 12, "<I")
        i = 0
        while i < self.read(self.read(model, "<I") + 10, "<h"):
            at = face + i * 28 + 2
            flags = self.read(at, "<H")
            half(self.state, at, flags | 0x60 if enabled else flags & 0xFF9F)
            i += 1

    def restore_position(self, slot, *, previous=False):
        for axis in range(3):
            owner = self.read(slot + 128, "<I")
            target = owner + 28 if previous else self.read(owner + 44, "<I")
            word(self.state, target + axis * 4, self.read(RETURN_POSITION + axis * 4))

    def launch(self):
        slot = self.allocate()
        if self.read(ACTOR + 8, "<h") < self.read(ACTOR + 10, "<h"):
            half(self.state, ACTOR + 8, self.read(ACTOR + 10, "<h"))
        word(self.state, ACTOR, self.read(ACTOR, "<I") & 0xFFFFF0FF)
        nearest, best = -1, 0xFFFFFFFF
        for index in range(5):
            marker = self.read(MARKERS + index * 4, "<I")
            if not marker:
                continue
            source = self.read(ACTOR + 44, "<I")
            x = signed(self.read(marker) - self.read(source)) >> 8
            z = signed(self.read(marker + 8) - self.read(source + 8)) >> 8
            distance = (x * x + z * z) & 0xFFFFFFFF
            if distance < best:
                nearest, best = index, distance
        half(self.state, slot, 20)
        half(self.state, slot + 2, 21)
        self.register(slot)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        patch(self.state, slot + 40, peek(self.state, self.read(ACTOR + 44, "<I"), 16))
        word(self.state, slot + 44, self.read(slot + 44) - 600)
        half(self.state, slot + 98, self.read(self.read(ACTOR + 48, "<I") + 2, "<h"))
        self.update(slot)
        word(self.state, slot + 108, -8)
        word(self.state, slot + 128, ACTOR)
        word(self.state, slot + 132, self.attacker)
        word(self.state, slot + 8, 0)
        half(self.state, MAP_ALTERNATE, 1)
        for axis in range(3):
            source = (
                self.read(slot + 128, "<I") + 60
                if nearest < 0
                else self.read(MARKERS + nearest * 4, "<I")
            )
            word(self.state, RETURN_POSITION + axis * 4, self.read(source + axis * 4))
        self.restore_position(slot)
        self.restore_position(slot, previous=True)
        positive = self.random() & 1
        half(self.state, slot + 100, 341 if positive else -341)
        word(self.state, slot + 136, 45 if positive else -45)
        self.update(slot)
        self.emit("sound", slot + 40, 52, peek(self.state, slot + 40, 16))
        word(self.state, CAMERA_MODE, 22)
        xyz = struct.unpack("<3i", peek(self.state, slot + 40, 12))
        word(self.state, CURRENT, NODE)
        half(self.state, NODE + 12, self.material)
        self.emit("terrain", *xyz, 1)
        word(self.state, slot + 140, self.height)
        if self.height == -2147483648:
            word(self.state, slot + 140, self.read(slot + 44))
        self.faces(self.read(ACTOR + 96, "<I"), True)
        word(self.state, MODE, 3)
        word(self.state, ROTATION_GLOBAL, self.read(self.read(PLAYER, "<I") + 48, "<I"))
        word(self.state, CURRENT_ACTOR, self.read(PLAYER, "<I"))
        word(self.state, MOTION_GLOBAL, self.read(PLAYER, "<I") + 120)
        self.emit("action", 0, 1)
        return slot + 8

    def voice(self):
        if not self.read(POOL + 132, "<I"):
            return
        clock = self.read(VOICE_TICKS, "<I")
        word(self.state, VOICE_TICKS, clock + 1)
        if clock & 15 == 15 and self.random() & 3 == 0:
            self.emit(
                "voice", self.read(POOL + 132, "<I"), peek(self.state, POOL + 40, 16), 9
            )

    def fade(self, value):
        self.emit("fade", short(value), 0, 1, 4)

    def control(self):
        if self.read(POOL + 8) >= 0:
            owner = self.read(POOL + 128, "<I")
            health = self.read(owner + 10, "<h") >> 1
            if self.read(owner + 8, "<h") < health:
                half(self.state, owner + 8, health)
            self.restore_position(POOL)
            self.voice()
            word(self.state, POOL + 8, self.read(POOL + 8) + 1)
            floor = self.read(POOL + 140)
            if self.read(POOL + 44) < signed(floor - 60):
                word(self.state, POOL + 44, self.read(POOL + 44) + 60)
                self.update(POOL)
            else:
                word(self.state, POOL + 44, floor)
                if abs(self.read(POOL + 100, "<h")) < 796:
                    half(
                        self.state,
                        POOL + 100,
                        self.read(POOL + 100, "<h") + self.read(POOL + 136, "<h"),
                    )
                    self.update(POOL)
            age = self.read(POOL + 8)
            if age >= 109:
                word(self.state, POOL + 8, -1)
                model = self.read(self.read(POOL + 128, "<I") + 96, "<I")
                half(self.state, MAP_ALTERNATE, 0)
                half(self.state, CAMERA_SNAP, 1)
                word(self.state, CAMERA_MODE, 0)
                word(self.state, RETURN_TICKS, 0)
                self.faces(model, False)
                self.fade(255)
            elif age >= 46:
                self.fade((age - 45) * 4)
            elif age == 15:
                position = list(struct.unpack("<4i", peek(self.state, POOL + 40, 16)))
                position[1] = signed(position[1] - 500)
                self.emit(
                    "cloud",
                    struct.pack("<4i", *position),
                    peek(self.state, POOL + 104, 16),
                    2,
                )
        else:
            status = self.read(self.read(STATS_GLOBAL, "<I"), "<B")
            if status in (3, 4) or (
                not self.read(MAP_BUSY, "<h") and self.read(XA, "<h") == -1
            ):
                word(self.state, RETURN_TICKS, self.read(RETURN_TICKS) + 1)
            if self.read(RETURN_TICKS) < 15:
                self.fade(255)
                self.voice()
                self.restore_position(POOL)
            else:
                self.fade(self.read(POOL + 8) * 4 + 255)
                if self.read(POOL + 8) < -63:
                    word(self.state, MODE, 0)
                    self.remove(POOL)
                    word(self.state, VOICE_TICKS, 0)
                word(self.state, POOL + 8, self.read(POOL + 8) - 2)
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))


def prepare(
    machines,
    math,
    *,
    launch=False,
    age=0,
    attacker=ACTOR_B,
    health=5,
    maximum=101,
    flags=0xABCDEF,
    yaw=1234,
    seed=0,
    home=(7000, -8000, 9000),
    origin=(111, -222, 333, -444),
    markers=(),
    clock=15,
    waiting=0,
    faces=3,
    ready=3,
    changes=None,
    **settings,
):
    prior = arrow_inputs((), math, launch=launch, changes=changes, **settings)
    state = prior.state
    state.update(
        owned(
            (),
            (
                (MODE - 8, 20),
                (VOICE_TICKS - 8, 24),
                (RETURN_POSITION, 24),
                (CURRENT_ACTOR, 40),
                (MAP_BUSY - 6, 40),
                (XA - 8, 20),
                (CAMERA_MODE - 8, 32),
                (STATS_GLOBAL - 8, 24),
                (STATS - 8, 32),
                (ALT_ROTATION - 8, 32),
                (HEADER - 8, 64),
                (FACES - 8, 16 * 28 + 16),
                (ALT_MODEL - 8, 128),
                (ALT_HEADER - 8, 64),
                (ALT_FACES - 8, 16 * 28 + 16),
                (MARKER_POINTS - 8, 5 * 16 + 16),
            ),
        )
    )
    spans = sorted((a, a + len(data)) for a, data in state.items())
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        raise ValueError("resurrection fixture owns overlapping regions")
    expected = ExpectedResurrection(state, math, changes)
    expected.height, expected.material = prior.height, prior.material
    expected.attacker = attacker
    word(state, SEED, seed)
    word(state, ACTOR, flags)
    half(state, ACTOR + 8, health)
    half(state, ACTOR + 10, maximum)
    word(state, ACTOR + 44, POSITION)
    word(state, ACTOR + 48, ROTATION)
    patch(state, POSITION, struct.pack("<4i", *origin))
    patch(state, ROTATION, struct.pack("<4h", 0, yaw, 0, -111))
    patch(state, ACTOR + 60, struct.pack("<3i", *home))
    word(state, ACTOR_B + 48, ALT_ROTATION)
    patch(state, ALT_ROTATION, struct.pack("<4h", 23, -3456, 45, 67))
    word(state, PLAYER, ACTOR)
    for model, header, table in (
        (MODEL, HEADER, FACES),
        (ALT_MODEL, ALT_HEADER, ALT_FACES),
    ):
        word(state, model, header)
        half(state, header + 10, faces)
        word(state, header + 12, table)
        for i in range(16):
            half(state, table + 28 * i + 2, 0x9B7F ^ i * 0x101)
    word(state, STATS_GLOBAL, STATS)
    patch(state, STATS, bytes([ready]))
    half(state, MAP_BUSY, 1)
    half(state, XA, 0)
    word(state, MODE, 3)
    word(state, VOICE_TICKS, clock)
    word(state, RETURN_TICKS, waiting)
    patch(state, RETURN_POSITION, struct.pack("<4i", *home, -555))
    for i in range(5):
        marker = markers[i] if i < len(markers) else None
        word(state, MARKERS + i * 4, MARKER_POINTS + i * 16 if marker else 0)
        if marker:
            patch(state, MARKER_POINTS + i * 16, struct.pack("<4i", *marker, -i))
    if not launch:
        half(state, POOL, 20)
        half(state, POOL + 2, 21)
        word(state, POOL + 8, age)
        word(state, POOL + 128, ACTOR)
        word(state, POOL + 132, attacker)
        word(state, POOL + 136, 45)
        word(state, POOL + 140, 1000)
        patch(state, POOL + 96, struct.pack("<4h", 0, yaw, 341, 0))
        patch(state, POOL + 104, struct.pack("<4i", 0, -8, 0, 0))
        patch(state, POOL + 40, struct.pack("<4i", *origin))
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.terrain_replies = ((expected.height, expected.material),)
        machine.mutations = changes or {}
        machine.stub_update = machine.real_motion = machine.capture_removal = False
        machine.indices.clear()
    return expected


def step(machines, expected, entry):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
    if entry == LAUNCH:
        result, args = expected.launch(), (ACTOR, expected.attacker)
    else:
        result, args = expected.control(), (POOL,)
    run(machines, expected.state, entry, args, result, expected.events)


def checks(machines, math):
    launches = controls = 0
    for markers, health, maximum, seed in itertools.product(
        (
            (),
            ((111, 10000, 333), (111, -10000, 333)),
            (None, (2147483647, 0, -2147483648), (-2147483648, 1, 2147483647)),
        ),
        (-32768, 5, 32767),
        (-32768, 101, 32767),
        (0, 1),
    ):
        expected = prepare(
            machines,
            math,
            launch=True,
            markers=markers,
            health=health,
            maximum=maximum,
            seed=seed,
        )
        step(machines, expected, LAUNCH)
        launches += 1
    for age, ready, waiting, attacker in itertools.product(
        (
            -2147483648,
            -65,
            -64,
            -63,
            -3,
            -1,
            0,
            13,
            14,
            44,
            45,
            46,
            107,
            108,
            109,
            2147483647,
        ),
        (0, 3),
        (0, 14, 15),
        (0, ACTOR_B),
    ):
        expected = prepare(
            machines, math, age=age, ready=ready, waiting=waiting, attacker=attacker
        )
        step(machines, expected, CONTROL)
        controls += 1
    for floor, roll, roll_step in itertools.product(
        (-2147483648, -162, -161, 2147483647),
        (-32768, -796, -795, 0, 795, 796, 32767),
        (-32768, 45, 32767),
    ):
        expected = prepare(machines, math)
        word(expected.state, POOL + 140, floor, machines)
        half(expected.state, POOL + 100, roll, machines)
        word(expected.state, POOL + 136, roll_step, machines)
        step(machines, expected, CONTROL)
        controls += 1
    for status, busy, xa, clock in itertools.product(
        (0, 2, 3, 4, 5), (0, 1), (-1, 0), (-2147483648, 2147483647)
    ):
        expected = prepare(machines, math, age=-1, ready=status, waiting=clock)
        half(expected.state, MAP_BUSY, busy, machines)
        half(expected.state, XA, xa, machines)
        step(machines, expected, CONTROL)
        controls += 1
    for source in (POSITION, ACTOR + 60, RETURN_POSITION, POOL + 40):
        expected = prepare(
            machines, math, launch=True, origin=(-2147483648, 2147483647, -1, 123)
        )
        word(expected.state, ACTOR + 44, source, machines)
        step(machines, expected, LAUNCH)
        launches += 1
    for entry, faces in itertools.product((LAUNCH, CONTROL), (-1, 0, 16)):
        expected = prepare(machines, math, launch=entry == LAUNCH, age=108, faces=faces)
        step(machines, expected, entry)
        if entry == LAUNCH:
            launches += 1
        else:
            controls += 1
    for age, clock in itertools.product((0, -1), (0, 14, 15, 0xFFFFFFFE, 0xFFFFFFFF)):
        expected = prepare(machines, math, age=age, clock=clock, seed=7)
        step(machines, expected, CONTROL)
        controls += 1
    for entry, age, event, changes in (
        (LAUNCH, 0, "allocate", [(ACTOR + 8, struct.pack("<2h", -9, 123))]),
        (LAUNCH, 0, "register", [(MARKERS, struct.pack("<I", MARKER_POINTS + 16))]),
        (
            LAUNCH,
            0,
            ("update", 0),
            [(POSITION, struct.pack("<4i", 999, -888, 777, -666))],
        ),
        (
            LAUNCH,
            0,
            "terrain",
            [
                (ACTOR + 96, struct.pack("<I", ALT_MODEL)),
                (PLAYER, struct.pack("<I", ACTOR_B)),
            ],
        ),
        (CONTROL, 14, "voice", [(POOL + 8, struct.pack("<i", 108))]),
        (CONTROL, 14, "update", [(POOL + 8, struct.pack("<i", 108))]),
        (CONTROL, -1, "fade", [(RETURN_POSITION, struct.pack("<3i", 123, -456, 789))]),
        (CONTROL, -65, "remove", [(POOL + 8, struct.pack("<i", 123))]),
        (CONTROL, 14, "cloud", [(POOL + 8, struct.pack("<i", -65))]),
    ):
        expected = prepare(
            machines,
            math,
            launch=entry == LAUNCH,
            age=age,
            waiting=15 if age == -65 else 0,
            seed=7,
            markers=((111, 222, 333), (9999, 8888, 7777)),
            changes={event: changes},
        )
        step(machines, expected, entry)
        if entry == LAUNCH:
            launches += 1
        else:
            controls += 1
    return launches, controls


def lifecycle(machines, math):
    count = 0
    for attacker, delayed in itertools.product((0, ACTOR_B), (False, True)):
        expected = prepare(
            machines,
            math,
            launch=True,
            attacker=attacker,
            clock=0,
            ready=0 if delayed else 3,
        )
        step(machines, expected, LAUNCH)
        count += 1
        smoke = 0
        for tick in range(1, 192):
            if delayed and tick == 130:
                patch(expected.state, STATS, b"\x03", machines)
            step(machines, expected, CONTROL)
            count += 1
            smoke += sum(event[0] == "cloud" for event in expected.events)
            if not expected.read(LIST + 4, "<I"):
                if (
                    tick != (176 if delayed else 156)
                    or expected.read(MODE)
                    or expected.read(VOICE_TICKS, "<I")
                    or expected.read(POOL + 8) != -67
                ):
                    raise ValueError(
                        "resurrection changed complete return/expiry schedule"
                    )
                if expected.events[-1][0] != "draw":
                    raise ValueError("resurrection stopped drawing after removal")
                break
        else:
            raise ValueError("resurrection failed to leave its streaming wait")
        if smoke != 1:
            raise ValueError("resurrection changed one-shot smoke emission")
        step(machines, expected, LAUNCH)
        count += 1
    expected = prepare(machines, math, launch=True)
    for _ in range(33):
        step(machines, expected, LAUNCH)
        count += 1
    return count


def vector(machine, at):
    return dict(zip(("x", "y", "z"), read(machine, at, "<3i"), strict=True))


def item_state(machine):
    return dict(
        owner=0,
        attacker=1 if read(machine, POOL + 132, "<I")[0] else None,
        age=read(machine, POOL + 8, "<i")[0],
        transform=dict(
            rotation=[list(read(machine, POOL + 20 + i * 6, "<3h")) for i in range(3)],
            translation=vector(machine, POOL + 40),
        ),
        rotation=dict(
            zip(("x", "y", "z"), read(machine, POOL + 96, "<3h"), strict=True)
        ),
        roll_step=read(machine, POOL + 136, "<h")[0],
        floor=read(machine, POOL + 140, "<i")[0],
    )


def shared_state(machine):
    return dict(
        position=vector(machine, RETURN_POSITION),
        voice_clock=read(machine, VOICE_TICKS, "<I")[0],
        return_clock=read(machine, RETURN_TICKS, "<i")[0],
    )


def compare(machines, state, map_bytes):
    snapshots = []
    for machine in machines:
        snapshots.append(
            (
                {at: get(machine, at, len(data)) for at, data in state.items()},
                list(machine.events),
            )
        )
        if get(machine, MAP, len(map_bytes)) != map_bytes:
            raise ValueError("resurrection modified terrain")
    if any(value != snapshots[0] for value in snapshots[1:]):
        raise ValueError("resurrection changed guarded state/callbacks")


def replay(machines, math, directory, volume):
    files = volume_files(File(volume))
    map_id, map_bytes, count, updates = None, None, 0, 0
    with (directory / "jp-resurrection-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            attacker = ACTOR_B if row["initial"]["attacker"] is not None else 0
            expected = prepare(
                machines,
                math,
                launch=True,
                attacker=attacker,
                health=row["hp"],
                maximum=row["maxhp"],
                flags=row["flags"],
                yaw=row["yaw"],
                seed=row["seed"],
                home=row["home"],
                origin=(*row["origin"], 0),
                markers=row["markers"],
                clock=row["point"]["voice_clock"],
                waiting=row["point"]["return_clock"],
                faces=1,
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            word(state, TERRAIN_STATE, MAP, machines)
            patch(state, TERRAIN_STATE + 4, bytes(28), machines)
            if map_id != row["map"]:
                map_id = row["map"]
                resource = files[
                    (
                        name_hash(r"o:\cdimage\game\stage\map" + str(map_id)),
                        name_hash("map.mcd"),
                    )
                ]
                if MAP + resource.size >= POOL - 8:
                    raise ValueError("resurrection map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            for machine in machines:
                machine.real_motion = True
                machine.events.clear()
                machine.indices.clear()
                result = machine.checked_call(LAUNCH, ACTOR, attacker) & 0xFFFFFFFF
                actual = (
                    item_state(machine),
                    shared_state(machine),
                    read(machine, SEED, "<I")[0],
                    read(machine, ACTOR + 8, "<h")[0],
                    read(machine, ACTOR, "<I")[0],
                    vector(machine, POSITION),
                    vector(machine, ACTOR + 28),
                )
                wanted = (
                    row["initial"],
                    row["point"],
                    row["seed_after"],
                    row["health"],
                    row["flags_after"],
                    row["position"],
                    row["previous"],
                )
                if result != POOL + 8 or actual != wanted:
                    raise ValueError(
                        f"resurrection record {number} changed launch: {actual} != {wanted}"
                    )
            compare(machines, state, map_bytes)
            for machine in machines:
                put(machine, POOL + 8, struct.pack("<i", row["before"]["age"]))
                put(machine, ACTOR + 8, struct.pack("<h", row["health_before"]))
                if item_state(machine) != row["before"]:
                    raise ValueError(f"resurrection record {number} changed input")
            for tick, recorded in enumerate(row["updates"]):
                for machine in machines:
                    put(machine, STATS, bytes([3 if recorded["ready"] else 0]))
                    put(machine, MAP_BUSY, struct.pack("<h", 1))
                    put(machine, XA, struct.pack("<h", 0))
                    put(machine, MAP_ALTERNATE, struct.pack("<h", 1))
                    put(machine, CAMERA_SNAP, struct.pack("<h", 0))
                    put(machine, FACES + 2, struct.pack("<h", 0x60))
                    machine.events.clear()
                    machine.indices.clear()
                    machine.checked_call(CONTROL, POOL)
                    cues = {"fade": None, "voice": None, "smoke": None}
                    for event in machine.events:
                        if event[0] == "fade":
                            cues["fade"] = max(0, min(255, event[1]))
                        elif event[0] in ("voice", "cloud"):
                            data = event[2] if event[0] == "voice" else event[1]
                            cues["voice" if event[0] == "voice" else "smoke"] = dict(
                                zip(
                                    ("x", "y", "z"),
                                    struct.unpack("<3i", data[:12]),
                                    strict=True,
                                )
                            )
                    actual = dict(
                        ready=recorded["ready"],
                        state=item_state(machine),
                        point=shared_state(machine),
                        alive=("remove", POOL) not in machine.events,
                        **cues,
                        returned=bool(read(machine, CAMERA_SNAP, "<h")[0]),
                        health=read(machine, ACTOR + 8, "<h")[0],
                        position=vector(machine, POSITION),
                        seed=read(machine, SEED, "<I")[0],
                    )
                    if actual != recorded:
                        raise ValueError(
                            f"resurrection record {number}, update {tick} differs: {actual} != {recorded}"
                        )
                compare(machines, state, map_bytes)
                updates += 1
            count += 1
    return count, updates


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
        raise ValueError("run exact GAME.EXE build before resurrection checks")
    code = compile_fixture(ROOT / "src/game.exe/resurrection.c", CODE, gp_externs=GP)
    machines = [
        ResurrectionMachine(original),
        ResurrectionMachine(rebuilt),
        ResurrectionMachine(original, code),
    ]
    math = GrappleMath(original)
    launches, controls = checks(machines, math)
    print(
        f"Resurrection: {launches} launches, {controls} controls and {lifecycle(machines, math)} lifetime/recycling steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        count, updates = replay(machines, math, args.private, args.volume)
        print(
            f"Existing JP resurrection records: all {count} launches and {updates} updates pass terrain, state, cues and guarded state/callbacks",
            flush=True,
        )


if __name__ == "__main__":
    main()
