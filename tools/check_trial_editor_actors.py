#!/usr/bin/env python3
"""Check editor placement, deletion, patrol entry and actual tool dispatch.

The actor editor and kind lookup execute as independent nonmatching C drafts.
Camera, cursor, placement lookup and route validation execute their real bodies.
Terrain/patrol editing, sound and final SDK view publication are supplied.
These instruction/state checks do not establish ordinary editor play/rendering.
"""

import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch
from check_geometry import ROOT, short
from check_graphics import put
from check_map_models import owned
from check_trial_camera import verified_images
from check_trial_editor import MODULE, invoke, value, write
from check_trial_editor_camera import EditorCameraMachine, Expected, initial
from check_trial_editor_navigation import adjacent, cell_at, validate
from check_trial_engine import TrialMachine, bindings, independent_sources


class ActorEditorMachine(EditorCameraMachine):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        calls = (
            ("ControlTrialEditorCamera", "camera", 1),
            ("MoveTrialEditorCursor", "cursor", 0),
            ("ValidateTrialPatrols", "validate", 0),
            ("EditTrialActors", "actors", 1),
            ("FindFreeTrialPlacement", "free", 0),
            ("FindTrialPlacementKind", "kind", 1),
            ("GetTrialPatrolPosition", "patrol position", 2),
            ("EditTrialTerrain", "terrain", 1),
            ("EditTrialPatrol", "patrol", 1),
        )
        for name, event, count in calls:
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
        if event == "kind":
            args = (args[0] & 255,)
        elif event in ("camera", "patrol position"):
            args = tuple(short(arg) for arg in args)
        self.events.append((event, *args))
        if event in ("terrain", "patrol"):
            self.apply(event)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ActorExpected(Expected):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.steps = []

    def field(self, address, offset=0, fmt="<B"):
        return value(self.state, address + offset, fmt)

    def byte(self, address, offset, number):
        write(self.state, address + offset, "<B", number & 255)

    def find(self, kind):
        self.emit(
            "free" if kind is None else "kind", *(() if kind is None else (kind & 255,))
        )
        wanted = 255 if kind is None else kind & 255
        return next(
            (
                index
                for index in range(20)
                if self.field(self.s["TrialMapPlacements"], index * 164) == wanted
            ),
            -1,
        )

    def actor(self, cell):
        self.emit("actors", cell)
        command = self.read("TrialEditorRawPressedInput", fmt="<H")
        slot = self.field(cell, 11)
        records = self.s["TrialMapPlacements"]
        if command == 0x2000:
            action = self.field(cell, 6, "<H")
            selected = (
                self.s["TrialEditorActorChoices"]
                + self.read("TrialEditorActorChoiceIndex") * 2
            )
            kind = self.field(selected)
            allowed = (
                slot == 255
                and bool(action & 0x431)
                and self.field(cell, 5) != 6
                and action & 0xF000 != 0x5000
                and self.field(cell, 2) == 63
                and not (kind & 0xF0 in (0, 0x10) and action & 0x400)
            )
            if not allowed:
                self.emit("sound", 6, 127)
            else:
                previous = (
                    self.find(kind)
                    if kind & 0xF0 in (0, 0x10, 0x90, 0xE0, 0xF0)
                    else -1
                )
                if previous >= 0:
                    record = records + previous * 164
                    self.byte(cell, 11, previous)
                    old_x, old_z = self.field(record, 1), self.field(record, 2)
                    self.byte(cell_at(self.s, old_x, old_z), 11, 255)
                    self.byte(record, 3, 1)
                    self.byte(record, 1, self.read("TrialEditorCursor"))
                    self.byte(record, 2, self.read("TrialEditorCursor", 2))
                    self.byte(record, 4, 0x88)
                    self.emit("sound", 7, 127)
                elif self.read("TrialPlacementCount") >= 20:
                    self.emit("sound", 6, 127)
                else:
                    free = self.find(None)
                    if free == -1:
                        return
                    self.byte(cell, 11, free)
                    record = records + free * 164
                    self.byte(record, 0, self.field(selected))
                    self.byte(record, 3, 1)
                    self.byte(record, 1, self.read("TrialEditorCursor"))
                    self.byte(record, 2, self.read("TrialEditorCursor", 2))
                    self.byte(record, 4, 0x88)
                    self.set(
                        "TrialPlacementCount", self.read("TrialPlacementCount") + 1
                    )
                    self.emit("sound", 7, 127)
        elif command == 0x4000:
            record = records + slot * 164
            kind = self.field(record)
            objective = self.read("TrialEditorMissionData", 0x206, "<H") & 15
            removable = (
                slot != 255
                and kind & 0xF0 not in (0, 0x10, 0x90)
                and not (objective == 0 and kind == 0xED)
                and not (objective in (1, 2) and kind & 0xF0 in (0xE0, 0xF0))
            )
            if removable:
                self.byte(record, 0, 255)
                self.byte(cell, 11, 255)
                self.set("TrialPlacementCount", self.read("TrialPlacementCount") - 1)
                self.emit("sound", 3, 127)
        elif command in (0x1000, 0x8000):
            if slot != 255:
                record = records + slot * 164
                direction = (
                    (self.field(record, 4) >> 2) + (1 if command == 0x1000 else -1)
                ) & 3
                self.byte(record, 4, 128 | direction << 2)
                self.emit("sound", 7, 127)
        elif command == 0x800:
            record = records + slot * 164
            if (
                slot not in (0, 255)
                and not self.field(cell, 6, "<H") & 0x400
                and self.field(record) not in (0x11, 0x13, 0x90, 0x91, 0x92, 0x93)
            ):
                self.set("TrialEditorPatrolPlacement", slot)
                count = self.field(record, 3)
                self.emit("patrol position", slot, count)
                x, z, facing = self.field(record, 1), self.field(record, 2), 0
                for index in range(count):
                    step = self.field(record, index + 4)
                    if not step & 128:
                        x, z = adjacent(step & 3, x, z)
                    facing = (step >> 2) & 3 if step & 128 else step & 3
                self.set("TrialEditorPatrolFacing", facing)
                dx = short((short(x) - self.read("TrialEditorCursor")) * 1000)
                dz = short((short(z) - self.read("TrialEditorCursor", 2)) * 1000)
                for name in ("TrialEditorEye", "TrialEditorTarget"):
                    self.set(name, self.read(name, fmt="<i") + dx, fmt="<i")
                    self.set(name, self.read(name, 8, "<i") - dz, 8, "<i")
                self.set("TrialEditorCursor", x)
                self.set("TrialEditorCursor", z, 2)
                self.view()
                self.set("TrialEditorPatrolPreviewStep", 0)
                self.set("TrialEditorPatrolPreviewDirection", 1)
                self.set("TrialEditorMode", 2)
                self.emit("sound", 0, 127)
        else:
            held = self.read("TrialEditorHeldInput", fmt="<H") & 0x300
            repeating = (
                self.read("TrialEditorChoiceRepeatTicks") >= 11
                and not self.read("GameTick", fmt="<i") & 1
            )
            direction = (
                -1
                if command == 0x100 or (held == 0x100 and repeating)
                else 1
                if command == 0x200 or (held == 0x200 and repeating)
                else 0
            )
            if direction:
                current = self.read("TrialEditorActorChoiceIndex")
                if direction < 0:
                    next_index = short(current - 1)
                    if next_index < 0:
                        next_index = self.read("TrialEditorActorChoiceCount") - 1
                else:
                    sentinel = (
                        self.field(self.s["TrialEditorActorChoices"], (current + 1) * 2)
                        == 255
                    )
                    next_index = 0 if sentinel else current + 1
                self.set("TrialEditorActorChoiceIndex", next_index)
                row = self.read("TrialEditorActorChoiceColumn")
                if (direction < 0 and row > 0) or (direction > 0 and row < 4):
                    self.set("TrialEditorActorChoiceColumn", row + direction)
                self.emit("sound", 4, 127)
        held = self.read("TrialEditorHeldInput", fmt="<H") & 0x300
        self.set(
            "TrialEditorChoiceRepeatTicks",
            self.read("TrialEditorChoiceRepeatTicks") + 1
            if held in (0x100, 0x200)
            else 0,
        )

    def tools(self, cell):
        self.emit("camera", 1)
        self.camera(1)
        if not self.read("TrialEditorRawInput", fmt="<H") & 0x400:
            mode = self.read("TrialEditorMode")
            if mode == 1:
                self.actor(cell)
            else:
                self.emit("terrain" if mode == 0 else "patrol", cell)
            if not self.read("TrialEditorSkipCursor"):
                self.emit("cursor")
                self.cursor()
            self.set("TrialEditorSkipCursor", 0)
        pressed = self.read("TrialEditorRawPressedInput", fmt="<H")
        if pressed == 1 and self.read("TrialEditorMode") != 2:
            self.emit("sound", 0, 127)
            return 1
        if pressed == 8 and self.read("TrialEditorMode") != 2:
            self.set("TrialEditorMode", self.read("TrialEditorMode") ^ 1)
            self.emit("sound", 2, 127)
            if self.read("TrialEditorMode") == 1:
                self.emit("validate")
                validate(self.state, self.s, self.steps)
        return 0


