#!/usr/bin/env python3
"""Carry owned theme resources, meshes, collision and actors through missions.

The real resource wrappers, decoding, lighting, mesh/collision builders, object
placement, visibility, actors and cleanup execute. Synthetic file contents use
the existing terrain/actor fixtures. Disc replies, GPU transport/projection,
mission simulation, final drawing, HUD, sound and devices remain supplied.
These are CPU lifetimes, not ordinary play.
"""

import itertools
import json
import re
import struct
from types import SimpleNamespace

from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch, word
from check_geometry import ROOT
from check_graphics import get, make_tim
from check_map_object_loading import bundle
from check_memory import chain
from check_model_vertices import projected_triangles
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_collision_build import own
from check_trial_engine import bindings
from check_trial_mission import read, store
from check_water_effects import peek
from disc import name_hash
import check_trial_actor_setup as actors
import check_trial_map_loading as loading
import check_trial_map_resources as resources
import check_trial_terrain_mesh as mesh
from check_trial_terrain_visibility import CONTROL, projection_batches


REAL_CALLS = {
    "LoadTrialMapTheme": 2,
    "DecodeTrialMap": 1,
    "FindTrialTerrainVariant": 3,
    "UpdateTrialTerrainLighting": 3,
    "GetTrialTerrainLightHeights": 2,
    "BuildTrialTerrainChunk": 2,
    "PrepareTrialTerrainFaces": 4,
    "ShadeTrialTerrainFace": 3,
    "UpdateModelPart": 1,
    "vrealloc": 2,
    "vmemoryGC": 0,
    "CountTrialTerrainNodes": 0,
    "BuildTrialTerrainNodes": 3,
    "InitTrialMapObjects": 2,
    "PublishTrialCollisionMap": 2,
    "InitTrialTerrainCell": 3,
    "FindTrialTrapTarget": 4,
    "IsTrialTrapCovered": 4,
    "ApplyTrialObjectFootprint": 4,
    "GetTrialObjectFootprint": 4,
    "ExtendTrialObjectFootprint": 4,
    "ShadeTrialTerrainModel": 4,
    "ShadeTrialObjectTerrain": 4,
    "TagTrialActionSurface": 4,
    "FinalizeTrialObjectSurfaces": 2,
    "FreeTrialTerrainModels": 0,
    "UpdateTrialTerrainVisibility": 0,
    "IsTrialTerrainOnScreen": 3,
    "GetMapVectorLength": 3,
}
REAL = set(REAL_CALLS) | {
    "InitTerrain",
    "BuildTrialTerrainModels",
    "BuildTrialCollisionMap",
    "LoadFilePack",
    "LoadTimBundle",
    "FreeTrialMap",
    "DrawTrialTerrain",
    "InitMapEffects",
    "ClearMapEffects",
}
DRAFTS = (
    ("trial.exe/map_theme", "LoadTrialMapTheme", resources.THEME_GP),
    (
        "trial.exe/map_decode",
        "DecodeTrialMap",
        ("TrialLayoutObjectCount", "TrialPlacementCount"),
    ),
    (
        "game.exe/file_pack_load",
        "LoadFilePack",
        ("PackedFiles", "FilePackSize"),
    ),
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
    ("trial.exe/terrain_nodes", "BuildTrialTerrainNodes", ()),
    ("trial.exe/map_object_init", "InitTrialMapObjects", loading.GP),
    ("trial.exe/map_trap_target", "FindTrialTrapTarget", ()),
    ("trial.exe/map_trap_covered", "IsTrialTrapCovered", ()),
    ("trial.exe/map_footprint_query", "GetTrialObjectFootprint", ()),
    ("trial.exe/map_footprint_extend", "ExtendTrialObjectFootprint", ()),
    ("trial.exe/map_terrain_shade", "ShadeTrialTerrainModel", ()),
)


