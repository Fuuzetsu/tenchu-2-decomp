#!/usr/bin/env python3
"""Check editor patrol validation, view rotation and direction remapping.

Original, rebuilt and independent C execute the actual patrol predicate and
rotation helpers. The complete patrol predicate remains a nonmatching draft.
Only SDK view publication is supplied; these are not editor/play captures.
"""

import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_trial_camera import verified_images
from check_trial_editor import MODULE, invoke, value, write
from check_trial_engine import TrialMachine, bindings, independent_sources
from check_water_effects import peek


class NavigationMachine(TrialMachine):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.steps, self.views = [], []
        at = self.symbols["CanTrialPatrolStep"]
        at = self.redirects.get(at, at)
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe_step, begin=at, end=at)
        at = self.symbols["GsSetRefView2"]
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.publish_view, begin=at, end=at)

    def observe_step(self, cpu, address, size, data):
        self.steps.append(
            tuple(short(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(3))
        )

    def publish_view(self, cpu, address, size, data):
        pointer = cpu.reg_read(mips.UC_MIPS_REG_A0)
        self.views.append((pointer, get(self, pointer, 32)))
        cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def call(self, address, *args, **kwargs):
        self.steps.clear()
        self.views.clear()
        kwargs.setdefault("instruction_limit", 1000000)
        return super().call(address, *args, **kwargs)


def cell_at(s, x, z):
    return s["TrialMapLayout"] + (z * 32 + x) * 12


def adjacent(direction, x, z):
    # The leaf treats every direction other than zero/one/two as left.
    dx, dz = ((0, -1), (1, 0), (0, 1), (-1, 0))[
        direction if direction in (0, 1, 2) else 3
    ]
    return x + dx, z + dz


def accepted(state, s, direction, x, z):
    direction, x, z = short(direction), short(x), short(z)
    source = cell_at(s, x, z)
    destination = cell_at(s, *adjacent(direction, x, z))
    source_action = value(state, source + 6, "<H")
    destination_action = value(state, destination + 6, "<H")
    obj = value(state, destination + 2, "<B")
    if destination_action & 0xF000 == 0x5000:
        return 0
    if not destination_action & 0x800 and destination_action & 0x4C8:
        return 0
    if obj != 63:
        flags = value(state, s["TrialObjectDefinitions"] + obj * 4, "<H")
        if flags & 15 or flags & 0xF000 == 0x9000:
            return 0
    delta = (value(state, destination + 4, "<H") >> 8) - (
        value(state, source + 4, "<H") >> 8
    )
    source_ramps, destination_ramps = source_action & 6, destination_action & 6
    source_rotation = value(state, source + 1, "<B")
    destination_rotation = value(state, destination + 1, "<B")
    source_opposite = (source_rotation + 2) & 3
    destination_opposite = (destination_rotation + 2) & 3

    # Enumerate the accepted connections for each height relationship. Keep the
    # original asymmetry: a ramp can leave for equal-height flat ground sideways.
    if delta == 0:
        return int(
            (source_ramps and not destination_ramps)
            or (source_ramps and source_rotation == destination_opposite)
            or (
                not source_ramps
                and (not destination_ramps or destination_opposite == direction)
            )
        )
    if delta > 0:
        single = (
            destination_ramps & 2
            and delta == 1
            and destination_rotation == direction
            and (not source_ramps or source_rotation == destination_rotation)
        )
        double = (
            destination_ramps & 4
            and (delta == 2 or (source_ramps & 2 and delta == 1))
            and destination_rotation == direction
            and (
                not source_ramps
                or destination_rotation in (source_rotation, source_opposite)
            )
        )
        return int(bool(single or double))
    single = (
        source_ramps & 2
        and delta == -1
        and source_opposite == direction
        and (not destination_ramps or destination_opposite == direction)
    )
    double = (
        source_ramps & 4
        and (delta == -2 or (destination_ramps & 2 and delta == -1))
        and source_opposite == direction
        and (
            not destination_ramps
            or direction in (destination_rotation, destination_opposite)
        )
    )
    return int(bool(single or double))


def pair_state(s, direction, source_fields, destination_fields, *, x=16, z=16):
    source = cell_at(s, x, z)
    destination = cell_at(s, *adjacent(direction, x, z))
    # A single region also represents invalid object indices aliasing grid cells.
    begin = s["TrialMapLayout"] - 512
    state = owned([], ((begin, 12288 + 1024),))
    for address, (height, action, rotation, obj) in (
        (source, source_fields),
        (destination, destination_fields),
    ):
        patch(
            state,
            address,
            struct.pack(
                "<4BHH4B", 0, rotation, obj, 3, height << 8 | 173, action, 0, 9, 0, 255
            ),
        )
    return state


def step_case(machines, s, direction, source, destination, *, flags=0, x=16, z=16):
    state = pair_state(s, short(direction), source, destination, x=short(x), z=short(z))
    obj = destination[3]
    if obj != 63:
        write(state, s["TrialObjectDefinitions"] + obj * 4, "<H", flags)
    invoke(
        machines,
        "CanTrialPatrolStep",
        (direction, x, z),
        state,
        lambda state: accepted(state, s, direction, x, z),
    )


def check_steps(machines, s):
    count = 0
    for (
        source_ramps,
        destination_ramps,
        source_rotation,
        destination_rotation,
        direction,
        delta,
    ) in itertools.product(
        (0, 2, 4, 6), (0, 2, 4, 6), range(4), range(4), range(4), range(-3, 4)
    ):
        step_case(
            machines,
            s,
            direction,
            (10, source_ramps, source_rotation, 63),
            (10 + delta, destination_ramps, destination_rotation, 63),
        )
        count += 1
    for action, obj, flags in itertools.product(
        (0, 8, 0x40, 0x80, 0x400, 0x4C8, 0x800, 0xCC8, 0x5000, 0x5800, 0x9000, 0xF000),
        (0, 11, 12, 63, 255),
        (0, 1, 8, 15, 0x10, 0x9000, 0xF000),
    ):
        step_case(machines, s, 0, (5, 0, 0, 63), (5, action, 2, obj), flags=flags)
        count += 1
    for direction, rotation, heights in itertools.product(
        (-32768, -1, 0, 1, 2, 3, 4, 65536, 65539),
        (0, 3, 4, 255),
        ((0, 0), (0, 255), (255, 0), (255, 255)),
    ):
        step_case(
            machines,
            s,
            direction,
            (heights[0], 6, rotation, 63),
            (heights[1], 6, rotation, 63),
        )
        count += 1
    # No bounds check: left of column zero aliases the previous row's last cell.
    for direction, x, z in (
        (3, 0, 8),
        (1, 31, 8),
        (0, 0, 0),
        (2, 31, 31),
        (0, 65536, 65536),
    ):
        step_case(machines, s, direction, (0, 0, 0, 63), (0, 0, 0, 63), x=x, z=z)
        count += 1
    return count


def validation_state(s, seed, count, blocker):
    placements, layout = s["TrialMapPlacements"], s["TrialMapLayout"]
    state = owned([], ((placements - 8, layout + 12288 + 16 - placements),))
    flat = struct.pack("<4BHH4B", 0, 0, 63, 0, 0, 0, 0, 0, 0, 255)
    patch(state, layout, flat * 1024)
    # Counts up to 255 intentionally read subsequent records/the following data.
    patch(state, placements, bytes([128]) * (20 * 164 + 256))
    for index in range(20):
        kind = 255 if (index + seed) % 5 == 0 else 17
        route = [128] + [
            128 if (step + seed) % 3 == 0 else (step + seed) % 4
            for step in range(1, 160)
        ]
        patch(
            state, placements + index * 164, bytes((kind, 16, 16, count)) + bytes(route)
        )
    if blocker:
        for x, z in ((16, 15), (17, 16), (16, 17), (15, 16)):
            write(state, cell_at(s, x, z) + 6, "<H", 8)
    return state


def validate(state, s, calls):
    for slot in range(1, 20):
        record = s["TrialMapPlacements"] + slot * 164
        if value(state, record, "<B") == 255:
            continue
        x, z = value(state, record + 1, "<B"), value(state, record + 2, "<B")
        step = 1
        while step < value(state, record + 3, "<B"):
            command = value(state, record + 4 + step, "<B")
            if command < 128:
                direction = command & 3
                calls.append((direction, short(x), short(z)))
                if not accepted(state, s, direction, x, z):
                    write(state, record + 3, "<B", step)
                    break
                x, z = adjacent(direction, x, z)
            step += 1


def check_validation(machines, s):
    cases = calls = 0
    for seed, count, blocker in itertools.product(
        range(4), (0, 1, 2, 10, 160, 255), (False, True)
    ):
        state = validation_state(s, seed, count, blocker)
        expected_calls = []
        state = invoke(
            machines,
            "ValidateTrialPatrols",
            (),
            state,
            lambda state: validate(state, s, expected_calls),
        )
        if any(machine.steps != expected_calls for machine in machines):
            raise ValueError("patrol validation traversal differs")
        calls += len(expected_calls)
        # Carry the already shortened routes through a second pass unchanged.
        expected_calls = []
        invoke(
            machines,
            "ValidateTrialPatrols",
            (),
            state,
            lambda state: validate(state, s, expected_calls),
            initialize=False,
        )
        if any(machine.steps != expected_calls for machine in machines):
            raise ValueError("carried patrol validation traversal differs")
        calls += len(expected_calls)
        cases += 2
    return cases, calls


def check_remap(machines, s, module):
    table, direction = s["TrialEditorDirectionMap"], s["TrialEditorViewDirection"]
    load = 0x800CC2C8
    count = 0
    for mode, nibble, others in itertools.product(
        (-1, 0, 1, 2, 3, 4, 65536, 65539), range(16), (0, 1, 0xFF0F, 0x8000, 0xFFFF0000)
    ):
        state = owned([], ((direction - 8, 18),))
        write(state, direction, "<h", short(mode))
        argument = others | nibble << 4
        mapped = struct.unpack_from(
            "<H", module, table - load + short(mode) * 30 + nibble * 2
        )[0]
        expected = ((argument & 0xFF0F) | mapped << 4) & 65535
        invoke(
            machines,
            "RemapTrialEditorInput",
            (argument,),
            state,
            lambda _, n=expected: n,
        )
        count += 1
    return count


def rotated(component, vector, angle, axis):
    sine, cosine = (
        component.call("rsin", short(angle)),
        component.call("rcos", short(angle)),
    )
    x, y, z = vector
    if axis == "X":
        return (
            x,
            signed(z * sine + y * cosine) >> 12,
            signed(z * cosine - y * sine) >> 12,
        )
    return signed(x * cosine - z * sine) >> 12, y, signed(x * sine + z * cosine) >> 12


def check_views(machines, component, s):
    eye, target, rotation, view = (
        s[name]
        for name in (
            "TrialEditorEye",
            "TrialEditorTarget",
            "TrialEditorRotation",
            "CameraReferenceView",
        )
    )
    cases = 0
    for position, center, pitch, yaw in itertools.product(
        ((0, -10000, 15000), (-2147483648, 2147483647, -1)),
        ((0, 0, 0), (31000, -3000, -31000)),
        (-32768, -1024, 0, 1024),
        (-32768, -1, 0, 1024, 32767),
    ):
        state = owned([], ((eye - 8, 48), (rotation - 8, 24), (view - 8, 48)))
        patch(state, eye, struct.pack("<3iI", *position, 0x12345678))
        patch(state, target, struct.pack("<3iI", *center, 0x87654321))
        patch(state, rotation, struct.pack("<4h", pitch, yaw, 321, 765))
        offset = tuple(signed(a - b) for a, b in zip(position, center))
        offset = rotated(component, rotated(component, offset, pitch, "X"), yaw, "Y")
        result = (*[signed(a + b) for a, b in zip(offset, center)], *center)

        def expect(state):
            patch(state, view, struct.pack("<6i", *result))

        state = invoke(machines, "UpdateTrialEditorView", (), state, expect)
        expected_view = [(view, peek(state, view, 32))]
        if any(machine.views != expected_view for machine in machines):
            raise ValueError("editor view publication differs")
        cases += 1
    return cases


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    main_images, module_images = (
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
    address = (sources[-1][0] + len(sources[-1][1]) + 15) & ~15
    code = compile_fixture(
        ROOT / "nonmatching/trial/mapmake.bin/patrol_step.c", address, target=MODULE
    )
    sources.append((address, code, [(s["CanTrialPatrolStep"], 0)]))
    machines = [
        NavigationMachine(main_images[0], s, int(specs[MODULE]["gp"], 0)),
        NavigationMachine(main_images[1], s, int(specs[MODULE]["gp"], 0)),
        NavigationMachine(main_images[0], s, int(specs[MODULE]["gp"], 0), sources),
    ]
    for machine, module in zip(
        machines, (*module_images, module_images[0]), strict=True
    ):
        put(machine, int(specs[MODULE]["load"], 0), module)
    component = TrialMachine(main_images[0], s, int(specs[MODULE]["gp"], 0))
    for label, check in (
        ("patrol step draft", lambda: check_steps(machines, s)),
        ("validation passes/step calls", lambda: check_validation(machines, s)),
        ("input remapping", lambda: check_remap(machines, s, module_images[0])),
        ("view rotation/publication", lambda: check_views(machines, component, s)),
    ):
        print(
            f"Trial editor {label}: {check()} pass original/rebuilt/independent C",
            flush=True,
        )
    for machine in machines:
        if (
            get(machine, int(specs[MODULE]["load"], 0), len(module_images[0]))
            != module_images[0]
        ):
            raise ValueError("navigation checks modified the module")
    print(f"Patrol predicate draft: {len(code)} bytes; still outside exact C coverage")


if __name__ == "__main__":
    main()