def initial_state(s, module, **fields):
    state = initial(s, module)
    # This includes the unchecked slot-255 deletion read, the whole retained
    # mission/layout and its intervening state. Merge camera ownership once.
    start, end = s["TrialEditorMissionData"] - 8, 0x800CC2C0
    memory = owned([], ((start, end - start),))
    for at in list(state):
        if start <= at < end:
            patch(memory, at, state.pop(at))
    state.update(memory)
    direction = s["TrialEditorViewDirection"] - 8
    start = s["TrialPlacementCount"] - 8
    memory = owned([], ((start, direction + len(state[direction]) - start),))
    patch(memory, direction, state.pop(direction))
    state.update(memory)
    flat = struct.pack("<4BHH4B", 0, 0, 63, 0, 0, 1, 0, 0, 0, 255)
    patch(state, s["TrialMapLayout"], flat * 1024)
    patch(
        state,
        s["TrialMapPlacements"],
        (bytes((255, 10, 10, 1)) + bytes([0x88]) * 160) * 20,
    )
    patch(
        state,
        s["TrialEditorActorChoices"],
        bytes((0x20, 2, 0xE0, 3, 0x10, 4, 255, 255)),
    )
    defaults = {
        "TrialPlacementCount": 0,
        "TrialEditorActorChoiceCount": 3,
        "TrialEditorActorChoiceIndex": 0,
        "TrialEditorActorChoiceColumn": 0,
        "TrialEditorChoiceRepeatTicks": 0,
        "TrialEditorSkipCursor": 0,
        "TrialEditorMode": 1,
    }
    defaults.update(fields)
    for name, number in defaults.items():
        write(state, s[name], "<h", short(number))
    write(state, s["TrialEditorMissionData"] + 0x206, "<H", 0)
    return state


