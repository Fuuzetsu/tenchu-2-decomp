#!/usr/bin/env python3
"""Check trial theme ownership, packed maps and both cleanup paths.

The new routines have scalar state/order oracles. Already verified heap, model
and TIM routines supply component results to that oracle. File acquisition, GPU
transport and the unrecovered terrain-cell builder are supplied boundaries.
Actual pack lookup, formatting, relocation, decoding and model lifetimes execute
in retail, rebuilt and independently linked C; this is not ordinary play.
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
from check_graphics import get, make_tim, put
from check_map_models import owned
from check_map_object_loading import bundle, model_bytes
from check_models import IDENTITY_MATRIX
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
from check_trial_map_loading import HEAP_BYTES
from check_water_effects import peek
from disc import name_hash

OUTPUT = 0x80170008
THEME_GP = (
    "TrialTerrainGroupCount",
    "TrialTerrainModelCount",
    "MapObjectModelCount",
    "TrialTerrainModelArchive",
    "TrialObjectModelArchive",
    "TrialTerrainWorkspace",
    "TrialLayoutObjectCount",
)
NAMES = {
    "FindTrialTerrainVariant": "variant",
    "DecodeTrialMap": "decode",
    "FreeTrialTerrainModels": "chunks",
    "UpdateTrialTerrainLighting": "cell",
    "LoadFilePack": "pack",
    "LoadFile": "file",
    "FindDiscFile": "find",
    "LoadDiscFile": "read",
    "VSyncCallback": "vsync",
    "RelocatePointerBundle": "relocate",
    "FreePointerBundle": "bundle_free",
    "LoadTimImage": "tim",
    "LoadImage": "upload",
    "DrawSync": "sync",
    "CreateModelInstance": "create",
    "FreeModelInstance": "model_free",
    "valloc": "allocate",
    "vfree": "free",
    "memset": "clear",
}
SUPPLIED = {"find", "read", "vsync", "upload", "sync", "cell"}
STRINGS = {
    "TrialMapPackFormat": b"%sedit\\map%02d.cab",
    "TrialMapPackDirectory": b"o:\\cdimage\\trial\\cab\\",
    "TrialMapListFormat": b"%sstage%02d\\stage%02d.LST",
    "TrialMapStageDirectory": b"o:\\cdimage\\TRIAL\\STAGE\\",
    "TrialTerrainDefinitionFormat": b"%sstage%02d\\stage%02d.UIT",
    "TrialObjectDefinitionFormat": b"%sstage%02d\\stgobj%02d.UIT",
    "TrialTerrainTextureFormat": b"%sstage%02d\\stage%02d.arc",
    "TrialObjectTextureFormat": b"%sstage%02d\\objtim%02d.arc",
    "TrialTerrainModelFormat": b"%sstage%02d\\mdl%02d.arc",
    "TrialObjectModelFormat": b"%sstage%02d\\objmdl%02d.arc",
}


def string(read, at):
    result = bytearray()
    while True:
        value = read(at + len(result), 1)
        if value == b"\0":
            return bytes(result)
        result += value
        if len(result) > 127:
            raise ValueError("unterminated resource path")


def payload(name, args, read):
    if name in ("pack", "file", "find", "read"):
        return (name, string(read, args[0]) if args[0] else None)
    if name == "variant":
        return (name, short(args[0]), *args[1:3])
    if name == "cell":
        return (name, short(args[0]), short(args[1]), signed(args[2]))
    if name == "upload":
        rect = struct.unpack("<4h", read(args[0], 8))
        return (name, rect, read(args[1], rect[2] * rect[3] * 2))
    if name == "clear":
        return (name, *args[:3])
    if name == "chunks":
        return (name,)
    return (name, args[0])


class ResourceMachine(ThinkingMachine):
    event_payload = staticmethod(payload)

    def __init__(self, image, s, gp, sources=(), *, names=NAMES, supplied=SUPPLIED):
        super().__init__(image, gp=gp, sqrt_address=s["SquareRoot0"])
        self.supplied = supplied
        self.symbols, self.events, self.files = s, [], {}
        self.mutations, self.occurrences, self.totals = {}, Counter(), Counter()
        self.routes = {}
        for at, code, entries in sources:
            self.load_source(at, code, entries)
            self.routes.update((entry, at + offset) for entry, offset in entries)
        for entry, at in self.routes.items():
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, at, begin=entry, end=entry
            )
        for name, event in names.items():
            at = self.routes.get(s[name], s[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, event, begin=at, end=at
            )
        at = self.routes.get(s["SystemOut"], s["SystemOut"])
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.forbidden, begin=at, end=at)

    def redirect(self, cpu, address, size, target):
        cpu.reg_write(mips.UC_MIPS_REG_PC, target)

    def forbidden(self, cpu, address, size, data):
        raise ValueError("resource fixture reached SystemOut")

    def call(self, address, *args, instruction_limit=4000000):
        return super().call(address, *args, instruction_limit=instruction_limit)

    def boundary(self, cpu, address, size, name):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        event = self.event_payload(name, args, lambda at, size: get(self, at, size))
        self.events.append(event)
        key = (name, self.occurrences[name])
        self.occurrences[name] += 1
        self.totals[name] += 1
        for at, contents in self.mutations.get(key, ()):
            put(self, at, contents)
        if name in self.supplied:
            result = 0
            if name in ("find", "read"):
                pointer, length = self.files[event[1]]
                put(self, self.symbols["DiscFile"] + 4, struct.pack("<I", length))
                result = length if name == "find" else pointer
            cpu.reg_write(mips.UC_MIPS_REG_V0, result)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initial_state(s):
    state = owned(
        (),
        (
            (s["TrialPackedMap"] - 8, 0x5600),
            (s["TrialTerrainWorkspace"] - 8, 48),
            (s["TrialTerrainModelArchive"] - 8, 24),
            (s["LastAllocation"] - 8, 72),
            (s["DiscFile"] - 8, 32),
            (s["LoadedImage"] - 8, 44),
            (s["DeferImageSync"] - 8, 20),
            (s["MemoryBase"] - 8, HEAP_BYTES + 16),
            (s["ModelColorTables"] - 8, 2064),
            (s["SDKIdentityMatrix"] - 8, 48),
            (s["TrialMapPackFormat"] - 8, 280),
            (OUTPUT - 8, 32),
        ),
    )
    for name, value in STRINGS.items():
        patch(state, s[name], value + b"\0")
    word(state, s["MemoryBase"], 0)
    word(state, s["MemoryBase"] + 4, HEAP_BYTES // 4 - 2)
    word(state, s["LastAllocation"], s["MemoryBase"] + 8)
    for name in (
        "PackedFiles",
        "FilePackSize",
        "TrialTerrainWorkspace",
        "TrialTerrainBuildScratch",
    ):
        word(state, s[name], 0)
    for name in (
        "TrialTerrainChunkCount",
        "TrialTerrainModelCount",
        "MapObjectModelCount",
        "DeferImageSync",
    ):
        half(state, s[name], 0)
    word(state, s["FileVSyncCallback"], 0x80011000)
    patch(state, s["SDKIdentityMatrix"], IDENTITY_MATRIX)
    patch(state, s["TrialMapPlacements"], b"\xff" * (20 * 164))
    patch(state, s["TrialTerrainGroups"], bytes(36 * 20))
    patch(state, s["TrialTerrainDefinitions"], bytes(64 * 4))
    for i in range(64):
        patch(state, s["TrialTerrainDefinitions"] + i * 4, struct.pack("<HH", 1, i))
    return state


class Expected:
    event_payload = staticmethod(payload)

    def __init__(self, machines, component, s, state):
        self.machines, self.component, self.s, self.state = (
            machines,
            component,
            s,
            state,
        )
        self.events, self.mutations, self.occurrences = [], {}, Counter()
        self.files, self.packed = {}, {}

    def value(self, at, fmt="<h"):
        return struct.unpack(fmt, peek(self.state, at, struct.calcsize(fmt)))[0]

    def emit(self, name, *args):
        self.events.append(
            self.event_payload(name, args, lambda at, size: peek(self.state, at, size))
        )
        key = (name, self.occurrences[name])
        self.occurrences[name] += 1
        for at, contents in self.mutations.get(key, ()):
            patch(self.state, at, contents)

    def install(self):
        self.events.clear()
        self.occurrences.clear()
        for machine in self.machines:
            machine.events.clear()
            machine.occurrences.clear()
            machine.mutations, machine.files = self.mutations, self.files
            for at, contents in self.state.items():
                put(machine, at, bytes(contents))

    def check(self, name, *args):
        for machine in self.machines:
            machine.checked_call(self.s[name], *args)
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

    def leaf(self, name, *args):
        # Only previously verified components run here, never a new map routine.
        assert name in {
            "valloc",
            "vfree",
            "CreateModelInstance",
            "FreeModelInstance",
            "LoadTimImage",
        }
        machine = self.component
        machine.events.clear()
        machine.occurrences = self.occurrences.copy()
        machine.mutations = self.mutations
        for at, contents in self.state.items():
            put(machine, at, bytes(contents))
        result = machine.checked_call(self.s[name], *args) & 0xFFFFFFFF
        for at, contents in self.state.items():
            contents[:] = get(machine, at, len(contents))
        self.events.extend(machine.events)
        self.occurrences = machine.occurrences.copy()
        return result

    def clear(self, at, size):
        self.emit("clear", at, 0, size)
        patch(self.state, at, bytes(size))

    def variant(self, terrain, model, variant):
        self.emit("variant", terrain, model, variant)
        found = (0, 0)
        for i in range(max(0, self.value(self.s["TrialTerrainModelCount"]))):
            group = self.s["TrialTerrainGroups"] + i * 20
            for j in range(max(0, self.value(group + 2))):
                if self.value(group + 4 + j * 2) == short(terrain):
                    found = (i, j)
                    break
            else:
                continue
            break
        patch(self.state, model, bytes([found[0] & 255]))
        patch(self.state, variant, bytes([found[1] & 255]))

    def decode(self, packed):
        s, state = self.s, self.state
        self.emit("decode", packed)
        half(state, s["TrialLayoutObjectCount"], 0)
        self.clear(s["TrialMapLayout"], 1024 * 12)
        for i in range(1024):
            at = s["TrialMapLayout"] + i * 12
            for source, offset, rotate in (
                (0, 0, False),
                (0, 1, True),
                (1, 2, False),
                (1, 3, True),
            ):
                value = self.value(packed + i * 2 + source, "<B")
                patch(state, at + offset, bytes([value >> 6 if rotate else value & 63]))
            definition = s["TrialTerrainDefinitions"] + self.value(at, "<B") * 4
            half(state, at + 4, self.value(definition + 2, "<H"))
            definition = s["TrialTerrainDefinitions"] + self.value(at, "<B") * 4
            half(state, at + 6, self.value(definition))
            self.variant(self.value(at, "<B"), at + 10, at + 8)
            patch(state, at + 11, b"\xff")
            patch(state, at + 9, b"\0")
            if self.value(at + 2, "<B") != 63:
                half(
                    state,
                    s["TrialLayoutObjectCount"],
                    self.value(s["TrialLayoutObjectCount"]) + 1,
                )
        half(state, s["TrialPlacementCount"], 0)
        for i in range(20):
            placement = s["TrialMapPlacements"] + i * 164
            if self.value(placement, "<B") == 255:
                continue
            column, row = (self.value(placement + offset, "<B") for offset in (1, 2))
            at = s["TrialMapLayout"] + (row * 32 + column) * 12
            patch(state, at + 11, bytes([i]))
            half(
                state,
                s["TrialPlacementCount"],
                self.value(s["TrialPlacementCount"]) + 1,
            )
            if self.value(at + 2, "<B") != 63:
                patch(state, at + 2, b"\x3f")
                half(
                    state,
                    s["TrialLayoutObjectCount"],
                    self.value(s["TrialLayoutObjectCount"]) - 1,
                )
            if (
                self.value(at + 4, "<H") >> 8 >= 6
                or self.value(at + 6, "<H") & 0xF000 == 0x5000
                or not self.value(at + 6, "<H") & 0x431
            ):
                patch(state, at + 10, b"\0")
                patch(state, at + 8, b"\0")
                patch(state, at, peek(state, s["TrialTerrainGroups"] + 4, 1))
                definition = s["TrialTerrainDefinitions"] + self.value(at, "<B") * 4
                half(state, at + 4, self.value(definition + 2, "<H"))
                half(state, at + 6, self.value(definition))

    def relocate(self, at):
        self.emit("relocate", at)
        count = self.value(at, "<i")
        for i in range(max(0, count)):
            word(self.state, at + 4 + i * 4, self.value(at + 4 + i * 4, "<I") + at + 4)
        word(self.state, at, count | 0x80000000)

    def bundle_free(self, at):
        self.emit("bundle_free", at)
        if self.value(at, "<i") < 0:
            self.leaf("vfree", at)

    def chunks(self):
        self.emit("chunks")
        i = 0
        while i < self.value(self.s["TrialTerrainChunkCount"]):
            slot = self.s["TrialTerrainModels"] + i * 4
            self.leaf("vfree", self.value(self.value(slot, "<I"), "<I"))
            self.leaf("FreeModelInstance", self.value(slot, "<I"))
            word(self.state, slot, 0)
            i += 1
        half(self.state, self.s["TrialTerrainChunkCount"], 0)

    def free(self, full):
        s = self.s
        for count, models, archive in (
            (
                "TrialTerrainModelCount",
                "TrialTerrainSourceModels",
                "TrialTerrainModelArchive",
            ),
            ("MapObjectModelCount", "TrialMapObjectModels", "TrialObjectModelArchive"),
        ):
            if count == "MapObjectModelCount" and not self.value(s[count]):
                continue
            i = 0
            while i < self.value(s[count]):
                slot = s[models] + i * 4
                self.leaf("FreeModelInstance", self.value(slot, "<I"))
                word(self.state, slot, 0)
                i += 1
            self.bundle_free(self.value(s[archive], "<I"))
        for name in (
            ("TrialTerrainWorkspace", "TrialTerrainBuildScratch")
            if full
            else ("TrialTerrainWorkspace",)
        ):
            value = self.value(s[name], "<I")
            if value or not full:
                self.leaf("vfree", value)
                word(self.state, s[name], 0)
        if full:
            self.chunks()

    def file(self, path):
        at = self.s["TrialMapResourcePath"]
        patch(self.state, at, path + b"\0")
        self.emit("file", at)
        if self.value(self.s["PackedFiles"], "<I") and path in self.packed:
            result, size = self.packed[path]
        else:
            self.emit("vsync", self.value(self.s["FileVSyncCallback"], "<I"))
            self.emit("read", at)
            result, size = self.files[path]
            self.emit("vsync", 0)
        word(self.state, self.s["DiscFile"] + 4, size)
        return result

    def load(self, theme, keep):
        s, state = self.s, self.state
        theme = short(theme) + 1
        path = STRINGS["TrialMapPackFormat"] % (STRINGS["TrialMapPackDirectory"], theme)
        patch(state, s["TrialMapResourcePath"], path + b"\0")
        self.emit("pack", s["TrialMapResourcePath"])
        word(state, s["PackedFiles"], 0)
        self.emit("find", s["TrialMapResourcePath"])
        word(state, s["DiscFile"] + 4, self.files[path][1])
        pack = self.file(path)
        word(state, s["PackedFiles"], pack)
        word(state, s["FilePackSize"], self.value(s["DiscFile"] + 4, "<I"))
        for i in range(self.value(pack, "<i")):
            word(
                state, pack + 4 + i * 12, self.value(pack + 4 + i * 12, "<I") + pack + 4
            )

        def load_format(name):
            return self.file(
                STRINGS[name] % (STRINGS["TrialMapStageDirectory"], theme, theme)
            )

        counts = load_format("TrialMapListFormat")
        for name, offset in (
            ("TrialTerrainModelCount", 0),
            ("MapObjectModelCount", 4),
            ("TrialTerrainGroupCount", 8),
        ):
            half(state, s[name], self.value(counts + offset))
        for i in range(max(0, self.value(s["TrialTerrainGroupCount"]))):
            patch(
                state,
                s["TrialTerrainGroups"] + i * 20,
                peek(state, counts + 12 + i * 20, 20),
            )
        for format_name, name, count in (
            (
                "TrialTerrainDefinitionFormat",
                "TrialTerrainDefinitions",
                "TrialTerrainModelCount",
            ),
            (
                "TrialObjectDefinitionFormat",
                "TrialObjectDefinitions",
                "MapObjectModelCount",
            ),
        ):
            source = load_format(format_name) + 4
            for i in range(max(0, self.value(s[count]))):
                patch(state, s[name] + i * 4, peek(state, source + i * 4, 4))
        for name in ("TrialTerrainTextureFormat", "TrialObjectTextureFormat"):
            archive = load_format(name)
            self.relocate(archive)
            i = 0
            while i < self.value(archive, "<I") & 0x7FFFFFFF:
                self.leaf("LoadTimImage", self.value(archive + 4 + i * 4, "<I"))
                i += 1
        self.emit("pack", 0)
        self.leaf("vfree", self.value(s["PackedFiles"], "<I"))
        word(state, s["PackedFiles"], 0)
        for name, archive_name, models in (
            (
                "TrialTerrainModelFormat",
                "TrialTerrainModelArchive",
                "TrialTerrainSourceModels",
            ),
            (
                "TrialObjectModelFormat",
                "TrialObjectModelArchive",
                "TrialMapObjectModels",
            ),
        ):
            archive = load_format(name)
            self.relocate(archive)
            word(state, s[archive_name], archive)
            i = 0
            while i < self.value(self.value(s[archive_name], "<I"), "<I") & 0x7FFFFFFF:
                header = self.value(self.value(s[archive_name], "<I") + 4 + i * 4, "<I")
                model = self.leaf("CreateModelInstance", header)
                word(state, s[models] + i * 4, model)
                i += 1
        if not short(keep):
            self.clear(s["TrialTerrainHeaderTemplate"], 32)
            half(state, s["TrialTerrainHeaderTemplate"] + 6, 1)
            half(state, s["TrialTerrainHeaderTemplate"] + 22, -1)
            half(state, s["TrialLayoutObjectCount"], 0)
        workspace = self.leaf("valloc", 0x330C)
        word(state, s["TrialTerrainWorkspace"], workspace)
        self.clear(workspace, 0x330C)
        if not short(keep):
            self.decode(s["TrialPackedMap"])
        for row, column in itertools.product(range(32), repeat=2):
            self.emit("cell", column, row, 0)


def map_state(state, s, seed):
    rng = random.Random(seed)
    half(state, s["TrialTerrainModelCount"], 8)
    for i in range(8):
        patch(
            state,
            s["TrialTerrainGroups"] + i * 20,
            struct.pack("<10h", -i, 8, *(i * 8 + j for j in range(8))),
        )
    actions = (0, 1, 2, 0x10, 0x20, 0x400, 0x5001, 0xF431)
    heights = (0, 0x501, 0x5FF, 0x600, 0xFFFF, 0x100, 0x700, 0x504)
    for i in range(64):
        patch(
            state,
            s["TrialTerrainDefinitions"] + i * 4,
            struct.pack("<HH", actions[i & 7], heights[(i >> 3) & 7]),
        )
    patch(state, s["TrialPackedMap"], bytes(rng.randrange(256) for _ in range(2048)))
    for i in range(20):
        column, row = (rng.randrange(32) for _ in range(2))
        if i in (0, 1):
            column, row = (0, 0) if seed & 1 else (31, 31)
        patch(
            state,
            s["TrialMapPlacements"] + i * 164,
            bytes([255 if i % 5 == 4 else i, column, row]),
        )


def resources(
    oracle,
    theme,
    terrain_count=8,
    object_count=3,
    group_count=8,
    texture_count=2,
    relocated=False,
    unaligned=False,
    terrain_models=None,
):
    s, state = oracle.s, oracle.state
    number = short(theme) + 1

    def path(name):
        return STRINGS[name] % (STRINGS["TrialMapStageDirectory"], number, number)

    groups = peek(state, s["TrialTerrainGroups"], max(group_count, 0) * 20)
    metadata = (
        struct.pack(
            "<6h",
            short(terrain_count),
            111,
            short(object_count),
            222,
            short(group_count),
            333,
        )
        + groups
    )
    images = [
        make_tim(i % 3, list(range(16)) if i % 3 == 0 else None, height=2)
        for i in range(texture_count)
    ]
    files = [
        (path("TrialMapListFormat"), metadata),
        (
            path("TrialTerrainDefinitionFormat"),
            b"UIT!"
            + peek(state, s["TrialTerrainDefinitions"], max(terrain_count, 0) * 4),
        ),
        (
            path("TrialObjectDefinitionFormat"),
            b"UIT!" + bytes(range(max(object_count, 0) * 4)),
        ),
        (path("TrialTerrainTextureFormat"), bundle(images, 0)[0]),
        (path("TrialObjectTextureFormat"), bundle(images[::-1], 0)[0]),
    ]
    pack = bytearray(struct.pack("<I", len(files)) + bytes(len(files) * 12))
    offsets = []
    for i, (name, data) in enumerate(files):
        directory, basename = name.decode().rsplit("\\", 1)
        if unaligned and i < 3:
            pack += b"\x69\x96"
        offsets.append(len(pack))
        struct.pack_into(
            "<3I",
            pack,
            4 + i * 12,
            len(pack) - 4,
            name_hash(directory),
            name_hash(basename),
        )
        pack += data
        pack += bytes(-len(pack) % 4)
    at = oracle.leaf("valloc", len(pack))
    patch(state, at, pack)
    for i, ((name, _), offset) in enumerate(zip(files, offsets, strict=True)):
        length = (offsets[i + 1] if i + 1 < len(offsets) else len(pack)) - offset
        oracle.packed[name] = (at + offset, length)
    pack_path = STRINGS["TrialMapPackFormat"] % (
        STRINGS["TrialMapPackDirectory"],
        number,
    )
    oracle.files = {pack_path: (at, len(pack))}
    for name, count in (
        ("TrialTerrainModelFormat", terrain_count),
        ("TrialObjectModelFormat", object_count),
    ):
        items = (
            terrain_models
            if name == "TrialTerrainModelFormat" and terrain_models is not None
            else [model_bytes((-i, i * 10)) for i in range(max(0, count))]
        )
        data, _ = bundle(items, 0)
        at = oracle.leaf("valloc", len(data))
        data, _ = bundle(items, at, relocated)
        patch(state, at, data)
        oracle.files[path(name)] = (at, len(data))


def add_chunks(oracle, count=2, scratch=True):
    s = oracle.s
    half(oracle.state, s["TrialTerrainChunkCount"], count)
    for i in range(max(0, count)):
        data = model_bytes((i,))
        header = oracle.leaf("valloc", len(data))
        patch(oracle.state, header, data)
        model = oracle.leaf("CreateModelInstance", header)
        word(oracle.state, s["TrialTerrainModels"] + i * 4, model)
    if scratch:
        word(oracle.state, s["TrialTerrainBuildScratch"], oracle.leaf("valloc", 384))


def edge_checks(machines, component, s):
    counts = Counter()
    for tiles, terrain, alias in itertools.product(
        (-2, 0, 1, 8, 9), (0, 7, -1), (False, True)
    ):
        state = initial_state(s)
        map_state(state, s, 1)
        half(state, s["TrialTerrainGroups"] + 2, tiles)
        half(state, s["TrialTerrainGroups"] + 20, -1)
        # A duplicate in the next row must lose to the first matching row.
        half(state, s["TrialTerrainGroups"] + 24, 7)
        oracle = Expected(machines, component, s, state)
        args = (terrain, s["TrialTerrainGroups"] + 4 if alias else OUTPUT, OUTPUT + 1)
        oracle.install()
        oracle.variant(*args)
        oracle.check("FindTrialTerrainVariant", *args)
        counts["variant"] += 1
    for terrain, objects, groups, textures, changed in (
        (0, 0, 0, 0, False),
        (-1, -1, -1, 0, False),
        (4, 2, 6, 3, False),
        (8, 3, 8, 2, True),
    ):
        state = initial_state(s)
        map_state(state, s, 3)
        oracle = Expected(machines, component, s, state)
        resources(oracle, 0, terrain, objects, groups, textures, unaligned=True)
        half(state, s["DeferImageSync"], -1)
        if changed:
            stage = STRINGS["TrialMapStageDirectory"]
            texture_archive = oracle.packed[
                STRINGS["TrialTerrainTextureFormat"] % (stage, 1, 1)
            ][0]
            model_archive = oracle.files[
                STRINGS["TrialTerrainModelFormat"] % (stage, 1, 1)
            ][0]
            # Both loops reload their counts after the callback.
            oracle.mutations = {
                ("tim", 0): [(texture_archive, struct.pack("<I", 0x80000001))],
                ("create", 0): [
                    (model_archive, struct.pack("<I", 0x80000001)),
                    (s["TrialTerrainModelCount"], b"\x01\0"),
                ],
            }
        oracle.install()
        oracle.load(0, 0)
        oracle.check("LoadTrialMapTheme", 0, 0)
        counts["loads"] += 1
        oracle.mutations = {}
        if terrain == 4:
            oracle.mutations[("model_free", 0)] = [
                (s["TrialTerrainModelCount"], bytes(2))
            ]
        oracle.install()
        oracle.free(True)
        oracle.check("FreeTrialMap")
        counts["cleanup"] += 1
    for full, terrain, objects, relocated in itertools.product(
        (False, True), (-1, 0), (-1, 0), (False, True)
    ):
        state = initial_state(s)
        oracle = Expected(machines, component, s, state)
        half(state, s["TrialTerrainModelCount"], terrain)
        half(state, s["MapObjectModelCount"], objects)
        for name in ("TrialTerrainModelArchive", "TrialObjectModelArchive"):
            at = oracle.leaf("valloc", 4)
            word(state, at, 0x80000000 if relocated else 0)
            word(state, s[name], at)
        oracle.install()
        oracle.free(full)
        oracle.check("FreeTrialMap" if full else "FreeTrialMapTheme")
        counts["cleanup"] += 1
    for count in (-1, 0, 1, 3, 16):
        state = initial_state(s)
        oracle = Expected(machines, component, s, state)
        add_chunks(oracle, count)
        if count == 3:
            # Header release can replace the model pointer and terminate the loop.
            replacement = oracle.value(s["TrialTerrainModels"] + 4, "<I")
            oracle.mutations[("free", 0)] = [
                (s["TrialTerrainModels"], struct.pack("<I", replacement)),
                (s["TrialTerrainChunkCount"], b"\x01\0"),
            ]
        oracle.install()
        oracle.chunks()
        oracle.check("FreeTrialTerrainModels")
        counts["chunks"] += 1
    return counts


def checks(machines, component, s):
    counts = Counter()
    for terrain, count, alias in itertools.product(
        (-32768, -1, 0, 1, 7, 8, 31, 63, 64, 65536), (-1, 0, 1, 8), (False, True)
    ):
        state = initial_state(s)
        map_state(state, s, 0)
        half(state, s["TrialTerrainModelCount"], count)
        oracle = Expected(machines, component, s, state)
        oracle.install()
        args = (terrain, OUTPUT, OUTPUT if alias else OUTPUT + 1)
        oracle.variant(*args)
        oracle.check("FindTrialTerrainVariant", *args)
        counts["variant"] += 1
    for seed in range(19):
        state = initial_state(s)
        map_state(state, s, seed)
        # Force every action/height combination at active placement cells.
        for i in range(2, 20):
            column, row = i + 2, seed
            patch(state, s["TrialMapPlacements"] + i * 164, bytes([i, column, row]))
            patch(
                state,
                s["TrialPackedMap"] + (row * 32 + column) * 2,
                bytes([((seed * 16 + i) & 63) | ((i & 3) << 6)]),
            )
        if seed >= 17:
            # Retail trusts unsigned placement coordinates and performs no clipping.
            patch(
                state,
                s["TrialMapPlacements"],
                bytes([0, 0 if seed == 17 else 32, 32 if seed == 17 else 0]),
            )
        oracle = Expected(machines, component, s, state)
        packed = s["TrialMapLayout"] if seed == 15 else s["TrialPackedMap"]
        oracle.install()
        oracle.decode(packed)
        oracle.check("DecodeTrialMap", packed)
        counts["decode"] += 1
    for theme, keep in itertools.product((0, 3, 65535, -32768), (0, 1, 65536)):
        state = initial_state(s)
        map_state(state, s, theme)
        oracle = Expected(machines, component, s, state)
        for cycle in range(2):
            resources(oracle, theme, relocated=bool(cycle))
            oracle.install()
            oracle.load(theme, keep)
            oracle.check("LoadTrialMapTheme", theme, keep)
            counts["loads"] += 1
            add_chunks(oracle)
            oracle.install()
            full = not bool(cycle)
            oracle.free(full)
            oracle.check("FreeTrialMap" if full else "FreeTrialMapTheme")
            counts["cleanup"] += 1
            if not full:
                # Theme-only cleanup retains the generated chunks and scratch.
                oracle.install()
                oracle.chunks()
                oracle.check("FreeTrialTerrainModels")
                counts["chunks"] += 1
                oracle.leaf("vfree", oracle.value(s["TrialTerrainBuildScratch"], "<I"))
                word(state, s["TrialTerrainBuildScratch"], 0)
    counts.update(edge_checks(machines, component, s))
    return dict(counts)


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    s = bindings()
    s.update(MemoryBase=0x800DB000, SDKIdentityMatrix=0x800CA770)
    sources = independent_sources(s)
    at = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    for path, name, gp in (
        ("trial.exe/map_theme", "LoadTrialMapTheme", THEME_GP),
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
    machines = [ResourceMachine(image, s, gp) for image in (original, rebuilt)]
    machines.append(ResourceMachine(rebuilt, s, gp, sources))
    component = ResourceMachine(original, s, gp)
    print(f"Trial map resources: {checks(machines, component, s)}", flush=True)
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("trial resource call totals differ")
    print(
        f"{len(sources)} independent units; calls={dict(machines[0].totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
