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
    MAIN_SYMBOLS as POOL_SYMBOLS,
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
from check_trial_surfaces import extend_region

THROWN, PICKUP, FALLING, REFRESH = 0x8005B98C, 0x8005BAA0, 0x8005BDEC, 0x80051A94
SELECT, ACTION, NOTIFY, NOTIFICATIONS = 0x800518CC, 0x8001F304, 0x80051BB0, 0x800C6A20
CURRENT, ROTATION, ACTOR_MOTION, CAMERA = 0x8008EAB0, 0x8008EAC4, 0x8008EAC0, 0x8008EBC8
ACTOR_B, SAVE = 0x80154008, 0x80010000


MAIN_SYMBOLS = {
    **POOL_SYMBOLS,
    "ControlThrownPickup": THROWN,
    "ControlItemPickup": PICKUP,
    "ControlFallingPickup": FALLING,
    "RefreshActorItemSelection": REFRESH,
    "SelectActorItem": SELECT,
    "ChangeCurrentActorAction": ACTION,
    "NotifyItemPickup": NOTIFY,
    "ItemNotifications": NOTIFICATIONS,
    "CurrentActor": CURRENT,
    "CurrentActorRotation": ROTATION,
    "CurrentActorMotion": ACTOR_MOTION,
    "CameraMode": CAMERA,
    "DrawItem": DRAW,
    "UpdateItemMotion": MOTION,
    "NextModelCollision": ITERATOR,
    "ModelCollisionCursor": CONTACT_CURSOR,
    "CurrentCollisionDistance": DISTANCE,
    "ActorCollisions": COLLISIONS,
    "SetActorAlertPosition": ALERT,
    "ActorAlertDurations": ALERT_DURATIONS,
    "ActorAlertTimer": ALERT_TIMER,
    "GameDifficulty": DIFFICULTY,
    "SpawnExplosion": EXPLOSION,
    "ActorNoticePosition": NOTICE,
    "PlayerActor": PLAYER,
    "PlayActorSound": SOUND,
    "ItemFreeCursor": CURSOR,
    "ItemList": LIST,
    "ItemFreeSlots": SLOTS,
}


