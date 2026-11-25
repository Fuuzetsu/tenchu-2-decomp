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
from check_effect_resources import (
    FLAT,
    SPRITE,
    MAIN_SYMBOLS as EFFECT_SYMBOLS,
    template,
    template_sizes,
)
from check_geometry import ROOT, SQRT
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
    MAIN_SYMBOLS as POOL_SYMBOLS,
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
from check_trial_surfaces import extend_region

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
ITEM_DIRECTORY = b"o:\\cdimage\\game\\item\\"


MAIN_SYMBOLS = {
    **GRAPHICS_SYMBOLS,
    **EFFECT_SYMBOLS,
    **POOL_SYMBOLS,
    "PrepareItemImage": PREPARE,
    "InitMissionItems": INIT,
    "FreeMissionItems": FREE,
    "ItemImage": ITEM_IMAGE,
    "ItemModels": MODELS,
    "ItemNotifications": NOTIFICATIONS,
    "ItemIcons": ICONS,
    "PaperQuad": PAPER,
    "MapExplorationBits": EXPLORED,
    "MissionMapRevealed": REVEALED,
    "ConcealmentMode": CONCEALMENT,
    "CurrentSequence": SEQUENCE,
    "CurrentCharacter": CHARACTER,
    "CurrentMap": MAP,
    "MissionSequenceStarts": STARTS,
    "MemoryBase": BASE,
    "LastAllocation": LAST_ALLOCATION,
    "ItemStorage": STORAGE,
    "ItemFreeCursor": CURSOR,
    "ItemList": LIST,
    "ItemFreeSlots": SLOTS,
    "ItemResetPending": PENDING,
    "ItemMarkerPositions": MARKERS,
    "DeferImageSync": DEFER,
    "LoadedImage": IMAGE,
    "ModelColorTables": COLORS,
    "IdentityMatrix": IDENTITY,
    "InitEffectSprite": SPRITE,
    "InitEffectFlatQuad": FLAT,
    "LoadTimImage": LOAD_TIM,
    "LoadFile": LOAD_FILE,
    "valloc": ALLOCATE,
    "vfree": RELEASE,
    "CreateModelInstance": CREATE,
    "ResetItems": RESET,
    "DrawSync": DRAW_SYNC,
    "SquareRoot0": SQRT,
    "ColoredRiceModels": MODELS + 32 * 4,
    "HudPlayerFrame": 0x800C6BD0,
    "HudAwarenessIcons": 0x800C6A80,
    "HudPlayerFill": 0x800C6B68,
    "HudEnemyFrame": 0x800C6BF8,
    "HudEnemyFill": 0x800C6B90,
}

TRIAL_MODEL_ORDER = MODEL_ORDER[:12] + (
    (1, "miisyo"),
    (7, "maki1"),
    (8, "maki2"),
    (9, "maki3"),
)


def textures(symbols, campaign):
    sprite, flat = symbols["InitEffectSprite"], symbols["InitEffectFlatQuad"]
    icons = symbols["ItemIcons"]
    result = [
        *((i + 42, sprite, icons + i * 36, 0) for i in range(21)),
        (63, sprite, icons + 21 * 36, 5),
        (34, sprite, symbols["HudPlayerFrame"], 0),
        *((36 + i, sprite, symbols["HudAwarenessIcons"] + i * 36, 5) for i in range(4)),
        (40, sprite, symbols["HudPlayerFill"], 0),
        (35, sprite, symbols["HudEnemyFrame"], 0),
        (41, sprite, symbols["HudEnemyFill"], 0),
        (64, flat, symbols["PaperQuad"], 5),
    ]
    if not campaign:
        result += [
            (index, sprite, icons + slot * 36, 0)
            for index, slot in ((77, 1), (75, 7), (74, 8), (76, 9))
        ]
    return result


