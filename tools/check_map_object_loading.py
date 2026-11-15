#!/usr/bin/env python3
"""Check complete object loading with owned layouts, models and texture archives.

String formatting, bundle relocation, TIM parsing, sprite setup, model creation,
heap allocation/free, RNG and scalar trigonometry execute. The existing graphics
fixture supplies file acquisition and GPU uploads/sync. This establishes CPU
resource/state behavior, not disc transport, rendered output or ordinary play.
"""

import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_idle import next_random
from check_actor_setup import read
from check_actor_thinking import RANDOM, SEED, ThinkingMachine
from check_effect_pool import patch, verify, word
from check_effect_resources import SPRITE, archive_bytes, template
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import (
    DEFER,
    DRAW_SYNC,
    IMAGE,
    LOAD_FILE,
    LOAD_TIM,
    expected_uploads,
    get,
    gpu,
    put,
)
from check_map_loading import CELL_Y, CELL_Z
from check_map_models import (
    CELLS_POINTER,
    ORIGIN_X,
    ORIGIN_Y,
    ORIGIN_Z,
    expect_model,
    owned,
)
from check_map_objects import (
    ACTIONS,
    COUNT,
    DIMENSIONS,
    DYNAMIC,
    FLAME,
    MODELS,
    PREVIOUS,
    STATIC,
    number,
)
from check_map_resources import SEQUENCE
from check_memory import ALLOCATE, BASE, LAST_ALLOCATION, RELEASE, expect_layout
from check_models import COLORS, CREATE
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

INIT, RELOCATE, FREE_BUNDLE, DRAFT = 0x8004CE78, 0x80015B24, 0x80015B8C, 0x801A0000
ALTERNATE, DYNAMIC_COUNT, STATIC_COUNT, ACTION_COUNT = (
    0x8008EB7A,
    0x8008EB8A,
    0x8008EB8C,
    0x8008EB8E,
)
EFFECT_WORDS, LAYOUT_WORDS, MODEL_WORDS = 4096, 1024, 4096
EFFECTS = BASE + 8
LAYOUT = EFFECTS + (EFFECT_WORDS + 2) * 4
MODEL_FILE = LAYOUT + (LAYOUT_WORDS + 2) * 4
END = MODEL_FILE + (MODEL_WORDS + 2) * 4
CELLS, OLD_BOUNDS, OLD_MODELS = 0x80170008, 0x80190008, 0x80191008
DIRECTORY = b"o:\\cdimage\\game\\stage\\"
SPRITES = (
    (0x800C6238, 5),
    (0x800C615C, 7),
    (0x800C61A4, 7),
    (0x800C6138, 7),
    (0x800C6180, 7),
    (0x800C6210, 5),
    (0x800C61EC, 5),
    (0x800C61C8, 5),
)
GP_NAMES = (
    "PreviousMapFlameCollision",
    "MapObjectModelCount",
    "MapDynamicObjectCount",
    "MapStaticObjectCount",
    "MapObjectActionCount",
    "MapObjectDimensions",
    "MapDynamicObjects",
    "MapStaticObjects",
    "MapObjectActions",
    "MapObjectModels",
)


