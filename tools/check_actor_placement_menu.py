#!/usr/bin/env python3
"""Check retained placement menu helpers using the owned-state/ABI fixture.

The actual SDK sprintf executes. These bounded CPU checks cover formatting,
unchecked table reads, live callback changes and overlapping outputs; they do
not establish that the retained menu is reachable during ordinary play.
"""

import hashlib
import itertools
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_layout import ScanStop, digest
from check_actor_placement import PLACEMENTS, ROUTES
from check_actor_thinking import ThinkingMachine
from check_backgrounds import value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, signed
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half
from check_water_effects import peek

FORMAT_ROUTE, MENU_TEXT, SPRINTF = 0x8003A044, 0x8003A1A8, 0x80080710
DEFINITIONS, OUTPUT, CODE = 0x800D74E4, 0x80110000, 0x800F0000
HEADER, POINT, SEPARATOR = 0x80012960, 0x80012974, 0x80012988
TABLES = (0x800836D0, 0x800836F4, 0x80083708, 0x80083728)
ACTIONS = (0x8008E864, 0x8008E86C, 0x8008E874, 0x8008E87C, 0x8008E880)


class PlacementMenuMachine(ThinkingMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.code = code
        self.events, self.changes, self.regions = [], {}, ()
        self.scan_stop = False
        if code:
            put(self, CODE, code)
        for entry in (FORMAT_ROUTE, MENU_TEXT, SPRINTF):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.scan)

    def boundary(self, cpu, address, size, data):
        if self.code and address in (FORMAT_ROUTE, MENU_TEXT):
            cpu.reg_write(mips.UC_MIPS_REG_PC, CODE + address - FORMAT_ROUTE)
        if address != SPRINTF:
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        if args[1] == POINT:
            args += struct.unpack(
                "<3I", get(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, 12)
            )
        state = {at: get(self, at, length) for at, length in self.regions}
        index = len(self.events)
        self.events.append((args, digest(state)))
        for at, changed in self.changes.get(index, ()):
            put(self, at, changed)

    def scan(self, cpu, access, address, size, data_value, data):
        if self.scan_stop and address | 0x80000000 == DEFINITIONS + 64 * 24:
            raise ScanStop((address | 0x80000000, size))


def state_for(image):
    state = owned(
        (),
        (
            (PLACEMENTS - 512, ROUTES + 22 * 132 + 512 - (PLACEMENTS - 512)),
            (DEFINITIONS - 128, 64 * 24 + 256),
            (TABLES[0] - 128, 512),
            (ACTIONS[0] - 8, 48),
            (OUTPUT - 8, 1024 + 16),
        ),
    )
    start = ACTIONS[0] - 8 - 0x80011800
    patch(state, ACTIONS[0] - 8, image[start : start + 48])
    for i in range(64):
        half(state, DEFINITIONS + i * 24, -2000 + i)
        word(state, DEFINITIONS + i * 24 + 4, OUTPUT + 768 + i)
    for i in range(40):
        word(state, TABLES[0] + i * 4, 0x80120000 + i * 13)
    half(state, PLACEMENTS, 17)
    half(state, PLACEMENTS + 2, 0)
    half(state, PLACEMENTS + 4, 0x2523)
    half(state, DEFINITIONS + 24 * 3, 17)
    half(state, ROUTES + 2, 3)
    for i in range(10):
        patch(
            state,
            ROUTES + 4 + i * 16,
            struct.pack("<4i", -1001 * i, i % 5, 999 * i, 17 - i),
        )
    return state