class MissionResourceMachine(actors.ConstructorMachine):
    calls = {
        **actors.ConstructorMachine.calls,
        **REAL_CALLS,
        "DrawMapObjects": 1,
        "DrawModelInstance": 1,
    }
    execute = actors.ConstructorMachine.execute | REAL

    def configure(self, *args, **kwargs):
        super().configure(*args, **kwargs)
        self.files.update(self.resource_files)
        self.control, self.projected_results = CONTROL.copy(), []
        self.ready = None

    def snapshot(self):
        # Full owned memory is compared after each complete entry. Retain a small
        # per-call lifecycle snapshot while tracing thousands of mesh operations.
        s = self.symbols
        return (
            read(self, s["TrialTerrainChunkCount"], "<h"),
            read(self, s["ActorCount"], "<h"),
            read(self, s["CurrentTerrain"], "<I"),
        )

    def call(self, address, *args, instruction_limit=80000000):
        return super().call(address, *args, instruction_limit=instruction_limit)

    def checked_call(self, entry, *args):
        s = self.symbols
        ranges = tuple(
            (
                self.routes.get(s[name], s[name]),
                self.routes.get(s[name], s[name]) + extent - 4,
            )
            for name, extent in (
                ("UpdateTrialTerrainVisibility", 588),
                ("IsTrialTerrainOnScreen", 3696),
                ("ProjectThreeVerticesGte", 36),
            )
        )
        with projected_triangles(
            self,
            s["IsTrialTerrainOnScreen"],
            self.projected_results,
            code_ranges=ranges,
            controls=self.control,
        ) as inputs:
            result = super().checked_call(entry, *args)
        if len(inputs) != len(self.projected_results):
            raise ValueError("mission did not consume its exact projection replies")
        self.events.append(("GTE transport", (tuple(self.control), tuple(inputs)), ()))
        return result

    def observe(self, cpu, address, size, data):
        name = self.names[address]
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(self.calls[name])
        )
        if name == "IsTrialTerrainOnScreen":
            hit = (0, None, 35, 17)[self.indices[name] % 4]
            count = 12 if hit is None else hit // 3 + 1
            self.projected_results.extend(projection_batches(hit)[:count])
        if name == "InitCamera":
            self.ready = ready_resources(self)
            self.events.append(("Mission resource ownership", self.ready, ()))
        if name == "ResetEffectSystem":
            released_resources(self)
        super().observe(cpu, address, size, data)
        if name == "FindDiscFile":
            store(self, self.symbols["DiscFile"] + 4, cpu.reg_read(mips.UC_MIPS_REG_V0))
        elif name in ("PrepareTrialTerrainFaces", "ShadeTrialTerrainFace"):
            index = 0 if name == "PrepareTrialTerrainFaces" else 1
            if mesh.local(args[index]):
                count = max(0, args[3]) if index == 0 else 1
                values = list(args)
                values[index] = get(self, args[index], count * 28)
                self.events[-1] = (name, tuple(values), self.events[-1][2])
        elif name == "GetTrialTerrainLightHeights" and mesh.local(args[1]):
            self.events[-1] = (name, (args[0], "stack heights"), self.events[-1][2])
        elif name == "memset" and mesh.local(args[0]):
            self.events[-1] = (name, ("stack clear", *args[1:]), self.events[-1][2])
        elif name == "DrawModelInstance":
            self.events[-1] = (
                name,
                (
                    args[0],
                    read(self, read(self, args[0], "<I"), "<I"),
                    get(self, args[0] + 28, 12),
                ),
                self.events[-1][2],
            )