def run_case(
    machines,
    s,
    component,
    state,
    name="EditTrialActors",
    args=None,
    *,
    mutations=None,
    initialize=True,
):
    changes = mutations or {}
    for machine in machines:
        machine.mutations = changes
    args = (cell_at(s, 16, 16),) if args is None else args
    oracle = None

    def expected(memory):
        nonlocal oracle
        oracle = ActorExpected(memory, s, component, changes)
        if name == "FindFreeTrialPlacement":
            return oracle.find(None)
        if name == "FindTrialPlacementKind":
            return oracle.find(*args)
        if name == "ControlTrialEditorTools":
            return oracle.tools(*args)
        return oracle.actor(*args)

    state = invoke(machines, name, args, state, expected, initialize=initialize)
    for machine in machines:
        if machine.events != oracle.events or machine.steps != oracle.steps:
            raise ValueError(
                f"editor actor calls differ: {name}: {machine.events} != {oracle.events}; {machine.steps} != {oracle.steps}"
            )
    return state, len(oracle.events)


def check_lookups(machines, s, component, module):
    count = 0
    for slot, kind in itertools.product(range(21), (0, 17, 255)):
        state = initial_state(s, module)
        for index in range(20):
            write(state, s["TrialMapPlacements"] + index * 164, "<B", 42)
        for index in (slot, slot + 1):
            if index < 20:
                write(state, s["TrialMapPlacements"] + index * 164, "<B", kind)
        for name, args in (
            ("FindFreeTrialPlacement", ()),
            ("FindTrialPlacementKind", (kind,)),
            ("FindTrialPlacementKind", (kind + 65536,)),
        ):
            run_case(machines, s, component, state, name, args)
            count += 1
    return count


