#!/usr/bin/env python3
"""Check complete matching mission map initialization against retail.

Reuses model/cache/ABI instruction fixtures. Files, model allocation/release and
object initialization are supplied boundaries. String formatting, color tables,
model construction/coordinates, cache/release and reset instructions execute.
These owned-state checks do not establish disc transport or ordinary play.
"""

import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, word
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_map_models import (
    ANIMATIONS,
    ANIMATION_TABLE,
    CACHE,
    CELLS_POINTER,
    DATA,
    MOVE_MEMORY,
    ORIGIN_X,
    ORIGIN_Y,
    ORIGIN_Z,
    PAGES,
    REGION,
    RELEASE,
    RESIDENT,
    SCRATCH,
    MapModelMachine,
    cache_state,
    expect_cache,
    expect_model,
    owned,
)
from check_map_resources import DEPTH, PATH, SEQUENCE, SETTINGS
from check_memory import ALLOCATE, SIZE
from check_memory import RELEASE as FREE
from check_models import BACKUP, COLORS, CREATE, CURRENT, GRAY_BANK, SET_COLORS
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

LOAD, STREAM, OBJECTS = 0x800482F4, 0x8004BE14, 0x8004CE78
LOAD_FILE, EXISTS, PACK = 0x80014F24, 0x80014FA4, 0x8001515C
FOG, LAYOUT, SOURCE, MODELS = 0x80150008, 0x80151008, 0x80154008, 0x80160008
BACKGROUNDS = (0x80153008, 0x80153108, 0x80153208)
ACTOR, POSITION, STATS, DRAFT = 0x80170008, 0x80170408, 0x80170608, 0x801A0000
PLAYER, STATS_POINTER = 0x8008E9C4, 0x8008E46C
CELLS = REGION + 0x5AC00
CELL_X, CELL_Y, CELL_Z = 0x8008EB70, 0x8008EB74, 0x8008EB78
PLANE, COUNT, PRESENT = 0x8008EB48, 0x8008EB58, 0x8008EB54
CENTER_X, CENTER_Z = 0x8008EB6A, 0x8008EB6C
SEQUENCES, FIXED, FILE_BUFFER, DISC_SIZE = (
    0x80084B2C,
    0x8008E494,
    0x8008E490,
    0x800934DC,
)
GP_NAMES = (
    "MapModelSlots",
    "MapModelScratch",
    "MapCellSlots",
    "MapModelData",
    "ResidentMap",
    "MapOriginX",
    "MapOriginY",
    "MapOriginZ",
    "MapBackdrop",
    "MapBackground",
    "MapSecondBackground",
    "MapPlaneSize",
    "MapPresentCells",
    "MapAllCellsLoaded",
    "MapCellCount",
    "MapStreamTrack",
    "MapStreamingBusy",
    "MapStreamAudioState",
    "MapCacheCenterX",
    "MapCacheCenterZ",
    "MapCellsX",
    "MapCellsY",
    "MapCellsZ",
    "MapAlternateLayout",
)


