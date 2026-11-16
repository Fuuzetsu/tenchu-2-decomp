#!/usr/bin/env python3
"""Check retained actor-placement and route editing helpers against JP code.

Reuses the guarded-memory, saved-register and bounded SDK/GTE fixtures. Slot
searches and SquareRoot0 execute; the route-exhaustion debug menu is supplied.
These isolated state operations do not establish ordinary gameplay or editor UI.
"""

from functools import lru_cache
import hashlib
import itertools
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_placement import PLACEMENTS, ROUTES
from check_actor_thinking import ThinkingMachine
from check_backgrounds import value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, SQRT, Machine, signed
from check_graphics import put
from check_map_models import owned
from check_sprite_spawns import half
from check_water_effects import peek

ADD, NEAREST, FIND_ROUTE, APPEND, THINKING = (
    0x80039268,
    0x80039854,
    0x80039E4C,
    0x80039EEC,
    0x8003A28C,
)
FIND_PLACEMENT, CLEAR_ROUTE, MENU = 0x80038F48, 0x80039E90, 0x80014AF0
CAMERA, ACTOR, ORIGIN, INPUT, OUTPUT = (
    0x8008EBD4,
    0x80110000,
    0x80112000,
    0x80112100,
    0x80112200,
)
MESSAGE, MENU_ENTRIES = 0x8001293C, 0x800836C0
SOURCES = (
    (ADD, "actor_placement_add"),
    (NEAREST, "actor_placement_nearest"),
    (FIND_ROUTE, "actor_route_find_free"),
    (APPEND, "actor_route_append"),
    (THINKING, "actor_placement_thinking"),
    (FIND_PLACEMENT, "actor_placement_find_free"),
    (CLEAR_ROUTE, "actor_placement_route_clear"),
)
BOUNDARIES = {
    FIND_ROUTE: ("route_slot", 0),
    FIND_PLACEMENT: ("placement_slot", 0),
    SQRT: ("sqrt", 1),
    MENU: ("menu", 2),
}