class ExpectedPlacementMenu:
    def __init__(self, image, state, changes):
        self.image, self.state, self.changes = image, state, changes
        self.events = []

    def string(self, at):
        result = bytearray()
        for offset in range(256):
            address = at + offset
            for base, region in self.state.items():
                if base <= address < base + len(region):
                    byte = region[address - base]
                    break
            else:
                byte = self.image[address - 0x80011800]
            if not byte:
                return bytes(result)
            result.append(byte)
        raise ValueError("fixture string exceeded its bounded region")

    def format(self, destination, template, *args):
        call = tuple(arg & 0xFFFFFFFF for arg in (destination, template, *args))
        index = len(self.events)
        self.events.append((call, digest(self.state)))
        for at, changed in self.changes.get(index, ()):
            patch(self.state, at, changed)
        fields = tuple(
            self.string(arg) if template == POINT and i == 3 else signed(arg)
            for i, arg in enumerate(args)
        )
        patch(self.state, destination, self.string(template) % fields + b"\0")

    def run(self, entry, index, output):
        m = self.state
        if entry == MENU_TEXT:
            placement = PLACEMENTS + signed(index) * 24
            kind = value(m, placement, "<h")
            definition = DEFINITIONS
            while value(m, definition, "<h") != kind:
                definition += 24
                if definition == DEFINITIONS + 64 * 24:
                    raise ScanStop((definition, 2))
            name = value(m, definition + 4)
            word(m, output + 12, SEPARATOR)
            word(m, output + 4, name)
            for slot, table in enumerate(TABLES):
                nibble = (value(m, placement + 4, "<H") >> (slot * 4)) & 15
                word(m, output + 20 + slot * 8, value(m, table + nibble * 4))
            return None
        if signed(index) == -1:
            return -1
        route = ROUTES + value(m, PLACEMENTS + signed(index) * 24 + 2, "<h") * 132
        self.format(output, HEADER, index, value(m, route + 2, "<h"))
        point = 0
        while point < value(m, route + 2, "<h"):
            x, action, z, wait = struct.unpack(
                "<4i", peek(m, route + 4 + point * 16, 16)
            )
            x = abs(x) // 1000 * (-1 if x < 0 else 1)
            z = abs(z) // 1000 * (-1 if z < 0 else 1)
            point += 1
            self.format(output + point * 64, POINT, point, x, z, ACTIONS[action], wait)
        return value(m, route + 2, "<h")


def check_case(machines, image, state, entry, args, label, changes=None, stop=False):
    changes = changes or {}
    for machine in machines:
        machine.events, machine.changes, machine.scan_stop = [], changes, stop
        machine.regions = [(at, len(data)) for at, data in state.items()]
        for at, data in state.items():
            put(machine, at, bytes(data))
    expected = ExpectedPlacementMenu(image, state, changes)
    try:
        result = expected.run(entry, *args)
    except ScanStop as error:
        if not stop:
            raise
        result = error.args
    for i, machine in enumerate(machines):
        try:
            actual = machine.checked_call(entry, *args)
        except ScanStop as error:
            if not stop:
                raise
            actual = error.args
        if result is not None and actual != result:
            raise ValueError(
                f"{label}: machine {i} returned {actual}, expected {result}"
            )
        if machine.events != expected.events:
            raise ValueError(f"{label}: machine {i} formatting order/state differs")
    verify(machines, state)


