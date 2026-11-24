#!/usr/bin/env python3
"""Check real trial chunk construction, sharing, face remapping and lifetimes.

Synthetic model archives feed the actual resource/lighting/geometry/heap pipeline.
The chunk builder has a scalar oracle, using previously verified heap/model/TIM
components for leaf results. File/GPU transport, visibility and final submissions
remain supplied. This establishes owned CPU mesh construction, not ordinary play.
"""

from collections import Counter
import itertools
import json
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
import check_trial_map_resources as resources
import check_trial_terrain_faces as faces
import check_trial_terrain_lighting as lighting

SCRATCH = 0x1F800000
LOCAL = 0x801FD008
NAMES = {**faces.NAMES, "vrealloc": "resize", "vmemoryGC": "compact"}
SUPPLIED = faces.SUPPLIED - {"chunk"}


def local(pointer):
    return 0x801FD000 <= pointer < 0x801FF000


def payload(name, args, read):
    if name == "prepare" and local(args[0]):
        count = short(args[3])
        return (
            name,
            "local",
            *(short(a) for a in args[1:4]),
            read(args[0], max(0, count) * 28),
        )
    if name == "face" and local(args[1]):
        return (name, args[0], "local", read(args[1], 28), args[2])
    if name == "resize":
        return (name, args[0], args[1] & 0xFFFFFFFF)
    return faces.payload(name, args, read)


class MeshMachine(faces.FaceMachine):
    event_payload = staticmethod(payload)

    def __init__(self, image, s, gp, sources=()):
        resources.ResourceMachine.__init__(
            self, image, s, gp, sources, names=NAMES, supplied=SUPPLIED
        )
        self.cpu.mem_map(SCRATCH, 0x1000)

    def boundary(self, cpu, address, size, name):
        resources.ResourceMachine.boundary(self, cpu, address, size, name)
        if name == "draw":
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0xFFFFFFFF)

    def call(self, address, *args, instruction_limit=80000000):
        return super().call(address, *args, instruction_limit=instruction_limit)


def initial_state(s):
    state = faces.initial_state(s, heap=True)
    base = s["TrialTerrainWorkspace"] - 8
    state[base].extend(b"\xa5" * 16)
    base = s["TrialMapPackFormat"] - 8
    state[base].extend(
        b"\x96" * (s["TrialTerrainChunkBounds"] + 24 - base - len(state[base]))
    )
    patch(
        state,
        s["TrialTerrainChunkBounds"],
        struct.pack("<4i", -8000, 8000, -8000, 8000),
    )
    patch(state, s["TrialTerrainCornerX"], struct.pack("<4h", -1000, 1000, 1000, -1000))
    patch(state, s["TrialTerrainCornerZ"], struct.pack("<4h", 1000, 1000, -1000, -1000))
    patch(
        state,
        s["TrialTerrainHeaderTemplate"],
        struct.pack("<I4hI4hII", 0, 0, 1, 0, 0, 0, 13, -27, 51, -1, 0, 0),
    )
    state[SCRATCH] = bytearray(b"\x6b" * 1024)
    state[LOCAL - 8] = bytearray(b"\x39" * (44 * 28 + 16))
    return state


