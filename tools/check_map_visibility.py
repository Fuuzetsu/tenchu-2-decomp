#!/usr/bin/env python3
"""Check nearby map-model visibility against retail and rebuilt instructions.

Uses the existing owned-memory and ABI machine with independent cell/neighbor
expectations. No file, projection, drawing or ordinary-play behavior is claimed.
"""

import hashlib
import itertools
import json
import random
import struct

from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_water_effects import peek
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_map_models import (
    CELLS_POINTER,
    ORIGIN_X,
    ORIGIN_Y,
    ORIGIN_Z,
    RESIDENT,
    SLOTS_POINTER,
    owned,
)
from check_sprite_effects import divide
from check_sprite_spawns import half

NEARBY = 0x8004B0D4
PLANE, COUNT, HEIGHT = 0x8008EB48, 0x8008EB58, 0x8008EB74
SLOTS, HEADERS, CELLS, POSITION = 0x80150008, 0x80160008, 0x80170008, 0x80190008
CAPACITY = 256


def prepare_nearby(
    machines,
    *,
    position=(0, 0, 0),
    origin=(-48, 0, -48),
    resident=0,
    height=4,
    plane=24,
    count=144,
    pattern=0,
    cell_override=(),
    page_override=(),
):
    expected = owned(
        (),
        (
            (SLOTS - 8, 128 * 184 + 16),
            (HEADERS - 8, 128 * 64 + 16),
            (CELLS - 8, CAPACITY * 2 + 16),
            (POSITION - 8, 32),
            (RESIDENT - 8, 20),
            (0x8008EB30, 88),
        ),
    )
    word(expected, SLOTS_POINTER, SLOTS)
    word(expected, CELLS_POINTER, CELLS)
    for address, value in zip((ORIGIN_X, ORIGIN_Y, ORIGIN_Z), origin):
        half(expected, address, value)
    for address, value in (
        (RESIDENT, resident),
        (HEIGHT, height),
        (PLANE, plane),
        (COUNT, count),
    ):
        half(expected, address, value)
    patch(expected, POSITION, struct.pack("<3i", *position))
    cells = [
        (index % 128)
        if pattern == 0
        else (0x1000, 0x4000, 0x8000, 0xC000, 0xF000, index % 128, (index + 37) % 128)[
            (index + pattern) % 7
        ]
        for index in range(CAPACITY)
    ]
    pages = [
        (-1 if pattern and (index + pattern) % 5 == 0 else index)
        for index in range(128)
    ]
    for index, bits in cell_override:
        cells[index] = bits
    for index, first_page in page_override:
        pages[index] = short(first_page)
    for index, bits in enumerate(cells):
        half(expected, CELLS + index * 2, bits)
    for index, page in enumerate(pages):
        word(expected, SLOTS + index * 184, HEADERS + index * 64)
        half(expected, SLOTS + index * 184 + 180, page)
    for machine in machines:
        for address, region in expected.items():
            put(machine, address, bytes(region))

    return expected, cells, pages


def expect_nearby(expected, cells, pages, position=None):
    if position is None:
        position = struct.unpack("<3i", peek(expected, POSITION, 12))
    origin = tuple(
        struct.unpack("<h", peek(expected, address, 2))[0]
        for address in (ORIGIN_X, ORIGIN_Y, ORIGIN_Z)
    )
    resident, height, plane, count = (
        struct.unpack("<h", peek(expected, address, 2))[0]
        for address in (RESIDENT, HEIGHT, PLANE, COUNT)
    )
    rounded = []
    for axis in (0, 2):
        # Ties at half a cell remain on the truncation-toward-zero side.
        whole, remainder = divmod(abs(position[axis]), 16000)
        whole += remainder > 8000
        rounded.append(signed((-1 if position[axis] < 0 else 1) * whole * 16000))
    vertical = signed(short(origin[1]) - divide(position[1], 1000))
    y = short(
        divide(vertical, 6) if short(resident) == 4 else (vertical & 0xFFFFFFFF) >> 4
    )
    if 0 <= y < short(height):
        for dx, dz in itertools.product((8000, -8000), repeat=2):
            x = signed(divide(signed(rounded[0] + dx), 1000) - short(origin[0])) >> 4
            z = signed(divide(signed(rounded[1] + dz), 1000) - short(origin[2])) >> 4
            cell = short(y + x * short(plane) + z * short(height))
            if not 0 <= cell < short(count):
                continue

            def active(index):
                return not cells[index] & 0xF000 and pages[cells[index]] != -1

            if active(cell):
                word(expected, HEADERS + cells[cell] * 64, 1)
                neighbor = cell + 1
                if neighbor >= short(count):
                    continue
            else:
                neighbor = cell - 1
                if neighbor < 0:
                    continue
            if active(neighbor):
                word(expected, HEADERS + cells[neighbor] * 64, 1)


