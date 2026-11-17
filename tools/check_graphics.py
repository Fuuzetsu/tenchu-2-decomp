#!/usr/bin/env python3
"""Check TIM/palette, sprite and loading-screen logic with finite GPU fixtures.

Retail SDK TIM parsing and texture-page arithmetic execute normally. GPU calls,
frame presentation and the loading-screen file read are stubbed; no rendered
output, frame timing or ordinary-play validation is claimed.
"""

from contextlib import contextmanager
import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, Machine, memory_address
from check_memory import BASE, expect_layout, initialize, read, write
from check_memory import MAIN_SYMBOLS as MEMORY_SYMBOLS

LOAD_TIM = 0x80017600
LOAD_BUNDLE = 0x8001779C
CREATE_SPRITE = 0x80017848
DRAW_SPRITE = 0x80017944
FREE_SPRITE = 0x8001796C
LOADING_SCREEN = 0x8001473C
LOAD_FILE = 0x80014F24
LOAD_IMAGE = 0x8006C868
CLEAR_IMAGE = 0x8006C740
DRAW_SYNC = 0x8006C5BC
DISP_MASK = 0x8006C524
SORT_SPRITE = 0x80071E30
PRESENT = 0x80017280
SWAP = 0x80072E40
IMAGE = 0x800945C0
DEFER = 0x8008E4DC
DATA = 0x801C0000
ORDERING_TABLE = 0x801C4000


MAIN_SYMBOLS = {
    **MEMORY_SYMBOLS,
    "LoadTimImage": LOAD_TIM,
    "LoadTimBundle": LOAD_BUNDLE,
    "CreateSprite": CREATE_SPRITE,
    "DrawSprite": DRAW_SPRITE,
    "FreeSprite": FREE_SPRITE,
    "ShowLoadingScreen": LOADING_SCREEN,
    "LoadFile": LOAD_FILE,
    "LoadImage": LOAD_IMAGE,
    "ClearImage": CLEAR_IMAGE,
    "DrawSync": DRAW_SYNC,
    "SetDispMask": DISP_MASK,
    "GsSortSprite": SORT_SPRITE,
    "PresentFrame": PRESENT,
    "GsSwapDispBuff": SWAP,
    "LoadedImage": IMAGE,
    "DeferImageSync": DEFER,
    "MemoryBase": BASE,
    "CurrentOrderingTable": 0x8008EA9C,
    "BackgroundRed": 0x8008E4D8,
    "LoadingImagePath": 0x8001200C,
}


def put(machine, address, data):
    machine.cpu.mem_write(memory_address(address), data)


def get(machine, address, size):
    return bytes(machine.cpu.mem_read(memory_address(address), size))


@contextmanager
def gpu(machine, file_data=None, *, symbols=MAIN_SYMBOLS):
    calls = []
    routes = getattr(machine, "redirects", {})
    entries = (
        symbols["LoadImage"],
        symbols["ClearImage"],
        symbols["DrawSync"],
        symbols["SetDispMask"],
        symbols["GsSortSprite"],
        symbols["PresentFrame"],
        symbols["GsSwapDispBuff"],
        symbols["LoadFile"],
    )
    canonical = {routes.get(entry, entry): entry for entry in entries}

    def hook(cpu, address, size, data):
        address = canonical.get(address)
        if address is None:
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        result = 0
        if address in (symbols["LoadImage"], symbols["ClearImage"]):
            rect = struct.unpack("<4h", get(machine, args[0], 8))
            if address == symbols["LoadImage"]:
                calls.append(
                    (address, rect, get(machine, args[1], rect[2] * rect[3] * 2))
                )
            else:
                calls.append((address, rect, args[1:]))
        elif address == symbols["GsSortSprite"]:
            calls.append((address, get(machine, args[0], 36), args[1:3]))
        elif address == symbols["LoadFile"]:
            assert file_data is not None, "unexpected file read"
            calls.append((address, args[0]))
            result = file_data(machine, args[0]) if callable(file_data) else file_data
        elif address == symbols["GsSwapDispBuff"]:
            calls.append((address,))
        elif address == symbols["DrawSync"]:
            calls.append((address, args[0], get(machine, symbols["DeferImageSync"], 2)))
        else:
            calls.append((address, args[0]))
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    handle = machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook)
    try:
        yield calls
    finally:
        machine.cpu.hook_del(handle)


def make_tim(mode, palette=None, height=9):
    data = bytearray(struct.pack("<II", 16, mode | (8 if palette is not None else 0)))
    if palette is not None:
        width = 256 if mode & 1 else 16
        data += struct.pack(
            "<I4H", 12 + len(palette) * 2, 640, 480, width, len(palette) // width
        )
        data += struct.pack("<" + "H" * len(palette), *palette)
    rect = (640, 96, 5, height)
    pixels = bytes((index * 37) & 255 for index in range(rect[2] * rect[3] * 2))
    data += struct.pack("<I4H", 12 + len(pixels), *rect) + pixels
    return bytes(data)


