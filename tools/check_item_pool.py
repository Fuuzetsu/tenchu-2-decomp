#!/usr/bin/env python3
"""Check item ownership, oldest-item recycling and pickup construction.

The pool, RNG, scalar trigonometry and collision allocation/removal execute.
Terrain and the actor's world-space attachment are bounded inputs. Complete
owned records and guards are checked, without claiming GPU or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISIONS, COLLISION_COUNT
from check_actor_thinking import RANDOM, SEED, ThinkingMachine
from check_collision_iterator import ALLOCATE as COLLISION
from check_effect_pool import MEMSET, patch, run, verify, word
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_map_objects import number
from check_models import IDENTITY_MATRIX
from check_sprite_spawns import half
from check_water_effects import peek

RESET, ALLOCATE, REGISTER, REMOVE = 0x800533AC, 0x80053420, 0x800534A8, 0x800534E4
PLACE, DROP = 0x8005B65C, 0x8005B774
STORAGE, CURSOR, PENDING = 0x8008EBA8, 0x8008EBAC, 0x8008EBB4
LIST, SLOTS, MARKERS, IDENTITY = 0x800C6300, 0x800C63A0, 0x80083D44, 0x80083D24
WORLD, WORLD_RESULT, MOVE, TERRAIN = 0x8002F05C, 0x800C3C38, 0x8002F374, 0x8002D960
POOL, POSITION, ACTOR, MODEL = 0x80140008, 0x80150008, 0x80151008, 0x80152008
STRIDE, CAPACITY = 148, 32


class NullItemRead(Exception):
    pass


class ItemMachine(ThinkingMachine):
    def __init__(self, image, routes=(), code=()):
        super().__init__(image)
        self.events, self.mutations = [], {}
        self.height, self.attachment = 1500, (310, -521, 731, -941)
        self.routes = dict(routes)
        self.canonical = {target: entry for entry, target in routes}
        for address, data in code:
            put(self, address, data)
        for entry in (
            RESET,
            ALLOCATE,
            REGISTER,
            REMOVE,
            COLLISION,
            MEMSET,
            RANDOM,
            WORLD,
            MOVE,
            TERRAIN,
            PLACE,
            DROP,
            *self.routes.values(),
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.null_read, begin=0, end=127)

    def null_read(self, cpu, access, address, size, value, data):
        raise NullItemRead(address)

    def boundary(self, cpu, address, size, data):
        redirect = self.routes.get(address)
        if redirect is not None:
            cpu.reg_write(mips.UC_MIPS_REG_PC, redirect)
            return
        address = self.canonical.get(address, address)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address in (PLACE, DROP):
            return
        if address in (RESET, ALLOCATE):
            event = ("reset" if address == RESET else "allocate",)
        elif address in (REGISTER, REMOVE):
            event = ("register" if address == REGISTER else "remove", args[0])
        elif address == COLLISION:
            event = ("collision", args[0], short(args[1]))
        elif address == MEMSET:
            event = ("clear", *args[:3], struct.unpack("<I", get(self, CURSOR, 4))[0])
        elif address == RANDOM:
            event = ("random", struct.unpack("<I", get(self, SEED, 4))[0])
        elif address == WORLD:
            event = ("world", *args[:2])
        elif address == MOVE:
            event = ("move", args[0], *map(short, args[1:]))
        else:
            event = ("terrain", *map(signed, args))
        self.events.append(event)
        for target, contents in self.mutations.get(event[0], ()):
            put(self, target, contents)
        if address == WORLD:
            put(self, WORLD_RESULT, struct.pack("<4i", *self.attachment))
            cpu.reg_write(mips.UC_MIPS_REG_V0, WORLD_RESULT)
        elif address == TERRAIN:
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.height & 0xFFFFFFFF)
        if address in (WORLD, TERRAIN):
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initial(machines, pool=POOL, salt=29):
    state = owned(
        (),
        (
            (pool - 8, CAPACITY * STRIDE + 16),
            (LIST - 8, 0x128),
            (STORAGE - 8, 32),
            (IDENTITY - 8, 72),
            (SEED - 8, 20),
            (POSITION - 8, 32),
            (ACTOR - 8, 376),
            (MODEL - 8, 284),
            (COLLISION_COUNT - 8, 20),
            (COLLISIONS - 56, 64 * 48 + 96),
        ),
    )
    for data in state.values():
        data[:] = bytes((i * 37 + salt) & 255 for i in range(len(data)))
    word(state, STORAGE, pool)
    word(state, SEED, 0)
    word(state, ACTOR + 0x60, MODEL)
    half(state, COLLISION_COUNT, 0)
    patch(state, IDENTITY, IDENTITY_MATRIX)
    patch(state, POSITION, struct.pack("<4i", 111, -222, 333, -444))
    for machine in machines:
        machine.mutations = {}
        for address, data in state.items():
            put(machine, address, bytes(data))
    return state


class ExpectedItem:
    def __init__(self, state, math, mutations=None):
        self.state, self.math, self.events = state, math, []
        self.mutations = mutations or {}
        self.height, self.attachment = 1500, (310, -521, 731, -941)

    def value(self, address, fmt="<I"):
        return number(self.state, address, fmt)

    def emit(self, *event):
        self.events.append(event)
        for target, contents in self.mutations.get(event[0], ()):
            patch(self.state, target, contents)

    def clear(self, address, size):
        self.emit("clear", address, 0, size, self.value(CURSOR))
        patch(self.state, address, bytes(size))

    def reset(self):
        self.emit("reset")
        half(self.state, PENDING, 1)
        for i in range(CAPACITY):
            address = self.value(STORAGE) + i * STRIDE
            half(self.state, address + 2, -1)
            word(self.state, SLOTS + 4 * i, address)
        word(self.state, LIST + 4, 0)
        word(self.state, CURSOR, SLOTS)
        patch(self.state, MARKERS, bytes(24))

    def collision(self, part, enabled):
        self.emit("collision", part, enabled)
        slot = self.value(part + 86, "<h")
        if enabled and slot < 0:
            slot = self.value(COLLISION_COUNT, "<h")
            half(self.state, COLLISION_COUNT, slot + 1)
            self.clear(COLLISIONS + slot * 48, 48)
            half(self.state, part + 86, slot)
            word(self.state, COLLISIONS + slot * 48, part)
        elif not enabled and slot >= 0:
            half(
                self.state,
                COLLISIONS + slot * 48 + 26,
                self.value(COLLISIONS + slot * 48 + 26, "<H") | 0x400,
            )
            half(self.state, part + 86, -1)
        return slot

    def remove(self, slot):
        self.emit("remove", slot)
        if not slot:
            return
        previous = LIST
        while current := self.value(previous + 4):
            if current == slot:
                word(self.state, previous + 4, self.value(current + 4))
                cursor = self.value(CURSOR) - 4
                word(self.state, CURSOR, cursor)
                word(self.state, cursor, current)
                return
            previous = current

    def allocate(self):
        self.emit("allocate")
        cursor = self.value(CURSOR)
        if cursor < SLOTS + 30 * 4:
            slot = self.value(cursor)
            word(self.state, CURSOR, cursor + 4)
        else:
            self.collision(self.value(LIST + 4) + 16, 0)
            self.remove(self.value(LIST + 4))
            slot = self.allocate()
        self.clear(slot, 140)
        return slot

    def register(self, slot):
        self.emit("register", slot)
        last = LIST
        while self.value(last + 4):
            last = self.value(last + 4)
        word(self.state, slot + 4, 0)
        word(self.state, last + 4, slot)

    def pickup(self, entry, actor, position, item):
        slot = self.allocate()
        half(self.state, slot, item)
        half(self.state, slot + 2, 24 if entry == PLACE else 26)
        self.register(slot)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        if actor and not position:
            self.emit("world", self.value(actor + 0x60) + 180, 0)
            patch(self.state, WORLD_RESULT, struct.pack("<4i", *self.attachment))
            position = WORLD_RESULT
        patch(self.state, slot + 40, peek(self.state, position, 16))
        if entry == DROP:
            if actor:
                word(self.state, slot + 128, actor)
            word(self.state, slot + 136, 1)
            self.emit("random", self.value(SEED))
            seed = (self.value(SEED) * 1103515245 + 12345) & 0xFFFFFFFF
            word(self.state, SEED, seed)
            angle = (seed >> 16) & 4095
            self.emit("move", slot + 104, 1, 0, angle)
            x, z = -self.math.call(SIN, angle), -self.math.call(COS, angle)
            patch(self.state, slot + 104, struct.pack("<4i", x >> 6, -200, z >> 6, 32))
            xyz = struct.unpack("<3i", peek(self.state, slot + 40, 12))
            self.emit("terrain", *xyz, 1)
            floor = (
                self.value(slot + 44)
                if self.height == -2147483648
                else self.height - 60
            )
            word(self.state, slot + 140, floor)
        half(self.state, slot + 102, -1)
        collision = self.collision(slot + 16, 1)
        patch(
            self.state,
            COLLISIONS + collision * 48 + 28,
            struct.pack("<3h", 400, 400, 400),
        )
        word(
            self.state,
            COLLISIONS + collision * 48 + 36,
            self.value(slot + 128) if entry == DROP else 0,
        )
        half(self.state, COLLISIONS + collision * 48 + 26, item | 0x1200)
        return slot + 8


def execute(machines, expected, entry, args=(), result=None):
    run(machines, expected.state, entry, args, result, expected.events)
    expected.events.clear()


def reset_case(machines, math, pool=POOL, salt=29):
    expected = ExpectedItem(initial(machines, pool, salt), math)
    expected.reset()
    execute(machines, expected, RESET)
    return expected


def pool_cases(machines, math):
    count = 0
    for pool, salt in itertools.product((POOL, 0x80160004), (0, 29, 255)):
        reset_case(machines, math, pool, salt)
        count += 1
    expected = reset_case(machines, math)
    active = []
    for i in range(30):
        slot = expected.allocate()
        execute(machines, expected, ALLOCATE, result=slot)
        # Registered items have distinct colliders; the first one is oldest.
        half(expected.state, slot + 102, i, machines)
        half(expected.state, COLLISIONS + i * 48 + 26, 0x1201, machines)
        word(expected.state, slot + 140, 0x12340000 + i, machines)
        expected.register(slot)
        execute(machines, expected, REGISTER, (slot,))
        active.append(slot)
        count += 2
    for _ in range(5):
        oldest = active.pop(0)
        if expected.allocate() != oldest:
            raise ValueError("expected oldest item was not recycled")
        execute(machines, expected, ALLOCATE, result=oldest)
        half(expected.state, oldest + 102, -1, machines)
        expected.register(oldest)
        execute(machines, expected, REGISTER, (oldest,))
        active.append(oldest)
        count += 2
    for index in (0, 12, -1):
        slot = active.pop(index)
        expected.remove(slot)
        execute(machines, expected, REMOVE, (slot,))
        count += 1
    for slot in (0, LIST, POOL + 31 * STRIDE, slot):
        expected.remove(slot)
        execute(machines, expected, REMOVE, (slot,))
        count += 1
    for _ in range(3):
        slot = expected.allocate()
        execute(machines, expected, ALLOCATE, result=slot)
        count += 1
    for index in (0, 1, 2):
        expected = reset_case(machines, math)
        slots = []
        for _ in range(3):
            slot = expected.allocate()
            execute(machines, expected, ALLOCATE, result=slot)
            expected.register(slot)
            execute(machines, expected, REGISTER, (slot,))
            slots.append(slot)
        expected.register(slots[index])
        execute(machines, expected, REGISTER, (slots[index],))
        count += 1
    expected = reset_case(machines, math)
    word(expected.state, CURSOR, SLOTS + 30 * 4, machines)
    # The source does not gracefully handle an exhausted pool with an empty list.
    for machine in machines:
        machine.events.clear()
        try:
            machine.call(ALLOCATE)
        except NullItemRead as error:
            if error.args != (102,):
                raise ValueError("unexpected exhausted-item access") from error
        else:
            raise ValueError("empty exhausted pool did not read a null item's collider")
        if machine.events != [("allocate",), ("collision", 16, 0)]:
            raise ValueError("exhausted empty item pool changed call order")
    verify(machines, expected.state)
    return count + 1


def pickup_case(
    machines,
    math,
    *,
    entry=DROP,
    actor=ACTOR,
    position=POSITION,
    item=1,
    seed=0,
    height=1500,
    collisions=3,
    changes=None,
    xyz=(111, -222, 333, -444),
    attachment=(310, -521, 731, -941),
):
    expected = reset_case(machines, math)
    word(expected.state, SEED, seed, machines)
    half(expected.state, COLLISION_COUNT, collisions, machines)
    patch(expected.state, POSITION, struct.pack("<4i", *xyz), machines)
    expected.height, expected.attachment = height, attachment
    expected.mutations = changes or {}
    for machine in machines:
        machine.height, machine.attachment = height, attachment
        machine.mutations = changes or {}
    result = expected.pickup(entry, actor, position, item)
    args = (position, short(item)) if entry == PLACE else (actor, position, item)
    execute(machines, expected, entry, args, result)


def pickup_cases(machines, math):
    cases = []
    for item, collisions in itertools.product(
        (-32768, -1, 0, 1, 6, 15, 32767, 65535), (-1, 0, 7, 63)
    ):
        cases.append(dict(entry=PLACE, actor=0, item=item, collisions=collisions))
    for (actor, position), seed, height in itertools.product(
        ((0, POSITION), (ACTOR, POSITION), (ACTOR, 0)),
        (0, 1, 317, 0x12345678, 0x7FFFFFFF, 0xFFFFFFFF),
        (-2147483648, -2147483647, -61, 0, 60, 1500, 2147483647),
    ):
        cases.append(dict(actor=actor, position=position, seed=seed, height=height))
    for item, collisions in itertools.product(
        (-2147483648, -32768, -1, 0, 6, 32767, 65535, 0x12345678, 2147483647),
        (-1, 0, 7, 63),
    ):
        cases.append(dict(item=item, collisions=collisions))
    for xyz in ((-2147483648, 2147483647, -1, 42), (2147483647, -2147483648, 1, -1)):
        cases.extend(
            (
                dict(xyz=xyz),
                dict(position=0, attachment=xyz),
                dict(xyz=xyz, height=-2147483648),
            )
        )
    cases.extend(
        (
            dict(changes={"register": [(POSITION, struct.pack("<4i", 7, 8, 9, 10))]}),
            dict(changes={"random": [(SEED, struct.pack("<I", 0x97531))]}),
            dict(
                changes={"terrain": [(POOL + 44, struct.pack("<i", 0x1357))]},
                height=-2147483648,
            ),
            dict(changes={"collision": [(POOL + 128, struct.pack("<I", ACTOR + 4))]}),
            dict(
                changes={"register": [(POOL + 128, struct.pack("<I", ACTOR + 4))]},
                actor=0,
            ),
        )
    )
    for case in cases:
        try:
            pickup_case(machines, math, **case)
        except Exception as error:
            raise ValueError(f"pickup case failed: {case}") from error
    return len(cases)


def pickup_lifecycle(machines, math):
    expected = reset_case(machines, math)
    for machine in machines:
        machine.height, machine.attachment = expected.height, expected.attachment
    active = []
    for index in range(34):
        entry = DROP if index < 30 else PLACE
        actor, position = ((0, POSITION), (ACTOR, POSITION), (ACTOR, 0))[index % 3]
        if entry == PLACE:
            actor, position = 0, POSITION
        result = expected.pickup(entry, actor, position, index % 21)
        args = (
            (position, index % 21) if entry == PLACE else (actor, position, index % 21)
        )
        execute(machines, expected, entry, args, result)
        if len(active) == 30:
            if active.pop(0) != result - 8:
                raise ValueError("pickup creation failed to recycle the oldest slot")
        active.append(result - 8)
    for slot in reversed(active):
        expected.collision(slot + 16, 0)
        execute(machines, expected, COLLISION, (slot + 16, 0))
        expected.remove(slot)
        execute(machines, expected, REMOVE, (slot,))
    if expected.value(LIST + 4) or expected.value(CURSOR) != SLOTS:
        raise ValueError("pickup lifecycle leaked an owned slot")
    return 34 + len(active) * 2


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before item checks")
    pool = compile_fixture(
        ROOT / "src/game.exe/item_pool.c",
        0x801A0000,
        ("ItemStorage", "ItemFreeCursor", "ItemResetPending"),
    )
    pickups = compile_fixture(ROOT / "src/game.exe/item_pickups.c", 0x801B0000)
    routes = [
        (entry, 0x801A0000 + entry - RESET)
        for entry in (RESET, ALLOCATE, REGISTER, REMOVE)
    ]
    routes += [(PLACE, 0x801B0000), (DROP, 0x801B0118)]
    machines = [
        ItemMachine(original),
        ItemMachine(rebuilt),
        ItemMachine(original, routes, ((0x801A0000, pool), (0x801B0000, pickups))),
    ]
    math = ThinkingMachine(original)
    print(
        f"Items: {pool_cases(machines, math)} owned pool cases and "
        f"{pickup_cases(machines, math)} pickup cases pass retail/rebuilt/independent C; "
        f"{pickup_lifecycle(machines, math)} create/recycle/release transitions pass"
    )


if __name__ == "__main__":
    main()
