#!/usr/bin/env python3
"""Check the editor's complete terrain-placement predicate against JP code.

The leaf runs without supplied callees. Owned maps, neighboring cells, brush,
groups and object definitions remain unchanged, including surrounding guards.
This is CPU/source evidence, not an ordinary editor session or rendered terrain.
"""

import itertools
import json
import random
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch
from check_geometry import ROOT, SOURCE_ARENA, short
from check_graphics import get, put
from check_map_models import owned
from check_trial_camera import verified_images
from check_trial_editor import MODULE, invoke, value, write
from check_trial_editor_navigation import cell_at
from check_trial_engine import TrialMachine, bindings
from check_trial_surfaces import extend_region


class PlacementMachine(TrialMachine):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.events = []
        for name, count in (
            ("CanPlaceTrialTerrain", 3),
            ("ApplyTrialTerrainVariant", 2),
            ("PlaySoundEffect", 2),
        ):
            at = self.redirects.get(self.symbols[name], self.symbols[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                self.observe,
                user_data=(name, count),
                begin=at,
                end=at,
            )

    def observe(self, cpu, address, size, data):
        name, count = data
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        if name == "CanPlaceTrialTerrain":
            args = tuple(short(argument) for argument in args)
        self.events.append((name, *args))
        if name == "PlaySoundEffect":
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def call(self, *args, **kwargs):
        self.events.clear()
        return super().call(*args, **kwargs)


def initial(
    s,
    *,
    column=15,
    row=15,
    placement=255,
    obj=63,
    action=1,
    height=0,
    brush_action=1,
    brush_height=0,
    group=0,
    object_index=0,
    object_flags=0,
    neighbors=(0, 0, 0, 0),
):
    layout, brush = s["TrialMapLayout"], s["TrialEditorTerrainBrush"]
    first = layout - 2 * 32 * 12
    state = owned(
        (),
        (
            (first - 8, 36 * 32 * 12 + 16),
            (brush - 8, 28),
            (s["TrialEditorTerrainGroupIndex"] - 8, 20),
        ),
    )
    cell = struct.pack("<4BHh4B", 0, 0, 63, 0, 0, 1, 0, 0, 0, 255)
    patch(state, first, cell * (36 * 32))
    patch(state, brush, cell)
    write(state, brush + 4, "<H", brush_height << 8 | 0xA5)
    write(state, brush + 6, "<H", brush_action)
    write(state, s["TrialEditorTerrainGroupIndex"], "<h", short(group))
    write(
        state,
        s["TrialTerrainGroups"] + short(group) * 20 + 4,
        "<h",
        short(object_index),
    )
    write(
        state, s["TrialObjectDefinitions"] + short(object_index) * 4, "<H", object_flags
    )
    x, z = short(column), short(row)
    target = cell_at(s, x, z)
    write(state, target + 11, "<B", placement)
    write(state, target + 2, "<B", obj)
    write(state, target + 4, "<H", height << 8 | 0x5A)
    write(state, target + 6, "<H", action)
    for (dx, dz), flags in zip(
        ((0, -1), (-1, 0), (1, 0), (0, 1)), neighbors, strict=True
    ):
        write(state, cell_at(s, x + dx, z + dz) + 6, "<H", flags)
    return state


def accepted(state, s, column, row, kind):
    x, z, kind = short(column), short(row), short(kind)
    cell, brush = cell_at(s, x, z), s["TrialEditorTerrainBrush"]
    occupied = value(state, cell + 11, "<B") != 255
    action = value(state, cell + 6, "<H")
    height = value(state, cell + 5, "<B")
    brush_action = value(state, brush + 6, "<H")
    brush_height = value(state, brush + 5, "<B")
    if kind in (1, 4, 8, 32):
        if occupied and (
            kind == 32
            or kind == 1
            and not brush_action & 0x400
            or kind in (4, 8)
            and brush_height >= 6
        ):
            return 0
        mask = (
            0x98
            if (
                kind == 8
                or kind == 1
                and brush_action & 0x400
                or kind == 32
                and brush_action & 0x40
            )
            else 0x460
        )
        # Retail only suppresses a neighbor at exactly zero or 31. It does not
        # reject malformed coordinates or constrain them to the working grid.
        adjacent = [
            (x, z - 1, z != 0),
            (x - 1, z, x != 0),
            (x + 1, z, x != 31),
            (x, z + 1, z != 31),
        ]
        return int(
            not any(
                value(state, cell_at(s, nx, nz) + 6, "<H") & mask
                for nx, nz, present in adjacent
                if present
            )
        )
    if kind == 64:
        group = value(state, s["TrialEditorTerrainGroupIndex"], "<h")
        index = value(state, s["TrialTerrainGroups"] + group * 20 + 4, "<h")
        flags = value(state, s["TrialObjectDefinitions"] + index * 4, "<H")
        if flags & 0xF000 in (0x1000, 0x2000):
            return int(bool(action & 0x40))
        return int(not (action & 0x4CE or height >= 6 or occupied))
    if kind == 16:
        return int(not occupied)
    empty = not occupied and value(state, cell + 2, "<B") == 63
    compatible = (
        brush_height < 6
        and brush_action & 0xF000 != 0x5000
        and bool(brush_action & 0x431)
    )
    return int(empty or compatible)


def cases():
    bits = (0, *(1 << bit for bit in range(16)), 0x98, 0x460, 0xFFFF)
    # Isolate each neighbor's mask; changing any one direction must be visible.
    for kind, brush, direction, action in itertools.product(
        (1, 4, 8, 32), (0, 0x40, 0x400, 0x440), range(4), bits
    ):
        neighbors = [0] * 4
        neighbors[direction] = action
        yield (15, 15, kind), dict(brush_action=brush, neighbors=neighbors)
    # Independent source/destination heights and masks, including occupied cells.
    for kind, placement, height, action, side in itertools.product(
        (0, 1, 4, 8, 16, 32, 64),
        (0, 19, 254, 255),
        (0, 5, 6, 7, 255),
        (0, 1, 2, 4, 8, 16, 32, 64, 128, 1024, 0x5000, 0xFFFF),
        ("cell", "brush"),
    ):
        fields = dict(placement=placement, obj=0)
        fields.update(
            {
                "action" if side == "cell" else "brush_action": action,
                "height" if side == "cell" else "brush_height": height,
            }
        )
        yield (15, 15, kind), fields
    # At each edge, a disallowed outside neighbor must be ignored only on that
    # exact edge. Wrapped argument words and coordinates -1/32 remain unchecked.
    for x, z, kind, direction in itertools.product(
        (-1, 0, 31, 32), (-1, 0, 31, 32), (1, 4, 8, 32), range(4)
    ):
        neighbors = [0] * 4
        neighbors[direction] = 0xFFFF
        yield (x, z, kind), dict(neighbors=neighbors)
    for x, z, kind in itertools.product((0, 15, 31), (0, 15, 31), (0, 1, 16, 32, 64)):
        yield (x + 0x12340000, z + 0xFFFF0000, kind + 0x10000), {}
    for group, index, flags, placement, action, height in itertools.product(
        (-1, 0, 21),
        (-1, 0, 11),
        (0, 0x1000, 0x2000, 0x3000, 0x9000, 0xFFFF),
        (0, 255),
        (0, 0x40, 0x4CE),
        (0, 6),
    ):
        yield (
            (15, 15, 64),
            dict(
                group=group,
                object_index=index,
                object_flags=flags,
                placement=placement,
                action=action,
                height=height,
            ),
        )
    rng = random.Random(0xD2DE0)
    for _ in range(256):
        args = (rng.randrange(32), rng.randrange(32), rng.randrange(-32768, 32768))
        yield (
            args,
            dict(
                placement=rng.choice((0, 19, 255)),
                obj=rng.randrange(64),
                action=rng.randrange(65536),
                height=rng.randrange(256),
                brush_action=rng.randrange(65536),
                brush_height=rng.randrange(256),
                neighbors=tuple(rng.randrange(65536) for _ in range(4)),
            ),
        )


def carried_paint(machines, s):
    """Run the raw caller's painting branch with the recovered predicate.

    Retail supplies the differential reference for the enclosing caller; the
    scalar leaf checks above are independent. Only sound is supplied here.
    """
    state = initial(s)
    extend_region((), state, s["TrialEditorRepeatTicks"] - 8, 0x1C0)
    extend_region((), state, s["TrialEditorCursor"] - 8, 20)
    extend_region((), state, s["TrialLayoutObjectCount"] - 8, 20)
    groups, definitions = s["TrialTerrainGroups"], s["TrialTerrainDefinitions"]
    extend_region((), state, definitions - 8, 21 * 4 + 16)
    kinds = (32, 1, 4, 8, 16, 64, 0)
    for index, kind in enumerate(kinds):
        tiles = list(range(index * 3, index * 3 + 8))
        if kind == 64:
            tiles[0] = 2
        patch(state, groups + index * 20, struct.pack("<10h", kind, 3, *tiles))
        for variant in range(3):
            action = (1, 0x40, 0x400)[variant]
            height = (0, 5, 6)[variant]
            patch(
                state,
                definitions + (index * 3 + variant) * 4,
                struct.pack("<HH", action, height << 8 | variant),
            )
    for index, flags in enumerate((0, 0x1000, 0x2000)):
        patch(
            state,
            s["TrialObjectDefinitions"] + index * 4,
            struct.pack("<HBB", flags, 0, 0),
        )
    # Successful adjacent edits carry their action flags into subsequent calls.
    # Preexisting objects and placements exercise preservation and rejection.
    objects = 0
    for x in range(0, 32, 5):
        write(state, cell_at(s, x, 15) + 2, "<B", objects % 3)
        objects += 1
    for x in range(1, 32, 7):
        write(state, cell_at(s, x, 15) + 11, "<B", x % 20)
    write(state, s["TrialLayoutObjectCount"], "<h", objects)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
    outcomes = {6: 0, 7: 0}
    events = 0
    for tick in range(64):
        x = tick % 32 if tick < 32 else 31 - tick % 32
        row, group, variant = 15, tick % len(kinds), tick % 3
        target, brush = cell_at(s, x, row), s["TrialEditorTerrainBrush"]
        action, heights = struct.unpack(
            "<HH", get(machines[0], definitions + (group * 3 + variant) * 4, 4)
        )
        inputs = {
            s["TrialEditorCursor"]: struct.pack("<2h", x, row),
            s["TrialEditorTerrainGroupIndex"]: struct.pack("<h", group),
            s["TrialEditorRawInput"]: struct.pack("<H", 0x2000),
            s["TrialEditorRawPressedInput"]: struct.pack("<H", 0x2000),
            s["TrialEditorHeldInput"]: struct.pack("<H", 0),
            s["TrialEditorCursorMoved"]: struct.pack("<h", 1),
            brush: struct.pack(
                "<4BHh4B",
                0,
                tick % 4,
                63,
                (tick + 1) % 4,
                heights,
                action,
                variant,
                0,
                group,
                255,
            ),
        }
        if tick == 0:
            inputs[s["TrialEditorCellEdited"]] = bytes(2)
        for address, contents in inputs.items():
            patch(state, address, contents, machines)
        outputs = []
        for machine in machines:
            machine.call("EditTrialTerrain", target)
            outputs.append(
                (
                    tuple(machine.events),
                    {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    },
                )
            )
        if any(output != outputs[0] for output in outputs[1:]):
            raise ValueError(f"carried retail paint caller differs at tick {tick}")
        observed, memory = outputs[0]
        gates = [event for event in observed if event[0] == "CanPlaceTrialTerrain"]
        if gates != [("CanPlaceTrialTerrain", x, row, kinds[group])]:
            raise ValueError("paint caller did not execute the intended placement gate")
        sounds = [event for event in observed if event[0] == "PlaySoundEffect"]
        if len(sounds) != 1 or sounds[0][1] not in outcomes or sounds[0][2] != 127:
            raise ValueError("unexpected paint success/failure sound")
        outcomes[sounds[0][1]] += 1
        events += len(observed)
        state = {address: bytearray(contents) for address, contents in memory.items()}
    return events, outcomes


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    main_images = verified_images("trial.exe", specs)
    modules = verified_images(MODULE, specs)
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
    code = compile_fixture(
        ROOT / "nonmatching/trial/mapmake.bin/terrain_place.c",
        SOURCE_ARENA,
        target=MODULE,
    )
    sources = [(SOURCE_ARENA, code, [(s["CanPlaceTrialTerrain"], 0)])]
    apply_address = (SOURCE_ARENA + len(code) + 15) & ~15
    apply = compile_fixture(
        ROOT / "src/trial/mapmake.bin/terrain_variant_apply.c",
        apply_address,
        target=MODULE,
    )
    sources.append((apply_address, apply, [(s["ApplyTrialTerrainVariant"], 0)]))
    gp = int(specs[MODULE]["gp"], 0)
    machines = [
        PlacementMachine(main_images[0], s, gp),
        PlacementMachine(main_images[1], s, gp),
        PlacementMachine(main_images[0], s, gp, sources),
    ]
    for machine, module in zip(machines, (*modules, modules[0]), strict=True):
        put(machine, int(specs[MODULE]["load"], 0), module)
    count = 0
    for args, fields in cases():
        state = initial(s, column=args[0], row=args[1], **fields)
        try:
            invoke(
                machines,
                "CanPlaceTrialTerrain",
                args,
                state,
                lambda memory: accepted(memory, s, *args),
            )
        except Exception as error:
            raise ValueError(f"terrain placement failed: {args}, {fields}") from error
        count += 1
    print(f"Trial terrain placement: {count} cases pass retail/rebuilt/independent C")
    events, outcomes = carried_paint(machines, s)
    print(
        f"Retail paint caller: 64 carried calls / {events} events pass; "
        f"{outcomes[7]} accepted, {outcomes[6]} rejected"
    )
    print(f"Complete predicate draft: {len(code)} bytes; outside exact C coverage")


if __name__ == "__main__":
    main()
