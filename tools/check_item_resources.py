#!/usr/bin/env python3
"""Check mission item resources, archive lifetime and pool reset against retail.

Uses the existing owned TIM/model, allocator, graphics, template and ABI fixtures.
File acquisition and GPU uploads/sync are supplied; resource parsing, allocation,
model construction and item reset execute. No rendering or ordinary play is implied.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_effect_resources import FLAT, SIZES, SPRITE, template
from check_geometry import ROOT
from check_graphics import (
    DEFER,
    MAIN_SYMBOLS as GRAPHICS_SYMBOLS,
    DRAW_SYNC,
    IMAGE,
    LOAD_FILE,
    LOAD_TIM,
    expected_uploads,
    get,
    gpu,
    make_tim,
    palette_cases,
    put,
)
from check_item_pool import (
    CURSOR,
    LIST,
    MARKERS,
    PENDING,
    RESET,
    SLOTS,
    STORAGE,
    STRIDE,
)
from check_map_models import expect_model, owned
from check_map_object_loading import bundle, model_bytes
from check_memory import ALLOCATE, BASE, LAST_ALLOCATION, RELEASE, expect_layout
from check_models import COLORS, CREATE, IDENTITY, IDENTITY_MATRIX
from check_sprite_spawns import half
from check_water_effects import peek

PREPARE, INIT, FREE = 0x80051F64, 0x80052084, 0x80052608
ITEM_IMAGE, MODELS, NOTIFICATIONS, ICONS = (
    0x800C62C0,
    0x800C6978,
    0x800C6A20,
    0x800C6450,
)
PAPER, EXPLORED, REVEALED, CONCEALMENT = 0x800C54C0, 0x8008E988, 0x8008E984, 0x8008E974
SEQUENCE, CHARACTER, MAP, STARTS = 0x8008E9BC, 0x8008E9BE, 0x8008E9C2, 0x80085B5C
SAVE, EXPLORATION, TIM = 0x80010000, 0x80110000, 0x80130000
ARCHIVE_WORDS, MAP_WORDS, MODEL_WORDS, TAIL_WORDS = 16384, 512, 16, 32768
ARCHIVE = BASE + 8
MAP_FILE = ARCHIVE + (ARCHIVE_WORDS + 2) * 4
MODEL_FILES = tuple(MAP_FILE + (MAP_WORDS + 2) * 4 + i * 72 for i in range(22))
TAIL = MODEL_FILES[-1] + MODEL_WORDS * 4
HEAP_SIZE = 0x32000
MODEL_ORDER = (
    (4, "syuriken"),
    (0, "kagihead"),
    (22, "ya"),
    (5, "makibisi"),
    (24, "yari"),
    (30, "kunai"),
    (23, "tutu"),
    (32, "goshiki1"),
    (33, "goshiki2"),
    (34, "goshiki3"),
    (35, "goshiki4"),
    (36, "goshiki5"),
    (7, "jirai"),
    (10, "enmaku"),
    (6, "kansyaku"),
    (1, "jinmyo"),
    (2, "dokumyo"),
    (18, "nemuri"),
    (20, "utusemi"),
    (11, "dango"),
    (31, "tudura"),
    (15, "nigiri"),
)
TEXTURES = (
    *((i + 42, SPRITE, ICONS + i * 36, 0) for i in range(21)),
    (63, SPRITE, ICONS + 21 * 36, 5),
    (34, SPRITE, 0x800C6BD0, 0),
    *((36 + i, SPRITE, 0x800C6A80 + i * 36, 5) for i in range(4)),
    (40, SPRITE, 0x800C6B68, 0),
    (35, SPRITE, 0x800C6BF8, 0),
    (41, SPRITE, 0x800C6B90, 0),
    (64, FLAT, PAPER, 5),
)
ITEM_DIRECTORY = b"o:\\cdimage\\game\\item\\"


class ItemResourceMachine(ThinkingMachine):
    def __init__(self, image, routes=()):
        super().__init__(image)
        self.events = []
        self.routes = dict(routes)
        self.canonical = {target: entry for entry, target in routes}
        for entry in self.routes:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        for entry in (
            PREPARE,
            LOAD_TIM,
            LOAD_FILE,
            ALLOCATE,
            RELEASE,
            CREATE,
            SPRITE,
            FLAT,
            RESET,
        ):
            at = self.routes.get(entry, entry)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def call(self, entry, *args, instruction_limit=100000):
        return super().call(
            entry,
            *args,
            instruction_limit=1000000 if entry == INIT else instruction_limit,
        )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def observe(self, cpu, address, size, data):
        address = self.canonical.get(address, address)
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if address == LOAD_FILE:
            event = ("file", get(self, args[0], 128).split(b"\0", 1)[0])
        elif address == PREPARE:
            event = ("prepare", args[0], read(self, BASE + 4, "<I")[0] >> 31)
        elif address in (SPRITE, FLAT):
            event = (address, *args)
        elif address == RESET:
            event = ("reset", read(self, STORAGE, "<I")[0])
        else:
            name = {
                LOAD_TIM: "upload",
                ALLOCATE: "allocate",
                RELEASE: "free",
                CREATE: "model",
            }[address]
            event = (name, args[0])
        self.events.append(event)


def descriptor(before, image, address):
    changed, uploads, pixel = expected_uploads(image)
    mode = struct.unpack_from("<I", image, 4)[0]
    result = bytearray(before)
    word_mode = mode & 3
    struct.pack_into("<I", result, 0, word_mode)
    result[4:12] = image[pixel + 4 : pixel + 12]
    struct.pack_into("<I", result, 12, address + pixel + 12)
    if mode & 8:
        result[16:24] = image[12:20]
        struct.pack_into("<I", result, 24, address + 20)
    return result, changed, uploads


def check_images(machines, symbols=None):
    symbols = symbols or {
        **GRAPHICS_SYMBOLS,
        "PrepareItemImage": PREPARE,
        "ItemImage": ITEM_IMAGE,
    }
    cases = list(palette_cases())
    cases += [(mode, None) for mode in (0x40000000, 0x80000002)]
    for mode, colors in cases:
        data = make_tim(mode, colors)
        expected = owned(
            (), ((TIM - 8, len(data) + 16), (symbols["ItemImage"] - 8, 44))
        )
        patch(expected, TIM, data)
        for machine in machines:
            for base, region in expected.items():
                put(machine, base, bytes(region))
        image, changed, _ = descriptor(
            peek(expected, symbols["ItemImage"], 28), data, TIM
        )
        patch(expected, TIM, changed)
        patch(expected, symbols["ItemImage"], bytes(image))
        for machine in machines:
            machine.events.clear()
            with gpu(machine, symbols=symbols) as calls:
                result = (
                    machine.checked_call(symbols["PrepareItemImage"], TIM) & 0xFFFFFFFF
                )
            if result != symbols["ItemImage"] or calls:
                raise ValueError(
                    "item image preparation uploaded data or returned the wrong descriptor"
                )
        verify(machines, expected)
    return len(cases)


def texture_images(variant):
    result = []
    for i in range(65):
        mode = (i + variant) % 3
        colors = [0, 1, 0x8000, 0x7FFF] * (64 if mode else 4) if mode < 2 else None
        if colors is not None and (i + variant) % 5 == 0:
            colors[-1] = 0xFFFF
        image = bytearray(make_tim(mode, colors, height=1 + i % 4))
        pixel = 8 + (struct.unpack_from("<I", image, 8)[0] if colors else 0)
        struct.pack_into(
            "<2H", image, pixel + 4, (i * 17 + 63) & 1023, (i * 23 + 250) & 511
        )
        result.append(bytes(image))
    return result


def reset_expected(expected, pool):
    half(expected, PENDING, 1)
    for i in range(32):
        half(expected, pool + i * STRIDE + 2, -1)
        word(expected, SLOTS + i * 4, pool + i * STRIDE)
    word(expected, LIST + 4, 0)
    word(expected, CURSOR, SLOTS)
    patch(expected, MARKERS, bytes(24))


def loading_case(
    machines,
    *,
    character=0,
    records=5,
    time=1,
    map_id=4,
    variant=0,
    relocated=False,
    sentinel=False,
    alias_mutation=False,
):
    expected = owned(
        (),
        (
            (BASE - 8, HEAP_SIZE + 16),
            (ITEM_IMAGE - 8, 0x970),
            (PAPER - 8, 56),
            (LAST_ALLOCATION - 8, 20),
            (STORAGE - 8, 32),
            (CONCEALMENT - 8, 48),
            (SEQUENCE - 8, 28),
            (DEFER - 8, 18),
            (IMAGE - 8, 44),
            (STARTS - 8, 82),
            (MARKERS - 8, 40),
            (EXPLORATION - 8, 64),
            (SAVE, 0x190),
            (COLORS - 8, 2064),
            (IDENTITY - 8, 48),
        ),
    )
    blocks = [
        (ARCHIVE, ARCHIVE_WORDS),
        (MAP_FILE, MAP_WORDS),
        *((p, MODEL_WORDS) for p in MODEL_FILES),
    ]
    for index, (pointer, size) in enumerate(blocks):
        next_header = blocks[index + 1][0] - 8 if index + 1 < len(blocks) else TAIL
        patch(expected, pointer - 8, struct.pack("<2I", next_header, size | 0x80000000))
    patch(expected, TAIL, struct.pack("<2I", 0, TAIL_WORDS))
    word(expected, LAST_ALLOCATION, MODEL_FILES[-1])
    word(expected, STORAGE, 0)
    word(expected, EXPLORED, EXPLORATION)
    word(expected, CONCEALMENT, 3)
    half(expected, CHARACTER, character)
    half(expected, SEQUENCE, -1 if records == 0 else (records - 1) * 10)
    half(expected, MAP, map_id)
    half(expected, DEFER, -1 if variant & 1 else 1)
    for hero in range(3):
        starts = [i * 10 if hero == character else 1000 + i * 10 for i in range(11)]
        if sentinel and records < 11:
            starts[records] = -1
            half(expected, SEQUENCE, 32767)
        patch(expected, STARTS + hero * 22, struct.pack("<11h", *starts))
    word(expected, SAVE + 0x78 + (character * 11 + records - 1) * 8, time)
    patch(expected, IDENTITY, IDENTITY_MATRIX)
    word(expected, COLORS, 0x12345678)
    images = texture_images(variant)
    archive, offsets = bundle(images, ARCHIVE, relocated)
    patch(expected, ARCHIVE, archive)
    map_image = make_tim(1, list(range(256)), height=3)
    patch(expected, MAP_FILE, map_image)
    for index, pointer in enumerate(MODEL_FILES):
        model = model_bytes((index * 17 - 201,))
        struct.pack_into(
            "<3h", model, 16, index * 31 - 127, index * 47 - 1500, 319 - index * 19
        )
        patch(expected, pointer, model)
    for machine in machines:
        for base, region in expected.items():
            put(machine, base, bytes(region))

    events, uploads = [("file", ITEM_DIRECTORY + b"item.arc")], []
    word(expected, ARCHIVE, 0x80000041)
    image = peek(expected, IMAGE, 28)
    changed_images = []
    for offset, data in zip(offsets, images, strict=True):
        at = ARCHIVE + offset
        word(expected, ARCHIVE + 4 + len(changed_images) * 4, at)
        image, changed, submissions = descriptor(image, data, at)
        patch(expected, at, changed)
        changed_images.append(changed)
        events.append(("upload", at))
        uploads += submissions
    uploads.append((DRAW_SYNC, 0, bytes(2)))
    events.append(("free", ARCHIVE))
    item_image = peek(expected, ITEM_IMAGE, 28)
    for index, entry, target, blend in TEXTURES:
        at = ARCHIVE + offsets[index]
        item_image, _, _ = descriptor(item_image, changed_images[index], at)
        events += [("prepare", at, 0), (entry, target, ITEM_IMAGE, blend)]
        patch(
            expected,
            target,
            template(peek(expected, target, SIZES[entry]), entry, item_image, blend),
        )
    patch(expected, ITEM_IMAGE, bytes(item_image))
    patch(expected, PAPER + 4, bytes((64, 96, 64)))
    events.append(("free", ARCHIVE))
    capacity, following = ARCHIVE_WORDS, MAP_FILE - 8
    if map_id:
        events += [
            ("file", f"o:\\cdimage\\game\\stage\\map{map_id}\\map.tim".encode()),
            ("upload", MAP_FILE),
            ("free", MAP_FILE),
        ]
        image, changed, submissions = descriptor(image, map_image, MAP_FILE)
        patch(expected, MAP_FILE, changed)
        uploads += submissions + [(DRAW_SYNC, 0, bytes(2))]
        word(expected, MAP_FILE - 4, MAP_WORDS)
        capacity += MAP_WORDS + 2
        following = MODEL_FILES[0] - 8
    patch(expected, IMAGE, bytes(image))
    half(expected, DEFER, 0)
    patch(expected, EXPLORATION, bytes(48))
    word(expected, REVEALED, int(1 <= time < 59999))

    cursor = BASE

    def allocate(size):
        nonlocal cursor, capacity
        pointer = cursor + 8
        next_header = pointer + size
        patch(
            expected, cursor, struct.pack("<2I", next_header, 0x80000000 | (size // 4))
        )
        capacity -= size // 4 + 2
        patch(expected, next_header, struct.pack("<2I", following, capacity))
        cursor = next_header
        word(expected, LAST_ALLOCATION, pointer)
        events.append(("allocate", size))
        return pointer

    pool = allocate(32 * STRIDE)
    word(expected, STORAGE, pool)
    addresses = {}
    for index, ((kind, name), pointer) in enumerate(
        zip(MODEL_ORDER, MODEL_FILES, strict=True)
    ):
        events += [
            ("file", ITEM_DIRECTORY + name.encode() + b".mdl"),
            ("model", pointer),
        ]
        model = allocate(180)
        expect_model(expected, model, pointer)
        addresses[kind] = model
        if index == 0:
            for slot in range(32):
                word(expected, MODELS + slot * 4, model)
        word(expected, MODELS + kind * 4, model)
    if alias_mutation:
        addresses[22] = 0x80123450
        word(expected, MODELS + 22 * 4, addresses[22])
    word(expected, MODELS + 9 * 4, addresses[22])
    word(expected, MODELS + 12 * 4, addresses[7])
    word(expected, CONCEALMENT, 0)
    for index in range(4):
        half(expected, NOTIFICATIONS + index * 4, -1)
    reset_expected(expected, pool)
    events.append(("reset", pool))

    paths = {ITEM_DIRECTORY + b"item.arc": ARCHIVE}
    paths.update(
        {
            ITEM_DIRECTORY + name.encode() + b".mdl": at
            for (_, name), at in zip(MODEL_ORDER, MODEL_FILES, strict=True)
        }
    )

    def file_data(machine, at):
        path = get(machine, at, 128).split(b"\0", 1)[0]
        if (
            path == f"o:\\cdimage\\game\\stage\\map{map_id}\\map.tim".encode()
            and map_id
        ):
            return MAP_FILE
        if alias_mutation and path == ITEM_DIRECTORY + b"nigiri.mdl":
            put(machine, MODELS + 22 * 4, struct.pack("<I", addresses[22]))
        return paths[path]

    layout = [(32 * STRIDE // 4, True), *[(45, True)] * 22, (capacity, False)]
    if not map_id:
        layout.append((MAP_WORDS, True))
    layout += [(MODEL_WORDS, True)] * 22 + [(TAIL_WORDS, False)]
    for machine in machines:
        machine.events.clear()
        with gpu(machine, file_data) as calls:
            machine.checked_call(INIT)
        actual_uploads = [call for call in calls if call[0] != LOAD_FILE]
        if machine.events != events:
            first = next(
                (i for i, (a, b) in enumerate(zip(machine.events, events)) if a != b),
                min(len(machine.events), len(events)),
            )
            raise ValueError(
                f"item resource call order differs at {first}: {machine.events[first : first + 3]} != {events[first : first + 3]}"
            )
        if actual_uploads != uploads:
            raise ValueError("item texture uploads or sync order differ")
        expect_layout(machine, layout)
    verify(machines, expected)

    # Teardown resets live links and handlers while retaining allocations and payload.
    word(expected, LIST + 4, pool, machines)
    word(expected, CURSOR, SLOTS + 28, machines)
    half(expected, pool + 2, 17, machines)
    word(expected, MARKERS, pool + 8, machines)
    reset_expected(expected, pool)
    for machine in machines:
        machine.events.clear()
        with gpu(machine) as calls:
            machine.checked_call(FREE)
        if machine.events != [("reset", pool)] or calls:
            raise ValueError("mission item teardown freed or reloaded resources")
        expect_layout(machine, layout)
    verify(machines, expected)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before item resource checks")
    addresses = {}
    for line in (ROOT / "reference/game-functions.tsv").read_text().splitlines():
        if line and not line.startswith("#"):
            at, _, name, *_ = line.split("\t")
            addresses[name] = int(at, 16)
    wanted = {
        "InitMissionItems",
        "PrepareItemImage",
        "valloc",
        "RelocatePointerBundle",
        "LoadTimImage",
        "LoadTimBundle",
        "InitEffectSprite",
        "ResetItems",
        "CreateModelInstance",
        "InitModelPart",
        "UpdateModelPart",
    }
    code, routes = [], []
    for unit in json.loads((ROOT / "config/units.json").read_text())["game.exe"]:
        if not wanted.intersection(unit["functions"]):
            continue
        at = 0x80180000 + len(code) * 0x2000
        compiled = compile_fixture(
            ROOT / unit["source"], at, unit.get("gp_externs", ())
        )
        if len(compiled) > 0x2000 or at + len(compiled) > 0x801F0000:
            raise ValueError("independent item code exceeds its fixture reservation")
        base = int(unit["start"], 0) + 0x80011800
        routes += [
            (addresses[name], at + addresses[name] - base) for name in unit["functions"]
        ]
        code.append((at, compiled))
    machines = [
        ItemResourceMachine(original),
        ItemResourceMachine(rebuilt),
        ItemResourceMachine(rebuilt, routes),
    ]
    for at, compiled in code:
        put(machines[2], at, compiled)
    print(
        f"Item image preparation: {check_images(machines)} cases pass retail/rebuilt/independent C",
        flush=True,
    )
    count = 0
    for records, time in itertools.product(
        (0, 1, 5, 11), (-2147483648, -1, 0, 1, 59998, 59999, 60000, 2147483647)
    ):
        loading_case(
            machines,
            character=count % 3,
            records=records,
            time=time,
            map_id=0 if count % 4 == 0 else 23,
            variant=count % 3,
            relocated=bool(count & 1),
        )
        count += 1
    for map_id in (-32768, -1, 1, 32767):
        loading_case(
            machines, character=2, records=3, time=1234, map_id=map_id, sentinel=True
        )
        count += 1
    loading_case(machines, alias_mutation=True)
    count += 1
    print(
        f"Mission item resources: {count} full initialization/teardown pairs pass with actual allocator, textures, models and pool reset",
        flush=True,
    )


if __name__ == "__main__":
    main()
