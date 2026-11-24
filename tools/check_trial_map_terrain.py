#!/usr/bin/env python3
"""Check trial object footprints and terrain-model shading from owned layouts.

The placement, footprint/query/extension/finalization and shading routines execute
from original, rebuilt and independently linked source. Explicit boundary tests
can supply model shading; integrated layouts execute it. No GPU or play claim.
"""

import itertools
import json
import random
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, word
from check_geometry import ROOT, short, signed
from check_map_models import owned
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
import check_trial_map_loading as loading

NODES = loading.NODES
TERRAIN_MODELS, TERRAIN_HEADERS = 0x80190008, 0x80192008
FACES, VERTICES = 0x80194008, 0x80196008
TESTS = (8, 6, 1, 0x880, 0, 0x110, 0x8000, 0x6000, 0x1000)
MASKS = (0x8EEF, 0x9FFF, 0x177F, 0xFEEF, 0, 0xF77F, 0xFEE8, 0xFFF9, 0xF771)
RECTANGLES = (
    0x660,
    0xEE0,
    0x6660,
    0x666,
    0x770,
    0x7770,
    0x777,
    0xEEE0,
    0xEEE,
    0xFF0,
    0x6666,
    0xFFF,
    0xFFF0,
    0xEEEE,
    0x7777,
    0xFF,
    0x3333,
    0xFF00,
    0xCCCC,
    0,
)
NAMES = {
    **loading.NAMES,
    "GetTrialObjectFootprint": "footprint_query",
    "ExtendTrialObjectFootprint": "extend",
    "ShadeTrialTerrainModel": "shade_model",
}


def payload(name, args, read):
    if name == "footprint_query":
        return (name, *args[:2], short(args[2]))
    if name == "extend":
        first, second = (arg & 0xFFFFFFFF for arg in args[:2])
        return (
            name,
            first,
            second,
            read(first, 16),
            read(second, 16) if second else b"",
        )
    if name == "shade_model":
        return (name, *args[:6])
    return loading.payload(name, args, read)


class TerrainMachine(loading.LoadingMachine):
    event_payload = staticmethod(payload)

    def __init__(self, image, symbols, gp, sources=()):
        super().__init__(image, symbols, gp, sources, names=NAMES, supplied=set())


def initial_state(s, heap=False):
    state = loading.initial_state(s, heap)
    old_at = s["TrialTrapProbeOffsets"] - 8
    old = state.pop(old_at)
    state.update(
        owned(
            (),
            (
                (s["TrialFootprintNeighborTests"] - 8, 136),
                (s["TrialTerrainModels"] - 8, 80),
                (TERRAIN_MODELS - 8, 16 * 256 + 16),
                (TERRAIN_HEADERS - 8, 16 * 64 + 16),
                (FACES - 8, 16 * 8 * 28 + 16),
                (VERTICES - 8, 16 * 32 * 8 + 16),
            ),
        )
    )
    patch(state, old_at, old)
    for name, values in (
        ("TrialFootprintNeighborTests", TESTS),
        ("TrialFootprintNeighborMasks", MASKS),
        ("TrialRectangularFootprints", RECTANGLES),
    ):
        patch(state, s[name], struct.pack("<" + "H" * len(values), *values))
    for i in range(16):
        model, header = TERRAIN_MODELS + i * 256, TERRAIN_HEADERS + i * 64
        word(state, s["TrialTerrainModels"] + i * 4, model)
        word(state, model, header)
        half(state, header + 10, 1)
        word(state, header + 12, FACES + i * 8 * 28)
        word(state, header + 28, VERTICES + i * 32 * 8)
        patch(state, FACES + i * 8 * 28 + 20, struct.pack("<4h", 0, 8, 16, -1))
        half(state, FACES + i * 8 * 28 + 2, 0x800 if i & 1 else 0)
        for j, point in enumerate(((0, 0, 0), (-7000, -1000, 7000), (7000, 0, -7000))):
            patch(state, VERTICES + i * 256 + j * 8, struct.pack("<4h", *point, 0x1234))
    return state


