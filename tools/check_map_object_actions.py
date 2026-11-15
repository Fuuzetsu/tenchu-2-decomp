#!/usr/bin/env python3
"""Check mission-object action timers, doors, terrain collapse and rolling.

Reuses the owned contact fixture and real alert publication. Terrain replies,
rumble, sound and fragment construction are supplied/observed boundaries. This
is scalar CPU/state evidence, not GPU effects, collision play or ordinary inputs.
"""

from collections import Counter
import hashlib
import itertools
import json
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISIONS
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_map_models import owned
from check_map_object_contacts import (
    ACTION_DATA,
    ACTORS,
    ALERT_DURATIONS,
    ALERT_TIMER,
    DIFFICULTY,
    EFFECT,
    LAST_NODE,
    MODEL_DATA,
    NODE,
    NOTICE,
    OBJECTS,
    OTHER_OBJECTS,
    TERRAIN,
    ContactMachine,
)
from check_map_objects import ACTIONS, COUNT, DYNAMIC, MODELS, number
from check_sprite_spawns import half
from check_water_effects import peek

UPDATE, DRAFT, CURRENT_NODE = 0x8005D78C, 0x801A0000, 0x8008E810
FRAGMENT_BOUNDS, OTHER_ACTIONS, CAPACITY = 0x800C6A30, 0x80180008, 260


