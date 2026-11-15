#!/usr/bin/env python3
"""Check map flame-contact dispatch and owned object-resource cleanup.

The existing collision iterator, collision removal, model/free wrappers and heap
execute. Burn, sound and static/dynamic drawing are observed boundaries. This is
CPU ownership/call-order evidence, not rendered output or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_actor_thinking import ThinkingMachine
from check_collision_iterator import ALLOCATE, CURSOR, DISTANCE, ITERATOR
from check_effect_pool import patch, run, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_draw import BACKGROUND_POINTERS, CLEANUP
from check_map_models import owned
from check_memory import BASE as HEAP
from check_memory import LAST_ALLOCATION, RELEASE, expect_layout, initialize
from check_models import FREE
from check_sprite_spawns import BURN, half
from check_water_effects import peek

DRAW, FREE_OBJECTS = 0x80051410, 0x8005151C
STATIC_DRAW, DYNAMIC_DRAW, SOUND = 0x8004FB80, 0x80050DB8, 0x8001ECB4
FLAME, PREVIOUS = 0x800C6268, 0x8008E95C
COUNT, MODELS, STATIC, DYNAMIC, ACTIONS, DIMENSIONS = (
    0x8008EB88,
    0x8008EBA0,
    0x8008EB98,
    0x8008EB94,
    0x8008EB9C,
    0x8008EB90,
)
ACTORS, POSITIONS = 0x80180008, 0x80190008


class ObjectMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.events, self.mutations = [], {}
        for entry in (
            ITERATOR,
            ALLOCATE,
            BURN,
            SOUND,
            STATIC_DRAW,
            DYNAMIC_DRAW,
            FREE,
            RELEASE,
            FREE_OBJECTS,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2)]
        skip = address in (BURN, SOUND, STATIC_DRAW, DYNAMIC_DRAW)
        if address in (ITERATOR, ALLOCATE):
            event = (
                "query" if address == ITERATOR else "collision",
                args[0],
                short(args[1]),
            )
        elif address in (BURN, SOUND):
            event = (
                "burn" if address == BURN else "sound",
                args[0],
                signed(args[1]) if address == BURN else short(args[1]),
            )
        elif address in (STATIC_DRAW, DYNAMIC_DRAW):
            event = ("static" if address == STATIC_DRAW else "dynamic", signed(args[0]))
        elif address == FREE_OBJECTS:
            event = ("free_objects",)
        else:
            event = ("free_model" if address == FREE else "free_heap", args[0])
        self.events.append(event)
        for target, contents in self.mutations.get(event, ()):
            put(self, target, contents)
        if skip:
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0x12345678)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def number(expected, address, fmt):
    return struct.unpack(fmt, peek(expected, address, struct.calcsize(fmt)))[0]


def dispatch_case(
    machines,
    *,
    slot=63,
    contacts=7,
    mask=7,
    kind=0,
    flags=0,
    collision_flags=0x2000,
    distance=12345,
    count=64,
    mutate=False,
):
    slot = short(slot)
    expected = owned(
        (),
        (
            (FLAME - 8, 104),
            (PREVIOUS - 8, 20),
            (COLLISIONS - 8, 64 * 48 + 16),
            (COLLISION_COUNT - 8, 20),
            (CURSOR - 8, 36),
            (ACTORS - 8, 64 * 360 + 16),
            (POSITIONS - 8, 64 * 32 + 16),
        ),
    )
    half(expected, FLAME + 86, slot)
    word(expected, PREVIOUS, 0x76543210)
    half(expected, CURSOR, 17)
    half(expected, COLLISION_COUNT, count)
    for index in range(64):
        actor, position = ACTORS + index * 360, POSITIONS + index * 32
        word(expected, actor, flags)
        patch(expected, actor + 4, bytes([kind & 255]))
        word(expected, actor + 44, position)
        word(expected, COLLISIONS + index * 48, FLAME)
        patch(
            expected,
            COLLISIONS + index * 48 + 4,
            struct.pack(
                "<4i",
                signed(index * 700003 - 2147483648),
                signed(2147483647 - index * 370001),
                -index * 1048577,
                0,
            ),
        )
        half(expected, COLLISIONS + index * 48 + 26, collision_flags)
        word(expected, COLLISIONS + index * 48 + 36, actor)
        patch(expected, COLLISIONS + index * 48 + 40, bytes(8))
    if slot >= 0:
        if slot >= 64:
            raise ValueError("fixture slot is outside the collision array")
        word(expected, COLLISIONS + slot * 48 + 16, contacts)
        patch(expected, COLLISIONS + slot * 48 + 40, struct.pack("<Q", mask))
    mutations = {}
    if mutate:
        mutations[("burn", ACTORS, 0x3C000A)] = [
            (ACTORS + 44, struct.pack("<I", POSITIONS + 32))
        ]
    for machine in machines:
        machine.mutations = mutations
        for address, data in expected.items():
            put(machine, address, bytes(data))
    events = []
    if slot != -1:
        word(expected, PREVIOUS, slot)
        events.append(("query", 0, 0))
        half(expected, CURSOR, -1)
        if slot >= 0 and signed(contacts):
            body = struct.unpack("<3i", peek(expected, COLLISIONS + slot * 48 + 4, 12))
            for index in range(64):
                if not mask >> index & 1:
                    continue
                events.append(("query", FLAME, -1))
                half(expected, CURSOR, index)
                other = struct.unpack(
                    "<3i", peek(expected, COLLISIONS + index * 48 + 4, 12)
                )
                for axis in range(3):
                    half(
                        expected,
                        DISTANCE + axis * 2,
                        short(signed(other[axis] - body[axis])),
                    )
                if collision_flags & 0x2000 and ((kind & 255) < 3 or flags & 0x40):
                    actor = ACTORS + index * 360
                    event = ("burn", actor, 0x3C000A)
                    events.append(event)
                    for target, data in mutations.get(event, ()):
                        patch(expected, target, data)
                    events.append(("sound", number(expected, actor + 44, "<I"), 0x37))
            half(expected, CURSOR, 64)
        events += [("query", FLAME, -1), ("collision", FLAME, 0)]
        if slot >= 0:
            half(expected, FLAME + 86, -1)
            half(expected, COLLISIONS + slot * 48 + 26, collision_flags | 0x400)
    events += [("static", signed(distance)), ("dynamic", signed(distance))]
    run(machines, expected, DRAW, (distance,), events=events)


def check_dispatch(machines):
    cases = []
    for slot, contacts, mask in itertools.product(
        (-32768, -2, -1, 0, 63, 65535, 65536),
        (0, 1, -1),
        (0, 1, 1 << 63, 0x8100000000000001),
    ):
        cases.append(dict(slot=slot, contacts=contacts, mask=mask))
    for kind, flags, collision_flags in itertools.product(
        (0, 1, 2, 3, 255, 256), (0, 0x40), (0, 0x4000, 0x2000, 0xA400, 0xFFFF)
    ):
        cases.append(dict(kind=kind, flags=flags, collision_flags=collision_flags))
    for count, distance in itertools.product(
        (-32768, -1, 0, 1, 64, 32767), (-2147483648, -1, 0, 65536, 2147483647)
    ):
        cases.append(dict(count=count, distance=distance, mask=0xFFFFFFFFFFFFFFFF))
    cases.append(dict(mutate=True, mask=3))
    for options in cases:
        try:
            dispatch_case(machines, **options)
        except Exception as error:
            raise ValueError(f"map object dispatch failed: {options}") from error
    return len(cases)


def cleanup_case(
    machines, *, count=3, model_order=(0, 1, 2), change=None, via_map=False
):
    blocks = [
        (4, True),
        (45, True),
        (45, True),
        (45, True),
        (12, True),
        (60, True),
        (56, True),
        (9, True),
        (200, False),
    ]
    snapshots = []
    for machine in machines:
        addresses = initialize(machine, blocks)
        pointers = [address + 8 for address in addresses]
        expected_heap = bytearray(get(machine, HEAP, 4096))
        for index, model_index in enumerate(model_order):
            struct.pack_into(
                "<I",
                expected_heap,
                pointers[0] - HEAP + index * 4,
                0 if model_index is None else pointers[model_index + 1],
            )
        expected = owned((), ((0x8008EB30, 128),))
        half(expected, COUNT, count)
        for target, pointer in zip(
            (MODELS, STATIC, DYNAMIC, ACTIONS, DIMENSIONS),
            (pointers[0], *pointers[4:8]),
        ):
            word(expected, target, pointer)
        if via_map:
            for target, pointer in zip(
                BACKGROUND_POINTERS, (pointers[1], pointers[2], 0)
            ):
                word(expected, target, pointer)
        for target, data in expected.items():
            put(machine, target, bytes(data))
        put(machine, HEAP, bytes(expected_heap))
        machine.mutations = {}
        if change == "shrink":
            machine.mutations[("free_model", pointers[1])] = [
                (COUNT, struct.pack("<h", 1))
            ]
        elif change == "grow":
            machine.mutations[("free_model", pointers[1])] = [
                (COUNT, struct.pack("<h", 3))
            ]
        elif change == "alias":
            machine.mutations[("free_heap", pointers[0])] = [
                (STATIC, struct.pack("<I", pointers[5]))
            ]
        events, released = [], set()

        def emit(event):
            events.append(event)
            for target, data in machine.mutations.get(event, ()):
                patch(expected, target, data)

        def release(pointer, model=False):
            if model:
                emit(("free_model", pointer))
            emit(("free_heap", pointer))
            if pointer in pointers:
                released.add(pointers.index(pointer))

        if via_map:
            for target in BACKGROUND_POINTERS:
                release(number(expected, target, "<I"), True)
        emit(("free_objects",))
        index = 0
        while index < number(expected, COUNT, "<h"):
            pointer = struct.unpack_from(
                "<I", expected_heap, pointers[0] - HEAP + index * 4
            )[0]
            release(pointer, True)
            index += 1
        for target in (MODELS, STATIC, DYNAMIC, ACTIONS):
            release(number(expected, target, "<I"))
        layout = []
        for index, (words, used) in enumerate(blocks):
            used = used and index not in released
            if layout and not used and not layout[-1][1]:
                layout[-1] = (layout[-1][0] + words + 2, False)
            else:
                layout.append((words, used))
        machine.events.clear()
        machine.checked_call(CLEANUP if via_map else FREE_OBJECTS)
        if machine.events != events:
            raise ValueError(
                f"map object release order differs: {machine.events} != {events}"
            )
        verify([machine], expected)
        expect_layout(machine, layout)
        if read(machine, LAST_ALLOCATION, "<I")[0] != HEAP + 8:
            raise ValueError("object cleanup changed the allocator search pointer")
        if 7 in released or read(machine, DIMENSIONS, "<I")[0] != pointers[7]:
            raise ValueError("object cleanup unexpectedly released dimension records")
        snapshots.append(get(machine, HEAP, 4096))
    if any(snapshot != snapshots[0] for snapshot in snapshots[1:]):
        raise ValueError("object cleanup changed retail/rebuilt heap bytes")


def check_cleanup(machines):
    cases = [dict(count=count) for count in (-32768, -1, 0, 1, 2, 3, 65536, 65539)]
    cases += [
        dict(model_order=order) for order in ((2, 1, 0), (0, 0, 2), (None, 1, None))
    ]
    cases += [
        dict(count=1 if change == "grow" else 3, change=change)
        for change in ("grow", "shrink", "alias")
    ]
    cases += [dict(via_map=True, count=count) for count in (0, 3)]
    for options in cases:
        try:
            cleanup_case(machines, **options)
        except Exception as error:
            raise ValueError(f"map object cleanup failed: {options}") from error
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before object checks")
    machines = [ObjectMachine(original), ObjectMachine(rebuilt)]
    count = check_dispatch(machines)
    cleanup = check_cleanup(machines)
    print(
        f"Map objects: {count} real-contact dispatch cases and {cleanup} owned cleanup cases pass retail/rebuilt"
    )


if __name__ == "__main__":
    main()
