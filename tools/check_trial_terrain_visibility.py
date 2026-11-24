#!/usr/bin/env python3
"""Check trial terrain culling, screen samples and generated-mesh lifetimes.

Actual distance, matrix transport, screen construction and COP2 I/O execute.
RTPT results are supplied by the existing projection fixture, not a replacement
screen predicate. File/GPU transport and final submissions remain boundaries;
these owned CPU checks do not establish rendered output or ordinary play.
"""

import itertools
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_map_screen import OUTSIDE, sample_points
from check_model_vertices import projected_triangles
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
import check_trial_map_resources as resources
import check_trial_terrain_mesh as mesh

SCRATCH = mesh.SCRATCH
MODELS, HEADERS = 0x80180008, 0x80184008
LIMITS = ((284, 227), (280, 224), (274, 219), (266, 213), (256, 204), (240, 192))
CONTROL = [0x12340000 + i for i in range(32)]
NAMES = {
    **mesh.NAMES,
    "GetMapVectorLength": "distance",
    "IsTrialTerrainOnScreen": "screen",
    "ProjectThreeVerticesGte": "project",
}


def payload(name, args, read):
    if name == "distance":
        return (name, *(signed(value) for value in args[:3]))
    if name == "screen":
        return (name, *(short(value) for value in args[:3]))
    if name == "project":
        return (name, tuple(args[:3]), b"".join(read(at, 8) for at in args[:3]))
    if name == "matrix":
        return (name, *args)
    return mesh.payload(name, args, read)


