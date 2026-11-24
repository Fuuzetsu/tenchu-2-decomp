#!/usr/bin/env python3
"""Check mission unlock placement, collection and persistent inventory changes.

Reuses actual item/collision ownership, contact iteration, notifications and
selection refresh. Terrain, model submission, actor actions, selection and sound
are bounded inputs/observations. This is CPU evidence, not ordinary-play replay.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISIONS, COLLISION_COUNT
from check_actor_thinking import ThinkingMachine
from check_collision_iterator import CURSOR as CONTACT_CURSOR, DISTANCE
from check_effect_pool import patch, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_item_motion import DRAW
from check_item_pool import (
    ACTOR,
    CURSOR,
    IDENTITY,
    LIST,
    POOL,
    POSITION,
    RESET,
    SLOTS,
    execute,
    initial,
)
from check_map_models import owned
from check_map_objects import number
from check_pickup_control import (
    ACTOR_B,
    ACTOR_MOTION,
    CAMERA,
    CURRENT,
    NOTIFICATIONS,
    PLAYER,
    ROTATION,
    SAVE,
    ExpectedPickup,
    PickupMachine,
)
from check_sprite_spawns import half
from check_terrain_probe import MISSING
from check_water_effects import peek

MISSION, PLACE, CONTROL = 0x80051DAC, 0x8005A9EC, 0x8005AB2C
PLACEMENTS, INDICES, MAP = 0x80083F70, 0x80083FD0, 0x8008E9C2
STACK_PAD = 0x5A5A5A5A


class UnlockMachine(PickupMachine):
    def __init__(self, image, routes=(), code=()):
        super().__init__(image, routes, code)
        for entry in (MISSION, PLACE, CONTROL):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        canonical = self.canonical.get(address, address)
        if canonical in (MISSION, CONTROL):
            return
        if canonical not in (PLACE, DRAW):
            return super().boundary(cpu, address, size, data)
        target = cpu.reg_read(mips.UC_MIPS_REG_A0)
        event = (
            ("place", get(self, target, 16), short(cpu.reg_read(mips.UC_MIPS_REG_A1)))
            if canonical == PLACE
            else ("draw", target, struct.unpack("<h", get(self, target, 2))[0])
        )
        self.events.append(event)
        for destination, contents in self.mutations.get(event[0], ()):
            put(self, destination, contents)
        if canonical == DRAW:
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedUnlock(ExpectedPickup):
    def place(self, position, item):
        def source():
            return (
                peek(self.state, position, 16)
                if isinstance(position, int)
                else position
            )

        self.emit("place", source(), short(item))
        slot = self.allocate()
        half(self.state, slot, item)
        half(self.state, slot + 2, 27)
        self.register(slot)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        patch(self.state, slot + 40, source())
        xyz = struct.unpack("<3i", peek(self.state, slot + 40, 12))
        self.emit("terrain", xyz[0], signed(xyz[1] - 2000), xyz[2], 1)
        if self.height != MISSING:
            word(self.state, slot + 44, self.height)
        half(self.state, slot + 102, -1)
        collision = COLLISIONS + self.collision(slot + 16, 1) * 48
        patch(self.state, collision + 28, struct.pack("<3h", 400, 400, 400))
        word(self.state, collision + 36, 0)
        half(self.state, collision + 26, item | 0x1200)
        return slot + 8

    def mission(self, placements=PLACEMENTS, indices=INDICES):
        character = self.read(SAVE + 0x7BC, "<B")
        index = self.read(indices + self.read(MAP, "<h") * 3 + character, "<B")

        def try_place(record, character):
            x, y, z, item = peek(self.state, placements + 4 * record, 4)
            if self.read(SAVE + 24 + character * 30 + item, "<B") == 255:
                self.place(
                    struct.pack(
                        "<4i",
                        *((value - 127) * 1000 + 500 for value in (x, y, z)),
                        STACK_PAD,
                    ),
                    item,
                )

        if index < 127:
            try_place(index, character)
        if self.read(MAP, "<h") == 13 and character == 2:
            try_place(5, 2)

    def query_slot(self, slot, reset=False):
        self.emit("query", 0 if reset else slot + 16, 0 if reset else -1)
        if reset:
            half(self.state, CONTACT_CURSOR, -1)
            return -1
        index = self.read(slot + 102, "<h")
        if index < 0:
            return -1
        body = COLLISIONS + index * 48
        if not self.read(body + 16):
            return -1
        mask = self.read(body + 40, "<Q")
        index = self.read(CONTACT_CURSOR, "<h") + 1
        while index < 64 and not mask >> index & 1:
            index += 1
        half(self.state, CONTACT_CURSOR, index)
        if index >= 64:
            return -1
        for axis in range(3):
            half(
                self.state,
                DISTANCE + 2 * axis,
                self.read(COLLISIONS + index * 48 + 4 + 4 * axis)
                - self.read(body + 4 + 4 * axis),
            )
        return index

    def control(self, slot=POOL):
        item = self.read(slot, "<h")
        half(self.state, slot, 31)
        self.emit("draw", slot, 31)
        half(self.state, slot, item)
        own = COLLISIONS + self.read(slot + 102, "<h") * 48
        if not self.read(own + 16):
            return
        self.query_slot(slot, True)
        while (contact := self.query_slot(slot)) >= 0:
            record = COLLISIONS + contact * 48
            if not self.read(record + 26, "<H") & 0x2000:
                continue
            actor = self.read(record + 36, "<I")
            word(self.state, CURRENT, actor)
            if (
                actor != self.read(PLAYER, "<I")
                or self.read(actor + 5, "<B") >= 6
                or self.read(actor + 120, "<h") == 0x513
            ):
                continue
            word(self.state, ROTATION, self.read(actor + 48, "<I"))
            word(self.state, ACTOR_MOTION, actor + 120)
            if self.read(CAMERA) not in (17, 19) and not self.read(actor) & 0x1000:
                action = self.read(actor + 120, "<H")
                self.emit("action", 0x535 if 0x533 <= action <= 0x535 else 0x800, 1)
            self.emit("sound", slot + 40, 7, peek(self.state, slot + 40, 16))
            character = self.read(SAVE + 0x7BC, "<B")
            item = self.read(slot, "<h")
            patch(self.state, SAVE + 24 + character * 30 + item, b"\0")
            actor = self.read(CURRENT, "<I")
            item = self.read(slot, "<h")
            address = actor + 0x150 + item
            patch(self.state, address, bytes([(self.read(address, "<B") + 1) & 255]))
            self.notify(self.read(slot, "<h"))
            self.refresh(self.read(CURRENT, "<I"))
            self.collision(slot + 16, 0)
            self.remove(slot)


def state_for(machines, math, *, height=1500, changes=None):
    state = initial(())
    state.update(
        owned(
            (),
            (
                (ACTOR_B - 8, 376),
                (SAVE - 8, 0x1F10),
                (CONTACT_CURSOR - 8, 36),
                (CURRENT - 8, 40),
                (PLAYER - 16, 28),
                (CAMERA - 8, 20),
                (NOTIFICATIONS - 8, 32),
                (PLACEMENTS - 8, 768),
            ),
        )
    )
    word(state, CURRENT, ACTOR_B)
    word(state, PLAYER, ACTOR)
    word(state, CAMERA, 0)
    half(state, MAP, 0)
    half(state, CONTACT_CURSOR, 17)
    patch(state, SAVE + 0x7BC, b"\0")
    patch(state, SAVE + 24, bytes([255]) * 90)
    patch(state, NOTIFICATIONS, struct.pack("<8h", 3, 50, 4, 40, 5, 30, 6, 20))
    for index, actor in enumerate((ACTOR, ACTOR_B)):
        word(state, actor, 0)
        patch(state, actor + 4, b"\1\0")
        word(state, actor + 48, 0x80155008 + index * 16)
        half(state, actor + 120, 0x533)
        patch(state, actor + 26, b"\1")
        patch(state, actor + 0x150, bytes([4]) * 21)
    expected = ExpectedUnlock(state, math, changes)
    expected.height = height
    expected.reset()
    expected.events.clear()
    return expected


def load(machines, expected):
    for machine in machines:
        machine.height, machine.mutations = expected.height, expected.mutations
        for address, data in expected.state.items():
            put(machine, address, bytes(data))
        put(machine, 0x801FEC00, bytes([0x5A]) * 1024)


def construction_cases(machines, math):
    count = 0
    for item, height, index in itertools.product(
        (-32768, -1, 0, 20, 255, 32767, 0x10006),
        (MISSING, -2000, 0, 2147483647),
        (-1, 0, 31, 63),
    ):
        expected = state_for(machines, math, height=height)
        half(expected.state, COLLISION_COUNT, index)
        patch(
            expected.state,
            POSITION,
            struct.pack("<4i", 2147483647, -2147483648, -333, 777),
        )
        load(machines, expected)
        result = expected.place(POSITION, item)
        execute(machines, expected, PLACE, (POSITION, item), result)
        count += 1
    for source, changes in (
        (POOL + 40, {}),
        (IDENTITY + 16, {}),
        (POSITION, {"allocate": [(POSITION, struct.pack("<4i", 1, 2, 3, 4))]}),
        (POSITION, {"register": [(POSITION, struct.pack("<4i", 11, 22, 33, 44))]}),
        (POSITION, {"terrain": [(POOL + 40, struct.pack("<4i", 10, 20, 30, 40))]}),
        (POSITION, {"collision": [(COLLISION_COUNT, struct.pack("<h", 5))]}),
    ):
        expected = state_for(machines, math, changes=changes)
        load(machines, expected)
        result = expected.place(source, 6)
        execute(machines, expected, PLACE, (source, 6), result)
        count += 1
    return count


def mission_case(
    machines,
    math,
    *,
    map_id=0,
    character=0,
    index=0,
    stock=255,
    extra_stock=255,
    coords=(0, 127, 255),
    item=3,
    changes=None,
):
    expected = state_for(machines, math, changes=changes)
    state = expected.state
    half(state, MAP, map_id)
    patch(state, SAVE + 0x7BC, bytes([character]))
    if index < 127:
        patch(state, PLACEMENTS + index * 4, bytes((*coords, item)))
    if index != 5:
        patch(state, PLACEMENTS + 20, bytes((129, 126, 124, 6)))
    patch(state, INDICES + map_id * 3 + character, bytes([index]))
    if index < 127:
        actual_item = number(state, PLACEMENTS + index * 4 + 3, "<B")
        patch(state, SAVE + 24 + character * 30 + actual_item, bytes([stock]))
    actual_extra = number(state, PLACEMENTS + 23, "<B")
    patch(state, SAVE + 24 + 60 + actual_extra, bytes([extra_stock]))
    load(machines, expected)
    expected.mission()
    execute(machines, expected, MISSION)
    return expected


def mission_cases(machines, math):
    cases = [
        dict(map_id=m, character=c, stock=s)
        for m, c, s in itertools.product(range(24), range(3), (0, 255))
    ]
    cases += [
        dict(map_id=13, character=c, index=i, stock=s, extra_stock=e)
        for c, i, s, e in itertools.product(
            (0, 2, 255), (5, 23, 126, 127, 255), (254, 255), (0, 255)
        )
    ]
    cases += [
        dict(map_id=m, character=c, item=i, coords=xyz)
        for m, c, i, xyz in itertools.product(
            (-1, 24), (1, 2), (0, 20, 255), ((127, 127, 127), (255, 0, 128))
        )
    ]
    cases += [
        dict(map_id=13, character=2, changes={"place": changes})
        for changes in (
            [(SAVE + 0x7BC, b"\0")],
            [(MAP, struct.pack("<h", 14))],
            [(SAVE + 24 + 60 + 6, b"\0")],
            [(PLACEMENTS + 20, bytes((0, 255, 127, 20)))],
        )
    ]
    cases.append(
        dict(map_id=12, character=2, changes={"place": [(MAP, struct.pack("<h", 13))]})
    )
    for settings in cases:
        try:
            mission_case(machines, math, **settings)
        except Exception as error:
            raise ValueError(f"mission unlock case failed: {settings}") from error
    return len(cases)


def control_case(
    machines,
    math,
    *,
    contacts=(0x2000,),
    count=None,
    slot=60,
    player=ACTOR,
    state=0,
    kind=1,
    flags=0,
    action=0x533,
    camera=0,
    amount=4,
    stock=255,
    character=0,
    item=1,
    changes=None,
):
    expected = state_for(machines, math, changes=changes)
    memory = expected.state
    word(memory, CURSOR, SLOTS + 4)
    word(memory, LIST + 4, POOL)
    word(memory, POOL + 4, 0)
    half(memory, POOL, item)
    half(memory, POOL + 2, 27)
    half(memory, POOL + 102, slot)
    patch(memory, POOL + 40, struct.pack("<4i", 111, -222, 333, -444))
    word(memory, PLAYER, player)
    word(memory, CAMERA, camera)
    patch(memory, SAVE + 0x7BC, bytes([character]))
    patch(memory, SAVE + 24 + character * 30 + item, bytes([stock]))
    for actor in (ACTOR, ACTOR_B):
        word(memory, actor, flags)
        patch(memory, actor + 4, bytes([kind, state]))
        half(memory, actor + 120, action)
        patch(memory, actor + 0x150 + item, bytes([amount]))
    for i, contact in enumerate(contacts):
        record = COLLISIONS + i * 48
        patch(
            memory,
            record + 4,
            struct.pack("<4i", 1001 + i * 37, 2003 - i * 19, -3007, 0),
        )
        half(memory, record + 26, contact)
        word(memory, record + 36, ACTOR if i % 2 == 0 else ACTOR_B)
    record = COLLISIONS + slot * 48
    patch(
        memory,
        record + 4,
        struct.pack("<4i", 500, -600, 700, len(contacts) if count is None else count),
    )
    half(memory, record + 26, 0x5201)
    patch(memory, record + 40, struct.pack("<Q", (1 << len(contacts)) - 1))
    load(machines, expected)
    expected.control()
    execute(machines, expected, CONTROL, (POOL,))


def control_cases(machines, math):
    cases = [
        dict(contacts=c, count=n, player=p)
        for c, n, p in itertools.product(
            ((), (0,), (0x100,), (0x2000,), (0xA000,), (0x2000, 0x2000), (0, 0x2000)),
            (None, 0, -1),
            (ACTOR, ACTOR_B),
        )
    ]
    cases += [
        dict(state=s, kind=k, flags=f)
        for s, k, f in itertools.product(
            (0, 5, 6, 255), (0, 0x1A, 0x70, 0xE5), (0, 0xF00, 0x1000)
        )
    ]
    cases += [
        dict(action=a, camera=c)
        for a, c in itertools.product(
            (-32768, -1, 0x512, 0x513, 0x532, 0x533, 0x534, 0x535, 0x536), (0, 17, 19)
        )
    ]
    cases += [
        dict(character=c, amount=a, stock=s, item=i)
        for c, a, s, i in itertools.product(
            (0, 2, 255), (0, 254, 255), (0, 254, 255), (-1, 0, 20, 21)
        )
    ]
    cases += [
        dict(changes={event: changes})
        for event, changes in (
            ("draw", [(POOL, struct.pack("<h", 20))]),
            ("draw", [(POOL + 102, struct.pack("<h", -1))]),
            ("action", [(CURRENT, struct.pack("<I", ACTOR_B))]),
            (
                "sound",
                [
                    (CURRENT, struct.pack("<I", ACTOR_B)),
                    (POOL, struct.pack("<h", 6)),
                    (SAVE + 0x7BC, b"\2"),
                ],
            ),
            (
                "notify",
                [(CURRENT, struct.pack("<I", ACTOR_B)), (POOL, struct.pack("<h", 6))],
            ),
            ("refresh", [(CURRENT, struct.pack("<I", ACTOR_B))]),
            ("select", [(ACTOR + 0x151, b"\0")]),
            ("remove", [(COLLISIONS + 60 * 48 + 40, struct.pack("<Q", 3))]),
        )
    ]
    for settings in cases:
        try:
            control_case(machines, math, **settings)
        except Exception as error:
            raise ValueError(f"unlock collection case failed: {settings}") from error
    return len(cases)


def lifecycle(machines, math):
    count = 0
    for index in (0, 5, 127):
        expected = mission_case(machines, math, map_id=13, character=2, index=index)
        state = expected.state
        record = COLLISIONS + 63 * 48
        patch(state, record + 4, struct.pack("<4i", 111, -222, 333, 0), machines)
        half(state, record + 26, 0x2000, machines)
        word(state, record + 36, ACTOR, machines)
        while slot := expected.read(LIST + 4, "<I"):
            collision = COLLISIONS + expected.read(slot + 102, "<h") * 48
            word(state, collision + 16, 1, machines)
            patch(state, collision + 40, struct.pack("<Q", 1 << 63), machines)
            expected.control(slot)
            execute(machines, expected, CONTROL, (slot,))
            count += 1
        load(machines, expected)
        expected.mission()
        execute(machines, expected, MISSION)
        if expected.read(LIST + 4, "<I"):
            raise ValueError("collected mission unlock respawned")
        expected.reset()
        execute(machines, expected, RESET)
        count += 2
    expected = state_for(machines, math)
    load(machines, expected)
    for i in range(33):
        result = expected.place(POSITION, i % 21)
        execute(machines, expected, PLACE, (POSITION, i % 21), result)
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before unlock checks")
    code = compile_fixture(ROOT / "src/game.exe/item_unlock.c", 0x801A0000)
    mission = compile_fixture(ROOT / "src/game.exe/item_mission_unlock.c", 0x801B0000)
    machines = [
        UnlockMachine(original),
        UnlockMachine(rebuilt),
        UnlockMachine(
            original,
            ((PLACE, 0x801A0000), (CONTROL, 0x801A0140), (MISSION, 0x801B0000)),
            ((0x801A0000, code), (0x801B0000, mission)),
        ),
    ]
    math = ThinkingMachine(original)
    for name, check in (
        ("construction", construction_cases),
        ("mission placement", mission_cases),
        ("collection", control_cases),
        ("lifecycle steps", lifecycle),
    ):
        print(
            f"Unlock {name}: {check(machines, math)} cases pass retail/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