class LoadingMachine(MapModelMachine):
    def __init__(self, image, draft=None):
        super().__init__(image)
        self.files, self.sizes = {}, {}
        self.allocated, self.fog_exists = 0, 0
        self.pack_sequence = None
        self.final_change = None
        if draft is not None:
            put(self, DRAFT, draft)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.redirect, begin=LOAD, end=LOAD)
        for entry in (
            ANIMATIONS,
            STREAM,
            EXISTS,
            LOAD_FILE,
            PACK,
            SIZE,
            ALLOCATE,
            FREE,
            CREATE,
            SET_COLORS,
            CACHE,
            RELEASE,
            OBJECTS,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, DRAFT)

    def observe_map(self, cpu, address, size, data):
        # sprintf uses memmove for fields, including stack-local decimal strings.
        # Check the resulting path bytes without coupling events to stack placement.
        if (
            address == MOVE_MEMORY
            and PATH <= cpu.reg_read(mips.UC_MIPS_REG_A0) < PATH + 64
        ):
            return
        super().observe_map(cpu, address, size, data)

    def call(self, address, *arguments):
        return ThinkingMachine.call(
            self, address, *arguments, instruction_limit=12000000
        )

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        result = None
        if address == ANIMATIONS:
            self.events.append(("animations", short(args[0])))
        elif address == STREAM:
            self.events.append(("stream_reset", short(args[0])))
        elif address == EXISTS:
            self.events.append(("exists", get(self, args[0], 64).split(b"\0", 1)[0]))
            result = self.fog_exists
        elif address == LOAD_FILE:
            path = get(self, args[0], 64).split(b"\0", 1)[0]
            self.events.append(("file", path))
            pointer, contents = self.files[path]
            put(self, DISC_SIZE, struct.pack("<I", len(contents)))
            if pointer:
                put(self, pointer, contents)
            if path.endswith(b".mdl") and b"mapBG" not in path:
                if (
                    read(self, FIXED, "<h")[0] != 1
                    or read(self, FILE_BUFFER, "<I")[0] != SCRATCH
                ):
                    raise ValueError(
                        "map cell acquisition lost its fixed scratch buffer"
                    )
            result = pointer
        elif address == PACK:
            path = get(self, args[0], 64).split(b"\0", 1)[0] if args[0] else None
            self.events.append(("pack", path))
            if path is not None and self.pack_sequence is not None:
                put(self, SEQUENCE, struct.pack("<h", self.pack_sequence))
            result = 1
        elif address == SIZE:
            self.events.append(("size", args[0]))
            result = self.sizes[args[0]]
        elif address == ALLOCATE:
            result = MODELS + self.allocated * 256
            self.allocated += 1
            self.events.append(("model_alloc", args[0], result))
        elif address == FREE:
            self.events.append(("free", args[0]))
            result = 0
        elif address == CREATE:
            self.events.append(("create_model", args[0]))
        elif address == SET_COLORS:
            self.events.append(("colors", short(args[0]), args[1]))
        elif address == CACHE:
            self.events.append(
                ("cache", signed(args[0]), *(short(v) for v in args[1:]))
            )
        elif address == RELEASE:
            self.events.append(("release_model", short(args[0])))
        else:
            self.events.append(("objects", short(args[0])))
            if self.final_change:
                target, value = self.final_change
                put(self, target, struct.pack("<i", value))
            result = 0
        if result is not None:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def model_bytes(position=(13, -27, 51)):
    data = bytearray((i * 19 + 37) & 255 for i in range(48))
    struct.pack_into("<I4hI", data, 0, 0x12345678, 0, 1, 0, 0, 32)
    struct.pack_into("<4hII", data, 16, *position, -1, 0, 32)
    return bytes(data)


def colors(expected, source):
    rgb = peek(expected, source, 768) if source else None
    bank = (
        b"".join(rgb[i : i + 3] + b"\0" for i in range(0, 768, 3)) if rgb else GRAY_BANK
    )
    patch(expected, COLORS, bank * 2)
    patch(expected, BACKUP, bank * 2)
    word(expected, CURRENT, COLORS + 1024)
    return [("colors", index, source) for index in range(2)]


def model_creation(expected, header, target):
    return [("create_model", header), ("model_alloc", 180, target)] + expect_model(
        expected, target, header
    )


def rotate_background(expected, model, angle, trigonometry):
    part = model + 92
    position = struct.unpack("<3i", peek(expected, part + 24, 12))
    sine = trigonometry.call(SIN, angle)
    cosine = trigonometry.call(COS, angle)
    matrix = struct.pack(
        "<9h2x3i", cosine, 0, sine, 0, 4096, 0, -sine, 0, cosine, *position
    )
    patch(expected, part + 4, matrix)
    half(expected, part + 82, angle)
    word(expected, model + 4, 0)
    return ("update_part", part, position, (0, angle, 0, -1))


def release_cell(expected, index):
    slot = struct.unpack("<H", peek(expected, CELLS + index * 2, 2))[0] & 4095
    events = [("release_model", slot)]
    model = REGION + slot * 184
    first, count = struct.unpack("<2h", peek(expected, model + 180, 4))
    for page in range(first, first + count):
        half(expected, PAGES + page * 2, -1)
    patch(expected, model + 180, struct.pack("<2h", -1, 0))
    word(expected, struct.unpack("<I", peek(expected, model, 4))[0], 0)
    half(expected, CELLS + index * 2, 0x4000)
    return events


def view_window(position, origin, dimensions, map_id):
    point = [short(divide(value, 1000)) for value in position]
    center = [
        short(((point[0] - origin[0]) & 0xFFFFFFFF) >> 4),
        short(divide(origin[1] - point[1], 6))
        if map_id == 4
        else short(((origin[1] - point[1]) & 0xFFFFFFFF) >> 4),
        short(((point[2] - origin[2]) & 0xFFFFFFFF) >> 4),
    ]
    start = [short(v - 2) if v >= 2 else 0 for v in center]
    for axis in (0, 2):
        if start[axis] == 0:
            center[axis] = 2
    end = [short(min(v + 3, bound)) for v, bound in zip(center, dimensions)]
    for axis in (0, 2):
        if end[axis] == dimensions[axis] and end[axis] >= 3:
            center[axis] = short(dimensions[axis] - 3)
    return start, end, (center[0], center[2])


