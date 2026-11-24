#!/usr/bin/env python3
"""Check trial object contacts, frame dispatch and array cleanup.

Uses the established owned-memory, collision, ABI and heap fixtures. Collision
iteration/removal, action lookup, AI alert publication and allocator free execute
with independent executable/module C. Drawing, object-action updates, rumble,
sound, burn and fragment/explosion construction remain observed boundaries.
This is carried CPU state evidence, not complete object animation or ordinary play.
"""

from collections import Counter
import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_backgrounds import ExpectedBackground
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_map_models import owned
from check_map_object_contacts import (
    ACTION_DATA,
    ACTORS,
    EFFECT,
    OBJECTS,
    OTHER_OBJECTS,
    POSITIONS,
)
from check_memory import expect_layout
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
from check_water_effects import peek

MODULE = "trial/datamng.bin"
CAPACITY = 8
NAMES = {
    "UpdateMapObjectContacts": "contacts",
    "NextModelCollision": "query",
    "SetModelPartCollision": "remove",
    "FindMapObjectAction": "find",
    "SetActorAlertPosition": "alert",
    "RumbleActor": "rumble",
    "PlayActorSound": "sound",
    "CreateFragmentEffect": "fragments",
    "SpawnExplosion": "explosion",
    "SpawnActorBurn": "burn",
    "DrawStaticMapObjects": "static",
    "DrawDynamicMapObjects": "dynamic",
    "UpdateMapObjectActions": "actions",
    "vfree": "free",
}
SUPPLIED = {
    "rumble",
    "sound",
    "fragments",
    "explosion",
    "burn",
    "static",
    "dynamic",
    "actions",
}