def palette_cases():
    for mode in (0, 1):
        count = 256 if mode else 16
        for kind in (
            "black",
            "opaque",
            "transparent_black",
            "first_mixed",
            "last_mixed",
            "second_bank",
        ):
            colors = [0] * count if kind == "black" else list(range(count))
            if kind == "transparent_black":
                colors[count // 2] = 0x8000
            elif kind == "first_mixed":
                colors[0] = 0x8001
            elif kind == "last_mixed":
                colors[-1] = 0xFFFF
            elif kind == "second_bank":
                colors += [0x8001] + [1] * (count - 1)
            yield mode, colors
    for mode in (0, 1, 2, 3):
        yield mode, None


def expected_uploads(data, symbols=MAIN_SYMBOLS):
    mode = struct.unpack_from("<I", data, 4)[0]
    palette_size = struct.unpack_from("<I", data, 8)[0] if mode & 8 else 0
    pixel_block = 8 + palette_size
    rect = struct.unpack_from("<4h", data, pixel_block + 4)
    pixels = data[pixel_block + 12 :]
    expected = bytearray(data)
    uploads = [(symbols["LoadImage"], rect, pixels)]
    if palette_size:
        count = 256 if mode & 1 else 16
        colors = list(struct.unpack_from("<" + "H" * count, data, 20))
        if not any(color & 0x7FFF and color & 0x8000 for color in colors):
            for index, color in enumerate(colors):
                if color:
                    struct.pack_into("<H", expected, 20 + index * 2, color | 0x8000)
        uploads.append(
            (
                symbols["LoadImage"],
                struct.unpack_from("<4h", data, 12),
                bytes(expected[20 : 8 + palette_size]),
            )
        )
    return expected, uploads, pixel_block


def check_images(images, symbols=MAIN_SYMBOLS, factory=Machine):
    cases = list(palette_cases())
    for image in images:
        machine = factory(image)
        for mode, palette in cases:
            data = make_tim(mode, palette)
            expected, uploads, pixel_block = expected_uploads(data, symbols=symbols)
            for deferred in (0, 1, -1):
                put(machine, DATA - 8, b"\xa5" * 8 + data + b"\x5a" * 8)
                put(machine, symbols["LoadedImage"], b"\xa5" * 28)
                put(machine, symbols["DeferImageSync"], struct.pack("<h", deferred))
                with gpu(machine, symbols=symbols) as calls:
                    assert (
                        machine.call(symbols["LoadTimImage"], DATA) & 0xFFFFFFFF
                        == symbols["LoadedImage"]
                    )
                assert calls == uploads + (
                    [] if deferred else [(symbols["DrawSync"], 0, b"\0\0")]
                )
                assert (
                    get(machine, DATA - 8, len(data) + 16)
                    == b"\xa5" * 8 + expected + b"\x5a" * 8
                )
                assert read(machine, symbols["LoadedImage"]) == (mode,)
                assert (
                    get(machine, symbols["LoadedImage"] + 4, 8)
                    == data[pixel_block + 4 : pixel_block + 12]
                )
                assert read(machine, symbols["LoadedImage"] + 12) == (
                    DATA + pixel_block + 12,
                )
                if palette is None:
                    assert get(machine, symbols["LoadedImage"] + 16, 12) == b"\xa5" * 12
                else:
                    assert get(machine, symbols["LoadedImage"] + 16, 8) == data[12:20]
                    assert read(machine, symbols["LoadedImage"] + 24) == (DATA + 20,)
    return len(cases) * 3


def sprite_bytes(mode, x, y, width, height, palette_x, palette_y, padding):
    width = (width << (2 - mode)) & 0xFFFF
    page = (mode << 7) | ((y & 0x100) >> 4) | ((x & 0x3FF) >> 6) | ((y & 0x200) << 2)
    return struct.pack(
        "<I5H2B2H4B4HI",
        mode << 24,
        0,
        0,
        width,
        height,
        page,
        ((x & 63) << (2 - mode)) & 255,
        y & 255,
        palette_x & 0xFFFF,
        palette_y & 0xFFFF,
        128,
        128,
        128,
        padding,
        width >> 1,
        height >> 1,
        4096,
        4096,
        0,
    )


def sprite_cases():
    return [
        (0, 0, 0, 0),
        (63, 255, 1, 1),
        (64, 256, 255, 257),
        (1023, 511, 256, 65535),
        (-1, -1, 65535, 65535),
    ]


def check_sprites(images, symbols=MAIN_SYMBOLS, factory=Machine):
    cases = sprite_cases()
    for image in images:
        machine = factory(image)
        for mode in range(3):
            for x, y, width, height in cases:
                initialize(machine, [(1000, False)], symbols=symbols)
                put(machine, symbols["MemoryBase"] + 8, b"\xa5" * 36)
                descriptor = struct.pack(
                    "<IhhHHIhhHHI", mode, x, y, width, height, 0, -1, 511, 16, 1, 0
                )
                put(machine, DATA, descriptor)
                sprite = machine.call(symbols["CreateSprite"], DATA) & 0xFFFFFFFF
                expected = sprite_bytes(mode, x, y, width, height, -1, 511, 0xA5)
                assert (
                    sprite == symbols["MemoryBase"] + 8
                    and get(machine, sprite, 36) == expected
                )
                assert get(machine, DATA, len(descriptor)) == descriptor
                write(machine, symbols["CurrentOrderingTable"], ORDERING_TABLE)
                with gpu(machine, symbols=symbols) as calls:
                    machine.call(symbols["DrawSprite"], sprite, 0x12345678)
                assert calls == [
                    (symbols["GsSortSprite"], expected, (ORDERING_TABLE, 0x5678))
                ]
                machine.call(symbols["FreeSprite"], sprite)
                expect_layout(machine, [(1000, False)], symbols=symbols)
    return len(cases) * 3


def check_bundles(images, symbols=MAIN_SYMBOLS, factory=Machine):
    for image in images:
        machine = factory(image)
        for count in (0, 1, 2):
            for relocated in (False, True):
                initialize(machine, [(1000, True), (1000, False)], symbols=symbols)
                bundle = symbols["MemoryBase"] + 8
                data = bytearray((count + 1) * 4)
                struct.pack_into(
                    "<I", data, 0, count | (0x80000000 if relocated else 0)
                )
                uploads = []
                for index in range(count):
                    offset = len(data)
                    struct.pack_into(
                        "<I",
                        data,
                        4 + index * 4,
                        bundle + offset if relocated else offset - 4,
                    )
                    tim = make_tim(index, list(range(256 if index else 16)), height=10)
                    _, expected, _ = expected_uploads(tim, symbols=symbols)
                    uploads += expected
                    data += tim
                put(machine, bundle, bytes(data))
                put(machine, symbols["DeferImageSync"], b"\xff\xff")
                with gpu(machine, symbols=symbols) as calls:
                    assert machine.call(symbols["LoadTimBundle"], bundle) == count
                assert calls == uploads + [(symbols["DrawSync"], 0, b"\0\0")]
                expect_layout(machine, [(2002, False)], symbols=symbols)
                assert read(machine, bundle) == (count | 0x80000000,)
    return 6


def check_loading(images, symbols=MAIN_SYMBOLS, factory=Machine):
    for image in images:
        for height in (144, 152):
            machine = factory(image)
            tim = make_tim(0, list(range(16)), height)
            words = (len(tim) + 3) // 4
            initialize(machine, [(words, True), (1000, False)], symbols=symbols)
            pointer = symbols["MemoryBase"] + 8
            put(machine, pointer, tim)
            put(machine, symbols["BackgroundRed"], b"\xaa\xbb\xcc")
            write(machine, symbols["CurrentOrderingTable"], ORDERING_TABLE)
            _, uploads, _ = expected_uploads(tim, symbols=symbols)
            with gpu(machine, file_data=pointer, symbols=symbols) as calls:
                machine.call(symbols["ShowLoadingScreen"])
            expected = [
                (symbols["SetDispMask"], 0),
                (symbols["ClearImage"], (0, 0, 1024, 512), (0, 0, 0)),
                (symbols["DrawSync"], 0, b"\0\0"),
                (symbols["LoadFile"], symbols["LoadingImagePath"]),
            ]
            expected += uploads + [(symbols["DrawSync"], 0, b"\0\0")]
            sprite = bytearray(sprite_bytes(0, 640, 96, 5, height, 640, 480, 0))
            struct.pack_into("<H", sprite, 10, height // 9)
            struct.pack_into("<h", sprite, 6, 88)
            struct.pack_into("<h", sprite, 26, (height // 9) >> 1)
            for index in range(9):
                struct.pack_into("<h", sprite, 4, index * 20 - 80)
                expected.append(
                    (symbols["GsSortSprite"], bytes(sprite), (ORDERING_TABLE, 0))
                )
                sprite[15] = (sprite[15] + height // 9) & 255
            expected += [
                (symbols["PresentFrame"], 0),
                (symbols["GsSwapDispBuff"],),
                (symbols["SetDispMask"], 1),
            ]
            assert calls == expected
            assert get(machine, symbols["BackgroundRed"], 3) == b"\0\0\0"
            expect_layout(machine, [(words + 1002, False)], symbols=symbols)
    return 2


def check():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before graphics checks")
    images = (original, rebuilt)
    tims = check_images(images)
    sprites = check_sprites(images)
    bundles = check_bundles(images)
    loading = check_loading(images)
    print(
        f"Graphics: {tims} TIM/palette cases, {sprites} sprite cases, {bundles} bundle cases and {loading} loading-screen sequences pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    check()
