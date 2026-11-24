#!/usr/bin/env python3
"""Check trial face culling/merging and terrain build/draw orchestration.

Actual theme loading, face shading, lighting, RNG, model transforms and cleanup
execute. Chunk geometry, visibility, file/GPU transport and final object/model
submissions are supplied. New routines have scalar oracles; this is not play.
"""

from collections import Counter
import itertools
import json
import random
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch, word
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_map_models import owned
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
import check_trial_map_resources as resources
import check_trial_terrain_lighting as lighting

FACES = lighting.FACE + 4 * 28
NAMES = {
    **lighting.NAMES,
    "PrepareTrialTerrainFaces": "prepare",
    "BuildTrialTerrainChunk": "chunk",
    "UpdateModelPart": "update",
    "UpdateTrialTerrainVisibility": "visibility",
    "DrawMapObjects": "objects",
    "DrawModelInstance": "draw",
}
SUPPLIED = (resources.SUPPLIED - {"cell"}) | {"chunk", "visibility", "objects", "draw"}


def payload(name, args, read):
    if name == "prepare":
        return (name, args[0], *(short(value) for value in args[1:4]))
    if name == "chunk":
        return (name, *(short(value) for value in args[:2]))
    if name == "visibility":
        return (name,)
    if name == "objects":
        return (name, signed(args[0]))
    if name in ("update", "draw"):
        return (name, args[0], read(args[0], 88 if name == "update" else 180))
    return lighting.payload(name, args, read)


class FaceMachine(resources.ResourceMachine):
    event_payload = staticmethod(payload)

    def __init__(self, image, s, gp, sources=()):
        super().__init__(image, s, gp, sources, names=NAMES, supplied=SUPPLIED)
        self.chunk_models = []

    def call(self, address, *args, instruction_limit=20000000):
        for i, value in enumerate(args[4:]):
            put(self, 0x801FF010 + i * 4, struct.pack("<I", value & 0xFFFFFFFF))
        return super().call(address, *args, instruction_limit=instruction_limit)

    def boundary(self, cpu, address, size, name):
        super().boundary(cpu, address, size, name)
        if name == "chunk":
            index = self.occurrences[name] - 1
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.chunk_models[index])
        elif name == "draw":
            # This wrapper retains signatures even when drawing rejects a model.
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0xFFFFFFFF)


def initial_state(s, *, heap=False):
    state = lighting.initial_state(s, heap=heap)
    state.update(
        owned(
            (),
            (
                (lighting.FACE - 8, 136 * 28 + 16),
                (s["ModelDrawMode"] - 8, 24),
                (s["ModelDepthLimit"] - 8, 40),
            ),
        )
    )
    patch(state, s["TrialMapLayout"], bytes(32 * 32 * 12))
    half(state, s["TrialTerrainMergeFaces"], 0)
    word(state, s["GameTick"], 0)
    word(state, s["CurrentModelColors"], s["ModelColorTables"])
    return state