def initial_state(machine, theme, objective):
    s = machine.symbols
    state, kinds = actors.mission_state(machine, objective)
    # Merge intersecting map/placement guards before claiming the full real BSS.
    for at, size in (
        (s["TrialPackedMap"] - 8, 0x5600),
        (s["TrialTerrainLightHeights"] - 8, 0x120),
        (s["TrialCollisionMap"] - 8, 288),
        (s["DiscFile"] - 8, 32),
        (s["LoadedImage"] - 8, 44),
        (s["CameraReferenceView"] - 8, 64),
        (s["MapViewRotation"] - 8, 80),
    ):
        own(state, at, size)
    patch(
        state,
        s["TrialTerrainLightHeights"],
        get(machine, s["TrialTerrainLightHeights"], 0x110),
    )
    patch(state, s["TrialTerrainGroups"], bytes(36 * 20))
    patch(state, s["TrialTerrainDefinitions"], bytes(64 * 4))
    patch(state, s["TrialObjectDefinitions"], bytes(12 * 4))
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
    for row in range(32):
        for column in range(32):
            kind, rotation = (column + row * 3 + theme) % 4, (column + row) & 3
            patch(
                state,
                s["TrialPackedMap"] + (row * 32 + column) * 2,
                bytes((kind | rotation << 6, 63)),
            )
    # One action-controlled object and one decoration consume real source models.
    for row, column, kind in ((4, 5, 0), (23, 20, 1)):
        patch(state, s["TrialPackedMap"] + (row * 32 + column) * 2 + 1, bytes((kind,)))
    for name in ("TrialTerrainWorkspace", "TrialTerrainBuildScratch", "CurrentTerrain"):
        word(state, s[name], 0)
    for name in ("TrialTerrainChunkCount", "TrialTerrainMergeFaces"):
        half(state, s[name], 0)
    half(state, s["TrialMissionHeaderData"] + 0x204, theme)
    patch(state, s["TrialTerrainCornerX"], struct.pack("<4h", -1000, 1000, 1000, -1000))
    patch(state, s["TrialTerrainCornerZ"], struct.pack("<4h", 1000, 1000, -1000, -1000))
    patch(
        state,
        s["MapViewRotation"],
        struct.pack("<9h2x3i", 4096, 0, 0, 0, 4096, 0, 0, 0, 4096, 0, 0, 0),
    )
    patch(
        state,
        s["CameraReferenceView"],
        struct.pack("<6i", 0, -8000, -24000, 0, -8000, 16000),
    )
    word(state, s["CurrentModelColors"], s["ModelColorTables"])
    return state, kinds


def file_contents(state, s, theme):
    # Reuse the existing synthetic CAB/MDL/TIM builder without using a game heap
    # or sharing a relocated archive between independent executions.
    builder = SimpleNamespace(
        s=s, state={at: bytearray(v) for at, v in state.items()}, packed={}
    )
    allocation = 0x90000000

    def allocate(name, size):
        nonlocal allocation
        if name != "valloc":
            raise ValueError("resource construction requested an execution boundary")
        address = allocation
        builder.state[address] = bytearray(size)
        allocation = (address + size + 15) & ~15
        return address

    builder.leaf = allocate
    resources.resources(
        builder,
        theme,
        terrain_count=4,
        object_count=2,
        group_count=4,
        terrain_models=mesh.tiles(),
    )
    definitions = resources.STRINGS["TrialObjectDefinitionFormat"] % (
        resources.STRINGS["TrialMapStageDirectory"],
        theme + 1,
        theme + 1,
    )
    at, _ = builder.packed[definitions]
    patch(builder.state, at + 4, struct.pack("<4H", 0x1001, 10, 0, 0))
    result = {
        path: peek(builder.state, at, size)
        for path, (at, size) in builder.files.items()
    }
    result[b"o:\\cdimage\\game\\weapon\\weapon.arc"] = bytes(
        bundle((make_tim(0, list(range(16)), height=1),), 0)[0]
    )
    return result


def mission_pack(machine, theme, files):
    s = machine.symbols

    def string(name):
        return actors.string(machine, s[name])

    path = string("TrialMissionPackFormat") % (
        string("TrialMissionPackDirectory"),
        get(machine, s["TrialMissionPackPrefixes"], 1)[0],
        theme,
    )
    motion_path = string("MotionFileFormat") % (
        string("MotionDirectory"),
        get(machine, s["MotionFilePrefixes"], 1)[0],
        theme,
    )
    contents = {
        b"o:\\cdimage\\game\\weapon\\weapon.arc": files[
            b"o:\\cdimage\\game\\weapon\\weapon.arc"
        ],
        motion_path: actors.motion_file(),
    }
    if theme == 3:
        for name in (b"fixture", b"different"):
            contents[actors.DIRECTORY + name + b".mdl"] = actors.model_file()
            contents[actors.DIRECTORY + name + b".arc"] = bytes(
                bundle((make_tim(0, list(range(16)), height=1),), 0)[0]
            )
    data = bytearray(struct.pack("<I", len(contents)) + bytes(12 * len(contents)))
    for i, (name, raw) in enumerate(contents.items()):
        directory, basename = name.decode().rsplit("\\", 1)
        struct.pack_into(
            "<3I",
            data,
            4 + i * 12,
            len(data) - 4,
            name_hash(directory),
            name_hash(basename),
        )
        data += raw
        data += bytes(-len(data) % 4)
    files[path] = bytes(data)
    return path, set(contents)


