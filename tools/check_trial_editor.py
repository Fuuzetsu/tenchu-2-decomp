#!/usr/bin/env python3
"""Check the map-building overlay's recovered map, variant and patrol helpers.

Original, rebuilt and independently linked C execute with the actual trial
sine/cosine routines. Scalar expectations cover owned state, aliases and the
original untouched stack/register results. This is not an editor/play capture.
"""

import hashlib
import itertools
import json
import random
import re
import struct

from unicorn import mips_const as mips

from check_effect_pool import patch, verify
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_trial_engine import STACK, TrialMachine, bindings, independent_sources
from check_water_effects import peek

MODULE = "trial/mapmake.bin"
BUFFER = 0x80120040
STACK_WORD = 0xA5693CF0


def value(state, address, fmt):
    return struct.unpack(fmt, peek(state, address, struct.calcsize(fmt)))[0]


def write(state, address, fmt, number):
    patch(state, address, struct.pack(fmt, number))


def invoke(machines, name, args, before, oracle, *, initialize=True, scratch=0):
    expected = {at: bytearray(data) for at, data in before.items()}
    result = oracle(expected)
    for machine in machines:
        if initialize:
            for at, data in before.items():
                put(machine, at, bytes(data))
        put(machine, STACK - 256, struct.pack("<I", STACK_WORD) * 64)
        machine.cpu.reg_write(mips.UC_MIPS_REG_T4, scratch & 0xFFFFFFFF)
        actual = machine.call(name, *args)
        if result is not None and actual != result:
            raise ValueError(
                f"editor result differs: {name} {args}: {actual} != {result}"
            )
        verify([machine], expected)
    return expected


def pack(state, s):
    layout, packed = s["TrialMapLayout"], s["TrialPackedMap"]
    for index in range(1024):
        fields = peek(state, layout + index * 12, 4)
        patch(
            state,
            packed + index * 2,
            bytes(
                ((fields[0] | fields[1] << 6) & 255, (fields[2] | fields[3] << 6) & 255)
            ),
        )


def map_state(s, seed):
    state = owned(
        [],
        ((s["TrialMapLayout"] - 8, 1024 * 12 + 16), (s["TrialPackedMap"] - 8, 2064)),
    )
    rng = random.Random(seed)
    patch(state, s["TrialMapLayout"], bytes(rng.randrange(256) for _ in range(12288)))
    return state


def check_packing(machines, s):
    for seed in range(8):
        invoke(
            machines,
            "PackTrialMap",
            (),
            map_state(s, seed),
            lambda state: pack(state, s),
        )
    return 8, 8192


def check_kinds(machines, s):
    table, theme = s["TrialEditorActorKinds"], s["TrialMissionHeaderData"] + 0x204
    lists = ((), (1,), (0, 1, 2), (127, 128, 254), (5, 7, 5, 9), tuple(range(255)))
    count = 0
    for map_id, kinds in itertools.product((-1, 0, 3), lists):
        state = owned([], ((table - 8, 32), (theme - 8, 18), (BUFFER - 8, 528)))
        write(state, theme, "<h", map_id)
        write(state, table + map_id * 4, "<I", BUFFER)
        patch(state, BUFFER, bytes((*kinds, 255)))
        for argument in (*range(256), -1, 256, 257, 0x7FFFFFFF):
            kind = argument & 255
            expected = (
                0
                if kind == 0
                else (kinds.index(kind) + 1) & 255
                if kind in kinds
                else 1
            )
            invoke(
                machines,
                "FindTrialEditorActorKind",
                (argument,),
                state,
                lambda _, n=expected: n,
            )
            count += 1
    # Kind zero bypasses even an invalid theme's list lookup.
    state = owned([], ((theme - 8, 18),))
    write(state, theme, "<h", 32767)
    invoke(machines, "FindTrialEditorActorKind", (0,), state, lambda _: 0)
    # The result itself wraps at a one-based index of 256.
    state = owned([], ((table - 8, 32), (theme - 8, 18), (BUFFER - 8, 528)))
    write(state, theme, "<h", 0)
    write(state, table, "<I", BUFFER)
    patch(state, BUFFER, bytes([1] * 255 + [2, 3, 255]))
    for kind, expected in ((2, 0), (3, 1)):
        invoke(
            machines,
            "FindTrialEditorActorKind",
            (kind,),
            state,
            lambda _, n=expected: n,
        )
    return count + 3


def terrain_state(s):
    groups, definitions = s["TrialTerrainGroups"], s["TrialTerrainDefinitions"]
    state = owned(
        [], ((groups - 8, definitions + 1024 - groups + 16), (BUFFER - 8, 96))
    )
    patch(state, groups, bytes(definitions - groups))
    for index in range(256):
        patch(
            state,
            definitions + index * 4,
            struct.pack(
                "<hH", short(index * 257), ((0, 5, 6, 255)[index % 4] << 8) | index
            ),
        )
    return state


