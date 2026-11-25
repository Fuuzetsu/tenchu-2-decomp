#!/usr/bin/env python3
"""Check trial grid placement, trap selection and terrain action tags.

Actual heap allocation/free, clearing, trap coverage/selection and action tagging
execute, with independently linked matching C and complete drafts. Object
footprint adjustment, terrain shading and footprint finalization are supplied
boundaries. These are owned CPU layouts and lifetimes, not ordinary play.
"""

from collections import Counter
import itertools
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
from check_water_effects import peek

NODES, MODELS, HEADERS, TARGETS = 0x80160008, 0x80170008, 0x80172008, 0x80180008
STACK, HEAP_BYTES = 0x801FF000, 0x40000
GP = (
    "PreviousMapFlameCollision",
    "MapDynamicObjectCount",
    "MapStaticObjectCount",
    "MapObjectActionCount",
    "MapStaticObjects",
    "MapDynamicObjects",
    "MapObjectActions",
)
NAMES = {
    "FindTrialTrapTarget": "target",
    "TagTrialActionSurface": "tag",
    "IsTrialTrapCovered": "covered",
    "ApplyTrialObjectFootprint": "footprint",
    "ShadeTrialObjectTerrain": "shade",
    "FinalizeTrialObjectSurfaces": "finalize",
    "valloc": "allocate",
    "vfree": "free",
    "memset": "clear",
}
SUPPLIED = {"footprint", "shade", "finalize"}


def payload(name, args, read):
    if name == "target":
        return (
            name,
            *args[:2],
            args[2] & 0xFFFFFFFF,
            *args[3:5],
            read(args[2], max(0, args[3]) * 4),
        )
    if name in ("tag", "covered", "footprint"):
        count = 6 if name == "tag" else 5 if name == "footprint" else 4
        values = list(args[:count])
        values[0] &= 0xFFFFFFFF
        if name == "footprint":
            values[4] = short(values[4])
        return (name, *values, read(values[0], max(0, values[1]) * 16))
    if name == "shade":
        return (name, *args[:3], short(args[3]))
    if name == "finalize":
        return (
            name,
            args[0] & 0xFFFFFFFF,
            args[1],
            read(args[0], max(0, args[1]) * 16),
        )
    if name == "clear":
        return (name, args[0] & 0xFFFFFFFF, args[1], args[2])
    return (name, args[0] & 0xFFFFFFFF)


