#!/usr/bin/env python3
"""Check trial corner-light caches, height transport and face shade selection.

All three routines have independent scalar oracles. Actual RNG, clamping and
neighbor-height code execute, including low-RAM reads at absent edge neighbors.
Owned map loads integrate real lighting with the existing resource pipeline;
file/GPU transport remains supplied. No rendered output or play is established.
"""

from collections import Counter
import itertools
import json
import random
import struct

import unicorn

from build import compile_fixture
from check_actor_idle import next_random
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get
from check_map_models import owned
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
import check_trial_map_resources as resources
from check_water_effects import peek

CELL, FACE, CACHE, HEIGHTS = 0x80120008, 0x80121008, 0x80140008, 0x80170008
SEED = 0x800CBE38
LEVELS = (12, 10, 9, 8, 7, 6, 5, 4, 3, 2, 0)
MASKS = (0, 0, 0, -6, 0, -6, -40, -48, 0, -40, -6, -48, -6, -48, -48, -48)
BASES = (32, 64, 80, 96, 112, 128, 112, 96, 80, 64, 32)
SLOPES = (
    0,
    0,
    1,
    1,
    1,
    34,
    34,
    34,
    33,
    33,
    33,
    0,
    1,
    0,
    1,
    34,
    1,
    34,
    33,
    34,
    33,
    0,
    33,
    0,
)
CORNERS = (
    1,
    0,
    1,
    0,
    34,
    1,
    34,
    1,
    33,
    34,
    33,
    34,
    0,
    33,
    0,
    33,
    0,
    1,
    34,
    33,
    33,
    34,
    1,
    0,
    0,
    1,
    0,
    1,
    1,
    34,
    1,
    34,
    34,
    33,
    34,
    33,
    33,
    0,
    33,
    0,
    0,
    1,
    33,
    34,
    33,
    34,
    0,
    1,
)
CHANNELS = (5, 4, 3, 2, 1, 1, 0, 0, 5, 6, 7, 8, 9, 9, 10, 10)
NAMES = {
    **resources.NAMES,
    "GetTrialTerrainLightHeights": "height",
    "ShadeTrialTerrainFace": "face",
    "rand": "rng",
    "ClampInt": "clamp",
}


class DivisionTrap(Exception):
    pass


def payload(name, args, read):
    if name == "height":
        return (name, args[0], read(args[0], 12))
    if name == "face":
        return (name, *args[:3])
    if name == "clamp":
        return (name, *(signed(arg) for arg in args[:3]))
    if name == "rng":
        return (name, struct.unpack("<I", read(SEED, 4))[0])
    if name == "clear" and (args[0] == 0 or 0x801FE000 <= args[0] < 0x801FF000):
        return (name, "stack", *args[1:3])
    return resources.payload(name, args, read)


class LightingMachine(resources.ResourceMachine):
    event_payload = staticmethod(payload)

    def __init__(self, image, s, gp, sources=()):
        super().__init__(
            image, s, gp, sources, names=NAMES, supplied=resources.SUPPLIED - {"cell"}
        )
        at = self.routes.get(
            s["UpdateTrialTerrainLighting"], s["UpdateTrialTerrainLighting"]
        )
        for offset in range(0, 2236, 4):
            if get(self, at + offset, 4) in (b"\x0d\0\x07\0", b"\x0d\0\x06\0"):
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.trap, begin=at + offset, end=at + offset
                )

    def trap(self, cpu, address, size, data):
        raise DivisionTrap()

    def call(self, address, *args, instruction_limit=20000000):
        return super().call(address, *args, instruction_limit=instruction_limit)


def initial_state(s, *, heap=False):
    state = resources.initial_state(s)
    if not heap:
        state.pop(s["MemoryBase"] - 8)
    state.update(
        owned(
            (),
            (
                (0, 16),
                (CELL - 8, 64),
                (FACE - 8, 64),
                (CACHE - 8, 33 * 33 * 12 + 16),
                (SEED - 8, 20),
                (s["TrialTerrainLightHeights"] - 8, 0x100),
            ),
        )
    )
    patch(state, 0, bytes(16))
    word(state, SEED, 0)
    word(state, s["TrialTerrainWorkspace"], CACHE)
    for name, values, fmt in (
        ("TrialTerrainLightHeights", LEVELS, "h"),
        ("TrialTerrainLightMaskOffsets", MASKS, "h"),
        ("TrialTerrainLightBase", BASES, "B"),
        ("TrialTerrainSlopeShadeCorners", SLOPES, "h"),
        ("TrialTerrainShadeCorners", CORNERS, "h"),
        ("TrialTerrainShadeLevels", CHANNELS, "h"),
    ):
        patch(state, s[name], struct.pack("<" + str(len(values)) + fmt, *values))
    return state