def nearby_case(machines, **options):
    expected, cells, pages = prepare_nearby(machines, **options)
    expect_nearby(expected, cells, pages)
    for machine in machines:
        machine.checked_call(NEARBY, POSITION)
    verify(machines, expected)


def check_nearby(machines):
    cases = []
    edges = (
        -24001,
        -24000,
        -23999,
        -8001,
        -8000,
        -7999,
        0,
        7999,
        8000,
        8001,
        23999,
        24000,
        24001,
    )
    for x, z in itertools.product(edges, repeat=2):
        cases.append(dict(position=(x, -7000, z), pattern=(x + z) % 8))
    for resident, y, origin in itertools.product(
        (0, 4, 65540),
        (
            -48001,
            -48000,
            -23999,
            -12000,
            -11999,
            -6001,
            -6000,
            -5999,
            -1,
            0,
            1,
            999,
            1000,
            16000,
        ),
        (0, -7, 13),
    ):
        cases.append(
            dict(
                resident=resident,
                position=(16001, y, 7999),
                origin=(0, origin, 0),
                pattern=3,
            )
        )
    for bits, page in itertools.product(
        (0, 1, 0x1000, 0x4000, 0x5000, 0x6000, 0x8000, 0xC000, 0xF000),
        (-2, -1, 0, 1360),
    ):
        cases.append(
            dict(
                position=(0, 0, 0),
                origin=(0, 0, 0),
                cell_override=((0, bits),),
                page_override=((0, page), (1, page)),
            )
        )
        cases.append(
            dict(
                position=(16000, -16000, 16000),
                origin=(0, 0, 0),
                height=3,
                plane=9,
                count=27,
                cell_override=((13, bits),),
                page_override=((0, page), (1, page)),
            )
        )
    for count, height, plane in itertools.product(
        (-1, 0, 1, 2, 13, 14, 27, 65563), (-1, 0, 3), (-32768, 0, 9, 32767)
    ):
        cases.append(
            dict(
                position=(16000, -16000, 16000),
                origin=(0, 0, 0),
                count=count,
                height=height,
                plane=plane,
                pattern=2,
            )
        )
    for extreme, resident in itertools.product(
        (-2147483648, 2147483647, -32768000, 32767000), (0, 4)
    ):
        cases.append(
            dict(
                position=(extreme, extreme, extreme),
                resident=resident,
                origin=(32767, -32768, 1),
                pattern=7,
            )
        )
    rng = random.Random(NEARBY)
    for index in range(150):
        cases.append(
            dict(
                position=tuple(rng.randint(-2147483648, 2147483647) for _ in range(3)),
                origin=tuple(rng.randint(-32768, 32767) for _ in range(3)),
                resident=index % 5,
                pattern=index % 8,
            )
        )
    for options in cases:
        try:
            nearby_case(machines, **options)
        except Exception as error:
            raise ValueError(f"nearby map case failed: {options}") from error
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before visibility checks")
    machines = [ThinkingMachine(original), ThinkingMachine(rebuilt)]
    print(
        f"Map visibility: {check_nearby(machines)} nearby model cases pass retail and rebuilt"
    )


if __name__ == "__main__":
    main()