class PickupMachine(ItemMachine):
    def __init__(
        self,
        image,
        routes=(),
        code=(),
        *,
        symbols=MAIN_SYMBOLS,
        gp=0x8008E464,
        sources=(),
    ):
        super().__init__(image, routes, code, symbols=symbols, gp=gp, sources=sources)
        self.motion_result = 0
        for entry in (
            self.symbols["ControlThrownPickup"],
            self.symbols["ControlItemPickup"],
            self.symbols["ControlFallingPickup"],
            self.symbols["RefreshActorItemSelection"],
            self.symbols["SelectActorItem"],
            self.symbols["ChangeCurrentActorAction"],
            self.symbols["NotifyItemPickup"],
            self.symbols["DrawItem"],
            self.symbols["UpdateItemMotion"],
            self.symbols["NextModelCollision"],
            self.symbols["SetActorAlertPosition"],
            self.symbols["PlayActorSound"],
            self.symbols["SpawnExplosion"],
        ):
            at = self.redirects.get(entry, entry)
            if at not in self.routes.values():
                self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        address = self.canonical.get(address, address)
        if address in (
            self.symbols["ControlThrownPickup"],
            self.symbols["ControlItemPickup"],
            self.symbols["ControlFallingPickup"],
        ):
            return
        if address not in (
            self.symbols["RefreshActorItemSelection"],
            self.symbols["SelectActorItem"],
            self.symbols["ChangeCurrentActorAction"],
            self.symbols["NotifyItemPickup"],
            self.symbols["DrawItem"],
            self.symbols["UpdateItemMotion"],
            self.symbols["NextModelCollision"],
            self.symbols["SetActorAlertPosition"],
            self.symbols["PlayActorSound"],
            self.symbols["SpawnExplosion"],
        ):
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address in (
            self.symbols["RefreshActorItemSelection"],
            self.symbols["DrawItem"],
            self.symbols["UpdateItemMotion"],
            self.symbols["NotifyItemPickup"],
        ):
            key = {
                self.symbols["RefreshActorItemSelection"]: "refresh",
                self.symbols["DrawItem"]: "draw",
                self.symbols["UpdateItemMotion"]: "motion",
                self.symbols["NotifyItemPickup"]: "notify",
            }[address]
            event = (
                key,
                short(args[0])
                if address == self.symbols["NotifyItemPickup"]
                else args[0],
            )
        elif address in (
            self.symbols["SelectActorItem"],
            self.symbols["NextModelCollision"],
        ):
            event = (
                "select" if address == self.symbols["SelectActorItem"] else "query",
                args[0],
                short(args[1]),
            )
        elif address == self.symbols["ChangeCurrentActorAction"]:
            event = ("action", short(args[0]), short(args[1]))
        elif address == self.symbols["SetActorAlertPosition"]:
            event = ("alert", short(args[0]), args[1], get(self, args[1], 16))
        else:
            event = (
                "sound" if address == self.symbols["PlayActorSound"] else "explosion",
                args[0],
                signed(args[1]),
                get(self, args[0], 16),
            )
        self.events.append(event)
        for target, contents in self.mutations.get(event[0], ()):
            put(self, target, contents)
        if address in (
            self.symbols["SelectActorItem"],
            self.symbols["ChangeCurrentActorAction"],
            self.symbols["DrawItem"],
            self.symbols["UpdateItemMotion"],
            self.symbols["PlayActorSound"],
            self.symbols["SpawnExplosion"],
        ):
            cpu.reg_write(
                mips.UC_MIPS_REG_V0,
                self.motion_result & 0xFFFFFFFF
                if address == self.symbols["UpdateItemMotion"]
                else 0,
            )
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedPickup(ExpectedItem):
    def __init__(
        self, state, math, mutations=None, symbols=MAIN_SYMBOLS, *, campaign=True
    ):
        super().__init__(state, math, mutations, symbols)
        self.campaign = campaign

    def read(self, address, fmt="<i"):
        return number(self.state, address, fmt)

    def query(self, reset=False, *, part=POOL + 16):
        self.emit("query", 0 if reset else part, 0 if reset else -1)
        if reset:
            half(self.state, self.symbols["ModelCollisionCursor"], -1)
            return -1
        slot = self.read(part + 86, "<h")
        if slot < 0:
            return -1
        body = self.symbols["ActorCollisions"] + slot * 48
        if not self.read(body + 16):
            return -1
        mask = self.read(body + 40, "<Q")
        index = self.read(self.symbols["ModelCollisionCursor"], "<h") + 1
        while index < 64 and not mask >> index & 1:
            index += 1
        half(self.state, self.symbols["ModelCollisionCursor"], index)
        if index >= 64:
            return -1
        for axis in range(3):
            half(
                self.state,
                self.symbols["CurrentCollisionDistance"] + 2 * axis,
                self.read(self.symbols["ActorCollisions"] + index * 48 + 4 + axis * 4)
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
            (
                i
                for i in range(4)
                if self.read(self.symbols["ItemNotifications"] + i * 4, "<h") < 0
            ),
            4,
        )
        if index == 4:
            patch(
                self.state,
                self.symbols["ItemNotifications"],
                peek(self.state, self.symbols["ItemNotifications"] + 4, 12),
            )
            index = 3
        patch(
            self.state,
            self.symbols["ItemNotifications"] + index * 4,
            struct.pack("<hh", short(item), 60),
        )

    def control(self, entry, result):
        if entry == self.symbols["ControlThrownPickup"]:
            self.emit("motion", POOL + 8)
            if result < 0:
                self.collision(POOL + 16, 0)
                self.remove(POOL)
                return
            if result:
                word(
                    self.state,
                    self.symbols["ActorCollisions"]
                    + self.read(POOL + 102, "<h") * 48
                    + 36,
                    0,
                )
                half(self.state, POOL + 2, 24)
                word(self.state, POOL + 8, 0)
            word(self.state, POOL + 16, 0)
        elif entry == self.symbols["ControlItemPickup"]:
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
                item = self.read(POOL, "<h")
                if (
                    not self.campaign
                    and self.read(POOL + 44) > 5000
                    and item in (1, 7, 8, 9)
                ):
                    position = (
                        self.symbols["TrialItemSpawnPositions"]
                        + (1, 7, 8, 9).index(item) * 16
                    )
                    patch(self.state, POOL + 40, peek(self.state, position, 12))
                    word(self.state, POOL + 16, 0)
        else:
            word(self.state, POOL + 16, 0)
        self.emit("draw", POOL)
        own = self.symbols["ActorCollisions"] + self.read(POOL + 102, "<h") * 48
        if self.read(own + 16):
            self.query(True)
            while (contact := self.query()) >= 0:
                record = self.symbols["ActorCollisions"] + contact * 48
                flags = self.read(record + 26, "<H")
                if entry == self.symbols["ControlThrownPickup"]:
                    if not flags & 0x2200:
                        word(self.state, POOL + 136, 0)
                    continue
                if entry == self.symbols["ControlFallingPickup"]:
                    if not flags & 0x2000:
                        half(self.state, POOL + 2, 24)
                        return
                    continue
                own = self.symbols["ActorCollisions"] + self.read(POOL + 102, "<h") * 48
                if flags & 0x2000:
                    if self.read(own + 26, "<H") & 0x4000 and self.read(
                        POOL + 128, "<I"
                    ) != self.read(record + 36, "<I"):
                        continue
                    actor = self.read(record + 36, "<I")
                    word(self.state, self.symbols["CurrentActor"], actor)
                    kind = self.read(actor + 4, "<B")
                    item = self.read(POOL, "<h")
                    if (
                        kind & 0xF0 == 0x70
                        or kind in (0xE5, 0x1A)
                        or (
                            not self.campaign
                            and item == 1
                            and actor != self.read(self.symbols["PlayerActor"], "<I")
                        )
                        or self.read(actor) & 0xF00
                        or self.read(actor + 5, "<B") >= 6
                        or self.read(actor + 0x78, "<h") == 0x513
                        or (
                            self.campaign
                            and actor == self.read(self.symbols["PlayerActor"], "<I")
                            and self.read(
                                SAVE + 24 + self.read(SAVE + 0x7BC, "<B") * 30 + item,
                                "<B",
                            )
                            == 255
                        )
                    ):
                        continue
                    word(
                        self.state,
                        self.symbols["CurrentActorRotation"],
                        self.read(actor + 48, "<I"),
                    )
                    word(self.state, self.symbols["CurrentActorMotion"], actor + 120)
                    if (
                        self.read(self.symbols["CameraMode"]) not in (17, 19)
                        and not self.read(actor) & 0x1000
                    ):
                        action = self.read(actor + 120, "<H")
                        self.emit(
                            "action", 0x535 if 0x533 <= action <= 0x535 else 0x800, 1
                        )
                    actor = self.read(self.symbols["CurrentActor"], "<I")
                    item = self.read(POOL, "<h")
                    if not self.campaign and item in (1, 7, 8, 9):
                        word(
                            self.state,
                            self.symbols["TrialItemCarriers"]
                            + (1, 7, 8, 9).index(item) * 4,
                            actor,
                        )
                    else:
                        address = actor + 0x150 + item
                        patch(
                            self.state,
                            address,
                            bytes([(self.read(address, "<B") + 1) & 255]),
                        )
                        self.refresh(self.read(self.symbols["CurrentActor"], "<I"))
                    if self.read(self.symbols["CurrentActor"], "<I") == self.read(
                        self.symbols["PlayerActor"], "<I"
                    ):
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
                    difficulty = self.read(self.symbols["GameDifficulty"], "<h")
                    half(
                        self.state,
                        self.symbols["ActorAlertTimer"],
                        (
                            self.read(
                                self.symbols["ActorAlertDurations"]
                                + (difficulty - 1) * 2,
                                "<h",
                            )
                            * 3
                        )
                        >> 2,
                    )
                    patch(
                        self.state,
                        self.symbols["ActorNoticePosition"],
                        peek(self.state, POOL + 40, 12),
                    )
                    word(self.state, self.symbols["ActorNoticePosition"] + 12, 1)
        if entry == self.symbols["ControlFallingPickup"]:
            word(self.state, POOL + 44, self.read(POOL + 44) + 180)
            if self.read(POOL + 44) > self.read(POOL + 140):
                word(self.state, POOL + 44, self.read(POOL + 140))
                half(self.state, POOL + 2, 24)


