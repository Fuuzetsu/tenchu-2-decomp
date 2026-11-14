#!/usr/bin/env python3
"""Check allocator release/coalescing and size semantics in original instructions."""

import hashlib
import json
import struct

from check_geometry import ROOT, Machine

BASE = 0x80141000
LAST_ALLOCATION = 0x8008E464
ALLOCATE = 0x800140BC
RELEASE = 0x800143E8
SIZE = 0x800144A8


def write(machine, address, *words):
    machine.cpu.mem_write(
        address & 0x1FFFFF, struct.pack("<" + "I" * len(words), *words)
    )


def read(machine, address, count=1):
    return struct.unpack(
        "<" + "I" * count, machine.cpu.mem_read(address & 0x1FFFFF, count * 4)
    )


def initialize(machine, blocks, active=True):
    machine.cpu.mem_write(BASE & 0x1FFFFF, bytes(4096))
    addresses, address = [], BASE
    for words, _ in blocks:
        addresses.append(address)
        address += (words + 2) * 4
    for index, (words, used) in enumerate(blocks):
        next_block = addresses[index + 1] if index + 1 < len(blocks) else 0
        write(
            machine, addresses[index], next_block, words | (0x80000000 if used else 0)
        )
    write(machine, LAST_ALLOCATION, BASE + 8 if active else 0)
    return addresses


def chain(machine):
    result, address = [], BASE
    while address:
        if len(result) >= 64:
            raise ValueError("allocator chain did not terminate")
        next_block, words = read(machine, address, 2)
        result.append((address, words))
        address = next_block
    return result


def check():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before memory checks")
    machines = [Machine(original), Machine(rebuilt)]
    cases = [
        ([(4, True), (8, False), (16, True)], 0, [(BASE, 14), (BASE + 64, 0x80000010)]),
        ([(4, False), (8, True), (16, True)], 1, [(BASE, 14), (BASE + 64, 0x80000010)]),
        ([(4, False), (8, True), (16, False)], 1, [(BASE, 32)]),
        (
            [(4, True), (8, True), (16, True)],
            1,
            [(BASE, 0x80000004), (BASE + 24, 8), (BASE + 64, 0x80000010)],
        ),
    ]
    for blocks, index, expected in cases:
        for machine in machines:
            addresses = initialize(machine, blocks)
            pointer = addresses[index] + 8
            if machine.call(SIZE, pointer) != blocks[index][0] * 4:
                raise ValueError("allocated size query differs")
            if machine.call(RELEASE, pointer) != 0 or chain(machine) != expected:
                raise ValueError("free-list coalescing differs")
            snapshot = bytes(machine.cpu.mem_read(BASE & 0x1FFFFF, 4096))
            for invalid in [0, BASE + 9, pointer]:
                if machine.call(RELEASE, invalid) != 0:
                    raise ValueError("release must return null")
                if bytes(machine.cpu.mem_read(BASE & 0x1FFFFF, 4096)) != snapshot:
                    raise ValueError(
                        "unknown/interior/repeated release changed the list"
                    )
            maximum = max(
                (words * 4 for _, words in expected if not words & 0x80000000),
                default=0,
            )
            if machine.call(SIZE, 0) != maximum:
                raise ValueError("maximum free extent query differs")
            if read(machine, LAST_ALLOCATION) != (BASE + 8,):
                raise ValueError("release changed the last-allocation marker")
            write(machine, LAST_ALLOCATION, 0)
            if machine.call(SIZE, 0) != 0:
                raise ValueError("uninitialized allocator size query differs")
    for byte_count in [0, 1, 3, 4, 5, 15, 16, 17, 4095, 4096, 4097]:
        for machine in machines:
            initialize(machine, [(0, False)], active=False)
            pointer = machine.call(ALLOCATE, byte_count) & 0xFFFFFFFF
            if (
                pointer != BASE + 8
                or machine.call(SIZE, pointer) != (byte_count + 3) // 4 * 4
            ):
                raise ValueError("retail allocation/size handoff differs")
            machine.call(RELEASE, pointer)
            if machine.call(SIZE, 0) != 0x2EBFE * 4:
                raise ValueError("whole-pool release did not restore free capacity")
    print(
        "Memory: 4 coalescing/invalid-release/size scenarios and 11 retail allocation handoffs pass"
    )


if __name__ == "__main__":
    check()