def ready_resources(machine):
    s = machine.symbols

    def value(name, fmt="<I"):
        return read(machine, s[name], fmt)

    if value("TrialTerrainChunkCount", "<h") != 16 or value("ActorCount", "<h") != 4:
        raise ValueError("mission did not construct all terrain chunks and actors")
    if tuple(
        value(name, "<h")
        for name in (
            "MapStaticObjectCount",
            "MapDynamicObjectCount",
            "MapObjectActionCount",
        )
    ) != (1, 1, 2):
        raise ValueError("mission did not create its static/dynamic/action objects")
    if value("CurrentTerrain") != s["TrialCollisionMap"]:
        raise ValueError("mission did not publish the generated collision map")
    if struct.unpack("<I6h", get(machine, s["TrialCollisionMap"], 16)) != (
        0,
        -3200,
        -3200,
        4,
        4,
        1600,
        16,
    ):
        raise ValueError("published collision geometry differs")
    nodes = value("TrialTerrainBuildScratch")
    cells = [
        struct.unpack("<6hI", get(machine, s["TrialCollisionMap"] + 16 + i * 16, 16))
        for i in range(16)
    ]
    if sum(cell[2] for cell in cells) != 1025 or any(
        not nodes <= cell[6] < nodes + 1025 * 16 for cell in cells
    ):
        raise ValueError("collision publication did not retain all allocated nodes")
    chunks = tuple(
        read(machine, s["TrialTerrainModels"] + i * 4, "<I") for i in range(16)
    )
    headers = tuple(read(machine, model, "<I") for model in chunks)
    if len(set(headers)) != 16 or any(
        read(machine, header + 6, "<h") != 1 or read(machine, header + 8, "<h") <= 0
        for header in headers
    ):
        raise ValueError("terrain chunks lack distinct generated headers/vertices")
    models = tuple(
        read(machine, s[name] + i * 4, "<I")
        for name, count in (
            ("TrialTerrainSourceModels", 4),
            ("TrialMapObjectModels", 2),
        )
        for i in range(count)
    )
    released = (
        *chunks,
        *headers,
        *models,
        value("TrialTerrainWorkspace"),
        nodes,
        value("TrialTerrainModelArchive"),
        value("TrialObjectModelArchive"),
    )
    retained = tuple(
        value(name)
        for name in ("MapStaticObjects", "MapDynamicObjects", "MapObjectActions")
    )
    blocks = dict(chain(machine, s, limit=1024))
    if any(
        blocks.get(pointer - 8, 0) & 0x80000000 == 0
        for pointer in (*released, *retained)
    ):
        raise ValueError("mission resource is not a live heap allocation")
    return released, retained


def released_resources(machine):
    if machine.ready is None:
        raise ValueError("cleanup preceded mission resource construction")
    released, retained = machine.ready
    blocks = dict(chain(machine, machine.symbols, limit=1024))
    freed = {args[0] for name, args, _ in machine.events if name == "vfree"}
    if any(
        pointer not in freed or blocks.get(pointer - 8, 0) & 0x80000000
        for pointer in released
    ):
        raise ValueError("mission did not release all theme/mesh/collision allocations")
    if any(blocks.get(pointer - 8, 0) & 0x80000000 == 0 for pointer in retained):
        raise ValueError("trial unexpectedly destroyed its retained object arrays")


