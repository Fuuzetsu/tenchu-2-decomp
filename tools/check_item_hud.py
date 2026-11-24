#!/usr/bin/env python3
"""Check item-strip traversal and pickup-notification drawing against retail.

Owned cases supply numeric submission boundaries and execute the real inventory
search. Private integration reuses all existing HUD records with actual numeric C.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch, run, word
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_hud import (
    ACTORS,
    CODE,
    ITEMS,
    NOTICES,
    NUMBER,
    PICKUP,
    PLAYER,
    ROW,
    SELECTION,
    HudMachine,
    replay,
    seed,
    setup,
)
from check_item_selection import FIND, ExpectedSelection
from check_item_selection import MAIN_SYMBOLS as SELECTION_SYMBOLS
from check_map_models import owned
from check_sprite_spawns import half
from check_water_effects import peek

NOTIFY = 0x80051C4C
ITEM_CODE, NOTICE_CODE = CODE + 0x1000, CODE + 0x2000
MAIN_SYMBOLS = {
    **SELECTION_SYMBOLS,
    "NotifyItemPickup": PICKUP,
    "DrawPickupNotifications": NOTIFY,
    "ItemNotifications": NOTICES,
}


class ItemHudMachine(HudMachine):
    def __init__(self, image, hud=None, items=None, notices=None):
        super().__init__(image, hud)
        self.bounded_numbers = True
        entries = {PICKUP, NOTIFY, FIND}
        for entry, address, code in (
            (ITEMS, ITEM_CODE, items),
            (PICKUP, NOTICE_CODE, notices),
        ):
            if not code:
                continue
            put(self, address, code)
            for original in (PICKUP, NOTIFY) if entry == PICKUP else (ITEMS,):
                target = address + original - entry
                self.routes[original] = target
                self.canonical[target] = original
                entries.add(target)
        for at in entries:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def observe(self, cpu, address, size, data):
        if address in self.routes:
            super().observe(cpu, address, size, data)
            return
        entry = self.canonical.get(address, address)
        if entry in (PICKUP, NOTIFY, FIND) or (
            entry == NUMBER and self.bounded_numbers
        ):
            self.entries[entry] += 1
            args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
            if entry == NOTIFY:
                self.emit(("notifications",))
            elif entry == FIND:
                self.emit(
                    ("find", args[0], args[1] & 255, signed(args[2]), signed(args[3]))
                )
            elif entry == NUMBER:
                self.emit(
                    (
                        "number",
                        signed(args[0]),
                        short(args[1]),
                        short(args[2]),
                        signed(args[3]),
                    )
                )
                cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
                cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
            return
        super().observe(cpu, address, size, data)


class ExpectedItemHud(ExpectedSelection):
    def __init__(self, state, changes=None, symbols=MAIN_SYMBOLS):
        super().__init__(state, symbols=symbols)
        self.changes, self.indices = changes or {}, {}

    def emit(self, *event):
        index = self.indices.get(event[0], 0)
        self.indices[event[0]] = index + 1
        self.events.append(event)
        for at, data in self.changes.get((event[0], index), ()):
            patch(self.state, at, data)

    def sprite(self, at):
        self.emit("sprite", at, 1, bytes(peek(self.state, at, 36)))

    def pickup(self, item):
        self.emit("pickup", signed(item))
        notices = self.symbols["ItemNotifications"]
        index = next((i for i in range(4) if self.read(notices + i * 4, "<h") < 0), 4)
        if index == 4:
            for i in range(3):
                patch(
                    self.state,
                    notices + i * 4,
                    peek(self.state, notices + (i + 1) * 4, 4),
                )
            index = 3
        half(self.state, notices + index * 4, item)
        half(self.state, notices + index * 4 + 2, 60)
        return index

    def notifications(self):
        self.emit("notifications")
        x = 128
        for i in range(4):
            at = self.symbols["ItemNotifications"] + i * 4
            if self.read(at, "<h") < 0:
                continue
            if self.read(at + 2, "<h") & 2:
                half(
                    self.state,
                    self.symbols["ItemIcons"] + self.read(at, "<h") * 36 + 4,
                    x,
                )
                half(
                    self.state,
                    self.symbols["ItemIcons"] + self.read(at, "<h") * 36 + 6,
                    58,
                )
                self.sprite(self.symbols["ItemIcons"] + self.read(at, "<h") * 36)
            x = short(x - 24)
            half(self.state, at + 2, self.read(at + 2, "<h") - 1)
        for _ in range(4):
            if self.read(self.symbols["ItemNotifications"], "<h") < 0 or self.read(
                self.symbols["ItemNotifications"] + 2, "<h"
            ):
                break
            for i in range(3):
                patch(
                    self.state,
                    self.symbols["ItemNotifications"] + i * 4,
                    peek(
                        self.state, self.symbols["ItemNotifications"] + (i + 1) * 4, 4
                    ),
                )
            half(self.state, self.symbols["ItemNotifications"] + 12, -1)

    def items(self):
        self.emit("items")
        player = self.symbols["PlayerActor"]
        row = self.symbols["ItemSelectionRow"]
        icons = self.symbols["ItemIcons"]
        selection = icons + 21 * 36
        actor = self.read(player, "<I")
        selected = self.read(actor + 26, "<B")
        if selected & 128:
            return
        first = self.find(actor, selected, self.read(row, "<h"), 1)
        if first & 128:
            return
        selected = self.read(self.read(player, "<I") + 26, "<B")
        displayed, x = 0, 128
        for step in range(21):
            item = (first + step) % 21
            amount = self.read(self.read(player, "<I") + 0x150 + item, "<B")
            if not amount:
                continue
            if item:
                self.emit("number", amount, x + 8, 94, 1)
            icon = icons + item * 36
            half(self.state, icon + 4, x)
            half(self.state, icon + 6, 86)
            self.sprite(icon)
            if item == selected and self.read(
                self.read(player, "<I") + 0x150 + selected, "<B"
            ):
                half(self.state, selection + 4, x)
                half(self.state, selection + 6, 86)
                word(self.state, selection + 32, self.read(selection + 32) - 0x4000)
                self.sprite(selection)
                half(self.state, row, displayed)
            displayed += 1
            x -= 24
            if displayed == 5:
                break
        self.notifications()
        if "TrialItemCarriers" in self.symbols:
            x = -40
            for index in range(4):
                if self.read(
                    self.symbols["TrialItemCarriers"] + index * 4, "<I"
                ) != self.read(player, "<I"):
                    continue
                # The signed kind is reloaded for each write and submission.
                entry = self.symbols["TrialCarrierItemKinds"] + index * 2
                half(self.state, icons + self.read(entry, "<h") * 36 + 4, x)
                half(self.state, icons + self.read(entry, "<h") * 36 + 6, 88)
                self.sprite(icons + self.read(entry, "<h") * 36)
                if index:
                    x += 24


def notification_check(machines, notices, changes=None, symbols=MAIN_SYMBOLS):
    state = owned((), ((symbols["ItemIcons"] - 8, 128 * 36 + 16),))
    for i, (item, ticks) in enumerate(notices):
        patch(
            state, symbols["ItemNotifications"] + i * 4, struct.pack("<2h", item, ticks)
        )
    for machine in machines:
        machine.events.clear()
        machine.indices.clear()
        machine.mutations = changes or {}
        for address, data in state.items():
            put(machine, address, bytes(data))
    expected = ExpectedItemHud(state, changes, symbols)
    expected.notifications()
    run(
        machines,
        state,
        symbols["DrawPickupNotifications"],
        result=0,
        events=expected.events,
    )


def notification_checks(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for mask, ticks in itertools.product(
        range(16), (-32768, -1, 0, 1, 2, 3, 4, 59, 60, 32767)
    ):
        notices = [
            (item if mask & (1 << i) else -1, ticks)
            for i, item in enumerate((0, 7, 20, 21))
        ]
        notification_check(machines, notices, symbols=symbols)
        count += 1
    for notices in (
        ((0, 2), (1, 1), (2, 1), (3, 1)),
        ((0, 1), (1, 1), (2, 2), (3, 1)),
        ((-32768, 0), (1, 1), (2, 1), (3, 1)),
        ((40, 2), (-2, -32768), (60, 3), (21, 1)),
    ):
        notification_check(machines, notices, symbols=symbols)
        count += 1
    for index in range(4):
        changes = {
            ("sprite", index): [
                (
                    symbols["ItemNotifications"],
                    struct.pack("<8h", 20, 1, 19, 0, -1, -32768, 0, 3),
                ),
                (symbols["ItemIcons"] + 20 * 36 + 4, struct.pack("<2h", -32768, 32767)),
            ]
        }
        notification_check(machines, [(i, 2) for i in range(4)], changes, symbols)
        count += 1
    return count


def item_check(machines, selected, row, mask, changes=None):
    state = setup()
    for i in range(8):
        actor = ACTORS + i * 0x200
        amounts = bytes(
            ((item * 37 + 17) % 255 + 1) if mask & (1 << item) else 0
            for item in range(21)
        )
        patch(state, actor + 0x150, amounts)
        patch(state, actor + 26, bytes((selected,)))
    half(state, ROW, row)
    word(state, SELECTION + 32, -2147483648)
    patch(state, NOTICES, struct.pack("<8h", 0, 60, 1, 1, 20, 2, 7, -1))
    seed(machines, state, changes, bounded_items=False)
    expected = ExpectedItemHud(state, changes)
    expected.items()
    run(machines, state, ITEMS, events=expected.events)


def item_checks(machines):
    count = 0
    for selected, row, mask in itertools.product(
        (0, 1, 10, 20, 21, 127, 128, 255),
        (-32768, -1, 0, 1, 4, 5, 20, 21, 32767),
        (0, 1, (1 << 21) - 1, 0x155555, sum(1 << i for i in (1, 7, 13, 14, 18, 20))),
    ):
        item_check(machines, selected, row, mask)
        count += 1
    for event, writes in (
        (
            ("find", 0),
            [
                (PLAYER, struct.pack("<I", ACTORS + 0x200)),
                (ACTORS + 0x21A, bytes((20,))),
            ],
        ),
        (("number", 0), [(ACTORS + 0x153, b"\0"), (ACTORS + 26, bytes((7,)))]),
        (
            ("sprite", 0),
            [(PLAYER, struct.pack("<I", ACTORS + 0x400)), (ACTORS + 0x553, b"\0")],
        ),
        (
            ("sprite", 1),
            [
                (ROW, struct.pack("<h", -32768)),
                (SELECTION + 32, struct.pack("<i", 2147483647)),
            ],
        ),
        (("notifications", 0), [(NOTICES, struct.pack("<8h", 0, 0, 1, 1, 2, 1, 3, 1))]),
    ):
        item_check(machines, 3, 0, (1 << 21) - 1, {event: writes})
        count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before item HUD checks")
    hud = compile_fixture(ROOT / "src/game.exe/hud.c", CODE, ("HudPulse",))
    items = compile_fixture(
        ROOT / "src/game.exe/item_hud.c", ITEM_CODE, ("ItemSelectionRow",)
    )
    notices = compile_fixture(ROOT / "src/game.exe/item_notify.c", NOTICE_CODE)
    machines = [
        ItemHudMachine(original),
        ItemHudMachine(rebuilt),
        ItemHudMachine(rebuilt, hud, items, notices),
    ]
    notifications, strips = notification_checks(machines), item_checks(machines)
    print(
        f"Item HUD: {notifications} notification and {strips} strip cases pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        for machine in machines:
            machine.bounded_numbers = False
        count, entries = replay(machines, args.private)
        if not entries[NOTIFY] or not entries[PICKUP]:
            raise ValueError("HUD records omitted notification drawing/registration")
        print(
            f"Item HUD: all {count} saved JP updates pass guarded state, call order and ABI; "
            f"{entries[ITEMS]} strips, {entries[NOTIFY]} notification updates and {entries[PICKUP]} pickup requests"
        )


if __name__ == "__main__":
    main()