class VisibilityMachine(mesh.MeshMachine):
    event_payload = staticmethod(payload)

    def __init__(self, image, s, gp, sources=()):
        resources.ResourceMachine.__init__(
            self,
            image,
            s,
            gp,
            sources,
            names=NAMES,
            supplied=mesh.SUPPLIED - {"visibility"},
        )
        self.cpu.mem_map(SCRATCH, 0x1000)
        self.control = CONTROL.copy()
        self.projected_results, self.projected_inputs = [], []
        self.screen_replies = None
        visibility = self.routes.get(
            s["UpdateTrialTerrainVisibility"], s["UpdateTrialTerrainVisibility"]
        )
        screen = self.routes.get(
            s["IsTrialTerrainOnScreen"], s["IsTrialTerrainOnScreen"]
        )
        self.projection_ranges = (
            (screen, screen + 3696),
            (s["ProjectThreeVerticesGte"], s["ProjectThreeVerticesGte"] + 36),
        )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.matrix, begin=visibility, end=visibility + 588
        )

    def matrix(self, cpu, address, size, data):
        instruction = struct.unpack("<I", get(self, address, 4))[0]
        if instruction >> 26 != 0x12:
            return
        operation, rt, rd = (
            (instruction >> 21) & 31,
            (instruction >> 16) & 31,
            (instruction >> 11) & 31,
        )
        if operation != 6:
            raise ValueError("unexpected trial visibility COP2 operation")
        value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
        self.control[rd] = value
        self.events.append(("matrix", rd, value))
        key = ("matrix", self.occurrences["matrix"])
        self.occurrences["matrix"] += 1
        self.totals["matrix"] += 1
        for at, contents in self.mutations.get(key, ()):
            put(self, at, contents)
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def boundary(self, cpu, address, size, name):
        super().boundary(cpu, address, size, name)
        if name == "screen" and self.screen_replies is not None:
            index = self.occurrences[name] - 1
            value = self.screen_replies[index % len(self.screen_replies)]
            cpu.reg_write(mips.UC_MIPS_REG_V0, value & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def checked_call(self, entry, *args):
        with projected_triangles(
            self,
            self.symbols["IsTrialTerrainOnScreen"],
            self.projected_results,
            code_ranges=self.projection_ranges,
        ) as inputs:
            result = super().checked_call(entry, *args)
        self.projected_inputs = inputs
        return result


def initial_state(s):
    state = mesh.initial_state(s)
    state.update(
        owned(
            (),
            (
                (s["CameraReferenceView"] - 8, 64),
                (MODELS - 8, 17 * 180 + 16),
                (HEADERS - 8, 17 * 64 + 16),
            ),
        )
    )
    # The lighting-table guard already covers the first screen-limit pair.
    base = next(
        at
        for at, data in state.items()
        if at <= s["TrialTerrainScreenLimits"] < at + len(data)
    )
    state[base].extend(
        b"\x96" * (s["TrialTerrainScreenLimits"] + 32 - base - len(state[base]))
    )
    # The SDK identity region already owns the end of the adjacent view matrix.
    old = s["SDKIdentityMatrix"] - 8
    start = s["MapViewRotation"] - 8
    state[start] = bytearray(b"\x96" * (old - start)) + state.pop(old)
    patch(
        state,
        s["MapViewRotation"],
        struct.pack("<9h2x3i", 4096, -12, 23, 34, 4088, -56, 67, 78, 4072, 11, -22, 33),
    )
    patch(
        state,
        s["CameraReferenceView"],
        struct.pack("<6i", 0, -8000, -24000, 0, -8000, 16000),
    )
    patch(
        state,
        s["TrialTerrainScreenLimits"],
        struct.pack("<12h", *itertools.chain.from_iterable(LIMITS)),
    )
    half(state, s["MapScreenLimitX"], -123)
    half(state, s["MapScreenLimitY"], 456)
    return state


def projection_batches(hit=None, sample=(0, 0, 123)):
    flat = [OUTSIDE] * 36
    if hit is not None:
        flat[hit] = sample
    return [flat[i : i + 3] for i in range(0, 36, 3)]


class Expected(mesh.Expected):
    event_payload = staticmethod(payload)

    def __init__(self, *args):
        super().__init__(*args)
        self.control = CONTROL.copy()
        self.projected_results, self.projected_inputs = [], []
        self.screen_replies = None
        self.responses = [projection_batches(hit) for hit in (0, None, 35, 17)]

    def install(self):
        super().install()
        self.projected_results, self.projected_inputs = [], []
        for machine in self.machines:
            machine.control = self.control.copy()
            machine.screen_replies = self.screen_replies

    def check(self, name, *args, result=None):
        for machine in self.machines:
            machine.projected_results = self.projected_results
        super().check(name, *args, result=result)
        for machine in self.machines:
            if (
                machine.control != self.control
                or machine.projected_inputs != self.projected_inputs
            ):
                raise ValueError(f"{name}: GTE control or projection inputs differ")

    def emit(self, name, *args):
        super().emit(name, *args)
        if name == "visibility":
            self.visibility()
        elif name == "matrix":
            self.control[args[0]] = args[1]

    def screen(self, *position):
        self.emit("screen", *position)
        index = self.occurrences["screen"] - 1
        if self.screen_replies is not None:
            return short(self.screen_replies[index % len(self.screen_replies)])
        limits = (
            self.value(self.s["MapScreenLimitX"]),
            self.value(self.s["MapScreenLimitY"]),
        )
        for i, point in enumerate(sample_points(position, 0)):
            patch(self.state, SCRATCH + i * 8, struct.pack("<3h", *point))
        patch(self.state, SCRATCH + 0x12C, struct.pack("<4h", *limits, 4000, 8000))
        for group, results in enumerate(self.responses[index % len(self.responses)]):
            args = tuple(SCRATCH + group * 24 + i * 8 for i in range(3))
            self.emit("project", *args)
            self.projected_inputs.append(b"".join(self.read(at, 8) for at in args))
            self.projected_results.append(results)
            patch(
                self.state,
                SCRATCH + 0x120,
                struct.pack("<6h", *(short(v) for p in results for v in p[:2])),
            )
            # The global limits are cached, but the scratch copies remain live.
            for x, y, _ in results:
                if abs(short(x)) <= self.value(SCRATCH + 0x12C) and abs(
                    short(y)
                ) <= self.value(SCRATCH + 0x12E):
                    return 1
        return 0

    def visibility(self):
        s, state = self.s, self.state
        for i in range(16):
            model = self.value(s["TrialTerrainModels"] + i * 4, "<I")
            word(state, self.value(model, "<I"), 0)
        for register in (5, 6, 7):
            self.emit("matrix", register, 0)
        for registers in ((0, 1), (2, 3, 4)):
            values = [self.value(s["MapViewRotation"] + i * 4, "<I") for i in registers]
            for register, value in zip(registers, values):
                self.emit("matrix", register, value)
        limit = signed((self.value(s["ModelDepthLimit"], "<I") << 4) + 15000)
        for i in range(16):
            model = self.value(s["TrialTerrainModels"] + i * 4, "<I")
            delta = tuple(
                signed(
                    self.value(model + 28 + axis * 4, "<I")
                    - self.value(s["CameraReferenceView"] + axis * 4, "<I")
                )
                for axis in range(3)
            )
            if any(signed(abs(value)) > limit for value in delta):
                continue
            self.emit("distance", *delta)
            scaled = any(signed(abs(value)) > 32767 for value in delta)
            square = signed(
                sum((value >> (8 if scaled else 0)) ** 2 for value in delta)
            )
            distance = signed(
                self.component.checked_call(s["SquareRoot0"], square)
                << (8 if scaled else 0)
            )
            if distance > limit:
                continue
            if distance < 25000:
                limits = (480, 384)
            elif distance > 32767:
                limits = (213, 170)
            else:
                table = s["TrialTerrainScreenLimits"] + (((distance >> 12) & 7) - 2) * 4
                limits = (self.value(table), self.value(table + 2))
            half(state, s["MapScreenLimitX"], limits[0])
            half(state, s["MapScreenLimitY"], limits[1])
            result = self.screen(*(short(value) for value in delta))
            word(state, self.value(model, "<I"), result)


def screen_checks(machines, component, s):
    cases = [
        dict(responses=[projection_batches(hit)], position=(123, -456, 789))
        for hit in [None, *range(36)]
    ]
    for limits, sample in itertools.product(
        ((0, 0), (480, 384), (-1, 32767), (32767, 32767)),
        (
            (0, 0, 0),
            (480, 384, -1),
            (-480, -384, 65535),
            (481, 0, 1),
            (0, -385, 1),
            (-32768, 32767, 0),
        ),
    ):
        cases.append(
            dict(
                limits=limits,
                responses=[projection_batches(17, sample)],
                position=(0x7FFFFFFF, -0x80000000, 32768),
            )
        )
    for change in ("globals", "scratch", "points"):
        mutations = {
            "globals": [(s["MapScreenLimitX"], struct.pack("<2h", -1, -1))],
            "scratch": [(SCRATCH + 0x12C, struct.pack("<2h", 0, 0))],
            "points": [(SCRATCH + 24, struct.pack("<4h", -32768, 123, 32767, -1))],
        }[change]
        cases.append(
            dict(
                responses=[projection_batches(5, (480, 384, 0))],
                mutations={("project", 0): mutations},
            )
        )
    rng = random.Random(0x50CAC)
    for _ in range(60):
        cases.append(
            dict(
                position=tuple(
                    rng.randrange(-0x80000000, 0x80000000) for _ in range(3)
                ),
                limits=(rng.randrange(-1, 500), rng.randrange(-1, 400)),
                responses=[
                    [
                        [
                            tuple(rng.randrange(-1024, 1024) for _ in range(3))
                            for _ in range(3)
                        ]
                        for _ in range(12)
                    ]
                ],
            )
        )
    for index, options in enumerate(cases):
        state = initial_state(s)
        oracle = Expected(machines, component, s, state)
        oracle.responses = options["responses"]
        oracle.mutations = options.get("mutations", {})
        for name, value in zip(
            ("MapScreenLimitX", "MapScreenLimitY"), options.get("limits", (480, 384))
        ):
            half(state, s[name], value)
        position = options.get("position", (0, 0, 0))
        oracle.install()
        result = oracle.screen(*position)
        try:
            oracle.check("IsTrialTerrainOnScreen", *position, result=result)
        except ValueError as error:
            raise ValueError(f"screen case {index}") from error
    return len(cases)


def culling_checks(machines, component, s):
    vectors = [(0, 0, 0)]
    for axis, value in itertools.product(
        range(3),
        (
            14999,
            15000,
            15001,
            24999,
            25000,
            25001,
            28671,
            28672,
            32767,
            32768,
            32769,
            -32768,
            -40000,
            0x7FFFFFFF,
            -0x80000000,
        ),
    ):
        vector = [0, 0, 0]
        vector[axis] = value
        vectors.append(tuple(vector))
    vectors += [(12000, 12000, 12000), (32767, 32767, 32767), (-0x80000000,) * 3]
    cases = [
        (vector, depth, False)
        for vector, depth in itertools.product(vectors, (0, 2047, 10000))
    ]
    cases += [
        ((25000, 0, 0), 2047, True),
        ((0, 0, 0), -938, False),
        ((0, 0, 0), 0x7FFFFFFF, False),
    ]
    for index, (vector, depth, live) in enumerate(cases):
        state = initial_state(s)
        oracle = Expected(machines, component, s, state)
        # Most cases run the complete predicate. These additionally test signed
        # short return extension, independently of its usual zero/one results.
        if index % 7 == 0 and not live:
            oracle.screen_replies = (0x10001, -1, 0, 32767, 0x8000)
        camera = (37, -51, 73)
        patch(state, s["CameraReferenceView"], struct.pack("<3i", *camera))
        word(state, s["ModelDepthLimit"], depth)
        # Count is deliberately unrelated: retail always visits sixteen slots.
        half(state, s["TrialTerrainChunkCount"], -1)
        for i in range(17):
            word(state, MODELS + i * 180, HEADERS + i * 64)
            word(state, HEADERS + i * 64, 0xA5000000 + i)
            patch(
                state,
                MODELS + i * 180 + 28,
                struct.pack("<3i", *(signed(a + b) for a, b in zip(camera, vector))),
            )
            if i < 16:
                word(state, s["TrialTerrainModels"] + i * 4, MODELS + i * 180)
        if live:
            oracle.mutations = {
                ("matrix", 3): [
                    (s["MapViewRotation"], struct.pack("<5I", 1, 2, 3, 4, 5))
                ],
                ("distance", 0): [
                    (s["ModelDepthLimit"], struct.pack("<i", -10000)),
                    (
                        s["CameraReferenceView"],
                        struct.pack("<3i", 100000, 200000, -300000),
                    ),
                    (s["TrialTerrainModels"], struct.pack("<I", MODELS + 16 * 180)),
                    (s["TrialTerrainScreenLimits"] + 16, struct.pack("<2h", 123, 99)),
                ],
                ("project", 0): [
                    (MODELS, struct.pack("<I", HEADERS + 16 * 64)),
                    (s["MapScreenLimitX"], struct.pack("<2h", -1, -1)),
                ],
            }
        oracle.install()
        oracle.emit("visibility")
        for name, occurrence in oracle.mutations:
            if oracle.occurrences[name] <= occurrence:
                raise ValueError(f"unreached visibility mutation: {name}, {occurrence}")
        try:
            oracle.check("UpdateTrialTerrainVisibility")
        except ValueError as error:
            raise ValueError(
                f"visibility case {index}: {vector}, {depth}, {live}"
            ) from error
    return len(cases)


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
    machines = [VisibilityMachine(image, s, gp) for image in (original, rebuilt)]
    machines.append(VisibilityMachine(rebuilt, s, gp, sources))
    component = VisibilityMachine(original, s, gp)
    print(f"Screen checks: {screen_checks(machines, component, s)}", flush=True)
    print(f"Visibility checks: {culling_checks(machines, component, s)}", flush=True)
    counts = mesh.lifecycle_checks(
        machines, component, s, oracle_type=Expected, setup=initial_state
    )
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("visibility call totals differ")
    print(
        f"Trial terrain visibility: {dict(counts)}; {len(sources)} independent units; calls={dict(machines[0].totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