class Expected(resources.Expected):
    event_payload = staticmethod(payload)

    def emit(self, name, *args):
        super().emit(name, *args)
        if name == "cell":
            self.lighting(*args)

    def height(self, cell, output=None):
        self.emit("height", cell)
        high = self.value(cell + 4, "<H") >> 8
        if output is not None:
            half(self.state, output, high)
        low = self.value(cell + 4, "<B")
        if output is not None:
            half(self.state, output, high + 6)
            half(self.state, output + 2, low)
            half(self.state, output + 2, 6 - low)
        return [high + 6, 6 - low]

    def rng(self):
        self.emit("rng")
        seed, value = next_random(self.value(SEED, "<I"))
        word(self.state, SEED, seed)
        return value

    def lighting(self, column, row, variation):
        s, state = self.s, self.state
        column, row, variation = short(column), short(row), short(variation)
        self.emit("clear", 0, 0, 36)
        neighbors, heights = [0] * 9, [[0, 0] for _ in range(9)]

        def cell_at(dx, dz):
            return s["TrialMapLayout"] + ((row + dz) * 32 + column + dx) * 12

        center = cell_at(0, 0)
        heights[4] = self.height(center)
        for which, dx, dz, present in (
            (3, -1, 0, column != 0),
            (0, -1, -1, column != 0 and row != 0),
            (6, -1, 1, column != 0 and row != 31),
            (5, 1, 0, column != 31),
            (2, 1, -1, column != 31 and row != 0),
            (8, 1, 1, column != 31 and row != 31),
            (1, 0, -1, row != 0),
            (7, 0, 1, row != 31),
        ):
            if present:
                neighbors[which] = cell_at(dx, dz)
                heights[which] = self.height(neighbors[which])
        neighbors[4] = center
        for corner, offsets in enumerate(
            ((0, 1, 3, 4), (1, 2, 4, 5), (3, 4, 6, 7), (4, 5, 7, 8))
        ):
            output = (
                self.value(s["TrialTerrainWorkspace"], "<I")
                + ((row + corner // 2) * 33 + column + corner % 2) * 12
            )
            for i in range(11):
                level = self.value(s["TrialTerrainLightHeights"] + i * 2)
                layer = int(i >= 6)
                above = equal = 0
                for bit, neighbor in enumerate(offsets):
                    height = heights[neighbor][layer]
                    if level <= height:
                        at = neighbors[neighbor]
                        slope = bool(self.value(at + 6, "<H") & 2)
                        rotation = self.value(at + 1, "<B")
                        lit_corner = rotation in ((1, 2), (2, 3), (0, 1), (0, 3))[bit]
                        if level < height and (
                            not slope or level < height - 1 or lit_corner
                        ):
                            above |= 1 << bit
                        if level == height and (not slope or lit_corner):
                            equal |= 1 << bit
                bias = -32 if above and equal else 0
                if above in (1, 8):
                    bias += 48
                elif above in (2, 4):
                    bias -= 32
                if variation and ((not above and equal == 15) or above == 15):
                    if self.rng() % 6 == 0:
                        value = self.rng()
                        divisor = self.value(s["TrialTerrainLightBase"] + i, "<B") >> 2
                        if not divisor:
                            raise DivisionTrap()
                        bias = short(bias - 16 - value % divisor)
                value = (
                    self.value(s["TrialTerrainLightBase"] + i, "<B")
                    + self.value(s["TrialTerrainLightMaskOffsets"] + above * 2)
                    + short(bias)
                )
                self.emit("clamp", 0, 255, value)
                patch(state, output + i, bytes([min(255, max(0, value))]))

    def face(self, cell, face, samples):
        self.emit("face", cell, face, samples)
        self.emit("clear", 0, 0, 8)
        flags = self.value(face + 2, "<H")
        layer, height, kind = flags >> 15, (flags >> 12) & 7, (flags >> 9) & 7

        def shade(vertex, corner, level):
            channel = self.value(
                self.s["TrialTerrainShadeLevels"] + (layer * 8 + level) * 2
            )
            patch(
                self.state,
                face + 12 + vertex * 2,
                peek(self.state, samples + corner * 12 + channel, 1),
            )

        def rotation():
            return self.value(cell + 1, "<B")

        if kind in (4, 5):
            slope = bool(self.value(cell + 6, "<H") & 2)
            for vertex, turn in enumerate((0, 1, 3, 2)):
                index = rotation() if not turn else (rotation() + turn) & 3
                corner = self.value(
                    self.s["TrialTerrainShadeCorners"] + (kind * 4 + index) * 2
                )
                shade(vertex, corner, height - int(slope and vertex >= 2))
        elif (
            not layer
            and self.value(cell + 6, "<H") & 2
            and kind in (1, 3)
            and self.value(cell + 4, "<H") >> 8 == height
        ):
            for vertex in range(3):
                at = (
                    self.s["TrialTerrainSlopeShadeCorners"]
                    + (int(kind != 1) * 12 + ((kind + rotation()) & 3) * 3 + vertex) * 2
                )
                shade(vertex, self.value(at), height - int(vertex > 0))
        else:
            drop = (2 if self.value(cell + 6, "<H") & 0x40 else 1) if layer else 0
            for vertex in range(4):
                index = layer * 6 + ((kind + rotation()) & 3)
                corner = self.value(
                    self.s["TrialTerrainShadeCorners"] + (index * 4 + vertex) * 2
                )
                level = (
                    height - (drop if vertex < 2 else 0)
                    if layer
                    else height - int(vertex >= 2)
                )
                shade(vertex, corner, level)


def helper_checks(machines, component, s):
    counts = Counter()
    for value, offset in itertools.product(
        (0, 1, 255, 256, 0x0506, 0xFEFF, 65535), (None, 0, 2, 4, 6)
    ):
        state = initial_state(s)
        half(state, CELL + 4, value)
        output = HEIGHTS if offset is None else CELL + offset
        oracle = Expected(machines, component, s, state)
        oracle.install()
        oracle.height(CELL, output)
        oracle.check("GetTrialTerrainLightHeights", CELL, output)
        counts["height"] += 1
    for layer, kind, height, rotation, action in itertools.product(
        range(2), range(8), range(8), range(4), (0, 2, 0x40, 0x42)
    ):
        state = initial_state(s)
        patch(state, CELL + 1, bytes([rotation]))
        half(state, CELL + 4, height << 8)
        half(state, CELL + 6, action)
        half(state, FACE + 2, (layer << 15) | (height << 12) | (kind << 9) | 0x155)
        oracle = Expected(machines, component, s, state)
        oracle.install()
        oracle.face(CELL, FACE, CACHE)
        oracle.check("ShadeTrialTerrainFace", CELL, FACE, CACHE)
        counts["face"] += 1
    for layer, kind, rotation, face in itertools.product(
        (0, 1),
        (1, 3, 4, 5),
        (0, 4, 7),
        (FACE, CACHE, CACHE + 12, s["TrialTerrainShadeLevels"] - 12),
    ):
        state = initial_state(s)
        patch(state, CELL + 1, bytes([rotation]))
        half(state, CELL + 4, 0x0300)
        half(state, CELL + 6, 2)
        # A mismatching slope height takes the general side path. The first
        # kind-4/5 rotation is unmasked; aliases retain sequential sample reads.
        half(state, face + 2, (layer << 15) | (kind << 9))
        oracle = Expected(machines, component, s, state)
        oracle.install()
        oracle.face(CELL, face, CACHE)
        oracle.check("ShadeTrialTerrainFace", CELL, face, CACHE)
        counts["face"] += 1
    return counts


def lighting_checks(machines, component, s):
    counts = Counter()
    for seed in range(40):
        state = initial_state(s)
        rng = random.Random(seed)
        for i in range(1024):
            at = s["TrialMapLayout"] + i * 12
            patch(state, at + 1, bytes([rng.randrange(4)]))
            half(state, at + 4, (rng.randrange(8) << 8) | rng.randrange(8))
            half(state, at + 6, rng.choice((0, 2, 0x42)))
        column, row = (
            (0, 0),
            (31, 31),
            (0, 31),
            (31, 0),
            (16, 0),
            (31, 16),
            (0, 16),
            (16, 31),
            (16, 16),
            (7, 24),
        )[seed % 10]
        if seed >= 20:
            # Uniform neighborhoods force complete above/equal masks and RNG paths.
            for dz, dx in itertools.product(range(-1, 2), repeat=2):
                if 0 <= row + dz < 32 and 0 <= column + dx < 32:
                    at = s["TrialMapLayout"] + ((row + dz) * 32 + column + dx) * 12
                    half(state, at + 4, (seed % 6) << 8)
                    half(state, at + 6, 0)
        patch(state, 1, bytes([seed % 4]))
        half(state, 6, 2 if seed & 1 else 0)
        word(state, SEED, seed * 7777)
        oracle = Expected(machines, component, s, state)
        if seed == 10:
            oracle.mutations[("height", 0)] = [
                (s["TrialMapLayout"] + (row * 32 + column + 1) * 12 + 4, b"\x04\x03")
            ]
        if seed == 19:
            oracle.mutations[("clamp", 0)] = [
                (s["TrialTerrainWorkspace"], struct.pack("<I", CACHE + 12))
            ]
        variation = (0, 1, 65536, -1)[seed % 4]
        oracle.install()
        args = (column + (65536 if seed & 1 else 0), row, variation)
        oracle.emit("cell", *args)
        oracle.check("UpdateTrialTerrainLighting", *args)
        counts["lighting"] += 1
    state = initial_state(s)
    patch(state, s["TrialMapLayout"], bytes(1024 * 12))
    half(state, s["TrialTerrainLightHeights"], 6)
    patch(state, s["TrialTerrainLightBase"], b"\0")
    oracle = Expected(machines, component, s, state)
    oracle.install()
    try:
        oracle.emit("cell", 16, 16, 1)
    except DivisionTrap:
        pass
    else:
        raise ValueError("malformed brightness table did not request division trap")
    for machine in machines:
        try:
            machine.checked_call(s["UpdateTrialTerrainLighting"], 16, 16, 1)
        except DivisionTrap:
            pass
        else:
            raise ValueError("lighting implementation bypassed division trap")
        if machine.events != oracle.events:
            raise ValueError("pre-trap RNG/height/clamp order differs")
    verify(machines, oracle.state)
    counts["division_traps"] += 1
    return counts


def integrated_checks(machines, component, s):
    counts = Counter()
    for seed in (0, 3):
        state = initial_state(s, heap=True)
        resources.map_state(state, s, seed)
        oracle = Expected(machines, component, s, state)
        for cycle in range(2):
            resources.resources(oracle, seed, relocated=bool(cycle))
            oracle.install()
            oracle.load(seed, cycle)
            oracle.check("LoadTrialMapTheme", seed, cycle)
            counts["loads"] += 1
            # Consume the resulting corner cache in actual model-face shading.
            for kind in range(8):
                cell = s["TrialMapLayout"] + (17 * 32 + 17) * 12
                half(state, FACE + 2, (kind << 9) | 0x3000)
                samples = (
                    oracle.value(s["TrialTerrainWorkspace"], "<I") + (17 * 33 + 17) * 12
                )
                oracle.install()
                oracle.face(cell, FACE, samples)
                oracle.check("ShadeTrialTerrainFace", cell, FACE, samples)
                counts["integrated_faces"] += 1
            oracle.install()
            oracle.free(True)
            oracle.check("FreeTrialMap")
            counts["cleanup"] += 1
    return counts


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    s = bindings()
    s.update(MemoryBase=0x800DB000, SDKIdentityMatrix=0x800CA770)
    sources = independent_sources(s)
    at = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    for path, name, gp in (
        (
            "trial.exe/terrain_lighting",
            "UpdateTrialTerrainLighting",
            ("TrialTerrainWorkspace",),
        ),
        ("trial.exe/terrain_face_shade", "ShadeTrialTerrainFace", ()),
        ("trial.exe/map_theme", "LoadTrialMapTheme", resources.THEME_GP),
        (
            "trial.exe/map_decode",
            "DecodeTrialMap",
            ("TrialLayoutObjectCount", "TrialPlacementCount"),
        ),
        ("game.exe/file_pack_load", "LoadFilePack", ("PackedFiles", "FilePackSize")),
    ):
        code = compile_fixture(
            ROOT / f"nonmatching/{path}.c", at, gp, target="trial.exe"
        )
        sources.append((at, code, [(s[name], 0)]))
        print(f"Independent {name}: {len(code)} bytes", flush=True)
        at = (at + len(code) + 15) & ~15
    gp = int(specs["trial.exe"]["gp"], 0)
    machines = [LightingMachine(image, s, gp) for image in (original, rebuilt)]
    machines.append(LightingMachine(rebuilt, s, gp, sources))
    component = resources.ResourceMachine(original, s, gp)
    counts = Counter()
    for check in (helper_checks, lighting_checks, integrated_checks):
        result = check(machines, component, s)
        print(f"{check.__name__}: {dict(result)}", flush=True)
        counts.update(result)
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("lighting call totals differ")
    print(
        f"Trial lighting: {dict(counts)}; {len(sources)} independent units; calls={dict(machines[0].totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