class EditMachine(ThinkingMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.code = code or {}
        self.events, self.counts, self.changes = [], {}, {}
        for address, binary in self.code.values():
            put(self, address, binary)
        for entry in {*(entry for entry, _ in SOURCES), *BOUNDARIES}:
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
        self.events.append((name, *args))
        index = self.counts.get(name, 0)
        self.counts[name] = index + 1
        for at, changed in self.changes.get((name, index), ()):
            put(self, at, changed)
        if address == MENU:
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0xDEADBEEF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def state_for():
    state = owned(
        (),
        (
            (PLACEMENTS - 160, ROUTES + 22 * 132 + 160 - (PLACEMENTS - 160)),
            (CAMERA - 8, 20),
            (ACTOR - 8, 0x580),
            (ORIGIN - 8, 0x230),
        ),
    )
    for i in range(40):
        half(state, PLACEMENTS + i * 24, -1)
    for i in range(22):
        patch(state, ROUTES + i * 132, struct.pack("<2h", -1, 0))
    word(state, CAMERA, ACTOR)
    word(state, ACTOR + 44, ORIGIN)
    word(state, ACTOR + 0x400 + 44, INPUT + 64)
    patch(state, ORIGIN, struct.pack("<4i", 1000, -2000, 3000, 1234))
    patch(state, INPUT, struct.pack("<4i", 100, -200, 300, 0))
    patch(state, INPUT + 64, struct.pack("<4i", -4000, 5000, -6000, -1))
    return state


class ExpectedEdit:
    def __init__(self, state, sqrt, changes):
        self.state, self.sqrt, self.changes = state, sqrt, changes
        self.events, self.counts = [], {}

    def event(self, name, *args):
        self.events.append((name, *(arg & 0xFFFFFFFF for arg in args)))
        index = self.counts.get(name, 0)
        self.counts[name] = index + 1
        for at, data in self.changes.get((name, index), ()):
            patch(self.state, at, data)

    def find(self, routes):
        self.event("route_slot" if routes else "placement_slot")
        base, stride, first, last = (
            (ROUTES, 132, 1, 20) if routes else (PLACEMENTS, 24, 0, 40)
        )
        return next(
            (
                i
                for i in range(first, last)
                if value(self.state, base + i * stride, "<h") == -1
            ),
            -1,
        )

    def run(self, entry, args):
        m = self.state
        if entry in (FIND_PLACEMENT, FIND_ROUTE):
            return self.find(entry == FIND_ROUTE)
        if entry == ADD:
            kind, thinking, position, yaw = args
            index = self.find(False)
            if index != -1:
                at = PLACEMENTS + index * 24
                half(m, at, kind)
                half(m, at + 4, thinking)
                word(m, at + 8, value(m, position))
                word(m, at + 12, value(m, position + 4))
                z = value(m, position + 8)
                half(m, at + 6, yaw)
                half(m, at + 2, 0)
                word(m, at + 16, z)
            return index
        if entry == THINKING:
            half(m, PLACEMENTS + signed(args[0]) * 24 + 4, args[1])
            return None
        if entry in (APPEND, CLEAR_ROUTE):
            index = signed(args[0])
            if index == -1:
                return None
            at = PLACEMENTS + index * 24
            route_index = value(m, at + 2, "<h")
            if entry == CLEAR_ROUTE:
                if route_index > 0:
                    half(m, at + 2, 0)
                    patch(m, ROUTES + route_index * 132, struct.pack("<2h", -1, 0))
                return None
            if route_index <= 0:
                route_index = self.find(True)
                if route_index == -1:
                    self.event("menu", MESSAGE, MENU_ENTRIES)
                    return None
                half(m, at + 2, route_index)
                half(m, ROUTES + route_index * 132, index)
            route = ROUTES + route_index * 132
            if value(m, route + 2, "<h") < 8:
                point = route + 4 + value(m, route + 2, "<h") * 16
                patch(m, point, peek(m, args[1], 16))
                word(m, route + 8 + value(m, route + 2, "<h") * 16, args[2])
                word(m, route + 16 + value(m, route + 2, "<h") * 16, args[3])
                half(m, route + 2, value(m, route + 2, "<h") + 1)
            return None
        if entry == NEAREST:
            distance, output = args
            distance = signed(distance)
            origin = value(m, value(m, CAMERA) + 44)
            xyz = struct.unpack("<3i", peek(m, origin, 12))
            nearest = -1
            for i in range(40):
                at = PLACEMENTS + i * 24
                if value(m, at, "<h") != -1:
                    point = struct.unpack("<3i", peek(m, at + 8, 12))
                    square = (
                        sum(signed(a - b) ** 2 for a, b in zip(point, xyz)) & 0xFFFFFFFF
                    )
                    self.event("sqrt", square)
                    current = self.sqrt(square)
                    if current < distance:
                        nearest, distance = i, current
            word(m, output, nearest)
            return 0 if nearest == -1 else PLACEMENTS + nearest * 24
        raise ValueError(f"unhandled fixture entry {entry:#x}")


def check_case(machines, sqrt, state, entry, args, label, changes=None, fresh=True):
    for machine in machines:
        machine.events, machine.counts, machine.changes = [], {}, changes or {}
        if fresh:
            for at, data in state.items():
                put(machine, at, bytes(data))
    expected = ExpectedEdit(state, sqrt, changes or {})
    result = expected.run(entry, args)
    for index, machine in enumerate(machines):
        actual = machine.checked_call(entry, *args)
        if result is not None and actual & 0xFFFFFFFF != result & 0xFFFFFFFF:
            raise ValueError(
                f"{label}: machine {index} return {actual:#x} != {result:#x}"
            )
        if machine.events != expected.events:
            raise ValueError(
                f"{label}: machine {index} boundary order differs: {machine.events} != {expected.events}"
            )
        if machine.sqrt_inputs != [
            args[0] for name, *args in expected.events if name == "sqrt"
        ]:
            raise ValueError(f"{label}: squared distances differ")
    try:
        verify(machines, state)
    except ValueError as error:
        raise ValueError(f"{label}: {error}") from error


def check():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before placement editing checks")
    code = {}
    for i, (entry, name) in enumerate(SOURCES):
        address = 0x80150000 + i * 0x10000
        code[entry] = (
            address,
            compile_fixture(ROOT / f"src/game.exe/{name}.c", address),
        )
    machines = [
        EditMachine(original),
        EditMachine(rebuilt),
        EditMachine(original, code),
    ]
    sdk = Machine(original)

    @lru_cache(maxsize=None)
    def sqrt(square):
        return sdk.call(SQRT, square)

    count = 0
    for first in range(41):
        state = state_for()
        for i in range(first):
            half(state, PLACEMENTS + i * 24, -2)
        check_case(
            machines,
            sqrt,
            state,
            ADD,
            (0x12345678, 0xABCD2523, INPUT, -123456),
            f"free placement {first}",
        )
        count += 1
    for kind, thinking, yaw in (
        (-32768, 0, 32767),
        (-1, 65535, -32768),
        (0, 65536, 65535),
        (0x80000000, 0xFFFFFFFF, 0x7FFFFFFF),
    ):
        check_case(
            machines,
            sqrt,
            state_for(),
            ADD,
            (kind, thinking, INPUT, yaw),
            f"placement fields {kind, thinking, yaw}",
        )
        count += 1
    for offset in (-8, 0, 4, 8, 12):
        state = state_for()
        check_case(
            machines,
            sqrt,
            state,
            ADD,
            (0x20, 0x2523, PLACEMENTS + offset, 123),
            f"placement source alias {offset}",
        )
        count += 1
    state = state_for()
    for i in range(40):
        half(state, PLACEMENTS + i * 24, 0)
    check_case(
        machines,
        sqrt,
        state,
        ADD,
        (1, 2, 0, 3),
        "exhausted placement does not read source",
    )
    count += 1
    for first in range(21):
        state = state_for()
        for i in range(first):
            half(state, ROUTES + i * 132, -2)
        check_case(machines, sqrt, state, FIND_ROUTE, (), f"free route {first}")
        count += 1
    for index, route, points in itertools.product(
        (-2, -1, 0, 7, 39, 40),
        (-32768, -1, 0, 1, 19, 20),
        (-2, -1, 0, 1, 7, 8, 9, 32767),
    ):
        state = state_for()
        half(state, PLACEMENTS + index * 24 + 2, route)
        half(state, ROUTES + (route if route > 0 else 1) * 132 + 2, points)
        check_case(
            machines,
            sqrt,
            state,
            APPEND,
            (index, INPUT, 0x80000001, -123),
            f"route append {index, route, points}",
        )
        count += 1
    for route in (-32768, -1, 0):
        state = state_for()
        half(state, PLACEMENTS + 2, route)
        for i in range(20):
            half(state, ROUTES + i * 132, 0)
        check_case(
            machines, sqrt, state, APPEND, (0, 0, 1, 2), f"route exhaustion {route}"
        )
        count += 1
    for points, offset in itertools.product((0, 1, 7), (-4, 0, 4, 8, 16)):
        state = state_for()
        half(state, PLACEMENTS + 2, 1)
        half(state, ROUTES + 132 + 2, points)
        source = ROUTES + 132 + 4 + points * 16 + offset
        check_case(
            machines,
            sqrt,
            state,
            APPEND,
            (0, source, -3, 0x12345678),
            f"route source alias {points, offset}",
        )
        count += 1
    for pad in (0, 2 << 16, 7 << 16, 0xFFFF0007):
        state = state_for()
        half(state, PLACEMENTS + 2, 1)
        half(state, ROUTES + 132 + 2, -1)
        word(state, INPUT + 12, pad)
        check_case(
            machines,
            sqrt,
            state,
            APPEND,
            (0, INPUT, 123, 0x00020007),
            f"negative count overwrites live header {pad:#x}",
        )
        count += 1
    for index, thinking in itertools.product(
        (-2, -1, 0, 7, 39, 40), (0, 65535, 65536, 0x12342523, 0x80000000, 0xABCDEF78)
    ):
        check_case(
            machines,
            sqrt,
            state_for(),
            THINKING,
            (index, thinking),
            f"thinking store {index, thinking}",
        )
        count += 1
    edge_points = (
        (0, 0, 0),
        (3, 4, 0),
        (3000, 0, 0),
        (32767, -32768, 1),
        (46340, 46340, 0),
        (65536, 0, 0),
        (-2147483648, 2147483647, -1),
    )
    for point, distance in itertools.product(
        edge_points, (-2147483648, -1, 0, 1, 5, 2996, 2997, 2147483647)
    ):
        state = state_for()
        patch(state, ORIGIN, bytes(12))
        for i in (0, 19, 39):
            half(state, PLACEMENTS + i * 24, 0 if i != 19 else -2)
            patch(state, PLACEMENTS + i * 24 + 8, struct.pack("<3i", *point))
        check_case(
            machines,
            sqrt,
            state,
            NEAREST,
            (distance, OUTPUT),
            f"nearest arithmetic and ties {point, distance}",
        )
        count += 1
    rng = random.Random(0x39854)
    for sample in range(120):
        state = state_for()
        origin = [signed(rng.getrandbits(32)) for _ in range(3)]
        patch(state, ORIGIN, struct.pack("<3i", *origin))
        for i in range(40):
            half(state, PLACEMENTS + i * 24, rng.choice((-1, -2, 0, 0x20)))
            patch(
                state,
                PLACEMENTS + i * 24 + 8,
                struct.pack("<3i", *(signed(rng.getrandbits(32)) for _ in range(3))),
            )
        check_case(
            machines,
            sqrt,
            state,
            NEAREST,
            (rng.randrange(-1, 100000), OUTPUT),
            f"nearest mixed state {sample}",
        )
        count += 1
    mutations = (
        (
            ADD,
            (1, 2, INPUT, 3),
            {
                ("placement_slot", 0): [
                    (PLACEMENTS, struct.pack("<h", 0)),
                    (INPUT, struct.pack("<i", -999)),
                ]
            },
        ),
        (
            APPEND,
            (0, INPUT, 1, 2),
            {("route_slot", 0): [(ROUTES + 132, struct.pack("<2h", 0, 8))]},
        ),
        (
            APPEND,
            (0, INPUT, 1, 2),
            {("route_slot", 0): [(ROUTES + 132 + 2, struct.pack("<h", 8))]},
        ),
        (
            NEAREST,
            (2147483647, OUTPUT),
            {
                ("sqrt", 0): [
                    (CAMERA, struct.pack("<I", ACTOR + 0x400)),
                    (ORIGIN, bytes(12)),
                ]
            },
        ),
        (
            NEAREST,
            (2147483647, OUTPUT),
            {
                ("sqrt", 0): [
                    (PLACEMENTS + 24, struct.pack("<h", 0)),
                    (PLACEMENTS + 32, struct.pack("<3i", 1000, -2000, 3000)),
                ]
            },
        ),
    )
    for index, (entry, args, changes) in enumerate(mutations):
        state = state_for()
        half(state, PLACEMENTS, 0 if entry == NEAREST else -1)
        half(state, PLACEMENTS + 2, 0)
        check_case(
            machines, sqrt, state, entry, args, f"live mutation {index}", changes
        )
        count += 1
    for output in (PLACEMENTS, PLACEMENTS + 20, CAMERA):
        state = state_for()
        half(state, PLACEMENTS, 0)
        patch(state, PLACEMENTS + 8, peek(state, ORIGIN, 12))
        check_case(
            machines,
            sqrt,
            state,
            NEAREST,
            (1, output),
            f"nearest output alias {output:#x}",
        )
        count += 1
    state = state_for()
    steps = [(ADD, (0x20, 0x2523, INPUT, 0))]
    steps += [(APPEND, (0, INPUT, i, i * 30)) for i in range(10)]
    steps += [
        (CLEAR_ROUTE, (0,)),
        (APPEND, (0, INPUT, 4, -1)),
        (THINKING, (0, 0x114)),
        (NEAREST, (100000, OUTPUT)),
        (CLEAR_ROUTE, (0,)),
    ]
    for i, (entry, args) in enumerate(steps):
        check_case(
            machines,
            sqrt,
            state,
            entry,
            args,
            f"carried placement/route step {i}",
            fresh=i == 0,
        )
    print(
        f"Placement editing: {count} cases and {len(steps)} carried steps pass retail/rebuilt/independent C; full guarded state, SDK distance inputs, call order, return values and ABI"
    )


if __name__ == "__main__":
    check()