class ActionMachine(ContactMachine):
    def __init__(self, image, code=None):
        super().__init__(image, () if code is None else ((UPDATE, (DRAFT, code)),))
        self.heights, self.nodes, self.probes = (750,), (NODE,), 0

    def boundary(self, cpu, address, size, data):
        if address != TERRAIN:
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        event = ("terrain", *map(signed, args[:3]), short(args[3]))
        self.events.append(event)
        occurrence = ("terrain", self.occurrences["terrain"])
        self.occurrences["terrain"] += 1
        for target, contents in self.mutations.get(occurrence, ()):
            put(self, target, contents)
        put(
            self,
            CURRENT_NODE,
            struct.pack("<I", self.nodes[self.probes % len(self.nodes)]),
        )
        cpu.reg_write(
            mips.UC_MIPS_REG_V0,
            self.heights[self.probes % len(self.heights)] & 0xFFFFFFFF,
        )
        self.probes += 1
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedActions:
    def __init__(self, state, mutations, heights, nodes):
        self.state, self.mutations, self.heights, self.nodes = (
            state,
            mutations,
            heights,
            nodes,
        )
        self.events, self.occurrences, self.probes = [], Counter(), 0

    def value(self, address, fmt="<h"):
        return number(self.state, address, fmt)

    def vector(self, address):
        return struct.unpack("<4i", peek(self.state, address, 16))

    def emit(self, event):
        self.events.append(event)
        occurrence = (event[0], self.occurrences[event[0]])
        self.occurrences[event[0]] += 1
        for address, contents in self.mutations.get(occurrence, ()):
            patch(self.state, address, contents)

    def object(self, target):
        return self.value(DYNAMIC, "<I") + target * 120

    def action(self, index):
        return self.value(ACTIONS, "<I") + index * 112

    def sound(self, target, code):
        position = self.object(target) + 88
        self.emit(("sound", position, code, self.vector(position)))

    def terrain(self, point):
        self.emit(("terrain", *map(signed, point), 2))
        height = signed(self.heights[self.probes % len(self.heights)])
        word(self.state, CURRENT_NODE, self.nodes[self.probes % len(self.nodes)])
        self.probes += 1
        return height

    def area(self, target, collapse):
        patch(
            self.state, FRAGMENT_BOUNDS, peek(self.state, self.object(target) + 24, 16)
        )
        if collapse:
            patch(self.state, FRAGMENT_BOUNDS + 16, struct.pack("<3i", 2000, 100, 2000))
            for offset, delta in ((0, -1000), (8, -1000), (4, 1000)):
                word(
                    self.state,
                    FRAGMENT_BOUNDS + offset,
                    self.value(FRAGMENT_BOUNDS + offset, "<i") + delta,
                )
        else:
            patch(self.state, FRAGMENT_BOUNDS + 16, struct.pack("<3i", 0, -1500, 0))

    def fragments(self, target, collapse):
        model = self.value(
            self.value(MODELS, "<I") + self.value(self.object(target) + 112) * 4, "<I"
        )
        self.emit(
            (
                "fragments",
                model,
                struct.unpack("<8i", peek(self.state, FRAGMENT_BOUNDS, 32)),
                (0, -128 if collapse else -512, 0, 0),
                10 if collapse else 180,
                15 if collapse else 10,
            )
        )
        word(self.state, EFFECT, 0)

    def deactivate(self, index, target):
        half(self.state, self.action(index) + 108, 0)
        half(self.state, self.object(target) + 112, -1)
        half(self.state, self.object(target) + 116, -1)

    def update(self):
        state, value = self.state, self.value
        i = 0
        while i < value(COUNT + 6):
            row = self.action(i)
            age, kind = value(row + 108), value(row + 104)
            if age & 0x8000:
                if kind in (0, 1, 2, 5, 10, 11, 12, 13, 14, 15):
                    age = short(age + 1)
                    limit = (
                        25
                        if kind == 0
                        else 32
                        if kind in (1, 2)
                        else 60
                        if kind == 5
                        else 150
                        if kind < 14
                        else 300
                    )
                    half(state, row + 108, 0 if age & 0x7FFF > limit else age)
                    if kind == 0:
                        target = self.object(value(self.action(i) + 106))
                        word(
                            state,
                            target + 88,
                            value(target + 88, "<i") + value(target + 104),
                        )
                        word(
                            state,
                            target + 96,
                            value(target + 96, "<i") + value(target + 106),
                        )
                    elif kind in (1, 2):
                        packed = value(self.action(i) + 106, "<H")
                        first, second = packed & 255, packed >> 8
                        for target in (first, second):
                            object = self.object(target)
                            if value(object + 104) == i:
                                half(
                                    state,
                                    object + 114,
                                    (value(object + 114) + value(object + 106)) & 4095,
                                )
                        if value(self.action(i) + 108) & 0x7FFF == 1:
                            self.sound(first, 0x28)
                elif kind in (6, 7):
                    half(state, row + 108, (age + 1) & 0x7FFF)
                    target = value(row + 106)
                    self.emit(("rumble", value(self.object(target) + 108, "<I"), 2, 1))
                    if kind == 7:
                        point = list(self.vector(self.object(target) + 88)[:3])
                        point[1] = signed(point[1] - 500)
                        self.terrain(point)
                        node = value(CURRENT_NODE, "<I")
                        if node:
                            half(state, node, value(node) + 2)
                        word(
                            state,
                            self.object(target) + 92,
                            value(self.object(target) + 92, "<i") + 20,
                        )
                    self.sound(target, 0x3C)
                    limit = 30 if kind == 6 else 40
                    if value(self.action(i) + 108) > limit:
                        if value(self.action(i) + 108) == limit + 1:
                            self.area(target, True)
                            if kind == 7:
                                self.sound(target, 0x38)
                            self.fragments(target, True)
                        if kind == 6:
                            self.sound(target, 0x38)
                            point = list(self.vector(self.object(target) + 88)[:3])
                            point[1] = signed(point[1] - 500)
                            self.terrain(point)
                        node = value(CURRENT_NODE, "<I")
                        if node:
                            if kind == 7:
                                half(state, node, 0)
                            half(state, node + 14, 0)
                            half(state, node + 12, (value(COUNT + 6) & 255) | 0x4400)
                        self.deactivate(i, target)
                elif kind == 9:
                    target = value(row + 106)
                    position = self.vector(self.object(target) + 88)
                    offset = self.vector(row + 88)
                    height = self.terrain(
                        (position[0] + offset[0], position[1], position[2] + offset[2])
                    )
                    if height == -2147483648 or signed(height - 250) < value(
                        self.object(target) + 92, "<i"
                    ):
                        half(state, self.action(i) + 108, 0)
                        slot = value(self.object(target) + 86)
                        if slot != -1:
                            half(state, COLLISIONS + slot * 48 + 26, 0x1000)
                        self.sound(target, 0x33)
                        self.area(target, False)
                        self.fragments(target, False)
                        self.deactivate(i, target)
                        position = self.object(target) + 88
                        self.emit(("alert", 3, position, self.vector(position)))
                        half(
                            state,
                            ALERT_TIMER,
                            value(ALERT_DURATIONS + (value(DIFFICULTY) - 1) * 2),
                        )
                        patch(state, NOTICE, peek(state, position, 16))
                        word(state, NOTICE + 12, 1)
                    else:
                        slot = value(self.object(target) + 86)
                        if slot != -1:
                            half(state, COLLISIONS + slot * 48 + 26, 0x501D)
                        action, object = self.action(i), self.object(target)
                        x, z = value(action + 88, "<i"), value(action + 96, "<i")
                        difference = signed(
                            height - signed(value(object + 92, "<i") + 500)
                        )
                        if signed(abs(difference)) > 150:
                            height = signed(value(object + 92, "<i") + 750)
                            x, z = x >> 1, z >> 1
                        word(state, object + 92, height - 500)
                        for offset, delta in ((88, x), (96, z), (100, 113), (24, x)):
                            word(
                                state,
                                object + offset,
                                value(object + offset, "<i") + delta,
                            )
                        word(state, object + 28, height)
                        word(state, object + 32, value(object + 32, "<i") + z)
                        word(state, object, 0)
                        if value(action + 108) & 15 == 0:
                            self.sound(target, 0x37)
                        half(
                            state, self.action(i) + 108, value(self.action(i) + 108) + 1
                        )
            i += 1


