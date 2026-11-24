#!/usr/bin/env python3
"""Check every JP mission unlock table row through placement and collection.

The real item/collision pool, contact iterator, notification and refresh code run.
Terrain, drawing, actions, selection and sound use the existing bounded fixture.
This checks source data and carried CPU state, not ordinary play or rendered items.
"""

import hashlib
import itertools
import json
import struct

from build import compile_fixture
from check_actor_setup import COLLISIONS
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, word
from check_geometry import ROOT
from check_item_pool import ACTOR, LIST, RESET, execute
import check_item_unlock as unlock
from check_sprite_spawns import half
from check_trial_surfaces import extend_region

CODE, RELOCATED = 0x801B0000, 0x801B8000
TABLE_BYTES, INDEX_OFFSET = 168, 96


def source_image(payload):
    source = ROOT / ".build/fixtures/mission_item_source.c"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(
        '#include "../../src/game.exe/mission_item_data.c"\n'
        '#include "../../src/game.exe/item_mission_unlock.c"\n'
    )
    code = compile_fixture(source, CODE, data_address=RELOCATED)
    if code[RELOCATED - CODE :] != payload:
        raise ValueError("independently linked mission item tables differ")
    return code


def prepare(
    group, math, payload, map_id, character, stock=255, *, height=1500, extra_stock=None
):
    machine, tables = group
    expected = unlock.state_for((), math, height=height)
    state = expected.state
    # The independent source must use its relocated table, not surviving retail
    # bytes: the original index table here selects no primary placements.
    patch(state, unlock.PLACEMENTS, bytes([127]) * TABLE_BYTES)
    if tables != unlock.PLACEMENTS:
        extend_region((), state, tables - 8, TABLE_BYTES + 16)
    patch(state, tables, payload)
    half(state, unlock.MAP, map_id)
    patch(state, unlock.SAVE + 0x7BC, bytes([character]))
    patch(state, unlock.SAVE + 24 + character * 30, bytes([stock]) * 30)
    if extra_stock is not None:
        item = payload[5 * 4 + 3]
        patch(state, unlock.SAVE + 24 + 2 * 30 + item, bytes([extra_stock]))
    unlock.load([machine], expected)
    return expected


def snapshot(machine, expected):
    # Table addresses differ, but all gameplay buffers and ordered calls must
    # agree. execute() has already checked the full table regions and guards.
    return tuple(machine.events), tuple(
        (address, bytes(data))
        for address, data in sorted(expected.state.items())
        if address not in (unlock.PLACEMENTS - 8, RELOCATED - 8)
    )


def mission(group, expected):
    machine, tables = group
    expected.mission(tables, tables + INDEX_OFFSET)
    execute([machine], expected, unlock.MISSION)
    return snapshot(machine, expected)


def compare(outputs, label):
    if any(output != outputs[0] for output in outputs[1:]):
        raise ValueError(
            f"retail/rebuilt/relocated mission item state differs: {label}"
        )


def placement_cases(groups, math, payload):
    count = 0
    for map_id, character, stock, height in itertools.product(
        range(24), range(3), (0, 254, 255), (unlock.MISSING, 1500)
    ):
        outputs = []
        for group in groups:
            expected = prepare(
                group, math, payload, map_id, character, stock, height=height
            )
            outputs.append(mission(group, expected))
        compare(outputs, (map_id, character, stock, height))
        count += 1
    # The map-13 extra unlock has its own stock gate, independent of the row's
    # primary item; exercise both mixed ownership states as well.
    for stock, extra_stock, height in itertools.product(
        (0, 255), (0, 255), (unlock.MISSING, 1500)
    ):
        outputs = []
        for group in groups:
            expected = prepare(
                group,
                math,
                payload,
                13,
                2,
                stock,
                height=height,
                extra_stock=extra_stock,
            )
            outputs.append(mission(group, expected))
        compare(outputs, (13, 2, stock, extra_stock, height))
        count += 1
    return count


def lifecycle(group, math, payload, map_id, character):
    machine, _ = group
    expected = prepare(group, math, payload, map_id, character)
    state = expected.state
    outputs = [mission(group, expected)]
    # Supply a player contact. Allocation, iteration, collection, saved stock,
    # inventory, notification, collision release and unlinking all execute.
    contact = COLLISIONS + 63 * 48
    patch(state, contact + 4, struct.pack("<4i", 111, -222, 333, 0), [machine])
    half(state, contact + 26, 0x2000, [machine])
    word(state, contact + 36, ACTOR, [machine])
    while slot := expected.read(LIST + 4, "<I"):
        collision = COLLISIONS + expected.read(slot + 102, "<h") * 48
        word(state, collision + 16, 1, [machine])
        patch(state, collision + 40, struct.pack("<Q", 1 << 63), [machine])
        expected.control(slot)
        execute([machine], expected, unlock.CONTROL, (slot,))
        outputs.append(snapshot(machine, expected))
    outputs.append(mission(group, expected))
    if expected.read(LIST + 4, "<I"):
        raise ValueError("a collected mission item respawned")
    expected.reset()
    execute([machine], expected, RESET)
    outputs.append(snapshot(machine, expected))
    outputs.append(mission(group, expected))
    if expected.read(LIST + 4, "<I"):
        raise ValueError("item-pool reset lost the persistent unlock")
    return outputs


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before mission item checks")
    start = unlock.PLACEMENTS - 0x80011800
    payload = original[start : start + TABLE_BYTES]
    code = source_image(payload)
    items = compile_fixture(ROOT / "src/game.exe/item_unlock.c", 0x801A0000)
    groups = [
        (unlock.UnlockMachine(original), unlock.PLACEMENTS),
        (unlock.UnlockMachine(rebuilt), unlock.PLACEMENTS),
        (
            unlock.UnlockMachine(
                rebuilt,
                (
                    (unlock.PLACE, 0x801A0000),
                    (unlock.CONTROL, 0x801A0140),
                    (unlock.MISSION, CODE),
                ),
                ((0x801A0000, items), (CODE, code)),
            ),
            RELOCATED,
        ),
    ]
    math = ThinkingMachine(original)
    count = placement_cases(groups, math, payload)
    print(f"Mission item tables: {count} placement cases pass", flush=True)
    calls = 0
    for map_id, character in itertools.product(range(24), range(3)):
        outputs = [
            lifecycle(group, math, payload, map_id, character) for group in groups
        ]
        compare(outputs, ("lifecycle", map_id, character))
        calls += len(outputs[0])
    print(
        f"Mission item tables: 72 lifecycles / {calls} carried calls pass "
        "retail/rebuilt/relocated C",
        flush=True,
    )


if __name__ == "__main__":
    main()
