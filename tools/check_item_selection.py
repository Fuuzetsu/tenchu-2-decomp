#!/usr/bin/env python3
"""Check inventory search, cursor/highlight changes and complete selection refresh.

All four retail routines and separately linked C execute with owned actors,
icons and globals. These are CPU behavior checks, not rendering or play evidence.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, word
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_map_models import owned
from check_map_objects import number
from check_sprite_spawns import half

COUNT, FIND, SELECT, REFRESH = 0x8005176C, 0x800517C8, 0x800518CC, 0x80051A94
ICONS, ROW, PLAYER = 0x800C6450, 0x8008E98C, 0x8008E9C4
ACTOR, OTHER, OUTPUT = 0x80140008, 0x80141008, 0x80142008
ENTRIES = (COUNT, FIND, SELECT, REFRESH)

MAIN_SYMBOLS = {
    "CountActorItems": COUNT,
    "FindActorItem": FIND,
    "SelectActorItem": SELECT,
    "RefreshActorItemSelection": REFRESH,
    "ItemIcons": ICONS,
    "ItemSelectionRow": ROW,
    "PlayerActor": PLAYER,
}


class SelectionMachine(ThinkingMachine):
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
        super().__init__(image, gp=gp)
        self.symbols = symbols
        self.events, self.mutations = [], {}
        self.routes = dict(routes)
        for address, contents in code:
            put(self, address, contents)
        for address, contents, entries in sources:
            self.load_source(address, contents, entries)
            self.routes.update((entry, address + offset) for entry, offset in entries)
        self.redirects = self.routes
        self.canonical = {target: entry for entry, target in self.routes.items()}
        for entry in self.routes:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        for name in (
            "CountActorItems",
            "FindActorItem",
            "SelectActorItem",
            "RefreshActorItemSelection",
        ):
            entry = self.routes.get(symbols[name], symbols[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def observe(self, cpu, address, size, data):
        entry = self.canonical.get(address, address)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if entry == self.symbols["CountActorItems"]:
            event = ("count", *args[:3])
        elif entry == self.symbols["FindActorItem"]:
            event = ("find", args[0], args[1] & 255, *map(signed, args[2:]))
        elif entry == self.symbols["SelectActorItem"]:
            event = ("select", args[0], signed(args[1]))
        else:
            event = ("refresh", args[0])
        self.events.append(event)
        for target, contents in self.mutations.get(event[0], ()):
            put(self, target, contents)


class ExpectedSelection:
    def __init__(self, state, mutations=(), symbols=MAIN_SYMBOLS):
        self.symbols = symbols
        self.state, self.events, self.mutations = state, [], dict(mutations)

    def read(self, address, fmt="<i"):
        return number(self.state, address, fmt)

    def emit(self, *event):
        self.events.append(event)
        for address, contents in self.mutations.get(event[0], ()):
            patch(self.state, address, contents)

    def count(self, actor, kinds=0, quantity=0):
        self.emit("count", actor, kinds, quantity)
        inventory = [self.read(actor + 0x150 + i, "<B") for i in range(21)]
        count, total = sum(bool(value) for value in inventory), sum(inventory)
        if kinds:
            half(self.state, kinds, count)
        if quantity:
            word(self.state, quantity, total)
        return count

    def find(self, actor, current, count, previous):
        current, count, previous = current & 255, signed(count), signed(previous)
        self.emit("find", actor, current, count, previous)
        if not count:
            return current
        order = range(20, -1, -1) if previous else range(1, 22)
        available = [
            (current + step) % 21
            for step in order
            if self.read(actor + 0x150 + (current + step) % 21, "<B")
        ]
        return available[count - 1] if 0 < count <= len(available) else 255

    def select(self, actor, previous):
        previous = signed(previous)
        self.emit("select", actor, previous)
        old = self.read(actor + 26, "<B")
        if old & 128:
            return
        maximum = self.count(actor) - 1
        selected = self.find(actor, self.read(actor + 26, "<B"), 1, previous)
        patch(self.state, actor + 26, bytes([selected]))
        if selected & 128 or actor != self.read(self.symbols["PlayerActor"], "<I"):
            return
        patch(self.state, self.symbols["ItemIcons"] + 36 * old + 20, bytes([96] * 3))
        row = self.read(self.symbols["ItemSelectionRow"], "<h")
        if maximum < 5:
            if previous:
                row = short(row - 1)
                if row < 0:
                    row = maximum
            else:
                if self.read(actor + 0x150 + old, "<B"):
                    row = short(row + 1)
                if row > maximum:
                    row = 0
        elif previous:
            if row > 0:
                row -= 1
        elif row < 4 and self.read(actor + 0x150 + old, "<B"):
            row = short(row + 1)
        half(self.state, self.symbols["ItemSelectionRow"], min(row, maximum))
        patch(
            self.state, self.symbols["ItemIcons"] + 36 * selected + 20, bytes([128] * 3)
        )

    def refresh(self, actor):
        self.emit("refresh", actor)
        selected = self.read(actor + 26, "<B")
        if self.read(actor + 0x150 + selected, "<B"):
            self.select(actor, 0)
            self.select(actor, 1)
        else:
            self.select(actor, 0)


def initial(
    machines,
    inventory,
    selected=0,
    row=0,
    player=ACTOR,
    mutations=(),
    symbols=MAIN_SYMBOLS,
):
    state = owned(
        (),
        (
            (ACTOR - 8, 0x260),
            (OTHER - 8, 0x260),
            (OUTPUT - 8, 40),
            (symbols["ItemIcons"] - 8, 128 * 36 + 16),
            (symbols["ItemSelectionRow"] - 8, 18),
            (symbols["PlayerActor"] - 8, 20),
        ),
    )
    patch(state, ACTOR + 26, bytes([selected]))
    patch(state, ACTOR + 0x150, bytes(256))
    patch(state, ACTOR + 0x150, bytes(inventory))
    half(state, symbols["ItemSelectionRow"], row)
    word(state, symbols["PlayerActor"], player)
    for machine in machines:
        machine.mutations = dict(mutations)
        for address, contents in state.items():
            put(machine, address, bytes(contents))
    return ExpectedSelection(state, mutations, symbols)


def inventories():
    return [
        [255 if i in indices else 0 for i in range(21)]
        for indices in ((), (0,), (20,), (1, 8), (0, 4, 10, 12, 20), range(6))
    ] + [[1] * 21, list(range(235, 256))]


def count_checks(machines, symbols=MAIN_SYMBOLS):
    cases = 0
    for inventory, (kinds, quantity) in itertools.product(
        inventories(),
        (
            (0, 0),
            (OUTPUT, 0),
            (0, OUTPUT),
            (OUTPUT, OUTPUT + 4),
            (OUTPUT, OUTPUT),
            (OUTPUT + 2, OUTPUT),
            (ACTOR + 0x150, ACTOR + 0x154),
        ),
    ):
        expected = initial(machines, inventory, symbols=symbols)
        result = expected.count(ACTOR, kinds, quantity)
        run(
            machines,
            expected.state,
            symbols["CountActorItems"],
            (ACTOR, kinds, quantity),
            result=result,
            events=expected.events,
        )
        cases += 1
    return cases


def search_checks(machines, symbols=MAIN_SYMBOLS):
    cases = 0
    for inventory, current, count, previous in itertools.product(
        inventories(),
        (0, 1, 20, 21, 127, 128, 255, 0x10003, -1),
        (-2147483648, -1, 0, 1, 2, 21, 22, 0x10001),
        (0, 1, -1, 0x10000),
    ):
        expected = initial(machines, inventory, symbols=symbols)
        result = expected.find(ACTOR, current, count, previous)
        run(
            machines,
            expected.state,
            symbols["FindActorItem"],
            (ACTOR, current, count, previous),
            result=result,
            events=expected.events,
        )
        cases += 1
    return cases


def selection_case(
    machines, entry=None, previous=0, *, symbols=MAIN_SYMBOLS, **settings
):
    entry = symbols["SelectActorItem"] if entry is None else entry
    expected = initial(machines, symbols=symbols, **settings)
    if entry == symbols["SelectActorItem"]:
        expected.select(ACTOR, previous)
    else:
        expected.refresh(ACTOR)
    run(
        machines,
        expected.state,
        entry,
        (ACTOR, previous) if entry == symbols["SelectActorItem"] else (ACTOR,),
        events=expected.events,
    )


def selection_checks(machines, symbols=MAIN_SYMBOLS):
    cases = 0
    for inventory, selected, row, previous in itertools.product(
        inventories(),
        (0, 1, 20, 21, 127, 128, 255),
        (-32768, -1, 0, 3, 4, 5, 32767),
        (0, 1, -1, 0x10000),
    ):
        selection_case(
            machines,
            symbols=symbols,
            inventory=inventory,
            selected=selected,
            row=row,
            previous=previous,
        )
        cases += 1
    for inventory, selected in itertools.product(inventories(), (0, 20, 127, 255)):
        selection_case(
            machines,
            symbols=symbols,
            inventory=inventory,
            selected=selected,
            player=OTHER,
            row=7,
        )
        cases += 1
    for mutations in (
        {"count": [(ACTOR + 26, b"\x14")]},
        {"count": [(ACTOR + 26, b"\xff")]},
        {"find": [(ACTOR + 26, b"\x80")]},
        {"find": [(symbols["PlayerActor"], struct.pack("<I", OTHER))]},
        {"find": [(ACTOR + 0x150, bytes(21))]},
        {"find": [(ACTOR + 0x150, bytes([0, 1] + [0] * 19))]},
        {"count": [(symbols["ItemSelectionRow"], struct.pack("<h", 32767))]},
    ):
        selection_case(
            machines, symbols=symbols, inventory=[1] * 21, mutations=mutations
        )
        cases += 1
    return cases


def refresh_checks(machines, symbols=MAIN_SYMBOLS):
    cases = 0
    for inventory, selected, row, player in itertools.product(
        inventories(), (0, 1, 20, 21, 127, 128, 255), (-1, 0, 4), (ACTOR, OTHER)
    ):
        selection_case(
            machines,
            symbols=symbols,
            entry=symbols["RefreshActorItemSelection"],
            inventory=inventory,
            selected=selected,
            row=row,
            player=player,
        )
        cases += 1
    for mutation in (bytes(21), bytes([0, 1] + [0] * 19)):
        selection_case(
            machines,
            symbols=symbols,
            entry=symbols["RefreshActorItemSelection"],
            inventory=[1] * 21,
            mutations={"select": [(ACTOR + 0x150, mutation)]},
        )
        cases += 1
    expected = initial(machines, [2] * 21, selected=20, row=4, symbols=symbols)
    for item in range(20, -1, -1):
        patch(expected.state, ACTOR + 0x150 + item, b"\0", machines)
        expected.events.clear()
        expected.refresh(ACTOR)
        run(
            machines,
            expected.state,
            symbols["RefreshActorItemSelection"],
            (ACTOR,),
            events=expected.events,
        )
        cases += 1
    return cases


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before selection checks")
    selection = compile_fixture(
        ROOT / "src/game.exe/item_selection.c", 0x801A0000, ("ItemSelectionRow",)
    )
    refresh = compile_fixture(ROOT / "src/game.exe/item_refresh.c", 0x801B0000)
    routes = [(entry, 0x801A0000 + entry - COUNT) for entry in (COUNT, FIND, SELECT)]
    routes.append((REFRESH, 0x801B0000))
    machines = [
        SelectionMachine(original),
        SelectionMachine(rebuilt),
        SelectionMachine(
            original, routes, ((0x801A0000, selection), (0x801B0000, refresh))
        ),
    ]
    for label, checks in (
        ("count", count_checks),
        ("search", search_checks),
        ("selection", selection_checks),
        ("refresh", refresh_checks),
    ):
        print(
            f"Item {label}: {checks(machines)} owned cases pass retail/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