def check_placements(machines, s, component, module):
    count = 0
    cell = cell_at(s, 16, 16)
    for kind, action, height, obj in itertools.product(
        (0, 0x11, 0x20, 0x90, 0xED, 0xF0, 255),
        (0, 1, 0x10, 0x20, 0x400, 0x5001, 0x4001),
        (0, 6, 255),
        (0, 63),
    ):
        state = initial_state(s, module, TrialEditorRawPressedInput=0x2000)
        for at, fmt, number in (
            (s["TrialEditorActorChoices"], "<B", kind),
            (cell + 6, "<H", action),
            (cell + 5, "<B", height),
            (cell + 2, "<B", obj),
        ):
            write(state, at, fmt, number)
        run_case(machines, s, component, state)
        count += 1
    for kind, slot, full, same_cell, population in itertools.product(
        (0x10, 0x20, 0x90, 0xED, 0xF0),
        (0, 1, 19),
        (False, True),
        (False, True),
        (-32768, 0, 19, 20),
    ):
        state = initial_state(
            s,
            module,
            TrialEditorRawPressedInput=0x2000,
            TrialPlacementCount=population,
            TrialEditorHeldInput=0x100,
            TrialEditorChoiceRepeatTicks=32767,
        )
        write(state, s["TrialEditorActorChoices"], "<B", kind)
        for index in range(20):
            write(
                state, s["TrialMapPlacements"] + index * 164, "<B", 42 if full else 255
            )
        record = s["TrialMapPlacements"] + slot * 164
        patch(
            state,
            record,
            bytes((kind, 16 if same_cell else 10, 16 if same_cell else 10, 160)),
        )
        run_case(machines, s, component, state)
        count += 1
    for slot, command in itertools.product((0, 1, 19, 20), (0x2000, 0x2001)):
        state = initial_state(s, module, TrialEditorRawPressedInput=command)
        write(state, cell + 11, "<B", slot)
        run_case(machines, s, component, state)
        count += 1
    return count


def check_deletion(machines, s, component, module):
    count = 0
    cell = cell_at(s, 16, 16)
    for objective, kind, slot in itertools.product(
        range(16),
        (0, 0x10, 0x11, 0x20, 0x90, 0x93, 0xE0, 0xED, 0xF0, 255),
        (0, 1, 19, 255),
    ):
        state = initial_state(
            s, module, TrialEditorRawPressedInput=0x4000, TrialPlacementCount=-32768
        )
        write(state, cell + 11, "<B", slot)
        write(state, s["TrialMapPlacements"] + slot * 164, "<B", kind)
        write(state, s["TrialEditorMissionData"] + 0x206, "<H", 0xA5A0 | objective)
        run_case(machines, s, component, state)
        count += 1
    return count


