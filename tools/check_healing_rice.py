#!/usr/bin/env python3
"""Check retained healing-rice placement and its pickup-handler transition.

Reuses the item pool, scalar SDK movement, terrain reply and owned-state fixtures.
World attachment and terrain are supplied; these checks do not establish a
mission caller, collision registration, GPU rendering or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_caltrops import ROTATION
from check_effect_pool import patch, run, word
from check_geometry import COS, ROOT, SIN, signed
from check_graphics import put
from check_item_motion import CURRENT, NODE, MotionMachine
from check_item_pool import (
    ACTOR,
    CURSOR,
    IDENTITY,
    LIST,
    MODEL,
    POOL,
    REMOVE,
    SLOTS,
    WORLD_RESULT,
    ExpectedItem,
    initial,
)
from check_map_models import owned
from check_sprite_spawns import half
from check_water_effects import peek

PLACE, ACTIVATE, CODE = 0x80059304, 0x800594D0, 0x801A0000


class RiceMachine(MotionMachine):
    def __init__(self, image, code=None):
        routes = ((PLACE, CODE), (ACTIVATE, CODE + 460)) if code else ()
        super().__init__(image, routes, ((CODE, code),) if code else ())
        for entry in (PLACE, ACTIVATE):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
        elif self.canonical.get(address, address) not in (PLACE, ACTIVATE):
            super().boundary(cpu, address, size, data)


class ExpectedRice(ExpectedItem):
    def terrain(self, xyz):
        index = self.probes
        self.events.append(("terrain", index, *map(signed, xyz), 1))
        for address, data in self.mutations.get(("terrain", index), ()):
            patch(self.state, address, data)
        height, material = self.replies[min(index, len(self.replies) - 1)]
        self.probes += 1
        word(self.state, CURRENT, NODE)
        half(self.state, NODE + 12, material)
        return height

    def place(self):
        slot = self.allocate()
        half(self.state, slot, 15)
        half(self.state, slot + 2, 19)
        self.register(slot)
        self.emit("world", self.value(ACTOR + 96) + 1060, 0)
        patch(self.state, WORLD_RESULT, struct.pack("<4i", *self.attachment))
        yaw = self.value(self.value(ACTOR + 48) + 2, "<h")
        self.emit("move", slot + 104, 1, 0, yaw)
        velocity = (-self.math.call(SIN, yaw), 0, -self.math.call(COS, yaw))
        patch(self.state, slot + 104, struct.pack("<3i", *velocity))
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        half(self.state, slot + 98, self.value(self.value(ACTOR + 48) + 2, "<h"))
        word(self.state, slot + 128, ACTOR)
        word(self.state, slot + 136, 0)
        xyz = list(struct.unpack("<3i", peek(self.state, slot + 40, 12)))
        for axis in (0, 2):
            speed = self.value(slot + 104 + axis * 4, "<i")
            xyz[axis] = signed(xyz[axis] + (speed >> 2) + (speed >> 4))
        height = self.terrain(xyz)
        if height == -2147483648 or self.value(self.value(CURRENT) + 12, "<H") & 0x200:
            height = self.terrain(struct.unpack("<3i", peek(self.state, slot + 40, 12)))
        else:
            for axis in (0, 2):
                at = slot + 40 + axis * 4
                speed = self.value(slot + 104 + axis * 4, "<i")
                word(self.state, at, self.value(at, "<i") + (speed >> 2) + (speed >> 4))
        word(self.state, slot + 140, height)
        word(self.state, slot + 44, height)
        return slot + 8


def setup(
    machines, math, yaw=1234, replies=((1000, 0),), attachment=None, changes=None
):
    state = initial(())
    state.update(
        owned(
            (),
            (
                (ROTATION - 8, 24),
                (NODE - 8, 32),
            ),
        )
    )
    expected = ExpectedRice(state, math, changes)
    expected.reset()
    expected.events.clear()
    expected.replies, expected.probes = replies, 0
    if attachment is not None:
        expected.attachment = attachment
    word(state, ACTOR + 48, ROTATION)
    half(state, ROTATION + 2, yaw)
    for machine in machines:
        machine.replies, machine.probes = replies, 0
        machine.attachment, machine.mutations = expected.attachment, changes or {}
        for address, data in state.items():
            put(machine, address, bytes(data))
    return expected


def place(machines, expected):
    expected.events.clear()
    result = expected.place()
    run(machines, expected.state, PLACE, (ACTOR,), result, expected.events)
    return result - 8


def checks(machines, math):
    count = 0
    for yaw, first, second, attachment in itertools.product(
        (-32768, -2049, -1, 0, 1, 1024, 1234, 32767),
        ((-2147483648, 0), (-2000, 0), (0, 0x200), (2147483647, 0x100)),
        ((-2147483648, 0x200), (3456, 0x200)),
        ((310, -521, 731, -941), (2147483647, -2147483648, -2147483648, 2147483647)),
    ):
        expected = setup(machines, math, yaw, (first, second), attachment)
        slot = place(machines, expected)
        half(expected.state, slot + 2, 24)
        run(machines, expected.state, ACTIVATE, (slot,))
        count += 1
    for key, changes in (
        ("register", [(ACTOR + 96, struct.pack("<I", MODEL + 88))]),
        ("world", [(ROTATION + 2, struct.pack("<h", -1024))]),
        ("move", [(WORLD_RESULT, struct.pack("<4i", -1000, 2000, -3000, 4000))]),
        ("move", [(ROTATION + 2, struct.pack("<h", 2048))]),
        (
            "move",
            [
                (ACTOR + 48, struct.pack("<I", ROTATION + 8)),
                (ROTATION + 10, struct.pack("<h", -1234)),
            ],
        ),
        (("terrain", 0), [(POOL + 104, struct.pack("<3i", -19, 123, 35))]),
        (
            ("terrain", 0),
            [(POOL + 40, struct.pack("<4i", 2147483647, -200, -2147483648, -789))],
        ),
        (("terrain", 1), [(POOL + 40, struct.pack("<4i", -11, 22, -33, 44))]),
    ):
        for first in ((1000, 0), (1000, 0x200), (-2147483648, 0)):
            expected = setup(
                machines,
                math,
                replies=(first, (-2147483648, 0)),
                changes={key: changes},
            )
            place(machines, expected)
            count += 1
    return count


def lifecycle(machines, math):
    expected = setup(machines, math)
    active = []
    steps = 0
    for _ in range(34):
        if len(active) == 30:
            oldest = active.pop(0)
        else:
            oldest = None
        slot = place(machines, expected)
        if oldest is not None and slot != oldest:
            raise ValueError("healing rice failed to recycle the oldest item")
        active.append(slot)
        half(expected.state, slot + 2, 24)
        run(machines, expected.state, ACTIVATE, (slot,))
        steps += 2
    for slot in reversed(active):
        expected.events.clear()
        expected.remove(slot)
        run(machines, expected.state, REMOVE, (slot,), events=expected.events)
        steps += 1
    if expected.value(LIST + 4) or expected.value(CURSOR) != SLOTS:
        raise ValueError("healing-rice lifecycle leaked an owned slot")
    return steps


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before healing-rice checks")
    code = compile_fixture(ROOT / "src/game.exe/item_healing_rice.c", CODE)
    machines = [
        RiceMachine(original),
        RiceMachine(rebuilt),
        RiceMachine(original, code),
    ]
    math = ThinkingMachine(original)
    print(
        f"Healing rice: {checks(machines, math)} placement/alias cases and "
        f"{lifecycle(machines, math)} carried pool/handler/recycling steps pass "
        "retail/rebuilt/independent C with guarded state and ABI",
        flush=True,
    )


if __name__ == "__main__":
    main()
