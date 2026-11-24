#!/usr/bin/env python3
"""Exercise JP exploration tables with retail, rebuilt and relocated C data.

The actual item updater and movement/SDK arithmetic run. Item lists are empty,
held models and aiming are disabled, and no display or ordinary play is implied.
The existing item-update oracle checks complete guarded state and ordered calls.
"""

import hashlib
import itertools
import json
import struct

from build import compile_fixture
from check_effect_pool import patch, run
from check_geometry import ROOT, signed
from check_graphics import get
import check_item_update as update
from check_sprite_spawns import half
from check_terrain_height import HeightMachine
from check_trial_surfaces import extend_region
from check_water_effects import peek

TABLES, TABLE_BYTES = 0x80083D44, 440
RELOCATED = update.CODE + 0x8000
SCALE_OFFSET, LAYER_OFFSET, POINTER_OFFSET = 48, 96, 344


def source_image(original):
    source = ROOT / ".build/fixtures/map_exploration_source.c"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(
        '#include "../../src/game.exe/mission_map_data.c"\n'
        '#include "../../src/game.exe/item_update.c"\n'
    )
    code = compile_fixture(source, update.CODE, update.GP, data_address=RELOCATED)
    payload = code[RELOCATED - update.CODE :]
    expected = bytearray(
        original[TABLES - 0x80011800 : TABLES - 0x80011800 + TABLE_BYTES]
    )
    for offset in range(POINTER_OFFSET, TABLE_BYTES, 4):
        pointer = struct.unpack_from("<I", expected, offset)[0]
        struct.pack_into("<I", expected, offset, pointer + RELOCATED - TABLES)
    if payload != expected:
        raise ValueError(
            "independently linked exploration data or pointer relocation differs"
        )
    return code, payload


def prepare(machine, symbols, payload, *, map_id, position, yaw):
    state = update.setup(
        [machine],
        symbols=symbols,
        camera=0,
        held=False,
        handlers=(),
        map_id=map_id,
        position=position,
        yaw=yaw,
    )
    base = symbols["MapExplorationScales"] - SCALE_OFFSET
    extend_region([machine], state, base - 8, TABLE_BYTES + 16)
    patch(state, base, payload, [machine])
    patch(state, update.BITS, bytes(45), [machine])
    return state


def step(machine, symbols, state, math):
    expected = update.ExpectedUpdate(state, math, {}, 0, 0, symbols, layer_limit=31)
    expected.start()
    expected.aiming()
    expected.exploration()
    run([machine], state, symbols["UpdateItems"], events=expected.events)
    if machine.sqrt_inputs:
        raise ValueError("exploration unexpectedly entered aim-distance calculation")
    return get(machine, update.BITS, 45), tuple(machine.events)


def check_case(groups, math, map_id, position, yaw):
    outputs = []
    for machine, symbols, payload in groups:
        state = prepare(
            machine, symbols, payload, map_id=map_id, position=position, yaw=yaw
        )
        outputs.append(step(machine, symbols, state, math))
    if any(output != outputs[0] for output in outputs[1:]):
        raise ValueError(f"retail-table exploration differs for map {map_id}")


def layers(payload, map_id):
    pointer = struct.unpack_from("<I", payload, POINTER_OFFSET + map_id * 4)[0]
    end = (
        struct.unpack_from("<I", payload, POINTER_OFFSET + (map_id + 1) * 4)[0]
        if map_id < 23
        else TABLES + POINTER_OFFSET
    )
    return list(struct.iter_unpack("<3hH", payload[pointer - TABLES : end - TABLES]))


def carried_checks(groups, math, payload):
    count = 0
    for map_id in (4, 22):
        records = layers(payload, map_id)
        states = [
            prepare(
                machine, symbols, data, map_id=map_id, position=(0, 10000, 0), yaw=0
            )
            for machine, symbols, data in groups
        ]
        for reverse in (False, True):
            for x, lower_y, z, _ in reversed(records) if reverse else records:
                for yaw in (0, 1024, 2048, 3072):
                    outputs = []
                    for (machine, symbols, _), state in zip(
                        groups, states, strict=True
                    ):
                        before = bytes(peek(state, update.BITS, 45))
                        position = (
                            x * 10 + count * 137,
                            (lower_y + 1) * 10,
                            z * 10 - count * 79,
                        )
                        patch(
                            state,
                            update.POSITION,
                            struct.pack("<3i", *position),
                            [machine],
                        )
                        half(state, update.ROTATION + 2, yaw, [machine])
                        output = step(machine, symbols, state, math)
                        if any(
                            old & ~new
                            for old, new in zip(before, output[0], strict=True)
                        ):
                            raise ValueError(
                                "carried exploration lost previously revealed cells"
                            )
                        outputs.append(output)
                    if any(output != outputs[0] for output in outputs[1:]):
                        raise ValueError(
                            "carried exploration differs after a layer transition"
                        )
                    count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before exploration-data checks")
    code, relocated = source_image(original)
    payload = original[TABLES - 0x80011800 : TABLES - 0x80011800 + TABLE_BYTES]
    symbols = update.MAIN_SYMBOLS
    moved = symbols | {
        "MapExplorationScales": RELOCATED + SCALE_OFFSET,
        "MapExplorationLayers": RELOCATED + POINTER_OFFSET,
    }
    groups = [
        (update.UpdateMachine(original), symbols, payload),
        (update.UpdateMachine(rebuilt), symbols, payload),
        (update.UpdateMachine(rebuilt, code, symbols=moved), moved, relocated),
    ]
    math = HeightMachine(original)
    count = 0
    for map_id in range(24):
        for x, lower_y, z, _ in layers(payload, map_id):
            for offset, yaw in itertools.product(
                (0, 10, 123456, -2147483648), (0, 1024, 2048, 3072)
            ):
                position = (
                    signed(x * 10 + offset),
                    (lower_y + 1) * 10,
                    signed(z * 10 - offset),
                )
                check_case(groups, math, map_id, position, yaw)
                count += 1
        for x, lower_y, z, _ in layers(payload, map_id)[:-1]:
            for offset, yaw in itertools.product(
                (-10, -1, 0, 1, 10), (0, 1024, 2048, 3072)
            ):
                check_case(
                    groups, math, map_id, (x * 10, lower_y * 10 + offset, z * 10), yaw
                )
                count += 1
    print(
        f"Exploration data: {count} cases cover all 24 maps, 31 layers, thresholds and signed arithmetic",
        flush=True,
    )
    print(
        f"Exploration data: {carried_checks(groups, math, payload)} carried updates retain revealed cells across layer changes",
        flush=True,
    )


if __name__ == "__main__":
    main()