class ObjectLoadingMachine(ThinkingMachine):
    def __init__(self, image, draft=None):
        super().__init__(image)
        self.events, self.files, self.mutations = [], [], {}
        self.loaded, self.sines, self.cosines = 0, 0, 0
        if draft is not None:
            put(self, DRAFT, draft)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.redirect, begin=INIT, end=INIT)
        for entry in (
            RELOCATE,
            FREE_BUNDLE,
            LOAD_TIM,
            SPRITE,
            CREATE,
            ALLOCATE,
            RELEASE,
            RANDOM,
            SIN,
            COS,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, DRAFT)

    def call(self, address, *args, instruction_limit=100000):
        return super().call(address, *args, instruction_limit=2000000)

    def change(self, event):
        for address, contents in self.mutations.get(event, ()):
            put(self, address, contents)

    def observe(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if address in (SIN, COS):
            caller = cpu.reg_read(mips.UC_MIPS_REG_RA)
            if not (INIT <= caller < INIT + 4136 or DRAFT <= caller < DRAFT + 65536):
                return
            index = self.sines if address == SIN else self.cosines
            pointer = read(self, DYNAMIC, "<I")[0] + index * 120
            event = (
                "sin" if address == SIN else "cos",
                signed(args[0]),
                read(self, pointer + 24, "<3i"),
            )
            if address == SIN:
                self.sines += 1
            else:
                self.cosines += 1
            self.change((address, index))
        elif address == RANDOM:
            event = (RANDOM, read(self, SEED, "<I")[0])
        else:
            event = (address, *(args if address == SPRITE else args[:1]))
        self.events.append(event)

    def load(self, machine, path):
        if machine is not self or self.loaded >= len(self.files):
            raise ValueError("unexpected object file request")
        name, pointer = self.files[self.loaded]
        actual = get(self, path, 80).split(b"\0", 1)[0]
        if actual != name:
            raise ValueError(f"object file differs: {actual!r} != {name!r}")
        self.events.append((LOAD_FILE, name))
        self.change((LOAD_FILE, self.loaded))
        self.loaded += 1
        return pointer


def bundle(items, base, relocated=False):
    data = bytearray(4 + len(items) * 4)
    struct.pack_into("<I", data, 0, len(items) | (0x80000000 if relocated else 0))
    offsets = []
    for index, item in enumerate(items):
        offset = len(data)
        offsets.append(offset)
        struct.pack_into(
            "<I", data, 4 + index * 4, base + offset if relocated else offset - 4
        )
        data += item
        data += bytes(-len(data) % 4)
    return data, offsets


def model_bytes(ys, count=None):
    data = bytearray(32 + max(len(ys), 1) * 8)
    struct.pack_into(
        "<I4hI4hII",
        data,
        0,
        0x12345678,
        0,
        1,
        len(ys) if count is None else count,
        0,
        32,
        13,
        -27,
        51,
        -1,
        123,
        32,
    )
    for index, y in enumerate(ys):
        struct.pack_into("<4h", data, 32 + index * 8, 37, y, -61, 73)
    return data


def variant(map_id, sequence, alternate):
    if alternate:
        if map_id == 0:
            return "e2" if sequence in (17, 117) else "e"
        return (
            "e"
            if map_id in (2, 4, 8, 11, 13, 15, 17, 18)
            or (map_id == 5 and sequence == 120)
            else ""
        )
    choices = {
        23: {92: "2", 94: "2", 96: "2", 243: "e", 245: "e"},
        8: {28: "2", 30: "2", 128: "e2"},
    }
    return choices.get(map_id, dict.fromkeys((47, 58, 64, 72, 74, 79, 144), "2")).get(
        sequence, ""
    )


def loading_case(
    machines,
    trigonometry,
    *,
    map_id=4,
    sequence=0,
    alternate=0,
    model_count=3,
    archive_count=None,
    vertex_sets=((-32768, 32767), (-8, 3, 1), ()),
    vertex_count=None,
    static_rows=(),
    dynamic_rows=(),
    action_rows=(),
    bounds=(
        (317, -900, -711, 99, 120, 160),
        (-32768, 32767, 32767, -1, -2, -3),
        (0, 0, 0, 0, 0, 0),
    ),
    origin=(-32, 48, -32),
    cells=(7, 5),
    blocked="mixed",
    seed=0,
    deferred=0,
    textures=0,
    relocated=False,
    file_changes=None,
    twist=False,
):
    raw_map, map_id = map_id, short(map_id)
    archive_count = max(model_count, 0) if archive_count is None else archive_count
    changes = dict(file_changes or {})
    expected = owned(
        (),
        (
            (BASE - 8, END - BASE + 16),
            (LAST_ALLOCATION - 8, 20),
            (0x8008EB30, 144),
            (PREVIOUS - 8, 32),
            (SEQUENCE - 8, 18),
            (SEED - 8, 20),
            (0x800C6130, 0x198),
            (IMAGE - 8, 44),
            (DEFER - 8, 18),
            (COLORS - 8, 2064),
            (CELLS - 65536 - 8, 131088),
            (OLD_BOUNDS - 8, 64),
            (OLD_MODELS - 8, 32),
        ),
    )
    for base, next_block, words in (
        (BASE, LAYOUT - 8, EFFECT_WORDS),
        (LAYOUT - 8, MODEL_FILE - 8, LAYOUT_WORDS),
        (MODEL_FILE - 8, 0, MODEL_WORDS),
    ):
        patch(expected, base, struct.pack("<2I", next_block, words | 0x80000000))
    word(expected, LAST_ALLOCATION, EFFECTS)
    patch(expected, PREVIOUS + 4, b"%s\0\0map.osd\0")
    word(expected, DIMENSIONS, OLD_BOUNDS)
    word(expected, MODELS, OLD_MODELS)
    word(expected, CELLS_POINTER, CELLS)
    word(expected, SEED, seed)
    half(expected, SEQUENCE, sequence)
    half(expected, ALTERNATE, alternate)
    half(expected, DEFER, deferred)
    for address, value in zip((ORIGIN_X, ORIGIN_Y, ORIGIN_Z), origin, strict=True):
        half(expected, address, value)
    for address, value in zip((CELL_Y, CELL_Z), cells, strict=True):
        half(expected, address, value)
    flags = [
        (index * 13 & 0x7FFF)
        | (0x8000 if blocked == "all" or (blocked == "mixed" and index % 3 == 0) else 0)
        for index in range(-32768, 32768)
    ]
    patch(expected, CELLS - 65536, struct.pack("<65536H", *flags))
    bounds_bytes = b"".join(struct.pack("<6h", *row) for row in bounds)
    patch(expected, OLD_BOUNDS, bounds_bytes)
    _, _, images = archive_bytes(textures)
    effect_data, effect_offsets = bundle(images[:8], EFFECTS, relocated)
    patch(expected, EFFECTS, effect_data)
    models, model_offsets = bundle(
        [
            model_bytes(vertex_sets[index], vertex_count)
            for index in range(archive_count)
        ],
        MODEL_FILE,
        relocated,
    )
    patch(expected, MODEL_FILE, models)
    header = (
        len(static_rows),
        len(dynamic_rows),
        len(action_rows),
        model_count,
        234,
        -567,
    )
    layout = struct.pack("<6h", *header)
    layout += bounds_bytes[: max(model_count, 0) * 12]
    layout += b"".join(
        struct.pack("<6h", *row) for row in (*static_rows, *dynamic_rows, *action_rows)
    )
    patch(expected, LAYOUT, layout)
    for machine in machines:
        for base, data in expected.items():
            put(machine, base, bytes(data))
        machine.events.clear()
        machine.random.clear()
        machine.loaded = machine.sines = machine.cosines = 0
        machine.mutations = changes
    events, uploads, files, randoms = [], [], [], []

    def change(event):
        for address, data in changes.get(event, ()):
            patch(expected, address, data)

    def load(name, pointer):
        index = len(files)
        files.append((name, pointer))
        events.append((LOAD_FILE, name))
        change((LOAD_FILE, index))
        uploads.append((LOAD_FILE, name))

    load(DIRECTORY + b"objectef.arc", EFFECTS)
    events.append((RELOCATE, EFFECTS))
    word(expected, EFFECTS, 0x80000008)
    descriptor = bytearray(peek(expected, IMAGE, 28))
    for index, ((destination, blend), offset) in enumerate(
        zip(SPRITES, effect_offsets, strict=True)
    ):
        pointer = EFFECTS + offset
        word(expected, EFFECTS + 4 + index * 4, pointer)
        events.append((LOAD_TIM, pointer))
        changed, submissions, pixel_at = expected_uploads(images[index])
        patch(expected, pointer, bytes(changed))
        uploads.extend(submissions)
        if number(expected, DEFER, "<h") == 0:
            uploads.append((DRAW_SYNC, 0, bytes(2)))
        mode = struct.unpack_from("<I", changed, 4)[0]
        struct.pack_into("<I", descriptor, 0, mode & 3)
        descriptor[4:12] = changed[pixel_at + 4 : pixel_at + 12]
        struct.pack_into("<I", descriptor, 12, pointer + pixel_at + 12)
        if mode & 8:
            descriptor[16:24] = changed[12:20]
            struct.pack_into("<I", descriptor, 24, pointer + 20)
        events.append((SPRITE, destination, IMAGE, blend))
        patch(
            expected,
            destination,
            template(peek(expected, destination, 36), SPRITE, descriptor, blend),
        )
    patch(expected, IMAGE, bytes(descriptor))
    events.extend(((FREE_BUNDLE, EFFECTS), (RELEASE, EFFECTS)))
    word(expected, BASE + 4, EFFECT_WORDS)
    directory = DIRECTORY + f"map{map_id}\\".encode()

    def resource(archive=False):
        choice = variant(
            map_id, number(expected, SEQUENCE, "<h"), number(expected, ALTERNATE, "<h")
        )
        return (
            directory
            + (
                f"mapOBJ{choice}.arc"
                if archive
                else f"map{'_' if choice.startswith('e') else ''}{choice}.osd"
            ).encode()
        )

    load(resource(), LAYOUT)
    for address, count in zip(
        (STATIC_COUNT, DYNAMIC_COUNT, ACTION_COUNT, COUNT), header[:4], strict=True
    ):
        half(expected, address, count)
    allocation = BASE
    allocated_blocks = []

    def allocate(size):
        nonlocal allocation
        events.append((ALLOCATE, size))
        pointer = allocation + 8
        next_block = pointer + size
        patch(
            expected, allocation, struct.pack("<2I", next_block, 0x80000000 | size // 4)
        )
        patch(
            expected,
            next_block,
            struct.pack("<2I", LAYOUT - 8, (LAYOUT - next_block) // 4 - 4),
        )
        word(expected, LAST_ALLOCATION, pointer)
        allocated_blocks.append((size // 4, True))
        allocation = next_block
        return pointer

    if model_count > 0:
        table = allocate(model_count * 4)
        word(expected, MODELS, table)
        load(resource(True), MODEL_FILE)
        events.append((RELOCATE, MODEL_FILE))
        word(expected, MODEL_FILE, archive_count | 0x80000000)
        for index, offset in enumerate(model_offsets):
            pointer = MODEL_FILE + offset
            word(expected, MODEL_FILE + 4 + index * 4, pointer)
            events.append((CREATE, pointer))
            model = allocate(180)
            expect_model(expected, model, pointer)
            word(expected, table + index * 4, model)
            ys = (
                vertex_sets[index]
                if vertex_count is None
                else vertex_sets[index][: max(vertex_count, 0)]
            )
            word(
                expected,
                pointer,
                short(divide(max(ys, default=-32768) - min(ys, default=32767), 2)),
            )
        dimensions = allocate(model_count * 12)
        word(expected, DIMENSIONS, dimensions)
        patch(expected, dimensions, bounds_bytes[: model_count * 12])
    for address, rows, stride in (
        (STATIC, static_rows, 24),
        (DYNAMIC, dynamic_rows, 120),
        (ACTIONS, action_rows, 112),
    ):
        pointer = allocate(len(rows) * stride)
        word(expected, address, pointer)
        patch(expected, pointer, bytes(len(rows) * stride))

    def cell(position):
        origins = [
            number(expected, address, "<h")
            for address in (ORIGIN_X, ORIGIN_Y, ORIGIN_Z)
        ]
        x = short(((divide(position[0], 1000) - origins[0]) & 0xFFFFFFFF) >> 4)
        z = short(((divide(position[2], 1000) - origins[2]) & 0xFFFFFFFF) >> 4)
        height = origins[1] - divide(position[1], 1000)
        y = divide(height, 6) if map_id == 4 else (height & 0xFFFFFFFF) >> 4
        index = short(
            y
            + (x * number(expected, CELL_Z, "<h") + z) * number(expected, CELL_Y, "<h")
        )
        value = number(expected, CELLS + index * 2, "<H")
        return (
            index
            if value & 0x8000 == 0
            else index - 1
            if index > 0 and short(y) > 0
            else 0
        )

    for index, (x, y, z, rotation, kind, parameter) in enumerate(static_rows):
        pointer = number(expected, STATIC, "<I") + index * 24
        position = (x * 10, y * 10, z * 10)
        patch(expected, pointer, struct.pack("<3i", *position))
        half(expected, pointer + 16, parameter | (0x8000 if kind == 0 else 0))
        half(expected, pointer + 18, (rotation & 255) * 16)
        if kind == 0:
            current = number(expected, SEED, "<I")
            events.append((RANDOM, current))
            randoms.append(current)
            next_seed, phase = next_random(current)
            word(expected, SEED, next_seed)
            phase &= 63
        else:
            phase = (rotation & 0xFF00) >> 4
        half(expected, pointer + 20, phase)
        half(expected, pointer + 22, cell(position))
    for index, (x, y, z, rotation, kind, parameter) in enumerate(dynamic_rows):
        pointer = number(expected, DYNAMIC, "<I") + index * 120
        model = parameter & 255 if kind < 4 or kind == 5 else parameter
        action = (parameter & 65535) >> 8 if kind < 4 or kind == 5 else 0
        patch(expected, pointer + 88, struct.pack("<4i", x * 10, y * 10, z * 10, 0))
        half(expected, pointer + 104, action)
        half(expected, pointer + 112, model)
        yaw = (rotation & 255) * 16
        half(expected, pointer + 114, yaw)
        half(expected, pointer + 116, kind)
        dimensions = number(expected, DIMENSIONS, "<I")
        events.append(("sin", yaw + 1024, (0, 0, 0)))
        dx = short(
            (trigonometry.call(SIN, yaw + 1024) >> 7)
            * number(expected, dimensions + model * 12 + 4, "<h")
            >> 5
        )
        events.append(("cos", yaw + 1024, (0, 0, 0)))
        if twist and index == 0:
            changes[(COS, index)] = [
                (dimensions + model * 12, struct.pack("<3h", -30000, 1234, 30000)),
                (pointer + 88, struct.pack("<i", 0x7FFFFFF0)),
            ]
        change((COS, index))
        dz = short(
            (trigonometry.call(COS, yaw + 1024) >> 7)
            * number(expected, dimensions + model * 12, "<h")
            >> 5
        )
        base = struct.unpack("<3i", peek(expected, pointer + 88, 12))
        position = (
            signed(base[0] + dx),
            signed(
                base[1]
                + (
                    500
                    if kind == 9
                    else number(expected, dimensions + model * 12 + 2, "<h")
                )
            ),
            signed(base[2] + dz),
        )
        patch(expected, pointer + 24, struct.pack("<3i", *position))
        half(expected, pointer + 82, yaw)
        half(expected, pointer + 86, -1)
        half(expected, pointer + 118, cell(position))
    for index, (x, y, z, rotation, kind, parameter) in enumerate(action_rows):
        pointer = number(expected, ACTIONS, "<I") + index * 112
        patch(
            expected, pointer + 88, struct.pack("<4i", x * 10, y * 10, z * 10, rotation)
        )
        half(expected, pointer + 104, kind)
        half(expected, pointer + 106, parameter)
        half(expected, pointer + 86, -1)
    events.append((RELEASE, LAYOUT))
    word(expected, LAYOUT - 4, LAYOUT_WORDS)
    patch(
        expected,
        allocation,
        struct.pack("<2I", MODEL_FILE - 8, (MODEL_FILE - allocation) // 4 - 4),
    )
    half(expected, FLAME + 86, -1)
    word(expected, PREVIOUS, -1)
    final_blocks = allocated_blocks + [
        ((MODEL_FILE - allocation) // 4 - 4, False),
        (MODEL_WORDS, True),
    ]
    for machine in machines:
        machine.files = files
        with gpu(machine, machine.load) as actual_uploads:
            machine.checked_call(INIT, raw_map)
        # The formatted paths are stack-local; compare their bytes, not placement.
        paths = iter(name for name, _ in files)
        actual_uploads = [
            (LOAD_FILE, next(paths)) if event[0] == LOAD_FILE else event
            for event in actual_uploads
        ]
        if machine.events != events:
            difference = next(
                (
                    index
                    for index, pair in enumerate(zip(machine.events, events))
                    if pair[0] != pair[1]
                ),
                min(len(machine.events), len(events)),
            )
            raise ValueError(
                f"object loader calls differ at {difference}: {machine.events[difference : difference + 3]} != {events[difference : difference + 3]}"
            )
        if (
            actual_uploads != uploads
            or machine.random != randoms
            or machine.loaded != len(files)
        ):
            raise ValueError("object loader file/texture/RNG lifecycle differs")
        expect_layout(machine, final_blocks)
    verify(machines, expected)


def check_loading(machines, trigonometry):
    cases = [
        dict(map_id=map_id, alternate=alternate, sequence=sequence)
        for map_id, alternate, sequences in (
            (23, 0, (0, 28, 47, 91, 92, 93, 94, 95, 96, 97, 242, 243, 244, 245, 246)),
            (8, 0, (0, 27, 28, 29, 30, 31, 47, 127, 128, 129)),
            (
                6,
                0,
                (
                    0,
                    46,
                    47,
                    48,
                    57,
                    58,
                    59,
                    63,
                    64,
                    65,
                    71,
                    72,
                    73,
                    74,
                    75,
                    78,
                    79,
                    80,
                    143,
                    144,
                    145,
                ),
            ),
            (0, 1, (0, 16, 17, 18, 116, 117, 118)),
            (5, 1, (0, 119, 120, 121)),
        )
        for sequence in sequences
    ]
    cases.extend(dict(map_id=map_id, alternate=1) for map_id in range(-1, 25))
    cases.extend(
        dict(map_id=map_id, alternate=-1, sequence=117)
        for map_id in (-32768, 32767, 0x10000, 0x10008, 0x10017)
    )
    cases.extend(dict(model_count=count) for count in (-32768, -1, 0, 1, 2))
    cases.extend(dict(archive_count=count) for count in (0, 1, 2))
    cases.extend(dict(vertex_count=count) for count in (-32768, -1, 0))
    cases.extend(
        dict(textures=variant, deferred=deferred, relocated=relocated)
        for variant in (0, 1, 2)
        for deferred in (0, 1, -1)
        for relocated in (False, True)
    )
    static = (
        (200, -700, 1400, 0x4321, 1, 2),
        (-100, 0, 100, -1, 0, -1),
        (32767, -32768, -99, 32767, 2, -32768),
        (0, 32767, 0, -32768, 0, 0),
        (1999, -3601, -1601, 1, -1, 317),
    )
    dynamic = tuple(
        (
            index * 611 - 3200,
            index * 97 - 300,
            index * 217 - 1100,
            short(index * 5701 - 32768),
            kind,
            short(0xA500 | index % 3) if kind < 4 or kind == 5 else index % 3,
        )
        for index, kind in enumerate((-32768, -1, 0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 32767))
    )
    actions = tuple(
        (32767 - index, -32768 + index, index * 337, rotation, kind, parameter)
        for index, (rotation, kind, parameter) in enumerate(
            zip(
                (-32768, -1, 0, 0x1234, 32767),
                (-32768, 0, 2, 9, 32767),
                (-1, 3, 300, 32767, -32768),
                strict=True,
            )
        )
    )
    records = dict(static_rows=static, dynamic_rows=dynamic, action_rows=actions)
    cases.extend(
        dict(**records, map_id=map_id, blocked=blocked, seed=seed)
        for map_id in (0, 4, 5, 0x10004)
        for blocked in ("none", "mixed", "all")
        for seed in (0, 0xFFFFFFFF)
    )
    cases.extend(
        dict(**records, map_id=map_id, origin=origin, cells=cells)
        for map_id in (4, 7)
        for origin in ((0, 0, 0), (-32768, 32767, -32768), (32767, -32768, 32767))
        for cells in ((0, 0), (1, 1), (-32768, 32767), (32767, 30000))
    )
    cases.extend(
        (dict(**records, model_count=0), dict(action_rows=actions, model_count=0))
    )
    cases.extend(
        dict(dynamic_rows=dynamic, twist=True, map_id=map_id) for map_id in (4, 5)
    )
    cases.extend(
        (
            dict(
                map_id=0,
                file_changes={
                    (LOAD_FILE, 0): [
                        (ALTERNATE, struct.pack("<h", 1)),
                        (SEQUENCE, struct.pack("<h", 117)),
                    ]
                },
            ),
            dict(
                map_id=0,
                alternate=1,
                sequence=17,
                file_changes={
                    (LOAD_FILE, 1): [
                        (ALTERNATE, bytes(2)),
                        (SEQUENCE, struct.pack("<h", 47)),
                    ]
                },
            ),
            dict(
                map_id=8,
                sequence=28,
                file_changes={(LOAD_FILE, 1): [(SEQUENCE, struct.pack("<h", 128))]},
            ),
            dict(
                map_id=5,
                file_changes={
                    (LOAD_FILE, 1): [
                        (ALTERNATE, struct.pack("<h", -1)),
                        (SEQUENCE, struct.pack("<h", 120)),
                    ]
                },
            ),
            dict(
                **records,
                file_changes={
                    (LOAD_FILE, 2): [
                        (ORIGIN_Y, struct.pack("<h", -32768)),
                        (CELL_Z, struct.pack("<h", 32767)),
                    ]
                },
            ),
        )
    )
    for options in cases:
        try:
            loading_case(machines, trigonometry, **options)
        except Exception as error:
            raise ValueError(f"object loading failed: {options}") from error
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before object loader checks")
    code = compile_fixture(ROOT / "src/game.exe/map_object_load.c", DRAFT, GP_NAMES)
    machines = [
        ObjectLoadingMachine(original),
        ObjectLoadingMachine(rebuilt),
        ObjectLoadingMachine(rebuilt, code),
    ]
    trigonometry = ThinkingMachine(original)
    count = check_loading(machines, trigonometry)
    print(
        f"Map object loading: {count} owned archive/layout cases pass retail/rebuilt/draft"
    )


if __name__ == "__main__":
    main()