class ContactMachine(ThinkingMachine):
    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.events, self.mutations, self.occurrences, self.totals = (
            [],
            {},
            Counter(),
            Counter(),
        )
        self.routes = {}
        for address, contents, entries in sources:
            self.load_source(address, contents)
            self.routes.update((entry, address + offset) for entry, offset in entries)
        self.canonical = {
            destination: entry for entry, destination in self.routes.items()
        }
        for entry, destination in self.routes.items():
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, destination, begin=entry, end=entry
            )
        self.names = {symbols[name]: event for name, event in NAMES.items()}
        for entry in self.names:
            at = self.routes.get(entry, entry)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)
        for name in ("rand", "GetTerrainHeight", "DropHeldActorItem"):
            if name in symbols:
                at = self.routes.get(symbols[name], symbols[name])
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.forbidden, name, begin=at, end=at
                )

    def redirect(self, cpu, address, size, destination):
        cpu.reg_write(mips.UC_MIPS_REG_PC, destination)

    def forbidden(self, cpu, address, size, name):
        raise ValueError(f"trial object contact unexpectedly called {name}")

    def boundary(self, cpu, address, size, data):
        name = self.names[self.canonical.get(address, address)]
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if name in ("contacts", "actions"):
            event = (name,)
        elif name in ("query", "remove", "find"):
            event = (
                name,
                short(args[0]) if name == "find" else args[0],
                short(args[1]),
            )
        elif name == "rumble":
            event = (name, args[0], short(args[1]), short(args[2]))
        elif name == "sound":
            event = (name, args[0], short(args[1]), read(self, args[0], "<4i"))
        elif name == "alert":
            event = (name, short(args[0]), args[1], read(self, args[1], "<4i"))
        elif name == "fragments":
            event = (
                name,
                args[0],
                read(self, args[1], "<8i"),
                read(self, args[2], "<4i"),
                short(args[3]),
                short(read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<I")[0]),
            )
        elif name == "explosion":
            event = (name, args[0], signed(args[1]), read(self, args[0], "<4i"))
        elif name == "burn":
            event = (name, args[0], signed(args[1]))
        else:
            event = (
                name,
                signed(args[0]) if name in ("static", "dynamic") else args[0],
            )
        self.events.append(event)
        occurrence = (name, self.occurrences[name])
        self.occurrences[name] += 1
        self.totals[name] += 1
        for target, contents in self.mutations.get(occurrence, ()):
            put(self, target, contents)
        if name == "fragments":
            put(self, EFFECT, bytes(4))
        if name in SUPPLIED:
            cpu.reg_write(mips.UC_MIPS_REG_V0, EFFECT if name == "fragments" else 12345)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class Scene:
    def __init__(
        self,
        machines,
        symbols,
        *,
        kind=11,
        flags=(0x4000,),
        object_index=0,
        count=None,
        model=1,
        cell=-1,
        slot=60,
        contact_count=1,
        action=0,
        action_state=0x1234,
        action_count=3,
        action_match=True,
        player=True,
        outer_flags=0x1234,
        contact_indices=None,
        distances=(1, 0, -1),
        translation=(10000, -20000, 30000, -12345),
        difficulty=2,
        change=None,
        dispatch=False,
        flame=-1,
        actor_kind=0,
        actor_flags=0,
    ):
        self.symbols, self.machines, self.dispatch = symbols, machines, dispatch
        self.events, self.mutations, self.occurrences = [], {}, Counter()
        self.velocity = 0x801FF000 - (40 if dispatch else 0) - 96 + 24
        s = symbols
        self.collisions = s["ActorCollisions"]
        self.state = owned(
            (),
            (
                (OBJECTS - 8, CAPACITY * 120 + 16),
                (OTHER_OBJECTS - 8, CAPACITY * 120 + 16),
                (ACTION_DATA - 8, CAPACITY * 112 + 16),
                (ACTORS - 8, 736),
                (POSITIONS - 8, 80),
                (EFFECT - 8, 40),
                (self.velocity, 32),
                (s["MapDynamicObjectCount"] - 8, 48),
                (s["PlayerActor"] - 8, 24),
                (s["ActorCollisionCount"] - 8, 20),
                (s["ModelCollisionCursor"] - 8, 36),
                (self.collisions - 64 * 48 - 8, 128 * 48 + 16),
                (s["MapObjectFragmentBounds"] - 8, 136),
                (s["TrialMapObjectModels"] - 8, 48),
                (s["ActorAlertTimer"] - 8, 76),
                (s["ActorNoticePosition"] - 8, 32),
                (s["RandomSeed"] - 8, 20),
            ),
        )
        self.word(s["MapDynamicObjects"], OBJECTS)
        self.word(s["MapObjectActions"], ACTION_DATA)
        self.half(
            s["MapDynamicObjectCount"], object_index + 1 if count is None else count
        )
        self.half(s["MapObjectActionCount"], action_count)
        self.word(s["PlayerActor"], ACTORS if player else ACTORS + 360)
        self.half(s["ActorCollisionCount"], 0)
        self.half(s["ModelCollisionCursor"], 17)
        self.half(s["GameDifficulty"], difficulty)
        patch(self.state, s["ActorAlertDurations"], struct.pack("<3h", 300, 700, 1200))
        self.word(s["RandomSeed"], 0x12345678)
        self.half(s["MapFlameContact"] + 86, flame)
        for i in range(CAPACITY):
            self.word(s["TrialMapObjectModels"] + i * 4, 0x80178008 + i * 256)
            for base in (OBJECTS, OTHER_OBJECTS):
                obj = base + i * 120
                self.half(obj + 86, slot)
                patch(
                    self.state, obj + 24, struct.pack("<4i", *map(signed, translation))
                )
                patch(
                    self.state,
                    obj + 88,
                    struct.pack("<4i", 12345, -23456, 34567 + i, 0x12345678),
                )
                self.half(obj + 104, action)
                self.half(obj + 112, model if i == object_index else -1)
                self.half(obj + 116, kind if i == object_index else 3)
                self.half(obj + 118, cell)
            patch(
                self.state,
                ACTION_DATA + i * 112 + 104,
                struct.pack("<3h", -9, -7, short(action_state)),
            )
        if action_match:
            patch(
                self.state,
                ACTION_DATA + 2 * 112 + 104,
                struct.pack("<2h", short(kind), object_index),
            )
        for i in range(2):
            self.word(ACTORS + i * 360, actor_flags)
            patch(self.state, ACTORS + i * 360 + 4, bytes((actor_kind & 255,)))
            self.word(ACTORS + i * 360 + 44, POSITIONS + i * 32)
            patch(
                self.state,
                POSITIONS + i * 32,
                struct.pack("<4i", -1000 + i, 2000, -3000, 4444),
            )
        for i in range(-64, 64):
            at = self.collisions + i * 48
            patch(self.state, at + 4, struct.pack("<4i", 100, -200, 300, 0))
            self.half(at + 26, outer_flags if i == object_index else 0x1000)
            self.word(at + 36, ACTORS)
            patch(self.state, at + 40, bytes(8))
        indices = (
            tuple(range(3, 3 + len(flags)))
            if contact_indices is None
            else contact_indices
        )
        mask = 0
        for i, value in zip(indices, flags, strict=True):
            mask |= 1 << i
            self.half(self.collisions + i * 48 + 26, value)
            patch(
                self.state,
                self.collisions + i * 48 + 4,
                struct.pack(
                    "<3i", *(signed(a + b) for a, b in zip((100, -200, 300), distances))
                ),
            )
        self.word(self.collisions + short(slot) * 48 + 16, contact_count)
        patch(
            self.state, self.collisions + short(slot) * 48 + 40, struct.pack("<Q", mask)
        )
        if flame >= 0:
            self.word(self.collisions + flame * 48 + 16, 1)
            patch(
                self.state, self.collisions + flame * 48 + 40, struct.pack("<Q", mask)
            )
        obj = OBJECTS + object_index * 120
        if change == "player":
            self.mutations[("rumble", 0)] = [
                (ACTORS + 44, struct.pack("<I", POSITIONS + 32))
            ]
            self.mutations[("sound", 0)] = [
                (s["PlayerActor"], struct.pack("<I", ACTORS + 360))
            ]
        elif change in ("fragment", "remove", "explosion"):
            event = "fragments" if change == "fragment" else change
            self.mutations[(event, 0)] = [
                (s["MapDynamicObjects"], struct.pack("<I", OTHER_OBJECTS))
            ]
            if change != "explosion":
                self.mutations[(event, 0)].append(
                    (OTHER_OBJECTS + object_index * 120 + 86, struct.pack("<h", -1))
                )
            if change == "remove":
                self.mutations[(event, 0)].append(
                    (
                        self.collisions + indices[0] * 48 + 36,
                        struct.pack("<I", ACTORS + 360),
                    )
                )
        elif change in ("grow", "shrink"):
            self.mutations[("query", 0)] = [
                (
                    s["MapDynamicObjectCount"],
                    struct.pack("<h", object_index + 3 if change == "grow" else 0),
                )
            ]
        elif change == "model":
            self.mutations[("sound", 0)] = [
                (obj + 112, struct.pack("<h", 2)),
                (s["TrialMapObjectModels"] + 8, struct.pack("<I", 0x80178888)),
            ]
        elif change == "burn":
            self.mutations[("burn", 0)] = [
                (ACTORS + 44, struct.pack("<I", POSITIONS + 32))
            ]
        elif change == "draw":
            self.mutations[("dynamic", 0)] = [
                (obj + 116, struct.pack("<h", 4)),
                (self.collisions + indices[0] * 48 + 26, struct.pack("<H", 0x2000)),
            ]
        for machine in machines:
            machine.mutations = self.mutations
            for at, data in self.state.items():
                put(machine, at, bytes(data))

    def value(self, address, fmt="<h"):
        return struct.unpack(fmt, peek(self.state, address, struct.calcsize(fmt)))[0]

    def word(self, address, value):
        word(self.state, address, value)

    def half(self, address, value):
        half(self.state, address, value)

    def vector(self, address, count=4):
        return struct.unpack(f"<{count}i", peek(self.state, address, count * 4))

    def obj(self, index):
        return self.value(self.symbols["MapDynamicObjects"], "<I") + index * 120

    def owner(self, contact):
        return self.value(self.collisions + contact * 48 + 36, "<I")

    def emit(self, event):
        self.events.append(event)
        occurrence = (event[0], self.occurrences[event[0]])
        self.occurrences[event[0]] += 1
        for at, contents in self.mutations.get(occurrence, ()):
            patch(self.state, at, contents)

    def next_contact(self, part):
        cursor = self.symbols["ModelCollisionCursor"]
        self.emit(("query", part, -1 if part else 0))
        if not part:
            self.half(cursor, -1)
            return -1
        slot = self.value(part + 86)
        body = self.collisions + slot * 48
        if slot < 0 or self.value(body + 16, "<i") == 0:
            return -1
        mask, index = self.value(body + 40, "<Q"), self.value(cursor) + 1
        while index < 64 and not mask >> index & 1:
            index += 1
        self.half(cursor, index)
        if index >= 64:
            return -1
        a, b = self.vector(body + 4), self.vector(self.collisions + index * 48 + 4)
        for axis in range(3):
            self.half(
                self.symbols["CurrentCollisionDistance"] + axis * 2, b[axis] - a[axis]
            )
        return index

    def remove(self, part):
        self.emit(("remove", part, 0))
        slot = self.value(part + 86)
        if slot >= 0:
            flags = self.collisions + slot * 48 + 26
            self.half(flags, self.value(flags, "<H") | 0x400)
            self.half(part + 86, -1)

    def sound(self, position, code):
        self.emit(("sound", position, code, self.vector(position)))

    def alert(self, position):
        s = self.symbols
        self.emit(("alert", 3, position, self.vector(position)))
        self.half(
            s["ActorAlertTimer"],
            self.value(
                s["ActorAlertDurations"] + (self.value(s["GameDifficulty"]) - 1) * 2
            ),
        )
        patch(self.state, s["ActorNoticePosition"], peek(self.state, position, 16))
        self.word(s["ActorNoticePosition"] + 12, 1)

    def fragment_area(self, index, sword):
        area = self.symbols["MapObjectFragmentBounds"]
        patch(self.state, area, peek(self.state, self.obj(index) + 24, 16))
        for axis in range(3):
            if sword:
                self.word(area + axis * 4, self.value(area + axis * 4, "<i") - 500)
            self.word(area + 16 + axis * 4, 1000 if sword else 0)

    def fragments(self, index, sword):
        s = self.symbols
        model = self.value(
            s["TrialMapObjectModels"] + self.value(self.obj(index) + 112) * 4, "<I"
        )
        self.emit(
            (
                "fragments",
                model,
                self.vector(s["MapObjectFragmentBounds"], 8),
                self.vector(self.velocity),
                10 if sword else 180,
                7 if sword else 10,
            )
        )
        self.word(EFFECT, 45 if sword else 0)

    def destroy(self, index):
        self.half(self.obj(index) + 112, -1)
        self.half(self.obj(index) + 116, -1)

    def contacts(self):
        s = self.symbols
        self.emit(("contacts",))
        patch(
            self.state, self.velocity, struct.pack("<8i", 0, -512, 0, 0, 0, -128, 0, 0)
        )
        index = 0
        while index < self.value(s["MapDynamicObjectCount"]):
            part = self.obj(index)
            slot = self.value(part + 86)
            if self.value(part + 112) >= 0 and self.value(
                self.collisions + slot * 48 + 16, "<i"
            ):
                self.next_contact(0)
                while (contact := self.next_contact(self.obj(index))) >= 0:
                    record = self.collisions + contact * 48
                    kind = self.value(self.obj(index) + 116)
                    flags = self.value(record + 26, "<H")
                    sword = bool(flags & 0x4000) and not flags & 0x3F
                    if kind == 5:
                        row = (
                            self.value(s["MapObjectActions"], "<I")
                            + self.value(self.obj(index) + 104) * 112
                        )
                        if (
                            self.owner(contact) == self.value(s["PlayerActor"], "<I")
                            and all(
                                flags & mask != mask for mask in (10, 14, 18, 25, 28)
                            )
                            and not self.value(row + 108, "<H") & 0x8000
                        ):
                            self.half(row + 108, 0x8000)
                            self.emit(("rumble", self.owner(contact), 1, 3))
                            self.sound(
                                self.value(
                                    self.value(s["PlayerActor"], "<I") + 44, "<I"
                                ),
                                0x3E,
                            )
                            self.alert(
                                self.value(
                                    self.value(s["PlayerActor"], "<I") + 44, "<I"
                                )
                            )
                    elif kind in (6, 7) and flags & 0x100:
                        self.remove(self.obj(index))
                        self.fragment_area(index, False)
                        self.fragments(index, False)
                        match_kind = self.value(self.obj(index) + 116)
                        self.emit(("find", match_kind, short(index)))
                        limit = self.value(s["MapObjectActionCount"])
                        row_index = 0
                        while row_index < limit:
                            at = (
                                self.value(s["MapObjectActions"], "<I")
                                + row_index * 112
                                + 104
                            )
                            if (self.value(at), self.value(at + 2)) == (
                                match_kind,
                                short(index),
                            ):
                                break
                            row_index += 1
                        if row_index == limit:
                            self.destroy(index)
                        else:
                            self.half(
                                self.value(s["MapObjectActions"], "<I")
                                + row_index * 112
                                + 108,
                                0x8032,
                            )
                    elif (
                        kind == 14 and self.value(self.obj(index) + 104) == 0 and sword
                    ):
                        self.emit(("rumble", self.owner(contact), 2, 1))
                        self.sound(self.obj(index) + 88, 0x38)
                        self.remove(self.obj(index))
                        self.word(self.obj(index) + 108, self.owner(contact))
                        self.half(self.obj(index) + 104, 1)
                    elif kind in (11, 13, 15) and (sword or flags & 0x100):
                        if sword:
                            self.emit(("rumble", self.owner(contact), 2, 1))
                        self.remove(self.obj(index))
                        self.fragment_area(index, sword)
                        if sword:
                            self.sound(self.obj(index) + 88, 0x38)
                        self.fragments(index, sword)
                        self.destroy(index)
                    elif kind == 4 and (
                        flags & 0x2000
                        or (
                            flags & 0x4000
                            and flags & 0x3F != 10
                            and self.value(self.collisions + index * 48 + 26, "<H")
                            & 0x3F
                            != 18
                        )
                    ):
                        position = self.obj(index) + 24
                        self.emit(("explosion", position, 0, self.vector(position)))
                        self.destroy(index)
                        self.half(
                            self.collisions
                            + self.value(self.obj(index) + 86) * 48
                            + 26,
                            0x5007,
                        )
                        self.alert(self.obj(index) + 88)
            index += 1

    def draw(self, distance):
        s = self.symbols
        flame = s["MapFlameContact"]
        if self.value(flame + 86) != -1:
            self.word(s["PreviousMapFlameCollision"], self.value(flame + 86))
            self.next_contact(0)
            while (index := self.next_contact(flame)) >= 0:
                record = self.collisions + index * 48
                if self.value(record + 26, "<H") & 0x2000:
                    actor = self.value(record + 36, "<I")
                    self.emit(("burn", actor, 0x3C000A))
                    self.sound(self.value(actor + 44, "<I"), 0x37)
            self.remove(flame)
        self.emit(("static", signed(distance)))
        self.emit(("dynamic", signed(distance)))
        self.contacts()
        self.emit(("actions",))

    def step(self, distance=12345):
        self.events.clear()
        self.occurrences.clear()
        for machine in self.machines:
            machine.events.clear()
            machine.occurrences.clear()
        if self.dispatch:
            self.draw(distance)
        else:
            self.contacts()
        entry = self.symbols[
            "DrawMapObjects" if self.dispatch else "UpdateMapObjectContacts"
        ]
        for machine in self.machines:
            machine.checked_call(entry, *([distance] if self.dispatch else []))
            if machine.events != self.events:
                mismatch = next(
                    (i, a, b)
                    for i, (a, b) in enumerate(
                        itertools.zip_longest(machine.events, self.events)
                    )
                    if a != b
                )
                raise ValueError(f"trial object contact event differs: {mismatch}")
        verify(self.machines, self.state)


def checks(machines, symbols):
    cases = [
        dict(kind=kind, flags=(flags,))
        for kind in (-32768, -1, *range(25), 32767)
        for flags in (0, 0x100, 0x2000, 0x4000, 0x4100, 0x400A, 0x4012, 0x4001)
    ]
    cases += [
        dict(kind=5, flags=(0x4000 | mask,), player=player, action_state=state)
        for mask, player, state in itertools.product(
            range(64), (False, True), (0x1234, 0x8001)
        )
    ]
    cases += [
        dict(kind=kind, flags=(0x100,), action_count=count, action_match=match)
        for kind, count, match in itertools.product(
            (6, 7), (-32768, -1, 0, 1, 2, 3, 4), (False, True)
        )
    ]
    cases += [
        dict(kind=4, object_index=2, outer_flags=outer, flags=(flags,))
        for outer, flags in itertools.product(
            (0, 0x12, 0x1012), (0x2000, 0x4000, 0x400A, 0x4012)
        )
    ]
    cases += [
        dict(kind=kind, translation=position, flags=(flags,))
        for kind, position, flags in itertools.product(
            (6, 11, 13, 15),
            ((0, 0, 0, -1), (-0x80000000, 0x7FFFFFFF, -499, 0x12345678)),
            (0x100, 0x4000),
        )
    ]
    cases += [
        dict(
            kind=kind,
            flags=(0x400A, 0x4000, 0x2100),
            contact_indices=(0, 31, 63),
            distances=(-32769, 0, 32768),
        )
        for kind in (0, 1, 2, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15, 16, 20)
    ]
    cases += [dict(kind=14, action=action) for action in (-32768, -1, 1, 32767)]
    cases += [
        dict(kind=kind, difficulty=difficulty, flags=(0x2000,))
        for kind, difficulty in itertools.product((4, 5), (-1, 0, 1, 2, 3, 4))
    ]
    cases += [dict(count=count) for count in (-32768, -1, 0, 1, 4)]
    cases += [dict(model=model) for model in (-32768, -2, -1)]
    cases += [dict(cell=cell) for cell in (-32768, 0, 32767)]
    cases += [
        dict(slot=slot, contact_count=count)
        for slot, count in itertools.product((-2, -1, 60, 63), (0, 1, -1))
    ]
    cases += [
        dict(kind=kind, flags=(flags,), change=change)
        for kind, flags, change in (
            (5, 0x4000, "player"),
            (11, 0x4000, "fragment"),
            (13, 0x100, "fragment"),
            (6, 0x100, "fragment"),
            (14, 0x4000, "remove"),
            (4, 0x2000, "explosion"),
            (11, 0x4000, "grow"),
            (11, 0x4000, "shrink"),
            (11, 0x4000, "model"),
        )
    ]
    for options in cases:
        try:
            Scene(machines, symbols, **options).step()
        except Exception as error:
            raise ValueError(f"trial contact case failed: {options}") from error
    return len(cases)


def dispatch_checks(machines, symbols):
    cases = [
        dict(
            dispatch=True,
            kind=3,
            count=0,
            flame=flame,
            actor_kind=kind,
            actor_flags=flags,
            flags=(contact,),
        )
        for flame, kind, flags, contact in itertools.product(
            (-2, -1, 59), (0, 2, 3, 16, 255), (0, 0x40), (0, 0x100, 0x2000, 0x6000)
        )
    ]
    cases += [
        dict(
            dispatch=True,
            kind=kind,
            flags=(0x2000, 0x4100),
            contact_indices=(0, 63),
            flame=59,
        )
        for kind in (4, 5, 6, 11, 13, 14, 15)
    ]
    cases += [
        dict(dispatch=True, kind=3, flame=59, flags=(0x2000,), change="burn"),
        dict(dispatch=True, kind=3, change="draw"),
    ]
    for i, options in enumerate(cases):
        try:
            Scene(machines, symbols, **options).step(
                (-0x80000000, -1, 0, 0x7FFFFFFF)[i % 4]
            )
        except Exception as error:
            raise ValueError(f"trial object dispatch case failed: {options}") from error
    return len(cases)


def carried(machines, symbols):
    ticks = 0
    for kind, flags, matched in (
        (4, 0x2000, True),
        (5, 0x2000, True),
        (6, 0x100, True),
        (7, 0x100, False),
        (11, 0x4000, True),
        (13, 0x100, True),
        (14, 0x4000, True),
        (15, 0x4000, True),
    ):
        scene = Scene(
            machines,
            symbols,
            kind=kind,
            flags=(flags,),
            dispatch=True,
            contact_count=0,
            action_match=matched,
        )
        for cycle in range(2):
            for at, val in (
                (OBJECTS + 86, 60),
                (OBJECTS + 104, 0),
                (OBJECTS + 112, 1),
                (OBJECTS + 116, kind),
                (ACTION_DATA + 108, 0),
                (ACTION_DATA + 2 * 112 + 108, 0),
            ):
                half(scene.state, at, val, machines)
            word(scene.state, symbols["ActorCollisions"] + 60 * 48 + 16, 0, machines)
            half(
                scene.state, symbols["ActorCollisions"] + 60 * 48 + 26, 0x1000, machines
            )
            for tick in range(6):
                if tick == 2:
                    word(
                        scene.state,
                        symbols["ActorCollisions"] + 60 * 48 + 16,
                        1,
                        machines,
                    )
                scene.step(16000 + cycle)
                ticks += 1
                consequential = [
                    event[0]
                    for event in scene.events
                    if event[0] in ("rumble", "fragments", "explosion")
                ]
                if bool(consequential) != (tick == 2):
                    raise ValueError(
                        f"trial contact repeated or lost its effect: {kind, cycle, tick}"
                    )
    return ticks


class CleanupState(ExpectedBackground):
    def __init__(self, symbols, addresses, blocks, end):
        base = symbols["MemoryBase"]
        self.symbols, self.events, self.counts, self.changes = (
            symbols,
            [],
            {},
            {},
        )
        self.memory = owned(
            (),
            (
                (base - 8, end - base + 16),
                (symbols["MapDynamicObjectCount"] - 8, 48),
                (symbols["TrialMapObjectModels"] - 8, 48),
                (symbols["LastAllocation"] - 8, 20),
            ),
        )
        self.blocks = [
            [address, words, used] for address, (words, used) in zip(addresses, blocks)
        ]
        for i in range(len(blocks)):
            self.header(i)


def cleanup_checks(machines, symbols):
    base = symbols["MemoryBase"]
    blocks = [(10, True), (20, True), (30, True), (40, False)]
    addresses, at = [], base
    for words, _ in blocks:
        addresses.append(at)
        at += (words + 2) * 4
    a, b, c = (x + 8 for x in addresses[:3])
    cases = [(*p, False) for p in itertools.permutations((a, b, c))]
    cases += [
        (0, 0, 0, False),
        (a, a, a, False),
        (a + 4, b, 0x80178008, False),
        (a, b, c, True),
    ]
    for first, second, third, mutate in cases:
        expected = CleanupState(symbols, addresses, blocks, at)
        word(expected.memory, symbols["LastAllocation"], c)
        for name, pointer in zip(
            ("MapStaticObjects", "MapDynamicObjects", "MapObjectActions"),
            (first, second, third),
        ):
            word(expected.memory, symbols[name], pointer)
        if mutate:
            expected.changes[("free", 0)] = [
                (symbols["MapDynamicObjects"], struct.pack("<I", a))
            ]
            expected.changes[("free", 1)] = [
                (symbols["MapObjectActions"], struct.pack("<I", b))
            ]
        for machine in machines:
            machine.events.clear()
            machine.occurrences.clear()
            machine.mutations = expected.changes
            for address, data in expected.memory.items():
                put(machine, address, bytes(data))
        for _ in range(2):
            for name in ("MapStaticObjects", "MapDynamicObjects", "MapObjectActions"):
                pointer = struct.unpack("<I", peek(expected.memory, symbols[name], 4))[
                    0
                ]
                expected.release(pointer)
            for machine in machines:
                machine.checked_call(symbols["FreeMapObjects"])
                if machine.events != expected.events:
                    raise ValueError("trial object cleanup free order differs")
                expect_layout(
                    machine,
                    [(words, used) for _, words, used in expected.blocks],
                    symbols,
                )
            verify(machines, expected.memory)
    return len(cases)


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    images = {name: verified_images(name, specs) for name in ("trial.exe", MODULE)}
    symbols = bindings()
    for name, value in re.findall(
        r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
        (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
    ):
        if symbols.setdefault(name, int(value, 16)) != int(value, 16):
            raise ValueError(f"conflicting trial/module symbol: {name}")
    symbols.update(RandomSeed=0x800CBE38, MemoryBase=0x800DB000)
    sources = independent_sources(symbols)
    start = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    sources += independent_sources(symbols, MODULE, start_address=start)
    gp = int(specs["trial.exe"]["gp"], 0)
    machines = [
        ContactMachine(image, symbols=symbols, gp=gp) for image in images["trial.exe"]
    ]
    machines.append(
        ContactMachine(images["trial.exe"][1], symbols=symbols, gp=gp, sources=sources)
    )
    for i, machine in enumerate(machines):
        put(machine, int(specs[MODULE]["load"], 0), images[MODULE][i % 2])
    contacts = checks(machines, symbols)
    print(f"Trial contacts: {contacts} owned cases pass", flush=True)
    dispatch = dispatch_checks(machines, symbols)
    ticks = carried(machines, symbols)
    cleanup = cleanup_checks(machines, symbols)
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("trial object boundary totals differ")
    print(
        f"Trial objects: {dispatch} dispatch, {ticks} carried ticks and {cleanup} repeated cleanup cases pass with {len(sources)} independent executable/module units; calls={dict(machines[0].totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
