#!/usr/bin/env python3
"""Check smoke-bomb terrain placement, bouncing, emissions and collision lifetime.

Reuses existing explosive ownership/SDK/record replay. Owned terrain and motion
are supplied; private records use real MCD terrain/motion. World attachments,
smoke/drawing/audio remain explicit boundaries, not ordinary-play evidence.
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
from check_actor_setup import COLLISIONS
from check_caltrops import VIEW, ROTATION
from check_effect_pool import patch, word
from check_explosives import (
    CODE,
    SMOKE_LAUNCH as LAUNCH,
    SMOKE_CONTROL as CONTROL,
    ExpectedGrenade,
    ExplosiveMachine,
    prepare as explosive_state,
    replay,
    step as explosive_step,
)
from check_geometry import COS, ROOT, SIN, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_motion import CURRENT, NODE
from check_item_pool import ACTOR, IDENTITY, POOL, TERRAIN, WORLD_RESULT
from check_sprite_spawns import half
from check_water_effects import peek

SMOKE = 0x8003DDEC


class SmokeMachine(ExplosiveMachine):
    def __init__(self, image, codes=()):
        super().__init__(image, codes)
        self.terrain_replies = ((1000, 0),)
        for entry in (LAUNCH, CONTROL, SMOKE):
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
        if entry == TERRAIN and not self.real_motion:
            index = min(self.indices["terrain"], len(self.terrain_replies) - 1)
            self.height, self.material = self.terrain_replies[index]
        if entry != SMOKE:
            return super().boundary(cpu, address, size, data)
        position, kind = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        event = ("smoke", get(self, position, 16), signed(kind))
        index = self.indices["smoke"]
        self.events.append(event)
        self.indices["smoke"] += 1
        for target, contents in self.mutations.get(
            ("smoke", index), self.mutations.get("smoke", ())
        ):
            put(self, target, contents)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedSmoke(ExpectedGrenade):
    def ground(self, xyz):
        height, material = self.terrain_replies[
            min(self.indices["terrain"], len(self.terrain_replies) - 1)
        ]
        word(self.state, CURRENT, NODE)
        half(self.state, NODE + 12, material)
        self.emit("terrain", *xyz, 1)
        return height

    def launch(self):
        slot = self.allocate()
        half(self.state, slot, 10)
        half(self.state, slot + 2, 9)
        self.register(slot)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        half(self.state, slot + 98, self.read(self.read(ACTOR + 48, "<I") + 2, "<h"))
        word(self.state, slot + 128, ACTOR)
        flags = 0x100A
        action = self.read(ACTOR + 120, "<H")
        special = action in (0x310, 0x311)
        if special:
            x, z = (
                signed(self.read(VIEW + i * 4 + 12) - self.read(VIEW + i * 4))
                for i in (0, 2)
            )
        index = self.indices["world"]
        part = (5 if action == 0x310 else 11) if special else 1
        self.emit("world", self.read(ACTOR + 96, "<I") + 92 + part * 88, 0)
        patch(
            self.state,
            WORLD_RESULT,
            struct.pack(
                "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
            ),
        )
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        if special:
            sign = -1 if action == 0x310 else 1
            x = signed(x + sign * (z >> 2))
            z = signed(z - sign * (x >> 2))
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
            word(self.state, slot + 136, 150)
            word(self.state, slot + 8, 0)
            if (
                self.ground(struct.unpack("<3i", peek(self.state, slot + 40, 12)))
                == -2147483648
            ):
                patch(
                    self.state,
                    slot + 40,
                    peek(self.state, self.read(ACTOR + 44, "<I"), 16),
                )
        else:
            yaw = self.read(self.read(ACTOR + 48, "<I") + 2, "<h")
            self.emit("move", slot + 104, 1, 0, yaw)
            self.emit("sin", yaw)
            x = -self.math.call(SIN, yaw)
            self.emit("cos", yaw)
            z = -self.math.call(COS, yaw)
            patch(self.state, slot + 104, struct.pack("<3i", x, 0, z))
            word(self.state, slot + 136, 0)
            xyz = list(struct.unpack("<3i", peek(self.state, slot + 40, 12)))
            for axis in (0, 2):
                xyz[axis] = signed(
                    xyz[axis] + (signed(self.read(slot + 104 + axis * 4) * 3) >> 3)
                )
            height = self.ground(xyz)
            if height == -2147483648:
                height = self.ground(
                    struct.unpack("<3i", peek(self.state, slot + 40, 12))
                )
            else:
                for axis in (0, 2):
                    at = slot + 40 + axis * 4
                    word(
                        self.state,
                        at,
                        self.read(at)
                        + (signed(self.read(slot + 104 + axis * 4) * 3) >> 3),
                    )
            word(self.state, slot + 140, height)
            word(self.state, slot + 44, height)
            if self.read(self.read(CURRENT, "<I") + 12, "<H") & 0xF00 in (0x200, 0x300):
                word(self.state, slot + 12, self.read(slot + 12) | 1)
            else:
                flags = 0x500A
            word(self.state, slot + 8, 1)
        speed = self.read(slot + 136)
        for axis in range(3):
            at = slot + 104 + axis * 4
            word(self.state, at, signed(self.read(at) * speed) >> 12)
        word(self.state, slot + 116, 16)
        half(self.state, slot + 102, -1)
        collision = COLLISIONS + self.collision(slot + 16, 1) * 48
        patch(self.state, collision + 28, struct.pack("<3h", 40, 20, 40))
        word(self.state, collision + 36, ACTOR)
        half(self.state, COLLISIONS + self.read(slot + 102, "<h") * 48 + 26, flags)
        return slot + 8

    def control(self, result):
        if self.read(POOL + 8) == 0:
            self.emit("motion", peek(self.state, POOL + 8, 140))
            if result < 0:
                self.collision(POOL + 16, 0)
                self.remove(POOL)
                return
            if result:
                speed, wet = self.read(POOL + 136), self.read(POOL + 12) & 1
                if speed and not wet:
                    word(self.state, POOL + 136, speed >> 1)
                    word(self.state, POOL + 116, 16)
                    for axis in range(3):
                        at = POOL + 104 + 4 * axis
                        word(
                            self.state,
                            at,
                            (self.read(at) >> 1) * (-1 if axis == 1 else 1),
                        )
                else:
                    if not speed and not wet:
                        half(
                            self.state,
                            COLLISIONS + self.read(POOL + 102, "<h") * 48 + 26,
                            0x500A,
                        )
                    word(self.state, POOL + 8, 1)
            word(self.state, POOL + 16, 0)
            self.emit("draw", peek(self.state, POOL, 148))
            return
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))
        ticks = signed(self.read(POOL + 8) + 1)
        word(self.state, POOL + 8, ticks)
        if ticks > 80:
            self.collision(POOL + 16, 0)
            self.remove(POOL)
            return
        if self.read(POOL + 12) & 1:
            return
        kind = (
            2
            if ticks & 31 == 8 and ticks < 50
            else 1
            if ticks & 63 == 16 and ticks < 20
            else 0
        )
        if kind:
            position = list(struct.unpack("<4i", peek(self.state, POOL + 40, 16)))
            position[1] = signed(position[1] - (600 if kind == 2 else 1500))
            self.emit("smoke", struct.pack("<4i", *position), kind)
        if self.read(POOL + 8) <= 64:
            if self.read(POOL + 8) > 32:
                for axis in range(3):
                    own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                    half(
                        self.state,
                        own + 28 + axis * 2,
                        4000 if axis == 1 else (self.read(POOL + 8, "<H") * 64 - 800),
                    )
            elif self.read(POOL + 8) == 6:
                self.sound(52)


def prepare(machines, math, *, launch=False, terrain=((1000, 0),), **settings):
    prior = explosive_state((), math, launch=launch, **settings)
    state = prior.state
    expected = ExpectedSmoke(state, math, settings.get("changes"))
    expected.height, expected.material = prior.height, prior.material
    expected.terrain_replies = terrain
    if not launch:
        half(state, POOL, 10)
        half(state, POOL + 2, 9)
        half(state, COLLISIONS + 48 + 26, 0x100A)
        patch(state, COLLISIONS + 48 + 28, struct.pack("<3h", 40, 20, 40))
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.terrain_replies = terrain
        machine.attachments, machine.mutations = (
            expected.attachments,
            settings.get("changes") or {},
        )
        machine.real_motion = False
    return expected


def step(machines, expected, entry, result=0):
    return explosive_step(
        machines, expected, entry, result, launch_entry=LAUNCH, launch_args=(ACTOR,)
    )


def checks(machines, math):
    count, trapped = [0, 0], 0
    for action, terrain, view, yaw in itertools.product(
        (0x603, 0x310, 0x311),
        (
            ((1000, 0),),
            ((1000, 0x200),),
            ((1000, 0x300),),
            ((1000, 0x400),),
            ((-2147483648, 0), (2000, 0)),
            ((-2147483648, 0), (-2147483648, 0x200)),
        ),
        ((2000, -3000), (0, 0), (-32768, -32768)),
        (-32768, 1234, 32767),
    ):
        expected = prepare(
            machines,
            math,
            launch=True,
            action=action,
            terrain=terrain,
            view=view,
            yaw=yaw,
        )
        trapped += step(machines, expected, LAUNCH)
        count[0] += 1
    for action, view in ((0x310, (-38912, -24576)), (0x311, (-22528, -40960))):
        expected = prepare(machines, math, launch=True, action=action, view=view)
        trapped += step(machines, expected, LAUNCH)
        count[0] += 1
    for ticks, result, speed, wet in itertools.product(
        (
            -2147483648,
            -1,
            0,
            1,
            5,
            6,
            7,
            8,
            15,
            16,
            31,
            32,
            39,
            40,
            49,
            50,
            63,
            64,
            79,
            80,
            2147483647,
        ),
        (-1, 0, 1),
        (0, 1, -1, 300),
        (False, True),
    ):
        expected = prepare(machines, math, ticks=ticks, speed=speed, wet=wet)
        step(machines, expected, CONTROL, result)
        count[1] += 1
    for entry, key, changes in (
        (LAUNCH, "world", [(ROTATION + 2, struct.pack("<h", -1234))]),
        (
            LAUNCH,
            "move",
            [(WORLD_RESULT, struct.pack("<4i", 1000, -2000, 3000, -4000))],
        ),
        (
            LAUNCH,
            "terrain",
            [(POOL + 104, struct.pack("<3i", 2147483647, -1, -2147483648))],
        ),
        (
            CONTROL,
            "motion",
            [(POOL + 136, bytes(4)), (POOL + 12, struct.pack("<I", 1))],
        ),
        (CONTROL, "draw", [(POOL + 8, struct.pack("<i", 39))]),
        (
            CONTROL,
            "smoke",
            [(POOL + 8, struct.pack("<i", 63)), (POOL + 102, struct.pack("<h", 3))],
        ),
    ):
        expected = prepare(
            machines,
            math,
            launch=entry == LAUNCH,
            ticks=0 if key == "motion" else 7,
            changes={key: changes},
        )
        trapped += step(machines, expected, entry, 1)
        count[int(entry == CONTROL)] += 1
    return count, trapped


def lifecycle(machines, math):
    count = 0
    for wet in (False, True):
        expected = prepare(
            machines, math, launch=True, terrain=((1000, 0x200 if wet else 0),)
        )
        step(machines, expected, LAUNCH)
        for _ in range(80):
            step(machines, expected, CONTROL)
        count += 81
    expected = prepare(machines, math, launch=True, action=0x310)
    step(machines, expected, LAUNCH)
    count += 1
    while expected.read(POOL + 8) == 0:
        step(machines, expected, CONTROL, 1)
        count += 1
    for _ in range(80):
        step(machines, expected, CONTROL)
        count += 1
    return count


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
        raise ValueError("run exact GAME.EXE build before smoke-bomb checks")
    codes = (
        (
            LAUNCH,
            CODE,
            compile_fixture(ROOT / "src/game.exe/smoke_bomb_launch.c", CODE),
        ),
        (
            CONTROL,
            CODE + 0x1000,
            compile_fixture(
                ROOT / "nonmatching/game.exe/smoke_bomb_control.c", CODE + 0x1000
            ),
        ),
    )
    machines = [
        SmokeMachine(original),
        SmokeMachine(rebuilt),
        SmokeMachine(original, codes),
    ]
    math = GrappleMath(original)
    (launches, controls), trapped = checks(machines, math)
    print(
        f"Smoke bombs: {launches} launch cases ({trapped} SDK traps), {controls} control cases and {lifecycle(machines, math)} lifecycle steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP smoke records: {dict(replay(machines, math, args.private, args.volume, ('Smoke',)))} pass launch/update, RNG and complete owned state",
            flush=True,
        )


if __name__ == "__main__":
    main()