def check_patrol_entry(machines, s, component, module):
    count = 0
    cell = cell_at(s, 16, 16)
    for command, route in itertools.product((0x1000, 0x8000), range(256)):
        state = initial_state(s, module, TrialEditorRawPressedInput=command)
        write(state, cell + 11, "<B", 1)
        write(state, s["TrialMapPlacements"] + 168, "<B", route)
        run_case(machines, s, component, state)
        count += 1
    for kind, slot, action, steps in itertools.product(
        (0x10, 0x11, 0x13, 0x20, 0x90, 0x91, 0x92, 0x93, 0xFF),
        (0, 1, 19, 255),
        (1, 0x400),
        (1, 160, 255),
    ):
        state = initial_state(s, module, TrialEditorRawPressedInput=0x800)
        write(state, cell + 11, "<B", slot)
        write(state, cell + 6, "<H", action)
        record = s["TrialMapPlacements"] + slot * 164
        patch(
            state, record, bytes((kind, 31, 0, steps)) + bytes((0x88, 1, 2, 3, 0)) * 32
        )
        patch(state, s["TrialEditorCursor"], struct.pack("<hh", -32768, 32767))
        run_case(machines, s, component, state)
        count += 1
    return count


def check_choices(machines, s, component, module):
    count = 0
    for command, held, repeat, tick, selection, row in itertools.product(
        (0, 0x100, 0x200, 0x300, 0x1001),
        (0, 0x100, 0x200, 0x300),
        (0, 10, 11, 32767),
        (0, 1),
        (0, 2),
        (-1, 0, 4, 5),
    ):
        state = initial_state(
            s,
            module,
            TrialEditorRawPressedInput=command,
            TrialEditorHeldInput=held,
            TrialEditorChoiceRepeatTicks=repeat,
            TrialEditorActorChoiceIndex=selection,
            TrialEditorActorChoiceColumn=row,
        )
        write(state, s["GameTick"], "<i", tick)
        run_case(machines, s, component, state)
        count += 1
    return count


def check_dispatch(machines, s, component, module):
    count = 0
    for mode, pressed, raw, skip in itertools.product(
        (-32768, -1, 0, 1, 2, 3), (0, 1, 8, 9), (0, 0x400, 0x420), (0, 1, -1)
    ):
        state = initial_state(
            s,
            module,
            TrialEditorMode=mode,
            TrialEditorRawPressedInput=pressed,
            TrialEditorRawInput=raw,
            TrialEditorSkipCursor=skip,
            TrialEditorInput=32,
            TrialEditorPressedInput=32,
        )
        record = s["TrialMapPlacements"] + 164
        patch(state, record, bytes((17, 16, 16, 5, 128, 1, 2, 3, 0)))
        write(state, cell_at(s, 17, 17) + 6, "<H", 8)
        run_case(machines, s, component, state, "ControlTrialEditorTools")
        count += 1
    mutations = (
        (
            0,
            1,
            "terrain",
            {"TrialEditorRawPressedInput": 8, "TrialEditorSkipCursor": 1},
        ),
        (0, 8, "sound", {"TrialEditorMode": 2}),
        (2, 1, "patrol", {"TrialEditorMode": 0, "TrialEditorRawPressedInput": 1}),
        (
            1,
            0x100,
            "sound",
            {
                "TrialEditorHeldInput": 0x200,
                "TrialEditorRawPressedInput": 8,
                "TrialEditorMode": 0,
            },
        ),
        (
            1,
            0x800,
            "view",
            {"TrialEditorPatrolPreviewDirection": -1, "TrialEditorMode": 0},
        ),
    )
    for mode, pressed, event, changes in mutations:
        state = initial_state(
            s, module, TrialEditorMode=mode, TrialEditorRawPressedInput=pressed
        )
        patch(state, s["TrialMapPlacements"] + 164, bytes((0x20, 10, 10, 2, 0x88, 1)))
        write(state, cell_at(s, 16, 16) + 11, "<B", 1)
        run_case(
            machines,
            s,
            component,
            state,
            "ControlTrialEditorTools",
            mutations={
                event: [
                    (s[name], struct.pack("<h", number))
                    for name, number in changes.items()
                ]
            },
        )
        count += 1
    return count