class ItemResourceMachine(ThinkingMachine):
    def __init__(
        self,
        image,
        routes=(),
        *,
        symbols=MAIN_SYMBOLS,
        gp=0x8008E464,
        sources=(),
        draft=None,
    ):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols = symbols
        self.events = []
        self.redirects = dict(routes)
        for address, contents, entries in sources:
            self.load_source(address, contents, entries)
            self.redirects.update(
                (entry, address + offset) for entry, offset in entries
            )
        if draft is not None:
            self.load_source(0x810F0000, draft)
            self.redirects[symbols["InitMissionItems"]] = 0x810F0000
        self.canonical = {target: entry for entry, target in self.redirects.items()}
        for entry in self.redirects:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        for name in (
            "PrepareItemImage",
            "LoadTimImage",
            "LoadFile",
            "valloc",
            "vfree",
            "CreateModelInstance",
            "InitEffectSprite",
            "InitEffectFlatQuad",
            "ResetItems",
        ):
            entry = symbols[name]
            at = self.redirects.get(entry, entry)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def call(self, entry, *args, instruction_limit=100000):
        return super().call(
            entry,
            *args,
            instruction_limit=1000000
            if entry == self.symbols["InitMissionItems"]
            else instruction_limit,
        )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def observe(self, cpu, address, size, data):
        address = self.canonical.get(address, address)
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if address == self.symbols["LoadFile"]:
            event = ("file", get(self, args[0], 128).split(b"\0", 1)[0])
        elif address == self.symbols["PrepareItemImage"]:
            event = (
                "prepare",
                args[0],
                read(self, self.symbols["MemoryBase"] + 4, "<I")[0] >> 31,
            )
        elif address in (
            self.symbols["InitEffectSprite"],
            self.symbols["InitEffectFlatQuad"],
        ):
            event = (address, *args)
        elif address == self.symbols["ResetItems"]:
            event = ("reset", read(self, self.symbols["ItemStorage"], "<I")[0])
        else:
            name = {
                self.symbols["LoadTimImage"]: "upload",
                self.symbols["valloc"]: "allocate",
                self.symbols["vfree"]: "free",
                self.symbols["CreateModelInstance"]: "model",
            }[address]
            event = (name, args[0])
        self.events.append(event)


def descriptor(before, image, address, symbols=MAIN_SYMBOLS):
    changed, uploads, pixel = expected_uploads(image, symbols)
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
            peek(expected, symbols["ItemImage"], 28), data, TIM, symbols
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


def texture_images(variant, count=65):
    result = []
    for i in range(count):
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