class Expected(faces.Expected):
    event_payload = staticmethod(payload)

    def check(self, name, *args, result=None):
        # This is an oracle-local face array. Its address is not source evidence;
        # input bytes are observed at prepare/shade calls and output in the mesh.
        working = self.state.pop(LOCAL - 8)
        try:
            for machine in self.machines:
                actual = machine.checked_call(self.s[name], *args) & 0xFFFFFFFF
                if result is not None and actual != result:
                    raise ValueError(
                        f"{name}: returned {actual:#x}, expected {result:#x}"
                    )
                if machine.events != self.events:
                    difference = next(
                        (i, a, b)
                        for i, (a, b) in enumerate(
                            itertools.zip_longest(machine.events, self.events)
                        )
                        if a != b
                    )
                    raise ValueError(f"{name}: event differs {difference}")
            verify(self.machines, self.state)
        finally:
            self.state[LOCAL - 8] = working

    def leaf(self, name, *args):
        if name not in ("vrealloc", "vmemoryGC"):
            return super().leaf(name, *args)
        machine = self.component
        machine.events.clear()
        machine.occurrences = self.occurrences.copy()
        machine.mutations = self.mutations
        for at, data in self.state.items():
            put(machine, at, bytes(data))
        result = machine.checked_call(self.s[name], *args) & 0xFFFFFFFF
        for at, data in self.state.items():
            data[:] = get(machine, at, len(data))
        self.events.extend(machine.events)
        self.occurrences = machine.occurrences.copy()
        return result

    def chunk(self, column, row):
        self.emit("chunk", column, row)
        column, row = short(column), short(row)
        s, state = self.s, self.state
        bounds = struct.unpack("<4i", self.read(s["TrialTerrainChunkBounds"], 16))
        tiles = []
        capacity, face_capacity = 0, 0

        def cell(x, z):
            return s["TrialMapLayout"] + ((row + z) * 32 + column + x) * 12

        def header(x, z):
            model = self.value(
                s["TrialTerrainSourceModels"] + self.value(cell(x, z), "<B") * 4, "<I"
            )
            return self.value(model, "<I")

        def vertex_count(x, z):
            return self.value(header(x, z) + 24, "<i")

        for z in range(8):
            for x in range(8):
                model = header(x, z)
                capacity = short(capacity + self.value(model + 8))
                face_capacity = short(face_capacity + self.value(model + 10))
                size = signed(self.value(model + 8) * 12)
                work = self.leaf("valloc", size)
                tiles.append(work)
                self.clear(work, size)
                i = 0
                while i < vertex_count(x, z):
                    source = self.value(header(x, z) + 28, "<I") + i * 8
                    patch(state, SCRATCH, self.read(source, 8))
                    xs = struct.unpack("<4h", self.read(s["TrialTerrainCornerX"], 8))
                    zs = struct.unpack("<4h", self.read(s["TrialTerrainCornerZ"], 8))
                    px, _, pz, _ = struct.unpack("<4h", self.read(SCRATCH, 8))
                    corner = (0 if pz > 0 else 3) if px < 0 else (1 if pz > 0 else 2)
                    half(
                        state,
                        SCRATCH,
                        xs[(corner + self.value(cell(x, z) + 1, "<B")) & 3],
                    )
                    half(
                        state,
                        SCRATCH + 4,
                        zs[(corner + self.value(cell(x, z) + 1, "<B")) & 3],
                    )
                    half(state, SCRATCH, self.value(SCRATCH) - 7000 + x * 2000)
                    half(state, SCRATCH + 4, self.value(SCRATCH + 4) + 7000 - z * 2000)
                    patch(state, work + i * 12, self.read(SCRATCH, 8))
                    i += 1
        remainder = capacity - divide(capacity, 3) * 3
        if remainder:
            capacity = short(capacity + 3 - remainder)
        size = 32 + capacity * 8 + face_capacity * 28
        output = self.leaf("valloc", size)
        self.clear(output, size)

        for z in range(8):
            for x in range(8):
                i = 0
                while i < vertex_count(x, z):
                    vertex = tiles[z * 8 + x] + i * 12
                    found = False
                    for nx, nz in ((x - 1, z), (x, z - 1)):
                        if nx < 0 or nz < 0:
                            continue
                        j = 0
                        while j < vertex_count(nx, nz):
                            other = tiles[nz * 8 + nx] + j * 12
                            if self.read(vertex, 6) == self.read(other, 6):
                                shared = self.value(other + 8, "<I")
                                word(state, vertex + 8, shared or other)
                                if not shared:
                                    half(state, other + 6, 2)
                                found = True
                                break
                            j += 1
                    if not found:
                        vx, vy, vz = struct.unpack("<3h", self.read(vertex, 6))
                        heights = self.value(cell(x, z) + 4, "<H")
                        action = self.value(cell(x, z) + 6)
                        low, high = heights & 255, heights >> 8
                        intermediate = (
                            (vy == 1000 and low != 1)
                            or (vy == 3000 and low != 3)
                            or (vy == -1000 and high != 1)
                            or (vy == -3000 and high != 3)
                        )
                        boundary = (
                            (x == 0 and vx == bounds[0])
                            or (x == 7 and vx == bounds[1])
                            or (z == 0 and vz == bounds[3])
                            or (z == 7 and vz == bounds[2])
                        )
                        slope = (
                            action == 2
                            and (
                                (high == 2 and vy == -1000)
                                or (high == 4 and vy == -3000)
                            )
                        ) or (action == 4 and high == 3 and vy == -1000)
                        half(
                            state,
                            vertex + 6,
                            1 if intermediate and not boundary and not slope else 2,
                        )
                    i += 1

        count, vertex_output = 0, output + 32
        for z in range(8):
            for x in range(8):
                i = 0
                while i < vertex_count(x, z):
                    vertex = tiles[z * 8 + x] + i * 12
                    if self.value(vertex + 6) == 2:
                        half(state, vertex + 6, count)
                        count = short(count + 1)
                        patch(state, SCRATCH, self.read(vertex, 8))
                        patch(state, vertex_output, self.read(SCRATCH, 8))
                        vertex_output += 8
                    i += 1
        half(state, s["TrialTerrainMergeFaces"], 1)
        remainder = count - divide(count, 3) * 3
        if remainder:
            count = short(count + 3 - remainder)
        face_count, face_output = 0, output + 32 + count * 8
        for z in range(8):
            for x in range(8):
                i = 0
                while i < self.value(header(x, z) + 10):
                    source = self.value(header(x, z) + 12, "<I") + i * 28
                    patch(state, LOCAL + i * 28, self.read(source, 28))
                    i += 1
                self.prepare(
                    LOCAL, column + x, row + z, self.value(header(x, z) + 10), 0
                )
                i = 0
                while i < self.value(header(x, z) + 10):
                    patch(state, SCRATCH + 8, self.read(LOCAL + i * 28, 28))
                    indices = struct.unpack("<4h", self.read(SCRATCH + 28, 8))
                    if any(indices):
                        for j in range(3 if indices[3] == -1 else 4):
                            vertex = (
                                tiles[z * 8 + x]
                                + (self.value(SCRATCH + 28 + j * 2) >> 3) * 12
                            )
                            shared = self.value(vertex + 8, "<I")
                            half(
                                state,
                                SCRATCH + 28 + j * 2,
                                self.value((shared or vertex) + 6) << 3,
                            )
                        patch(state, face_output, self.read(SCRATCH + 8, 28))
                        face_output += 28
                        face_count = short(face_count + 1)
                    i += 1
        for tile in tiles:
            self.leaf("vfree", tile)
        output = self.leaf("vrealloc", output, 32 + count * 8 + face_count * 28)
        output = self.leaf("vmemoryGC", output)
        patch(state, output, self.read(s["TrialTerrainHeaderTemplate"], 32))
        half(state, output + 8, count)
        half(state, output + 10, face_count)
        word(state, output + 12, 32 + count * 8)
        word(state, output + 24, count)
        word(state, output + 28, 32)
        return self.leaf("CreateModelInstance", output)

    def build_mesh(self):
        s, state = self.s, self.state
        for row in range(32):
            for column in range(32):
                self.emit("cell", column, row, 1)
        half(state, s["TrialTerrainChunkCount"], 0)
        for row in range(4):
            for column in range(4):
                model = self.chunk(column * 8, row * 8)
                word(state, s["TrialTerrainModels"] + (row * 4 + column) * 4, model)
                for offset, delta in (
                    (28, (column * 8 - 12) * 2000),
                    (36, (12 - row * 8) * 2000),
                ):
                    word(
                        state, model + offset, self.value(model + offset, "<I") + delta
                    )
                self.emit("update", model + 4)
                patch(state, model + 8, resources.IDENTITY_MATRIX[:18])
                word(state, model + 4, 0)
                half(
                    state,
                    s["TrialTerrainChunkCount"],
                    self.value(s["TrialTerrainChunkCount"]) + 1,
                )


