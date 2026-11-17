#!/usr/bin/env python3
"""Check trial inventory, notifications, item ownership, motion and drawing.

The original, rebuilt and independently relocated C execute with owned state.
Terrain/ray replies, water effects, sound and final model/sprite submissions are
supplied boundaries. Real inventory/pool code, TIM parsing and SDK rotations run;
these checks do not establish trial ordinary play or the complete item dispatcher.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_item_start import inventory_result
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
import check_item_hud as hud
import check_item_motion as motion
import check_item_pool as pool
import check_item_resources as resources
import check_item_selection as selection
from check_map_models import owned
from check_map_objects import number
from check_trial_engine import bindings, independent_sources
from check_trial_surfaces import extend_region

ACTOR, POSITION = selection.ACTOR, 0x80150008


class InventoryMachine(selection.SelectionMachine):
    def __init__(self, image, **kwargs):
        super().__init__(image, **kwargs)
        self.indices = {}
        self.item_entries = {
            self.routes.get(self.symbols[name], self.symbols[name]): name
            for name in (
                "ConsumeActorItem",
                "PlayActorSound",
                "NotifyItemPickup",
                "DrawPickupNotifications",
                "DrawSprite",
            )
        }
        for entry in self.item_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.item_boundary, begin=entry, end=entry
            )

    def emit(self, *event):
        index = self.indices.get(event[0], 0)
        self.indices[event[0]] = index + 1
        self.events.append(event)
        for address, data in self.mutations.get((event[0], index), ()):
            put(self, address, data)

    def item_boundary(self, cpu, address, size, data):
        name = self.item_entries[address]
        first, second = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if name == "ConsumeActorItem":
            self.emit("consume", first)
        elif name == "NotifyItemPickup":
            self.emit("pickup", signed(first))
        elif name == "DrawPickupNotifications":
            self.emit("notifications")
        elif name == "DrawSprite":
            self.emit("sprite", first, short(second), get(self, first, 36))
        else:
            self.emit("sound", first, short(second))
        if name in ("DrawSprite", "PlayActorSound"):
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def seed(machines, state):
    for machine in machines:
        machine.indices.clear()
        machine.mutations = {}
        for address, data in state.items():
            put(machine, address, bytes(data))


def inventory(machines, symbols):
    count = 0
    for consume, item, quantity, player in itertools.product(
        (True, False), range(256), (0, 1, 255), (False, True)
    ):
        state = owned(
            (),
            (
                (ACTOR - 8, 528),
                (POSITION - 8, 32),
                (symbols["PlayerActor"] - 8, 20),
            ),
        )
        word(state, ACTOR + 0x2C, POSITION)
        word(state, symbols["PlayerActor"], ACTOR if player else selection.OTHER)
        patch(
            state, ACTOR + 26, bytes((item if consume else 11, 19 if consume else item))
        )
        patch(state, ACTOR + 0x150, bytes(128))
        if item < 128:
            patch(state, ACTOR + 0x150 + item, bytes((quantity,)))
        seed(machines, state)
        result, changes = inventory_result(consume, item, quantity)
        events = [("consume", ACTOR)] if consume else []
        if consume and result and item < 128 and player:
            events.append(("sound", POSITION, 6))
        for offset, value in changes.items():
            patch(state, ACTOR + offset, bytes((value,)))
        name = "ConsumeActorItem" if consume else "RefundActorItem"
        run(machines, state, symbols[name], (ACTOR,), result, events)
        count += 1
    return count


def pickup_notifications(machines, symbols):
    count = 0
    for mask, item in itertools.product(
        range(16),
        (-2147483648, -32769, -32768, -1, 0, 20, 21, 32767, 32768, 2147483647),
    ):
        state = owned((), ((symbols["ItemNotifications"] - 8, 32),))
        for i in range(4):
            patch(
                state,
                symbols["ItemNotifications"] + i * 4,
                struct.pack("<2h", i if mask & (1 << i) else -1, i - 2),
            )
        seed(machines, state)
        expected = hud.ExpectedItemHud(state, symbols=symbols)
        result = expected.pickup(item)
        run(
            machines,
            state,
            symbols["NotifyItemPickup"],
            (item,),
            result,
            expected.events,
        )
        count += 1
    return count


def held_models(machines, symbols):
    state = owned(
        (),
        ((symbols["ItemModels"] - 8, 160), (symbols["HeldItemModel"] - 8, 20)),
    )
    seed(machines, state)
    count = 0
    for item in range(-1, 37):
        model = number(state, symbols["ItemModels"] + item * 4, "<I")
        word(state, symbols["HeldItemModel"], model)
        run(machines, state, symbols["ShowHeldActorItem"], (item,))
        word(state, symbols["HeldItemModel"], 0)
        run(machines, state, symbols["HideHeldActorItem"])
        count += 2
    return count


def carried_inventory(machines, symbols):
    values = [0] * 21
    values[0], values[4], values[20] = 2, 3, 4
    expected = selection.initial(machines, values, selected=20, row=2, symbols=symbols)
    state = expected.state
    extend_region(machines, state, POSITION - 8, 32)
    word(state, ACTOR + 0x2C, POSITION, machines)
    for i in range(4):
        patch(
            state,
            symbols["ItemNotifications"] + i * 4,
            struct.pack("<2h", -1, -7),
            machines,
        )
    notifications = hud.ExpectedItemHud(state, symbols=symbols)
    operations, sprites = 0, 0
    for tick in range(80):
        if tick < 12:
            item = tick % 21
            notifications.events.clear()
            result = notifications.pickup(item)
            run(
                machines,
                state,
                symbols["NotifyItemPickup"],
                (item,),
                result,
                notifications.events,
            )
            operations += 1
        item = number(state, ACTOR + 26, "<B")
        quantity = number(state, ACTOR + 0x150 + item, "<B")
        result, changes = inventory_result(True, item, quantity)
        events = [("consume", ACTOR)]
        if result and item < 128:
            events.append(("sound", POSITION, 6))
        for offset, value in changes.items():
            patch(state, ACTOR + offset, bytes((value,)))
        run(machines, state, symbols["ConsumeActorItem"], (ACTOR,), result, events)
        operations += 1
        if tick % 7 == 0:
            active = number(state, ACTOR + 27, "<B")
            quantity = number(state, ACTOR + 0x150 + active, "<B")
            result, changes = inventory_result(False, active, quantity)
            for offset, value in changes.items():
                patch(state, ACTOR + offset, bytes((value,)))
            run(machines, state, symbols["RefundActorItem"], (ACTOR,), result)
            operations += 1
        expected.events.clear()
        expected.refresh(ACTOR)
        run(
            machines,
            state,
            symbols["RefreshActorItemSelection"],
            (ACTOR,),
            events=expected.events,
        )
        operations += 1
        expected.events.clear()
        expected.select(ACTOR, tick & 1)
        run(
            machines,
            state,
            symbols["SelectActorItem"],
            (ACTOR, tick & 1),
            events=expected.events,
        )
        operations += 1
        selected = number(state, ACTOR + 26, "<B")
        word(
            state,
            symbols["HeldItemModel"],
            number(state, symbols["ItemModels"] + selected * 4, "<I"),
        )
        run(machines, state, symbols["ShowHeldActorItem"], (selected,))
        word(state, symbols["HeldItemModel"], 0)
        run(machines, state, symbols["HideHeldActorItem"])
        operations += 2
        notifications.events.clear()
        notifications.notifications()
        run(
            machines,
            state,
            symbols["DrawPickupNotifications"],
            result=0,
            events=notifications.events,
        )
        sprites += sum(event[0] == "sprite" for event in notifications.events)
        operations += 1
    if any(
        number(state, symbols["ItemNotifications"] + i * 4, "<h") >= 0 for i in range(4)
    ):
        raise ValueError("carried pickup notifications did not naturally expire")
    print(
        f"Trial carried inventory: {operations} operations / {sprites} sprite submissions pass",
        flush=True,
    )
    return operations


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before item checks")
    symbols = bindings()
    symbols["RandomSeed"] = 0x800CBE38
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (original, sources))
    machines = [
        InventoryMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts = {}
    for name, checks in (
        ("count", selection.count_checks),
        ("search", selection.search_checks),
        ("selection", selection.selection_checks),
        ("refresh", selection.refresh_checks),
        ("consume/refund", inventory),
        ("notify", pickup_notifications),
        ("notifications", hud.notification_checks),
        ("TIM", resources.check_images),
        ("held models", held_models),
        ("carried inventory", carried_inventory),
    ):
        counts[name] = checks(machines, symbols)
        print(f"Trial item {name}: {counts[name]} cases/operations pass", flush=True)
    math = ThinkingMachine(original, gp=gp)
    machines = [
        pool.ItemMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["pool"] = pool.pool_cases(machines, math, symbols)
    machines = [
        motion.MotionMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["motion"] = motion.motion_cases(machines, symbols)
    counts["draw ZYX"] = motion.drawing_cases(machines, math, symbols=symbols)
    counts["draw YXZ"] = motion.drawing_cases(
        machines, math, symbols["DrawItemYXZ"], symbols
    )
    print(
        f"Trial items: {sum(counts.values())} original/rebuilt/independent cases/operations pass: {counts}"
    )


if __name__ == "__main__":
    main()
