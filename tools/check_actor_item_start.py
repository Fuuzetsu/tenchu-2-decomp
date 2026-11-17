#!/usr/bin/env python3
"""Verify item entry, consumption/refund and the existing JP item records.

Independent consumption C executes at spare RAM, including when called by the
matching starter. Private replay uses the existing motion loader and real motion
and overlay selection. Tangents, contact reset and sound retain the saved
oracle's supplied boundaries. These are instruction checks, not play recordings.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_actions import load_actor_motions, OVERLAY_ACTION
from check_actor_input import assert_record
from check_actor_setup import read, write
from check_actor_start import (
    ACTOR,
    MODEL,
    MANAGER,
    STATS,
    CONTROLS,
    CLIPS,
    POSITION,
    ACTION,
    SELECT,
    StartMachine,
    base,
    context,
    setup,
    observation,
)
from check_geometry import ROOT, short
from check_graphics import get, put

ITEM, CONSUME, REFUND, SOURCE = 0x8002364C, 0x80051AEC, 0x80051B78, 0x801F0000
SOUND, SCRIPT = 0x8001ECB4, 0x8008E974
ITEM_ACTIONS = {
    0: 0x802,
    1: 0x809,
    2: 0x809,
    4: 0x802,
    5: 0x806,
    6: 0x805,
    7: 0x808,
    8: 0x80B,
    9: 0x80C,
    10: 0x805,
    11: 0x807,
    12: 0x808,
    13: 0x80A,
    14: 0x80B,
    15: 0x809,
    16: 0x80D,
    17: 0x80E,
    18: 0x805,
}
BUFFERS = ((ACTOR, 512), (MODEL, 0x1000), (CONTROLS, 420), (STATS, 64))


class ItemMachine(StartMachine):
    def __init__(self, image, source=False):
        super().__init__(image)
        self.source = source
        self.consume_reply = None
        self.overlay_reply = None
        for address in (CONSUME, OVERLAY_ACTION, SOUND):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2)]
        if address == CONSUME:
            self.calls.append(["consume", args[0]])
            if self.consume_reply is None:
                if self.source:
                    cpu.reg_write(mips.UC_MIPS_REG_PC, SOURCE)
                return
            result, active = self.consume_reply
            if active is not None:
                write(self, args[0] + 0x1B, "<B", active)
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        elif address == OVERLAY_ACTION:
            self.calls.append(["overlay", short(args[0])])
            if self.overlay_reply is None:
                return
            result, selected = self.overlay_reply
            if selected is not None:
                write(self, ACTOR + 0x1A, "<B", selected)
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        elif address == SOUND:
            self.calls.append(["sound", args[0], short(args[1])])
        else:
            return super().boundary(cpu, address, size, data)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine, row, registries=None):
    context(machine)
    # The retail byte index is unchecked below 128. Reserve its entire span,
    # keeping all surrounding actor bytes and outer guards observable.
    put(machine, ACTOR + 360, bytes(512 - 360) + b"\x96" * 8)
    if registries is None:
        write(machine, CLIPS, "<6h", 70, 30, 0, 0, 0, 0)
    write(
        machine,
        MANAGER,
        "<4h5I",
        -2 if registries else row["old"],
        row["frame"],
        row["loops"],
        0,
        0xFFFFFFFF,
        0 if registries else CLIPS,
        MODEL,
        registries[row["kind"]] if registries else 0,
        CONTROLS,
    )
    machine.consume_reply = machine.overlay_reply = None
    machine.changes = None
    if registries is not None:
        machine.checked_call(SELECT, MANAGER, row["old"])
        write(machine, MANAGER + 2, "<2h", row["frame"], row["loops"])
    setup(machine, dict(base(), **row))
    write(machine, ACTOR + 0xF2, "<H", row["previous"])
    write(machine, ACTOR + 0x1A, "<2B", row["selected"], row["active"])
    write(machine, SCRIPT, "<I", int(row["scripted"]) & 0xFFFFFFFF)
    put(machine, ACTOR + 0x150, bytes(row["counts"]))


def item_row(**changes):
    return dict(
        base(),
        **dict(
            dict(selected=4, active=9, counts=[0] * 128, previous=0, scripted=False),
            **changes,
        ),
    )


def snapshot(machine):
    return [get(machine, address - 8, size + 16) for address, size in BUFFERS]


def verify(machine, before, changes, calls, action, mode):
    expected = [bytearray(value) for value in before]
    for offset, value in changes.items():
        expected[0][offset + 8] = value & 255
    if snapshot(machine) != expected:
        raise ValueError(
            f"item operation changed an unexpected actor/model/control/statistics byte: {changes}"
        )
    if read(machine, ACTION, "<2h") != (action, mode):
        raise ValueError("item request/mode or failed-action retention differs")
    if machine.calls != calls:
        raise ValueError(
            f"item call order/arguments differ: {machine.calls} != {calls}"
        )


def inventory_result(consume, item, quantity):
    changes = {}
    if consume:
        result = int(item >= 128 or quantity == 0)
        if result == 0:
            changes[0x1B] = item
            if item != 0:
                changes[0x150 + item] = quantity - 1
    else:
        result = 0
        if item < 128:
            changes[0x1A] = item
            changes[0x150 + item] = (quantity + 1) & 255
    return result, changes


def owned_inventory(machines):
    count = 0
    for entry, item, quantity, player in itertools.product(
        (CONSUME, REFUND), range(256), (0, 1, 255), (False, True)
    ):
        row = item_row(
            player=player,
            selected=item if entry == CONSUME else 11,
            active=item if entry == REFUND else 19,
        )
        if item < 128:
            row["counts"][item] = quantity
        result, changes = inventory_result(entry == CONSUME, item, quantity)
        calls = [["consume", ACTOR]] if entry == CONSUME else []
        if entry == CONSUME and result and item < 128 and player:
            calls.append(["sound", POSITION, 6])
        for machine in machines:
            initialize(machine, row)
            before = snapshot(machine)
            if machine.checked_call(entry, ACTOR) != result:
                raise ValueError("item consumption/refund return value differs")
            verify(machine, before, changes, calls, row["action"], row["mode"])
        count += 1
    return count


def owned_entry(machines):
    count = 0
    for item, quantity, player, scripted, buttons, change_reply in itertools.product(
        (*range(21), 127, 128, 255),
        (0, 1, 255),
        (False, True),
        (0, 0x80000000),
        ((0, 0), (0x1000, 0), (0x1010, 0x1000)),
        (-1, 0),
    ):
        held, previous = buttons
        row = item_row(
            selected=item,
            player=player,
            scripted=scripted,
            input=held,
            previous=previous,
        )
        if item < 128:
            row["counts"][item] = quantity
        changes, calls, replies = {}, [], []
        action, mode = row["action"], row["mode"]
        pressed = held & ~previous & 0x1000
        if scripted and item != 0:
            if pressed:
                calls.append(["sound", 0, 6])
        elif pressed:
            calls.append(["consume", ACTOR])
            if item < 128:
                if quantity == 0:
                    if player:
                        calls.append(["sound", POSITION, 6])
                else:
                    changes[0x1B] = item
                    if item != 0:
                        changes[0x150 + item] = quantity - 1
                    if item in ITEM_ACTIONS:
                        action, mode = ITEM_ACTIONS[item], 1
                        replies.append((change_reply, None))
                        calls.append(["change", action, 1])
                    else:
                        if item == 20:
                            calls.append(["sound", 0, 6])
                        changes[0x150 + item] = quantity
        for machine in machines:
            initialize(machine, row)
            machine.changes = replies[:]
            before = snapshot(machine)
            machine.checked_call(ITEM)
            verify(machine, before, changes, calls, action, mode)
            if machine.changes:
                raise ValueError("item starter omitted the expected motion change")
        count += 1
    for action, item, reply, buttons in itertools.product(
        (3, 0x103), (4, 5), (-1, 0x8000, 0x10000, 0), ((0, 0), (0x1000, 0x1000))
    ):
        row = item_row(
            action=action, selected=item, input=buttons[0], previous=buttons[1]
        )
        row["counts"][item] = 1
        calls, changes = [["overlay", 0x803 if item == 4 else 0x806]], {}
        if short(reply) >= 0:
            calls.append(["consume", ACTOR])
            changes = {0x1B: item, 0x150 + item: 0}
        for machine in machines:
            initialize(machine, row)
            machine.overlay_reply = (reply, None)
            before = snapshot(machine)
            machine.checked_call(ITEM)
            verify(machine, before, changes, calls, action, row["mode"])
        count += 1
    # Overlay success rereads selection; a subsequent consume failure is ignored.
    row = item_row(action=3, selected=4, input=0)
    row["counts"][4] = 1
    for machine in machines:
        initialize(machine, row)
        machine.overlay_reply = (0, 5)
        before = snapshot(machine)
        machine.checked_call(ITEM)
        verify(
            machine,
            before,
            {0x1A: 5},
            [["overlay", 0x803], ["consume", ACTOR], ["sound", POSITION, 6]],
            3,
            -1,
        )
    count += 1
    # Consumption's int return must not be narrowed like overlay's short reply.
    for reply in (-1, 0x10000, 0xFFFF0000):
        for machine in machines:
            row = item_row(input=0x1000)
            initialize(machine, row)
            machine.consume_reply = (reply, None)
            before = snapshot(machine)
            machine.checked_call(ITEM)
            verify(
                machine, before, {}, [["consume", ACTOR]], row["action"], row["mode"]
            )
        count += 1
    return count


def replay(machines, directory):
    registries = load_actor_motions(machines, directory)
    counts = {"consume": 0, "entry": 0}
    with (directory / "jp-item-entry-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            snapshots = []
            for machine in machines:
                initialize(machine, row, registries)
                result = machine.checked_call(
                    CONSUME if row["op"] == "consume" else ITEM, ACTOR
                )
                values = observation(machine)
                observed = {
                    key: values[key]
                    for key in (
                        "action",
                        "mode",
                        "motion",
                        "frame",
                        "loops",
                        "state",
                        "clip",
                        "velocity",
                    )
                }
                observed.update(
                    mask=read(machine, MANAGER + 8, "<I")[0],
                    active=read(machine, ACTOR + 0x1B, "<B")[0],
                    counts=list(get(machine, ACTOR + 0x150, 20)),
                    taken=result == 0 if row["op"] == "consume" else None,
                    sounds=[
                        "unavailable" if call[1] == 0 else "empty"
                        for call in machine.calls
                        if call[0] == "sound"
                    ],
                )
                assert_record(observed, row["expected"], f"JP item {counts}")
                snapshots.append((snapshot(machine), machine.calls[:]))
            if any(snapshot != snapshots[0] for snapshot in snapshots[1:]):
                raise ValueError(
                    "item original/rebuilt/independent C buffers or calls differ"
                )
            counts[row["op"]] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before item checks")
    code = compile_fixture(ROOT / "src/game.exe/item_consume.c", SOURCE)
    machines = [
        ItemMachine(original),
        ItemMachine(rebuilt),
        ItemMachine(original, source=True),
    ]
    put(machines[2], SOURCE, code)
    print(
        f"Item consumption/refund: {owned_inventory(machines)} owned cases pass",
        flush=True,
    )
    print(f"Item initiation: {owned_entry(machines)} owned cases pass", flush=True)
    if args.private:
        print(
            f"Existing JP item oracle: {replay(machines, args.private)} records pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