def model_data(vertices, pages, gap=0):
    data = bytearray(
        struct.pack(
            "<I4hI4hII",
            0x12345678,
            0,
            1,
            len(vertices),
            len(pages),
            32 + gap + len(vertices) * 8,
            0,
            0,
            0,
            -1,
            len(vertices),
            32 + gap,
        )
    )
    data += b"\x96" * gap
    for vertex in vertices:
        data += struct.pack("<4h", *vertex)
    for i, (page, indices) in enumerate(pages):
        face = bytearray((j * 19 + i) & 255 for j in range(28))
        struct.pack_into("<H", face, 2, page)
        struct.pack_into("<4h", face, 20, *indices)
        data += face
    return bytes(data)


def tiles(pad=0, height=0):
    corners = ((-1000, 1000), (1000, 1000), (1000, -1000), (-1000, -1000))
    ring = [(x, height, z, pad) for x, z in corners]
    raised = ring + [(x, height - 2000, z, pad) for x, z in corners]
    return [
        model_data(ring, [(0x0800, (0, 8, 24, 16))]),
        model_data(
            raised,
            [
                (0x1800, (32, 40, 56, 48)),
                (0x1000, (32, 40, 0, 8)),
                (0x1400, (56, 48, 24, 16)),
            ],
        ),
        model_data(raised, [(0x1800, (32, 40, 24, -1)), (0x9800, (0, 8, 24, -1))]),
        model_data([], []),
    ]


