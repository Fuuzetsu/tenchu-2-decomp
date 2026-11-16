#!/usr/bin/env python3
"""Check placement clearing, actor construction and packed patrol ownership.

Reuses the instruction/ABI, guarded-memory, model and allocator fixtures. The
policy cases supply actor/motion/thinking/inventory results; integration cases
execute those bodies over synthetic resources. This is not ordinary-play proof.
"""

from collections import Counter
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
import check_actor_setup as resources
from check_actor_setup import read, write
from check_actor_thinking import ASSIGN, SEED, ThinkingMachine
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_memory import ALLOCATE, BASE, LAST_ALLOCATION, chain, initialize
from check_models import IDENTITY, IDENTITY_MATRIX, set_colors

CLEAR, PLACE, PATROL = 0x80038EF0, 0x80039358, 0x80039708
PLACEMENTS, ROUTES, ORIGIN = 0x800C3D68, 0x800C4128, 0x80081D44
CREATE, MOTION, WEAPON, EQUIP, INVENTORY = (
    0x8001B5AC,
    0x8001A824,
    0x8001F728,
    0x8001F768,
    0x8001BCD4,
)
PLAYER, COUNT = 0x8008E9C4, resources.COUNT
ACTOR, POSITION, ROTATION, POINTS = 0x80111000, 0x80112000, 0x80112040, 0x80113000
CODE = 0x801A0000
BOUNDARIES = {
    CREATE: ("create", 2),
    MOTION: ("motion", 2),
    ASSIGN: ("thinking", 2),
    WEAPON: ("weapon", 2),
    EQUIP: ("equip", 1),
    INVENTORY: ("inventory", 1),
    ALLOCATE: ("allocate", 1),
}