class Expected(lighting.Expected):
    event_payload = staticmethod(payload)

    def prepare(self, faces, column, row, count, mode):
        self.emit("prepare", faces, column, row, count)
        column, row, count, mode = map(short, (column, row, count, mode))
        s, state = self.s, self.state
        cell = s["TrialMapLayout"] + (row * 32 + column) * 12
        samples = (
            self.value(s["TrialTerrainWorkspace"], "<I") + (row * 33 + column) * 12
        )

        def field(offset, fmt="<H", at=cell):
            return self.value(at + offset, fmt)

        slope = 1 if field(6) & 2 else (field(6) >> 1) & 2
        limits = {}
        # Retail visits north, south, west, east before any face writes.
        for direction, delta, edge in (
            (0, -32, row == 0),
            (2, 32, row == 31),
            (3, -1, column == 0),
            (1, 1, column == 31),
        ):
            if edge:
                continue
            neighbor = cell + delta * 12
            own_drop = -slope if slope and field(1, "<B") != direction else 0
            flags = field(6, at=neighbor)
            other_drop = 0
            if field(1, "<B", neighbor) != (direction ^ 2):
                other_drop = -1 if flags & 2 else -2 if flags & 4 else 0
            high, other_high = field(4) >> 8, field(4, at=neighbor) >> 8
            rotation, other_rotation = field(1, "<B"), field(1, "<B", neighbor)
            parity = 1 if direction in (0, 2) else 0
            if (
                own_drop
                and other_drop
                and high == other_high
                and rotation & 1 == parity
                and other_rotation & 1 == parity
                and field(6) == flags
                and rotation == other_rotation
            ):
                own_drop = other_drop = 0
            own = (high + own_drop, field(4) & 255)
            other = (other_high + other_drop, field(4, at=neighbor) & 255)
            if (own[0] and other[0]) or (own[1] and other[1]):
                limits[direction] = tuple(min(a, b) for a, b in zip(own, other))

        draw_mode = 6 if mode and not field(6) & 0x4F8 else 0 if field(6) & 8 else 3
        half(state, s["ModelDrawMode"], draw_mode)
        for i in range(max(count, 0)):
            self.face(cell, faces + i * 28, samples)

        def byte(at, value):
            patch(state, at, bytes([value & 255]))

        def clear(at):
            for vertex in (3, 2, 1, 0):
                half(state, at + 20 + vertex * 2, 0)

        def copy_bottom(destination, source):
            for offset, size in ((16, 1), (18, 1), (24, 2), (26, 2)):
                patch(state, destination + offset, self.read(source + offset, size))

        for i in range(max(count, 0)):
            face = faces + i * 28
            page = self.value(face + 2, "<H")
            bank, kind, level = page >> 15, (page >> 9) & 7, (page >> 12) & 7
            if (
                level == 0
                and kind == 4
                and field(6) in (8, 128)
                and self.value(s["GameTick"], "<I") & 32
            ):
                for vertex, delta in enumerate((63, -63, 63, -63)):
                    at = face + 4 + vertex * 2
                    byte(at, self.value(at, "<B") + delta)
            if not mode:
                half(state, face + 2, self.value(face + 2, "<H") & 0xFF9F)
            elif not bank and (
                (not field(6) & 1 and level == 0) or (mode == 2 and level)
            ):
                clear(face)
            if kind >= 4:
                continue
            direction = (kind + field(1, "<B")) & 3
            covered = direction in limits and limits[direction][bank] >= level
            edge = (
                (column == 0 and direction == 3)
                or (column == 31 and direction == 1)
                or (row == 0 and direction == 0)
                or (row == 31 and direction == 2)
            )
            if covered or bank and edge:
                clear(face)
                continue
            if not self.value(s["TrialTerrainMergeFaces"]):
                continue
            kind = (self.value(face + 2, "<H") >> 9) & 7
            if bank:
                if level & 1 and field(4) & 255 != level and field(6) != 64:
                    other = face + 4 * 28
                    copy_bottom(face, other)
                    for offset in (11, 9):
                        byte(face + offset, self.value(face + offset, "<B") + 32)
                    clear(other)
            elif level in (1, 3) and field(4) >> 8 != level:
                if field(6) == 4 and (field(4) >> 8 != 4 or level != 1):
                    continue
                if field(6) == 2 and level == (field(4) >> 8) - 1:
                    if kind == 2:
                        continue
                    other = face - (4 if kind == 3 else 3) * 28
                    if kind == 0:
                        copy_bottom(other, face)
                        for offset in (9, 11):
                            byte(other + offset, self.value(face + offset, "<B"))
                        clear(face)
                    elif kind in (1, 3):
                        vertex = int(kind == 1)
                        byte(face + 12 + vertex * 2, self.value(other + 12, "<B"))
                        at = face + 5 + vertex * 2
                        byte(at, self.value(at, "<B") - 32)
                        half(state, face + 20 + vertex * 2, self.value(other + 20))
                        clear(other)
                else:
                    other = face - 4 * 28
                    copy_bottom(other, face)
                    for offset in (11, 9):
                        byte(other + offset, self.value(other + offset, "<B") + 32)
                    clear(face)

    def read(self, at, size):
        return resources.peek(self.state, at, size)

    def build(self, models):
        s, state = self.s, self.state
        for row in range(32):
            for column in range(32):
                self.emit("cell", column, row, 1)
        half(state, s["TrialTerrainChunkCount"], 0)
        for row in range(4):
            for column in range(4):
                self.emit("chunk", column * 8, row * 8)
                model = models[row * 4 + column]
                word(state, s["TrialTerrainModels"] + (row * 4 + column) * 4, model)
                for offset, change in (
                    (28, (column * 8 - 12) * 2000),
                    (36, (12 - row * 8) * 2000),
                ):
                    word(
                        state, model + offset, self.value(model + offset, "<I") + change
                    )
                self.emit("update", model + 4)
                # Fixtures give the root zero angles; UpdateModelPart runs its
                # real rotation routine and retains translation/work fields.
                patch(state, model + 8, resources.IDENTITY_MATRIX[:18])
                word(state, model + 4, 0)
                half(
                    state,
                    s["TrialTerrainChunkCount"],
                    self.value(s["TrialTerrainChunkCount"]) + 1,
                )

    def draw(self):
        s, state = self.s, self.state
        self.emit("visibility")
        self.emit("objects", signed(self.value(s["ModelDepthLimit"], "<I") << 4))
        half(state, s["ModelDrawMode"], 3)
        for i in range(16):
            model = self.value(s["TrialTerrainModels"] + i * 4, "<I")
            header = self.value(model, "<I")
            if self.value(header, "<I"):
                self.emit("draw", model)
        for i in range(248, 256):
            value = self.rng()
            value = value - divide(value, 64) * 64 + 192
            word(
                state,
                self.value(s["CurrentModelColors"], "<I") + i * 4,
                0xA0C000 | value,
            )