def apply_variant(state, s, cell, group):
    variant = value(state, cell + 8, "<B")
    terrain = value(state, group + 4 + variant * 2, "<h") & 255
    write(state, cell, "<B", terrain)
    definition = s["TrialTerrainDefinitions"] + value(state, cell, "<B") * 4
    heights = value(state, definition + 2, "<H")
    # The original rereads the terrain before storing heights, then reads action.
    definition = s["TrialTerrainDefinitions"] + value(state, cell, "<B") * 4
    write(state, cell + 4, "<H", heights)
    write(state, cell + 6, "<h", value(state, definition, "<h"))


def cycle_variant(state, s, cell, reverse):
    group = s["TrialTerrainGroups"] + value(state, cell + 10, "<B") * 20
    mode, count = value(state, group, "<h"), value(state, group + 2, "<h")
    old = value(state, cell + 8, "<B")
    down = (not short(reverse)) if mode == 1 else bool(short(reverse))
    variant = (
        (old - 1 if old else count - 1) if down else (old + 1 if old + 1 < count else 0)
    )
    variant &= 255
    if mode != 1:
        terrain = value(state, group + 4 + variant * 2, "<h")
        height = value(state, s["TrialTerrainDefinitions"] + terrain * 4 + 2, "<H") >> 8
        if height >= 6 and (
            value(state, cell + 11, "<B") != 255 or value(state, cell + 2, "<B") != 63
        ):
            return 1
    write(state, cell + 8, "<B", variant)
    apply_variant(state, s, cell, group)
    return 0


def check_variants(machines, s):
    group, definitions = s["TrialTerrainGroups"], s["TrialTerrainDefinitions"]
    applied = 0
    for cell, variant in itertools.product(
        (BUFFER, group + 40, definitions, definitions + 4), range(8)
    ):
        state = terrain_state(s)
        patch(
            state,
            group,
            struct.pack("<hh8h", 0, 8, -32768, -1, 0, 1, 255, 256, 511, 32767),
        )
        write(state, cell + 8, "<B", variant)
        invoke(
            machines,
            "ApplyTrialTerrainVariant",
            (cell, group),
            state,
            lambda state: apply_variant(state, s, cell, group),
        )
        applied += 1
    cycled = 0
    for count, reverse, old, mode, placement, obj in itertools.product(
        (-1, 0, 1, 2, 8, 32767),
        (0, 1, 65536, -1),
        (0, 1, 7, 255),
        (-1, 0, 1, 2),
        (0, 255),
        (0, 63),
    ):
        state = terrain_state(s)
        patch(state, group, struct.pack("<hh8h", mode, count, *range(8)))
        patch(
            state, BUFFER, bytes((91, 3, obj, 2, 17, 23, 41, 51, old, 19, 0, placement))
        )
        invoke(
            machines,
            "CycleTrialTerrainVariant",
            (BUFFER, reverse),
            state,
            lambda state: cycle_variant(state, s, BUFFER, reverse),
        )
        cycled += 1
    return applied, cycled


def check_cursor(machines, s):
    cursor = s["TrialEditorCursor"]
    count = 0
    for x, z, output in itertools.product(
        (-32768, -1, 0, 15, 31, 32767),
        (-32768, 0, 31, 32767),
        (BUFFER, cursor - 4, cursor, cursor + 4),
    ):
        state = owned([], ((cursor - 16, 48), (BUFFER - 8, 32)))
        patch(state, cursor, struct.pack("<hh", x, z))

        def expect(state):
            write(state, output, "<i", value(state, cursor, "<h") * 2000 - 31000)
            write(
                state, output + 8, "<i", 31000 - value(state, cursor + 2, "<h") * 2000
            )

        invoke(machines, "GetTrialEditorCursorPosition", (output,), state, expect)
        count += 1
    return count


def check_rotations(machines, component):
    vectors = (
        (0, 0, 0),
        (1234, -4321, 6789),
        (-1, 1, -1),
        (-2147483648, 2147483647, -65536),
    )
    angles = (
        -32768,
        -4097,
        -1024,
        -1,
        0,
        1,
        1024,
        2048,
        4095,
        32767,
        65536,
        0x7FFFFFFF,
    )
    count = 0
    for axis, vector, angle, offset in itertools.product(
        ("X", "Y"), vectors, angles, (-4, 0, 4, 24)
    ):
        sine = component.call("rsin", short(angle))
        cosine = component.call("rcos", short(angle))
        x, y, z = vector
        rotated = (
            (
                x,
                signed(z * sine + y * cosine) >> 12,
                signed(z * cosine - y * sine) >> 12,
            )
            if axis == "X"
            else (
                signed(x * cosine - z * sine) >> 12,
                y,
                signed(x * sine + z * cosine) >> 12,
            )
        )
        state = owned([], ((BUFFER - 16, 80),))
        patch(state, BUFFER, struct.pack("<3iI", *vector, 0x12345678))
        output = BUFFER + offset

        def expect(state):
            patch(state, output, struct.pack("<3iI", *rotated, STACK_WORD))

        invoke(
            machines,
            f"RotateTrialEditorVector{axis}",
            (BUFFER, output, angle),
            state,
            expect,
        )
        count += 1
    return count


