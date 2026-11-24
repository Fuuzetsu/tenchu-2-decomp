#!/usr/bin/env python3
"""Check the complete terrain editor against retail and independent source.

Placement, variant cycling/application and map packing execute their real bodies.
Only sound is supplied. Owned state, guarded tables, call order and returning ABI
are checked; this is not an ordinary editor recording or rendered map evidence.
"""

from collections import Counter
import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_trial_camera import verified_images
from check_trial_editor import (
    MODULE,
    apply_variant,
    cycle_variant,
    invoke,
    pack,
    value,
    write,
)
from check_trial_editor_navigation import cell_at
from check_trial_engine import TrialMachine, bindings, independent_sources
from check_trial_surfaces import extend_region
from check_trial_terrain_placement import accepted, initial as placement_state
from check_water_effects import peek


class TerrainEditorMachine(TrialMachine):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.events, self.mutations, self.indices = [], {}, Counter()
        for name, event, count in (
            ("CanPlaceTrialTerrain", "place", 3),
            ("CycleTrialTerrainVariant", "cycle", 2),
            ("ApplyTrialTerrainVariant", "apply", 2),
            ("PlaySoundEffect", "sound", 2),
        ):
            at = self.redirects.get(self.symbols[name], self.symbols[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                self.observe,
                user_data=(event, count),
                begin=at,
                end=at,
            )

    def observe(self, cpu, address, size, data):
        event, count = data
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        if event == "place":
            args = tuple(short(arg) for arg in args)
        elif event == "cycle":
            args = (args[0], short(args[1]))
        elif event == "sound":
            args = tuple(signed(arg) for arg in args)
        self.events.append((event, *args))
        if event == "sound":
            for at, contents in self.mutations.get(self.indices[event], ()):
                put(self, at, contents)
            self.indices[event] += 1
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def call(self, *args, **kwargs):
        self.events.clear()
        self.indices.clear()
        return super().call(*args, **kwargs)


class Expected:
    def __init__(self, state, symbols, mutations):
        self.state, self.s, self.mutations = state, symbols, mutations
        self.events, self.sounds = [], 0
        self.brush = symbols["TrialEditorTerrainBrush"]

    def read(self, name, fmt="<h"):
        return value(self.state, self.s[name], fmt)

    def set(self, name, number):
        write(self.state, self.s[name], "<h", short(number))

    def field(self, cell, offset, fmt="<B"):
        return value(self.state, cell + offset, fmt)

    def byte(self, cell, offset, number):
        write(self.state, cell + offset, "<B", number & 255)

    def sound(self, number):
        self.events.append(("sound", number, 127))
        for at, contents in self.mutations.get(self.sounds, ()):
            patch(self.state, at, contents)
        self.sounds += 1

    def apply(self, cell, group):
        self.events.append(("apply", cell, group))
        apply_variant(self.state, self.s, cell, group)

    def cycle(self, cell, reverse, match_group):
        self.events.append(("cycle", cell, reverse))
        group = self.s["TrialTerrainGroups"] + self.field(cell, 10) * 20
        if cycle_variant(self.state, self.s, cell, reverse):
            self.sound(6)
        else:
            self.events.append(("apply", cell, group))
            self.set("TrialEditorTerrainChanged", 1)
            if not match_group or self.field(self.brush, 10) == self.field(cell, 10):
                for offset, size in ((8, 1), (0, 1), (4, 2)):
                    patch(
                        self.state,
                        self.brush + offset,
                        peek(self.state, cell + offset, size),
                    )
            self.sound(7)

    def palette(self, direction):
        current = short(self.read("TrialEditorTerrainGroupIndex") + direction)
        count = self.read("TrialTerrainGroupCount")
        if direction > 0 and current > count - 1:
            current = 0
        elif direction < 0 and current < 0:
            current = short(count - 1)
        self.set("TrialEditorTerrainGroupIndex", current)
        self.set("TrialEditorCellEdited", 0)
        column = self.read("TrialEditorTerrainColumn")
        if (direction > 0 and column < 4) or (direction < 0 and column > 0):
            self.set("TrialEditorTerrainColumn", column + direction)
        self.byte(self.s["TrialEditorTerrainPreview"], 9, 0)
        if self.field(self.brush, 10) != current:
            for offset in (8, 1, 3):
                self.byte(self.brush, offset, 0)
            self.byte(self.brush, 10, current)
            groups = self.s["TrialTerrainGroups"]
            kind = value(self.state, groups + current * 20, "<h")
            # The full signed selector chooses the category; the narrowed brush
            # model chooses the actual tile. These need not identify one group.
            tile = value(self.state, groups + self.field(self.brush, 10) * 20 + 4, "<B")
            offset, table = (
                (2, self.s["TrialObjectDefinitions"])
                if kind == 64
                else (0, self.s["TrialTerrainDefinitions"])
            )
            self.byte(self.brush, offset, tile)
            patch(self.state, self.brush + 4, peek(self.state, table + tile * 4 + 2, 2))
            patch(self.state, self.brush + 6, peek(self.state, table + tile * 4, 2))
        self.sound(4)

    def paint(self, cell):
        if self.read("TrialEditorCellEdited") and not self.read(
            "TrialEditorCursorMoved"
        ):
            self.cycle(cell, 0, False)
            return
        groups = self.s["TrialTerrainGroups"]
        group = groups + self.read("TrialEditorTerrainGroupIndex") * 20
        kind = value(self.state, group, "<h")
        x = self.read("TrialEditorCursor")
        z = value(self.state, self.s["TrialEditorCursor"] + 2, "<h")
        self.events.append(("place", x, z, kind))
        if not accepted(self.state, self.s, x, z, kind):
            self.sound(6)
            return
        if kind == 64:
            if self.read("TrialLayoutObjectCount") < 63 and self.field(cell, 2) == 63:
                self.byte(cell, 2, value(self.state, group + 4, "<B"))
                self.byte(cell, 3, self.field(self.brush, 3))
                self.set(
                    "TrialLayoutObjectCount", self.read("TrialLayoutObjectCount") + 1
                )
                self.sound(7)
            else:
                self.sound(6)
            return
        for offset in (10, 8, 1):
            self.byte(cell, offset, self.field(self.brush, offset))
        self.apply(cell, groups + self.field(cell, 10) * 20)
        obj = self.field(cell, 2)
        if obj != 63:
            flags = value(self.state, self.s["TrialObjectDefinitions"] + obj * 4, "<H")
            action = self.field(cell, 6, "<H")
            if (
                flags & 0xF000 in (0x1000, 0x2000) and not action & 0x40
            ) or action & 0x4CE:
                self.byte(cell, 2, 63)
                self.set(
                    "TrialLayoutObjectCount", self.read("TrialLayoutObjectCount") - 1
                )
        self.set("TrialEditorCellEdited", 1)
        self.set("TrialEditorTerrainChanged", 1)
        patch(self.state, self.brush, peek(self.state, cell, 12))
        self.sound(7)

    def edit(self, cell):
        raw = self.read("TrialEditorRawInput", "<H")
        command = self.read("TrialEditorRawPressedInput", "<H")
        held = self.read("TrialEditorHeldInput", "<H") & 0x300
        repeating = (
            self.read("TrialEditorChoiceRepeatTicks") >= 11
            and not self.read("GameTick", "<i") & 1
        )
        moved = self.read("TrialEditorCursorMoved")
        if raw & 0x800:
            if command in (0x1000, 0x8000):
                offset, identity = (1, 10) if self.field(cell, 2) == 63 else (3, 2)
                rotation = (
                    self.field(cell, offset) + (1 if command == 0x1000 else -1)
                ) & 3
                self.byte(cell, offset, rotation)
                if self.field(self.brush, identity) == self.field(cell, identity):
                    self.byte(self.brush, offset, rotation)
                self.set("TrialEditorTerrainChanged", 1)
                self.sound(7)
        elif command in (0x1000, 0x8000):
            self.cycle(cell, int(command == 0x8000), True)
        elif command == 0x200 or held == 0x200 and repeating:
            self.palette(1)
        elif command == 0x100 or held == 0x100 and repeating:
            self.palette(-1)
        elif command == 0x2000 or raw & 0xF000 == 0x2000 and moved:
            self.paint(cell)
        elif command == 0x4000 or raw & 0xF000 == 0x4000 and moved:
            if self.field(cell, 2) != 63:
                self.set(
                    "TrialLayoutObjectCount", self.read("TrialLayoutObjectCount") - 1
                )
                self.byte(cell, 2, 63)
                self.sound(3)
            else:
                if self.field(cell, 10) or self.field(cell, 8):
                    self.sound(3)
                self.byte(cell, 10, 0)
                self.byte(cell, 8, 0)
                self.apply(cell, self.s["TrialTerrainGroups"])
                self.set("TrialEditorTerrainChanged", 1)
                self.set("TrialEditorCellEdited", 0)
        # Sound callbacks can change held input and the retained repeat counter.
        held = self.read("TrialEditorHeldInput", "<H") & 0x300
        self.set(
            "TrialEditorChoiceRepeatTicks",
            self.read("TrialEditorChoiceRepeatTicks") + 1
            if held in (0x100, 0x200)
            else 0,
        )


def initial(
    s,
    *,
    command=0,
    raw=None,
    held=0,
    repeat=0,
    tick=0,
    group=2,
    model=2,
    variant=0,
    obj=63,
    placement=255,
    action=1,
    height=0,
    brush_model=2,
    brush_obj=63,
    brush_action=1,
    brush_variant=0,
    rotation=0,
    edited=0,
    moved=0,
    count=0,
    column=2,
    group_count=8,
    object_flags=0,
    definition_action=None,
    definition_height=None,
    alias=False,
):
    state = placement_state(
        s, placement=placement, obj=obj, action=action, height=height
    )
    extend_region((), state, s["TrialEditorRepeatTicks"] - 8, 0x1C0)
    extend_region((), state, s["TrialLayoutObjectCount"] - 8, 32)
    extend_region((), state, s["GameTick"] - 8, 20)
    extend_region((), state, s["TrialEditorCursor"] - 8, 20)
    extend_region((), state, s["TrialTerrainDefinitions"] - 8, 64 * 4 + 16)
    for name, number in {
        "TrialEditorRawInput": command if raw is None else raw,
        "TrialEditorRawPressedInput": command,
        "TrialEditorHeldInput": held,
        "TrialEditorChoiceRepeatTicks": repeat,
        "TrialEditorTerrainGroupIndex": group,
        "TrialEditorTerrainColumn": column,
        "TrialEditorTerrainChanged": 0,
        "TrialEditorCellEdited": edited,
        "TrialEditorCursorMoved": moved,
        "TrialLayoutObjectCount": count,
        "TrialTerrainGroupCount": group_count,
    }.items():
        write(state, s[name], "<h", short(number))
    write(state, s["GameTick"], "<i", signed(tick))
    patch(state, s["TrialEditorCursor"], struct.pack("<2h", 15, 15))
    for index, kind in enumerate((0, 1, 4, 8, 16, 32, 64, 0)):
        tiles = list(range(index * 3, index * 3 + 8))
        if kind == 64:
            tiles[0] = 2
        patch(
            state,
            s["TrialTerrainGroups"] + index * 20,
            struct.pack("<10h", kind, 3, *tiles),
        )
    for index in range(64):
        flags = (
            (1, 0x40, 0x400)[index % 3]
            if definition_action is None
            else definition_action
        )
        top = (0, 5, 6)[index % 3] if definition_height is None else definition_height
        patch(
            state,
            s["TrialTerrainDefinitions"] + index * 4,
            struct.pack("<HH", flags, top << 8 | index),
        )
    for index in range(12):
        patch(
            state,
            s["TrialObjectDefinitions"] + index * 4,
            struct.pack("<HH", object_flags, 0xA500 | index),
        )
    brush = s["TrialEditorTerrainBrush"]
    patch(
        state,
        brush,
        struct.pack(
            "<4BHh4B",
            6,
            rotation,
            brush_obj,
            rotation,
            0x0025,
            short(brush_action),
            brush_variant,
            0xD6,
            brush_model,
            255,
        ),
    )
    target = brush if alias else cell_at(s, 15, 15)
    patch(
        state,
        target,
        struct.pack(
            "<4BHh4B",
            model * 3 + variant,
            rotation,
            obj,
            rotation,
            height << 8 | 0x31,
            short(action),
            variant,
            0xA9,
            model,
            placement,
        ),
    )
    return state, target


def check(machines, s, state, cell, *, mutations=None, initialize=True):
    mutations = mutations or {}
    for machine in machines:
        machine.mutations = mutations
    oracle = None

    def expected(memory):
        nonlocal oracle
        oracle = Expected(memory, s, mutations)
        oracle.edit(cell)

    after = invoke(
        machines, "EditTrialTerrain", (cell,), state, expected, initialize=initialize
    )
    if any(machine.events != oracle.events for machine in machines):
        raise ValueError(
            f"terrain editor call order differs: {machines[0].events} != {oracle.events}"
        )
    return after, len(oracle.events)


def cases():
    for command, obj, rotation, matching in itertools.product(
        (0x1000, 0x8000), (63, 2), (0, 1, 3, 255), (False, True)
    ):
        yield dict(
            command=command,
            raw=0x800,
            obj=obj,
            rotation=rotation,
            brush_model=2 if matching else 3,
            brush_obj=obj if matching else 4,
        )
    for command, model, variant, placement, obj, height, matching in itertools.product(
        (0x1000, 0x8000, 0x2000),
        (1, 2),
        range(3),
        (0, 255),
        (2, 63),
        (0, 5, 6, 255),
        (False, True),
    ):
        yield dict(
            command=command,
            model=model,
            variant=variant,
            placement=placement,
            obj=obj,
            definition_height=height,
            edited=1,
            brush_model=model if matching else 3,
        )
    for command, held, repeat, tick, group in itertools.product(
        (0, 0x100, 0x200, 0x300, 0x2000, 0x4000),
        (0, 0x100, 0x200, 0x300),
        (-32768, -1, 0, 10, 11, 32767),
        (0, 1),
        (0, 7),
    ):
        yield dict(command=command, held=held, repeat=repeat, tick=tick, group=group)
    for group, obj, placement, count, action, flags in itertools.product(
        range(8),
        (2, 63),
        (0, 255),
        (-32768, -1, 0, 62, 63, 32767),
        (0, 1, 0x40, 0x4CE),
        (0, 0x1000, 0x2000),
    ):
        yield dict(
            command=0x2000,
            group=group,
            obj=obj,
            placement=placement,
            count=count,
            action=action,
            object_flags=flags,
            moved=1,
        )
    for flags, action, variant in itertools.product(
        (0, 0x1000, 0x2000, 0x3000), (0, 1, 0x40, 0x4CE, 0x5000), range(3)
    ):
        yield dict(
            command=0x2000,
            group=0,
            brush_model=3,
            obj=2,
            count=1,
            object_flags=flags,
            definition_action=action,
            brush_variant=variant,
        )
    for obj, model, variant, count, edited, moved in itertools.product(
        (2, 63), (0, 2), (0, 1), (-32768, 0, 1, 32767), (0, 1), (0, 1)
    ):
        yield dict(
            command=0x4000,
            obj=obj,
            model=model,
            variant=variant,
            count=count,
            edited=edited,
            moved=moved,
        )
    for command, raw, moved in itertools.product(
        (0, 0x2000, 0x4000, 0x6000), (0, 0x800, 0x2000, 0x4000, 0x6000), (0, 1)
    ):
        yield dict(command=command, raw=raw, moved=moved)
    for command, raw, obj in itertools.product(
        (0x1000, 0x8000, 0x2000, 0x4000), (0, 0x800), (2, 63)
    ):
        yield dict(command=command, raw=raw, obj=obj, alias=True)


def narrow_palette(machines, s):
    count = 0
    for command, current, groups, following, kind in (
        (0x200, 255, 257, 256, 64),
        (0x100, 0, 0, -1, 64),
        (0x100, -32768, 8, 32767, 0),
        (0x200, 32767, 8, -32768, 0),
    ):
        for column in (-1, 0, 4, 5):
            state, cell = initial(
                s, command=command, group=current, group_count=groups, column=column
            )
            for index in (following, following & 255):
                at = s["TrialTerrainGroups"] + index * 20
                extend_region((), state, at - 8, 36)
                patch(state, at, struct.pack("<10h", kind, 3, 2, 3, 4, 5, 6, 7, 8, 9))
            check(machines, s, state, cell)
            count += 1
    return count


def callback_checks(machines, s):
    count = 0
    for fields in (
        dict(command=0x4000, obj=63, model=2),
        dict(command=0x4000, obj=2, count=1),
        dict(command=0x1000, edited=1),
        dict(command=0x2000, moved=1),
        dict(command=0x200),
    ):
        state, cell = initial(s, **fields)
        changes = [
            (s["TrialEditorHeldInput"], struct.pack("<H", 0x100)),
            (s["TrialEditorChoiceRepeatTicks"], struct.pack("<h", 32767)),
            (s["TrialEditorTerrainChanged"], struct.pack("<h", 7)),
            (s["TrialEditorCellEdited"], struct.pack("<h", 8)),
            (s["TrialEditorTerrainBrush"] + 6, struct.pack("<H", 0x521)),
        ]
        check(machines, s, state, cell, mutations={0: changes})
        count += 1
    return count


def carried(machines, s):
    state, _ = initial(s)
    extend_region((), state, s["TrialPackedMap"] - 8, 2064)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
    events = calls = 0
    commands = (
        0x2000,
        0x1000,
        0x8000,
        0x2000,
        0x4000,
        0x200,
        0x2000,
        0x100,
        0x4000,
        0,
        0x2000,
        0,
    )
    for tick in range(128):
        x, z = 8 + tick // 4 % 16, 12 + tick // 64
        command = commands[tick % len(commands)]
        raw = command | (0x800 if command in (0x1000, 0x8000) and tick & 4 else 0)
        inputs = {
            s["TrialEditorCursor"]: struct.pack("<2h", x, z),
            s["TrialEditorRawPressedInput"]: struct.pack("<H", command),
            s["TrialEditorRawInput"]: struct.pack("<H", raw),
            s["TrialEditorHeldInput"]: struct.pack(
                "<H", 0x200 if tick % 16 >= 8 else 0
            ),
            s["TrialEditorCursorMoved"]: struct.pack("<h", int(tick % 4 == 0)),
            s["GameTick"]: struct.pack("<i", tick),
        }
        for address, contents in inputs.items():
            patch(state, address, contents, machines)
        state, seen = check(machines, s, state, cell_at(s, x, z), initialize=False)
        events += seen
        calls += 1
        if tick % 16 == 15:
            state = invoke(
                machines,
                "PackTrialMap",
                (),
                state,
                lambda memory: pack(memory, s),
                initialize=False,
            )
            calls += 1
    return calls, events


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    images, modules = (
        verified_images("trial.exe", specs),
        verified_images(MODULE, specs),
    )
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
    sources = independent_sources(s, MODULE)
    address = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    code = compile_fixture(
        ROOT / "nonmatching/trial/mapmake.bin/terrain_place.c", address, target=MODULE
    )
    sources.append((address, code, [(s["CanPlaceTrialTerrain"], 0)]))
    gp = int(specs[MODULE]["gp"], 0)
    machines = [
        TerrainEditorMachine(images[0], s, gp),
        TerrainEditorMachine(images[1], s, gp),
        TerrainEditorMachine(images[0], s, gp, sources),
    ]
    for machine, module in zip(machines, (*modules, modules[0]), strict=True):
        put(machine, int(specs[MODULE]["load"], 0), module)
    count = 0
    for fields in cases():
        state, cell = initial(s, **fields)
        try:
            check(machines, s, state, cell)
        except Exception as error:
            raise ValueError(f"terrain edit failed: {fields}") from error
        count += 1
    print(
        f"Terrain editor: {count} cases pass retail/rebuilt/independent C", flush=True
    )
    count = narrow_palette(machines, s)
    print(f"Terrain editor: {count} signed/narrowed palette cases pass", flush=True)
    count = callback_checks(machines, s)
    print(f"Terrain editor: {count} live sound mutations pass", flush=True)
    calls, events = carried(machines, s)
    print(
        f"Terrain editor: {calls} carried edit/pack calls / {events} events pass",
        flush=True,
    )


if __name__ == "__main__":
    main()