def faces(state, at, count, seed):
    rng = random.Random(seed)
    for i in range(-4, count + 4):
        data = bytearray(rng.randbytes(28))
        bank, kind, level = (i // 64) & 1, i & 7, (i >> 3) & 7
        struct.pack_into(
            "<H", data, 2, (bank << 15) | (level << 12) | (kind << 9) | 0x1FF
        )
        struct.pack_into("<4h", data, 20, 8, 16, 24, -1 if i & 1 else 32)
        patch(state, at + i * 28, data)


def helper_checks(machines, component, s):
    counts = Counter()
    cases = list(
        itertools.product((0, 1, 2, 4, 6, 8, 64, 128, 0x4F9), range(4), (0, 1, 2))
    )
    for index, (action, rotation, mode) in enumerate(cases):
        state = initial_state(s)
        column, row = ((17, 17), (0, 0), (31, 31), (0, 31), (31, 0))[index % 5]
        cell = s["TrialMapLayout"] + (row * 32 + column) * 12
        patch(state, cell + 1, bytes([rotation]))
        half(state, cell + 4, ((index % 6) << 8) | ((index // 6) % 6))
        half(state, cell + 6, action)
        half(state, s["TrialTerrainMergeFaces"], index % 2)
        word(state, s["GameTick"], index * 32)
        faces(state, FACES, 128, index)
        for direction, delta, edge in (
            (0, -32, row == 0),
            (2, 32, row == 31),
            (3, -1, column == 0),
            (1, 1, column == 31),
        ):
            if edge:
                continue
            neighbor = cell + delta * 12
            half(state, neighbor + 4, (index % 7) * 257)
            half(state, neighbor + 6, (0, 2, 4, action)[direction])
            patch(state, neighbor + 1, bytes([(rotation + direction) & 3]))
        oracle = Expected(machines, component, s, state)
        oracle.install()
        oracle.prepare(FACES, column, row, 128, mode)
        try:
            oracle.check("PrepareTrialTerrainFaces", FACES, column, row, 128, mode)
        except ValueError as error:
            raise ValueError(
                f"face case {index}: {action, rotation, mode, column, row}"
            ) from error
        counts["faces"] += 1
    return counts


def edge_checks(machines, component, s):
    counts = Counter()
    cell = s["TrialMapLayout"] + (17 * 32 + 17) * 12
    for index, (bank, kind, level, setup) in enumerate(
        itertools.product(
            range(2),
            range(4),
            range(8),
            (
                (0, 0x0202),
                (1, 0x0404),
                (2, 0x0203),
                (2, 0x0404),
                (4, 0x0404),
                (4, 0x0303),
                (64, 0x0404),
                (8, 0x0101),
            ),
        )
    ):
        state = initial_state(s)
        action, height = setup
        faces(state, FACES, 1, index)
        half(state, FACES + 2, (bank << 15) | (level << 12) | (kind << 9) | 0x1FF)
        half(state, cell + 4, height)
        half(state, cell + 6, action)
        half(state, s["TrialTerrainMergeFaces"], 1)
        oracle = Expected(machines, component, s, state)
        oracle.install()
        oracle.prepare(FACES, 17, 17, 1, 0)
        oracle.check("PrepareTrialTerrainFaces", FACES, 17, 17, 1, 0)
        counts["merge"] += 1
    for action, rotation, height in itertools.product(
        (2, 4, 6), range(4), (0, 1, 2, 4)
    ):
        state = initial_state(s)
        faces(state, FACES, 128, height)
        for delta in (0, -32, 32, -1, 1):
            at = cell + delta * 12
            half(state, at + 4, height * 257)
            half(state, at + 6, action)
            patch(state, at + 1, bytes([rotation]))
        oracle = Expected(machines, component, s, state)
        oracle.install()
        oracle.prepare(FACES, 17, 17, 128, 0)
        oracle.check("PrepareTrialTerrainFaces", FACES, 17, 17, 128, 0)
        counts["slope_neighbors"] += 1
    for count, mode in itertools.product((-32768, -1, 0, 1, 0x10001), (-1, 0, 0x10002)):
        state = initial_state(s)
        faces(state, FACES, 1, 13)
        oracle = Expected(machines, component, s, state)
        args = FACES, 0x10011, 0x10011, count, mode
        oracle.install()
        oracle.prepare(*args)
        oracle.check("PrepareTrialTerrainFaces", *args)
        counts["short_transport"] += 1
    for alias in ("samples", "cell", "before_cell", "live"):
        state = initial_state(s)
        at = cell if alias == "cell" else cell - 12 if alias == "before_cell" else FACES
        faces(state, at, 4, 3)
        half(state, at + 2, 0x3200)
        patch(state, cell + 1, b"\x01")
        half(state, cell + 4, 0x0403)
        half(state, cell + 6, 2)
        half(state, s["TrialTerrainMergeFaces"], 1)
        if alias == "samples":
            word(state, s["TrialTerrainWorkspace"], at - (17 * 33 + 17) * 12)
        oracle = Expected(machines, component, s, state)
        if alias == "live":
            oracle.mutations = {
                ("face", 0): [
                    (cell + 6, struct.pack("<h", 8)),
                    (s["GameTick"], struct.pack("<i", 32)),
                ],
                ("face", 1): [
                    (cell + 1, b"\x03"),
                    (cell - 12 + 4, struct.pack("<H", 0xFFFF)),
                ],
                ("face", 2): [
                    (s["TrialTerrainMergeFaces"], b"\0\0"),
                    (
                        s["TrialTerrainWorkspace"],
                        struct.pack("<I", lighting.CACHE + 12),
                    ),
                ],
                ("face", 3): [(s["ModelDrawMode"], struct.pack("<h", -7))],
            }
        oracle.install()
        oracle.prepare(at, 17, 17, 4, 0)
        oracle.check("PrepareTrialTerrainFaces", at, 17, 17, 4, 0)
        counts["aliases_live"] += 1
    return counts


def lifecycle_checks(machines, component, s):
    counts = Counter()
    for seed in (0, 3):
        state = initial_state(s, heap=True)
        oracle = Expected(machines, component, s, state)
        resources.map_state(state, s, seed)
        for cycle in range(2):
            resources.resources(oracle, seed, relocated=bool(cycle))
            oracle.mutations = {}
            oracle.install()
            oracle.load(seed, cycle)
            oracle.check("LoadTrialMapTheme", seed, cycle)
            counts["load"] += 1
            # Owned stand-ins are the chunk-builder boundary, not mesh evidence.
            resources.add_chunks(oracle, 16, scratch=False)
            models = [
                oracle.value(s["TrialTerrainModels"] + i * 4, "<I") for i in range(16)
            ]
            for machine in machines:
                machine.chunk_models = models
            if cycle:
                oracle.mutations = {
                    ("update", 0): [
                        (s["TrialTerrainChunkCount"], struct.pack("<h", 32767))
                    ],
                    ("chunk", 7): [
                        (s["TrialTerrainChunkCount"], struct.pack("<h", -3))
                    ],
                    ("update", 15): [
                        (s["TrialTerrainChunkCount"], struct.pack("<h", 32767))
                    ],
                }
            oracle.install()
            oracle.build(models)
            oracle.check("BuildTrialTerrainModels")
            counts["build"] += 1
            oracle.mutations = {}
            for column, row in ((0, 0), (17, 17)):
                faces(state, FACES, 128, seed + cycle)
                oracle.install()
                oracle.prepare(FACES, column, row, 128, 0)
                oracle.check("PrepareTrialTerrainFaces", FACES, column, row, 128, 0)
                counts["integrated_faces"] += 1
            for i, model in enumerate(models):
                word(state, oracle.value(model, "<I"), int((i + cycle) % 3 != 0))
            word(state, s["ModelDepthLimit"], 2047 if cycle else 0x80000100)
            half(state, s["TrialTerrainChunkCount"], -1)
            if cycle:
                oracle.mutations = {
                    ("visibility", 0): [
                        (s["ModelDepthLimit"], struct.pack("<I", 0x80000123))
                    ],
                    ("objects", 0): [(s["ModelDrawMode"], struct.pack("<h", 19))],
                    ("draw", 0): [
                        (s["TrialTerrainModels"] + 15 * 4, struct.pack("<I", models[0]))
                    ],
                    ("rng", 3): [
                        (
                            s["CurrentModelColors"],
                            struct.pack("<I", s["ModelColorTables"] + 1024),
                        )
                    ],
                    ("rng", 5): [(lighting.SEED, struct.pack("<I", 0xFFFFFFFF))],
                }
            oracle.install()
            oracle.draw()
            oracle.check("DrawTrialTerrain")
            counts["draw"] += 1
            # Restore the deliberately aliased draw slot before ownership cleanup.
            word(state, s["TrialTerrainModels"] + 15 * 4, models[15])
            half(state, s["TrialTerrainChunkCount"], 16)
            oracle.mutations = {}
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
            "trial.exe/terrain_faces",
            "PrepareTrialTerrainFaces",
            ("TrialTerrainWorkspace", "TrialTerrainMergeFaces"),
        ),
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
    machines = [FaceMachine(image, s, gp) for image in (original, rebuilt)]
    machines.append(FaceMachine(rebuilt, s, gp, sources))
    component = FaceMachine(original, s, gp)
    counts = Counter()
    for check in (helper_checks, edge_checks, lifecycle_checks):
        result = check(machines, component, s)
        counts.update(result)
        print(f"{check.__name__}: {dict(result)}", flush=True)
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("terrain-face call totals differ")
    print(
        f"Trial terrain faces: {dict(counts)}; {len(sources)} independent units; calls={dict(machines[0].totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
