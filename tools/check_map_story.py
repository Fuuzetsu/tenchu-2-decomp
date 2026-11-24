#!/usr/bin/env python3
"""Check complete story-map initialization against retail and its C draft.

Reuses the mission loader's owned resources, models, colors, cache and ABI fixture.
File acquisition, model allocation/free and object initialization are supplied.
EVT bounds/override expectations use synthetic owned records, not game assets.
"""

import hashlib
import itertools
import json
import struct

import unicorn

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, word
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_map_cells import value
from check_map_loading import (
    ANIMATION_TABLE,
    CELLS,
    CELL_X,
    CELL_Y,
    CELL_Z,
    COUNT,
    DATA,
    DEPTH,
    DISC_SIZE,
    DRAFT,
    FILE_BUFFER,
    FIXED,
    FOG,
    GP_NAMES,
    LAYOUT,
    MODELS,
    OBJECTS,
    ORIGIN_X,
    ORIGIN_Y,
    ORIGIN_Z,
    PAGES,
    PATH,
    PLANE,
    PRESENT,
    REGION,
    RESIDENT,
    SCRATCH,
    SETTINGS,
    LoadingMachine,
    colors,
    expect_cache,
    model_creation,
    owned,
    peek,
    prepare_loading,
    release_cell,
    rotate_background,
)
from check_sprite_effects import divide
from check_sprite_spawns import half

LOAD = 0x80048E5C
SCRIPT_POINTER, REGIONS_POINTER, OVERRIDES = 0x800D7CA0, 0x800D7D28, 0x80083BF0
SCRIPT, REGIONS, RESOURCE = 0x80158008, 0x80159008, 0x8008E9C0
DEFAULT_BOUNDS = (16000, -16000, 16000, 48000, 0, 48000)
SECOND_BOUNDS = (48000, -16000, 0, 80000, 0, 32000)


class StoryMachine(LoadingMachine):
    def __init__(self, image, draft=None):
        super().__init__(image)
        self.object_resource = None
        if draft is not None:
            put(self, DRAFT, draft)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.redirect, begin=LOAD, end=LOAD)

    def boundary(self, cpu, address, size, data):
        super().boundary(cpu, address, size, data)
        if address == OBJECTS and self.object_resource is not None:
            put(self, RESOURCE, struct.pack("<h", short(self.object_resource)))


def window(bounds, origin, dimensions, map_id, *, whole_header=False, sequence=0):
    minimum = [short(divide(v, 1000)) for v in bounds[:3]]
    maximum = [short(divide(v, 1000)) for v in bounds[3:]]
    lower = [short(((minimum[i] - origin[i]) & 0xFFFFFFFF) >> 4) for i in (0, 2)]
    upper = [
        short(((maximum[i] - origin[i]) >> 4) + 1)
        if whole_header
        else short(((maximum[i] - origin[i]) & 0xFFFFFFFF) >> 4)
        for i in (0, 2)
    ]
    low_y = origin[1] - maximum[1]
    high_y = origin[1] - minimum[1]
    low_y = short((divide(low_y, 6) if map_id == 4 else low_y >> 4) - 1)
    high_y = short((divide(high_y, 6) if map_id == 4 else high_y >> 4) + 2)
    if whole_header and sequence == 38:
        upper[1] = short(upper[1] + 1)
    return (
        (max(lower[0], 0), max(low_y, 0), max(lower[1], 0)),
        (
            min(upper[0], dimensions[0]),
            min(high_y, dimensions[1]),
            min(upper[1], dimensions[2]),
        ),
    )