def install_models(oracle, models):
    for i, data in enumerate(models):
        header = oracle.leaf("valloc", len(data))
        patch(oracle.state, header, data)
        model = oracle.leaf("CreateModelInstance", header)
        word(oracle.state, oracle.s["TrialTerrainSourceModels"] + i * 4, model)
    half(oracle.state, oracle.s["TrialTerrainModelCount"], len(models))


def layout(state, s, seed, uniform=None):
    for z in range(32):
        for x in range(32):
            at = s["TrialMapLayout"] + (z * 32 + x) * 12
            kind = uniform if uniform is not None else (x + z * 3 + seed) % 4
            patch(
                state,
                at,
                struct.pack(
                    "<4B Hh4B",
                    kind,
                    (x + z + seed) & 3,
                    63,
                    0,
                    (0x0000, 0x0100, 0x0201, 0x0000)[kind],
                    (1, 1, 2, 0)[kind],
                    0,
                    0,
                    0,
                    255,
                ),
            )


def helper_checks(machines, component, s):
    counts = Counter()
    for seed, (pad, height, origin, uniform) in enumerate(
        (
            (0, 0, (0, 0), 0),
            (0, 0, (8, 8), None),
            (2, 0, (24, 24), None),
            (0, -1000, (0x10008, 0x10008), None),
            (73, 3000, (-1, 8), None),
            (0, 0, (8, 8), 3),
        )
    ):
        state = initial_state(s)
        oracle = Expected(machines, component, s, state)
        install_models(oracle, tiles(pad, height))
        layout(state, s, seed, uniform)
        oracle.install()
        result = oracle.chunk(*origin)
        oracle.check("BuildTrialTerrainChunk", *origin, result=result)
        # Carry the actual returned model/header through generated-chunk cleanup.
        word(state, s["TrialTerrainModels"], result)
        half(state, s["TrialTerrainChunkCount"], 1)
        oracle.install()
        oracle.chunks()
        oracle.check("FreeTrialTerrainModels")
        counts["chunks"] += 1
    return counts


