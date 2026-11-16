#!/usr/bin/env python3
"""Check screen-effect patterns, packet chains and framebuffer-blend timing.

Actual SDK work access, packet merging, mask commands and clamp instructions
execute. These are owned CPU instruction fixtures; they do not validate
GPU pixels, captured screen effects or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_gpu_packets import (
    MAIN_SYMBOLS as PACKET_SYMBOLS,
    DEPTHS,
    SOURCE,
    PacketMachine,
    integer,
    link,
    sample,
    setup as setup_packets,
    texture_page,
)
from check_graphics import put

BLEND, PREPARE, PATTERNED, COLOR, INIT = (
    0x8003B3DC,
    0x8003B89C,
    0x8003BA58,
    0x8003BDDC,
    0x8003BF20,
)
MERGE, MASK, CLAMP = 0x8006F460, 0x8006F4A0, 0x8002F604
CELLS, CACHE, PREVIOUS, TICK, DRAW_PAGE = (
    0x800C4B90,
    0x8008E924,
    0x8008E920,
    0x8008EAA4,
    0x8008EA94,
)
TEMPLATES = (0x800C52E0, 0x800C5310, 0x800C52F8, 0x800C5350, 0x800C5390, 0x800C53A8)
SCRATCH = 0x1F800000

TEMPLATE_NAMES = (
    "ScreenBlendPage0Left",
    "ScreenBlendPage0Right",
    "ScreenBlendPage1UpperLeft",
    "ScreenBlendPage1LowerLeft",
    "ScreenBlendPage1UpperRight",
    "ScreenBlendPage1LowerRight",
)
MAIN_SYMBOLS = {
    **PACKET_SYMBOLS,
    **dict(zip(TEMPLATE_NAMES, TEMPLATES)),
    "DrawScreenBlend": BLEND,
    "PrepareScreenBlend": PREPARE,
    "DrawPatternedScreenBlend": PATTERNED,
    "DrawColorScreenBlend": COLOR,
    "InitScreenBlendPattern": INIT,
    "MargePrim": MERGE,
    "SetDrawStp": MASK,
    "ClampInt": CLAMP,
    "ScreenBlendCells": CELLS,
    "ScreenBlendPattern": CACHE,
    "ScreenBlendTick": PREVIOUS,
    "GameTick": TICK,
    "DrawingPage": DRAW_PAGE,
}


def templates(symbols):
    return tuple(symbols[name] for name in TEMPLATE_NAMES)


class ScreenMachine(PacketMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.cpu.mem_map(SCRATCH, 0x1000)
        self.screen_entries = {
            self.redirects.get(symbols[name], symbols[name]): name
            for name in (
                "PrepareScreenBlend",
                "InitScreenBlendPattern",
                "MargePrim",
                "SetDrawStp",
                "ClampInt",
            )
        }
        for entry in self.screen_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe_screen, begin=entry, end=entry
            )

    def observe_screen(self, cpu, address, size, data):
        name = self.screen_entries[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if name == "PrepareScreenBlend":
            self.events.append(("prepare", signed(args[0])))
        elif name == "InitScreenBlendPattern":
            self.events.append(("pattern", args[0], short(args[1])))
        elif name == "ClampInt":
            self.events.append(("clamp", *map(signed, args)))
        else:
            self.events.append(("merge" if name == "MargePrim" else "mask", *args[:2]))


def setup(machines, cache=-2, length=4, symbols=MAIN_SYMBOLS):
    expected = setup_packets(machines, symbols=symbols)
    for base, size in (
        (symbols["ScreenBlendCells"] - 8, 656),
        (symbols["ScreenBlendTick"] - 8, 24),
        (templates(symbols)[0] - 8, 232),
    ):
        expected[base] = bytearray((i * 37 + 17) & 255 for i in range(size))
    word(expected, symbols["ScreenBlendPattern"], cache)
    word(expected, symbols["ScreenBlendTick"], 10)
    word(expected, symbols["GameTick"], 11)
    patch(expected, symbols["DrawingPage"], struct.pack("<h", 0))
    for address in templates(symbols):
        patch(expected, address + 3, bytes([length]))
        patch(expected, address + 7, b"\x66")
    scratch = bytearray((i * 17 + 53) & 255 for i in range(1024))
    for machine in machines:
        for base, region in expected.items():
            put(machine, base, bytes(region))
        machine.cpu.mem_write(SCRATCH, bytes(scratch))
    return expected, scratch


def pattern(expected, destination, mode):
    mode = short(mode)
    if mode not in range(5):
        return
    for row, column in itertools.product(range(8), repeat=2):
        if mode == 0:
            delay, corners = 0, (0, 0, 0, 0)
        elif mode == 1:
            delay = 2 * min(column, 7 - column)
            corners = (0, 2, 0, 2) if column < 4 else (2, 0, 2, 0)
        elif mode == 2:
            delay = 2 * min(row, 7 - row)
            corners = (0, 0, 2, 2) if row < 4 else (2, 2, 0, 0)
        elif mode == 3:
            delay = 7 - abs(row - column)
            corners = (1, 2 if row > column else 0, 2 if row < column else 0, 1)
        else:
            delay = min(column, 7 - column) + min(row, 7 - row)
            corners = (
                ((0, 1, 1, 2), (1, 0, 2, 1)),
                ((1, 2, 0, 1), (2, 1, 1, 0)),
            )[row >= 4][column >= 4]
        patch(
            expected,
            destination + (row * 8 + column) * 10,
            struct.pack("<5h", delay, *corners),
        )


def patterned(expected, scratch, intensity, mode, blend, depth, symbols=MAIN_SYMBOLS):
    events = []
    mode = short(mode)
    if signed(integer(expected, symbols["ScreenBlendPattern"])) != mode:
        events.append(("pattern", symbols["ScreenBlendCells"], mode))
        pattern(expected, symbols["ScreenBlendCells"], mode)
        word(expected, symbols["ScreenBlendPattern"], mode)
    start = packet = integer(expected, symbols["SDKWorkBase"])
    events.append(("get", start))
    for row, column in itertools.product(range(8), repeat=2):
        delay, *corners = struct.unpack(
            "<5h",
            sample(expected, symbols["ScreenBlendCells"] + (row * 8 + column) * 10, 10),
        )
        value = short(intensity) - delay * 8
        events.append(("clamp", 0, 255, value))
        level = min(255, max(0, value))
        scratch[3], scratch[7] = 8, 0x3A
        for index, (dx, dy) in enumerate(((0, 0), (40, 0), (0, 30), (40, 30))):
            value = level - corners[index] * 8
            events.append(("clamp", 0, 255, value))
            shade = min(255, max(0, value))
            scratch[4 + index * 8 : 7 + index * 8] = bytes([shade]) * 3
            struct.pack_into(
                "<2h",
                scratch,
                8 + index * 8,
                column * 40 - 160 + dx,
                row * 30 - 120 + dy,
            )
        patch(expected, packet, bytes(scratch[:36]))
        link(expected, packet, depth)
        packet += 36
    struct.pack_into("<4h", scratch, 36, -160, 120, 40, 30)
    end = texture_page(expected, packet, depth, blend)
    word(expected, symbols["SDKWorkBase"], end)
    events.append(("set", end, start))
    return events


def flat_quad(expected, packet, color):
    patch(expected, packet + 3, b"\x05")
    word(expected, packet + 4, 0x2A000000 | (color & 0xFFFFFF))
    patch(
        expected,
        packet + 8,
        struct.pack("<8h", -160, -120, 160, -120, -160, 120, 160, 120),
    )


def color_blend(expected, color, blend, depth, symbols=MAIN_SYMBOLS):
    start = integer(expected, symbols["SDKWorkBase"])
    flat_quad(expected, start, color)
    link(expected, start, depth)
    end = texture_page(expected, start + 24, depth, blend)
    word(expected, symbols["SDKWorkBase"], end)
    return [("get", start), ("set", end, start)]


def merge(expected, first, second):
    length = sample(expected, first + 3, 1)[0] + sample(expected, second + 3, 1)[0] + 1
    if length <= 16:
        patch(expected, first + 3, bytes([length]))
        word(expected, second, 0)


def mask(expected, packet, enabled, depth):
    patch(expected, packet + 3, b"\x02")
    word(expected, packet + 4, 0xE6000000 | enabled)
    word(expected, packet + 8, 0)
    link(expected, packet, depth)


def prepare(expected, depth, symbols=MAIN_SYMBOLS):
    start = integer(expected, symbols["SDKWorkBase"])
    mask(expected, start, 0, depth)
    page, quad = start + 12, start + 20
    flat_quad(expected, quad, 0)
    patch(expected, page + 3, b"\x01")
    word(expected, page + 4, 0xE1000320)
    merge(expected, page, quad)
    link(expected, page, depth)
    mask(expected, start + 44, 1, depth)
    word(expected, symbols["SDKWorkBase"], start + 56)
    return [
        ("prepare", depth),
        ("get", start),
        ("mask", start, 0),
        ("merge", page, quad),
        ("mask", start + 44, 1),
        ("set", start + 56, start),
    ]


def framebuffer_blend(expected, intensity, blend, depth, symbols=MAIN_SYMBOLS):
    events = prepare(expected, 0, symbols)
    tick, previous = (
        integer(expected, symbols["GameTick"]),
        integer(expected, symbols["ScreenBlendTick"]),
    )
    word(expected, symbols["ScreenBlendTick"], tick)
    if signed(tick - previous) >= 9:
        return events
    start = packet = integer(expected, symbols["SDKWorkBase"])
    events.append(("get", start))
    page = struct.unpack("<h", sample(expected, symbols["DrawingPage"], 2))[0]
    sprites = (
        zip(templates(symbols)[:2], (0x100, 0x102))
        if page == 0
        else zip(templates(symbols)[2:], (0x100, 0x110, 0x102, 0x112))
    )
    for source, texture in sprites:
        patch(expected, packet + 8, sample(expected, source, 20))
        patch(expected, packet + 12, bytes([intensity & 255]) * 3)
        patch(expected, packet + 3, b"\x01")
        word(expected, packet + 4, 0xE1000200 | ((blend & 3) << 5) | texture)
        merge(expected, packet, packet + 8)
        events.append(("merge", packet, packet + 8))
        link(expected, packet, depth)
        packet += 28
    word(expected, symbols["SDKWorkBase"], packet)
    events.append(("set", packet, start))
    return events


def run(machines, expected, scratch, entry, args, events):
    for machine in machines:
        machine.events.clear()
        machine.checked_call(entry, *args)
        if machine.events != events:
            index, actual, wanted = next(
                (i, a, b)
                for i, (a, b) in enumerate(
                    itertools.zip_longest(machine.events, events)
                )
                if a != b
            )
            raise ValueError(
                f"screen call {index} differs at {entry:#x}: {actual} != {wanted}"
            )
        if bytes(machine.cpu.mem_read(SCRATCH, len(scratch))) != scratch:
            raise ValueError(f"screen scratchpad fields/guards differ at {entry:#x}")
    verify(machines, expected)


def check_patterns(machines, symbols=MAIN_SYMBOLS):
    count = 0
    modes = (-32768, -1, 0, 1, 2, 3, 4, 5, 32767, 0x10000, 0x10004)
    for mode, destination in itertools.product(
        modes, (symbols["ScreenBlendCells"], SOURCE)
    ):
        expected, scratch = setup(machines, symbols=symbols)
        pattern(expected, destination, mode)
        run(
            machines,
            expected,
            scratch,
            symbols["InitScreenBlendPattern"],
            (destination, mode),
            [("pattern", destination, short(mode))],
        )
        count += 1
    return count


def check_patterned(machines, symbols=MAIN_SYMBOLS):
    count = 0
    levels = (
        -32768,
        -1,
        0,
        7,
        8,
        15,
        16,
        47,
        48,
        63,
        64,
        127,
        128,
        254,
        255,
        256,
        32767,
        0x10000,
        0x1FFFF,
    )
    for mode, level, cached in itertools.product(
        (-1, 0, 1, 2, 3, 4, 5, 0x10001), levels, (False, True)
    ):
        expected, scratch = setup(
            machines, cache=short(mode) if cached else -2, symbols=symbols
        )
        blend, depth = count % 4, DEPTHS[count % len(DEPTHS)]
        events = patterned(expected, scratch, level, mode, blend, depth, symbols)
        run(
            machines,
            expected,
            scratch,
            symbols["DrawPatternedScreenBlend"],
            (level, mode, blend, depth),
            events,
        )
        count += 1
    return count


def check_colors(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for color, blend, depth in itertools.product(
        (0, 1, 0x123456, 0xFFFFFF, 0xFF998877), (-1, 0, 1, 2, 3, 0x10000), DEPTHS
    ):
        expected, scratch = setup(machines, symbols=symbols)
        events = color_blend(expected, color, blend, depth, symbols)
        run(
            machines,
            expected,
            scratch,
            symbols["DrawColorScreenBlend"],
            (color, 0x76543210, blend, depth),
            events,
        )
        count += 1
    return count


def check_framebuffer(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for depth in DEPTHS:
        expected, scratch = setup(machines, symbols=symbols)
        events = prepare(expected, depth, symbols)
        run(
            machines, expected, scratch, symbols["PrepareScreenBlend"], (depth,), events
        )
        count += 1
    ticks = (
        (0, 0),
        (9, 10),
        (10, 9),
        (18, 10),
        (19, 10),
        (1000, 10),
        (0x80000000, 0x7FFFFFFF),
        (0x7FFFFFFF, 0x80000000),
    )
    for page, (tick, previous), length in itertools.product(
        (0, 1, -1, 2), ticks, (0, 4, 14, 15, 255)
    ):
        expected, scratch = setup(machines, length=length, symbols=symbols)
        word(expected, symbols["GameTick"], tick, machines)
        word(expected, symbols["ScreenBlendTick"], previous, machines)
        patch(expected, symbols["DrawingPage"], struct.pack("<h", page), machines)
        intensity, blend, depth = (
            (-1, 0, 64, 255, 256)[count % 5],
            count % 4,
            DEPTHS[count % len(DEPTHS)],
        )
        events = framebuffer_blend(expected, intensity, blend, depth, symbols)
        run(
            machines,
            expected,
            scratch,
            symbols["DrawScreenBlend"],
            (intensity, 0x12345678, blend, depth),
            events,
        )
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before screen-effect checks")
    machines = [ScreenMachine(original), ScreenMachine(rebuilt)]
    patterns = check_patterns(machines)
    draws = check_patterned(machines)
    colors = check_colors(machines)
    frames = check_framebuffer(machines)
    print(
        f"Screen effects: {patterns} patterns, {draws} patterned overlays, {colors} color overlays and {frames} mask/framebuffer cases pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    main()