def action_case(
    machines,
    *,
    kind=9,
    phase=0x8000,
    target=0,
    row_index=0,
    count=None,
    object_action=None,
    object_state=-32,
    yaw=4095,
    slot=0,
    position=(100, 0, -200),
    step=(33, 123, -31),
    pad=0x7FFFFFFF,
    heights=(750,),
    node=True,
    node_y=32767,
    difficulty=3,
    change=None,
    ticks=1,
    reactivate=False,
):
    if count is None:
        count = row_index + 1
    expected = owned(
        (),
        (
            (OBJECTS - 128, 256 * 120 + 136),
            (OTHER_OBJECTS - 128, 256 * 120 + 136),
            (ACTION_DATA - 8, CAPACITY * 112 + 16),
            (OTHER_ACTIONS - 8, CAPACITY * 112 + 16),
            (MODEL_DATA - 8, 32),
            (ACTORS - 8, 376),
            (EFFECT - 8, 40),
            (NODE - 8, 80),
            (COUNT - 8, 48),
            (LAST_NODE - 8, 76),
            (COLLISIONS - 64 * 48 - 8, 128 * 48 + 16),
            (FRAGMENT_BOUNDS - 8, 48),
            (NOTICE - 8, 32),
        ),
    )
    word(expected, DYNAMIC, OBJECTS)
    word(expected, ACTIONS, ACTION_DATA)
    word(expected, MODELS, MODEL_DATA)
    for i in range(3):
        word(expected, MODEL_DATA + i * 4, 0x80176008 + i * 256)
    half(expected, COUNT + 6, count)
    half(expected, DIFFICULTY, difficulty)
    patch(expected, ALERT_DURATIONS, struct.pack("<4h", 111, 222, 333, 444))
    word(expected, CURRENT_NODE, NODE + 32)
    half(expected, NODE, node_y)
    for base in (OBJECTS, OTHER_OBJECTS):
        for i in range(-1, 256):
            object = base + i * 120
            patch(expected, object + 88, struct.pack("<4i", *position, signed(pad)))
            patch(
                expected,
                object + 24,
                struct.pack("<4i", -2147483648, 2147483647, -12345, 98765),
            )
            half(expected, object + 86, slot)
            half(
                expected,
                object + 104,
                row_index if object_action is None else object_action,
            )
            half(expected, object + 106, object_state)
            word(expected, object + 108, ACTORS)
            patch(
                expected,
                object + 112,
                struct.pack("<4h", 1, short(yaw), short(kind), 0),
            )
    for base in (ACTION_DATA, OTHER_ACTIONS):
        for i in range(CAPACITY):
            row = base + i * 112
            patch(expected, row + 88, struct.pack("<4i", *step, -98765))
            patch(
                expected,
                row + 104,
                struct.pack(
                    "<4h",
                    short(kind),
                    short(target),
                    short(phase) if i == row_index else 0,
                    -111,
                ),
            )
    mutations = {}
    row = ACTION_DATA + row_index * 112
    if change == "list":
        mutations[("rumble", 0)] = [
            (DYNAMIC, struct.pack("<I", OTHER_OBJECTS)),
            (ACTIONS, struct.pack("<I", OTHER_ACTIONS)),
        ]
    elif change == "phase":
        mutations[("sound", 0)] = [
            (row + 108, struct.pack("<h", 31 if kind == 6 else 41))
        ]
    elif change == "terrain":
        mutations[("terrain", 0)] = [
            (DYNAMIC, struct.pack("<I", OTHER_OBJECTS)),
            (OTHER_OBJECTS + target * 120 + 92, struct.pack("<i", 1000)),
        ]
    elif change == "fragments":
        mutations[("fragments", 0)] = [
            (CURRENT_NODE, struct.pack("<I", NODE + 32)),
            (COUNT + 6, struct.pack("<h", 257)),
        ]
    elif change == "count":
        mutations[("terrain", 0)] = [(COUNT + 6, struct.pack("<h", 0))]
    elif change == "sound_list":
        mutations[("sound", 0)] = [
            (ACTIONS, struct.pack("<I", OTHER_ACTIONS)),
            (DYNAMIC, struct.pack("<I", OTHER_OBJECTS)),
        ]
    for machine in machines:
        machine.events.clear()
        machine.occurrences.clear()
        machine.probes = 0
        machine.mutations, machine.heights = mutations, heights
        machine.nodes = (NODE if node else 0,)
        for address, contents in expected.items():
            put(machine, address, bytes(contents))
    for tick in range(ticks):
        if reactivate and tick:
            address = number(expected, ACTIONS, "<I") + row_index * 112 + 108
            half(expected, address, number(expected, address, "<H") | 0x8000, machines)
        oracle = ExpectedActions(expected, mutations, heights, (NODE if node else 0,))
        oracle.update()
        for machine in machines:
            machine.events.clear()
            machine.occurrences.clear()
            machine.probes = 0
            machine.checked_call(UPDATE)
            if machine.events != oracle.events:
                for index, (actual, wanted) in enumerate(
                    itertools.zip_longest(machine.events, oracle.events)
                ):
                    if actual != wanted:
                        raise ValueError(
                            f"object action event {index}: {actual} != {wanted}"
                        )
            if machine.probes != oracle.probes:
                raise ValueError("object-action terrain call count differs")
        verify(machines, expected)