def prepare_loading(
    machines,
    *,
    map_id=0,
    resident=False,
    flags=0,
    distance=22000,
    sequence=0,
    kind=0,
    position=(8000, -8000, 8000),
    origin=(0, 0, 0),
    dimensions=(3, 2, 3),
    fog=0,
    mission_kind=0,
    pack_sequence=None,
    final_distance=None,
    missing=(),
    extra_entries=0,
):
    map_index = short(map_id)
    count = max(dimensions[0] * dimensions[1] * dimensions[2], 0)
    entries = [
        0 if index % 4 == 3 else index + 1 for index in range(count + extra_entries)
    ]
    existing = ((0, 0, 1), (1, 1, 1), (2, 2, 1)) if resident and count >= 3 else ()
    expected = cache_state((), existing, origin, map_index if resident else -1)
    # The shared cache fixture's wider guard overlaps the live "2.mdl" string.
    expected[RESIDENT - 8] = expected[RESIDENT - 8][:12]
    old_pages = expected.pop(PAGES - 8)
    expected.update(owned((), ((PATH - 8, 64 + len(old_pages)),)))
    patch(expected, PAGES - 8, bytes(old_pages))
    expected.update(
        owned(
            (),
            (
                (SEQUENCE - 8, 36),
                (SETTINGS + map_index * 20 - 8, 36),
                (SEQUENCES + sequence * 16 - 8, 32),
                (ANIMATION_TABLE + map_index * 8 - 8, 24),
                (0x8008E954, 16),
                (0x8008E45C, 36),
                (FILE_BUFFER - 8, 24),
                (DISC_SIZE - 8, 20),
                (DEPTH - 8, 36),
                (COLORS - 8, 2064),
                (BACKUP - 8, 2064),
                (FOG - 8, 804),
                (LAYOUT - 8, 12 + len(entries) * 4 + 16),
                (BACKGROUNDS[0] - 8, 3 * 256),
                (SOURCE - 8, 64),
                (MODELS - 8, 3 * 256),
                (ACTOR - 8, 128),
                (POSITION - 8, 32),
                (STATS - 8, 40),
            ),
        )
    )
    half(expected, SEQUENCE, sequence)
    word(expected, PLAYER, ACTOR)
    word(expected, ACTOR + 44, POSITION)
    patch(expected, POSITION, struct.pack("<3i", *position))
    word(expected, STATS_POINTER, STATS)
    word(expected, CELLS_POINTER, CELLS)
    patch(expected, STATS, bytes((mission_kind,)))
    word(expected, SETTINGS + map_index * 20, distance)
    word(expected, SETTINGS + map_index * 20 + 4, flags)
    half(expected, SEQUENCES + sequence * 16, kind)
    half(expected, ANIMATION_TABLE + map_index * 8, -1)
    for address, value in zip((CELL_X, CELL_Y, CELL_Z), dimensions):
        half(expected, address, value)
    half(expected, PLANE, dimensions[1] * dimensions[2])
    half(expected, COUNT, len(entries))
    for index in range(count):
        half(expected, CELLS + index * 2, 0x4000 if entries[index] else 0xC000)
    occupied_cells = (0, count // 2, count - 1) if existing else ()
    for slot, cell in enumerate(occupied_cells):
        half(expected, CELLS + cell * 2, slot)

    directory = rf"o:\cdimage\game\stage\map{map_index}".encode() + b"\\"
    fog_data = b"\x17" * 20 + bytes((index * 13 + 29) & 255 for index in range(768))
    layout = struct.pack("<6h", *origin, *dimensions)
    layout += b"".join(struct.pack("<HH", entry, 0xA55A) for entry in entries)
    files = {
        directory + b"mapfog.tim": (FOG, fog_data),
        directory + b"map.msd": (LAYOUT, layout),
    }
    for index, name in enumerate((b"mapBGW.mdl", b"mapBG1.mdl", b"mapBG2.mdl")):
        files[directory + name] = (BACKGROUNDS[index], model_bytes((11, -23, 37)))
    for index in range(count):
        pointer = 0 if index in missing else SOURCE if index & 1 else SCRATCH
        files[directory + f"map{index:04d}.mdl".encode()] = (
            pointer,
            model_bytes((index, -17, 19)),
        )
    for machine in machines:
        machine.allocated = 0
        machine.files, machine.sizes = files, {LAYOUT: len(layout)}
        machine.fog_exists = fog
        machine.pack_sequence = pack_sequence
        machine.final_change = (
            (SETTINGS + map_index * 20, final_distance)
            if final_distance is not None
            else None
        )
        for address, data in expected.items():
            put(machine, address, bytes(data))

    return expected, files, directory, entries


def loading_case(
    machines,
    trigonometry,
    *,
    map_id=0,
    resident=False,
    flags=0,
    distance=22000,
    sequence=0,
    kind=0,
    position=(8000, -8000, 8000),
    origin=(0, 0, 0),
    dimensions=(3, 2, 3),
    fog=0,
    mission_kind=0,
    pack_sequence=None,
    final_distance=None,
    missing=(),
    extra_entries=0,
):
    map_index = short(map_id)
    expected, files, directory, entries = prepare_loading(
        machines,
        map_id=map_id,
        resident=resident,
        flags=flags,
        distance=distance,
        sequence=sequence,
        kind=kind,
        position=position,
        origin=origin,
        dimensions=dimensions,
        fog=fog,
        mission_kind=mission_kind,
        pack_sequence=pack_sequence,
        final_distance=final_distance,
        missing=missing,
        extra_entries=extra_entries,
    )
    events = [("animations", map_index), ("stream_reset", 1)]
    if mission_kind not in (3, 4):
        half(expected, 0x8008E958, -1)
        half(expected, 0x8008E95A, -1)
    for address, value in (
        (0x8008EB66, 0),
        (0x8008EB68, 0),
        (0x8008EB62, -1),
        (0x8008EB7A, 0),
        (0x8008EB56, 0),
        (PRESENT, 0),
    ):
        half(expected, address, value)

    def path(name):
        value = directory + name
        patch(expected, PATH, value + b"\0")
        return value

    def load_file(name):
        name = path(name)
        events.append(("file", name))
        pointer, contents = files[name]
        word(expected, DISC_SIZE, len(contents))
        if pointer:
            patch(expected, pointer, contents)
        return pointer, contents

    events.append(("exists", path(b"mapfog.tim")))
    if short(fog):
        load_file(b"mapfog.tim")
        events += colors(expected, FOG + 20)
        events.append(("free", FOG))
    else:
        events += colors(expected, 0)

    allocated = 0
    for flag, filename, global_pointer, angle in (
        (4, b"mapBGW.mdl", 0x8008EB44, None),
        (
            2,
            b"mapBG1.mdl",
            0x8008EB7C,
            0x680 if map_index == 17 else -0x580 if map_index == 16 else 0,
        ),
        (
            2,
            b"mapBG2.mdl",
            0x8008EB80,
            0x680 if map_index in (21, 23) else -0x580 if map_index == 16 else 0,
        ),
    ):
        if flags & flag:
            header, _ = load_file(filename)
            model = MODELS + allocated * 256
            allocated += 1
            events += model_creation(expected, header, model)
            word(expected, global_pointer, model)
            patch(
                expected,
                model + 28,
                struct.pack("<3i", 0, 300 if filename == b"mapBG1.mdl" else 0, 0),
            )
            if angle is not None:
                events.append(rotate_background(expected, model, angle, trigonometry))

    if not resident:
        for address, size, value in (
            (REGION, 0x5C00, 0),
            (DATA, 0x55000, 0),
            (CELLS, 0x2000, 0),
            (SCRATCH, 0x7000, 0),
            (PAGES, 0xAA0, 0xFFFF),
        ):
            events.append(("clear", address, value, size))
            patch(expected, address, bytes((value & 255,)) * size)
        for slot in range(128):
            half(expected, REGION + slot * 184 + 180, -1)
        load_file(b"map.msd")
        events.append(("size", LAYOUT))
        for address, value in zip((ORIGIN_X, ORIGIN_Y, ORIGIN_Z), origin):
            half(expected, address, value)
        for address, value in zip((CELL_X, CELL_Y, CELL_Z), dimensions):
            half(expected, address, value)
        half(expected, COUNT, len(entries))
        half(expected, PLANE, dimensions[1] * dimensions[2])
        for index, entry in enumerate(entries):
            half(expected, CELLS + index * 2, 0x4000 if entry else 0xC000)
        half(expected, PRESENT, sum(bool(entry) for entry in entries))
        events.append(("free", LAYOUT))

    start, end, center = view_window(position, origin, dimensions, map_index)
    half(expected, CENTER_X, center[0])
    half(expected, CENTER_Z, center[1])
    if kind & 15 not in (3, 4) or sequence in (147, 179):
        if resident and sequence not in (1, 102):
            for x in range(dimensions[0]):
                for z in range(dimensions[2]):
                    if not (
                        center[0] - 2 <= x < center[0] + 3
                        and center[1] - 2 <= z < center[1] + 3
                    ):
                        for y in range(dimensions[1]):
                            index = y + (
                                x * dimensions[1] * dimensions[2] + z * dimensions[1]
                            )
                            cell = struct.unpack(
                                "<H", peek(expected, CELLS + index * 2, 2)
                            )[0]
                            if cell & 0xF000 == 0:
                                events += release_cell(expected, index)
        pack = rf"o:\cdimage\game\cab\map\MG{sequence}.cab".encode()
        patch(expected, PATH, pack + b"\0")
        events.append(("pack", pack))
        if pack_sequence is not None:
            half(expected, SEQUENCE, pack_sequence)
        patch(expected, PATH, directory + b"\0")
        if (pack_sequence if pack_sequence is not None else sequence) in (1, 102):
            start, end = (0, 0, 0), dimensions
        half(expected, RESIDENT, map_index)
        for x in range(start[0], end[0]):
            for z in range(start[2], end[2]):
                for y in range(start[1], end[1]):
                    index = short(
                        y + (x * dimensions[1] * dimensions[2] + z * dimensions[1])
                    )
                    cell = struct.unpack("<H", peek(expected, CELLS + index * 2, 2))[0]
                    if not cell & 0x8000 and cell & 0xF000:
                        half(expected, FIXED, 1)
                        word(expected, FILE_BUFFER, SCRATCH)
                        pointer, contents = load_file(f"map{index:04d}.mdl".encode())
                        if pointer:
                            if pointer != SCRATCH:
                                events.append(("copy", SCRATCH, pointer, len(contents)))
                                patch(expected, SCRATCH, contents)
                            events.append(("cache", len(contents), x, y, z))
                            slot = next(
                                slot
                                for slot in range(128)
                                if struct.unpack(
                                    "<h", peek(expected, REGION + slot * 184 + 180, 2)
                                )[0]
                                == -1
                            )
                            page = next(
                                page
                                for page in range(1360)
                                if struct.unpack(
                                    "<h", peek(expected, PAGES + page * 2, 2)
                                )[0]
                                == -1
                            )
                            events += expect_cache(
                                expected, slot, page, len(contents), (x, y, z)
                            )
                            half(expected, CELLS + index * 2, slot)
        events.append(("pack", None))
    else:
        half(expected, RESIDENT, map_index)
    events.append(("objects", map_index))
    if final_distance is not None:
        word(expected, SETTINGS + map_index * 20, final_distance)
    word(
        expected,
        DEPTH,
        (final_distance if final_distance is not None else distance) >> 4,
    )
    run(machines, expected, LOAD, (map_id,), events=events)


def check_loading(machines, trigonometry):
    cases = []
    for map_id in (0, 4, 16, 17, 21, 23, 65559):
        for resident in (False, True):
            cases.append(
                dict(
                    map_id=map_id,
                    resident=resident,
                    flags=6,
                    fog=-1 if resident else 0,
                    dimensions=(6, 2, 6),
                    position=(64000, -8000, 64000),
                )
            )
    for sequence, kind in ((1, 0), (102, 0), (0, 3), (0, 4), (147, 3), (179, 4)):
        cases.append(dict(sequence=sequence, kind=kind, fog=1, flags=2))
    for position in (
        (-1001, -5999, -999),
        (2147483647, -2147483648, 32767000),
        (47999, -12000, 48000),
        (48000, -18000, 47999),
    ):
        cases.append(
            dict(map_id=4, position=position, origin=(-17, 19, -31), fog=65536)
        )
    for mode in (0, 3, 4, 255):
        cases.append(dict(mission_kind=mode, dimensions=(0, 0, 0), extra_entries=2))
    cases += [
        dict(
            resident=True,
            dimensions=(6, 2, 6),
            position=(64000, -8000, 64000),
            pack_sequence=102,
            final_distance=-17,
            missing=(1, 2, 4),
        ),
        dict(extra_entries=3, sequence=1, flags=4, fog=1),
    ]
    for case in cases:
        try:
            loading_case(machines, trigonometry, **case)
        except Exception as error:
            raise ValueError(f"mission map case failed: {case}") from error
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before mission map checks")
    draft = compile_fixture(ROOT / "src/game.exe/map_load.c", DRAFT, GP_NAMES)
    machines = [
        LoadingMachine(original),
        LoadingMachine(rebuilt),
        LoadingMachine(rebuilt, draft),
    ]
    trigonometry = ThinkingMachine(original)
    print(
        f"Mission maps: {check_loading(machines, trigonometry)} complete initialization/cache cases pass retail, rebuilt and independently linked C"
    )


if __name__ == "__main__":
    main()
