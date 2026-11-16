#!/usr/bin/env python3
"""Check handwritten ordering-table compaction on synthetic DMA linked lists.

Every tag and payload byte is compared, including empty tails and count bytes
with the sign bit set. This does not submit DMA or establish rendering timing.
"""

import hashlib
import json
import struct

from unicorn import mips_const as mips

from check_geometry import ROOT, Machine
from check_graphics import get, put

COMPACT = 0x8001861C
CURRENT_OT = 0x8008EA9C
DESCRIPTOR = 0x80110000
ORG = 0x112000
PACKETS = 0x120000
MAIN_SYMBOLS = {
    "CompactOrderingTable": COMPACT,
    "CurrentOrderingTable": CURRENT_OT,
}


def make_chain(entries):
    table = bytearray(struct.pack("<I", 0xFFFFFF))
    table += b"".join(struct.pack("<I", ORG + (i - 1) * 4) for i in range(1, 2048))
    packets = bytearray((i * 19 + 31) & 255 for i in range(max(1, len(entries)) * 32))
    for index, (slot, count) in enumerate(entries):
        link = struct.unpack_from("<I", table, slot * 4)[0]
        struct.pack_into("<I", packets, index * 32, count << 24 | link)
        struct.pack_into("<I", table, slot * 4, PACKETS + index * 32)
    tags = {
        ORG + i * 4: value for i, (value,) in enumerate(struct.iter_unpack("<I", table))
    }
    tags.update(
        {
            PACKETS + i * 32: struct.unpack_from("<I", packets, i * 32)[0]
            for i in range(len(entries))
        }
    )
    path, address = [], ORG + 2047 * 4
    while address != ORG:
        if address in path:
            raise ValueError("fixture contains a cycle")
        path.append(address)
        address = tags[address] & 0xFFFFFF
    # The initial OT entry is the head even when empty. Only positive signed
    # count bytes anchor later links; the last anchor's entire tail survives.
    anchors = path[:1] + [
        address for address in path[1:] if 0 < tags[address] >> 24 < 128
    ]
    expected_table, expected_packets = bytearray(table), bytearray(packets)
    for before, after in zip(anchors, anchors[1:]):
        target, base = (
            (expected_table, ORG)
            if before < ORG + 8192
            else (expected_packets, PACKETS)
        )
        struct.pack_into(
            "<I", target, before - base, (tags[before] & 0xFF000000) | after
        )
    return table, packets, expected_table, expected_packets


def check(machines, symbols=MAIN_SYMBOLS):
    cases = [
        [],
        [(2047, 1)],
        [(2046, 7)],
        [(1, 127)],
        [(0, 9)],  # org[0] itself is not processed.
        [(2047, 1), (2047, 2), (2047, 3)],
        [(2047, 1), (2046, 2), (1, 3)],
        [(2000, 3), (1000, 4), (8, 5), (0, 6)],
        [(2047, 128), (2046, 255), (2045, 3), (1000, 128), (1, 4)],
        [(2047, 0), (1000, 128), (1, 255)],
        [(1024, 7), (1024, 255), (1024, 128), (1024, 3)],
    ]
    for alias in (0x80000000, 0xA0000000):
        for entries in cases:
            table, packets, expected_table, expected_packets = make_chain(entries)
            descriptor = struct.pack(
                "<5I", 11, ORG | alias, 17, 19, ORG + 2047 * 4 | alias
            )
            for machine in machines:
                put(
                    machine,
                    symbols["CurrentOrderingTable"],
                    struct.pack("<I", DESCRIPTOR),
                )
                put(machine, DESCRIPTOR, descriptor)
                put(machine, ORG - 8, b"\x69" * 8 + table + b"\x96" * 8)
                put(machine, PACKETS - 8, b"\x69" * 8 + packets + b"\x96" * 8)
                saved = [0x31570000 + i * 37 for i in range(8)]
                for i, value in enumerate(saved):
                    machine.cpu.reg_write(mips.UC_MIPS_REG_S0 + i, value)
                # Keep this fixture's explicit saved-register seeds intact.
                Machine.call(machine, symbols["CompactOrderingTable"])
                if (
                    get(machine, ORG - 8, len(table) + 16)
                    != b"\x69" * 8 + expected_table + b"\x96" * 8
                    or get(machine, PACKETS - 8, len(packets) + 16)
                    != b"\x69" * 8 + expected_packets + b"\x96" * 8
                    or get(machine, DESCRIPTOR, 20) != descriptor
                    or [machine.cpu.reg_read(mips.UC_MIPS_REG_S0 + i) for i in range(8)]
                    != saved
                ):
                    raise ValueError(
                        f"ordering compaction/retained state differs: {entries}, {alias:#x}"
                    )
    return len(cases) * 2


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before ordering-table checks")
    count = check([Machine(original), Machine(rebuilt)])
    print(
        f"Ordering table: {count} DMA-chain compaction cases pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    main()