def check_actions(machines):
    cases = [
        dict(kind=kind, phase=phase)
        for kind, phase in itertools.product(
            (-32768, -1, *range(23), 32767),
            (0, 0x7FFF, 0x8000, 0x801E, 0x8028, 0x8032, 0x8096, 0x812C, 0xFFFF),
        )
    ]
    cases += [
        dict(kind=kind, phase=0x8000 + age)
        for kind, age in itertools.product(
            (0, 1, 2, 5, 6, 7, 10, 11, 12, 13, 14, 15),
            (
                24,
                25,
                26,
                30,
                31,
                32,
                33,
                40,
                41,
                59,
                60,
                61,
                149,
                150,
                151,
                299,
                300,
                301,
            ),
        )
    ]
    cases += [
        dict(kind=kind, target=packed, row_index=row, object_action=owner)
        for kind, packed, row, owner in itertools.product(
            (1, 2), (0, 0x0100, 0xFFFF, 0xFF80), (0, 257), (0, 257, -1)
        )
    ]
    cases += [
        dict(kind=kind, phase=phase, node=node, count=count)
        for kind, phase, node, count in itertools.product(
            (6, 7), (0x801E, 0x8028, 0x8032), (False, True), (1, 256, 257)
        )
    ]
    cases += [
        dict(kind=9, heights=(height,), slot=slot)
        for height, slot in itertools.product(
            (-2147483648, -1, 0, 249, 250, 349, 350, 500, 650, 651, 750, 0x7FFFFFFF),
            (-2, -1, 0, 63),
        )
    ]
    cases += [
        dict(kind=9, position=position, step=step, heights=(height,))
        for position, step, height in itertools.product(
            (
                (-2147483648, -2147483648, 0x7FFFFFFF),
                (0x7FFFFFFF, 0x7FFFFFFF, -2147483648),
            ),
            ((-2147483648, 0, 0x7FFFFFFF), (-1, 0, 1)),
            (0, 0x7FFFFFFF),
        )
    ]
    cases += [
        dict(kind=kind, phase=0x801E if kind == 6 else 0x8028, change=change)
        for kind, change in itertools.product(
            (6, 7, 9), ("list", "phase", "terrain", "fragments", "count", "sound_list")
        )
    ]
    cases += [
        dict(kind=kind, ticks=ticks)
        for kind, ticks in (
            (0, 30),
            (1, 36),
            (5, 65),
            (10, 155),
            (14, 305),
            (9, 100),
            (6, 35),
            (7, 45),
        )
    ]
    cases += [
        dict(kind=6, ticks=31, reactivate=True),
        dict(kind=7, ticks=41, reactivate=True),
    ]
    cases += [dict(kind=kind, target=-1) for kind in (0, 6, 7, 9)]
    cases += [dict(count=count) for count in (-32768, -1, 0)]
    cases.append(dict(kind=9, position=(0, -2147483648, 0), heights=(500,)))
    for options in cases:
        try:
            action_case(machines, **options)
        except Exception as error:
            raise ValueError(f"map action case failed: {options}") from error
    return len(cases)


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before action checks")
    code = compile_fixture(
        ROOT / "src/game.exe/map_object_actions.c", DRAFT, rodata_address=DRAFT + 0x8000
    )
    machines = [
        ActionMachine(original),
        ActionMachine(rebuilt),
        ActionMachine(rebuilt, code),
    ]
    count = check_actions(machines)
    print(
        f"Map-object actions: {count} owned cases pass retail/rebuilt/independent C, including full door/timer and reactivated terrain-collapse sequences"
    )


if __name__ == "__main__":
    main()