def story_case(
    machines,
    trigonometry,
    *,
    map_id=0,
    resident=False,
    sequence=0,
    resource=0,
    flags=0,
    distance=22000,
    fog=0,
    dimensions=(6, 3, 6),
    origin=(0, 0, 0),
    bounds=DEFAULT_BOUNDS,
    regions=(),
    overrides=(),
    missing=(),
    final_distance=None,
    final_resource=None,
):
    map_index = short(map_id)
    expected, files, directory, entries = prepare_loading(
        machines,
        map_id=map_id,
        resident=resident,
        sequence=sequence,
        flags=flags,
        distance=distance,
        fog=fog,
        dimensions=dimensions,
        origin=origin,
        missing=missing,
        final_distance=final_distance,
    )
    if map_index == 23:
        animation_guard = ANIMATION_TABLE + map_index * 8 - 8
        expected[animation_guard] = expected[animation_guard][:16]
    expected.update(
        owned(
            (),
            (
                (SCRIPT_POINTER - 8, 20),
                (REGIONS_POINTER - 8, 20),
                (SCRIPT - 8, 96),
                (REGIONS - 8, (len(regions) + 2) * 24 + 16),
                (OVERRIDES, 9 * 20 + 8),
            ),
        )
    )
    word(expected, SCRIPT_POINTER, SCRIPT)
    word(expected, REGIONS_POINTER, REGIONS)
    half(expected, RESOURCE, resource)
    patch(expected, SCRIPT + 24, struct.pack("<6i", *bounds))
    for index, region in enumerate((*regions, (0,) * 6, (0,) * 6)):
        patch(expected, REGIONS + index * 24, struct.pack("<6i", *region))
    for index in range(9):
        row = (
            overrides[index]
            if index < len(overrides)
            else (0, 0, 0, 0, 2000 + index, 0)
        )
        patch(expected, OVERRIDES + index * 20, struct.pack("<4i2h", *row))
    for alternate, normal in (
        (b"mapfog2.tim", b"mapfog.tim"),
        (b"mapBG1e.mdl", b"mapBG1.mdl"),
        (b"mapBG2e.mdl", b"mapBG2.mdl"),
    ):
        files[directory + alternate] = files[directory + normal]
    for machine in machines:
        machine.object_resource = final_resource
        for target, data in expected.items():
            put(machine, target, bytes(data))

    events = [("animations", map_index)]
    half(expected, 0x8008EB7A, 1)
    half(expected, 0x8008EB56, 0)
    half(expected, PRESENT, 0)

    def path(name):
        result = directory + name
        patch(expected, PATH, result + b"\0")
        return result

    def load_file(name):
        result = path(name)
        events.append(("file", result))
        pointer, data = files[result]
        word(expected, DISC_SIZE, len(data))
        if pointer:
            patch(expected, pointer, data)
        return pointer, data

    fog_file = b"mapfog2.tim" if sequence in (16, 17, 186, 117) else b"mapfog.tim"
    events.append(("exists", path(fog_file)))
    if short(fog):
        load_file(fog_file)
        events += colors(expected, FOG + 20)
        events.append(("free", FOG))
    else:
        events += colors(expected, 0)
    alternate = sequence in (16, 17, 186, 117, 26)
    allocated = 0
    for flag, filename, global_pointer, angle in (
        (4, b"mapBGW.mdl", 0x8008EB44, None),
        (
            2,
            b"mapBG1e.mdl" if alternate else b"mapBG1.mdl",
            0x8008EB7C,
            None
            if alternate
            else 0x680
            if map_index == 17
            else -0x580
            if map_index == 16
            else 0,
        ),
        (
            2,
            b"mapBG2e.mdl" if alternate else b"mapBG2.mdl",
            0x8008EB80,
            1800
            if sequence == 26
            else None
            if alternate
            else 0x680
            if map_index in (21, 23)
            else -0x580
            if map_index == 16
            else 0,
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
                struct.pack("<3i", 0, 300 if filename.startswith(b"mapBG1") else 0, 0),
            )
            if angle is not None:
                events.append(rotate_background(expected, model, angle, trigonometry))

    count = 0
    for region in regions:
        if region[0] == 0 and region[3] == 0:
            break
        count += 1
    if not resident or count >= 2:
        for address, size, byte in (
            (REGION, 0x5C00, 0),
            (DATA, 0x55000, 0),
            (CELLS, 0x2000, 0),
            (SCRATCH, 0x7000, 0),
            (PAGES, 0xAA0, 0xFFFF),
        ):
            events.append(("clear", address, byte, size))
            patch(expected, address, bytes((byte & 255,)) * size)
        for slot in range(128):
            half(expected, REGION + slot * 184 + 180, -1)
        load_file(b"map.msd")
        events.append(("size", LAYOUT))
        for address, val in zip((ORIGIN_X, ORIGIN_Y, ORIGIN_Z), origin):
            half(expected, address, val)
        for address, val in zip((CELL_X, CELL_Y, CELL_Z), dimensions):
            half(expected, address, val)
        half(expected, COUNT, len(entries))
        half(expected, PLANE, dimensions[1] * dimensions[2])
        for index, entry in enumerate(entries):
            half(expected, CELLS + index * 2, 0x4000 if entry else 0xC000)
        half(expected, PRESENT, sum(bool(entry) for entry in entries))
        events.append(("free", LAYOUT))

    for i in range(9):
        x0, z0, x1, z1, selected, target = struct.unpack(
            "<4i2h", peek(expected, OVERRIDES + i * 20, 20)
        )
        if selected == short(resource):
            destination = (
                SCRIPT + 24 if target == 1 else REGIONS + 24 if target == 2 else None
            )
            if destination is not None:
                for offset, val in zip((0, 8, 12, 20), (x0, z0, x1, z1)):
                    word(expected, destination + offset, val)
            break
    header_bounds = struct.unpack("<6i", peek(expected, SCRIPT + 24, 24))
    start, end = window(
        header_bounds,
        origin,
        dimensions,
        map_index,
        whole_header=True,
        sequence=sequence,
    )
    if resident and count < 2:
        for x, z, y in itertools.product(
            range(dimensions[0]), range(dimensions[2]), range(dimensions[1])
        ):
            if not (start[0] <= x < end[0] and start[2] <= z < end[2]):
                index = short(y + x * dimensions[1] * dimensions[2] + z * dimensions[1])
                if not value(expected, CELLS + index * 2, "<H") & 0xF000:
                    events += release_cell(expected, index)
    pack = rf"o:\cdimage\game\cab\map\ME{short(resource)}.cab".encode()
    patch(expected, PATH, pack + b"\0")
    events.append(("pack", pack))
    patch(expected, PATH, directory + b"\0")
    half(expected, RESIDENT, map_index)

    windows = [(start, end)]
    if count >= 2:
        windows = []
        for index in range(len(regions) + 2):
            region = struct.unpack("<6i", peek(expected, REGIONS + index * 24, 24))
            if region[0] == 0 and region[3] == 0:
                break
            windows.append(window(region, origin, dimensions, map_index))
    for start, end in windows:
        for x, z, y in itertools.product(
            range(start[0], end[0]), range(start[2], end[2]), range(start[1], end[1])
        ):
            index = short(y + x * dimensions[1] * dimensions[2] + z * dimensions[1])
            bits = value(expected, CELLS + index * 2, "<H")
            if bits & 0x8000 or not bits & 0xF000:
                continue
            half(expected, FIXED, 1)
            word(expected, FILE_BUFFER, SCRATCH)
            pointer, data = load_file(f"map{index:04d}.mdl".encode())
            if pointer:
                if pointer != SCRATCH:
                    events.append(("copy", SCRATCH, pointer, len(data)))
                    patch(expected, SCRATCH, data)
                events.append(("cache", len(data), x, y, z))
                slot = next(
                    i
                    for i in range(128)
                    if value(expected, REGION + i * 184 + 180) == -1
                )
                page = next(
                    i for i in range(1360) if value(expected, PAGES + i * 2) == -1
                )
                events += expect_cache(expected, slot, page, len(data), (x, y, z))
                half(expected, CELLS + index * 2, slot)
    events += [("pack", None), ("objects", map_index)]
    if final_distance is not None:
        word(expected, SETTINGS + map_index * 20, final_distance)
    depth = (final_distance if final_distance is not None else distance) >> 4
    if final_resource is not None:
        resource = final_resource
        half(expected, RESOURCE, resource)
    resource = short(resource)
    if resource in (77, 75, 104, 138):
        depth += 625
    elif resource in (57, 87, 132):
        depth += 312
    elif resource == 23:
        depth += 500
    word(expected, DEPTH, signed(depth))
    run(machines, expected, LOAD, (map_id,), events=events)


def check_story(machines, trigonometry):
    cases = []
    for map_id, resident in itertools.product(
        (0, 4, 16, 17, 21, 23, 65559), (False, True)
    ):
        cases.append(
            dict(map_id=map_id, resident=resident, flags=6, fog=-1 if resident else 0)
        )
    for sequence in (
        15,
        16,
        17,
        18,
        25,
        26,
        27,
        37,
        38,
        39,
        116,
        117,
        118,
        185,
        186,
        187,
    ):
        cases.append(dict(map_id=16, sequence=sequence, flags=2, fog=1))
    for regions, resident, map_id in itertools.product(
        (
            (DEFAULT_BOUNDS,),
            (DEFAULT_BOUNDS, SECOND_BOUNDS),
            (DEFAULT_BOUNDS, DEFAULT_BOUNDS),
            ((0, 1234, 5678, 0, 9999, 8888), SECOND_BOUNDS),
        ),
        (False, True),
        (0, 4),
    ):
        cases.append(
            dict(regions=regions, resident=resident, map_id=map_id, missing=(22, 42))
        )
    for resource in (
        23,
        24,
        57,
        58,
        75,
        76,
        77,
        78,
        87,
        88,
        104,
        105,
        132,
        133,
        138,
        139,
        -1,
        65559,
    ):
        cases.append(dict(resource=resource, dimensions=(0, 0, 0), final_distance=-17))
    for target, regions in itertools.product(
        (0, 1, 2, 3), ((), (DEFAULT_BOUNDS,), (DEFAULT_BOUNDS, SECOND_BOUNDS))
    ):
        cases.append(
            dict(
                resource=77,
                overrides=(
                    (0, 0, 16000, 16000, 77, target),
                    (64000, 64000, 80000, 80000, 77, 1),
                ),
                regions=regions,
                resident=True,
            )
        )
    cases += [
        dict(
            bounds=(-1001, -5999, -999, 16000, 0, 16000),
            origin=(-17, 19, -31),
            map_id=4,
        ),
        dict(
            bounds=(
                2147483647,
                -2147483648,
                32767000,
                2147483647,
                -2147483648,
                32767000,
            )
        ),
        dict(resource=0, final_resource=75, final_distance=-1, fog=65536, flags=4),
        dict(resource=77, final_resource=0, dimensions=(0, 0, 0)),
    ]
    for options in cases:
        try:
            story_case(machines, trigonometry, **options)
        except Exception as error:
            raise ValueError(f"story map case failed: {options}") from error
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before story-map checks")
    draft = compile_fixture(ROOT / "nonmatching/game.exe/map_story.c", DRAFT, GP_NAMES)
    machines = [
        StoryMachine(original),
        StoryMachine(rebuilt),
        StoryMachine(rebuilt, draft),
    ]
    print(
        f"Story maps: {check_story(machines, ThinkingMachine(original))} complete initialization cases pass retail, rebuilt and draft"
    )


if __name__ == "__main__":
    main()