def patrol_position(state, s, placement, steps, column, row, scratch):
    record = s["TrialMapPlacements"] + short(placement) * 164
    x, z = value(state, record + 1, "<B"), value(state, record + 2, "<B")
    facing = short(scratch)
    for index in range(max(0, short(steps))):
        command = value(state, record + 4 + index, "<B")
        facing = command >> 2 & 3
        if command < 128:
            dx, dz = ((0, -1), (1, 0), (0, 1), (-1, 0))[command & 3]
            x, z = x + dx, z + dz
            facing = command & 3
    write(state, column, "<h", short(x))
    write(state, row, "<h", short(z))
    return facing


def check_patrols(machines, s):
    placements = s["TrialMapPlacements"]
    cases = [(0, 1, command, BUFFER, BUFFER + 2, 0) for command in range(256)]
    cases += list(
        itertools.product(
            (-1, 0, 19, 65536),
            (2, 79, 160),
            (0, 1, 2, 3, 0x8C, 255),
            (BUFFER,),
            (BUFFER, BUFFER + 2),
            (0,),
        )
    )
    cases += [
        (0, steps, 1, BUFFER, BUFFER + 2, scratch)
        for steps, scratch in itertools.product(
            (-32768, -1, 0, 65536), (-32768, 0x12345678, 32767)
        )
    ]
    cases += [
        (0, 160, command, placements + 4, placements + 6, 0)
        for command in (0, 3, 128, 255)
    ]
    for placement, steps, command, column, row, scratch in cases:
        state = owned([], ((placements - 172, 22 * 164 + 16), (BUFFER - 8, 32)))
        record = placements + short(placement) * 164
        patch(state, record, bytes((17, 255, 0, 0)) + bytes([command]) * 160)
        invoke(
            machines,
            "GetTrialPatrolPosition",
            (placement, steps, column, row),
            state,
            lambda state: patrol_position(
                state, s, placement, steps, column, row, scratch
            ),
            scratch=scratch,
        )
    return len(cases)


def check_carried_edits(machines, s):
    # The layout ends exactly where the groups start; one region must own their
    # shared boundary instead of overlapping independently patterned guards.
    layout, definitions = s["TrialMapLayout"], s["TrialTerrainDefinitions"]
    state = owned(
        [],
        (
            (layout - 8, definitions + 1024 - layout + 16),
            (s["TrialPackedMap"] - 8, 2064),
            (BUFFER - 8, 96),
        ),
    )
    for source in (map_state(s, 99), terrain_state(s)):
        for at, data in source.items():
            patch(state, at, data)
    group, cell = s["TrialTerrainGroups"], s["TrialMapLayout"] + 37 * 12
    patch(state, group, struct.pack("<hh8h", 0, 8, *range(8)))
    patch(state, cell, bytes((0, 3, 63, 2, 0, 0, 0, 0, 0, 19, 0, 255)))
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
    count = 0
    for reverse in (0, 0, 1, 0, 0, 0, 1, 1) * 3:
        placement = 0 if count % 3 == 0 else 255
        patch(state, cell + 11, bytes((placement,)), machines)
        state = invoke(
            machines,
            "CycleTrialTerrainVariant",
            (cell, reverse),
            state,
            lambda state: cycle_variant(state, s, cell, reverse),
            initialize=False,
        )
        state = invoke(
            machines,
            "PackTrialMap",
            (),
            state,
            lambda state: pack(state, s),
            initialize=False,
        )
        count += 1
    return count * 2


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("trial.exe", MODULE):
        spec = specs[target]
        data = (ROOT / spec["path"]).read_bytes()
        built = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(data).hexdigest() != spec["sha256"] or built != data:
            raise ValueError(f"run the exact {target} build before editor checks")
        original.append(data)
        rebuilt.append(built)
    s = bindings()
    s.update(
        {
            name: int(at, 16)
            for name, at in re.findall(
                r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
                (ROOT / "config/trial_mapmake.bin.symbols.ld").read_text(),
            )
        }
    )
    gp = int(specs[MODULE]["gp"], 0)
    sources = independent_sources(s, MODULE)
    machines = [
        TrialMachine(original[0], s, gp),
        TrialMachine(rebuilt[0], s, gp),
        TrialMachine(original[0], s, gp, sources),
    ]
    for machine, data in zip(
        machines, (original[1], rebuilt[1], original[1]), strict=True
    ):
        put(machine, int(specs[MODULE]["load"], 0), data)
    component = TrialMachine(original[0], s, gp)
    for name, check in (
        ("packing", lambda: check_packing(machines, s)),
        ("actor kinds", lambda: check_kinds(machines, s)),
        ("terrain variants", lambda: check_variants(machines, s)),
        ("cursor", lambda: check_cursor(machines, s)),
        ("rotations", lambda: check_rotations(machines, component)),
        ("patrols", lambda: check_patrols(machines, s)),
        ("carried edit/pack calls", lambda: check_carried_edits(machines, s)),
    ):
        print(
            f"Trial editor {name}: {check()} pass original/rebuilt/independent C",
            flush=True,
        )
    for machine in machines:
        if get(machine, int(specs[MODULE]["load"], 0), len(original[1])) != original[1]:
            raise ValueError("editor helpers modified their module image")


if __name__ == "__main__":
    main()
