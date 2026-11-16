#!/usr/bin/env python3
"""Check story resource initialization with owned state and user-disc EVT scripts.

Reuses the story motion/ABI fixture. String formatting, memory clearing, bundle
relocation and spline tangents execute. File/resource acquisition, camera view
publication and scene subsystems are supplied boundaries, not ordinary play.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_backgrounds import value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half
from check_story_camera import FRAME, MOTION, PAUSED, SCRIPT
from check_story_motion import (
    ACTOR,
    CLIP,
    CODE,
    MODEL,
    POSITION,
    ROTATION,
    TEMP,
    StoryMotionMachine,
    expected_tangents,
    story_script,
)
from check_story_reset import ACTORS, BLOCKS, CAMERA_BLOCK, FACES, reset_state, block
from check_water_effects import peek
from disc import File, name_hash, volume_files

LOAD, SCENE, MAP_LOOKUP, MAP_TABLE = 0x800D1C78, 0x800D1150, 0x800D6E94, 0x800D75A8
LOAD_FILE, EXISTS, PACK, ALLOCATE = 0x80014F24, 0x80014FA4, 0x8001515C, 0x800140BC
CREATE, DIMENSIONS, LINK, BUNDLE = 0x800181A4, 0x8002F11C, 0x80017F6C, 0x80015B24
TEXTURES, CHARACTER, OBJECT, SPRITE, CLOTHING, CLOTH_TEXTURE, PORTRAIT = (
    0x800D5840,
    0x800D5AD4,
    0x800D5E80,
    0x800D6178,
    0x800D63A8,
    0x800D63E4,
    0x800D6570,
)
CAMERA, UPLOAD, SYNC = 0x800D2C7C, 0x8006C868, 0x8006C5BC
RESOURCE, MAP, SAVE = 0x8008E9C0, 0x8008E9C2, 0x800107BC
AUDIO, PICTURE, COSTUMES, NAMES, OBJECT_NAMES = (
    0x800D6EE4,
    0x800D6F70,
    0x800D6F90,
    0x800D6FAC,
    0x800D7154,
)
PORTRAIT_SLOT, TEXTURE_SLOT, TEXTURE_MODELS, SPRITE_SLOT = (
    0x800D78A4,
    0x800D78A6,
    0x800D78B0,
    0x800D78BC,
)
PICTURES, CAPTION, PORTRAITS, REGIONS = 0x800D7950, 0x800D7994, 0x800D7D2C, 0x800D7D28
ARCHIVES, FADE, TINT, WARP, EXIT_FRAME, PORTRAIT_STATES = (
    0x800D7D38,
    0x800D7DC0,
    0x800D7DE0,
    0x800D7E00,
    0x800D7E20,
    0x800D7E28,
)
OWNERS, VISUALS, NEXT_KIND = 0x800D7F38, 0x800D8190, 0x800D8628
EXPRESSIONS, EFFECTS, WEAPONS = 0x800D8184, 0x800D7E1C, 0x80081E5C
HEADERS, FACE_FILES, IMAGE_FILES, SPRITES = (
    0x80168000,
    0x8016C000,
    0x80170000,
    MODEL + 0x30000,
)
(
    LOADING,
    XA,
    SOUND,
    TIM,
    INIT_CAMERA,
    MAP_TEXTURES,
    INIT_EFFECTS,
    HUD,
    TERRAIN,
    STORY_MAP,
    MAP_EFFECTS,
) = (
    0x800627AC,
    0x80016B9C,
    0x80016834,
    0x8001779C,
    0x80061A1C,
    0x80047FBC,
    0x8003A44C,
    0x80061AD0,
    0x8002D86C,
    0x80048E5C,
    0x8003AB60,
)
PLAYER, CAMERA_ACTOR = 0x8008E9C4, 0x8008EBD4
REAL = (POSITION, ROTATION, BUNDLE)
EXTERNAL = (
    LOAD_FILE,
    EXISTS,
    PACK,
    ALLOCATE,
    CREATE,
    DIMENSIONS,
    LINK,
    BUNDLE,
    TEXTURES,
    CHARACTER,
    OBJECT,
    SPRITE,
    CLOTHING,
    CLOTH_TEXTURE,
    PORTRAIT,
    CAMERA,
    UPLOAD,
    SYNC,
    LOADING,
    XA,
    SOUND,
    TIM,
    INIT_CAMERA,
    MAP_TEXTURES,
    INIT_EFFECTS,
    HUD,
    TERRAIN,
    STORY_MAP,
    MAP_EFFECTS,
)


def string(machine, address):
    return get(machine, address, 128).split(b"\0", 1)[0] if address else None


class LoadingMachine(StoryMotionMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image, module, replacements)
        self.expected, self.index, self.scene_only = [], 0, False
        self.initial_data = get(self, AUDIO, 0x1750)
        for entry in (LOAD, SCENE, MAP_LOOKUP, *EXTERNAL):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def call(self, address, *arguments):
        self.published.clear()
        return ThinkingMachine.call(
            self, address, *arguments, instruction_limit=3000000
        )

    def boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        if address in (SCENE, MAP_LOOKUP) or address == LOAD and not self.scene_only:
            if address in self.entries:
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.entries[address])
            return
        if address not in (*EXTERNAL, POSITION, ROTATION, LOAD):
            super().boundary(cpu, address, size, data)
            return
        if address in (LOAD_FILE, EXISTS, PACK, TEXTURES, CLOTHING, PORTRAIT):
            actual = (string(self, args[0]),)
        elif address == CHARACTER:
            actual = (short(args[0]), string(self, args[1]))
        elif address in (OBJECT, SPRITE):
            actual = (
                string(self, args[0]),
                signed(args[1]) if address == OBJECT else short(args[1]),
            )
        elif address == UPLOAD:
            actual = (get(self, args[0], 8), get(self, args[1], 32))
        elif address == HUD:
            actual = ()
        elif address in (POSITION, ROTATION, LINK, XA):
            actual = args[:2]
        elif address == SOUND:
            actual = tuple(map(short, args[:2]))
        elif address == CLOTH_TEXTURE:
            actual = (args[0], signed(args[1]))
        elif address in (
            LOADING,
            MAP_TEXTURES,
            INIT_EFFECTS,
            TERRAIN,
            STORY_MAP,
            MAP_EFFECTS,
        ):
            actual = (short(args[0]),)
        else:
            actual = args[:1]
        if self.index >= len(self.expected):
            raise ValueError(f"unexpected story loader call {address:#x}: {actual}")
        entry, wanted, result, writes = self.expected[self.index]
        if (address, actual) != (entry, wanted):
            raise ValueError(
                f"story call {self.index}: {(hex(address), actual)} != {(hex(entry), wanted)}"
            )
        self.index += 1
        for at, changed in writes:
            put(self, at, changed)
        if address in REAL:
            super().boundary(cpu, address, size, data)
        else:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class Expectation:
    def __init__(self, machine, state, exists, mutations):
        self.machine, self.state, self.exists, self.mutations = (
            machine,
            state,
            exists,
            mutations,
        )
        self.calls = []
        self.headers = self.models = self.archives = self.images = self.sprites = 0

    def emit(self, entry, args, result=0, writes=()):
        writes = tuple(writes) + tuple(self.mutations.get(len(self.calls), ()))
        self.calls.append((entry, args, result, writes))
        for at, changed in writes:
            patch(self.state, at, changed)
        return result

    def name(self, identity):
        table, index = (
            (NAMES, identity) if identity < 106 else (OBJECT_NAMES, identity - 106)
        )
        return string(self.machine, value(self.state, table + index * 4))

    def header(self, entry, args):
        if self.headers >= 96:
            raise ValueError("story fixture exceeded its owned model headers")
        result = HEADERS + self.headers * 64
        self.headers += 1
        return self.emit(entry, args, result)

    def file(self, path):
        if path.endswith(b".EVT"):
            return self.emit(LOAD_FILE, (path,), CLIP)
        if path.endswith(b".mdl"):
            return self.header(LOAD_FILE, (path,))
        if path.endswith(b".arc"):
            result = FACE_FILES + self.archives * 256
            self.archives += 1
        else:
            result = IMAGE_FILES + self.images * 64
            self.images += 1
        return self.emit(LOAD_FILE, (path,), result)

    def create(self, header):
        if self.models >= 96:
            raise ValueError("story fixture exceeded its owned model instances")
        result = MODEL + self.models * 2048
        self.models += 1
        return self.emit(
            CREATE, (header,), result, ((result, struct.pack("<I", header)),)
        )

    def tangent(self, entry, control, option):
        self.emit(entry, (control, option))
        expected_tangents(self.state, entry, control)

    def initialize(self):
        state = self.state
        root, event_dir, object_dir = (
            string(self.machine, at) for at in (0x800D0FCC, 0x800D1000, 0x800D1030)
        )
        self.emit(TEXTURES, (root + b"EVENT\\E%d.ARC" % value(state, RESOURCE, "<h"),))
        self.emit(PACK, (root + b"EVENT\\E%d.CAB" % value(state, RESOURCE, "<h"),))
        script = self.file(event_dir + b"E%d.EVT" % value(state, RESOURCE, "<h"))
        word(state, SCRIPT, script)
        word(state, FRAME, 0)
        area = value(state, script + 12, "<i")
        if area >= 0:
            half(state, MAP, area)
        offsets = [value(state, script + i) for i in (60, 64, 68, 76, 80)]
        patch(state, AUDIO, peek(state, script + 16, 8))
        for at in (EXIT_FRAME, NEXT_KIND, PAUSED, PICTURE):
            half(state, at, 0)
        for at, offset in zip(
            (CAPTION, PORTRAITS, REGIONS, EXPRESSIONS, EFFECTS), offsets
        ):
            word(state, at, script + offset)
        for at, size in ((FADE, 28), (TINT, 28), (WARP, 28), (PORTRAIT_STATES, 8)):
            patch(state, at, bytes(size))
        half(state, FADE + 2, 5)
        word(state, FADE + 16, 8)
        count = signed(value(state, value(state, SCRIPT)) - 1)
        self.emit(ALLOCATE, ((count * 488) & 0xFFFFFFFF,), ACTOR)
        word(state, ACTORS, ACTOR)
        for actor in range(max(0, signed(value(state, value(state, SCRIPT)) - 1))):
            word(state, ACTOR + actor * 488 + 448, 0)
        patch(state, ARCHIVES, bytes(128))
        patch(state, FACES, bytes(256))
        patch(state, VISUALS, bytes(294 * 4))
        patch(state, OWNERS, b"\xff" * (294 * 2))
        script = value(state, SCRIPT)
        camera = script + value(state, script + 84)
        word(state, CAMERA_BLOCK, camera)
        word(state, MOTION + 448, 0)
        patch(state, MOTION + 16, peek(state, camera + 4, 12))
        patch(state, MOTION, bytes(12))
        word(state, MOTION + 472, camera + 16)
        for index in range(2):
            at = camera + 28 + index * 4
            word(state, at, value(state, at) + camera)
        for index in range(2):
            word(state, MOTION + 28 + index * 20, value(state, camera + 28 + index * 4))
            half(
                state, MOTION + 38 + index * 20, value(state, camera + 18, "<H") & 8191
            )
        self.tangent(POSITION, MOTION + 28, 0)
        self.tangent(ROTATION, MOTION + 48, 0)
        self.emit(CAMERA, (0,))
        half(state, TEXTURE_SLOT, 5)
        half(state, PORTRAIT_SLOT, 0)
        half(state, SPRITE_SLOT, 3)
        actor = 0
        while actor < signed(value(state, value(state, SCRIPT)) - 1):
            if actor >= 32:
                raise ValueError("story fixture exceeded thirty-two actors")
            script = value(state, SCRIPT)
            animation = script + value(state, script + 88 + actor * 4)
            word(state, BLOCKS + actor * 4, animation)
            original_id = value(state, animation + 16, "<h")
            identity, mode = original_id, 0
            selected = value(state, SAVE, "<B")
            if identity < 106 and value(state, SAVE + 2, "<B") & 2:
                candidates = (
                    (2, 5, 11)
                    if selected == 0
                    else (0,)
                    if selected == 1
                    else (6, 7, 10)
                )
                if identity in candidates:
                    mode = -2 if selected == 0 and identity == 11 else -1
                    identity = value(state, COSTUMES + identity * 2, "<h")
                    half(state, animation + 16, identity)
            cached = value(state, VISUALS + identity * 4)
            if identity < 106:
                if not cached:
                    if identity >= 11:
                        half(
                            state,
                            TEXTURE_MODELS + value(state, TEXTURE_SLOT, "<h") * 2,
                            identity,
                        )
                        if identity >= 13 or not mode:
                            mode = 4
                    cached = self.create(
                        self.header(CHARACTER, (mode, self.name(identity)))
                    )
                    identity = value(state, animation + 16, "<h")
                    word(state, VISUALS + identity * 4, cached)
                    path = event_dir + self.name(identity) + b".arc"
                    result = self.emit(EXISTS, (path,), self.exists)
                    if short(result):
                        half(state, OWNERS + identity * 2, actor)
                        if mode < 0:
                            half(state, OWNERS + original_id * 2, actor)
                        archive = self.file(path)
                        self.emit(BUNDLE, (archive,), archive)
                        count = value(state, archive) & 0x7FFFFFFF
                        word(state, archive, count | 0x80000000)
                        for index in range(count):
                            at = archive + 4 + index * 4
                            word(state, at, value(state, at) + archive + 4)
                        word(state, ARCHIVES + actor * 4, archive)
                motion = value(state, ACTORS) + actor * 488
                word(state, motion + 448, value(state, VISUALS + identity * 4))
                word(state, FACES + actor * 8 + 4, 128)
                self.emit(DIMENSIONS, (value(state, motion + 448),), TEMP)
                motion = value(state, ACTORS) + actor * 488
                width = value(state, TEMP, "<h") + value(state, TEMP + 4, "<h")
                half(
                    state,
                    motion + 484,
                    0 if value(state, animation + 16, "<h") == 75 else width,
                )
                half(state, motion + 486, 0)
            else:
                if identity >= 290:
                    cached = self.create(self.header(CLOTHING, (self.name(identity),)))
                elif not cached:
                    if identity < 232:
                        cached = self.create(
                            self.file(object_dir + self.name(identity) + b".mdl")
                        )
                    elif identity < 285:
                        cached = self.create(
                            self.header(OBJECT, (self.name(identity), 1))
                        )
                    elif identity in (286, 287, 288):
                        sprite = SPRITES + self.sprites * 64
                        self.sprites += 1
                        cached = self.emit(
                            SPRITE,
                            (
                                None if identity == 286 else self.name(identity),
                                {286: 4096, 287: 8, 288: 192}[identity],
                            ),
                            sprite,
                        )
                    word(
                        state, VISUALS + value(state, animation + 16, "<h") * 4, cached
                    )
                motion = value(state, ACTORS) + actor * 488
                word(state, motion + 448, cached)
                half(state, motion + 484, 0)
                half(state, motion + 486, 285 <= identity < 290)
            motion = value(state, ACTORS) + actor * 488
            word(state, motion + 480, value(state, animation + 16, "<h"))
            word(state, motion + 476, 0)
            patch(
                state,
                motion + 16,
                peek(state, value(state, BLOCKS + actor * 4) + 4, 12),
            )
            patch(state, motion, bytes(12))
            word(state, motion + 472, value(state, BLOCKS + actor * 4) + 16)
            header = value(state, motion + 472)
            word(state, header + 12, value(state, header + 12) + animation)
            word(state, motion + 28, value(state, header + 12))
            half(state, motion + 38, value(state, header + 2, "<H") & 8191)
            self.tangent(POSITION, motion + 28, 1)
            motion = value(state, ACTORS) + actor * 488
            header = value(state, motion + 472)
            if not value(state, motion + 486, "<h"):
                parts = value(state, value(state, value(state, motion + 448)) + 6, "<h")
                if parts < value(state, header + 4, "<h"):
                    half(state, header + 4, parts)
            joint = 0
            while joint < value(
                state, value(state, value(state, ACTORS) + actor * 488 + 472) + 4, "<h"
            ):
                if joint >= 20:
                    raise ValueError("story fixture exceeded twenty joint controls")
                motion = value(state, ACTORS) + actor * 488
                header = value(state, motion + 472)
                word(
                    state,
                    header + 16 + joint * 4,
                    value(state, header + 16 + joint * 4) + animation,
                )
                word(
                    state,
                    motion + 48 + joint * 20,
                    value(state, header + 16 + joint * 4),
                )
                half(
                    state,
                    motion + 58 + joint * 20,
                    value(state, header + 2, "<H") & 8191,
                )
                self.tangent(ROTATION, motion + 48 + joint * 20, 1)
                joint += 1
            patch(state, value(state, ACTORS) + actor * 488 + 452, bytes(20))
            actor += 1
        for actor in range(max(0, signed(value(state, value(state, SCRIPT)) - 1))):
            motion = value(state, ACTORS) + actor * 488
            if value(state, motion + 480, "<i") > 290:
                self.emit(
                    CLOTH_TEXTURE,
                    (
                        value(state, motion + 448),
                        value(state, value(state, motion + 472) + 6, "<h"),
                    ),
                )
        script = value(state, SCRIPT)
        attachment = script + value(state, script + 72)
        while (
            value(state, attachment, "<h") >= 0
            and value(state, attachment + 2, "<h") >= 0
        ):
            actor, weapon = struct.unpack("<2h", peek(state, attachment, 4))
            motion = value(state, ACTORS) + (actor - 1) * 488
            definition = WEAPONS + weapon * 36
            name = struct.unpack("<I", get(self.machine, definition + 4, 4))[0]
            if name:
                model = self.create(
                    self.file(object_dir + string(self.machine, name) + b".mdl")
                )
                part, slot = (
                    struct.unpack("<h", get(self.machine, definition + i, 2))[0]
                    for i in (14, 22)
                )
                word(state, motion + 452 + slot * 4, model)
                self.emit(
                    LINK,
                    (
                        value(state, motion + 448) + 92 + part * 88,
                        value(state, motion + 452 + slot * 4) + 4,
                    ),
                )
            attachment += 4
        portrait = value(state, PORTRAITS)
        while value(state, portrait, "<h") >= 0:
            self.emit(PORTRAIT, (self.name(value(state, portrait, "<h")),))
            portrait += 2
        for picture in range(8):
            identity = value(state, value(state, SCRIPT) + 48 + picture * 2, "<h")
            if identity < 0:
                break
            image = self.file(event_dir + b"P%d.tim" % identity)
            word(state, PICTURES + picture * 4, image)
        self.emit(
            UPLOAD,
            (struct.pack("<4h", 256, 480, 16, 1), get(self.machine, 0x800D0F9C, 32)),
        )
        self.emit(SYNC, (0,))
        if self.mutations and max(self.mutations) >= len(self.calls):
            raise ValueError("story fixture mutation was not reached")
        return self.calls


def synthetic(
    identities, parts=3, flags=0, area=-1, pictures=(), attachments=(), portraits=()
):
    source = reset_state(len(identities) + 1, parts, flags)
    script = bytearray(peek(source, CLIP, 0x10000))
    struct.pack_into("<4i", script, 0, len(identities) + 1, 913, 60, area)
    struct.pack_into("<hBBhh", script, 16, 17, 1, 5, 0x1234, 0x2345)
    struct.pack_into("<8h", script, 48, *([-1] * 8))
    struct.pack_into("<6I", script, 60, 0x180, 0x190, 0x1D0, 0x1A0, 0x1E0, 0x1E8)
    for index, picture in enumerate(pictures):
        struct.pack_into("<h", script, 48 + index * 2, picture)
    for at, values in (
        (0x190, (*portraits, -1)),
        (0x1A0, (*itertools.chain.from_iterable(attachments), -1, -1)),
    ):
        struct.pack_into(f"<{len(values)}h", script, at, *values)
    for slot, identity in enumerate((-1, *identities)):
        offset = block(slot) - CLIP
        struct.pack_into("<I", script, 84 + slot * 4, offset)
        struct.pack_into("<h", script, offset + 16, identity)
        struct.pack_into("<h", script, offset + 22, 11)
        for joint in range(21):
            at = offset + 28 + joint * 4
            struct.pack_into(
                "<I", script, at, struct.unpack_from("<I", script, at)[0] - block(slot)
            )
    return script


def loading_state(machine, script, model_parts, selected, flags, resource):
    if len(script) > 0x57FE0:
        raise ValueError("story script exceeds the owned fixture region")
    state = owned(
        (),
        (
            (AUDIO, 0x1750),
            (SAVE - 4, 16),
            (RESOURCE - 8, 32),
            (CAMERA_ACTOR - 4, 12),
            (CLIP - 8, len(script) + 16),
            (ACTOR - 8, 0x8010),
            (HEADERS - 8, 0x9010),
            (MODEL - 8, 0x38010),
            (TEMP - 8, 24),
        ),
    )
    patch(state, AUDIO, machine.initial_data)
    patch(state, 0x800D78A0, bytes((i * 37 + 23) & 255 for i in range(0xD90)))
    patch(state, CLIP, script)
    patch(state, SAVE, bytes((selected, 9, flags)))
    half(state, RESOURCE, resource)
    half(state, MAP, -137)
    patch(state, TEMP, struct.pack("<4h", 32767, 55, 32767, -67))
    for index in range(96):
        half(state, HEADERS + index * 64 + 6, model_parts)
    for index in range(32):
        patch(state, FACE_FILES + index * 256, struct.pack("<3I", 2, 8, 20))
    return state


def run_case(
    machines,
    script,
    model_parts=20,
    selected=0,
    flags=0,
    exists=1,
    mutations=None,
    resource=17,
):
    state = loading_state(machines[0], script, model_parts, selected, flags, resource)
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
        machine.events.clear()
        machine.index, machine.scene_only = 0, False
    expected = Expectation(machines[0], state, exists, mutations or {}).initialize()
    for machine in machines:
        machine.expected = expected
        machine.checked_call(LOAD, 0x12348001)
        if machine.index != len(expected):
            raise ValueError("story loader omitted expected calls")
    verify(machines, state)


def check_scene(machines):
    pairs = (
        (-32768, -1),
        (-1, -32768),
        (0, 0),
        (1, 24),
        (3, 32767),
        (32767, -7),
        (1, 19),
    )
    table = struct.pack("<14h", *itertools.chain.from_iterable(pairs))
    checked = 0
    for raw in (
        resource & 65535 | high for resource, _ in pairs[:6] for high in (0, 0x80010000)
    ):
        state = owned((), ((MAP_TABLE - 8, len(table) + 16),))
        patch(state, MAP_TABLE, table)
        for machine in machines:
            for at, data in state.items():
                put(machine, at, bytes(data))
            result = machine.checked_call(MAP_LOOKUP, raw)
            if result != next(
                area for resource, area in pairs if resource == short(raw)
            ):
                raise ValueError(
                    "story map lookup lost signed narrowing or first-match selection"
                )
        verify(machines, state)
        checked += 1
    mutations = (
        {},
        {0: [(RESOURCE, struct.pack("<h", -1))]},
        {1: [(RESOURCE, struct.pack("<h", 3))]},
        {9: [(RESOURCE, struct.pack("<h", 32767))]},
        {11: [(MAP, struct.pack("<h", -23))]},
        {12: [(MAP, struct.pack("<h", 32767))]},
        {15: [(MAP, struct.pack("<h", -32768))]},
        {
            21: [
                (CAMERA_ACTOR, struct.pack("<I", 0x80123450)),
                (PLAYER, struct.pack("<I", 0x80123460)),
            ]
        },
    )
    for resource, changes in itertools.product((-1, 0, 1), mutations):
        state = owned(
            (),
            (
                (MAP_TABLE - 8, len(table) + 16),
                (RESOURCE - 8, 32),
                (CAMERA_ACTOR - 4, 12),
            ),
        )
        patch(state, MAP_TABLE, table)
        half(state, RESOURCE, resource)
        for machine in machines:
            for at, data in state.items():
                put(machine, at, bytes(data))
            machine.index, machine.scene_only = 0, True
        expectation = Expectation(machines[0], state, 1, changes)
        emit = expectation.emit
        emit(LOADING, (0,))
        emit(XA, (0x800D0F5C, AUDIO))
        emit(SOUND, (-1, value(state, RESOURCE, "<h")))
        emit(LOADING, (1,))
        emit(LOAD_FILE, (string(machines[0], 0x800D0F78),), IMAGE_FILES)
        emit(TIM, (IMAGE_FILES,))
        emit(LOADING, (2,))
        emit(INIT_CAMERA, (0,))
        emit(LOADING, (3,))
        half(
            state,
            MAP,
            next(
                area for event, area in pairs if event == value(state, RESOURCE, "<h")
            ),
        )
        emit(MAP_TEXTURES, (value(state, MAP, "<h"),))
        emit(LOADING, (4,))
        emit(LOAD, (value(state, RESOURCE, "<h") & 0xFFFFFFFF,))
        emit(LOADING, (5,))
        emit(INIT_EFFECTS, (value(state, MAP, "<h"),))
        emit(LOADING, (6,))
        emit(HUD, ())
        emit(LOADING, (7,))
        emit(TERRAIN, (value(state, MAP, "<h"),))
        emit(LOADING, (8,))
        emit(STORY_MAP, (value(state, MAP, "<h"),))
        emit(LOADING, (-1,))
        word(state, CAMERA_ACTOR, 0)
        emit(MAP_EFFECTS, (value(state, MAP, "<h"),))
        word(state, PLAYER, 0)
        for machine in machines:
            machine.expected = expectation.calls
            machine.checked_call(SCENE)
            if machine.index != len(expectation.calls):
                raise ValueError("story setup omitted expected calls")
        verify(machines, state)
        checked += 1
    # Restore the actual resource table before resource-loader cases.
    for machine in machines:
        put(machine, AUDIO, machine.initial_data)
        machine.scene_only = False
    return checked


def check():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--volume", type=Path)
    parser.add_argument("--capture", type=Path)
    args = parser.parse_args()
    if bool(args.volume) != bool(args.capture):
        parser.error("--volume and --capture must be supplied together")
    specs = json.loads((ROOT / "config/images.json").read_text())
    originals, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        spec = specs[target]
        original = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(original).hexdigest() != spec["sha256"] or result != original:
            raise ValueError(
                f"run the exact {target} build before story loading checks"
            )
        originals.append(original)
        rebuilt.append(result)
    replacements = []
    for entry, file, offset in (
        (LOAD, "story_load.c", 0),
        (SCENE, "story_scene.c", 0x2000),
        (MAP_LOOKUP, "story_map.c", 0x3000),
        (POSITION, "story_spline_control.c", 0x4000),
    ):
        at = CODE + offset
        replacements.append(
            (
                entry,
                at,
                compile_fixture(
                    ROOT / "src/game/event.bin" / file, at, target="game/event.bin"
                ),
            )
        )
    replacements.append((ROTATION, CODE + 0x4000 + 424, b""))
    machines = [
        LoadingMachine(*originals),
        LoadingMachine(*rebuilt),
        LoadingMachine(*originals, replacements),
    ]
    scene_count = check_scene(machines)
    count = 0
    for identity, selected, flags in itertools.product(
        (
            0,
            1,
            2,
            5,
            6,
            7,
            10,
            11,
            12,
            13,
            32,
            75,
            105,
            106,
            231,
            232,
            284,
            285,
            286,
            287,
            288,
            289,
            290,
            291,
            293,
        ),
        (0, 1, 2, 255),
        (0, 2),
    ):
        run_case(
            machines,
            synthetic((identity,)),
            selected=selected,
            flags=flags,
            model_parts=2,
        )
        count += 1
    for identity, parts, model_parts in itertools.product(
        (2, 106, 232, 288, 291), (-32768, -1, 0, 1, 20), (-1, 0, 1, 20)
    ):
        run_case(
            machines,
            synthetic((identity,), parts=parts, flags=0xE000),
            model_parts=model_parts,
        )
        count += 1
    for actors in (-1, 0, 1, 33):
        script = synthetic((0,) * max(0, actors - 1), parts=20)
        struct.pack_into("<i", script, 0, actors)
        run_case(machines, script)
        count += 1
    for area, exists in itertools.product(
        (-2147483648, -1, 0, 32768, 0x10007), (0, 1, 0x10000, -1)
    ):
        run_case(
            machines,
            synthetic(
                (11, 11, 75, 75, 106, 106, 232, 232, 286, 286, 290, 290, 291, 291),
                area=area,
                pictures=tuple(range(8)),
                portraits=(0, 11),
                attachments=((1, 0), (2, 1), (1, 2)),
            ),
            exists=exists,
        )
        count += 1
    for changes in (
        {0: [(RESOURCE, struct.pack("<h", -9))]},
        {1: [(RESOURCE, struct.pack("<h", -1))]},
        {3: [(CLIP, struct.pack("<i", 1))]},
        {6: [(ACTORS, struct.pack("<I", ACTOR + 0x4000))]},
        {8: [(block(1) + 16, struct.pack("<h", 231))]},
        {9: [(CLIP, struct.pack("<i", 2))]},
        {9: [(block(1) + 20, struct.pack("<h", -1))]},
        {
            9: [
                (ACTOR + 472, struct.pack("<I", block(2) + 16)),
                (CLIP, struct.pack("<i", 2)),
            ]
        },
        {10: [(block(1) + 20, struct.pack("<h", 20))]},
    ):
        run_case(machines, synthetic((106, 106, 232)), mutations=changes)
        count += 1
    script = synthetic((106, 106, 232))
    struct.pack_into("<i", script, 0, 2)
    run_case(machines, script, mutations={3: [(CLIP, struct.pack("<i", 4))]})
    count += 1
    print(
        f"Story scene setup/map lookup: {scene_count} cases pass retail/rebuilt/independent C; signed/duplicate table entries, ordered loading phases, live map/resource changes and final actor clearing"
    )
    print(
        f"Story loading: {count} owned cases pass retail/rebuilt/independent C; costumes, caching, signed counts, full controls, relative tracks, faces, attachments, overlapping picture/caption fields, guarded memory and ABI"
    )
    if args.volume:
        files = volume_files(File(args.volume))
        directory, name = specs["game/event.bin"]["volume_path"].rsplit("\\", 1)
        module = files[(name_hash(directory), name_hash(name))]
        if (
            hashlib.sha256(module.read(0, module.size)).hexdigest()
            != specs["game/event.bin"]["sha256"]
        ):
            raise ValueError(
                "story loading volume does not contain the verified JP event module"
            )
        events = sorted(
            {
                json.loads(line)["event"]
                for line in args.capture.read_text().splitlines()
            }
        )
        for event in events:
            run_case(machines, story_script(files, event), resource=event)
        print(
            f"JP story loading: {len(events)} user-disc EVT scripts pass with real tangents/bundle relocation and supplied resource/camera boundaries; not rendered playback or ordinary play"
        )


if __name__ == "__main__":
    check()
