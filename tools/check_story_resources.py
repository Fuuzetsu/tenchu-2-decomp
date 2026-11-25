#!/usr/bin/env python3
"""Check story resource loaders with owned TIMs, bundles, models and heap state.

Reuses the existing story machine, allocator/model expectations and image/sprite
fixtures. Only file acquisition and GPU upload/sync are supplied. These bounded
instruction cases do not establish active disc transport or ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch, verify, word
from check_effect_resources import SPRITE as INIT_SPRITE, template
from check_geometry import ROOT, short, signed
from check_graphics import get, make_tim, put
from check_item_resources import descriptor
from check_map_models import expect_model, owned
from check_map_object_loading import bundle, model_bytes
from check_memory import ALLOCATE, BASE, LAST_ALLOCATION, RELEASE
from check_models import COLORS, CREATE, FREE, IDENTITY, IDENTITY_MATRIX
from check_sprite_spawns import half
from check_story_faces import number
from check_story_loading import string
from check_story_motion import CODE, StoryMotionMachine
from check_water_effects import peek

ARCHIVE_LOAD, ARCHIVE_UPLOAD, CHARACTER, OBJECT = (
    0x800D5840,
    0x800D5874,
    0x800D5AD4,
    0x800D5E80,
)
SPRITE_LOAD, CLOTHING, CLOTH_TEXTURE, PORTRAIT = (
    0x800D6178,
    0x800D63A8,
    0x800D63E4,
    0x800D6570,
)
FILE, RELOCATE, FREE_BUNDLE, PREPARE = 0x80014F24, 0x80015B24, 0x80015B8C, 0x800D67E8
UPLOAD, SYNC, TPAGE = 0x8006C868, 0x8006C5BC, 0x8006F2B0
IMAGE, REGIONS, ORIGINS, MODELS = 0x800D7800, 0x800D6F30, 0x800D6F60, 0x800D78B0
CHAR_SLOT, SPRITE_SLOT, PORTRAIT_SLOT = 0x800D78A6, 0x800D78BC, 0x800D78A4
SPRITES, PORTRAITS, DEFAULT_SPRITE = 0x800D78C0, 0x800D7998, 0x800C51C8
ARCHIVE_WORDS, HEADER_WORDS, TAIL_WORDS = 2048, 1024, 8192
ARCHIVE = BASE + 8
HEADER = ARCHIVE + (ARCHIVE_WORDS + 2) * 4
TAIL = HEADER + HEADER_WORDS * 4
NAME, SAFE, MODEL, OTHER_HEADER = 0x80118040, 0x80118140, 0x80119040, 0x8011A040
SOURCES = (
    (ARCHIVE_LOAD, "story_texture_archive.c"),
    (ARCHIVE_UPLOAD, "story_texture_upload.c"),
    (CHARACTER, "story_character.c"),
    (OBJECT, "story_object.c"),
    (SPRITE_LOAD, "story_sprite_load.c"),
    (CLOTHING, "story_clothing_load.c"),
    (CLOTH_TEXTURE, "story_clothing_texture.c"),
    (PORTRAIT, "story_portrait_load.c"),
    (PREPARE, "story_palette_image.c"),
)
DRAFTS = {CHARACTER, OBJECT}
OBSERVED = {
    FILE: "file",
    RELOCATE: "bundle",
    FREE_BUNDLE: "free_bundle",
    PREPARE: "prepare",
    CREATE: "model",
    FREE: "model_free",
    ALLOCATE: "allocate",
    RELEASE: "free",
    INIT_SPRITE: "sprite",
    UPLOAD: "upload",
    SYNC: "sync",
    TPAGE: "tpage",
}


class ResourceMachine(StoryMotionMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image, module, replacements)
        for entry in (FILE, UPLOAD, SYNC):
            put(self, entry, bytes.fromhex("0800e00300000000"))
        for entry in set(dict(SOURCES)) | set(OBSERVED):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.reset({})

    def reset(self, files, changes=None):
        self.files, self.changes = files, changes or {}
        self.events, self.counts = [], Counter()

    def boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        result = 0
        if address in OBSERVED:
            name = OBSERVED[address]
            if address == FILE:
                path = string(self, args[0])
                event, result = (name, path), self.files[path]
            elif address == UPLOAD:
                rect = get(self, args[0], 8)
                width, height = struct.unpack_from("<2h", rect, 4)
                if not 0 <= width * height * 2 <= 4096:
                    raise ValueError(
                        "owned story upload exceeds its fixture allocation"
                    )
                event = (name, rect, args[1], get(self, args[1], width * height * 2))
            elif address == INIT_SPRITE:
                event = (name, *args[:3])
            elif address == TPAGE:
                event = (name, *map(signed, args))
            else:
                event = (name, args[0])
            self.events.append(event)
            index = self.counts[name]
            self.counts[name] += 1
            for at, changed in self.changes.get((name, index), ()):
                put(self, at, changed)
        if address in (FILE, UPLOAD, SYNC):
            for reg in (
                *range(mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_T7 + 1),
                mips.UC_MIPS_REG_T8,
                mips.UC_MIPS_REG_T9,
                mips.UC_MIPS_REG_V1,
            ):
                cpu.reg_write(reg, 0xBADC0000 + reg)
            cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        elif address in self.entries:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.entries[address])


def initial(faces=4, relocated=False):
    state = owned(
        (),
        (
            (BASE - 8, 0xC050),
            (0x800D6EE4, 0x1760),
            (LAST_ALLOCATION - 8, 24),
            (IDENTITY - 8, 48),
            (COLORS - 8, 2064),
            (DEFAULT_SPRITE - 8, 52),
            (NAME - 8, 0x210),
            (MODEL - 8, 204),
            (OTHER_HEADER - 8, 2048),
        ),
    )
    for at, following, words in (
        (BASE, HEADER - 8, ARCHIVE_WORDS | 0x80000000),
        (HEADER - 8, TAIL, HEADER_WORDS | 0x80000000),
        (TAIL, 0, TAIL_WORDS),
    ):
        patch(state, at, struct.pack("<2I", following, words))
    word(state, LAST_ALLOCATION, HEADER)
    patch(state, IDENTITY, IDENTITY_MATRIX)
    word(state, COLORS, 0x12345678)
    patch(state, NAME, b"owned\0")
    patch(
        state,
        IMAGE,
        struct.pack("<IhhHHIhhHHI", 9, 10, -20, 2, 3, SAFE, 99, -21, 4, 1, SAFE),
    )
    for i in range(6):
        patch(
            state,
            REGIONS + i * 8,
            struct.pack("<4h", i * 64 + 320, 128 * (i & 1), 256 + i * 32, 400 + i * 3),
        )
    patch(state, ORIGINS, struct.pack("<8h", 0, 0, 32, 0, 0, 128, 32, 128))
    patch(state, MODELS, struct.pack("<6h", 11, 25, 11, 42, 32767, 25))
    for at, value in ((CHAR_SLOT, 5), (SPRITE_SLOT, 3), (PORTRAIT_SLOT, 0)):
        half(state, at, value)
    for at in (HEADER, OTHER_HEADER):
        patch(state, at, model_bytes((-27,)))
        half(state, at + 10, faces)
        word(state, at + 12, 64)
        for i in range(max(faces, 0)):
            palette = (0, 0xFFFF, 0x8000, 0x7FFF, 63, 64, 0x783F, 0xFFFF)[i % 8]
            half(state, at + 64 + i * 28, palette)
        if relocated or at == OTHER_HEADER:
            half(state, at + 4, 0x8000)
            word(state, at + 12, at + 64)
            word(state, at + 28, at + 32)
    word(state, MODEL, HEADER)
    return state


def images(count, mode):
    result = []
    for i in range(count):
        colors = [0, 1, 0x8000, 0x7FFF] * (64 if mode == 1 else 4) if mode < 2 else None
        if colors and i & 1:
            colors[-1] = 0x8001
        data = bytearray(make_tim(mode, colors, height=1 + i % 3))
        pixel = 8 + (struct.unpack_from("<I", data, 8)[0] if colors else 0)
        struct.pack_into("<2h", data, pixel + 4, 32760 - i * 129, -32760 + i * 257)
        result.append(data)
    return result


def texture_archive(groups, relocated=False):
    count = len(groups)
    table = 4 + count * 4
    data = bytearray((count * 2 + 2) * 4)
    struct.pack_into("<I", data, 0, count)
    struct.pack_into("<I", data, table, count)
    addresses = []
    for i, (flag, pictures) in enumerate(groups):
        struct.pack_into("<i", data, 4 + i * 4, flag)
        struct.pack_into("<I", data, table + 4 + i * 4, len(data) - table)
        addresses.append(ARCHIVE + len(data))
        inner, _ = bundle(pictures, addresses[-1], relocated)
        data.extend(inner)
        data.extend(bytes(-len(data) % 4))
    if len(data) > ARCHIVE_WORDS * 4:
        raise ValueError("owned texture archive exceeds its heap block")
    return data, addresses


class Reference:
    def __init__(self, state, files, changes, directories):
        self.state, self.files, self.changes, self.directories = (
            state,
            files,
            changes,
            directories,
        )
        self.events, self.counts = [], Counter()

    def emit(self, *event):
        self.events.append(event)
        name = event[0]
        index = self.counts[name]
        self.counts[name] += 1
        for at, changed in self.changes.get((name, index), ()):
            patch(self.state, at, changed)

    def file(self, directory, extension):
        path = self.directories[directory] + b"owned" + extension
        return self.load(path)

    def load(self, path):
        self.emit("file", path)
        return self.files[path]

    def relocate(self, at):
        state = self.state
        self.emit("bundle", at)
        for i in range(number(state, at, "<i")):
            word(state, at + 4 + i * 4, at + 4 + number(state, at + 4 + i * 4))
        word(state, at, number(state, at) | 0x80000000)
        return at

    def free(self, at):
        state = self.state
        self.emit("free", at)
        block, previous = BASE, None
        while block and block + 8 != at:
            previous, block = block, number(state, block)
        if not block:
            return
        word(state, block + 4, number(state, block + 4) & 0x7FFFFFFF)
        if previous is not None and not number(state, previous + 4) & 0x80000000:
            word(
                state,
                previous + 4,
                number(state, previous + 4) + 2 + number(state, block + 4),
            )
            word(state, previous, number(state, block))
            block = previous
        following = number(state, block)
        if following and not number(state, following + 4) & 0x80000000:
            word(
                state,
                block + 4,
                number(state, block + 4) + 2 + number(state, following + 4),
            )
            word(state, block, number(state, following))

    def free_bundle(self, at):
        self.emit("free_bundle", at)
        if number(self.state, at, "<i") < 0:
            self.free(at)

    def model(self, header):
        state = self.state
        self.emit("model", header)
        before = peek(state, header, 32)
        self.emit("allocate", 180)
        block = BASE
        while number(state, block + 4) & 0x80000000:
            block = number(state, block)
        capacity, following = number(state, block + 4), number(state, block)
        model = block + 8
        patch(state, block + 188, struct.pack("<2I", following, capacity - 47))
        patch(state, block, struct.pack("<2I", block + 188, 0x8000002D))
        word(state, LAST_ALLOCATION, model)
        expect_model(state, model, header)
        if struct.unpack_from("<h", before, 4)[0]:
            patch(state, header, before)
        self.emit("model_free", model)
        self.free(model)
        return model

    def prepare(self, at):
        state = self.state
        self.emit("prepare", at)
        mode = number(state, at + 4)
        pixel = at + 8 + (number(state, at + 8) if mode & 8 else 0)
        length = pixel - at + number(state, pixel)
        info, changed, _ = descriptor(
            peek(state, IMAGE, 28), peek(state, at, length), at
        )
        patch(state, IMAGE, info)
        patch(state, at, changed)

    def upload(self, palette=False, origin=None):
        state = self.state
        offset = 16 if palette else 4
        values = list(struct.unpack("<4h", peek(state, IMAGE + offset, 8)))
        if origin is not None:
            values[:2] = [short(values[i] + origin[i]) for i in range(2)]
        pixels = number(state, IMAGE + offset + 8)
        self.emit(
            "upload",
            struct.pack("<4h", *values),
            pixels,
            peek(state, pixels, values[2] * values[3] * 2),
        )

    def tpage(self, mode, x, y):
        self.emit("tpage", mode, 0, x, y)
        return (
            ((mode & 3) << 7) | ((y & 256) >> 4) | ((x & 1023) >> 6) | ((y & 512) << 2)
        )

    def sprite(self, at):
        state = self.state
        self.emit("sprite", at, IMAGE, 5)
        mode, x, y = struct.unpack("<Ihh", peek(state, IMAGE, 8))
        self.tpage(mode, x, y)
        patch(
            state,
            at,
            template(peek(state, at, 36), INIT_SPRITE, peek(state, IMAGE, 28), 5),
        )

    def region(self, slot, palette=False):
        offset = 4 if palette else 0
        return tuple(
            number(self.state, REGIONS + slot * 8 + offset + i * 2, "<h")
            - number(self.state, REGIONS + offset + i * 2, "<h")
            for i in range(2)
        )

    def origin(self):
        return struct.unpack(
            "<2h",
            peek(self.state, ORIGINS + number(self.state, SPRITE_SLOT, "<h") * 4, 4),
        )

    def faces(self, model, x, y, *, page=None, slot=None, character=False, face=None):
        state = self.state
        if face is None:
            face = number(state, number(state, model) + 12)
        index = 0
        while index < number(state, number(state, model) + 10, "<h"):
            at = face + index * 28
            palette = number(state, at, "<H")
            px = short(x + (palette & 63) * 16)
            py = short(y + (short(palette) >> 6))
            half(state, at, (px >> 4) | (py << 6))
            if page is not None:
                half(state, at + 2, page | (number(state, at + 2, "<H") & ~31))
            bits = (
                number(state, CHAR_SLOT if character else SPRITE_SLOT, "<h")
                if slot is None
                else slot
            )
            axes = (1,) if page is not None and bits & 1 else ()
            if page is None:
                axes = ((1,) if bits & 2 else ()) + ((0,) if bits & 1 else ())
            for axis in axes:
                for vertex in range(4):
                    target = at + 4 + vertex * 2 + axis
                    patch(
                        state,
                        target,
                        bytes(((number(state, target, "<B") + 128) & 255,)),
                    )
            index += 1

    def run(self, entry, args):
        state = self.state
        if entry in (ARCHIVE_LOAD, ARCHIVE_UPLOAD):
            at = (
                self.load(peek(state, args[0], 128).split(b"\0", 1)[0])
                if entry == ARCHIVE_LOAD
                else args[0]
            )
            groups = at + number(state, at, "<i") * 4 + 4
            group, slot = 0, 5
            while group < number(state, at, "<i"):
                archive = self.relocate(groups + number(state, groups + 4 + group * 4))
                index = 0
                while index < number(state, archive) & 0x7FFFFFFF:
                    self.prepare(number(state, archive + 4 + index * 4))
                    shifted = number(state, at + 4 + group * 4) != 0
                    self.upload(origin=self.region(slot) if shifted else None)
                    self.upload(True, self.region(slot, True) if shifted else None)
                    self.emit("sync", 0)
                    index += 1
                if number(state, at + 4 + group * 4):
                    slot -= 1
                group += 1
            if entry == ARCHIVE_LOAD:
                self.free(at)
                return None
            return 0
        if entry == CLOTHING:
            return self.file("character", b".mdl")
        if entry in (CHARACTER, OBJECT):
            character = entry == CHARACTER
            mode = short(args[0]) if character else signed(args[1])
            directory = "character" if character else "event"
            if mode < 0 if character else mode != 0:
                if character:
                    mode = 4 if mode < -1 else 0
                archive = self.relocate(self.file(directory, b".arc"))
                index = 0
                while index < number(state, archive) & 0x7FFFFFFF:
                    self.prepare(number(state, archive + 4 + index * 4))
                    for palette in (False, True):
                        origin = (
                            self.region(number(state, CHAR_SLOT, "<h"), palette)
                            if character and mode
                            else None
                        )
                        if not character:
                            origin = self.origin()
                        self.upload(palette, origin)
                    self.emit("sync", 0)
                    index += 1
                self.free_bundle(archive)
            elif not character:
                half(state, SPRITE_SLOT, number(state, SPRITE_SLOT, "<h") + 1)
            header = self.file(directory, b".mdl")
            model = self.model(header)
            if character and not mode:
                return header
            if character:
                face = number(state, number(state, model) + 12)
                slot = number(state, CHAR_SLOT, "<h")
                x, y = struct.unpack("<2h", peek(state, REGIONS + slot * 8, 4))
                page = self.tpage(0, x, y)
                x, y = self.region(number(state, CHAR_SLOT, "<h"), True)
                self.faces(model, x, y, page=page, character=True, face=face)
                half(state, CHAR_SLOT, number(state, CHAR_SLOT, "<h") - 1)
            else:
                self.faces(model, *self.origin())
                half(state, SPRITE_SLOT, number(state, SPRITE_SLOT, "<h") - 1)
            return header
        if entry == CLOTH_TEXTURE:
            model, identity = args[0], signed(args[1])
            matches = [
                i for i in range(6) if number(state, MODELS + i * 2, "<h") == identity
            ]
            slot = 6 if identity < 11 else matches[-1] if matches else 0
            face = number(state, number(state, model) + 12)
            page = self.tpage(
                0,
                number(state, REGIONS + slot * 8, "<h"),
                number(state, REGIONS + number(state, CHAR_SLOT, "<h") * 8 + 2, "<h"),
            )
            self.faces(model, *self.region(slot, True), page=page, slot=slot, face=face)
            return model
        if entry == SPRITE_LOAD and args[0] == 0:
            at = SPRITES + number(state, SPRITE_SLOT, "<h") * 36
            patch(state, at, peek(state, DEFAULT_SPRITE, 36))
        else:
            data = self.file("event", b".spr" if entry == SPRITE_LOAD else b".tim")
            self.prepare(data)
            if entry == SPRITE_LOAD:
                for offset, delta in zip((4, 6, 16, 18), self.origin() * 2):
                    half(
                        state,
                        IMAGE + offset,
                        number(state, IMAGE + offset, "<h") + delta,
                    )
            else:
                half(
                    state,
                    IMAGE + 6,
                    number(state, IMAGE + 6, "<h")
                    + number(state, PORTRAIT_SLOT, "<h") * 32,
                )
                half(
                    state,
                    IMAGE + 18,
                    number(state, IMAGE + 18, "<h")
                    + number(state, PORTRAIT_SLOT, "<h"),
                )
            self.upload()
            self.upload(True)
            if entry == SPRITE_LOAD:
                self.free(data)
                self.emit("sync", 0)
                self.sprite(SPRITES + number(state, SPRITE_SLOT, "<h") * 36)
            else:
                self.sprite(PORTRAITS + number(state, PORTRAIT_SLOT, "<h") * 36)
                self.emit("sync", 0)
                self.free(data)
                half(state, PORTRAIT_SLOT, number(state, PORTRAIT_SLOT, "<h") + 1)
                return 0
        at = SPRITES + number(state, SPRITE_SLOT, "<h") * 36
        half(state, at + 28, args[1])
        half(state, at + 30, args[1])
        half(state, SPRITE_SLOT, number(state, SPRITE_SLOT, "<h") - 1)
        return at


def case(machines, state, entry, args, files, directories, changes=None):
    for machine in machines:
        machine.reset(files, changes)
        for at, data in state.items():
            put(machine, at, bytes(data))
    reference = Reference(state, files, changes or {}, directories)
    result = reference.run(entry, args)
    for i, machine in enumerate(machines):
        actual = machine.checked_call(entry, *args) & 0xFFFFFFFF
        if result is not None and actual != result:
            raise ValueError(
                f"story resource {entry:#x} {args}: machine {i} result {actual:#x} != {result:#x}"
            )
        if machine.events != reference.events:
            for j, (a, b) in enumerate(
                itertools.zip_longest(machine.events, reference.events)
            ):
                if a != b:
                    raise ValueError(
                        f"story resource {entry:#x} {args}: machine {i} call {j}: {a} != {b}"
                    )
        try:
            verify([machine], state)
        except ValueError as error:
            for at, data in state.items():
                actual_data = get(machine, at, len(data))
                if actual_data != data:
                    offset = next(
                        j for j, (a, b) in enumerate(zip(actual_data, data)) if a != b
                    )
                    raise ValueError(
                        f"story resource {entry:#x} {args}: machine {i} state differs at {at + offset:#x}, {actual_data[offset : offset + 16].hex()} != {data[offset : offset + 16].hex()}"
                    ) from error


def check(machines=None):
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        spec = specs[target]
        source = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(source).hexdigest() != spec["sha256"] or result != source:
            raise ValueError(f"run exact {target} build before resource checks")
        original.append(source)
        rebuilt.append(result)
    replacements = [
        (
            entry,
            CODE + i * 0x1000,
            compile_fixture(
                ROOT
                / ("nonmatching" if entry in DRAFTS else "src")
                / "game/event.bin"
                / source,
                CODE + i * 0x1000,
                target="game/event.bin",
            ),
        )
        for i, (entry, source) in enumerate(SOURCES)
        if machines is None
    ]
    if machines is None:
        machines = [
            ResourceMachine(*original),
            ResourceMachine(*rebuilt),
            ResourceMachine(*original, replacements),
        ]
    directories = {
        "event": string(machines[0], 0x800D1000),
        "character": string(machines[0], 0x800D1120),
    }
    portrait_format = string(machines[0], 0x800D1144)
    if portrait_format != b"%s%s.tim":
        raise ValueError(f"verify portrait extension: {portrait_format}")
    files = {
        directory + b"owned" + extension: HEADER if extension == b".mdl" else ARCHIVE
        for directory in directories.values()
        for extension in (b".arc", b".mdl", b".spr", b".tim")
    }
    archive_path = directories["event"] + b"owned.arc\0"
    count = 0
    for entry, flags, records, mode, relocated in itertools.product(
        (ARCHIVE_LOAD, ARCHIVE_UPLOAD),
        ((), (0,), (1,), (-1,), (0, 1, 0), (1, 1, 0, 1, 1, 1)),
        (0, 1, 2),
        (0, 1, 2),
        (False, True),
    ):
        state = initial()
        data, _ = texture_archive(
            [(flag, images(records, mode)) for flag in flags], relocated
        )
        patch(state, ARCHIVE, data)
        patch(state, NAME, archive_path)
        case(
            machines,
            state,
            entry,
            (NAME if entry == ARCHIVE_LOAD else ARCHIVE,),
            files,
            directories,
        )
        count += 1
    for entry, outer_count in itertools.product(
        (ARCHIVE_LOAD, ARCHIVE_UPLOAD), (-0x80000000, -1)
    ):
        state = initial()
        word(state, ARCHIVE, outer_count)
        patch(state, NAME, archive_path)
        case(
            machines,
            state,
            entry,
            (NAME if entry == ARCHIVE_LOAD else ARCHIVE,),
            files,
            directories,
        )
        count += 1
    print(
        f"Story texture archives: {count} cases pass with nested relative/relocated bundles, empty groups, signed counts and reverse slot consumption",
        flush=True,
    )
    count = 0
    for entry, mode, slot, records, pixel_mode, relocated in itertools.product(
        (CHARACTER, OBJECT),
        (-32768, -2, -1, 0, 1, 4),
        (0, 3),
        (0, 2),
        (0, 1, 2),
        (False, True),
    ):
        state = initial(faces=8, relocated=relocated)
        half(state, CHAR_SLOT if entry == CHARACTER else SPRITE_SLOT, slot)
        data, _ = bundle(images(records, pixel_mode), ARCHIVE, relocated)
        patch(state, ARCHIVE, data)
        args = (mode, NAME) if entry == CHARACTER else (NAME, mode)
        case(machines, state, entry, args, files, directories)
        count += 1
    print(
        f"Story character/object: {count} cases pass with real bundle/TIM/model/allocator code and retained freed-instance reads",
        flush=True,
    )
    count = 0
    for slot, mode, scale, absent in itertools.product(
        (0, 3),
        (0, 1, 2),
        (-32768, -1, 0, 4096, 32767),
        (False, True),
    ):
        state = initial()
        half(state, SPRITE_SLOT, slot)
        patch(state, ARCHIVE, images(1, mode)[0])
        case(
            machines,
            state,
            SPRITE_LOAD,
            (0 if absent else NAME, scale),
            files,
            directories,
        )
        count += 1
    for slot, mode in itertools.product((0, 1, 3, 6), (0, 1, 2)):
        state = initial()
        half(state, PORTRAIT_SLOT, slot)
        patch(state, ARCHIVE, images(1, mode)[0])
        case(machines, state, PORTRAIT, (NAME,), files, directories)
        count += 1
    case(machines, initial(), CLOTHING, (NAME,), files, directories)
    count += 1
    print(
        f"Story sprite/portrait/clothing files: {count} cases pass with exact lifetime order, template fields, padding and slot updates",
        flush=True,
    )
    count = 0
    for identity, slot, faces in itertools.product(
        (-0x80000000, -1, 0, 10, 11, 25, 42, 32767, 65547), (0, 1, 5), (-1, 0, 1, 8)
    ):
        state = initial(faces=faces, relocated=True)
        half(state, CHAR_SLOT, slot)
        case(machines, state, CLOTH_TEXTURE, (MODEL, identity), files, directories)
        count += 1
    print(
        f"Story clothing textures: {count} cases pass with reverse duplicate lookup, fallback origins, signed CLUT arithmetic and independent texture-page Y",
        flush=True,
    )
    count = 0
    for entry, faces in itertools.product((CHARACTER, OBJECT), (-32768, -1, 0)):
        args = (1, NAME) if entry == CHARACTER else (NAME, 0)
        case(machines, initial(faces=faces), entry, args, files, directories)
        count += 1
    for entry, variant in itertools.product((ARCHIVE_LOAD, ARCHIVE_UPLOAD), range(4)):
        state = initial()
        data, groups = texture_archive([(1, images(2, 0)), (0, images(2, 1))])
        patch(state, ARCHIVE, data)
        patch(state, NAME, archive_path)
        changes = (
            {
                ("upload", 0): [(ARCHIVE + 4, struct.pack("<I", 0))],
                ("sync", 0): [(groups[0], struct.pack("<I", 0x80000001))],
            },
            {("upload", 0): [(ARCHIVE, struct.pack("<I", 1))]},
            {
                ("upload", 0): [
                    (REGIONS + 5 * 8 + 4, struct.pack("<2h", -32768, 32767)),
                    (IMAGE + 16, struct.pack("<4hI", -321, 777, 4, 1, SAFE)),
                ]
            },
            {("prepare", 0): [(ARCHIVE + 4, struct.pack("<I", 0))]},
        )[variant]
        case(
            machines,
            state,
            entry,
            (NAME if entry == ARCHIVE_LOAD else ARCHIVE,),
            files,
            directories,
            changes,
        )
        count += 1
    for entry, variant in itertools.product((CHARACTER, OBJECT), range(4)):
        state = initial()
        data, _ = bundle(images(2, 1), ARCHIVE)
        patch(state, ARCHIVE, data)
        slot = CHAR_SLOT if entry == CHARACTER else SPRITE_SLOT
        changes = (
            {("upload", 0): [(slot, struct.pack("<h", 1))]},
            {("sync", 0): [(ARCHIVE, struct.pack("<I", 0x80000001))]},
            {
                ("model_free", 0): [
                    (ARCHIVE, struct.pack("<I", OTHER_HEADER)),
                    (OTHER_HEADER + 10, struct.pack("<h", 2)),
                    (slot, struct.pack("<h", 0)),
                ]
            },
            {
                ("upload", 0): [
                    (IMAGE + 16, struct.pack("<4hI", -12345, 23456, 4, 1, SAFE))
                ],
                ("file", 1): [(slot, struct.pack("<h", 2))],
            },
        )[variant]
        case(
            machines,
            state,
            entry,
            (-2, NAME) if entry == CHARACTER else (NAME, 1),
            files,
            directories,
            changes,
        )
        count += 1
    for entry in (CHARACTER, CLOTH_TEXTURE):
        state = initial(relocated=True)
        model = TAIL + 8 if entry == CHARACTER else MODEL
        changes = {
            ("tpage", 0): [
                (model, struct.pack("<I", OTHER_HEADER)),
                (OTHER_HEADER + 10, struct.pack("<h", 2)),
                (HEADER + 12, struct.pack("<I", OTHER_HEADER + 64)),
                (CHAR_SLOT, struct.pack("<h", 2)),
                (MODELS + 5 * 2, struct.pack("<h", 99)),
                (REGIONS + 5 * 8 + 4, struct.pack("<2h", -32768, 32767)),
            ]
        }
        case(
            machines,
            state,
            entry,
            (1, NAME) if entry == CHARACTER else (MODEL, 25),
            files,
            directories,
            changes,
        )
        count += 1
    for entry, variant in itertools.product((SPRITE_LOAD, PORTRAIT), range(3)):
        state = initial()
        patch(state, ARCHIVE, images(1, 1)[0])
        slot = SPRITE_SLOT if entry == SPRITE_LOAD else PORTRAIT_SLOT
        changes = (
            {("upload", 0): [(slot, struct.pack("<h", 2))]},
            {
                ("free", 0): [(slot, struct.pack("<h", 1))],
                ("sync", 0): [(slot, struct.pack("<h", 3))],
            },
            {
                ("upload", 0): [
                    (IMAGE + 16, struct.pack("<4hI", -30000, 30000, 4, 1, SAFE))
                ]
            },
        )[variant]
        case(
            machines,
            state,
            entry,
            (NAME, -12345) if entry == SPRITE_LOAD else (NAME,),
            files,
            directories,
            changes,
        )
        count += 1
    print(
        f"Story resource boundaries: {count} cases pass with live slots/counts/descriptors, cached faces/lookup and retained freed-model headers",
        flush=True,
    )
    state = initial()
    patch(state, ARCHIVE, images(1, 0)[0])
    sequence = (
        [(CHARACTER, (1, NAME))] * 3
        + [(CLOTH_TEXTURE, (MODEL, identity)) for identity in (25, 11, 10, 99)]
        + [(SPRITE_LOAD, (0, scale)) for scale in (4096, -1, 0, 32767)]
        + [(PORTRAIT, (NAME,))]
    )
    for entry, args in sequence:
        case(machines, state, entry, args, files, directories)
    print(
        f"Story carried resources: {len(sequence)} calls pass with retained model relocation, repeated texture patches, shared slots and heap coalescing",
        flush=True,
    )


if __name__ == "__main__":
    check()