class LoadingMachine(ThinkingMachine):
    event_payload = staticmethod(payload)

    def __init__(
        self, image, symbols, gp, sources=(), *, supplied=SUPPLIED, names=NAMES
    ):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols = symbols
        self.supplied = supplied
        self.events, self.mutations, self.occurrences, self.totals = (
            [],
            {},
            Counter(),
            Counter(),
        )
        self.routes = {}
        for address, code, entries in sources:
            self.load_source(address, code, entries)
            self.routes.update((entry, address + offset) for entry, offset in entries)
        self.canonical = {at: entry for entry, at in self.routes.items()}
        for entry, at in self.routes.items():
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, at, begin=entry, end=entry
            )
        self.names = {symbols[name]: event for name, event in names.items()}
        for entry in self.names:
            at = self.routes.get(entry, entry)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)
        for name in ("SystemOut", "rand", "LoadFile", "DrawModelInstance"):
            at = self.routes.get(symbols[name], symbols[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.forbidden, name, begin=at, end=at
            )

    def redirect(self, cpu, address, size, target):
        cpu.reg_write(mips.UC_MIPS_REG_PC, target)

    def forbidden(self, cpu, address, size, name):
        raise ValueError(f"trial object initialization unexpectedly called {name}")

    def call(self, entry, *args, instruction_limit=4000000):
        for i, value in enumerate(args[4:]):
            put(self, STACK + 16 + i * 4, struct.pack("<I", value & 0xFFFFFFFF))
        return super().call(entry, *args[:4], instruction_limit=instruction_limit)

    def boundary(self, cpu, address, size, data):
        name = self.names[self.canonical.get(address, address)]
        args = [signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4)]
        args += list(
            struct.unpack("<2i", get(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, 8))
        )
        self.events.append(
            self.event_payload(
                name, args, lambda at, size: get(self, at & 0xFFFFFFFF, size)
            )
        )
        key = (name, self.occurrences[name])
        self.occurrences[name] += 1
        self.totals[name] += 1
        for at, contents in self.mutations.get(key, ()):
            put(self, at, contents)
        if name in self.supplied:
            cpu.reg_write(mips.UC_MIPS_REG_V0, 12345)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initial_state(s, heap=False):
    regions = [
        (NODES - 8, 256 * 16 + 16),
        (TARGETS - 8, 32 * 4 + 16),
        (
            s["TrialMapObjectModels"] - 8,
            s["TrialMapLayout"] + 32 * 32 * 12 + 8 - (s["TrialMapObjectModels"] - 8),
        ),
        (s["TrialTrapProbeOffsets"] - 8, 48),
    ]
    if heap:
        regions += [
            (MODELS - 8, 12 * 256 + 16),
            (HEADERS - 8, 12 * 64 + 16),
            (s["MemoryBase"] - 8, HEAP_BYTES + 16),
            (s["LastAllocation"] - 8, 20),
            (s["MapObjectModelCount"] - 8, 20),
            (s["MapDynamicObjectCount"] - 8, 48),
            (s["MapFlameContact"] - 8, 104),
            (s["PreviousMapFlameCollision"] - 8, 20),
        ]
    state = owned((), regions)
    patch(state, s["TrialMapLayout"], bytes(32 * 32 * 12))
    for index in range(1024):
        patch(state, s["TrialMapLayout"] + index * 12 + 2, b"\x3f")
    patch(state, s["TrialObjectDefinitions"], bytes(48))
    for name, scale in (
        ("TrialTrapProbeOffsets", 200),
        ("TrialTrapActionOffsets", 1000),
    ):
        patch(
            state, s[name], struct.pack("<8h", 0, scale, scale, 0, 0, -scale, -scale, 0)
        )
    if heap:
        word(state, s["MemoryBase"], 0)
        word(state, s["MemoryBase"] + 4, HEAP_BYTES // 4 - 2)
        word(state, s["LastAllocation"], s["MemoryBase"] + 8)
        half(state, s["MapObjectModelCount"], 12)
        for i in range(12):
            word(state, s["TrialMapObjectModels"] + i * 4, MODELS + i * 256)
            word(state, MODELS + i * 256, HEADERS + i * 64)
    return state


class Expected:
    event_payload = staticmethod(payload)

    def __init__(self, machines, component, symbols, state):
        self.machines, self.component, self.s, self.state = (
            machines,
            component,
            symbols,
            state,
        )
        self.events, self.mutations, self.occurrences = [], {}, Counter()

    def value(self, at, fmt="<h"):
        return struct.unpack(
            fmt, peek(self.state, at & 0xFFFFFFFF, struct.calcsize(fmt))
        )[0]

    def emit(self, name, *args):
        self.events.append(
            self.event_payload(
                name, args, lambda at, size: peek(self.state, at & 0xFFFFFFFF, size)
            )
        )
        key = (name, self.occurrences[name])
        self.occurrences[name] += 1
        for at, contents in self.mutations.get(key, ()):
            patch(self.state, at, contents)

    def install(self):
        for machine in self.machines:
            machine.events.clear()
            machine.occurrences.clear()
            machine.mutations = self.mutations
            for at, contents in self.state.items():
                put(machine, at, bytes(contents))

    def check(self, name, args, result=None):
        for machine in self.machines:
            actual = machine.checked_call(self.s[name], *args)
            if result is not None and actual != result:
                raise ValueError(f"{name} result differs: {actual} != {result}")
            if machine.events != self.events:
                difference = next(
                    (i, a, b)
                    for i, (a, b) in enumerate(
                        itertools.zip_longest(machine.events, self.events)
                    )
                    if a != b
                )
                raise ValueError(f"{name} event differs: {difference}")
        verify(self.machines, self.state)

    def cell(self, row, column):
        return (self.s["TrialMapLayout"] + (row * 32 + column) * 12) & 0xFFFFFFFF

    def tag(self, nodes, count, row, column, height, action):
        self.emit("tag", nodes, count, row, column, height, action)
        x, z = signed(-(16 - column) * 200 + 100), signed((16 - row) * 200 - 100)
        for i in range(max(0, count)):
            node = nodes + i * 16
            y, _, x1, z1, x2, z2, material, _ = struct.unpack(
                "<8h", peek(self.state, node, 16)
            )
            if x1 < x < x2 and z1 < z < z2 and y == height:
                half(
                    self.state, node + 12, (material & 0xF000) | 0x400 | (action & 127)
                )
                break

    def covered(self, nodes, count, row, column):
        self.emit("covered", nodes, count, row, column)
        cell = self.cell(row, column)
        angle = self.value(cell + 1, "<B")
        dx, dz = struct.unpack(
            "<2h", peek(self.state, self.s["TrialTrapProbeOffsets"] + angle * 4, 4)
        )
        point = (
            signed(dx + 100 - (16 - column) * 200),
            signed((16 - row) * 200 + dz - 100),
        )
        height = -(self.value(cell + 4, "<H") >> 8) * 100 + 50
        for i in range(max(0, count)):
            y, _, x1, z1, x2, z2, _, _ = struct.unpack(
                "<8h", peek(self.state, nodes + i * 16, 16)
            )
            if x1 < point[0] < x2 and z1 < point[1] < z2 and y < height:
                return 1
        return 0

    def target(self, row, column, targets, count, switches):
        self.emit("target", row, column, targets, count, switches)
        used = short(
            sum(
                bool(self.value(targets + i * 4, "<H") & 1)
                for i in range(max(0, count))
            )
        )
        nearest, selected = 32767, -1
        for i in range(max(0, count)):
            flags, cell = struct.unpack("<2H", peek(self.state, targets + i * 4, 4))
            distance = signed(
                signed(abs(signed(column - (cell & 255))))
                + signed(abs(signed(row - (cell >> 8))))
            )
            if (
                count < switches or used == count or not flags & 1
            ) and distance < nearest:
                nearest, selected = distance, i
        if selected >= 0:
            half(
                self.state,
                targets + selected * 4,
                self.value(targets + selected * 4, "<H") | 1,
            )
        return short(selected)

    def memory(self, name, value):
        self.emit(name, value)
        s = self.s
        put(
            self.component,
            s["MemoryBase"] - 8,
            peek(self.state, s["MemoryBase"] - 8, HEAP_BYTES + 16),
        )
        put(
            self.component,
            s["LastAllocation"],
            peek(self.state, s["LastAllocation"], 4),
        )
        result = (
            self.component.call(s["valloc" if name == "allocate" else "vfree"], value)
            & 0xFFFFFFFF
        )
        patch(
            self.state,
            s["MemoryBase"] - 8,
            get(self.component, s["MemoryBase"] - 8, HEAP_BYTES + 16),
        )
        patch(
            self.state, s["LastAllocation"], get(self.component, s["LastAllocation"], 4)
        )
        return result

    def clear(self, at, size):
        self.emit("clear", at, 0, size)
        patch(self.state, at, bytes(size))

    def initialize(self, nodes, count):
        s, state = self.s, self.state
        half(state, s["MapFlameContact"] + 86, -1)
        models = self.value(s["MapObjectModelCount"])
        word(state, s["PreviousMapFlameCollision"], -1)
        for i in range(max(0, models)):
            header = self.value(
                self.value(s["TrialMapObjectModels"] + i * 4, "<I"), "<I"
            )
            word(
                state,
                header,
                (self.value(s["TrialObjectDefinitions"] + i * 4 + 2, "<B") >> 1) * 100,
            )
        for name, number in (
            ("MapDynamicObjectCount", 0),
            ("MapStaticObjectCount", 0),
            ("MapObjectActionCount", 1),
        ):
            half(state, s[name], number)
        target_count, switches = 0, 0
        for row, column in itertools.product(range(32), repeat=2):
            cell = self.cell(row, column)
            model = self.value(cell + 2, "<B")
            if model != 63:
                flags = self.value(s["TrialObjectDefinitions"] + model * 4, "<H")
                group, variant = flags & 0xF000, flags & 0xF0
                if (
                    group in (0x1000, 0x2000, 0x3000)
                    and self.value(s["MapObjectActionCount"]) < 125
                ):
                    half(
                        state,
                        s["MapObjectActionCount"],
                        self.value(s["MapObjectActionCount"]) + 1,
                    )
                    which = "MapDynamicObjectCount"
                else:
                    which = (
                        "MapDynamicObjectCount"
                        if group == 0x9000
                        or variant in (0x10, 0x20, 0x30, 0x70, 0x60, 0x50)
                        else "MapStaticObjectCount"
                    )
                half(state, s[which], self.value(s[which]) + 1)
            group = self.value(cell + 6, "<H") & 0xF000
            if group in (0x4000, 0x6000, 0x8000):
                target_count += not self.covered(nodes, count, row, column)
            elif group == 0x5000 and self.value(s["MapObjectActionCount"]) < 125:
                half(
                    state,
                    s["MapObjectActionCount"],
                    self.value(s["MapObjectActionCount"]) + 1,
                )
                switches += 1
        for name, counter, size in (
            ("MapStaticObjects", "MapStaticObjectCount", 24),
            ("MapDynamicObjects", "MapDynamicObjectCount", 120),
            ("MapObjectActions", "MapObjectActionCount", 112),
        ):
            address = self.memory("allocate", self.value(s[counter]) * size)
            word(state, s[name], address)
            self.clear(address, self.value(s[counter]) * size)
        targets = self.memory("allocate", target_count * 4)
        self.clear(targets, target_count * 4)
        half(state, self.value(s["MapObjectActions"], "<I") + 104, 19)
        dynamic_index, static_index, action_index, target_index = 0, 0, 1, 0
        for row, column in itertools.product(range(32), repeat=2):
            cell = self.cell(row, column)
            model = self.value(cell + 2, "<B")
            if model != 63:
                definition = s["TrialObjectDefinitions"] + model * 4
                flags = self.value(definition, "<H")
                group, variant = flags & 0xF000, flags & 0xF0
                action_kind = {0x1000: 7, 0x2000: 6, 0x3000: 5}.get(group)
                if action_kind and action_index >= self.value(
                    s["MapObjectActionCount"]
                ):
                    action_kind = None
                kind = action_kind or (
                    4
                    if group == 0x9000
                    else 18
                    if variant in (0x10, 0x20, 0x30, 0x70)
                    else 14
                    if variant == 0x60
                    else {1: 15, 2: 11}.get(flags & 15, 13)
                    if variant == 0x50
                    else None
                )
                if action_kind:
                    action = (
                        self.value(s["MapObjectActions"], "<I") + action_index * 112
                    )
                    half(state, action + 104, kind)
                    if kind in (6, 7):
                        half(state, action + 106, dynamic_index)
                        half(state, action + 86, -1)
                        self.tag(nodes, count, row, column, 0, action_index)
                # Position is sampled after tagging for collapse objects.
                x, z = -(16 - column) * 2000 + 1000, (16 - row) * 2000 - 1000
                y = 0 if kind in (6, 7) else -(self.value(cell + 4, "<H") >> 8) * 1000
                yaw = (self.value(cell + 3, "<B") << 10) & (
                    0x7F0 if kind == 5 else 0xFF0
                )
                if kind is None:
                    obj = self.value(s["MapStaticObjects"], "<I") + static_index * 24
                    patch(state, obj, struct.pack("<3i", x, y, z))
                    half(state, obj + 16, model)
                    half(state, obj + 18, yaw)
                    self.emit("footprint", nodes, count, row, column, model)
                    if variant == 0x40:
                        obj = (
                            self.value(s["MapStaticObjects"], "<I") + static_index * 24
                        )
                        self.emit(
                            "shade",
                            row,
                            column,
                            signed(
                                self.value(obj + 4, "<i")
                                - self.value(definition + 2, "<B") * 100
                            ),
                            0,
                        )
                    static_index += 1
                else:
                    obj = self.value(s["MapDynamicObjects"], "<I") + dynamic_index * 120
                    half(state, obj + 116, kind)
                    half(state, obj + 112, model)
                    if kind == 5:
                        half(state, obj + 104, action_index)
                    if kind == 18 or kind in (11, 13, 15):
                        half(
                            state,
                            obj + 118,
                            variant
                            if kind == 18
                            else self.value(definition + 2, "<B") * 100,
                        )
                    patch(state, obj + 88, struct.pack("<3i", x, y, z))
                    half(state, obj + 114, yaw)
                    patch(state, obj + 24, struct.pack("<3i", x, y, z))
                    half(state, obj + 86, -1)
                    half(state, obj + 82, yaw)
                    if kind == 18:
                        self.emit("footprint", nodes, count, row, column, model)
                        obj = (
                            self.value(s["MapDynamicObjects"], "<I")
                            + dynamic_index * 120
                        )
                        height = signed(
                            self.value(obj + 92, "<i")
                            - self.value(definition + 2, "<B") * 100
                        )
                        angle = (
                            short(self.value(obj + 114, "<H") | 0x8000)
                            if self.value(obj + 118) == 0x30
                            else 0
                        )
                        self.emit("shade", row, column, height, angle)
                    dynamic_index += 1
                action_index += bool(action_kind)
            group = self.value(cell + 6, "<H") & 0xF000
            if group in (0x4000, 0x6000, 0x8000) and not self.covered(
                nodes, count, row, column
            ):
                patch(
                    state,
                    targets + target_index * 4,
                    struct.pack("<2H", group, (row << 8) | column),
                )
                target_index += 1
        for row, column in itertools.product(range(32), repeat=2):
            cell = self.cell(row, column)
            if (
                self.value(cell + 6, "<H") & 0xF000 != 0x5000
                or not target_count
                or action_index >= self.value(s["MapObjectActionCount"])
            ):
                continue
            height = -(self.value(cell + 4, "<H") >> 8) * 100
            target = (
                targets + self.target(row, column, targets, target_count, switches) * 4
            )
            group = self.value(target, "<H") & 0xF000
            coordinate = self.value(target + 2, "<H")
            target_row, target_column = coordinate >> 8, coordinate & 255
            action = self.value(s["MapObjectActions"], "<I") + action_index * 112
            if group in (0x4000, 0x6000, 0x8000):
                half(state, action + 104, {0x4000: 12, 0x6000: 10, 0x8000: 14}[group])
            cell = self.cell(target_row, target_column)
            rotation = self.value(cell + 1, "<B")
            dx, dz = struct.unpack(
                "<2h", peek(state, s["TrialTrapActionOffsets"] + rotation * 4, 4)
            )
            angle = (
                ((rotation + 2) & 3) << 6
                if self.value(action + 104) == 10
                else (rotation << 6) & 0xC0
            )
            patch(
                state,
                action + 88,
                struct.pack(
                    "<4i",
                    dx + 1000 - (16 - target_column) * 2000,
                    short(-(self.value(cell + 4, "<H") >> 8) * 1000 + 500),
                    (16 - target_row) * 2000 + dz - 1000,
                    angle,
                ),
            )
            self.tag(nodes, count, row, column, height, action_index)
            action_index += 1
        self.emit("finalize", nodes, count)
        self.memory("free", targets)
        return dynamic_index, static_index, action_index, target_index


def set_cell(
    state, s, row, column, *, model=63, rotation=0, height=0, action=0, orientation=0
):
    patch(
        state,
        s["TrialMapLayout"] + (row * 32 + column) * 12,
        struct.pack(
            "<4B4H",
            0,
            orientation,
            model,
            rotation,
            (height << 8) | 0x5A,
            action,
            0x1234,
            0xABCD,
        ),
    )


def helper_checks(machines, component, s):
    tests = 0
    for row, column, used, count, switches in itertools.product(
        (0, 1, 31, -1, 32767, 32768, -0x80000000, 0x7FFFFFFF),
        (0, 1, 31, -0x80000000),
        (0, 1, 5, 15),
        (-1, 0, 1, 4),
        (0, 3, 4, 5, 65536),
    ):
        state = initial_state(s)
        for i, coordinate in enumerate((0x0001, 0x0100, 0x1F1F, 0x0001)):
            patch(
                state,
                TARGETS + i * 4,
                struct.pack(
                    "<2H",
                    (0x4000, 0x6000, 0x8000, 0x4560)[i] | ((used >> i) & 1),
                    coordinate,
                ),
            )
        scene = Expected(machines, component, s, state)
        scene.install()
        args = (row, column, TARGETS, count, switches)
        answer = scene.target(*args)
        scene.check("FindTrialTrapTarget", args, answer)
        tests += 1
    for covered, row, column, edge, height, count in itertools.product(
        (False, True), (0, 16, 31), (0, 16, 31), (-1, 0, 1), (0, 1, 255), (-1, 0, 3)
    ):
        state = initial_state(s)
        orientation = (row + column) & 3
        set_cell(state, s, row, column, orientation=orientation, height=height)
        dx, dz = (
            ((0, 200), (200, 0), (0, -200), (-200, 0))[orientation]
            if covered
            else (0, 0)
        )
        x, z = dx + 100 - (16 - column) * 200, (16 - row) * 200 + dz - 100
        y = -height * 100 + (50 if covered else 0)
        for i in range(3):
            patch(
                state,
                NODES + i * 16,
                struct.pack(
                    "<8h",
                    short(y - (i == 2)),
                    77,
                    short(x + edge if i == 0 else x - 1),
                    short(z - 1),
                    short(x + 1),
                    short(z + 1),
                    -1234,
                    0x1234,
                ),
            )
        scene = Expected(machines, component, s, state)
        scene.install()
        if covered:
            args = (NODES, count, row, column)
            answer = scene.covered(*args)
            scene.check("IsTrialTrapCovered", args, answer)
        else:
            args = (NODES, count, row, column, y, 0x123480FF)
            scene.tag(*args)
            scene.check("TagTrialActionSurface", args)
        tests += 1
    for axis, delta, orientation in itertools.product(range(5), (-1, 0, 1), range(4)):
        state = initial_state(s)
        set_cell(state, s, 16, 16, orientation=orientation, height=1)
        dx, dz = ((0, 200), (200, 0), (0, -200), (-200, 0))[orientation]
        x, z, y = dx + 100, dz - 100, -50
        node = [y - 1, 99, x - 1, z - 1, x + 1, z + 1, -1, 0]
        field = (2, 4, 3, 5, 0)[axis]
        node[field] = (x, x, z, z, y)[axis] + delta
        patch(state, NODES, struct.pack("<8h", *node))
        scene = Expected(machines, component, s, state)
        scene.install()
        args = (NODES, 1, 16, 16)
        answer = scene.covered(*args)
        scene.check("IsTrialTrapCovered", args, answer)
        tests += 1
    for row, column, height, action in itertools.product(
        (16, 0x40000010, -0x7FFFFFF0),
        (16, 0x40000010),
        (-65536, 0, 65536),
        (-1, 0, 127, 128, 255),
    ):
        state = initial_state(s)
        patch(state, NODES, struct.pack("<8h", 0, 77, 0, -200, 200, 0, -1234, 0x1234))
        scene = Expected(machines, component, s, state)
        scene.install()
        args = (NODES, 1, row, column, height, action)
        scene.tag(*args)
        scene.check("TagTrialActionSurface", args)
        tests += 1
    for switches in (3, 5):
        state = initial_state(s)
        for i, coordinate in enumerate((0x0001, 0x0100, 0x1F1F)):
            patch(state, TARGETS + i * 4, struct.pack("<2H", 0x4000, coordinate))
        scene = Expected(machines, component, s, state)
        scene.install()
        for row, column in ((0, 0), (0, 0), (31, 31), (1, 0), (31, 31), (0, 1)):
            scene.events.clear()
            for machine in machines:
                machine.events.clear()
            args = (row, column, TARGETS, 3, switches)
            answer = scene.target(*args)
            scene.check("FindTrialTrapTarget", args, answer)
            tests += 1
    return tests


def load_case(
    machines,
    component,
    s,
    *,
    flags=(0,),
    cells=(),
    model_count=12,
    node_count=0,
    change=None,
    cycles=1,
    expected_counts=None,
):
    state = initial_state(s, heap=True)
    half(state, s["MapObjectModelCount"], model_count)
    for i, flag in enumerate(flags):
        patch(
            state,
            s["TrialObjectDefinitions"] + i * 4,
            struct.pack("<HBB", flag, (i * 23 + 1) & 255, 0xEF),
        )
    for cell in cells:
        set_cell(state, s, **cell)
    for i in range(3):
        patch(
            state,
            NODES + i * 16,
            struct.pack(
                "<8h",
                (0, -100, -25500)[i],
                0,
                -3201,
                -3201,
                3201,
                3201,
                short(0xA123),
                -1,
            ),
        )
    scene = Expected(machines, component, s, state)
    if change == "metadata":
        scene.mutations[("footprint", 0)] = [
            (s["TrialObjectDefinitions"] + 2, bytes((255,))),
            (s["TrialMapLayout"] + 5, bytes((255,))),
        ]
    elif change == "coverage":
        scene.mutations[("footprint", 0)] = [(NODES, struct.pack("<h", -32768))]
    elif change == "count":
        scene.mutations[("allocate", 0)] = [
            (s["MapObjectModelCount"], struct.pack("<h", -1))
        ]
    scene.install()
    outputs = None
    for _ in range(cycles):
        scene.events.clear()
        scene.occurrences.clear()
        for machine in machines:
            machine.events.clear()
            machine.occurrences.clear()
        outputs = scene.initialize(NODES, node_count)
        scene.check("InitTrialMapObjects", (NODES, node_count))
        if expected_counts is not None:
            actual = tuple(
                scene.value(s[name])
                for name in (
                    "MapDynamicObjectCount",
                    "MapStaticObjectCount",
                    "MapObjectActionCount",
                )
            )
            if (actual, outputs[:3]) != expected_counts:
                raise ValueError(
                    f"trial counted/filled object extents differ: {actual, outputs}"
                )
        scene.events.clear()
        scene.occurrences.clear()
        for machine in machines:
            machine.events.clear()
            machine.occurrences.clear()
        for name in ("MapStaticObjects", "MapDynamicObjects", "MapObjectActions"):
            scene.memory("free", scene.value(s[name], "<I"))
        scene.check("FreeMapObjects", ())
    return outputs


def loading_checks(machines, component, s):
    cases = [dict(model_count=n) for n in (-32768, -1, 0, 1, 12)]
    for flag, rotation, height in itertools.product(
        (
            0,
            0x1000,
            0x2000,
            0x3000,
            0x9000,
            0x10,
            0x20,
            0x30,
            0x70,
            0x60,
            0x50,
            0x51,
            0x52,
            0x40,
        ),
        (0, 1, 2, 3, 255),
        (0, 33, 255),
    ):
        cases.append(
            dict(
                flags=(flag,),
                cells=[
                    dict(row=0, column=0, model=0, rotation=rotation, height=height)
                ],
            )
        )
    for kind, orientation, covered in itertools.product(
        (0x4000, 0x6000, 0x8000), range(4), (False, True)
    ):
        cases.append(
            dict(
                node_count=3 if covered else 0,
                cells=[
                    dict(
                        row=16,
                        column=16,
                        action=kind,
                        orientation=orientation,
                        height=255 if covered else 33,
                    ),
                    dict(row=16, column=17, action=0x5000, height=1),
                    dict(row=17, column=16, action=0x5000),
                ],
            )
        )
    for flag, number in itertools.product(
        (0x1000, 0x2000, 0x3000, 0x50), (123, 124, 125, 126)
    ):
        cases.append(
            dict(
                flags=(flag,),
                cells=[
                    dict(row=i // 32, column=i % 32, model=0) for i in range(number)
                ],
            )
        )
    for change in ("metadata", "count"):
        cases.append(
            dict(
                flags=(0x30,),
                cells=[dict(row=0, column=0, model=0)],
                change=change,
                cycles=2,
            )
        )
    for flag, switches, objects in itertools.product(
        (0x1000, 0x2000, 0x3000), (123, 124, 125), (2, 126)
    ):
        cells = [
            dict(row=i // 32, column=i % 32, action=0x5000) for i in range(switches)
        ]
        cells += [
            dict(row=(128 + i) // 32, column=(128 + i) % 32, model=0)
            for i in range(objects)
        ]
        cells.append(dict(row=31, column=31, action=0x4000))
        allocated = max(0, 124 - switches)
        filled = min(objects, 124)
        cases.append(
            dict(
                flags=(flag,),
                cells=cells,
                expected_counts=(
                    (allocated, objects - allocated, 125),
                    (filled, objects - filled, 125),
                ),
            )
        )
    cases.append(
        dict(
            flags=(0,),
            node_count=1,
            change="coverage",
            cells=[
                dict(row=0, column=0, model=0),
                dict(row=16, column=16, action=0x4000, height=1),
                dict(row=16, column=17, action=0x5000),
            ],
        )
    )
    rng = random.Random(0x800469F4)
    for _ in range(12):
        flags = (
            0,
            0x1000,
            0x2000,
            0x3000,
            0x9000,
            0x30,
            0x60,
            0x50,
            0x51,
            0x52,
            0x40,
            0x70,
        )
        cells = [
            dict(
                row=at // 32,
                column=at % 32,
                model=rng.choice((*range(12), 63)),
                rotation=rng.randrange(256),
                orientation=rng.randrange(4),
                height=rng.randrange(256),
                action=rng.choice((0, 0, 0x4000, 0x5000, 0x6000, 0x8000)),
            )
            for at in rng.sample(range(1024), 40)
        ]
        cases.append(dict(flags=flags, cells=cells, cycles=2))
    for index, options in enumerate(cases):
        try:
            load_case(machines, component, s, **options)
        except Exception as error:
            raise ValueError(f"trial layout case {index} failed: {options}") from error
    return len(cases), sum(options.get("cycles", 1) for options in cases)


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    s = bindings()
    s["MemoryBase"] = 0x800DB000
    sources = independent_sources(s)
    start = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    for stem, function, gp in (
        ("map_trap_target", "FindTrialTrapTarget", ()),
        ("map_trap_covered", "IsTrialTrapCovered", ()),
        ("map_object_init", "InitTrialMapObjects", GP),
    ):
        code = compile_fixture(
            ROOT / f"nonmatching/trial.exe/{stem}.c", start, gp, target="trial.exe"
        )
        sources.append((start, code, [(s[function], 0)]))
        print(f"Independent trial draft {function}: {len(code)} bytes", flush=True)
        start = (start + len(code) + 15) & ~15
    gp = int(specs["trial.exe"]["gp"], 0)
    machines = [LoadingMachine(image, s, gp) for image in (original, rebuilt)]
    machines.append(LoadingMachine(rebuilt, s, gp, sources))
    component = ThinkingMachine(original, gp=gp, sqrt_address=s["SquareRoot0"])
    helpers = helper_checks(machines, component, s)
    print(f"Trial trap/terrain helpers: {helpers} owned cases pass", flush=True)
    cases, cycles = loading_checks(machines, component, s)
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("trial object loading event totals differ")
    print(
        f"Trial placement: {cases} layouts / {cycles} load-free lifetimes pass with {len(sources)} independently linked units; calls={dict(machines[0].totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
