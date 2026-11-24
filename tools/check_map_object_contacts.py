#!/usr/bin/env python3
"""Compare owned mission-object contacts with JP instructions and rebuilt C.

Collision iteration/removal, action lookup, alert publication, RNG and scalar
trigonometry execute. Rumble, sound, effect/item creation and terrain queries are
observed boundaries. These checks establish CPU behavior, not ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_idle import next_random
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_actor_thinking import SEED, ThinkingMachine
from check_collision_iterator import ALLOCATE, CURSOR, DISTANCE, ITERATOR
from check_effect_pool import patch, verify, word
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import put
from check_map_models import owned
from check_map_objects import ACTIONS, COUNT, DIMENSIONS, DYNAMIC, MODELS, number
from check_sprite_spawns import half
from check_water_effects import peek

CONTACTS, FIND = 0x8004E124, 0x8005E110
RUMBLE, SOUND, ALERT = 0x8001FCBC, 0x8001ECB4, 0x80031684
FRAGMENTS, EXPLOSION, DROP, TERRAIN, RANDOM = (
    0x80045A84,
    0x8003EC74,
    0x8005B774,
    0x8002D960,
    0x8007FA40,
)
FRAGMENT_BOUNDS, CELL_SLOTS, PLAYER, LAST_NODE = (
    0x800C6118,
    0x8008EB50,
    0x8008E9C4,
    0x8008E80C,
)
NOTICE, ALERT_TIMER, DIFFICULTY, ALERT_DURATIONS = (
    0x800C3D58,
    0x8008E82C,
    0x8008E82E,
    0x8008E840,
)
OBJECTS, OTHER_OBJECTS, ACTION_DATA = 0x80140008, 0x80150008, 0x80160008
MODEL_DATA, BOUNDS, ACTORS, POSITIONS, EFFECT, NODE = (
    0x80170008,
    0x80171008,
    0x80172008,
    0x80173008,
    0x80174008,
    0x80175008,
)
CELLS, DRAFT, LOOKUP_DRAFT = 0x80120008, 0x801A0000, 0x801B0000
GP = (
    "MapDynamicObjects",
    "MapDynamicObjectCount",
    "MapObjectActions",
    "MapObjectModels",
    "MapObjectDimensions",
)


class ContactMachine(ThinkingMachine):
    def __init__(self, image, drafts=()):
        super().__init__(image)
        self.events, self.mutations, self.occurrences = [], {}, Counter()
        self.node = NODE
        self.drafts = dict(drafts)
        for entry, (destination, code) in self.drafts.items():
            put(self, destination, code)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        for entry in (
            ITERATOR,
            ALLOCATE,
            FIND,
            RUMBLE,
            SOUND,
            ALERT,
            FRAGMENTS,
            EXPLOSION,
            DROP,
            TERRAIN,
            RANDOM,
            SIN,
            COS,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.drafts[address][0])

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address in (ITERATOR, ALLOCATE):
            event = (
                "query" if address == ITERATOR else "remove",
                args[0],
                short(args[1]),
            )
        elif address == FIND:
            event = ("find", short(args[0]), short(args[1]))
        elif address == RUMBLE:
            event = ("rumble", args[0], short(args[1]), short(args[2]))
        elif address == SOUND:
            event = ("sound", args[0], short(args[1]), read(self, args[0], "<4i"))
        elif address == ALERT:
            event = ("alert", short(args[0]), args[1], read(self, args[1], "<4i"))
        elif address == FRAGMENTS:
            event = (
                "fragments",
                args[0],
                read(self, args[1], "<8i"),
                read(self, args[2], "<4i"),
                short(args[3]),
                short(read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<I")[0]),
            )
        elif address == EXPLOSION:
            event = ("explosion", args[0], signed(args[1]), read(self, args[0], "<4i"))
        elif address == DROP:
            event = (
                "drop",
                args[0],
                args[1],
                short(args[2]),
                read(self, args[1], "<4i"),
            )
        elif address == TERRAIN:
            event = ("terrain", *map(signed, args[:3]), short(args[3]))
        elif address == RANDOM:
            event = ("random", read(self, SEED, "<I")[0])
        else:
            event = ("trig", address, signed(args[0]))
        self.events.append(event)
        occurrence = (event[0], self.occurrences[event[0]])
        self.occurrences[event[0]] += 1
        for target, contents in self.mutations.get(occurrence, ()):
            put(self, target, contents)
        if address == FRAGMENTS:
            put(self, EFFECT, bytes(4))
        elif address == TERRAIN:
            put(self, LAST_NODE, struct.pack("<I", self.node))
        if address in (RUMBLE, SOUND, FRAGMENTS, EXPLOSION, DROP, TERRAIN):
            cpu.reg_write(
                mips.UC_MIPS_REG_V0, EFFECT if address == FRAGMENTS else 12345
            )
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def contact_case(
    machines,
    math,
    *,
    kind=11,
    flags=(0x4000,),
    object_index=0,
    count=None,
    model=1,
    cell=-1,
    cell_flags=0,
    slot=60,
    contact_count=1,
    action=0,
    action_state=0x1234,
    action_count=3,
    action_match=True,
    player=True,
    targets=(1, 2),
    target_kinds=(1, 2),
    target_angles=(0, 1),
    distances=(1, 0, -1),
    dimensions=(300, 700, 1200),
    angle=317,
    seed=1,
    terrain_material=0xA1B5,
    node=True,
    outer_flags=0x1234,
    contact_indices=None,
    change=None,
):
    if count is None:
        count = object_index + 1
    kind, count, cell, slot, model, angle = map(
        short, (kind, count, cell, slot, model, angle)
    )
    expected = owned(
        (),
        (
            (OBJECTS - 8, 256 * 120 + 16),
            (OTHER_OBJECTS - 8, 256 * 120 + 16),
            (ACTION_DATA - 8, 256 * 112 + 16),
            (MODEL_DATA - 8, 32),
            (BOUNDS - 8, 52),
            (ACTORS - 8, 736),
            (POSITIONS - 8, 80),
            (EFFECT - 8, 40),
            (NODE - 8, 32),
            (CELLS - 65536 - 8, 131088),
            (COUNT - 8, 48),
            (CELL_SLOTS - 8, 20),
            (PLAYER - 8, 20),
            (LAST_NODE - 8, 76),
            (CURSOR - 8, 36),
            (COLLISIONS - 64 * 48 - 8, 128 * 48 + 16),
            (FRAGMENT_BOUNDS - 8, 48),
            (NOTICE - 8, 32),
            (SEED - 8, 20),
        ),
    )
    word(expected, DYNAMIC, OBJECTS)
    word(expected, ACTIONS, ACTION_DATA)
    word(expected, MODELS, MODEL_DATA)
    word(expected, DIMENSIONS, BOUNDS)
    word(expected, CELL_SLOTS, CELLS)
    word(expected, PLAYER, ACTORS if player else ACTORS + 360)
    word(expected, SEED, seed)
    word(expected, LAST_NODE, 0)
    half(expected, COUNT + 2, count)
    half(expected, COUNT + 6, action_count)
    half(expected, COLLISION_COUNT, 0)
    half(expected, CURSOR, 17)
    half(expected, DIFFICULTY, 2)
    patch(expected, ALERT_DURATIONS, struct.pack("<3h", 300, 700, 1200))
    half(expected, NODE + 12, terrain_material)
    half(expected, CELLS + cell * 2, cell_flags)
    patch(expected, MODEL_DATA, struct.pack("<3I", 0x80178008, 0x80178108, 0x80178208))
    patch(
        expected, BOUNDS + 12, struct.pack("<6h", 17, -23, 31, *map(short, dimensions))
    )
    for index in range(256):
        for base in (OBJECTS, OTHER_OBJECTS):
            obj = base + index * 120
            half(expected, obj + 86, 61 if index == targets[0] else 62)
            patch(
                expected,
                obj + 24,
                struct.pack("<4i", 10000 + index, -20000, 30000, -12345),
            )
            patch(
                expected,
                obj + 88,
                struct.pack("<4i", 12345, -23456, 34567 + index, 0x12345678),
            )
            half(expected, obj + 104, action)
            half(expected, obj + 112, -1)
            half(expected, obj + 114, angle)
            half(expected, obj + 116, 3)
            half(expected, obj + 118, cell)
        row = ACTION_DATA + index * 112
        patch(expected, row + 104, struct.pack("<3h", -9, -7, short(action_state)))
    for target, target_kind, yaw in zip(targets, target_kinds, target_angles):
        for base in (OBJECTS, OTHER_OBJECTS):
            half(expected, base + target * 120 + 116, target_kind)
            half(expected, base + target * 120 + 114, yaw)
    for base in (OBJECTS, OTHER_OBJECTS):
        obj = base + object_index * 120
        half(expected, obj + 86, slot)
        half(expected, obj + 112, model)
        half(expected, obj + 114, angle)
        half(expected, obj + 116, kind)
    half(expected, ACTION_DATA + action * 112 + 106, targets[0] | targets[1] << 8)
    if action_match:
        patch(
            expected,
            ACTION_DATA + 2 * 112 + 104,
            struct.pack("<2h", kind, object_index),
        )
    for index in range(2):
        word(expected, ACTORS + index * 360 + 44, POSITIONS + index * 32)
        patch(
            expected,
            POSITIONS + index * 32,
            struct.pack("<4i", -1000 + index, 2000, -3000, 4444),
        )
    for index in range(-64, 64):
        record = COLLISIONS + index * 48
        patch(expected, record + 4, struct.pack("<4i", 100, -200, 300, 0))
        half(expected, record + 26, outer_flags if index == object_index else 0x1000)
        word(expected, record + 36, ACTORS)
        patch(expected, record + 40, bytes(8))
    if contact_indices is None:
        contact_indices = tuple(range(3, 3 + len(flags)))
    mask = 0
    for index, contact_flags in zip(contact_indices, flags):
        mask |= 1 << index
        record = COLLISIONS + index * 48
        half(expected, record + 26, contact_flags)
        patch(
            expected,
            record + 4,
            struct.pack(
                "<3i", *[signed(a + b) for a, b in zip((100, -200, 300), distances)]
            ),
        )
    record = COLLISIONS + slot * 48
    word(expected, record + 16, contact_count)
    patch(expected, record + 40, struct.pack("<Q", mask))
    mutations = {}
    object_address = OBJECTS + object_index * 120
    if change == "player":
        mutations[("rumble", 0)] = [(ACTORS + 44, struct.pack("<I", POSITIONS + 32))]
        mutations[("sound", 0)] = [(PLAYER, struct.pack("<I", ACTORS + 360))]
    elif change == "fragment":
        mutations[("fragments", 0)] = [
            (DYNAMIC, struct.pack("<I", OTHER_OBJECTS)),
            (OTHER_OBJECTS + object_index * 120 + 116, struct.pack("<h", 11)),
            (OTHER_OBJECTS + object_index * 120 + 86, struct.pack("<h", -1)),
        ]
    elif change == "rotation":
        mutations[("trig", 0)] = [(object_address + 114, struct.pack("<h", -32768))]
        mutations[("trig", 1)] = [(DYNAMIC, struct.pack("<I", OTHER_OBJECTS))]
    elif change == "remove":
        mutations[("remove", 0)] = [
            (
                COLLISIONS + contact_indices[0] * 48 + 36,
                struct.pack("<I", ACTORS + 360),
            ),
            (DYNAMIC, struct.pack("<I", OTHER_OBJECTS)),
            (OTHER_OBJECTS + object_index * 120 + 86, struct.pack("<h", -1)),
        ]
    elif change == "explosion":
        mutations[("explosion", 0)] = [(DYNAMIC, struct.pack("<I", OTHER_OBJECTS))]
    elif change == "grow":
        mutations[("query", 0)] = [(COUNT + 2, struct.pack("<h", count + 2))]
    elif change == "shrink":
        mutations[("query", 0)] = [(COUNT + 2, struct.pack("<h", 0))]
    for machine in machines:
        machine.events.clear()
        machine.random.clear()
        machine.occurrences.clear()
        machine.mutations = mutations
        machine.node = NODE if node else 0
        for address, contents in expected.items():
            put(machine, address, bytes(contents))
    events, occurrences = [], Counter()

    def emit(event):
        events.append(event)
        occurrence = (event[0], occurrences[event[0]])
        occurrences[event[0]] += 1
        for address, contents in mutations.get(occurrence, ()):
            patch(expected, address, contents)

    def scalar(address, fmt="<h"):
        return number(expected, address, fmt)

    def vector(address, count=4):
        return struct.unpack(f"<{count}i", peek(expected, address, count * 4))

    def obj(index):
        return scalar(DYNAMIC, "<I") + index * 120

    def flags_at(index):
        return scalar(COLLISIONS + index * 48 + 26, "<H")

    def owner(index):
        return scalar(COLLISIONS + index * 48 + 36, "<I")

    def action_row(index):
        return scalar(ACTIONS, "<I") + scalar(obj(index) + 104) * 112

    def activate(index):
        row = action_row(index)
        if not scalar(row + 108, "<H") & 0x8000:
            half(expected, row + 108, 0x8000)

    def remove(index):
        address = obj(index)
        emit(("remove", address, 0))
        active_slot = scalar(address + 86)
        if active_slot >= 0:
            half(
                expected,
                COLLISIONS + active_slot * 48 + 26,
                flags_at(active_slot) | 0x400,
            )
            half(expected, address + 86, -1)

    def sound(position, sound_id):
        emit(("sound", position, sound_id, vector(position)))

    def alert(position):
        emit(("alert", 3, position, vector(position)))
        difficulty = scalar(DIFFICULTY)
        half(expected, ALERT_TIMER, scalar(ALERT_DURATIONS + (difficulty - 1) * 2))
        patch(expected, NOTICE, peek(expected, position, 16))
        word(expected, NOTICE + 12, 1)

    def fragment_area(index, sword):
        patch(expected, FRAGMENT_BOUNDS, peek(expected, obj(index) + 24, 16))
        if sword:
            bounds = scalar(DIMENSIONS, "<I") + scalar(obj(index) + 112) * 12
            for axis, offset in ((0, 8), (2, 10), (1, 6)):
                radius = scalar(bounds + offset)
                word(
                    expected,
                    FRAGMENT_BOUNDS + axis * 4,
                    vector(FRAGMENT_BOUNDS)[axis] - radius,
                )
                word(expected, FRAGMENT_BOUNDS + 16 + axis * 4, radius * 2)
        else:
            patch(expected, FRAGMENT_BOUNDS + 16, bytes(12))

    def fragments(index, sword):
        model_pointer = scalar(
            scalar(MODELS, "<I") + scalar(obj(index) + 112) * 4, "<I"
        )
        emit(
            (
                "fragments",
                model_pointer,
                vector(FRAGMENT_BOUNDS, 8),
                (0, -512, 0, 0),
                10 if sword else 180,
                7 if sword else 10,
            )
        )
        word(expected, EFFECT, 45 if sword else 0)

    def destroy(index):
        half(expected, obj(index) + 112, -1)
        half(expected, obj(index) + 116, -1)

    def random():
        emit(("random", scalar(SEED, "<I")))
        new_seed, value = next_random(scalar(SEED, "<I"))
        word(expected, SEED, new_seed)
        return value

    def trig(entry, angle):
        emit(("trig", entry, angle))
        return signed(math.call(entry, angle))

    index = 0
    while index < scalar(COUNT + 2):
        address = obj(index)
        active_slot = scalar(address + 86)
        if (
            scalar(address + 112) < 0
            or scalar(scalar(CELL_SLOTS, "<I") + scalar(address + 118) * 2, "<H")
            & 0xF000
            or not scalar(COLLISIONS + active_slot * 48 + 16, "<i")
        ):
            index += 1
            continue
        emit(("query", 0, 0))
        half(expected, CURSOR, -1)
        while True:
            emit(("query", obj(index), -1))
            active_slot = scalar(obj(index) + 86)
            if active_slot < 0:
                break
            body = COLLISIONS + active_slot * 48
            if not scalar(body + 16, "<i"):
                break
            bits = scalar(body + 40, "<Q")
            contact = scalar(CURSOR) + 1
            while contact < 64 and not bits >> contact & 1:
                contact += 1
            half(expected, CURSOR, contact)
            if contact >= 64:
                break
            origin, other = vector(body + 4), vector(COLLISIONS + contact * 48 + 4)
            for axis in range(3):
                half(expected, DISTANCE + axis * 2, other[axis] - origin[axis])
            current_kind = scalar(obj(index) + 116)
            contact_flags = flags_at(contact)
            sword = bool(contact_flags & 0x4000) and not contact_flags & 0x3F
            if current_kind == 0 and contact_flags & 0x2000:
                remove(index)
                half(expected, obj(index) + 116, -1)
                activate(index)
                bounds = scalar(DIMENSIONS, "<I") + scalar(obj(index) + 112) * 12
                extent = max(scalar(bounds + 8), scalar(bounds + 10)) * 2
                extent = (abs(extent) // 25) * (-1 if extent < 0 else 1)
                for entry, offset in ((SIN, 104), (COS, 106)):
                    value = trig(entry, scalar(obj(index) + 114) + 1024)
                    half(expected, obj(index) + offset, ((-value >> 7) * extent) >> 5)
            elif current_kind in (1, 2) and contact_flags & 0x2000:
                packed = scalar(action_row(index) + 106, "<H")
                for target, reversed_direction in (
                    (packed & 255, False),
                    (packed >> 8, True),
                ):
                    if scalar(obj(target) + 116) not in (1, 2):
                        continue
                    remove(target)
                    half(expected, obj(target) + 116, -1)
                    direction = scalar(
                        DISTANCE + (4 if scalar(obj(target) + 114) == 0 else 0)
                    )
                    half(
                        expected,
                        obj(target) + 106,
                        32 if (direction > 0) != reversed_direction else -32,
                    )
                activate(index)
            elif current_kind == 4 and (
                contact_flags & 0x2000
                or (
                    contact_flags & 0x4000
                    and contact_flags & 0x3F != 10
                    and flags_at(index) & 0x3F != 18
                )
            ):
                position = obj(index) + 24
                emit(("explosion", position, 0, vector(position)))
                destroy(index)
                half(expected, COLLISIONS + scalar(obj(index) + 86) * 48 + 26, 0x5007)
                alert(obj(index) + 88)
            elif current_kind == 5:
                if (
                    owner(contact) == scalar(PLAYER, "<I")
                    and all(
                        contact_flags & mask != mask for mask in (10, 14, 18, 25, 28)
                    )
                    and not scalar(action_row(index) + 108, "<H") & 0x8000
                ):
                    activate(index)
                    emit(("rumble", owner(contact), 1, 3))
                    sound(scalar(scalar(PLAYER, "<I") + 44, "<I"), 0x3E)
                    alert(scalar(scalar(PLAYER, "<I") + 44, "<I"))
            elif current_kind in (6, 7) and contact_flags & 0x100:
                remove(index)
                fragment_area(index, False)
                fragments(index, False)
                action_kind = scalar(obj(index) + 116)
                emit(("find", action_kind, short(index)))
                action_index = 0
                action_limit = scalar(COUNT + 6)
                while action_index < action_limit:
                    row = scalar(ACTIONS, "<I") + action_index * 112
                    if scalar(row + 104) == action_kind and scalar(row + 106) == short(
                        index
                    ):
                        break
                    action_index += 1
                if action_index == action_limit:
                    action_index = -1
                if action_index < 0:
                    destroy(index)
                else:
                    half(
                        expected,
                        scalar(ACTIONS, "<I") + action_index * 112 + 108,
                        0x8032,
                    )
            elif current_kind == 14 and scalar(obj(index) + 104) == 0 and sword:
                emit(("rumble", owner(contact), 2, 1))
                sound(obj(index) + 88, 0x38)
                remove(index)
                word(expected, obj(index) + 108, owner(contact))
                half(expected, obj(index) + 104, 1)
            elif current_kind in (10, 11, 12, 13, 15, 16, 20):
                if current_kind == 20 and scalar(obj(index) + 104) != 0:
                    continue
                sword = sword and current_kind != 10
                if not sword and not contact_flags & 0x100:
                    continue
                if sword:
                    emit(("rumble", owner(contact), 2, 1))
                remove(index)
                fragment_area(index, sword)
                if sword or current_kind == 20:
                    sound(obj(index) + 88, 0x38)
                fragments(index, sword)
                half(expected, obj(index) + 112, -1)
                if current_kind in (11, 15):
                    if scalar(obj(index) + 116) == 11 or random() % 3 == 0:
                        position = obj(index) + 24
                        emit(("drop", 0, position, 1, vector(position)))
                half(expected, obj(index) + 116, -1)
                if current_kind == 20:
                    position = vector(obj(index) + 88)
                    emit(
                        (
                            "terrain",
                            position[0],
                            signed(position[1] - 10),
                            position[2],
                            2,
                        )
                    )
                    word(expected, LAST_NODE, NODE if node else 0)
                    if node and scalar(NODE + 12, "<H") & 0xF00 == 0x100:
                        half(expected, NODE + 12, scalar(NODE + 12, "<H") & 0xF0FF)
        index += 1
    for machine in machines:
        machine.checked_call(CONTACTS)
        if machine.events != events:
            for index, (actual, wanted) in enumerate(
                itertools.zip_longest(machine.events, events)
            ):
                if actual != wanted:
                    raise ValueError(
                        f"contact event {index} differs: {actual} != {wanted}"
                    )
        verify([machine], expected)


def check_contacts(machines, math):
    cases = [
        dict(kind=kind, flags=(flags,))
        for kind in (-32768, -1, *range(25), 32767)
        for flags in (0, 0x100, 0x2000, 0x4000, 0x4100, 0x400A, 0x4012, 0x4001)
    ]
    cases += [
        dict(kind=5, flags=(0x4000 | flags,), player=player, action_state=state)
        for flags, player, state in itertools.product(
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
        dict(
            kind=kind,
            flags=(0x2000,),
            targets=targets,
            target_angles=angles,
            distances=distance,
        )
        for kind, targets, angles, distance in itertools.product(
            (1, 2),
            ((1, 2), (2, 1), (1, 1), (0, 2), (255, 128)),
            ((0, 1), (1, 0)),
            ((1, 0, -1), (0, 0, 0), (-32769, 0, 32768)),
        )
    ]
    cases += [
        dict(
            kind=0,
            flags=(0x2000,),
            angle=angle,
            dimensions=dimensions,
            action_state=state,
        )
        for angle, dimensions, state in itertools.product(
            (-32768, -1025, 0, 1024, 32767),
            ((300, 700, 1200), (-32768, -32768, -30000), (32767, 32767, -1), (0, 0, 0)),
            (0x1234, 0x8001),
        )
    ]
    cases += [
        dict(kind=15, seed=seed, flags=(flags,))
        for seed, flags in itertools.product(range(12), (0x4000, 0x100))
    ]
    cases += [
        dict(kind=kind, dimensions=dimensions, flags=(flags,))
        for kind, dimensions, flags in itertools.product(
            (11, 12, 13, 15, 16, 20),
            ((-32768, -32768, 32767), (0, 0, 0)),
            (0x4000, 0x100),
        )
    ]
    cases += [
        dict(kind=20, terrain_material=material, node=node, flags=(flags,))
        for material, node, flags in itertools.product(
            (0, 0xFF, 0x100, 0x1FF, 0x200, 0xA1B5, 0xFFFF),
            (False, True),
            (0x4000, 0x100),
        )
    ]
    cases += [
        dict(kind=4, object_index=2, outer_flags=outer, flags=(flags,))
        for outer, flags in itertools.product(
            (0, 0x12, 0x1012), (0x2000, 0x4000, 0x400A, 0x4012)
        )
    ]
    cases += [
        dict(kind=kind, flags=(0x4000,), action=action)
        for kind, action in itertools.product((14, 20), (-1, 1, 2))
    ]
    cases += [
        dict(kind=kind, flags=(0x400A, 0x4000, 0x2100), contact_indices=(0, 31, 63))
        for kind in (0, 1, 4, 5, 6, 11, 14, 15, 20)
    ]
    cases += [dict(count=count) for count in (-32768, -1, 0, 1, 4)]
    cases += [dict(model=model) for model in (-32768, -2, -1)]
    cases += [
        dict(cell=cell, cell_flags=flags)
        for cell, flags in itertools.product(
            (-32768, -1, 0, 32767), (0, 0xFFF, 0x1000, 0x2000, 0x4000, 0x8000)
        )
    ]
    cases += [
        dict(slot=slot, contact_count=count)
        for slot, count in itertools.product((-2, -1, 60, 63), (0, 1, -1))
    ]
    cases += [
        dict(kind=kind, flags=(flags,), change=change)
        for kind, flags, change in (
            (5, 0x4000, "player"),
            (11, 0x4000, "fragment"),
            (15, 0x100, "fragment"),
            (20, 0x4000, "fragment"),
            (6, 0x100, "fragment"),
            (0, 0x2000, "rotation"),
            (14, 0x4000, "remove"),
            (4, 0x2000, "explosion"),
            (11, 0x4000, "grow"),
            (11, 0x4000, "shrink"),
        )
    ]
    for options in cases:
        try:
            contact_case(machines, math, **options)
        except Exception as error:
            raise ValueError(f"object contact case failed: {options}") from error
    return len(cases)


LOOKUP_SYMBOLS = {
    "MapObjectActionCount": COUNT + 6,
    "MapObjectActions": ACTIONS,
    "FindMapObjectAction": FIND,
}


def check_lookup(machines, *, symbols=LOOKUP_SYMBOLS):
    cases = 0
    for count, kind, target in itertools.product(
        (-32768, -1, 0, 1, 2, 3, 256, 65536, 65539),
        (-32768, -1, 0, 7, 65543),
        (-32768, -1, 0, 255, 65535),
    ):
        expected = owned(
            (),
            (
                (ACTION_DATA - 8, 256 * 112 + 16),
                (symbols["MapObjectActionCount"] - 14, 48),
            ),
        )
        half(expected, symbols["MapObjectActionCount"], count)
        word(expected, symbols["MapObjectActions"], ACTION_DATA)
        rows = [(-32768, 255), (7, -1), (7, -1), (-1, -32768)] + [(0, 0)] * 252
        for i, pair in enumerate(rows):
            patch(expected, ACTION_DATA + i * 112 + 104, struct.pack("<2h", *pair))
        limit = short(count)
        matches = [
            i for i in range(max(0, limit)) if rows[i] == (short(kind), short(target))
        ]
        result = matches[0] if matches else (-1 if limit >= 0 else 0)
        for machine in machines:
            machine.events.clear()
            machine.mutations = {}
            for address, contents in expected.items():
                put(machine, address, bytes(contents))
            if (
                signed(
                    machine.checked_call(symbols["FindMapObjectAction"], kind, target)
                )
                != result
            ):
                raise ValueError(f"action lookup differs: {count, kind, target}")
            verify([machine], expected)
        cases += 1
    return cases


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("run the exact GAME.EXE build before contact checks")
    contacts = compile_fixture(
        ROOT / "src/game.exe/map_object_contacts.c", DRAFT, GP, DRAFT + 0x8000
    )
    lookup = compile_fixture(
        ROOT / "src/game.exe/map_object_find_action.c", LOOKUP_DRAFT
    )
    machines = [
        ContactMachine(original),
        ContactMachine(rebuilt),
        ContactMachine(
            rebuilt, ((CONTACTS, (DRAFT, contacts)), (FIND, (LOOKUP_DRAFT, lookup)))
        ),
    ]
    count = check_contacts(machines, ThinkingMachine(original))
    lookups = check_lookup(machines)
    print(
        f"Map-object contacts: {count} owned contact and {lookups} lookup cases pass retail/rebuilt/independently linked C"
    )


if __name__ == "__main__":
    main()
