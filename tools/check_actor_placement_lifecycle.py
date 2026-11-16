#!/usr/bin/env python3
"""Check placed-actor reset/removal, route ownership and complete allocation life.

Extends existing placement, ABI, guarded-state and allocator fixtures. Policy
cases supply resource callbacks; integration cases run actual constructors,
reset, collision retirement and frees. This does not establish ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_placement import (
    ACTOR,
    COUNT,
    PATROL,
    PLACE,
    PLACEMENTS,
    POINTS,
    POSITION,
    ROTATION,
    ROUTES,
    PlacementMachine,
    change,
    expect_write,
    run as placement_run,
    setup as placement_setup,
    setup_resources,
    snapshot,
    store,
)
from check_actor_setup import ACTORS, HEADER, read, write
from check_geometry import ROOT, short
from check_graphics import get, put
from check_map_models import owned
from check_memory import BASE, RELEASE, chain
from check_models import CREATE as CREATE_MODEL
from check_water_effects import peek

FREE_PATROL, CLEAR_ROUTE, REMOVE, REMOVE_ALL, RESET, RESET_ALL, FIND_FREE = (
    0x80039818,
    0x80039E90,
    0x80039550,
    0x80038F88,
    0x80038FF0,
    0x80039204,
    0x80038F48,
)
COLLISION, SETUP_MOTION, FREE_MODEL, MEMSET = (
    0x8001EB44,
    0x8001A714,
    0x800185FC,
    0x8007FA10,
)
UNKNOWN = 0x8008E848
RESTART, ALERT = 0x80039308, 0x8008E82C
SECOND, THIRD = ACTOR + 0x800, ACTOR + 0x1000
ENTRIES = (
    FREE_PATROL,
    CLEAR_ROUTE,
    REMOVE,
    REMOVE_ALL,
    RESET,
    RESET_ALL,
    FIND_FREE,
    RESTART,
)
BOUNDARIES = {
    FREE_PATROL: ("patrol_free", 1),
    CLEAR_ROUTE: ("route_clear", 1),
    REMOVE: ("remove", 1),
    RESET: ("reset", 2),
    COLLISION: ("collision", 2),
    SETUP_MOTION: ("motion_setup", 3),
    FREE_MODEL: ("model_free", 1),
    RELEASE: ("free", 1),
    MEMSET: ("memset", 3),
}


class LifecycleMachine(PlacementMachine):
    def __init__(self, image, code=None):
        super().__init__(image, code)
        self.cleanup_events = []
        self.bound_wrappers = False
        self.reset_returns = {}
        for entry in (*ENTRIES, COLLISION, SETUP_MOTION, FREE_MODEL, RELEASE, MEMSET):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.cleanup, begin=entry, end=entry
            )

    def cleanup(self, cpu, address, size, data):
        if address in self.code:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.code[address][0])
        if address not in BOUNDARIES:
            return
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        if address in (RESET, COLLISION):
            args = (args[0], short(args[1]))
        self.cleanup_events.append(
            (name, args, read(self, COUNT, "<h"), get(self, PLACEMENTS, 960))
        )
        index = self.calls[name]
        self.calls[name] += 1
        for at, value in self.changes.get((name, index), ()):
            put(self, at, value)
        if address in (REMOVE, RESET) and self.bound_wrappers:
            result = self.reset_returns.get(args[0], 0)
        elif address in ENTRIES or address == MEMSET or self.integration:
            return
        else:
            result = 0xDEADBEEF if address == RELEASE else 0
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machines, *, index=7, kind=0x20, route=1, count=2, changes=None):
    placement, route_address = placement_setup(
        machines, index=index, kind=kind, route=route, count=count, changes=changes
    )
    extra = (
        (ACTORS - 8, 40 * 4 + 16),
        (SECOND - 8, 376),
        (THIRD - 8, 376),
        (UNKNOWN - 8, 24),
        (ALERT - 8, 18),
    )
    owned(machines, extra)
    for machine in machines:
        machine.regions = (*machine.regions, *extra)
        machine.cleanup_events = []
        machine.bound_wrappers = False
        machine.reset_returns = {}
        write(machine, placement + 20, "<i", 1)
        write(machine, ACTORS, "<4I", SECOND, ACTOR, THIRD, ACTOR)
        write(machine, COUNT, "<h", 3)
        write(machine, UNKNOWN, "<I", ACTOR)
        write(machine, ACTOR + 0x94, "<h", index)
        write(machine, SECOND + 0x94, "<h", 2)
        write(machine, THIRD + 0x94, "<h", 9)
        write(
            machine,
            ACTOR + 0x60,
            "<6I",
            0x80130000,
            0x80130100,
            0,
            0x80130200,
            0x80130100,
            0,
        )
        write(machine, ACTOR + 8, "<2h", -27, 1234)
    return placement, route_address


def run(machines, entry, *args, **kwargs):
    placement_run(machines, entry, *args, **kwargs)
    if any(
        machine.cleanup_events != machines[0].cleanup_events for machine in machines[1:]
    ):
        raise ValueError(f"{entry:#x}: cleanup call order/state differs")


def expected(machine):
    return {base: bytearray(data) for base, data in snapshot(machine).items()}


def check_patrol_free(machines):
    for pointer, mutate in itertools.product((0, POINTS, POINTS + 12), (False, True)):
        setup(machines)
        for machine in machines:
            write(machine, ACTOR + 0xDC, "<I", pointer)
            if mutate:
                machine.changes = {
                    ("free", 0): [change(ACTOR + 0xDC, "<I", POINTS + 24)]
                }
        wanted = expected(machines[0])
        expect_write(wanted, ACTOR + 0xDC, "<I", 0)
        run(machines, FREE_PATROL, ACTOR, expected=wanted)
        calls = [(name, args) for name, args, _, _ in machines[0].cleanup_events]
        if calls != [("patrol_free", (ACTOR,))] + (
            [("free", (pointer,))] if pointer else []
        ):
            raise ValueError("patrol free did not use the cached pointer")
    return 6


def check_routes(machines):
    count = 0
    for index, route in itertools.product((-1, 0, 7, 39), (-32768, -1, 0, 1, 19, 20)):
        setup(machines)
        for machine in machines:
            write(machine, PLACEMENTS + index * 24 + 2, "<h", route)
        wanted = expected(machines[0])
        if index != -1 and route > 0:
            expect_write(wanted, PLACEMENTS + index * 24 + 2, "<h", 0)
            expect_write(wanted, ROUTES + route * 132, "<2h", -1, 0)
        run(machines, CLEAR_ROUTE, index, expected=wanted)
        count += 1
    for first in range(41):
        setup(machines)
        for machine in machines:
            for index in range(40):
                write(
                    machine, PLACEMENTS + index * 24, "<h", -1 if index >= first else -2
                )
        run(
            machines,
            FIND_FREE,
            expected=snapshot(machines[0]),
            result=first if first < 40 else 0xFFFFFFFF,
        )
        count += 1
    return count


def check_removal(machines):
    cases = [
        (count, slot, selected, model)
        for count, slot in ((-1, 1), (0, 1), (1, 0), (3, 0), (3, 1), (3, 2), (3, 3))
        for selected, model in itertools.product((False, True), (False, True))
    ]
    for count, slot, selected, model in cases:
        placement, route_address = setup(machines)
        pointers = [SECOND, THIRD, SECOND, THIRD]
        pointers[slot] = ACTOR
        for machine in machines:
            write(machine, ACTORS, "<4I", *pointers)
            write(machine, placement + 20, "<i", slot)
            write(machine, COUNT, "<h", count)
            write(machine, UNKNOWN, "<I", ACTOR if selected else SECOND)
            if not model:
                write(machine, ACTOR + 0x60, "<I", 0)
        wanted = expected(machines[0])
        if selected:
            expect_write(wanted, UNKNOWN, "<I", 0)
        expect_write(wanted, ACTOR + 0xDC, "<I", 0)
        expect_write(wanted, placement + 2, "<h", 0)
        expect_write(wanted, route_address, "<2h", -1, 0)
        if 0 <= slot < count:
            expect_write(wanted, COUNT, "<h", count - 1)
            expect_write(wanted, ACTORS + slot * 4, "<I", pointers[count - 1])
            expect_write(wanted, placement, "<h", -1)
            moved_id = read(machines[0], pointers[count - 1] + 0x94, "<h")[0]
            expect_write(wanted, PLACEMENTS + moved_id * 24 + 20, "<i", slot)
        run(machines, REMOVE, 7, expected=wanted)
        calls = [(name, args) for name, args, _, _ in machines[0].cleanup_events]
        wanted_calls = [
            ("remove", (7,)),
            ("patrol_free", (ACTOR,)),
            ("free", (POINTS + 384,)),
            ("route_clear", (7,)),
            ("collision", (ACTOR, 0)),
            ("motion_setup", (ACTOR + 0x78, 0, 0)),
            ("model_free", (0x80130100,)),
            ("model_free", (0x80130200,)),
            ("model_free", (0x80130100,)),
        ]
        if model:
            wanted_calls.append(("model_free", (0x80130000,)))
        wanted_calls.append(("free", (ACTOR,)))
        if calls != wanted_calls:
            raise ValueError("placed-actor resource release order differs")
    setup(machines, kind=-1)
    run(machines, REMOVE, 7, expected=snapshot(machines[0]))
    if machines[0].calls != Counter(remove=1):
        raise ValueError("absent placement released actor resources")
    return len(cases) + 1


def check_reset(machines):
    cases = itertools.product(
        (0x10, 0x1F, 0x20, 0x69, 0x6A, 0x6E, 0x6F, 0xFF),
        (-1, 0),
        (0, 1, 0x10000),
        (-1, 0, 1),
    )
    count = 0
    for kind, motion, free_patrol, route in cases:
        placement, route_address = setup(machines, kind=kind, route=route)
        for machine in machines:
            machine.motion_result = motion
        wanted = expected(machines[0])
        expect_write(wanted, ACTOR, "<I", 0x10 | (2 if motion < 0 else 0))
        expect_write(wanted, ACTOR + 5, "<B", int(motion < 0))
        expect_write(wanted, ACTOR + 8, "<h", 1234)
        store(wanted, POSITION, get(machines[0], placement + 8, 12))
        store(wanted, ROTATION + 2, get(machines[0], placement + 6, 2))
        store(wanted, ACTOR + 0x34, bytes(6))
        expect_write(
            wanted,
            ACTOR + 0x5C,
            "<I",
            0 if 0x6A <= kind <= 0x6E or kind & 0xF0 == 0x10 else ACTOR + 0x800,
        )
        store(wanted, ACTOR + 0xF0, bytes(26))
        store(wanted, ACTOR + 0x94, bytes(92))
        expect_write(wanted, ACTOR + 0x94, "<h", 7)
        if route > 0:
            for index in range(2):
                x, action, z, wait = read(
                    machines[0], route_address + 4 + index * 16, "<4i"
                )
                expect_write(
                    wanted,
                    POINTS + index * 12,
                    "<2iHh",
                    x,
                    z,
                    action & 65535,
                    short(wait),
                )
            expect_write(wanted, POINTS + 24, "<2iHh", -123, 789, 0, -1)
            expect_write(wanted, ACTOR + 0xDC, "<I", POINTS)
        run(machines, RESET, 7, free_patrol, expected=wanted, result=ACTOR)
        frees = [
            args for name, args, _, _ in machines[0].cleanup_events if name == "free"
        ]
        if frees != ([(POINTS + 384,)] if short(free_patrol) else []):
            raise ValueError("reset changed the optional old-patrol free")
        count += 1
    setup(machines, kind=-1)
    run(machines, RESET, 7, 1, expected=snapshot(machines[0]), result=0)
    return count + 1


def check_callbacks(machines):
    cases = [
        (REMOVE, (7,), {("collision", 0): [change(ACTOR + 0x68, "<I", 0x80130300)]}),
        (REMOVE, (7,), {("motion_setup", 0): [change(ACTORS + 4, "<I", SECOND)]}),
        (
            REMOVE,
            (7,),
            {
                ("free", 1): [
                    change(COUNT, "<h", 1),
                    change(ACTORS, "<I", ACTOR),
                    change(ACTOR + 0x94, "<h", 9),
                ]
            },
        ),
        (
            RESET,
            (7, 1),
            {
                ("free", 0): [
                    change(ACTOR + 0x2C, "<I", POSITION + 24),
                    change(PLACEMENTS + 7 * 24 + 8, "<3i", -11, -22, -33),
                ]
            },
        ),
        (
            RESET,
            (7, 1),
            {
                ("weapon", 0): [change(ACTOR, "<I", 0xFFFFFFFF)],
                ("thinking", 0): [change(ACTOR, "<I", 0x81234567)],
            },
        ),
        (
            RESET,
            (7, 0),
            {
                ("inventory", 0): [
                    change(PLACEMENTS + 7 * 24 + 2, "<h", 0),
                    change(ACTOR + 0xD8, "<2hI", -7, 8, POINTS),
                ]
            },
        ),
    ]
    for entry, args, changes in cases:
        setup(machines, changes=changes)
        run(machines, entry, *args)
    if read(machines[0], ACTOR + 0xD8, "<2hI") != (-7, 8, 0):
        raise ValueError(
            "reset did not observe the inventory callback's route/state writes"
        )
    return len(cases)


def check_wrappers(machines):
    setup(machines)
    for machine in machines:
        for index in range(40):
            write(
                machine,
                PLACEMENTS + index * 24,
                "<h",
                0x20 if index in (0, 19, 39) else -1,
            )
        machine.bound_wrappers = True
        machine.changes = {
            ("remove", 0): [
                change(PLACEMENTS + 19 * 24, "<h", -1),
                change(PLACEMENTS + 21 * 24, "<h", 0x20),
            ]
        }
    run(machines, REMOVE_ALL)
    if [
        args[0] for name, args, _, _ in machines[0].cleanup_events if name == "remove"
    ] != [0, 21, 39] or read(machines[0], UNKNOWN, "<I") != (0,):
        raise ValueError("remove-all did not observe live placement kinds/final clear")
    setup(machines)
    for machine in machines:
        machine.bound_wrappers = True
        machine.reset_returns = {
            index: ACTOR if index % 2 else SECOND for index in range(39)
        }
    wanted = expected(machines[0])
    for actor in (ACTOR, SECOND):
        flags = struct.unpack("<I", peek(wanted, actor, 4))[0]
        expect_write(wanted, actor, "<I", flags & ~0x10)
    run(machines, RESET_ALL, expected=wanted)
    if [(name, args) for name, args, _, _ in machines[0].cleanup_events] != [
        ("reset", (i, 0)) for i in range(40)
    ]:
        raise ValueError("reset-all did not visit all forty placements")
    setup(machines)
    for machine in machines:
        machine.bound_wrappers = True
        machine.reset_returns = {i: ACTOR if i % 2 else SECOND for i in range(39)}
        machine.changes = {
            ("reset", 1): [change(ALERT, "<h", 123)],
            ("collision", 38): [change(ALERT, "<h", -1)],
        }
    wanted = expected(machines[0])
    expect_write(wanted, ALERT, "<h", 0)
    run(machines, RESTART, expected=wanted)
    calls = [(name, args) for name, args, _, _ in machines[0].cleanup_events]
    expected_calls = []
    for i in range(40):
        expected_calls.append(("reset", (i, 1)))
        if i < 39:
            expected_calls.append(("collision", (ACTOR if i % 2 else SECOND, 1)))
    if calls != expected_calls:
        raise ValueError("restart-all lost reset/collision order or final alert clear")
    return 3


def clear_events(machines):
    for machine in machines:
        machine.events, machine.cleanup_events, machine.calls = [], [], Counter()
        machine.random.clear()


def check_integration(machines):
    steps = 0
    for free_patrol in (0, 1):
        setup(machines)
        setup_resources(machines, (0x20,), ready_motion=bool(free_patrol))
        for machine in machines:
            for index in range(40):
                write(machine, PLACEMENTS + index * 24, "<h", -1)
        for slot in (2, 7, 9):
            for machine in machines:
                write(
                    machine,
                    PLACEMENTS + slot * 24,
                    "<4h4i",
                    0x20,
                    1,
                    0x2523,
                    -45,
                    slot * 123,
                    -77,
                    slot * -321,
                    -1234,
                )
            clear_events(machines)
            run(machines, PLACE, slot, 1)
            for machine in machines:
                actor_index = read(machine, PLACEMENTS + slot * 24 + 20, "<i")[0]
                actor = read(machine, ACTORS + actor_index * 4, "<I")[0]
                first = machine.checked_call(CREATE_MODEL, HEADER) & 0xFFFFFFFF
                second = machine.checked_call(CREATE_MODEL, HEADER) & 0xFFFFFFFF
                write(machine, actor + 0x64, "<5I", first, 0, second, first, 0)
            steps += 1
        actor = read(machines[0], ACTORS + 4, "<I")[0]
        old_patrol = read(machines[0], actor + 0xDC, "<I")[0]
        retained = {old_patrol} if not free_patrol else set()
        for machine in machines:
            write(machine, UNKNOWN, "<I", actor)
        clear_events(machines)
        run(machines, RESET, 7, free_patrol, result=actor)
        steps += 1
        for index in range(3):
            actor = read(machines[0], ACTORS + index * 4, "<I")[0]
            retained.add(read(machines[0], actor + 0xDC, "<I")[0])
        clear_events(machines)
        run(machines, RESET_ALL)
        steps += 1
        for machine in machines:
            for index in range(3):
                actor = read(machine, ACTORS + index * 4, "<I")[0]
                if read(machine, actor, "<I")[0] & 0x10:
                    raise ValueError("actual reset-all retained the 0x10 flag")
        clear_events(machines)
        expected_enabled = [
            read(
                machines[0],
                ACTORS + read(machines[0], PLACEMENTS + slot * 24 + 20, "<i")[0] * 4,
                "<I",
            )[0]
            for slot in (2, 7, 9)
        ]
        run(machines, RESTART)
        steps += 1
        if any(read(machine, ALERT, "<h") != (0,) for machine in machines):
            raise ValueError("actual restart-all retained the alert timer")
        if [
            args[0]
            for name, args, _, _ in machines[0].cleanup_events
            if name == "collision" and args[1] == 1
        ] != expected_enabled:
            raise ValueError(
                "actual restart-all did not enable each placed actor's collision"
            )
        clear_events(machines)
        run(machines, REMOVE, 7)
        steps += 1
        for machine in machines:
            if read(machine, COUNT, "<h") != (2,) or read(
                machine, PLACEMENTS + 9 * 24 + 20, "<i"
            ) != (1,):
                raise ValueError("actual middle removal failed registry swap/update")
        clear_events(machines)
        run(machines, REMOVE_ALL)
        steps += 1
        for machine in machines:
            if read(machine, COUNT, "<h") != (0,) or read(machine, UNKNOWN, "<I") != (
                0,
            ):
                raise ValueError("actual remove-all retained actors/selected pointer")
            remaining = {
                base + 8 for base, words in chain(machine) if words & 0x80000000
            }
            if remaining != retained or BASE not in [
                base for base, _ in chain(machine)
            ]:
                raise ValueError(
                    "actual cleanup lost ownership or changed the no-free reset retention"
                )
    return steps


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before actor lifecycle checks")
    code = {}
    sources = (
        (FREE_PATROL, "actor_patrol_free"),
        (CLEAR_ROUTE, "actor_placement_route_clear"),
        (REMOVE, "actor_placement_remove"),
        (REMOVE_ALL, "actor_placements_remove"),
        (RESET, "actor_placement_reset"),
        (RESET_ALL, "actor_placements_reset"),
        (FIND_FREE, "actor_placement_find_free"),
        (PLACE, "actor_placement"),
        (PATROL, "actor_patrol_create"),
        (RESTART, "actor_placements_restart"),
    )
    for index, (entry, source) in enumerate(sources):
        address = 0x80150000 + index * 0x10000
        path = ROOT / f"src/game.exe/{source}.c"
        if not path.exists():
            path = ROOT / f"nonmatching/game.exe/{source}.c"
        code[entry] = (
            address,
            compile_fixture(
                path,
                address,
                ("ActorUnknownE848",)
                if entry in (REMOVE, REMOVE_ALL)
                else ("ActorAlertTimer",)
                if entry == RESTART
                else (),
            ),
        )
    machines = [
        LifecycleMachine(original),
        LifecycleMachine(rebuilt),
        LifecycleMachine(original, code),
    ]
    print(
        f"Actor lifecycle: {check_patrol_free(machines)} patrol-free, {check_routes(machines)} route/slot, {check_removal(machines)} removal, {check_reset(machines)} reset, {check_callbacks(machines)} live-callback and {check_wrappers(machines)} traversal cases pass original/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Placed actor lifecycle: {check_integration(machines)} actual creation/reset/registry-swap/removal steps pass with original no-free patrol ownership",
        flush=True,
    )


if __name__ == "__main__":
    main()