def sources(s):
    result = actors.sources(s, REAL)
    address = (max(at + len(code) for at, code, _ in result) + 15) & ~15
    for path, name, gp in DRAFTS:
        code = compile_fixture(
            ROOT / f"nonmatching/{path}.c", address, gp, target="trial.exe"
        )
        result.append((address, code, [(name, 0)]))
        address = (address + len(code) + 15) & ~15
    return result


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    images = verified_images("trial.exe", specs)
    modules = verified_images("trial/datamng.bin", specs)
    s = bindings()
    s.update(
        {
            name: int(at, 16)
            for name, at in re.findall(
                r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
                (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
            )
        }
    )
    s.update(MemoryBase=0x800DB000, SDKIdentityMatrix=0x800CA770)
    pack = sources(s)
    machines = [
        MissionResourceMachine(images[0], modules[0], s),
        MissionResourceMachine(images[1], modules[1], s),
        MissionResourceMachine(images[1], modules[1], s, pack),
    ]
    total_frames, cases = 0, 0
    for (theme, objective), failure in itertools.product(
        ((0, 0), (3, 1)), (False, True)
    ):
        state, kinds = initial_state(machines[0], theme, objective)
        files = file_contents(state, s, theme)
        pack_path, packed_names = mission_pack(machines[0], theme, files)
        for machine in machines:
            machine.resource_files = files
        record = actors.execute(machines, state, "LoadTrialMapTheme", theme, 0)
        state = {at: bytearray(data) for at, data in record[-1].items()}
        print(
            f"Theme {theme}: real pack, models, decoding and lighting pass", flush=True
        )

        def simulate(machine, name, index):
            if name == "ComputeActorCollisions":
                player = read(machine, s["PlayerActor"], "<I")
                if failure:
                    store(machine, player + 8, 0, "<H")
                    store(machine, player + 124, -32768, "<H")
                elif objective in (1, 2):
                    enemy = read(machine, s["Actors"] + 4, "<I")
                    store(machine, enemy + 8, 0, "<H")

        record = actors.execute(machines, state, "RunTrialMission", callback=simulate)
        if record[0] != int(failure):
            raise ValueError("resource-backed mission returned the wrong result")
        frames = sum(name == "UpdateCamera" for name, _, _ in record[1])
        if pack_path not in record[3] or packed_names.intersection(record[3]):
            raise ValueError("mission resource did not use its loaded CAB entry")
        if not any(name == "DrawModelInstance" for name, _, _ in record[1]):
            raise ValueError("real visibility produced no terrain submissions")
        if [args[0] for name, args, _ in record[1] if name == "CreateActor"] != [
            0,
            *kinds,
            0xFFFFFFFF,
        ]:
            raise ValueError("resource-backed mission actor lifecycle differs")
        total_frames += frames
        print(f"Theme {theme}: complete mission / {frames} frames pass", flush=True)
        if read(machines[0], s["TrialTerrainChunkCount"], "<h") or any(
            read(machines[0], s[name], "<I")
            for name in (
                "TrialTerrainWorkspace",
                "TrialTerrainBuildScratch",
                "LastAllocation",
            )
        ):
            raise ValueError("mission did not release terrain state/reset the arena")
        # Retail keeps the now-freed collision publication pointer until replaced.
        if read(machines[0], s["CurrentTerrain"], "<I") != s["TrialCollisionMap"]:
            raise ValueError("mission changed the retained collision-map pointer")
        state = {at: bytearray(data) for at, data in record[-1].items()}
        result = actors.execute(machines, state, "valloc", 32)
        if result[0] & 0xFFFFFFFF != s["MemoryBase"] + 8 or chain(machines[0], s) != [
            (s["MemoryBase"], 0x80000008),
            (s["MemoryBase"] + 40, 0x483FE - 10),
        ]:
            raise ValueError("next allocation failed to reclaim the mission arena")
        cases += 1
    print(
        f"Trial mission resources: {cases} theme-to-mission lifetimes / {total_frames} frames / {cases} arena reclamations; {len(pack)} independent units pass",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
