#!/usr/bin/env python3
"""Check complete patrol editing and carry authored routes into runtime AI.

The real tool dispatcher, actor entry, cursor, route decoder, terrain predicate
and camera helpers execute. Sound and final SDK view publication are supplied.
Saved editor outputs also run through actual allocation/route decoding, bounded
waypoint-arrival AI ticks and cleanup. These are CPU/source checks, not ordinary
editor input recordings, navigation physics or rendered patrol evidence.
"""

import itertools
import json
import re
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch
from check_geometry import ROOT, short
from check_graphics import put
from check_trial_camera import verified_images
from check_trial_editor import MODULE, invoke, value, write
from check_trial_editor_actors import ActorEditorMachine, ActorExpected, initial_state
from check_trial_editor_navigation import accepted, adjacent, cell_at
from check_trial_engine import TrialMachine, bindings, independent_sources
import check_trial_placements as runtime
from check_water_effects import peek


class PatrolMachine(ActorEditorMachine):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.step_reply = None

    def observe(self, cpu, address, size, data):
        if data[0] == "patrol":
            self.events.append(("patrol", cpu.reg_read(mips.UC_MIPS_REG_A0)))
            return
        super().observe(cpu, address, size, data)

    def observe_step(self, cpu, address, size, data):
        super().observe_step(cpu, address, size, data)
        self.apply("step")
        if self.step_reply is not None:
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.step_reply & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class PatrolExpected(ActorExpected):
    def __init__(self, *args, step_reply=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.step_reply = step_reply

    def emit(self, name, *args):
        super().emit(name, *args)
        if name == "patrol":
            self.patrol()

    def recenter(self, x, z):
        dx = short((x - self.read("TrialEditorCursor")) * 1000)
        dz = short((z - self.read("TrialEditorCursor", 2)) * 1000)
        for name in ("TrialEditorEye", "TrialEditorTarget"):
            self.set(name, self.read(name, fmt="<i") + dx, fmt="<i")
            self.set(name, self.read(name, 8, "<i") - dz, 8, "<i")
        self.set("TrialEditorCursor", x)
        self.set("TrialEditorCursor", z, 2)
        self.view()

    def patrol(self):
        record = (
            self.s["TrialMapPlacements"] + self.read("TrialEditorPatrolPlacement") * 164
        )
        command = self.read("TrialEditorRawPressedInput", fmt="<H")
        count = self.field(record, 3)
        if command == 0x2000:
            first = self.field(record, 4)
            facing = self.read("TrialEditorPatrolFacing")
            if count == 1 and first >> 2 & 3 != facing:
                self.byte(record, 4, (first & ~12) | ((facing & 3) << 2))
            self.recenter(self.field(record, 1), self.field(record, 2))
            self.set("TrialEditorMode", 1)
            self.emit("sound", 1, 127)
        elif command == 0x4000:
            if count > 1:
                self.byte(record, 3, count - 1)
                slot = self.read("TrialEditorPatrolPlacement")
                self.emit("patrol position", slot, count - 1)
                source = self.s["TrialMapPlacements"] + slot * 164
                x, z = self.field(source, 1), self.field(source, 2)
                for index in range(count - 1):
                    step = self.field(source, 4 + index)
                    if step < 128:
                        x, z = adjacent(step & 3, x, z)
                    facing = step >> 2 & 3 if step & 128 else step & 3
                self.set("TrialEditorPatrolFacing", facing)
                self.recenter(short(x), short(z))
                self.emit("sound", 3, 127)
        elif command in (0x1000, 0x8000):
            last = record + 4 + count - 1
            step = self.field(last)
            wait = step >> 4 & 7
            if command == 0x8000:
                if step & 128 and wait:
                    if wait == 1:
                        self.byte(record, 3, count - 1)
                    else:
                        self.byte(last, 0, (step & ~0x70) | ((wait - 1) << 4))
                    self.emit("sound", 7, 127)
            elif (
                step & 128
                and step >> 2 & 3 == self.read("TrialEditorPatrolFacing")
                and count != 1
            ):
                if wait < 7:
                    self.byte(last, 0, (step & ~0x70) | ((wait + 1) << 4))
                    self.emit("sound", 7, 127)
            elif count < 160:
                facing = self.read("TrialEditorPatrolFacing")
                self.byte(record, 4 + count, 0x90 | ((facing & 3) << 2))
                self.byte(record, 3, count + 1)
                self.emit("sound", 7, 127)
            else:
                self.emit("sound", 6, 127)
        else:
            pressed = self.read("TrialEditorPressedInput", fmt="<H")
            if count >= 160:
                if pressed & 240:
                    self.emit("sound", 6, 127)
                    self.set("TrialEditorSkipCursor", 1)
                return
            direction = {0x10: 0, 0x40: 2, 0x20: 1, 0x80: 3}.get(pressed)
            if direction is None:
                return
            x, z = self.read("TrialEditorCursor"), self.read("TrialEditorCursor", 2)
            coordinate, edge = (
                (z, 0)
                if direction == 0
                else (z, 31)
                if direction == 2
                else (x, 31)
                if direction == 1
                else (x, 0)
            )
            if coordinate == edge:
                return
            if self.read("TrialEditorPatrolFacing") != direction:
                self.set("TrialEditorPatrolFacing", direction)
                self.set("TrialEditorSkipCursor", 1)
                return
            self.steps.append((direction, x, z))
            for at, contents in self.mutations.get("step", ()):
                patch(self.state, at, contents)
            reply = (
                accepted(self.state, self.s, direction, x, z)
                if self.step_reply is None
                else short(self.step_reply)
            )
            if reply:
                count = self.field(record, 3)
                self.byte(record, 4 + count, direction)
                self.byte(record, 3, count + 1)
                self.emit("sound", 7, 127)
            else:
                self.set("TrialEditorSkipCursor", 1)


def initial(
    s,
    module,
    *,
    count=1,
    step=0x80,
    facing=0,
    command=0,
    pressed=0,
    slot=1,
    cursor=(16, 16),
    origin=(15, 15),
    blocked=False,
):
    state = initial_state(
        s,
        module,
        TrialEditorMode=2,
        TrialEditorPatrolPlacement=slot,
        TrialEditorPatrolFacing=facing,
    )
    record = s["TrialMapPlacements"] + slot * 164
    # Includes count-255 traversal into the following record and count-zero's
    # read of the count byte itself. The enclosing retained mission is guarded.
    patch(state, record, bytes((0x20, *origin, count)) + bytes((step,)) * 256)
    patch(state, s["TrialEditorCursor"], struct.pack("<2h", *cursor))
    write(state, s["TrialEditorRawPressedInput"], "<H", command)
    write(state, s["TrialEditorPressedInput"], "<H", pressed)
    if blocked:
        for x, z in ((15, 16), (17, 16), (16, 15), (16, 17)):
            write(state, cell_at(s, x, z) + 6, "<H", 0x5001)
    return state


def check(
    machines,
    s,
    component,
    state,
    *,
    name="EditTrialPatrol",
    cell=0,
    mutations=None,
    step_reply=None,
    initialize=True,
):
    changes = mutations or {}
    for machine in machines:
        machine.mutations, machine.step_reply = changes, step_reply
    oracle = None

    def expected(memory):
        nonlocal oracle
        oracle = PatrolExpected(memory, s, component, changes, step_reply=step_reply)
        if name == "ControlTrialEditorTools":
            return oracle.tools(cell)
        if name == "EditTrialActors":
            return oracle.actor(cell)
        oracle.emit("patrol", cell)

    state = invoke(machines, name, (cell,), state, expected, initialize=initialize)
    for machine in machines:
        if machine.events != oracle.events or machine.steps != oracle.steps:
            raise ValueError(
                f"patrol calls differ: {machine.events} != {oracle.events}; {machine.steps} != {oracle.steps}"
            )
    return state, len(oracle.events)


def owned_cases(machines, s, component, module):
    count = 0
    for command, length, step in itertools.product(
        (0x1000, 0x8000), (0, 1, 2, 159, 160, 255), range(256)
    ):
        state = initial(
            s, module, command=command, count=length, step=step, facing=step >> 2 & 3
        )
        check(machines, s, component, state)
        count += 1
    for command, length, facing, origin, cursor in itertools.product(
        (0x2000, 0x4000),
        (0, 1, 2, 159, 160, 255),
        (-32768, -1, 0, 3, 4, 32767),
        ((0, 255), (31, 0)),
        ((-32768, 32767), (16, 16)),
    ):
        state = initial(
            s,
            module,
            command=command,
            count=length,
            step=0x83,
            facing=facing,
            origin=origin,
            cursor=cursor,
        )
        check(machines, s, component, state)
        count += 1
    for pressed, facing, length, blocked in itertools.product(
        (0, 0x10, 0x20, 0x40, 0x80, 0x30, 0xF0, 0x110),
        (-1, 0, 1, 2, 3, 4),
        (0, 1, 159, 160, 255),
        (False, True),
    ):
        state = initial(
            s, module, pressed=pressed, facing=facing, count=length, blocked=blocked
        )
        check(machines, s, component, state)
        count += 1
    for pressed, cursor in itertools.product(
        (0x10, 0x20, 0x40, 0x80),
        ((0, 0), (31, 31), (-1, 16), (32, 16), (16, -1), (16, 32)),
    ):
        facing = {0x10: 0, 0x20: 1, 0x40: 2, 0x80: 3}[pressed]
        check(
            machines,
            s,
            component,
            initial(s, module, pressed=pressed, facing=facing, cursor=cursor),
        )
        count += 1
    for slot, command in itertools.product(
        (-1, 0, 19, 20), (0x1000, 0x8000, 0x2000, 0x4000)
    ):
        check(
            machines,
            s,
            component,
            initial(s, module, slot=slot, command=command, count=2, step=0x91),
        )
        count += 1
    return count


def live_cases(machines, s, component, module):
    count = 0
    cases = (
        (dict(command=0x2000), "view"),
        (dict(command=0x4000, count=2), "view"),
        (dict(command=0x1000), "sound"),
        (dict(pressed=0x10, count=160), "sound"),
        (dict(pressed=0x10), "step"),
    )
    for fields, boundary in cases:
        state = initial(s, module, **fields)
        mutations = {
            boundary: (
                (s["TrialEditorMode"], struct.pack("<h", 2)),
                (s["TrialEditorPatrolPlacement"], struct.pack("<h", 2)),
                (s["TrialEditorPatrolFacing"], struct.pack("<h", 3)),
                (s["TrialEditorSkipCursor"], struct.pack("<h", 9)),
                (s["TrialMapPlacements"] + 164 + 3, b"\x02"),
            )
        }
        check(machines, s, component, state, mutations=mutations)
        count += 1
    for pressed, reply in itertools.product(
        (0x10, 0x20, 0x40, 0x80), (0, 1, -1, 0x10000, 0x10001, 0x8000)
    ):
        facing = {0x10: 0, 0x20: 1, 0x40: 2, 0x80: 3}[pressed]
        state = initial(s, module, pressed=pressed, facing=facing)
        check(machines, s, component, state, step_reply=reply)
        count += 1
    return count


def carried(machines, s, component, module):
    state = initial(s, module, cursor=(15, 15))
    record = s["TrialMapPlacements"] + 164
    cell = cell_at(s, 15, 15)
    write(state, cell + 11, "<B", 1)
    write(state, s["TrialEditorMode"], "<h", 1)
    for machine in machines:
        for at, contents in state.items():
            put(machine, at, bytes(contents))
    calls = events = 0
    routes = []

    def tap(command=0, pressed=0):
        nonlocal state, calls, events
        for name, number in (
            ("TrialEditorRawInput", command or pressed),
            ("TrialEditorRawPressedInput", command or pressed),
            ("TrialEditorInput", pressed),
            ("TrialEditorPressedInput", pressed),
            ("TrialEditorHeldInput", 0),
        ):
            patch(state, s[name], struct.pack("<H", number), machines)
        x, z = (value(state, s["TrialEditorCursor"] + i, "<h") for i in (0, 2))
        state, seen = check(
            machines,
            s,
            component,
            state,
            name="ControlTrialEditorTools",
            cell=cell_at(s, x, z),
            initialize=False,
        )
        calls += 1
        events += seen

    def save_route():
        length = value(state, record + 3, "<B")
        routes.append(tuple(peek(state, record + 4, length)))

    tap(0x800)  # Actual actor-editor entry into patrol mode.
    for direction in (0x20, 0x40, 0x80, 0x10):
        tap(pressed=direction)
        tap(pressed=direction)
    save_route()
    for _ in range(9):
        tap(0x1000)
    save_route()
    for _ in range(8):
        tap(0x8000)
    tap(0x4000)
    save_route()
    # A blocked attempted step keeps the cursor and route length unchanged.
    x, z = (value(state, s["TrialEditorCursor"] + i, "<h") for i in (0, 2))
    blocked = cell_at(s, x + 1, z) + 6
    previous = bytes(peek(state, blocked, 2))
    patch(state, blocked, struct.pack("<H", 0x5001), machines)
    before = value(state, record + 3, "<B")
    tap(pressed=0x20)
    tap(pressed=0x20)
    if value(state, record + 3, "<B") != before:
        raise ValueError("blocked patrol appended a move")
    patch(state, blocked, previous, machines)
    # Fill the authored capacity with alternating accepted moves, preserving
    # each real turn-only tick, then exercise full-capacity refusal and undo.
    for index in range(160 - value(state, record + 3, "<B")):
        direction = 0x20 if index % 2 == 0 else 0x80
        tap(pressed=direction)
        if value(state, record + 3, "<B") == before:
            tap(pressed=direction)
        before = value(state, record + 3, "<B")
    if before != 160:
        raise ValueError("carried patrol did not fill the real route capacity")
    save_route()
    tap(pressed=0x20)
    tap(0x1000)
    tap(0x4000)
    tap(0x2000)
    if value(state, s["TrialEditorMode"], "<h") != 1:
        raise ValueError("patrol exit did not restore actor editing")
    tap(0x800)
    tap(0x1000)
    tap(0x2000)
    save_route()
    return calls, events, routes


def runtime_routes(specs, routes):
    original, rebuilt = verified_images("trial.exe", specs)
    module, rebuilt_module = verified_images("trial/datamng.bin", specs)
    s = bindings()
    s["MemoryBase"] = 0x800DB000
    s.update(
        {
            name: int(at, 16)
            for name, at in re.findall(
                r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
                (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
            )
        }
    )
    pack = runtime.sources(s)
    machines = [
        runtime.PlacementMachine(original, module, s),
        runtime.PlacementMachine(rebuilt, rebuilt_module, s),
        runtime.PlacementMachine(rebuilt, rebuilt_module, s, pack),
    ]
    component = runtime.PlacementMachine(original, module, s)
    return runtime.route_lifetimes(machines, component, routes=routes, frames=512)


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
    gp = int(specs[MODULE]["gp"], 0)
    machines = [
        PatrolMachine(images[0], s, gp),
        PatrolMachine(images[1], s, gp),
        PatrolMachine(images[0], s, gp, sources),
    ]
    for machine, module in zip(machines, (*modules, modules[0]), strict=True):
        put(machine, int(specs[MODULE]["load"], 0), module)
    component = TrialMachine(images[0], s, gp)
    print(
        f"Patrol editor: {owned_cases(machines, s, component, modules[0])} command/edge/capacity cases pass",
        flush=True,
    )
    print(
        f"Patrol editor: {live_cases(machines, s, component, modules[0])} callback/narrowed-return cases pass",
        flush=True,
    )
    calls, events, routes = carried(machines, s, component, modules[0])
    print(
        f"Patrol editor: {calls} carried dispatcher calls / {events} events pass",
        flush=True,
    )
    lifetimes, ticks = runtime_routes(specs, routes)
    print(
        f"Edited patrols: {lifetimes} runtime lifetimes / {ticks} actual AI ticks and cleanup pass",
        flush=True,
    )


if __name__ == "__main__":
    main()
