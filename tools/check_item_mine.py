#!/usr/bin/env python3
"""Check mine placement/refunds, triggering and blast collision lifetime.

Uses actual item ownership, collision iteration, alert publication and scalar
SDK trigonometry. World/terrain replies, drawing, sound and explosion are explicit
boundaries. Complete guarded state is compared, without claiming ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISIONS, COLLISION_COUNT
from check_blade_control import ExpectedFlight, FlightMachine, prepare as flight_state
from check_caltrops import ROTATION
from check_effect_pool import patch, run, word
from check_geometry import ROOT, SIN, COS, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_motion import CURRENT, NODE
from check_item_pool import ACTOR, IDENTITY, POOL, WORLD_RESULT, TERRAIN
from check_map_models import owned
from check_map_object_contacts import (
    ALERT_DURATIONS,
    ALERT_TIMER,
    DIFFICULTY,
    EXPLOSION,
    NOTICE,
)
from check_pickup_control import ACTOR_B
from check_sprite_spawns import half
from check_water_effects import peek

PLACE, CONTROL, CODE = 0x800560B0, 0x800562B0, 0x801A0000


class MineMachine(FlightMachine):
    def __init__(self, image, code=None):
        codes = (
            ((PLACE, CODE, code), (CONTROL, CODE + 512, b""))
            if code is not None
            else ()
        )
        super().__init__(image, codes)
        self.height, self.material = 1000, 0
        for entry in (PLACE, CONTROL, EXPLOSION):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (PLACE, CONTROL):
            return
        if entry not in (TERRAIN, EXPLOSION):
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if entry == TERRAIN:
            event = ("terrain", *map(signed, args))
            put(self, CURRENT, struct.pack("<I", NODE))
            put(self, NODE + 12, struct.pack("<H", self.material & 65535))
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.height & 0xFFFFFFFF)
        else:
            event = ("explosion", get(self, args[0], 16), signed(args[1]))
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedMine(ExpectedFlight):
    def terrain(self, slot, offset):
        xyz = list(struct.unpack("<3i", peek(self.state, slot + 40, 12)))
        xyz[1] = signed(xyz[1] + offset)
        word(self.state, CURRENT, NODE)
        half(self.state, NODE + 12, self.material)
        self.emit("terrain", *xyz, 2)
        return self.height

    def wet(self):
        return self.read(self.read(CURRENT, "<I") + 12, "<H") & 0x200

    def place(self):
        slot = self.allocate()
        half(self.state, slot, 7)
        half(self.state, slot + 2, 4)
        self.register(slot)
        index = self.indices["world"]
        self.emit("world", self.read(ACTOR + 96, "<I") + 1060, 0)
        patch(
            self.state,
            WORLD_RESULT,
            struct.pack(
                "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
            ),
        )
        yaw = self.read(self.read(ACTOR + 48, "<I") + 2, "<h")
        self.emit("move", slot + 104, 1, 0, yaw)
        self.emit("sin", yaw)
        x = -self.math.call(SIN, yaw)
        self.emit("cos", yaw)
        z = -self.math.call(COS, yaw)
        patch(self.state, slot + 104, struct.pack("<3i", x, 0, z))
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        half(self.state, slot + 98, self.read(self.read(ACTOR + 48, "<I") + 2, "<h"))
        word(self.state, slot + 128, ACTOR)
        word(self.state, slot + 136, 0)
        word(self.state, slot + 116, 16)
        for axis in (0, 2):
            at = slot + 40 + 4 * axis
            word(
                self.state, at, self.read(at) + (self.read(slot + 104 + axis * 4) >> 3)
            )
        height = self.terrain(slot, -1000)
        if height == -2147483648 or self.wet():
            patch(
                self.state,
                ACTOR + 0x157,
                bytes([(self.read(ACTOR + 0x157, "<B") + 1) & 255]),
            )
            self.emit("sound", slot + 40, 6, peek(self.state, slot + 40, 16))
            self.remove(slot)
            return 0
        word(self.state, slot + 140, height)
        word(self.state, slot + 44, height)
        half(self.state, slot + 102, -1)
        index = self.collision(slot + 16, 1)
        patch(
            self.state, COLLISIONS + 48 * index + 28, struct.pack("<3h", 400, 400, 400)
        )
        word(self.state, COLLISIONS + 48 * index + 36, 0)
        half(self.state, COLLISIONS + 48 * index + 26, 0x5007)
        return slot + 8

    def control_mine(self):
        height = self.terrain(POOL, -300)
        if height != -2147483648:
            word(self.state, POOL + 140, height)
            word(self.state, POOL + 44, height)
            if self.wet():
                self.collision(POOL + 16, 0)
                self.remove(POOL)
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))
        if self.read(POOL + 8):
            for axis in range(3):
                own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                half(self.state, own + 28 + axis * 2, self.read(POOL + 8) * 1000)
            word(self.state, POOL + 8, self.read(POOL + 8) + 1)
            if self.read(POOL + 8) > 4:
                self.collision(POOL + 16, 0)
                self.remove(POOL)
        else:
            own = COLLISIONS + self.read(POOL + 102, "<h") * 48
            if self.read(own + 16):
                self.query(True)
                while (index := self.query()) >= 0:
                    flags = self.read(COLLISIONS + index * 48 + 26, "<H")
                    if flags & 0x2000 or (flags & 0x4000 and flags & 0x140):
                        self.emit("explosion", peek(self.state, POOL + 40, 16), 0)
                        self.emit(
                            "alert", 3, POOL + 40, peek(self.state, POOL + 40, 16)
                        )
                        half(
                            self.state,
                            ALERT_TIMER,
                            self.read(
                                ALERT_DURATIONS + (self.read(DIFFICULTY, "<h") - 1) * 2,
                                "<h",
                            ),
                        )
                        patch(self.state, NOTICE, peek(self.state, POOL + 40, 12))
                        word(self.state, NOTICE + 12, 1)
                        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                        half(self.state, own + 26, self.read(own + 26, "<H") | 0x100)
                        word(self.state, POOL + 8, 1)
                        break


def prepare(
    machines,
    math,
    *,
    place=False,
    height=1000,
    material=0,
    ticks=0,
    yaw=1234,
    amount=4,
    changes=None,
    contacts=(),
    position=(111, -222, 333),
):
    prior = flight_state((), math, contacts=contacts, position=position)
    state = prior.state
    state.update(owned((), ((NODE - 8, 32), (ROTATION - 8, 24))))
    expected = ExpectedMine(state, math, changes)
    expected.height, expected.material = height, material
    if place:
        expected.reset()
        half(state, COLLISION_COUNT, 0)
    else:
        half(state, POOL, 7)
        half(state, POOL + 2, 4)
        word(state, POOL + 8, ticks)
        half(state, COLLISIONS + 48 + 26, 0x5007)
    expected.events.clear()
    expected.indices.clear()
    word(state, ACTOR + 48, ROTATION)
    half(state, ROTATION + 2, yaw)
    patch(state, ACTOR + 0x157, bytes([amount]))
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = height, material
        machine.attachments, machine.mutations = expected.attachments, changes or {}
        machine.indices.clear()
    return expected


def step(machines, expected, entry):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
        machine.height, machine.material = expected.height, expected.material
    if entry == PLACE:
        result, args = expected.place(), (ACTOR,)
    else:
        expected.control_mine()
        result, args = None, (POOL,)
    run(machines, expected.state, entry, args, result, expected.events)


def checks(machines, math):
    count = [0, 0]
    for height, material, yaw, amount in itertools.product(
        (-2147483648, -10000, 0, 2147483647),
        (0, 0x100, 0x200, 0x300),
        (-32768, 0, 1234, 32767),
        (0, 255),
    ):
        expected = prepare(
            machines,
            math,
            place=True,
            height=height,
            material=material,
            yaw=yaw,
            amount=amount,
        )
        step(machines, expected, PLACE)
        count[0] += 1
    for ticks, height, material in itertools.product(
        (-2147483648, -1, 0, 1, 2, 4, 5, 33, 2147483647),
        (-2147483648, -2000, 4000),
        (0, 0x200),
    ):
        expected = prepare(
            machines, math, ticks=ticks, height=height, material=material
        )
        step(machines, expected, CONTROL)
        count[1] += 1
    for flags in (
        0,
        0x40,
        0x100,
        0x140,
        0x200,
        0x1000,
        0x2000,
        0x4000,
        0x4040,
        0x4100,
        0x4140,
        0x5007,
        0x5044,
        0xFFFF,
    ):
        expected = prepare(machines, math, contacts=((0, flags, ACTOR_B),))
        step(machines, expected, CONTROL)
        count[1] += 1
    for entry, key, changes in (
        (PLACE, "move", [(WORLD_RESULT, struct.pack("<4i", 700, -800, 900, -1000))]),
        (PLACE, ("cos", 0), [(ROTATION + 2, struct.pack("<h", -1234))]),
        (PLACE, "terrain", [(ACTOR + 0x157, bytes([255]))]),
        (
            CONTROL,
            "explosion",
            [(POOL + 102, struct.pack("<h", 3)), (POOL + 8, struct.pack("<i", 77))],
        ),
        (CONTROL, "draw", [(POOL + 8, struct.pack("<i", 4))]),
    ):
        expected = prepare(
            machines,
            math,
            place=entry == PLACE,
            changes={key: changes},
            material=0x200 if entry == PLACE and key == "terrain" else 0,
            contacts=((0, 0x2000, ACTOR_B),),
        )
        step(machines, expected, entry)
        count[int(entry == CONTROL)] += 1
    return count


def lifecycle(machines, math):
    expected = prepare(machines, math, place=True)
    step(machines, expected, PLACE)
    own = COLLISIONS + expected.read(POOL + 102, "<h") * 48
    word(expected.state, own + 16, 1, machines)
    patch(expected.state, own + 40, struct.pack("<Q", 1 << 2), machines)
    half(expected.state, COLLISIONS + 2 * 48 + 26, 0x2000, machines)
    for _ in range(5):
        step(machines, expected, CONTROL)
    expected = prepare(machines, math, place=True, material=0x200, amount=255)
    step(machines, expected, PLACE)
    expected.material = 0
    step(machines, expected, PLACE)
    return 8


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before mine checks")
    code = compile_fixture(ROOT / "src/game.exe/item_mine.c", CODE)
    machines = [
        MineMachine(original),
        MineMachine(rebuilt),
        MineMachine(original, code),
    ]
    math = GrappleMath(original)
    placements, controls = checks(machines, math)
    print(
        f"Mines: {placements} placement cases, {controls} control cases and {lifecycle(machines, math)} lifecycle steps pass retail/rebuilt/independent C",
        flush=True,
    )


if __name__ == "__main__":
    main()
