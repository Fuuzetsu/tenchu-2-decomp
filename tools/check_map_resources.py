#!/usr/bin/env python3
"""Check map resource selection through real string, TIM/bundle and free helpers.

Reuses the graphics fixture's file acquisition and GPU upload/sync boundaries.
Synthetic archives, full owned memory and ABI checks do not establish disc
transport, rendered output or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_graphics import (
    DEFER,
    DRAW_SYNC,
    IMAGE,
    LOAD_BUNDLE,
    LOAD_FILE,
    LOAD_TIM,
    expected_uploads,
    get,
    gpu,
    make_tim,
    put,
)
from check_map_models import RESIDENT, owned
from check_memory import BASE, LAST_ALLOCATION, RELEASE
from check_sprite_spawns import half
from check_water_effects import peek

TEXTURES, PATH, SETTINGS = 0x80047FBC, 0x800C5638, 0x80083950
SEQUENCE, DEPTH = 0x8008E9BC, 0x8008EA98
FILE_WORDS, BLOCK_BYTES = 512, (512 + 2) * 4
FILES = (BASE + 8, BASE + BLOCK_BYTES + 8)


class MapResourceMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.events, self.mutations = [], {}
        self.loaded = 0
        for entry in (LOAD_BUNDLE, LOAD_TIM, RELEASE):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe, begin=entry, end=entry
            )

    def observe(self, cpu, address, size, data):
        self.events.append((address, cpu.reg_read(mips.UC_MIPS_REG_A0)))

    def load(self, machine, path):
        if machine is not self or path != PATH or self.loaded >= len(FILES):
            raise ValueError("unexpected map texture file request")
        self.events.append((LOAD_FILE, get(self, path, 64).split(b"\0", 1)[0]))
        for address, data in self.mutations.get(self.loaded, ()):
            put(self, address, data)
        pointer = FILES[self.loaded]
        self.loaded += 1
        return pointer


def archive(count):
    data = bytearray(4 + count * 4)
    struct.pack_into("<I", data, 0, count)
    images = []
    for index in range(count):
        palette = list(range(256 if index == 1 else 16)) if index < 2 else None
        tim = make_tim(index, palette, height=2)
        struct.pack_into("<I", data, 4 + index * 4, len(data) - 4)
        images.append((len(data), tim))
        data += tim
        data += bytes(-len(data) % 4)
    return bytes(data), images


def expect_bundle(expected, pointer, count, images):
    word(expected, pointer, 0x80000000 | count)
    events, uploads = [(LOAD_BUNDLE, pointer)], []
    descriptor = bytearray(peek(expected, IMAGE, 28))
    for index, (offset, tim) in enumerate(images):
        image = pointer + offset
        word(expected, pointer + 4 + index * 4, image)
        events.append((LOAD_TIM, image))
        changed, submissions, pixel_at = expected_uploads(tim)
        patch(expected, image, bytes(changed))
        uploads += submissions
        mode = struct.unpack_from("<I", tim, 4)[0]
        struct.pack_into("<I", descriptor, 0, mode & 3)
        descriptor[4:12] = tim[pixel_at + 4 : pixel_at + 12]
        struct.pack_into("<I", descriptor, 12, image + pixel_at + 12)
        if mode & 8:
            descriptor[16:24] = tim[12:20]
            struct.pack_into("<I", descriptor, 24, image + 20)
    patch(expected, IMAGE, bytes(descriptor))
    half(expected, DEFER, 0)
    events.append((RELEASE, pointer))
    word(expected, pointer - 4, FILE_WORDS)
    if pointer == FILES[1]:
        word(expected, BASE, 0)
        word(expected, BASE + 4, FILE_WORDS * 3 + 4)
    uploads.append((DRAW_SYNC, 0, bytes(2)))
    return events, uploads


def texture_case(
    machines, raw_map, resident, flags, sequence, distance, count, mutations=None
):
    map_id, mutations = short(raw_map), mutations or {}
    settings = SETTINGS + map_id * 20
    expected = owned(
        (),
        (
            (PATH - 8, 80),
            (settings - 8, 36),
            (RESIDENT - 8, 18),
            (SEQUENCE - 8, 18),
            (DEPTH - 8, 20),
            (IMAGE - 8, 44),
            (DEFER - 8, 18),
            (BASE - 8, BLOCK_BYTES * 3 + 16),
            (LAST_ALLOCATION - 8, 20),
        ),
    )
    for index in range(3):
        word(
            expected,
            BASE + index * BLOCK_BYTES,
            BASE + (index + 1) * BLOCK_BYTES if index < 2 else 0,
        )
        word(
            expected,
            BASE + index * BLOCK_BYTES + 4,
            FILE_WORDS | (0x80000000 if index < 2 else 0),
        )
    word(expected, LAST_ALLOCATION, FILES[0])
    half(expected, RESIDENT, resident)
    half(expected, SEQUENCE, sequence)
    half(expected, DEFER, -1)
    word(expected, DEPTH, 12345)
    word(expected, settings, distance)
    word(expected, settings + 4, flags)
    data, images = archive(count)
    for pointer in FILES:
        patch(expected, pointer, data)
    for machine in machines:
        machine.events.clear()
        machine.loaded, machine.mutations = 0, mutations
        for address, region in expected.items():
            put(machine, address, bytes(region))

    events, uploads, loaded = [], [], 0
    directory = rf"o:\cdimage\game\stage\map{map_id}".encode() + b"\\"

    def load(name):
        nonlocal loaded
        path = directory + name
        patch(expected, PATH, path + b"\0")
        events.append((LOAD_FILE, path))
        uploads.append((LOAD_FILE, PATH))
        for address, data in mutations.get(loaded, ()):
            patch(expected, address, data)
        bundle_events, bundle_uploads = expect_bundle(
            expected, FILES[loaded], count, images
        )
        events.extend(bundle_events)
        uploads.extend(bundle_uploads)
        loaded += 1

    if map_id == -1:
        half(expected, RESIDENT, -1)
    else:
        patch(expected, PATH, directory + b"\0")
        if resident != map_id:
            load(b"mapTEX.arc")
        active_flags = struct.unpack("<I", peek(expected, settings + 4, 4))[0]
        if active_flags & 2:
            active_sequence = struct.unpack("<h", peek(expected, SEQUENCE, 2))[0]
            load(
                b"mapBGe.arc"
                if active_sequence in (16, 17, 186, 117, 26)
                else b"mapBG.arc"
            )
        word(expected, DEPTH, struct.unpack("<i", peek(expected, settings, 4))[0] >> 4)

    for machine in machines:
        with gpu(machine, machine.load) as actual_uploads:
            machine.checked_call(TEXTURES, raw_map)
        if machine.events != events or actual_uploads != uploads:
            raise ValueError(
                f"map texture file/bundle/upload order differs: {raw_map, resident, flags, sequence, count}"
            )
    verify(machines, expected)


def check_textures(machines):
    checked = 0
    distances = (-2147483648, -17, -1, 0, 15, 16, 2147483647)
    for map_id, resident, flags, sequence in itertools.product(
        (-2, 0, 23, 65559),
        (-1, 0, 23),
        (0, 2, 4, 0xFFFFFFFF),
        (-32768, 15, 16, 17, 18, 26, 117, 186, 32767),
    ):
        texture_case(
            machines,
            map_id,
            resident,
            flags,
            sequence,
            distances[checked % len(distances)],
            checked % 4,
        )
        checked += 1
    for map_id, resident in itertools.product((-1, 65535, -65537), (-1, 0, 4)):
        texture_case(machines, map_id, resident, 2, 16, 22000, 3)
        checked += 1
    for flags, changed_flags in ((0, 2), (2, 0), (2, 2)):
        texture_case(
            machines,
            0,
            -1,
            flags,
            0,
            22000,
            3,
            mutations={
                0: (
                    (SETTINGS + 4, struct.pack("<I", changed_flags)),
                    (SEQUENCE, struct.pack("<h", 17)),
                    (RESIDENT, struct.pack("<h", 13)),
                    (SETTINGS, struct.pack("<i", -17)),
                ),
                1: (
                    (RESIDENT, struct.pack("<h", -7)),
                    (SETTINGS, struct.pack("<i", -2147483648)),
                ),
            },
        )
        checked += 1
    return checked


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before map resource checks")
    machines = [MapResourceMachine(original), MapResourceMachine(rebuilt)]
    print(
        f"Map resources: {check_textures(machines)} texture selection/archive/cleanup cases pass"
    )


if __name__ == "__main__":
    main()