def check_carried(machines, s, component, module):
    state = initial_state(s, module)
    calls = events = 0
    previous = 0

    def step(command, mutations=None):
        nonlocal state, calls, events, previous
        updates = {
            "TrialEditorRawInput": command,
            "TrialEditorRawPressedInput": (previous ^ command) & command,
            "TrialEditorInput": command,
            "TrialEditorPressedInput": (previous ^ command) & command,
            "TrialEditorHeldInput": previous & command,
        }
        for name, number in updates.items():
            patch(state, s[name], struct.pack("<H", number), machines if calls else ())
        patch(state, s["GameTick"], struct.pack("<i", calls), machines if calls else ())
        x, z = (
            value(state, s["TrialEditorCursor"] + offset, "<h") for offset in (0, 2)
        )
        state, emitted = run_case(
            machines,
            s,
            component,
            state,
            "ControlTrialEditorTools",
            (cell_at(s, x, z),),
            mutations=mutations,
            initialize=not calls,
        )
        calls += 1
        events += emitted
        previous = command

    # Reuse the deleted slot, then retain it while placing/relocating a unique
    # kind. All frame inputs reach the real dispatcher/camera/cursor/actor code.
    for command in (0x2000, 0, 0x1000, 0, 0x8000, 0, 0x4000, 0, 0x2000, 0, 32, 0):
        step(command)
    for command in [0x200] * 36 + [0]:
        step(command)
    for _ in range(3):
        if value(state, s["TrialEditorActorChoiceIndex"], "<h") == 1:
            break
        step(0x200)
        step(0)
    else:
        raise ValueError("carried actor palette did not wrap to the unique kind")
    for command in (0x2000, 0, 32, 0, 0x2000, 0, 8, 0, 8, 0, 0x800, 0):
        step(command)
    if (
        value(state, s["TrialPlacementCount"], "<h") != 2
        or value(state, cell_at(s, 17, 16) + 11, "<B") != 255
        or value(state, cell_at(s, 18, 16) + 11, "<B") != 1
        or value(state, s["TrialEditorMode"], "<h") != 2
    ):
        raise ValueError("carried relocation/count/patrol transition differs")
    # Patrol editing itself is still a supplied boundary; supply its return to
    # actor mode before checking the dispatcher's exit-request result.
    step(0x2000, {"patrol": [(s["TrialEditorMode"], struct.pack("<h", 1))]})
    step(0)
    step(1)
    return calls, events


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    main_images, modules = (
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
    for source, name in (
        ("placement_kind", "FindTrialPlacementKind"),
        ("actor_edit", "EditTrialActors"),
        ("patrol_step", "CanTrialPatrolStep"),
    ):
        at = (sources[-1][0] + len(sources[-1][1]) + 15) & ~15
        code = compile_fixture(
            ROOT / "nonmatching/trial/mapmake.bin" / (source + ".c"), at, target=MODULE
        )
        sources.append((at, code, [(s[name], 0)]))
        print(
            f"Draft {name}: {len(code)} compiled bytes; excluded from exact C",
            flush=True,
        )
    gp = int(specs[MODULE]["gp"], 0)
    machines = [
        ActorEditorMachine(main_images[0], s, gp),
        ActorEditorMachine(main_images[1], s, gp),
        ActorEditorMachine(main_images[0], s, gp, sources),
    ]
    for machine, module in zip(machines, (*modules, modules[0]), strict=True):
        put(machine, int(specs[MODULE]["load"], 0), module)
    component = TrialMachine(main_images[0], s, gp)
    for name, check in (
        ("lookups", check_lookups),
        ("placement", check_placements),
        ("deletion", check_deletion),
        ("facing/patrol entry", check_patrol_entry),
        ("palette repeat", check_choices),
        ("dispatch/live callbacks", check_dispatch),
        ("carried calls/events", check_carried),
    ):
        print(
            f"Trial editor actors {name}: {check(machines, s, component, modules[0])} pass original/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