def check():
    image = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(image).hexdigest() != spec["sha256"] or rebuilt != image:
        raise ValueError("run the exact GAME.EXE build first")
    code = compile_fixture(
        ROOT / "src/game.exe/actor_placement_menu.c", CODE, rodata_address=CODE + 0x8000
    )
    machines = [
        PlacementMenuMachine(image),
        PlacementMenuMachine(rebuilt),
        PlacementMenuMachine(image, code),
    ]
    routes = menus = 0
    for index, route_index, count in itertools.product(
        (-2, -1, 0, 39, 40), (-1, 0, 1, 19, 20), (-32768, -1, 0, 1, 5, 8, 9)
    ):
        state = state_for(image)
        route = ROUTES + route_index * 132
        for point in range(10):
            patch(
                state,
                route + 4 + point * 16,
                struct.pack("<4i", -1001, point % 5, 999, -17),
            )
        half(state, route + 2, count)
        half(state, PLACEMENTS + index * 24 + 2, route_index)
        check_case(
            machines,
            image,
            state,
            FORMAT_ROUTE,
            (index, OUTPUT),
            f"route {index, route_index, count}",
        )
        routes += 1
    edges = (-2147483648, -1001, -1000, -999, -1, 0, 1, 999, 1000, 1001, 2147483647)
    for x, z in itertools.product(edges, repeat=2):
        state = state_for(image)
        half(state, ROUTES + 2, 5)
        for point in range(5):
            patch(
                state,
                ROUTES + 4 + point * 16,
                struct.pack("<4i", x, point, z, edges[point * 2]),
            )
        check_case(
            machines, image, state, FORMAT_ROUTE, (0, OUTPUT), f"coordinates {x, z}"
        )
        routes += 1
    changes = (
        {0: [(ROUTES + 2, struct.pack("<h", 0))]},
        {0: [(ROUTES + 2, struct.pack("<h", 8))]},
        {1: [(ROUTES + 2, struct.pack("<h", 1))]},
        {1: [(ROUTES + 2, struct.pack("<h", -1))]},
        {1: [(ROUTES + 20, struct.pack("<4i", -2147483648, 4, 2147483647, -1))]},
        {1: [(ACTIONS[0], b"LIVE\0")]},
        {0: [(PLACEMENTS + 2, struct.pack("<h", 19))]},
    )
    for change in changes:
        check_case(
            machines,
            image,
            state_for(image),
            FORMAT_ROUTE,
            (0, OUTPUT),
            f"live route {change}",
            change,
        )
        routes += 1
    for output in (PLACEMENTS, PLACEMENTS - 24, ROUTES + 4 + 8 * 16):
        state = state_for(image)
        check_case(
            machines,
            image,
            state,
            FORMAT_ROUTE,
            (0, output),
            f"aliased route output {output:#x}",
        )
        routes += 1
    rng = random.Random(0x3A1A8)
    thinking = {0, 65535, 0x2523, 0x2326}
    thinking.update(nibble << (slot * 4) for slot in range(4) for nibble in range(16))
    thinking.update(rng.getrandbits(16) for _ in range(256))
    for mode in sorted(thinking):
        state = state_for(image)
        half(state, PLACEMENTS + 4, mode)
        check_case(
            machines, image, state, MENU_TEXT, (0, OUTPUT), f"thinking {mode:#x}"
        )
        menus += 1
    for index, definition, kind in itertools.product(
        (-2, 0, 39, 40), (0, 1, 17, 63), (-32768, -1, 0, 32767)
    ):
        state = state_for(image)
        half(state, PLACEMENTS + index * 24, kind)
        half(state, DEFINITIONS + definition * 24, kind)
        check_case(
            machines,
            image,
            state,
            MENU_TEXT,
            (index, OUTPUT),
            f"definition {index, definition, kind}",
        )
        menus += 1
    for output in (
        *(PLACEMENTS - offset for offset in (0, 8, 16, 24, 32, 40)),
        DEFINITIONS + 3 * 24 - 8,
        *(table - offset for table in TABLES for offset in (4, 12, 20, 28)),
    ):
        state = state_for(image)
        check_case(
            machines,
            image,
            state,
            MENU_TEXT,
            (0, output),
            f"aliased menu output {output:#x}",
        )
        menus += 1
    state = state_for(image)
    half(state, PLACEMENTS, 12345)
    half(state, DEFINITIONS, -1)
    check_case(
        machines,
        image,
        state,
        MENU_TEXT,
        (0, OUTPUT),
        "unbounded definition search",
        stop=True,
    )
    menus += 1
    print(
        f"Placement menus: {routes} route cases, {menus} label cases pass retail/rebuilt/independent C; actual sprintf, live data, overlapping outputs, full guards and returning ABI; missing definition stops at the owned boundary"
    )


if __name__ == "__main__":
    check()
