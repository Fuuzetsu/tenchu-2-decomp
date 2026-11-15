#!/usr/bin/env python3
"""Check pickup flight/collection/settling and owned collision/list removal.

Actual collision iteration, removal, notifications, alert publication and item
selection refresh execute. Motion, model drawing, actor action/selection, terrain,
sound and explosion are observed/supplied boundaries, not ordinary-play evidence.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISIONS
from check_actor_thinking import ThinkingMachine
from check_collision_iterator import CURSOR as CONTACT_CURSOR, DISTANCE, ITERATOR
from check_effect_pool import patch, run, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_item_motion import DRAW, MOTION
from check_item_pool import (
    ACTOR,
    CURSOR,
    LIST,
    POOL,
    SLOTS,
    ExpectedItem,
    ItemMachine,
    initial,
)
from check_map_models import owned
from check_map_object_contacts import (
    ALERT,
    ALERT_DURATIONS,
    ALERT_TIMER,
    DIFFICULTY,
    EXPLOSION,
    NOTICE,
    PLAYER,
    SOUND,
)
from check_map_objects import number
from check_sprite_spawns import half
from check_water_effects import peek

THROWN, PICKUP, FALLING, REFRESH = 0x8005B98C, 0x8005BAA0, 0x8005BDEC, 0x80051A94
SELECT, ACTION, NOTIFY, NOTIFICATIONS = 0x800518CC, 0x8001F304, 0x80051BB0, 0x800C6A20
CURRENT, ROTATION, ACTOR_MOTION, CAMERA = 0x8008EAB0, 0x8008EAC4, 0x8008EAC0, 0x8008EBC8
ACTOR_B, SAVE = 0x80154008, 0x80010000


class PickupMachine(ItemMachine):
    def __init__(self, image, routes=(), code=()):
        super().__init__(image, routes, code)
        self.motion_result = 0
        for entry in (
            THROWN,
            PICKUP,
            FALLING,
            REFRESH,
            SELECT,
            ACTION,
            NOTIFY,
            DRAW,
            MOTION,
            ITERATOR,
            ALERT,
            SOUND,
            EXPLOSION,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        address = self.canonical.get(address, address)
        if address in (THROWN, PICKUP, FALLING):
            return
        if address not in (
            REFRESH,
            SELECT,
            ACTION,
            NOTIFY,
            DRAW,
            MOTION,
            ITERATOR,
            ALERT,
            SOUND,
            EXPLOSION,
        ):
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address in (REFRESH, DRAW, MOTION, NOTIFY):
            key = {
                REFRESH: "refresh",
                DRAW: "draw",
                MOTION: "motion",
                NOTIFY: "notify",
            }[address]
            event = (key, short(args[0]) if address == NOTIFY else args[0])
        elif address in (SELECT, ITERATOR):
            event = (
                "select" if address == SELECT else "query",
                args[0],
                short(args[1]),
            )
        elif address == ACTION:
            event = ("action", short(args[0]), short(args[1]))
        elif address == ALERT:
            event = ("alert", short(args[0]), args[1], get(self, args[1], 16))
        else:
            event = (
                "sound" if address == SOUND else "explosion",
                args[0],
                signed(args[1]),
                get(self, args[0], 16),
            )
        self.events.append(event)
        for target, contents in self.mutations.get(event[0], ()):
            put(self, target, contents)
        if address in (SELECT, ACTION, DRAW, MOTION, SOUND, EXPLOSION):
            cpu.reg_write(
                mips.UC_MIPS_REG_V0,
                self.motion_result & 0xFFFFFFFF if address == MOTION else 0,
            )
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedPickup(ExpectedItem):
    def read(self, address, fmt="<i"):
        return number(self.state, address, fmt)

    def query(self, reset=False):
        self.emit("query", 0 if reset else POOL + 16, 0 if reset else -1)
        if reset:
            half(self.state, CONTACT_CURSOR, -1)
            return -1
        slot = self.read(POOL + 102, "<h")
        if slot < 0:
            return -1
        body = COLLISIONS + slot * 48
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
                self.read(COLLISIONS + index * 48 + 4 + axis * 4)
                - self.read(body + 4 + axis * 4),
            )
        return index

    def refresh(self, actor):
        self.emit("refresh", actor)
        had = bool(self.read(actor + 0x150 + self.read(actor + 26, "<B"), "<B"))
        if had:
            self.emit("select", actor, 0)
        self.emit("select", actor, int(had))

    def notify(self, item):
        self.emit("notify", item)
        index = next(
            (i for i in range(4) if self.read(NOTIFICATIONS + i * 4, "<h") < 0), 4
        )
        if index == 4:
            patch(self.state, NOTIFICATIONS, peek(self.state, NOTIFICATIONS + 4, 12))
            index = 3
        patch(
            self.state, NOTIFICATIONS + index * 4, struct.pack("<hh", short(item), 60)
        )

    def control(self, entry, result):
        if entry == THROWN:
            self.emit("motion", POOL + 8)
            if result < 0:
                self.collision(POOL + 16, 0)
                self.remove(POOL)
                return
            if result:
                word(self.state, COLLISIONS + self.read(POOL + 102, "<h") * 48 + 36, 0)
                half(self.state, POOL + 2, 24)
                word(self.state, POOL + 8, 0)
            word(self.state, POOL + 16, 0)
        elif entry == PICKUP:
            self.emit(
                "terrain",
                self.read(POOL + 40),
                signed(self.read(POOL + 44) - 300),
                self.read(POOL + 48),
                2,
            )
            if self.height != -2147483648:
                word(self.state, POOL + 140, self.height)
                if self.height != self.read(POOL + 44):
                    half(self.state, POOL + 2, 25)
        else:
            word(self.state, POOL + 16, 0)
        self.emit("draw", POOL)
        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
        if self.read(own + 16):
            self.query(True)
            while (contact := self.query()) >= 0:
                record = COLLISIONS + contact * 48
                flags = self.read(record + 26, "<H")
                if entry == THROWN:
                    if not flags & 0x2200:
                        word(self.state, POOL + 136, 0)
                    continue
                if entry == FALLING:
                    if not flags & 0x2000:
                        half(self.state, POOL + 2, 24)
                        return
                    continue
                own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                if flags & 0x2000:
                    if self.read(own + 26, "<H") & 0x4000 and self.read(
                        POOL + 128, "<I"
                    ) != self.read(record + 36, "<I"):
                        continue
                    actor = self.read(record + 36, "<I")
                    word(self.state, CURRENT, actor)
                    kind = self.read(actor + 4, "<B")
                    item = self.read(POOL, "<h")
                    if (
                        kind & 0xF0 == 0x70
                        or kind in (0xE5, 0x1A)
                        or self.read(actor) & 0xF00
                        or self.read(actor + 5, "<B") >= 6
                        or self.read(actor + 0x78, "<h") == 0x513
                        or (
                            actor == self.read(PLAYER, "<I")
                            and self.read(
                                SAVE + 24 + self.read(SAVE + 0x7BC, "<B") * 30 + item,
                                "<B",
                            )
                            == 255
                        )
                    ):
                        continue
                    word(self.state, ROTATION, self.read(actor + 48, "<I"))
                    word(self.state, ACTOR_MOTION, actor + 120)
                    if (
                        self.read(CAMERA) not in (17, 19)
                        and not self.read(actor) & 0x1000
                    ):
                        action = self.read(actor + 120, "<H")
                        self.emit(
                            "action", 0x535 if 0x533 <= action <= 0x535 else 0x800, 1
                        )
                    actor = self.read(CURRENT, "<I")
                    item = self.read(POOL, "<h")
                    address = actor + 0x150 + item
                    patch(
                        self.state,
                        address,
                        bytes([(self.read(address, "<B") + 1) & 255]),
                    )
                    self.refresh(self.read(CURRENT, "<I"))
                    if self.read(CURRENT, "<I") == self.read(PLAYER, "<I"):
                        self.notify(self.read(POOL, "<h"))
                        self.emit(
                            "sound", POOL + 40, 7, peek(self.state, POOL + 40, 16)
                        )
                    self.collision(POOL + 16, 0)
                    self.remove(POOL)
                elif flags & 0x100 and self.read(POOL, "<h") == 6:
                    half(self.state, POOL + 2, 3)
                    word(self.state, POOL + 8, 256)
                    half(self.state, own + 26, self.read(own + 26, "<H") | 0x4100)
                    self.emit(
                        "explosion", POOL + 40, 1, peek(self.state, POOL + 40, 16)
                    )
                    self.emit("alert", 2, POOL + 40, peek(self.state, POOL + 40, 16))
                    difficulty = self.read(DIFFICULTY, "<h")
                    half(
                        self.state,
                        ALERT_TIMER,
                        (self.read(ALERT_DURATIONS + (difficulty - 1) * 2, "<h") * 3)
                        >> 2,
                    )
                    patch(self.state, NOTICE, peek(self.state, POOL + 40, 12))
                    word(self.state, NOTICE + 12, 1)
        if entry == FALLING:
            word(self.state, POOL + 44, self.read(POOL + 44) + 180)
            if self.read(POOL + 44) > self.read(POOL + 140):
                word(self.state, POOL + 44, self.read(POOL + 140))
                half(self.state, POOL + 2, 24)


def case(
    machines,
    math,
    *,
    entry=PICKUP,
    result=0,
    height=1000,
    y=1000,
    floor=1000,
    item=1,
    contacts=(0x2000,),
    count=None,
    slot=60,
    own_flags=0x1201,
    owner=ACTOR,
    kind=1,
    actor_flags=0,
    actor_state=0,
    action=0x533,
    player=ACTOR,
    stock=0,
    character=0,
    amount=4,
    selected=1,
    camera=0,
    changes=None,
    ticks=1,
):
    state = initial(())
    additions = owned(
        (),
        (
            (ACTOR_B - 8, 376),
            (SAVE - 8, 0x1E38),
            (CONTACT_CURSOR - 8, 36),
            (CURRENT - 8, 40),
            (PLAYER - 8, 20),
            (CAMERA - 8, 20),
            (NOTIFICATIONS - 8, 32),
            (NOTICE - 8, 32),
            (ALERT_TIMER - 8, 40),
        ),
    )
    state.update(additions)
    word(state, CURSOR, SLOTS + 4)
    word(state, LIST + 4, POOL)
    word(state, POOL + 4, 0)
    half(state, POOL, item)
    half(state, POOL + 2, {PICKUP: 24, FALLING: 25, THROWN: 26}[entry])
    word(state, POOL + 8, 77)
    patch(state, POOL + 40, struct.pack("<4i", 123, y, -789, 315))
    word(state, POOL + 128, owner)
    word(state, POOL + 136, 4096)
    word(state, POOL + 140, floor)
    half(state, POOL + 102, slot)
    half(state, CONTACT_CURSOR, 17)
    word(state, CURRENT, ACTOR_B)
    word(state, PLAYER, player)
    word(state, CAMERA, camera)
    patch(state, SAVE + 0x7BC, bytes([character]))
    patch(state, SAVE + 24 + character * 30 + short(item), bytes([stock]))
    patch(state, NOTIFICATIONS, struct.pack("<8h", 3, 50, 4, 40, 5, 30, 6, 20))
    half(state, DIFFICULTY, 1)
    patch(state, ALERT_DURATIONS, struct.pack("<4h", 111, 222, 333, 444))
    for index, actor in enumerate((ACTOR, ACTOR_B)):
        word(state, actor, actor_flags)
        patch(state, actor + 4, bytes([kind, actor_state]))
        word(state, actor + 48, 0x80155008 + index * 16)
        half(state, actor + 120, action)
        patch(state, actor + 26, bytes([selected]))
        patch(state, actor + 0x150, bytes([amount]) * 21)
    for index, flags in enumerate(contacts):
        record = COLLISIONS + index * 48
        patch(
            state,
            record + 4,
            struct.pack("<4i", 1001 + index * 37, 2003 - index * 19, -3007, 0),
        )
        half(state, record + 26, flags)
        word(state, record + 36, ACTOR if index % 2 == 0 else ACTOR_B)
    record = COLLISIONS + slot * 48
    patch(
        state,
        record + 4,
        struct.pack("<4i", 500, -600, 700, len(contacts) if count is None else count),
    )
    half(state, record + 26, own_flags)
    word(state, record + 36, owner)
    patch(state, record + 40, struct.pack("<Q", (1 << len(contacts)) - 1))
    expected = ExpectedPickup(state, math, changes)
    expected.height = height
    for machine in machines:
        machine.height, machine.motion_result, machine.mutations = (
            height,
            result,
            changes or {},
        )
        for address, data in state.items():
            put(machine, address, bytes(data))
    for _ in range(ticks):
        expected.control(entry, result)
        run(machines, state, entry, (POOL,), events=expected.events)
        expected.events.clear()


def checks(machines, math):
    cases = []
    for entry, flags, count in itertools.product(
        (THROWN, FALLING, PICKUP),
        (
            (),
            (0,),
            (0x200,),
            (0x2000,),
            (0x2200,),
            (0x100,),
            (0x4100,),
            (0x2000, 0),
            (0x2000, 0x2000),
            (0x100, 0x2000),
        ),
        (None, 0, -1),
    ):
        cases.append(dict(entry=entry, contacts=flags, count=count))
    for result, slot in itertools.product(
        (-2147483648, -1, 0, 1, 2147483647), (-1, 0, 60, 63)
    ):
        cases.append(dict(entry=THROWN, result=result, slot=slot, contacts=(0,)))
    for y, floor in itertools.product(
        (-2147483648, -181, -180, -1, 0, 1, 179, 180, 2147483647),
        (-180, 0, 180, 2147483647),
    ):
        cases.append(dict(entry=FALLING, y=y, floor=floor, contacts=()))
    for kind, flags, state in itertools.product(
        (0, 1, 0x1A, 0x70, 0x7F, 0xE5),
        (0, 0x100, 0x200, 0x400, 0x800, 0x1000),
        (0, 5, 6, 255),
    ):
        cases.append(dict(kind=kind, actor_flags=flags, actor_state=state))
    for action, camera, stock in itertools.product(
        (0x512, 0x513, 0x532, 0x533, 0x534, 0x535, 0x536, 0xFFFF),
        (0, 17, 19),
        (0, 254, 255),
    ):
        cases.append(dict(action=action, camera=camera, stock=stock))
    for item, own, owner, player in itertools.product(
        (1, 6), (0x1201, 0x5201), (ACTOR, ACTOR_B), (ACTOR, ACTOR_B)
    ):
        cases.append(
            dict(
                item=item,
                own_flags=own,
                owner=owner,
                player=player,
                contacts=(0x100, 0x2000, 0x2000),
            )
        )
    for character, amount in itertools.product((0, 1, 2, 255), (0, 1, 254, 255)):
        cases.append(dict(character=character, amount=amount))
    cases.extend(
        (
            dict(height=-2147483648, contacts=()),
            dict(height=999, contacts=()),
            dict(entry=FALLING, y=-1000, ticks=12, contacts=()),
            dict(changes={"action": [(CURRENT, struct.pack("<I", ACTOR_B))]}),
            dict(changes={"select": [(ACTOR + 0x151, b"\0")]}),
            dict(changes={"refresh": [(CURRENT, struct.pack("<I", ACTOR_B))]}),
            dict(changes={"notify": [(POOL, struct.pack("<h", 6))]}),
            dict(changes={"draw": [(POOL + 102, struct.pack("<h", -1))]}),
            dict(
                entry=THROWN,
                result=1,
                changes={"motion": [(POOL + 136, struct.pack("<i", 55))]},
            ),
            dict(
                item=6,
                contacts=(0x100,),
                changes={
                    "explosion": [(POOL + 40, struct.pack("<4i", 11, 22, 33, 44))]
                },
            ),
        )
    )
    for item in cases:
        try:
            case(machines, math, **item)
        except Exception as error:
            raise ValueError(f"pickup control failed: {item}") from error
    return len(cases)


def refresh_checks(machines, math):
    count = 0
    for selected, amount in itertools.product((0, 1, 20), (0, 1, 255)):
        for mutation in (False, True):
            memory = owned((), ((ACTOR - 8, 376),))
            patch(memory, ACTOR + 26, bytes([selected]))
            patch(memory, ACTOR + 0x150 + selected, bytes([amount]))
            changes = (
                {"select": [(ACTOR + 0x150 + selected, bytes([0 if amount else 255]))]}
                if mutation
                else {}
            )
            expected = ExpectedPickup(memory, math, changes)
            for machine in machines:
                machine.mutations = changes
                for address, data in memory.items():
                    put(machine, address, bytes(data))
            expected.refresh(ACTOR)
            run(machines, memory, REFRESH, (ACTOR,), events=expected.events)
            count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before pickup checks")
    code = compile_fixture(ROOT / "src/game.exe/item_pickup_control.c", 0x801A0000)
    refresh = compile_fixture(ROOT / "nonmatching/game.exe/item_refresh.c", 0x801B0000)
    routes = [
        (entry, 0x801A0000 + entry - THROWN) for entry in (THROWN, PICKUP, FALLING)
    ]
    routes.append((REFRESH, 0x801B0000))
    machines = [
        PickupMachine(original),
        PickupMachine(rebuilt),
        PickupMachine(original, routes, ((0x801A0000, code), (0x801B0000, refresh))),
    ]
    print(
        f"Pickup control: {checks(machines, ThinkingMachine(original))} owned cases and "
        f"{refresh_checks(machines, ThinkingMachine(original))} refresh cases pass retail/rebuilt/independent C"
    )


if __name__ == "__main__":
    main()