def edge_checks(machines, component, s):
    counts = Counter()
    vertices = [
        (-1000, -1000, 1000, 0),
        (1000, -1000, 1000, 0),
        (1000, -1000, -1000, 0),
        (-1000, -1000, -1000, 0),
    ]
    page = (0x1800, (0, 8, 24, 16))
    for case in (
        "negative_faces",
        "negative_part_vertices",
        "maximum_faces",
        "unaligned",
        "custom_corners",
        "live",
    ):
        state = initial_state(s)
        oracle = Expected(machines, component, s, state)
        data = bytearray(
            model_data(
                vertices,
                [page] * (44 if case == "maximum_faces" else 1),
                gap=2 if case == "unaligned" else 0,
            )
        )
        if case == "negative_faces":
            # Distinct total and part counts keep this signed-count case within
            # owned capacity even though retail sums a negative face count.
            struct.pack_into("<2h", data, 8, 40, -1)
        elif case == "negative_part_vertices":
            struct.pack_into("<h", data, 10, 0)
            struct.pack_into("<I", data, 24, 0xFFFFFFFF)
        elif case == "custom_corners":
            for i in range(4):
                struct.pack_into("<h", data, 32 + i * 8, 0)
                struct.pack_into("<h", data, 36 + i * 8, 0)
            patch(
                state, s["TrialTerrainCornerX"], struct.pack("<4h", -32768, 32767, 0, 1)
            )
            patch(
                state, s["TrialTerrainCornerZ"], struct.pack("<4h", 0, 1, -32768, 32767)
            )
        install_models(oracle, [bytes(data)])
        layout(state, s, 0, 0)
        if case == "live":
            cell = s["TrialMapLayout"] + (8 * 32 + 8) * 12
            oracle.mutations = {
                ("allocate", 0): [
                    (
                        s["TrialTerrainCornerX"],
                        struct.pack("<4h", -900, 1100, 1100, -900),
                    )
                ],
                ("allocate", 64): [
                    (
                        s["TrialTerrainChunkBounds"],
                        struct.pack("<4i", -7900, 8100, -8000, 8000),
                    )
                ],
                ("prepare", 0): [
                    (cell + 6, struct.pack("<h", 2)),
                    (s["TrialTerrainMergeFaces"], b"\0\0"),
                ],
                ("compact", 0): [
                    (
                        s["TrialTerrainHeaderTemplate"] + 16,
                        struct.pack("<3h", -123, 456, -789),
                    )
                ],
            }
        oracle.install()
        result = oracle.chunk(8, 8)
        try:
            oracle.check("BuildTrialTerrainChunk", 8, 8, result=result)
        except ValueError as error:
            raise ValueError(f"mesh edge case {case}") from error
        word(state, s["TrialTerrainModels"], result)
        half(state, s["TrialTerrainChunkCount"], 1)
        oracle.mutations = {}
        oracle.install()
        oracle.chunks()
        oracle.check("FreeTrialTerrainModels")
        counts[case] += 1
    return counts


def lifecycle_checks(
    machines, component, s, *, oracle_type=Expected, setup=initial_state
):
    counts = Counter()
    for seed in (0, 3):
        state = setup(s)
        oracle = oracle_type(machines, component, s, state)
        word(state, lighting.SEED, seed)
        for i in range(4):
            patch(
                state,
                s["TrialTerrainGroups"] + i * 20,
                struct.pack("<10h", -i, 1, i, 0, 0, 0, 0, 0, 0, 0),
            )
            patch(
                state,
                s["TrialTerrainDefinitions"] + i * 4,
                struct.pack("<2H", (1, 1, 2, 0)[i], (0, 0x0100, 0x0201, 0)[i]),
            )
        for z in range(32):
            for x in range(32):
                kind, rotation = (x + z * 3 + seed) % 4, (x + z + seed) & 3
                patch(
                    state,
                    s["TrialPackedMap"] + (z * 32 + x) * 2,
                    bytes([kind | rotation << 6, 63]),
                )
        for cycle in range(2):
            resources.resources(
                oracle,
                seed,
                terrain_count=4,
                group_count=4,
                relocated=bool(cycle),
                terrain_models=tiles(pad=2 if cycle else 0),
            )
            oracle.install()
            oracle.load(seed, cycle)
            oracle.check("LoadTrialMapTheme", seed, cycle)
            counts["loads"] += 1
            oracle.install()
            oracle.build_mesh()
            oracle.check("BuildTrialTerrainModels")
            counts["maps"] += 1
            for i in range(16):
                model = oracle.value(s["TrialTerrainModels"] + i * 4, "<I")
                header = oracle.value(model, "<I")
                word(state, header, i % 3)
            word(state, s["ModelDepthLimit"], 2047)
            oracle.install()
            oracle.draw()
            oracle.check("DrawTrialTerrain")
            counts["draws"] += 1
            oracle.install()
            oracle.free(True)
            oracle.check("FreeTrialMap")
            counts["cleanups"] += 1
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
            "trial.exe/terrain_chunk",
            "BuildTrialTerrainChunk",
            ("TrialTerrainMergeFaces",),
        ),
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
    machines = [MeshMachine(image, s, gp) for image in (original, rebuilt)]
    machines.append(MeshMachine(rebuilt, s, gp, sources))
    component = MeshMachine(original, s, gp)
    counts = Counter()
    for check in (helper_checks, edge_checks, lifecycle_checks):
        result = check(machines, component, s)
        counts.update(result)
        print(f"{check.__name__}: {dict(result)}", flush=True)
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("terrain-mesh call totals differ")
    print(
        f"Trial terrain mesh: {dict(counts)}; {len(sources)} independent units; calls={dict(machines[0].totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