def node(state, at, row=16, column=16, y=0, division=-1, material=1):
    x1, z2 = (column - 16) * 200, (16 - row) * 200
    patch(
        state,
        at,
        struct.pack(
            "<8h", y, 0, x1, z2 - 200, x1 + 200, z2, short(material), short(division)
        ),
    )


def truncdiv(value, denominator):
    return -(abs(value) // denominator) if value < 0 else value // denominator


class Expected(loading.Expected):
    event_payload = staticmethod(payload)

    def __init__(self, *args):
        super().__init__(*args)
        self.supplied = set()

    def emit(self, name, *args):
        super().emit(name, *args)
        if name in self.supplied:
            return
        if name == "footprint":
            self.footprint(*args)
        elif name == "extend":
            self.extend(*args)
        elif name == "finalize":
            self.finalize(*args)
        elif name == "shade":
            self.shade(*args)
        elif name == "shade_model":
            self.shade_model(*args)

    def contains(self, at, x, z):
        return self.value(at + 4) < x < self.value(at + 8) and self.value(
            at + 6
        ) < z < self.value(at + 10)

    def footprint(self, nodes, count, row, column, model):
        definition = self.s["TrialObjectDefinitions"] + short(model) * 4
        kind = self.value(definition, "<H") & 15
        if kind in (0, 3):
            return
        cell = self.cell(row, column)
        height = -(self.value(cell + 4, "<H") >> 8) * 100
        rotation = self.value(cell + 3, "<B")
        x, z = signed((column - 16) * 200 + 100), signed((16 - row) * 200 - 100)
        ground = next(
            (
                nodes + i * 16
                for i in range(max(0, count))
                if self.contains(nodes + i * 16, x, z)
                and self.value(nodes + i * 16) == height
            ),
            None,
        )
        if ground is None:
            return
        if kind == 1:
            mask = 0x660
        elif kind == 2:
            mask = 0xFF0 if rotation in (0, 2) else 0x6666
        elif kind == 4:
            mask = {0: 0xFF, 1: 0x3333, 2: 0xFF00}.get(rotation, 0xCCCC)
        else:
            # The pinned body leaves T3 unwritten on these kinds.
            mask = self.inherited_mask
        if kind in (1, 2, 4):
            half(self.state, ground + 14, ~mask)
            half(self.state, ground + 12, self.value(ground + 12) | 0x4000)
        height -= self.value(definition + 2, "<B") * 10
        if height < -600:
            return
        for i in range(max(0, count)):
            at = nodes + i * 16
            if self.contains(at, x, z) and self.value(at) == height:
                half(self.state, at + 14, mask)
                half(self.state, at + 12, self.value(at + 12) | 0x4000)
                break

    def query(self, row, column, height):
        height = short(height)
        self.emit("footprint_query", row, column, height)
        cell = self.cell(row, column)
        base = short(-(self.value(cell + 4, "<H") >> 8) * 100)
        if base < 0 and base < height:
            return 0
        model = self.value(cell + 2, "<B")
        if model == 63:
            return -1
        kind = self.value(self.s["TrialObjectDefinitions"] + model * 4, "<H") & 15
        rotation = self.value(cell + 3, "<B")
        if kind in (1, 2):
            if base != height:
                return 0
            mask = 0x660 if kind == 1 else 0xFF0 if rotation in (0, 2) else 0x6666
        elif kind == 4:
            mask = {0: 0xFF, 1: 0x3333, 2: 0xFF00}.get(rotation, 0xCCCC)
        else:
            return -1
        return short(~mask)

    def extend(self, ground, raised):
        row = abs(self.value(ground + 10) - 3200) // 200
        column = truncdiv(self.value(ground + 4) + 3200, 200)
        footprint = (~self.value(ground + 14)) & 0xFFFF
        r0, r1, c0, c1 = row - 1, row + 1, column - 1, column + 1
        boundaries = (
            (r0 < 0, 1, 0x9FFF, 0xFF0, 0xF),
            (r1 >= 32, 2, 0xFFF9, 0xFF0, 0xF000),
            (c0 < 0, 4, 0xFEEF, 0x6666, 0x8888),
            (c1 >= 32, 8, 0xF77F, 0x6666, 0x1111),
        )
        edges = 0
        for present, bit, center_mask, stripe, stripe_mask in boundaries:
            if present and footprint in (0x660, stripe):
                keep = center_mask if footprint == 0x660 else stripe_mask
                half(self.state, ground + 14, self.value(ground + 14) & keep)
                if footprint == 0x660:
                    edges |= bit
        if footprint == 0x660 and edges in (5, 9, 6, 10):
            half(
                self.state,
                ground + 14,
                self.value(ground + 14)
                & {5: 0x8EEF, 9: 0x177F, 6: 0xFEE8, 10: 0xF771}[edges],
            )
        r0, r1 = (row if r0 < 0 else r0), (row if r1 >= 32 else r1)
        c0, c1 = (column if c0 < 0 else c0), (column if c1 >= 32 else c1)
        for r, c in itertools.product(range(r0, r1 + 1), range(c0, c1 + 1)):
            if (r, c) == (row, column):
                continue
            index = (r - row + 1) * 3 + c - column + 1
            mask = self.query(r, c, self.value(ground)) & 0xFFFF
            keep = 0xFFFF
            if footprint == 0x660:
                test = self.value(
                    self.s["TrialFootprintNeighborTests"] + index * 2, "<H"
                )
                if not mask & test:
                    keep = self.value(
                        self.s["TrialFootprintNeighborMasks"] + index * 2, "<H"
                    )
            elif footprint == 0xFF0:
                if index == 1 and mask & 15 != 15:
                    keep = 0xFFF
                if index == 7 and mask & 0xF000 != 0xF000:
                    keep = 0xFFF0
            elif footprint == 0x6666:
                if index == 3 and mask & 0x8008 != 0x8008:
                    keep = 0xEEEE
                if index == 5 and mask & 0x1001 != 0x1001:
                    keep = 0x7777
            half(self.state, ground + 14, self.value(ground + 14) & keep)
        if not raised:
            return
        mask = (~self.value(ground + 14)) & 0xFFFF
        half(self.state, raised + 14, mask)
        at = self.s["TrialRectangularFootprints"]
        while self.value(at):
            if self.value(at, "<H") == mask:
                cells = [(bit % 4, bit // 4) for bit in range(16) if mask & (1 << bit)]
                left, bottom = min(x for x, _ in cells), min(z for _, z in cells)
                right, top = 3 - max(x for x, _ in cells), 3 - max(z for _, z in cells)
                half(self.state, raised + 14, -1)
                for offset, delta in (
                    (4, left * 50),
                    (8, -right * 50),
                    (6, bottom * 50),
                    (10, -top * 50),
                ):
                    half(
                        self.state, raised + offset, self.value(raised + offset) + delta
                    )
                break
            at += 2

    def finalize(self, nodes, count):
        def eligible(at):
            return self.value(at + 12) & 0x4000 and self.value(at + 14) not in (-1, 0)

        i = 0
        while i < count:
            first = nodes + i * 16
            if eligible(first):
                x, z = self.value(first + 4) + 100, self.value(first + 6) + 100
                pair = next(
                    (
                        j
                        for j in range(i + 1, count)
                        if eligible(nodes + j * 16)
                        and self.contains(nodes + j * 16, x, z)
                    ),
                    None,
                )
                if pair is None:
                    self.emit("extend", first, 0)
                else:
                    second = nodes + pair * 16
                    self.emit(
                        "extend",
                        *(
                            (second, first)
                            if self.value(first) < self.value(second)
                            else (first, second)
                        ),
                    )
                    i = pair
            i += 1

    def shade(self, row, column, height, rotation):
        r, c = truncdiv(row, 8), truncdiv(column, 8)
        rz, cx = row - r * 8, column - c * 8
        z, x = signed((4 - rz) * 2000 - 1000), signed((cx - 4) * 2000 + 1000)
        dr = 1 if row < 4 or (row < 27 and rz >= 4) else -1
        dc = 1 if column < 4 or (column < 27 and cx >= 4) else -1
        for rr, cc in ((0, 0), (0, dc), (dr, 0), (dr, dc)):
            self.emit(
                "shade_model",
                r + rr,
                c + cc,
                signed(x - cc * 16000),
                height,
                signed(z + rr * 16000),
                short(rotation),
            )

    def shade_model(self, row, column, x, y, z, rotation):
        model = self.value(self.s["TrialTerrainModels"] + (row * 4 + column) * 4, "<I")
        header = self.value(model, "<I")
        face = self.value(header + 12, "<I")
        vertices = self.value(header + 28, "<I")
        i = 0
        while i < self.value(self.value(model, "<I") + 10):
            for j in range(4):
                offset = self.value(face + 20 + j * 2)
                if offset == -1:
                    continue
                vertex = vertices + (offset >> 3) * 8
                vx, vy, vz = (self.value(vertex + k * 2) for k in range(3))
                if vy > 0:
                    continue
                if rotation & 0x8000 and {
                    0: vz > z,
                    0x400: vx > x,
                    0x800: vz < z,
                    0xC00: vx < x,
                }.get(rotation & 0x7FFF, False):
                    continue
                wide = self.value(face + 2, "<H") & 0xE00 == 0x800
                distances = [
                    truncdiv(signed(abs(signed(v - origin))), scale)
                    for v, origin, scale in (
                        (vx, x, 500),
                        (vy, y, 1000 if wide else 500),
                        (vz, z, 500),
                    )
                ]
                if not wide and (distances[0] >= 3 or distances[2] >= 3):
                    continue
                distance = max(2, signed(sum(distances)))
                if distance < (8 if wide else 10):
                    patch(
                        self.state,
                        face + 12 + j * 2,
                        bytes(((1 - distance) & 255,)) * 2,
                    )
            i += 1
            face += 28


def install(machines, component, s, state, supplied=()):
    scene = Expected(machines, component, s, state)
    scene.supplied = set(supplied)
    scene.inherited_mask = 0
    for machine in machines:
        machine.supplied = scene.supplied
    scene.install()
    return scene


def checks(machines, component, s):
    counts = {
        "query": 0,
        "footprint": 0,
        "extend": 0,
        "finalize": 0,
        "shade_model": 0,
        "shade": 0,
        "lifetimes": 0,
    }
    for kind, rotation, height, query in itertools.product(
        (0, 1, 2, 3, 4, 5, 15, 63),
        (0, 1, 2, 3, 255),
        (0, 1, 6, 255),
        (-32768, -600, -100, -1, 0, 1, 32767, 65536),
    ):
        state = initial_state(s)
        half(state, s["TrialObjectDefinitions"], kind)
        loading.set_cell(
            state,
            s,
            16,
            16,
            model=63 if kind == 63 else 0,
            rotation=rotation,
            height=height,
        )
        scene = install(machines, component, s, state)
        answer = scene.query(16, 16, query)
        scene.check("GetTrialObjectFootprint", (16, 16, query), answer)
        counts["query"] += 1
    for kind, rotation, height, object_height in itertools.product(
        (0, 1, 2, 3, 4), (0, 1, 2, 3, 255), (0, 1, 6, 255), (0, 1, 10, 60, 61, 255)
    ):
        state = initial_state(s)
        half(state, s["TrialObjectDefinitions"], kind)
        patch(state, s["TrialObjectDefinitions"] + 2, bytes((object_height,)))
        loading.set_cell(state, s, 16, 16, model=0, rotation=rotation, height=height)
        node(state, NODES, y=-height * 100)
        node(state, NODES + 16, y=-height * 100 - object_height * 10)
        scene = install(machines, component, s, state)
        args = (NODES, 2, 16, 16, 0)
        scene.emit("footprint", *args)
        scene.check("ApplyTrialObjectFootprint", args)
        counts["footprint"] += 1
    for kind, inherited in itertools.product(range(5, 16), (0, 0x12345678, 0xFFFF8001)):
        state = initial_state(s)
        half(state, s["TrialObjectDefinitions"], kind)
        patch(state, s["TrialObjectDefinitions"] + 2, b"\x0a")
        loading.set_cell(state, s, 16, 16, model=0)
        node(state, NODES)
        node(state, NODES + 16, y=-100)
        scene = install(machines, component, s, state)
        scene.inherited_mask = inherited
        for machine in machines:
            machine.cpu.reg_write(mips.UC_MIPS_REG_T3, inherited)
        args = (NODES, 2, 16, 16, 0)
        scene.emit("footprint", *args)
        scene.check("ApplyTrialObjectFootprint", args)
        counts["footprint"] += 1
    for field, offset in itertools.product((0, 4, 6, 8, 10), (-1, 0, 1)):
        state = initial_state(s)
        half(state, s["TrialObjectDefinitions"], 1)
        patch(state, s["TrialObjectDefinitions"] + 2, b"\x0a")
        loading.set_cell(state, s, 16, 16, model=0)
        node(state, NODES)
        node(state, NODES + 16, y=-100)
        boundary = {0: 0, 4: 100, 6: -100, 8: 100, 10: -100}[field]
        half(state, NODES + field, boundary + offset)
        scene = install(machines, component, s, state)
        args = (NODES, 2, 16, 16, 0)
        scene.emit("footprint", *args)
        scene.check("ApplyTrialObjectFootprint", args)
        counts["footprint"] += 1
    for row, column, mask, neighbor_kind, raised in itertools.product(
        (0, 16, 31),
        (0, 16, 31),
        (0x660, 0xFF0, 0x6666, 0xFF, 0x3333, 0xFF00, 0xCCCC, 0x1234),
        (0, 1, 2, 4),
        (False, True),
    ):
        state = initial_state(s)
        half(state, s["TrialObjectDefinitions"], neighbor_kind)
        for r, c in itertools.product(
            range(max(0, row - 1), min(32, row + 2)),
            range(max(0, column - 1), min(32, column + 2)),
        ):
            loading.set_cell(state, s, r, c, model=0, rotation=(r + c) % 4)
        node(state, NODES, row, column, division=~mask, material=0x4001)
        node(state, NODES + 16, row, column, y=-100, division=mask, material=0x4001)
        scene = install(machines, component, s, state)
        args = (NODES, NODES + 16 if raised else 0)
        scene.emit("extend", *args)
        scene.check("ExtendTrialObjectFootprint", args)
        counts["extend"] += 1
    state = initial_state(s)
    half(state, s["TrialObjectDefinitions"], 1)
    for r, c in itertools.product(range(15, 18), repeat=2):
        loading.set_cell(state, s, r, c, model=0)
    node(state, NODES, division=~0x660, material=0x4001)
    node(state, NODES + 16, y=-100)
    scene = install(machines, component, s, state)
    scene.mutations[("footprint_query", 0)] = [
        (NODES + 14, struct.pack("<H", 0x1234)),
        (s["TrialObjectDefinitions"], struct.pack("<H", 3)),
        (s["TrialFootprintNeighborMasks"], struct.pack("<H", 0x5555)),
    ]
    scene.emit("extend", NODES, NODES + 16)
    scene.check("ExtendTrialObjectFootprint", (NODES, NODES + 16))
    counts["extend"] += 1
    for mask, second in itertools.product(
        (*RECTANGLES[:-1], 0, 0xFFFF, 0x1234), (0, NODES, NODES + 16)
    ):
        state = initial_state(s)
        node(state, NODES, division=~mask, material=0x4001)
        node(state, NODES + 16, y=-100)
        # Trimming must retain halfword wrap on the separate raised rectangle.
        for offset in (4, 6):
            half(state, NODES + 16 + offset, 32760)
        for offset in (8, 10):
            half(state, NODES + 16 + offset, -32760)
        scene = install(machines, component, s, state)
        args = (NODES, second)
        scene.emit("extend", *args)
        scene.check("ExtendTrialObjectFootprint", args)
        counts["extend"] += 1
    for order, division, material in itertools.product(
        ((-100, 0, -200), (0, -100, -200), (0, 0, 0)),
        (0, -1, 0x660, ~0x660, 0x8000),
        (1, 0x4001),
    ):
        state = initial_state(s)
        for i, height in enumerate(order):
            node(state, NODES + i * 16, y=height, division=division, material=material)
        scene = install(machines, component, s, state)
        scene.emit("finalize", NODES, 3)
        scene.check("FinalizeTrialObjectSurfaces", (NODES, 3))
        counts["finalize"] += 1
    for count in (-32768, -1, 0, 1, 2, 3, 4, 5):
        state = initial_state(s)
        for i, (row, height) in enumerate(
            ((16, 0), (17, 0), (18, 0), (16, -100), (17, -100))
        ):
            node(state, NODES + i * 16, row, 16, height, ~0x660, 0x4001)
        scene = install(machines, component, s, state)
        scene.emit("finalize", NODES, count)
        scene.check("FinalizeTrialObjectSurfaces", (NODES, count))
        counts["finalize"] += 1
    for page, rotation, origin, face_count in itertools.product(
        (0, 0x800, 0xA00, 0xFFFF),
        (0, 0x8000, 0x8400, 0x8800, 0x8C00, 0x8001),
        (
            (0, 0, 0),
            (1499, -500, -1499),
            (1500, -7000, -1500),
            (-0x80000000, 0x7FFFFFFF, -1),
        ),
        (-1, 0, 1, 2),
    ):
        state = initial_state(s)
        half(state, TERRAIN_HEADERS + 10, face_count)
        for i in range(2):
            half(state, FACES + i * 28 + 2, page)
            patch(state, FACES + i * 28 + 20, struct.pack("<4h", 0, 9, 23, -1))
        scene = install(machines, component, s, state)
        args = (0, 0, *origin, rotation)
        scene.emit("shade_model", *args)
        scene.check("ShadeTrialTerrainModel", args)
        counts["shade_model"] += 1
    for page, value, axis in itertools.product(
        (0, 0x800),
        (
            0,
            499,
            500,
            999,
            1000,
            1499,
            1500,
            3499,
            3500,
            3999,
            4000,
            4499,
            4500,
            4999,
            5000,
        ),
        range(3),
    ):
        state = initial_state(s)
        half(state, FACES + 2, page)
        patch(state, FACES + 20, struct.pack("<4h", 0, 7, 8, -1))
        coordinates = [0, 0, 0]
        coordinates[axis] = -value if axis == 1 else value
        patch(state, VERTICES, struct.pack("<4h", *coordinates, 0))
        patch(state, VERTICES + 8, struct.pack("<4h", 0, 1, 0, 0))
        scene = install(machines, component, s, state)
        args = (0, 0, 0, 0, 0, 0x10000)
        scene.emit("shade_model", *args)
        scene.check("ShadeTrialTerrainModel", args)
        counts["shade_model"] += 1
    state = initial_state(s)
    word(state, TERRAIN_MODELS, FACES + 4)
    half(state, FACES + 14, 2)
    word(state, FACES + 16, FACES)
    word(state, FACES + 32, VERTICES)
    patch(state, FACES + 20, bytes(8))
    patch(state, VERTICES, bytes(8))
    scene = install(machines, component, s, state)
    args = (0, 0, 0, 0, 0, 0)
    scene.emit("shade_model", *args)
    scene.check("ShadeTrialTerrainModel", args)
    counts["shade_model"] += 1
    for offset in (-2, 0, 7, 8):
        state = initial_state(s)
        patch(state, VERTICES - 8, bytes(8))
        patch(state, FACES + 20, struct.pack("<4h", offset, -1, -1, -1))
        scene = install(machines, component, s, state)
        args = (0, 0, 0, 0, 0, 0)
        scene.emit("shade_model", *args)
        scene.check("ShadeTrialTerrainModel", args)
        counts["shade_model"] += 1
    for row, column in itertools.product(
        (-33, -8, -1, 0, 3, 4, 7, 8, 15, 16, 26, 27, 28, 31, 32), repeat=2
    ):
        scene = install(
            machines, component, s, initial_state(s), supplied=("shade_model",)
        )
        args = (row, column, -12345, 0x18400)
        scene.emit("shade", *args)
        scene.check("ShadeTrialObjectTerrain", args)
        counts["shade"] += 1
    rng = random.Random(0x80045808)
    for case in range(12):
        state = initial_state(s, heap=True)
        for i, flag in enumerate(
            (1, 2, 4, 0x31, 0x42, 0x1000, 0x2000, 0x3000, 0x9000, 0x50, 0x51, 0x52)
        ):
            patch(
                state,
                s["TrialObjectDefinitions"] + i * 4,
                struct.pack("<HBB", flag, 10, 0xAB),
            )
        selected = rng.sample(range(1024), 12)
        for i, cell in enumerate(selected):
            row, column = divmod(cell, 32)
            loading.set_cell(
                state,
                s,
                row,
                column,
                model=i,
                rotation=i % 4,
                orientation=i % 4,
                action=0x4000 if i == 0 else 0x5000 if i == 1 else 0,
            )
            node(state, NODES + i * 32, row, column)
            node(state, NODES + i * 32 + 16, row, column, y=-100)
        scene = install(machines, component, s, state)
        for _ in range(3):
            scene.events.clear()
            for machine in machines:
                machine.events.clear()
            scene.initialize(NODES, 24)
            scene.check("InitTrialMapObjects", (NODES, 24))
            scene.events.clear()
            for machine in machines:
                machine.events.clear()
            for name in ("MapStaticObjects", "MapDynamicObjects", "MapObjectActions"):
                scene.memory("free", scene.value(s[name], "<I"))
            scene.check("FreeMapObjects", ())
            counts["lifetimes"] += 1
    return counts


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    s = bindings()
    s["MemoryBase"] = 0x800DB000
    sources = independent_sources(s)
    start = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    for stem, name, gp in (
        ("map_trap_target", "FindTrialTrapTarget", ()),
        ("map_trap_covered", "IsTrialTrapCovered", ()),
        ("map_object_init", "InitTrialMapObjects", loading.GP),
        ("map_footprint_query", "GetTrialObjectFootprint", ()),
        ("map_footprint_extend", "ExtendTrialObjectFootprint", ()),
        ("map_terrain_shade", "ShadeTrialTerrainModel", ()),
    ):
        code = compile_fixture(
            ROOT / f"nonmatching/trial.exe/{stem}.c", start, gp, target="trial.exe"
        )
        sources.append((start, code, [(s[name], 0)]))
        print(f"Independent trial source {name}: {len(code)} bytes", flush=True)
        start = (start + len(code) + 15) & ~15
    gp = int(specs["trial.exe"]["gp"], 0)
    machines = [TerrainMachine(image, s, gp) for image in (original, rebuilt)]
    machines.append(TerrainMachine(rebuilt, s, gp, sources))
    component = ThinkingMachine(original, gp=gp, sqrt_address=s["SquareRoot0"])
    print(f"Trial terrain cases: {checks(machines, component, s)}", flush=True)
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("trial terrain call totals differ")
    print(
        f"Trial terrain: {len(sources)} independent units; calls={dict(machines[0].totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
