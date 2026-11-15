#!/usr/bin/env python3
"""Check effect texture templates and resource initialization with owned TIMs.

Actual allocator, bundle relocation, TIM parser/loader, texture setup, SDK packet
initialization and effect reset execute. File acquisition and GPU uploads/sync
reuse the graphics fixture boundaries. No game assets or play evidence are used.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import (
    CALLBACK,
    CURSOR,
    LIST,
    RESET,
    SLOTS,
    STORAGE,
    WEATHER,
    patch,
    verify,
    word,
)
from check_geometry import ROOT
from check_graphics import (
    DEFER,
    DRAW_SYNC,
    IMAGE,
    LOAD_FILE,
    LOAD_TIM,
    expected_uploads,
    get,
    gpu,
    make_tim,
    put,
)
from check_memory import ALLOCATE, BASE, RELEASE, expect_layout, initialize
from check_screen_effects import TEMPLATES
from check_water_effects import peek

INIT, SPRITE, GOURAUD, FLAT, SET_SPRITE = (
    0x8003A44C,
    0x80043154,
    0x8004324C,
    0x800433C4,
    0x8006F3C0,
)
PENDING, PATH = 0x8008E910, 0x800129E4
SOURCE, DESTINATION = 0x801C0008, 0x801C0108
SIZES = {SPRITE: 36, GOURAUD: 52, FLAT: 40}
# Archive entry, template initializer, destinations and blend attribute. The
# order is the retail resource sequence; entries 11 and 31 are not loaded here.
RESOURCES = (
    (16, SPRITE, (0x800C5268, 0x800C52B8), 5),
    (18, SPRITE, (0x800C5610,), 0),
    (33, SPRITE, (0x800C51F0,), 5),
    (20, SPRITE, (0x800C55C0,), 5),
    (32, SPRITE, (0x800C5240,), 5),
    (22, SPRITE, (0x800C53C0,), 5),
    (23, SPRITE, (0x800C5448,), 5),
    (24, SPRITE, (0x800C5470,), 6),
    (12, SPRITE, (0x800C5138,), 5),
    (13, SPRITE, (0x800C515C,), 5),
    (14, SPRITE, (0x800C5180,), 5),
    (15, SPRITE, (0x800C51A4, 0x800C51C8), 5),
    (30, SPRITE, (0x800C53E8,), 4),
    *((index, SPRITE, (0x800C5038 + (index - 6) * 36,), 5) for index in range(6, 11)),
    (25, SPRITE, (0x800C50EC,), 6),
    (19, SPRITE, (0x800C5598,), 5),
    (21, SPRITE, (0x800C55E8,), 5),
    (17, FLAT, (0x800C5218,), 5),
    (29, SPRITE, (0x800C5570,), 5),
    (34, SPRITE, (0x800C5498,), 5),
    (35, FLAT, (0x800C5548,), 5),
    (26, FLAT, (0x800C54E8,), 5),
    (0, GOURAUD, (0x800C5410,), 5),
    (28, GOURAUD, (0x800C5510,), 6),
    (1, SPRITE, (0x800C5290,), 0),
    (2, FLAT, (0x800C5328,), 5),
    (3, FLAT, (0x800C5110,), 5),
    (4, FLAT, (0x800C5010,), 5),
    (5, 0, (), 0),
    (27, SPRITE, (0x800C6B10,), 0),
)


class ResourceMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.events = []
        for entry in (
            ALLOCATE,
            RELEASE,
            RESET,
            LOAD_FILE,
            LOAD_TIM,
            SPRITE,
            GOURAUD,
            FLAT,
            SET_SPRITE,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe, begin=entry, end=entry
            )

    def call(self, address, *arguments, instruction_limit=100000):
        return super().call(
            address,
            *arguments,
            instruction_limit=400000 if address == INIT else instruction_limit,
        )

    def observe(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if address == RESET:
            self.events.append((address, read(self, STORAGE, "<I")[0]))
        elif address == LOAD_FILE:
            self.events.append(
                (
                    address,
                    args[0],
                    read(self, PENDING, "<h")[0],
                    read(self, STORAGE, "<I")[0],
                )
            )
        elif address in SIZES:
            self.events.append((address, *args))
        else:
            self.events.append((address, args[0]))


def template(before, entry, descriptor, blend):
    mode, x, y, width, height, _, cx, cy, _, _, _ = struct.unpack(
        "<IhhHHIhhHHI", descriptor
    )
    scale = (2 - mode) & 31
    page = ((mode & 3) << 7) | ((y & 256) >> 4) | ((x & 1023) >> 6) | ((y & 512) << 2)
    if entry == SPRITE:
        result = bytearray(before)
        width = (width << scale) & 65535
        struct.pack_into(
            "<I5H2B2H",
            result,
            0,
            ((mode << 24) | (blend << 28)) & 0xFFFFFFFF,
            0,
            0,
            width,
            height,
            page,
            ((x & 63) << scale) & 255,
            y & 255,
            cx & 65535,
            cy & 65535,
        )
        result[20:23] = bytes((128, 128, 128))
        struct.pack_into("<4HI", result, 24, width >> 1, height >> 1, 4096, 4096, 0)
    else:
        result = bytearray(SIZES[entry])
        u = (x << 2) & ((1 << ((8 - mode) & 31)) - 1)
        right = u + (width << scale) - 1
        bottom = y + height - 1
        positions = (12, 24, 36, 48) if entry == GOURAUD else (12, 20, 28, 36)
        for offset, (px, py) in zip(
            positions, ((u, y), (right, y), (u, bottom), (right, bottom)), strict=True
        ):
            result[offset : offset + 2] = bytes((px & 255, py & 255))
        struct.pack_into("<H", result, positions[1] + 2, page | ((blend & 3) << 5))
        struct.pack_into("<H", result, 14, ((cy << 6) | ((cx >> 4) & 63)) & 65535)
        for offset in (4, 16, 28, 40) if entry == GOURAUD else (4,):
            result[offset : offset + 3] = bytes((128, 128, 128))
    return bytes(result)


def check_templates(machines):
    count = 0
    samples = (
        (0, 0, 0, 0),
        (63, 255, 1, 1),
        (64, 256, 255, 257),
        (-32768, 32767, 65535, 65535),
        (-1, -1, 32768, 256),
    )
    for entry, mode, blend, sample in itertools.product(
        SIZES,
        (0, 1, 2, 3, 8, 31, 32, 0xFFFF0001),
        (-2147483648, -1, 0, 5, 6, 0x10000001),
        samples,
    ):
        descriptor = struct.pack(
            "<IhhHHIhhHHI", mode, *sample, 0x801A0010, -1, -32768, 16, 1, 0x801A1000
        )
        before = bytes((i * 53 + 19) & 255 for i in range(SIZES[entry]))
        expected = template(before, entry, descriptor, blend)
        for machine in machines:
            put(machine, SOURCE - 8, b"\x69" * 8 + descriptor + b"\x96" * 8)
            put(machine, DESTINATION - 8, b"\x71" * 8 + before + b"\x17" * 8)
            machine.checked_call(entry, DESTINATION, SOURCE, blend)
            if (
                get(machine, DESTINATION - 8, len(expected) + 16)
                != b"\x71" * 8 + expected + b"\x17" * 8
                or get(machine, SOURCE - 8, 44)
                != b"\x69" * 8 + descriptor + b"\x96" * 8
            ):
                raise ValueError(
                    f"effect template/guards differ: {entry:#x}, {mode}, {blend}, {sample}"
                )
        count += 1
    return count


def archive_bytes(variant):
    archive = bytearray(4 + 36 * 4)
    struct.pack_into("<I", archive, 0, 36)
    offsets, images = [], []
    for i in range(36):
        mode = (i + variant) % 3
        palette = ([0, 1, 0x8000, 0x7FFF] * (64 if mode else 4)) if mode < 2 else None
        image = bytearray(make_tim(mode, palette, height=1 + i % 4))
        pixel_at = 8 + (struct.unpack_from("<I", image, 8)[0] if palette else 0)
        struct.pack_into(
            "<2H", image, pixel_at + 4, (i * 31 + 63) & 1023, (i * 17 + 250) & 511
        )
        if palette:
            struct.pack_into("<2H", image, 12, (i * 16) & 1023, (i * 7 + 480) & 511)
        offsets.append(len(archive))
        images.append(bytes(image))
        struct.pack_into("<I", archive, 4 + i * 4, len(archive) - 4)
        archive += image
        archive += bytes(-len(archive) % 4)
    return archive, offsets, images


def check_initialization(machines):
    count = 0
    for pending, deferred, variant in itertools.product((0, 1, -1), (0, 1), range(3)):
        archive, offsets, images = archive_bytes(variant)
        file_words, free_words = 8192, 16384
        file_at, pool = BASE + 8, BASE + (file_words + 2) * 4 + 8
        expected = {
            base: bytearray((i * 29 + 71) & 255 for i in range(size))
            for base, size in (
                (0x800C4E08, 0x838),
                (0x800C6B08, 52),
                (0x8008E908, 36),
                (STORAGE - 8, 40),
                (IMAGE - 8, 44),
                (pool, 64 * 248),
                (DEFER - 8, 18),
            )
        }
        patch(expected, PENDING, struct.pack("<h", pending))
        patch(expected, DEFER, struct.pack("<h", deferred))
        for machine in machines:
            initialize(machine, [(file_words, True), (free_words, False)])
            put(machine, file_at, bytes(archive))
            for base, region in expected.items():
                put(machine, base, bytes(region))
            machine.events.clear()
        calls, uploads = [(ALLOCATE, 64 * 248)], []
        word(expected, STORAGE, pool)
        if pending:
            patch(expected, PENDING, bytes(2))
            calls.append((LOAD_FILE, PATH, 0, pool))
            uploads.append((LOAD_FILE, PATH))
            descriptor = bytearray(expected[IMAGE - 8][8:36])
            struct.pack_into("<I", archive, 0, 0x80000024)
            for i, offset in enumerate(offsets):
                struct.pack_into("<I", archive, 4 + i * 4, file_at + offset)
            for index, entry, destinations, blend in RESOURCES:
                pointer = file_at + offsets[index]
                calls.append((LOAD_TIM, pointer))
                changed, submissions, pixel_at = expected_uploads(images[index])
                archive[offsets[index] : offsets[index] + len(changed)] = changed
                uploads += submissions + (
                    [] if deferred else [(DRAW_SYNC, 0, bytes(2))]
                )
                mode = struct.unpack_from("<I", changed, 4)[0]
                struct.pack_into("<I", descriptor, 0, mode & 3)
                descriptor[4:12] = changed[pixel_at + 4 : pixel_at + 12]
                struct.pack_into("<I", descriptor, 12, pointer + pixel_at + 12)
                if mode & 8:
                    descriptor[16:24] = changed[12:20]
                    struct.pack_into("<I", descriptor, 24, pointer + 20)
                for destination in destinations:
                    calls.append((entry, destination, IMAGE, blend))
                    before = peek(expected, destination, SIZES[entry])
                    patch(
                        expected,
                        destination,
                        template(before, entry, descriptor, blend),
                    )
                if index == 2:
                    destination = 0x800C5368
                    calls.append((SPRITE, destination, IMAGE, 5))
                    patch(
                        expected,
                        destination,
                        template(
                            peek(expected, destination, SIZES[SPRITE]),
                            SPRITE,
                            descriptor,
                            5,
                        ),
                    )
                if index == 33:
                    patch(expected, destinations[0] + 20, bytes((40, 40, 40)))
                if index in (21, 29):
                    patch(expected, destinations[0] + 26, bytes(descriptor[10:12]))
                if index == 5:
                    cx, cy = struct.unpack_from("<2h", descriptor, 16)
                    patch(expected, 0x8008EB18, bytes(descriptor[16:20]))
                    patch(
                        expected,
                        0x8008EB20,
                        struct.pack("<H", ((cy << 6) | ((cx >> 4) & 63)) & 65535),
                    )
            patch(expected, IMAGE, bytes(descriptor))
            patch(expected, 0x800C6B18, struct.pack("<2H", 4, 5))
            patch(expected, 0x800C6B28, struct.pack("<2h", 2, 3))
            calls.append((RELEASE, file_at))
            for destination, x, y, u, v, height in zip(
                TEMPLATES,
                (-160, 0, -160, -160, 0, 0),
                (-120, -120, -120, -104, -120, -104),
                (0, 32, 0, 0, 32, 32),
                (0, 0, 240, 0, 240, 0),
                (240, 240, 16, 224, 16, 224),
                strict=True,
            ):
                calls.append((SET_SPRITE, destination))
                patch(expected, destination + 3, b"\x04")
                patch(expected, destination + 4, bytes((64, 64, 64, 0x66)))
                patch(expected, destination + 8, struct.pack("<2h2B", x, y, u, v))
                patch(expected, destination + 16, struct.pack("<2h", 160, height))
        calls.append((RESET, pool))
        for i in range(64):
            word(expected, pool + i * 248 + 4, -1)
            word(expected, SLOTS + i * 4, pool + i * 248)
        word(expected, LIST + 8, 0)
        word(expected, CURSOR, SLOTS)
        word(expected, CALLBACK, 0)
        patch(expected, WEATHER, bytes(2))
        for machine in machines:
            with gpu(machine, file_at) as actual_uploads:
                machine.checked_call(INIT)
            if machine.events != calls or actual_uploads != uploads:
                raise ValueError(
                    f"effect initialization call/upload order differs: {pending, deferred, variant}"
                )
            if get(machine, file_at, len(archive)) != archive:
                raise ValueError("effect archive relocation/palette bytes differ")
            expect_layout(
                machine,
                [(file_words, not pending), (3968, True), (free_words - 3970, False)],
            )
        verify(machines, expected)
        # A later mission allocates again with the image flag already cleared.
        # The freed archive can become the next pool; the previous pool is retained.
        next_pool = file_at if pending else pool + 64 * 248 + 8
        expected[next_pool] = bytearray(get(machines[0], next_pool, 64 * 248))
        word(expected, STORAGE, next_pool)
        for i in range(64):
            word(expected, next_pool + i * 248 + 4, -1)
            word(expected, SLOTS + i * 4, next_pool + i * 248)
        for machine in machines:
            machine.events.clear()
            with gpu(machine, file_at) as actual_uploads:
                machine.checked_call(INIT)
            if (
                machine.events != [(ALLOCATE, 64 * 248), (RESET, next_pool)]
                or actual_uploads
            ):
                raise ValueError(
                    "repeated effect initialization reloaded images or changed call order"
                )
            expect_layout(
                machine,
                [
                    (3968, True),
                    (file_words - 3970, False),
                    (3968, True),
                    (free_words - 3970, False),
                ]
                if pending
                else [
                    (file_words, True),
                    (3968, True),
                    (3968, True),
                    (free_words - 7940, False),
                ],
            )
        verify(machines, expected)
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before resource checks")
    machines = [ResourceMachine(original), ResourceMachine(rebuilt)]
    templates = check_templates(machines)
    initializations = check_initialization(machines)
    print(
        f"Effect resources: {templates} template/UV cases and {initializations} complete allocation/archive/TIM/reset sequences ({initializations * 2} initializations) pass"
    )


if __name__ == "__main__":
    main()