def case(
    machines,
    math,
    *,
    entry=None,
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
    symbols=MAIN_SYMBOLS,
    campaign=True,
    carriers=(0, ACTOR_B, ACTOR, 0),
    spawns=(
        (101, -1001, 201, -17),
        (301, -2001, 401, 23),
        (501, -3001, 601, -31),
        (701, -4001, 801, 43),
    ),
):
    entry = entry or symbols["ControlItemPickup"]
    state = initial((), symbols=symbols)
    regions = (
        (ACTOR_B - 8, 376),
        (SAVE - 8, 0x1E38),
        (symbols["ModelCollisionCursor"] - 8, 36),
        (symbols["CurrentActor"] - 8, 40),
        (symbols["PlayerActor"] - 8, 20),
        (symbols["CameraMode"] - 8, 20),
        (symbols["ItemNotifications"] - 8, 32),
        (symbols["ActorNoticePosition"] - 8, 32),
        (symbols["ActorAlertTimer"] - 8, 40),
    )
    if not campaign:
        regions += (
            (symbols["TrialItemCarriers"] - 8, 32),
            (symbols["TrialItemSpawnPositions"] - 8, 80),
        )
    for base, size in regions:
        extend_region((), state, base, size)
    if not campaign:
        patch(state, symbols["TrialItemCarriers"], struct.pack("<4I", *carriers))
        for i, position in enumerate(spawns):
            patch(
                state,
                symbols["TrialItemSpawnPositions"] + i * 16,
                struct.pack("<4i", *position),
            )
    word(state, symbols["ItemFreeCursor"], symbols["ItemFreeSlots"] + 4)
    word(state, symbols["ItemList"] + 4, POOL)
    word(state, POOL + 4, 0)
    half(state, POOL, item)
    half(
        state,
        POOL + 2,
        {
            symbols["ControlItemPickup"]: 24,
            symbols["ControlFallingPickup"]: 25,
            symbols["ControlThrownPickup"]: 26,
        }[entry],
    )
    word(state, POOL + 8, 77)
    patch(state, POOL + 40, struct.pack("<4i", 123, y, -789, 315))
    word(state, POOL + 128, owner)
    word(state, POOL + 136, 4096)
    word(state, POOL + 140, floor)
    half(state, POOL + 102, slot)
    half(state, symbols["ModelCollisionCursor"], 17)
    word(state, symbols["CurrentActor"], ACTOR_B)
    word(state, symbols["PlayerActor"], player)
    word(state, symbols["CameraMode"], camera)
    patch(state, SAVE + 0x7BC, bytes([character]))
    patch(state, SAVE + 24 + character * 30 + short(item), bytes([stock]))
    patch(
        state,
        symbols["ItemNotifications"],
        struct.pack("<8h", 3, 50, 4, 40, 5, 30, 6, 20),
    )
    half(state, symbols["GameDifficulty"], 1)
    patch(state, symbols["ActorAlertDurations"], struct.pack("<4h", 111, 222, 333, 444))
    for index, actor in enumerate((ACTOR, ACTOR_B)):
        word(state, actor, actor_flags)
        patch(state, actor + 4, bytes([kind, actor_state]))
        word(state, actor + 48, 0x80155008 + index * 16)
        half(state, actor + 120, action)
        patch(state, actor + 26, bytes([selected]))
        patch(state, actor + 0x150, bytes([amount]) * 21)
    for index, flags in enumerate(contacts):
        record = symbols["ActorCollisions"] + index * 48
        patch(
            state,
            record + 4,
            struct.pack("<4i", 1001 + index * 37, 2003 - index * 19, -3007, 0),
        )
        half(state, record + 26, flags)
        word(state, record + 36, ACTOR if index % 2 == 0 else ACTOR_B)
    record = symbols["ActorCollisions"] + slot * 48
    patch(
        state,
        record + 4,
        struct.pack("<4i", 500, -600, 700, len(contacts) if count is None else count),
    )
    half(state, record + 26, own_flags)
    word(state, record + 36, owner)
    patch(state, record + 40, struct.pack("<Q", (1 << len(contacts)) - 1))
    expected = ExpectedPickup(state, math, changes, symbols, campaign=campaign)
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
    return expected


