#!/usr/bin/env python3
"""Check effect primitive packets, DMA links and work-buffer advancement.

The retail work-base getter/setter execute directly. Expectations cover packet
bytes, retained fields, signed arguments, source overlap, ordering-table aliases
and consecutive submissions. These are CPU instruction fixtures, not GPU output
or ordinary-play validation.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_model_draw import CURRENT_OT, GET_WORK, WORK_BASE

SET_WORK = 0x80073F90
POINT, RECTANGLE, LINE = 0x80043518, 0x8004368C, 0x80043808
PAGE, TEXTURED, FLAT_TEXTURED, FLAT = 0x8004396C, 0x80043A68, 0x80043B70, 0x80043C7C
PRIMITIVES = {
    POINT: (12, 0x68),
    RECTANGLE: (16, 0x60),
    LINE: (20, 0x50),
    TEXTURED: (52, 0x3C),
    FLAT_TEXTURED: (40, 0x2C),
    FLAT: (24, 0x28),
}
BASE, SOURCE, PACKET, TAGS, OT = (
    0x80130000,
    0x80130100,
    0x80131000,
    0x80132000,
    0x80133000,
)
BLENDS = (-0x80000000, -32768, -1, 0, 1, 2, 3, 4, 5, 6, 7, 0x10000, 0x10001)
DEPTHS = (-32, -1, 0, 1, 255, 0x40000003, 0x7FFFFFFF)

MAIN_SYMBOLS = {
    "DrawPointTile": POINT,
    "DrawRectangleTile": RECTANGLE,
    "DrawGouraudLine": LINE,
    "DrawTexturePage": PAGE,
    "DrawTexturedQuad": TEXTURED,
    "DrawFlatTexturedQuad": FLAT_TEXTURED,
    "DrawFlatQuad": FLAT,
    "GsGetWorkBase": GET_WORK,
    "GsSetWorkBase": SET_WORK,
    "SDKWorkBase": WORK_BASE,
    "CurrentOrderingTable": CURRENT_OT,
}


def primitive_info(symbols):
    return {
        symbols[name]: (size, code)
        for name, size, code in (
            ("DrawPointTile", 12, 0x68),
            ("DrawRectangleTile", 16, 0x60),
            ("DrawGouraudLine", 20, 0x50),
            ("DrawTexturedQuad", 52, 0x3C),
            ("DrawFlatTexturedQuad", 40, 0x2C),
            ("DrawFlatQuad", 24, 0x28),
        )
    }


class PacketMachine(ThinkingMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, gp=gp)
        self.symbols = symbols
        self.packet_symbols = symbols
        self.events = []
        self.redirects = {}
        for address, code, entries in sources:
            self.load_source(address, code, entries)
            for original, offset in entries:
                self.redirects[original] = address + offset
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
                )
        for name in ("GsGetWorkBase", "GsSetWorkBase"):
            entry = symbols[name]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def observe(self, cpu, address, size, data):
        symbols = getattr(self, "packet_symbols", MAIN_SYMBOLS)
        current = read(self, symbols["SDKWorkBase"], "<I")[0]
        self.events.append(
            ("get", current)
            if address == symbols["GsGetWorkBase"]
            else ("set", cpu.reg_read(mips.UC_MIPS_REG_A0), current)
        )


def setup(machines, tags=TAGS, symbols=MAIN_SYMBOLS):
    expected = {
        base: bytearray((i * 29 + 71) & 255 for i in range(size))
        for base, size in (
            (BASE - 8, 0x4000 + 16),
            (symbols["SDKWorkBase"] - 8, 20),
            (symbols["CurrentOrderingTable"] - 8, 20),
        )
    }
    word(expected, symbols["CurrentOrderingTable"], OT)
    word(expected, OT + 4, tags)
    word(expected, symbols["SDKWorkBase"], PACKET)
    for machine in machines:
        for base, region in expected.items():
            put(machine, base, bytes(region))
    return expected


def sample(expected, address, size):
    for base, region in expected.items():
        offset = address - base
        if 0 <= offset <= len(region) - size:
            return bytes(region[offset : offset + size])
    raise ValueError(f"packet expectation outside owned memory: {address:#x}")


def integer(expected, address):
    return struct.unpack("<I", sample(expected, address, 4))[0]


def link(expected, packet, depth):
    tags = integer(expected, OT + 4)
    slot = (tags + signed(depth * 4)) & 0xFFFFFFFF
    word(
        expected,
        packet,
        (integer(expected, packet) & 0xFF000000) | (integer(expected, slot) & 0xFFFFFF),
    )
    # The SDK macro rereads org after writing the packet tag.
    tags = integer(expected, OT + 4)
    slot = (tags + signed(depth * 4)) & 0xFFFFFFFF
    word(expected, slot, (integer(expected, slot) & 0xFF000000) | (packet & 0xFFFFFF))


def texture_page(expected, packet, depth, blend, x=0, y=0):
    patch(expected, packet + 3, b"\x01")
    code = (
        0xE1000200
        | ((blend & 3) << 5)
        | ((x & 1023) // 64)
        | ((y & 256) // 16)
        | ((y & 512) * 4)
    )
    word(expected, packet + 4, code)
    link(expected, packet, depth)
    return packet + 8


def primitive(expected, entry, source, blend, depth, symbols=MAIN_SYMBOLS):
    packet = integer(expected, symbols["SDKWorkBase"])
    size, code = primitive_info(symbols)[entry]
    translucent = (
        bool(blend & 4)
        if entry
        in (
            symbols["DrawPointTile"],
            symbols["DrawRectangleTile"],
            symbols["DrawGouraudLine"],
        )
        else bool(short(blend))
    )
    patch(expected, source + 3, bytes([size // 4 - 1]))
    patch(expected, source + 7, bytes([code | (2 if translucent else 0)]))
    # Retail structure assignment reads each group before storing it; forward
    # overlap across groups deliberately differs from a temporary whole copy.
    for offset in range(0, size, 16):
        patch(
            expected,
            packet + offset,
            sample(expected, source + offset, min(16, size - offset)),
        )
    link(expected, packet, depth)
    end = packet + size
    if entry == symbols["DrawGouraudLine"] or (
        entry in (symbols["DrawPointTile"], symbols["DrawRectangleTile"])
        and translucent
    ):
        end = texture_page(expected, end, depth, blend)
    word(expected, symbols["SDKWorkBase"], end)
    return end


def submit(machines, expected, entry, source, blend, depth, symbols=MAIN_SYMBOLS):
    start = integer(expected, symbols["SDKWorkBase"])
    end = primitive(expected, entry, source, blend, depth, symbols)
    args = (
        (source, blend, depth)
        if entry
        in (
            symbols["DrawPointTile"],
            symbols["DrawRectangleTile"],
            symbols["DrawGouraudLine"],
        )
        else (source, depth, blend)
    )
    run(machines, expected, entry, args, start, end)


def run(machines, expected, entry, args, start, end):
    for machine in machines:
        machine.events.clear()
        machine.checked_call(entry, *args)
        if machine.events != [("get", start), ("set", end, start)]:
            raise ValueError(f"packet work-buffer calls differ at {entry:#x}")
    verify(machines, expected)


def check_primitives(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for entry, blend, depth in itertools.product(
        primitive_info(symbols), BLENDS, DEPTHS
    ):
        expected = setup(machines, symbols=symbols)
        submit(machines, expected, entry, SOURCE, blend, depth, symbols)
        count += 1
    for entry, blend, delta in itertools.product(
        primitive_info(symbols), (0, 5, -1), (0, -4, 4, -12, 12, -16, 16, -28, 28)
    ):
        expected = setup(machines, symbols=symbols)
        submit(machines, expected, entry, PACKET + delta, blend, 0, symbols)
        count += 1
    for entry, blend, tags in itertools.product(
        primitive_info(symbols), (0, 5), (PACKET, PACKET + 4, SOURCE, SOURCE + 4)
    ):
        expected = setup(machines, tags, symbols)
        submit(machines, expected, entry, SOURCE, blend, 0, symbols)
        count += 1
    return count


def check_pages(machines, symbols=MAIN_SYMBOLS):
    count = 0
    coordinates = (
        -32768,
        -1025,
        -1,
        0,
        63,
        64,
        255,
        256,
        511,
        512,
        1023,
        32767,
        0x10000,
    )
    for x, y, blend in itertools.product(coordinates, coordinates, (0, 1, 2, 3, -1)):
        depth = DEPTHS[count % len(DEPTHS)]
        expected = setup(machines, symbols=symbols)
        end = texture_page(expected, PACKET, depth, blend, x, y)
        word(expected, symbols["SDKWorkBase"], end)
        run(
            machines,
            expected,
            symbols["DrawTexturePage"],
            (x, y, blend, depth),
            PACKET,
            end,
        )
        count += 1
    return count


def check_sequences(machines, symbols=MAIN_SYMBOLS):
    expected = setup(machines, symbols=symbols)
    count = 0
    for depth, entry, blend in itertools.product(
        (17, 2, 17), primitive_info(symbols), (0, 7, 1)
    ):
        submit(machines, expected, entry, SOURCE, blend, depth, symbols)
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before packet checks")
    machines = [PacketMachine(original), PacketMachine(rebuilt)]
    primitives = check_primitives(machines)
    pages = check_pages(machines)
    sequences = check_sequences(machines)
    print(
        f"GPU packets: {primitives} primitive/alias cases, {pages} texture-page cases "
        f"and {sequences} consecutive submissions pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    main()