class PlacementMachine(ThinkingMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        module = json.loads((ROOT / "config/images.json").read_text())[
            "game/datamng.bin"
        ]
        binary = (ROOT / module["path"]).read_bytes()
        if hashlib.sha256(binary).hexdigest() != module["sha256"]:
            raise ValueError("actor fixture needs the verified JP game data module")
        put(self, int(module["load"], 16), binary)
        self.loot_items = get(self, 0x8008E7E0, 6)
        self.code = code or {}
        self.events, self.calls, self.changes = [], Counter(), {}
        self.integration = False
        for address, binary in self.code.values():
            put(self, address, binary)
        for entry in (CLEAR, PLACE, PATROL, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.code:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.code[address][0])
        if address not in BOUNDARIES:
            return
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        if address == CREATE:
            args = (short(args[0]), get(self, args[1], 16))
        elif address in (MOTION, WEAPON, ASSIGN):
            args = (args[0], short(args[1]))
        actor = (
            args[0] - 0x78
            if address == MOTION
            else args[0] - 0x94
            if address == ASSIGN
            else args[0]
            if address in (WEAPON, INVENTORY)
            else ACTOR
        )
        self.events.append((name, args, get(self, actor, 360)))
        index = self.calls[name]
        self.calls[name] += 1
        for at, value in self.changes.get((name, index), ()):
            put(self, at, value)
        if self.integration and address != EQUIP:
            return
        result = (
            ACTOR
            if address == CREATE
            else self.allocation
            if address == ALLOCATE
            else self.motion_result
            if address == MOTION and args[1] == 0x700
            else self.thinking_result
            if address == ASSIGN
            else 0
        )
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def change(at, fmt, *values):
    return at, struct.pack(fmt, *values)


def setup(machines, *, index=7, kind=0x20, route=1, count=2, changes=None):
    regions = (
        (PLACEMENTS - 32, 960 + 21 * 132 + 64),
        (ACTOR - 8, 376),
        (POSITION - 8, 96),
        (POINTS - 8, 64 * 12 + 16),
        (PLAYER - 8, 24),
        (COUNT - 8, 24),
    )
    owned(machines, regions)
    for machine in machines:
        machine.regions = regions
        machine.events, machine.calls, machine.changes = [], Counter(), changes or {}
        machine.integration = False
        machine.motion_result, machine.thinking_result = 0, 0x10
        machine.allocation = POINTS
        machine.random.clear()
        write(
            machine,
            PLACEMENTS + index * 24,
            "<4h4i",
            kind,
            route,
            0x2523,
            -12345,
            2147483647,
            -2147483648,
            -34567,
            0x12345678,
        )
        write(machine, ROUTES + route * 132, "<2h", -13, count)
        for point in range(10):
            write(
                machine,
                ROUTES + route * 132 + 4 + point * 16,
                "<4i",
                signed(0x7FFFFFFD + point),
                signed(0xF1238001 + point),
                -231 * point,
                signed(0xABCDFEFD + point),
            )
        write(machine, ACTOR, "<IBB", 0x12340000, kind & 255, 37)
        write(machine, ACTOR + 0x2C, "<2I", POSITION, ROTATION)
        write(machine, ACTOR + 0x3C, "<4i", -123, 456, 789, -111)
        write(machine, ACTOR + 0xD8, "<2hI", -15, 31, POINTS + 384)
        write(machine, POSITION, "<4i", -171, 232, -515, 0x76543210)
        write(machine, ROTATION, "<4h", 17, 28, 39, -150)
        write(machine, PLAYER, "<I", ACTOR + 0x800)
        write(machine, COUNT, "<h", 12)
    return PLACEMENTS + index * 24, ROUTES + route * 132


def snapshot(machine):
    return {base: get(machine, base, size) for base, size in machine.regions}


def store(expected, at, data):
    for base, region in expected.items():
        if base <= at and at + len(data) <= base + len(region):
            region[at - base : at - base + len(data)] = data
            return
    raise ValueError(f"expected write outside owned state: {at:#x}")


def expect_write(expected, at, fmt, *values):
    store(expected, at, struct.pack(fmt, *values))


def run(machines, entry, *args, expected=None, result=None):
    observations = []
    for machine in machines:
        value = machine.checked_call(entry, *args) & 0xFFFFFFFF
        state = snapshot(machine)
        if result is not None and value != result:
            raise ValueError(f"{entry:#x}: result {value:#x} != {result:#x}")
        if expected is not None:
            for base, wanted in expected.items():
                if state[base] != wanted:
                    offset = next(
                        i for i, (a, b) in enumerate(zip(state[base], wanted)) if a != b
                    )
                    raise ValueError(
                        f"{entry:#x}: owned state differs at {base + offset:#x}"
                    )
        observations.append(
            (
                value if result is not None else None,
                state,
                machine.events[:],
                machine.random[:],
            )
        )
    if any(value != observations[0] for value in observations[1:]):
        raise ValueError(f"{entry:#x}: original/rebuilt/independent C differs")


def check_clear(machines):
    setup(machines)
    expected = {base: bytearray(data) for base, data in snapshot(machines[0]).items()}
    for index in range(40):
        expect_write(expected, PLACEMENTS + index * 24, "<2h", -1, 0)
    for index in range(20):
        expect_write(expected, ROUTES + index * 132, "<2h", -1, 0)
    for _ in range(2):
        run(machines, CLEAR, expected=expected)
    return 2


def check_patrol(machines):
    cases = [
        (route, count, None)
        for route, count in itertools.product(
            (-1, 0, 1, 19, 20), (-32768, -2, -1, 0, 1, 2, 8, 9)
        )
    ]
    cases += [(1, 2, count) for count in (-1, 0, 1, 3, 9)]
    for route, count, changed_count in cases:
        placement, source = setup(machines, route=route, count=count)
        changes = (
            []
            if changed_count is None
            else [
                change(source + 2, "<h", changed_count),
                change(ACTOR + 0x3C, "<3i", 413, -514, -615),
                change(placement + 2, "<h", 0),
            ]
        )
        expected = {
            base: bytearray(data) for base, data in snapshot(machines[0]).items()
        }
        for machine in machines:
            machine.changes = {("allocate", 0): changes}
        if count == 0:
            expect_write(expected, ACTOR + 0xDC, "<I", 0)
        else:
            for at, data in changes:
                store(expected, at, data)
            actual_count = count if changed_count is None else changed_count
            for index in range(max(actual_count, 0)):
                x, action, z, wait = read(machines[0], source + 4 + index * 16, "<4i")
                expect_write(
                    expected,
                    POINTS + index * 12,
                    "<2iHh",
                    x,
                    z,
                    action & 65535,
                    short(wait),
                )
            expect_write(
                expected,
                POINTS + max(actual_count, 0) * 12,
                "<2iHh",
                *((-123, 789) if changed_count is None else (413, -615)),
                0,
                -1,
            )
            expect_write(expected, ACTOR + 0xD8, "<2hI", 0, 0, POINTS)
        run(
            machines,
            PATROL,
            ACTOR,
            placement,
            expected=expected,
            result=POINTS if count else 0,
        )
        events = machines[0].events
        if [(name, args) for name, args, _ in events] != (
            [] if count == 0 else [("allocate", (((count + 1) * 12) & 0xFFFFFFFF,))]
        ):
            raise ValueError("patrol allocation size/order changed")
    return len(cases)


def check_placements(machines):
    cases = [(kind, 0, 1, 0x10, 1) for kind in range(256)]
    cases += [
        (0x20, motion, thinking, result, route)
        for motion, thinking, result, route in itertools.product(
            (-32768, -1, 0x10000, 0x18000),
            (0, -1, 0x10000),
            (-32768, 32767),
            (-1, 0, 1),
        )
    ]
    for kind, motion, thinking, assigned, route in cases:
        placement, _ = setup(machines, kind=kind, route=route, count=0)
        expected = {
            base: bytearray(data) for base, data in snapshot(machines[0]).items()
        }
        for machine in machines:
            machine.motion_result, machine.thinking_result = motion, assigned
        flags = 0x12340000 | (2 if short(motion) < 0 else 0) | short(assigned)
        expect_write(expected, ACTOR, "<I", flags & 0xFFFFFFFF)
        if short(motion) < 0:
            expect_write(expected, ACTOR + 5, "<B", 1)
        position = get(machines[0], placement + 8, 12) + get(
            machines[0], POSITION + 12, 4
        )
        store(expected, POSITION, position)
        store(expected, ACTOR + 0x3C, position)
        expect_write(
            expected,
            ACTOR + 0x5C,
            "<I",
            0 if 0x6A <= kind <= 0x6E or kind & 0xF0 == 0x10 else ACTOR + 0x800,
        )
        expect_write(expected, ACTOR + 0x94, "<h", 7)
        expect_write(expected, ROTATION + 2, "<h", -12345)
        expect_write(expected, ACTOR + 0xD8, "<2hI", 0, 0, 0)
        expect_write(expected, placement + 20, "<i", 11)
        run(machines, PLACE, 7, thinking, expected=expected, result=ACTOR)
        calls = [(name, args) for name, args, _ in machines[0].events]
        wanted = [
            ("create", (short(kind), bytes(16))),
            ("motion", (ACTOR + 0x78, 0x700)),
            ("motion", (ACTOR + 0x78, 0x100 if short(motion) < 0 else 0)),
        ]
        if short(motion) < 0:
            wanted.append(("weapon", (ACTOR, 0)))
        wanted += [
            ("thinking", (ACTOR + 0x94, 0x2523 if short(thinking) else 0)),
            ("inventory", (ACTOR,)),
        ]
        if calls != wanted:
            raise ValueError(
                f"placement motion/thinking/inventory order differs: {calls}"
            )
    setup(machines, kind=-1)
    expected = snapshot(machines[0])
    run(machines, PLACE, 7, 1, expected=expected, result=0)
    if any(machine.events for machine in machines):
        raise ValueError("absent placement invoked a constructor")
    return len(cases) + 1


def check_callbacks(machines):
    cases = [
        {
            ("create", 0): [
                change(PLACEMENTS + 7 * 24 + 8, "<3i", -77, 88, 99),
                change(ACTOR + 4, "<B", 0x6C),
            ]
        },
        {
            ("motion", 1): [
                change(ACTOR + 0x2C, "<I", POSITION + 24),
                change(PLAYER, "<I", ACTOR + 0xA00),
            ]
        },
        {
            ("thinking", 0): [
                change(ACTOR, "<I", 0x81234567),
                change(PLACEMENTS + 7 * 24 + 2, "<3h", 0, -1, 32767),
                change(ACTOR + 0x30, "<I", ROTATION + 8),
            ]
        },
        {
            ("inventory", 0): [
                change(COUNT, "<h", -32768),
                change(ACTOR + 0x94, "<h", 321),
            ]
        },
    ]
    for changes in cases:
        setup(machines, changes=changes)
        run(machines, PLACE, 7, 1, result=ACTOR)
    last = machines[0]
    if read(last, PLACEMENTS + 7 * 24 + 20, "<i") != (-32769,) or read(
        last, ACTOR + 0x94, "<h"
    ) != (321,):
        raise ValueError(
            "placement did not retain inventory callback writes/live count"
        )
    return len(cases)


def setup_resources(machines, kinds, *, ready_motion=False):
    """Use the existing actor fixture's model, registry and allocator formats."""
    regions = (
        (BASE - 8, resources.HEAP_BYTES + 16),
        (resources.ACTORS - 8, 40 * 4 + 16),
        (resources.COLLISIONS - 8, 64 * 48 + 16),
        (resources.HEADER - 8, 0xE00 + 16),
        (resources.DEFINITIONS - 8, len(kinds) * 24 + 16),
        (resources.WEAPONS - 8, 36 * 2 + 16),
        (LAST_ALLOCATION - 8, 20),
        (SEED - 8, 20),
    )
    owned(machines, regions)
    for machine in machines:
        machine.regions = (*machine.regions, *regions)
        machine.integration = True
        initialize(machine, [(resources.HEAP_BYTES // 4 - 2, False)])
        put(machine, IDENTITY, IDENTITY_MATRIX)
        set_colors(machine)
        write(machine, resources.ORIGIN, "<4h", 0, 0, 0, 0)
        write(machine, 0x8008EA98, "<i", 1750)
        write(machine, COUNT, "<h", 0)
        put(machine, 0x8008E7E0, machine.loot_items)
        write(machine, resources.LIMIT, "<h", 3)
        write(machine, resources.COLLISION_COUNT, "<h", 0)
        write(machine, 0x8008E9BC, "<4h", 1, 0, 0, 2)
        write(machine, 0x8008E82E, "<h", 3)
        write(machine, SEED, "<I", 3)
        write(machine, 0x8008E4F8, "<I", 0)
        write(machine, 0x8008EAB0, "<I", ACTOR)
        write(
            machine,
            resources.CAST + 2 * 96,
            "<16h",
            *(list(kinds) + [-1] * (16 - len(kinds))),
        )
        parts = [(120, -600, 30, -1), (-80, -200, 70, 0), (400, -100, -50, 1)]
        put(machine, resources.HEADER, resources.model_header(parts))
        actions = (0, 0x100, 0x700) if ready_motion else (0, 0x100)
        clips = [resources.CLIPS[0] + i * 128 for i in range(len(actions))]
        write(machine, resources.LIBRARY, "<" + "I" * (len(clips) + 1), *clips, 0)
        write(machine, 0x8008E4F4, "<I", resources.LIBRARY)
        put(
            machine,
            resources.REGISTRY,
            b"".join(
                struct.pack("<hhI", action, i + 5, 0)
                for i, action in enumerate(actions)
            )
            + struct.pack("<hhI", -1, 0, 0),
        )
        put(machine, resources.KEYS, bytes(64))
        for index, clip in enumerate(clips):
            write(
                machine,
                clip,
                "<6h4I",
                index + 5,
                0,
                len(parts),
                3,
                0,
                0,
                resources.KEYS,
                *([resources.KEYS + 8] * len(parts)),
            )
        put(
            machine,
            resources.DEFINITIONS,
            b"".join(
                struct.pack(
                    "<2hII4hI",
                    kind,
                    31,
                    0,
                    resources.REGISTRY,
                    7,
                    -321,
                    17,
                    -222,
                    resources.HEADER,
                )
                for kind in kinds
            ),
        )
        put(
            machine,
            resources.WEAPONS,
            resources.weapon_row(7, 0, 0, 0, 0) + resources.weapon_row(-1, 0, 0, 0, 0),
        )


def check_integration(machines):
    steps = 0
    kinds = (0x20, 0x10, 0x6A, 0x30, 0x71)
    for ready_motion in (False, True):
        setup(machines)
        setup_resources(machines, kinds, ready_motion=ready_motion)
        for index, kind in enumerate(kinds):
            for machine in machines:
                write(
                    machine,
                    PLACEMENTS + index * 24,
                    "<4h4i",
                    kind,
                    1,
                    0x2523,
                    -45,
                    123 * index,
                    -77,
                    -321 * index,
                    -1234,
                )
                machine.events.clear()
                machine.calls.clear()
                machine.random.clear()
            run(machines, PLACE, index, 1)
            for machine in machines:
                actor = read(machine, resources.ACTORS + index * 4, "<I")[0]
                position = read(machine, actor + 0x2C, "<I")[0]
                patrol = read(machine, actor + 0xDC, "<I")[0]
                expected_position = (123 * index, -77, -321 * index, 0)
                if (
                    read(machine, position, "<4i") != expected_position
                    or read(machine, actor + 0x3C, "<4i") != expected_position
                ):
                    raise ValueError(
                        "actual actor construction lost placement/home coordinates"
                    )
                if read(machine, actor + 0x94, "<h") != (index,) or read(
                    machine, PLACEMENTS + index * 24 + 20, "<i"
                ) != (index,):
                    raise ValueError("actual placement registration differs")
                if read(machine, patrol + 24, "<2iHh") != (
                    123 * index,
                    -321 * index,
                    0,
                    -1,
                ):
                    raise ValueError("actual allocated patrol lost its home terminator")
                if read(machine, actor + 5, "<B") != (0 if ready_motion else 1,):
                    raise ValueError(
                        "actual motion availability selected the wrong initial state"
                    )
            if any(chain(machine) != chain(machines[0]) for machine in machines[1:]):
                raise ValueError("actor/model/patrol allocation ownership differs")
            steps += 1
    return steps


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before placement checks")
    code = {}
    for index, (entry, source) in enumerate(
        (
            (CLEAR, "actor_placement_clear"),
            (PATROL, "actor_patrol_create"),
            (PLACE, "actor_placement"),
        )
    ):
        address = CODE + index * 0x10000
        path = ROOT / f"src/game.exe/{source}.c"
        if not path.exists():
            path = ROOT / f"nonmatching/game.exe/{source}.c"
        code[entry] = (address, compile_fixture(path, address))
    machines = [
        PlacementMachine(original),
        PlacementMachine(rebuilt),
        PlacementMachine(original, code),
    ]
    print(
        f"Actor placement: {check_clear(machines)} retained clear passes, {check_patrol(machines)} patrol edge/callback cases, {check_placements(machines)} construction cases and {check_callbacks(machines)} live-callback cases pass original/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Placed actors: {check_integration(machines)} persistent actual construction/motion/thinking/inventory/patrol steps pass",
        flush=True,
    )


if __name__ == "__main__":
    main()