def checks(machines, math, symbols=MAIN_SYMBOLS, *, campaign=True):
    cases = []
    for entry, flags, count in itertools.product(
        (
            symbols["ControlThrownPickup"],
            symbols["ControlFallingPickup"],
            symbols["ControlItemPickup"],
        ),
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
        cases.append(
            dict(
                entry=symbols["ControlThrownPickup"],
                result=result,
                slot=slot,
                contacts=(0,),
            )
        )
    for y, floor in itertools.product(
        (-2147483648, -181, -180, -1, 0, 1, 179, 180, 2147483647),
        (-180, 0, 180, 2147483647),
    ):
        cases.append(
            dict(entry=symbols["ControlFallingPickup"], y=y, floor=floor, contacts=())
        )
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
            dict(entry=symbols["ControlFallingPickup"], y=-1000, ticks=12, contacts=()),
            dict(
                changes={
                    "action": [(symbols["CurrentActor"], struct.pack("<I", ACTOR_B))]
                }
            ),
            dict(changes={"select": [(ACTOR + 0x151, b"\0")]}),
            dict(
                changes={
                    "refresh": [(symbols["CurrentActor"], struct.pack("<I", ACTOR_B))]
                }
            ),
            dict(changes={"notify": [(POOL, struct.pack("<h", 6))]}),
            dict(changes={"draw": [(POOL + 102, struct.pack("<h", -1))]}),
            dict(
                entry=symbols["ControlThrownPickup"],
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
            case(machines, math, symbols=symbols, campaign=campaign, **item)
        except Exception as error:
            raise ValueError(f"pickup control failed: {item}") from error
    return len(cases)


def refresh_checks(machines, math, symbols=MAIN_SYMBOLS):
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
            expected = ExpectedPickup(memory, math, changes, symbols)
            for machine in machines:
                machine.mutations = changes
                for address, data in memory.items():
                    put(machine, address, bytes(data))
            expected.refresh(ACTOR)
            run(
                machines,
                memory,
                symbols["RefreshActorItemSelection"],
                (ACTOR,),
                events=expected.events,
            )
            count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before pickup checks")
    code = compile_fixture(ROOT / "src/game.exe/item_pickup_control.c", 0x801A0000)
    refresh = compile_fixture(ROOT / "src/game.exe/item_refresh.c", 0x801B0000)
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