def reset_expected(expected, pool, symbols=MAIN_SYMBOLS):
    half(expected, symbols["ItemResetPending"], 1)
    for i in range(32):
        half(expected, pool + i * STRIDE + 2, -1)
        word(expected, symbols["ItemFreeSlots"] + i * 4, pool + i * STRIDE)
    word(expected, symbols["ItemList"] + 4, 0)
    word(expected, symbols["ItemFreeCursor"], symbols["ItemFreeSlots"])
    patch(expected, symbols["ItemMarkerPositions"], bytes(24))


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
    symbols=MAIN_SYMBOLS,
    campaign=True,
):
    model_order = MODEL_ORDER if campaign else TRIAL_MODEL_ORDER
    archive_address = symbols["MemoryBase"] + 8
    map_file = archive_address + (ARCHIVE_WORDS + 2) * 4
    model_files = tuple(
        map_file + (MAP_WORDS + 2) * 4 + i * 72 for i in range(len(model_order))
    )
    tail = model_files[-1] + MODEL_WORDS * 4
    sizes = template_sizes(symbols)
    regions = (
        (symbols["MemoryBase"] - 8, HEAP_SIZE + 16),
        (symbols["ItemImage"] - 8, 0xB20),
        (symbols["PaperQuad"] - 8, 56),
        (symbols["LastAllocation"] - 8, 20),
        (symbols["ItemStorage"] - 8, 32),
        (symbols["ConcealmentMode"] - 8, 48),
        (symbols["DeferImageSync"] - 8, 18),
        (symbols["LoadedImage"] - 8, 44),
        (symbols["ItemMarkerPositions"] - 8, 40),
        (EXPLORATION - 8, 64),
        (SAVE, 0x190),
        (symbols["ModelColorTables"] - 8, 2064),
        (symbols["IdentityMatrix"] - 8, 48),
    )
    if campaign:
        regions += (
            (symbols["CurrentSequence"] - 8, 28),
            (symbols["MissionSequenceStarts"] - 8, 82),
        )
    expected = {}
    for base, size in regions:
        extend_region((), expected, base, size)
    blocks = [
        (archive_address, ARCHIVE_WORDS),
        (map_file, MAP_WORDS),
        *((p, MODEL_WORDS) for p in model_files),
    ]
    for index, (pointer, size) in enumerate(blocks):
        next_header = blocks[index + 1][0] - 8 if index + 1 < len(blocks) else tail
        patch(expected, pointer - 8, struct.pack("<2I", next_header, size | 0x80000000))
    patch(expected, tail, struct.pack("<2I", 0, TAIL_WORDS))
    word(expected, symbols["LastAllocation"], model_files[-1])
    word(expected, symbols["ItemStorage"], 0)
    word(expected, symbols["ConcealmentMode"], 3)
    half(expected, symbols["DeferImageSync"], -1 if variant & 1 else 1)
    if campaign:
        word(expected, symbols["MapExplorationBits"], EXPLORATION)
        half(expected, symbols["CurrentCharacter"], character)
        half(
            expected,
            symbols["CurrentSequence"],
            -1 if records == 0 else (records - 1) * 10,
        )
        half(expected, symbols["CurrentMap"], map_id)
        for hero in range(3):
            starts = [i * 10 if hero == character else 1000 + i * 10 for i in range(11)]
            if sentinel and records < 11:
                starts[records] = -1
                half(expected, symbols["CurrentSequence"], 32767)
            patch(
                expected,
                symbols["MissionSequenceStarts"] + hero * 22,
                struct.pack("<11h", *starts),
            )
        word(expected, SAVE + 0x78 + (character * 11 + records - 1) * 8, time)
    patch(expected, symbols["IdentityMatrix"], IDENTITY_MATRIX)
    word(expected, symbols["ModelColorTables"], 0x12345678)
    images = texture_images(variant, 65 if campaign else 78)
    archive, offsets = bundle(images, archive_address, relocated)
    patch(expected, archive_address, archive)
    map_image = make_tim(1, list(range(256)), height=3)
    patch(expected, map_file, map_image)
    for index, pointer in enumerate(model_files):
        model = model_bytes((index * 17 - 201,))
        struct.pack_into(
            "<3h", model, 16, index * 31 - 127, index * 47 - 1500, 319 - index * 19
        )
        patch(expected, pointer, model)
    for machine in machines:
        for base, region in expected.items():
            put(machine, base, bytes(region))

    events, uploads = [("file", ITEM_DIRECTORY + b"item.arc")], []
    word(expected, archive_address, 0x80000000 | len(images))
    image = peek(expected, symbols["LoadedImage"], 28)
    changed_images = []
    for offset, data in zip(offsets, images, strict=True):
        at = archive_address + offset
        word(expected, archive_address + 4 + len(changed_images) * 4, at)
        image, changed, submissions = descriptor(image, data, at, symbols)
        patch(expected, at, changed)
        changed_images.append(changed)
        events.append(("upload", at))
        uploads += submissions
    uploads.append((symbols["DrawSync"], 0, bytes(2)))
    events.append(("free", archive_address))
    item_image = peek(expected, symbols["ItemImage"], 28)
    for index, entry, target, blend in textures(symbols, campaign):
        at = archive_address + offsets[index]
        item_image, _, _ = descriptor(item_image, changed_images[index], at, symbols)
        events += [("prepare", at, 0), (entry, target, symbols["ItemImage"], blend)]
        patch(
            expected,
            target,
            template(
                peek(expected, target, sizes[entry]), entry, item_image, blend, symbols
            ),
        )
    patch(expected, symbols["ItemImage"], bytes(item_image))
    patch(expected, symbols["PaperQuad"] + 4, bytes((64, 96, 64)))
    events.append(("free", archive_address))
    capacity, following = ARCHIVE_WORDS, map_file - 8
    if campaign and map_id:
        events += [
            ("file", f"o:\\cdimage\\game\\stage\\map{map_id}\\map.tim".encode()),
            ("upload", map_file),
            ("free", map_file),
        ]
        image, changed, submissions = descriptor(image, map_image, map_file, symbols)
        patch(expected, map_file, changed)
        uploads += submissions + [(symbols["DrawSync"], 0, bytes(2))]
        word(expected, map_file - 4, MAP_WORDS)
        capacity += MAP_WORDS + 2
        following = model_files[0] - 8
    patch(expected, symbols["LoadedImage"], bytes(image))
    half(expected, symbols["DeferImageSync"], 0)
    if campaign:
        patch(expected, EXPLORATION, bytes(48))
        word(expected, symbols["MissionMapRevealed"], int(1 <= time < 59999))

    cursor = symbols["MemoryBase"]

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
        word(expected, symbols["LastAllocation"], pointer)
        events.append(("allocate", size))
        return pointer

    pool = allocate(32 * STRIDE)
    word(expected, symbols["ItemStorage"], pool)

    def model_slot(kind):
        return (
            symbols["ItemModels"] + kind * 4
            if kind < 32
            else symbols["ColoredRiceModels"] + (kind - 32) * 4
        )

    addresses = {}
    for index, ((kind, name), pointer) in enumerate(
        zip(model_order, model_files, strict=True)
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
                word(expected, symbols["ItemModels"] + slot * 4, model)
        word(expected, model_slot(kind), model)
    if alias_mutation:
        addresses[22] = 0x80123450
        word(expected, symbols["ItemModels"] + 22 * 4, addresses[22])
    if campaign:
        word(expected, symbols["ItemModels"] + 9 * 4, addresses[22])
        word(expected, symbols["ItemModels"] + 12 * 4, addresses[7])
    else:
        patch(expected, symbols["TrialItemCarriers"], bytes(16))
    word(expected, symbols["ConcealmentMode"], 0)
    for index in range(4):
        half(expected, symbols["ItemNotifications"] + index * 4, -1)
    reset_expected(expected, pool, symbols)
    events.append(("reset", pool))

    paths = {ITEM_DIRECTORY + b"item.arc": archive_address}
    paths.update(
        {
            ITEM_DIRECTORY + name.encode() + b".mdl": at
            for (_, name), at in zip(model_order, model_files, strict=True)
        }
    )

    def file_data(machine, at):
        path = get(machine, at, 128).split(b"\0", 1)[0]
        if (
            path == f"o:\\cdimage\\game\\stage\\map{map_id}\\map.tim".encode()
            and campaign
            and map_id
        ):
            return map_file
        if (
            alias_mutation
            and path == ITEM_DIRECTORY + model_order[-1][1].encode() + b".mdl"
        ):
            put(
                machine,
                symbols["ItemModels"] + 22 * 4,
                struct.pack("<I", addresses[22]),
            )
        return paths[path]

    layout = [
        (32 * STRIDE // 4, True),
        *[(45, True)] * len(model_order),
        (capacity, False),
    ]
    if not campaign or not map_id:
        layout.append((MAP_WORDS, True))
    layout += [(MODEL_WORDS, True)] * len(model_order) + [(TAIL_WORDS, False)]
    for machine in machines:
        machine.events.clear()
        with gpu(machine, file_data, symbols=symbols) as calls:
            machine.checked_call(symbols["InitMissionItems"])
        actual_uploads = [call for call in calls if call[0] != symbols["LoadFile"]]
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
        expect_layout(machine, layout, symbols)
    verify(machines, expected)

    # Teardown resets live links and handlers while retaining allocations and payload.
    word(expected, symbols["ItemList"] + 4, pool, machines)
    word(expected, symbols["ItemFreeCursor"], symbols["ItemFreeSlots"] + 28, machines)
    half(expected, pool + 2, 17, machines)
    word(expected, symbols["ItemMarkerPositions"], pool + 8, machines)
    reset_expected(expected, pool, symbols)
    for machine in machines:
        machine.events.clear()
        with gpu(machine, symbols=symbols) as calls:
            machine.checked_call(symbols["FreeMissionItems"])
        if machine.events != [("reset", pool)] or calls:
            raise ValueError("mission item teardown freed or reloaded resources")
        expect_layout(machine, layout, symbols)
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
