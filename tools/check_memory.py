#!/usr/bin/env python3
"""Check allocator transitions and payload preservation in retail and rebuilt C."""

import hashlib
import json
import struct

from check_geometry import ROOT, Machine, memory_address

BASE = 0x80141000
LAST_ALLOCATION = 0x8008E464
ALLOCATE = 0x800140BC
RESIZE = 0x800141D8
RELEASE = 0x800143E8
SIZE = 0x800144A8
COMPACT = 0x80014510


MAIN_SYMBOLS = {
    "MemoryBase": BASE,
    "LastAllocation": LAST_ALLOCATION,
    "valloc": ALLOCATE,
    "vrealloc": RESIZE,
    "vfree": RELEASE,
    "vsize": SIZE,
    "vmemoryGC": COMPACT,
    "MemoryCapacity": 0x2EBFE,
}


def write(machine, address, *words):
    machine.cpu.mem_write(
        memory_address(address), struct.pack("<" + "I" * len(words), *words)
    )


def read(machine, address, count=1):
    return struct.unpack(
        "<" + "I" * count, machine.cpu.mem_read(memory_address(address), count * 4)
    )


def initialize(machine, blocks, active=True, *, symbols=MAIN_SYMBOLS):
    machine.cpu.mem_write(symbols["MemoryBase"] & 0x1FFFFF, bytes(4096))
    addresses, address = [], symbols["MemoryBase"]
    for words, _ in blocks:
        addresses.append(address)
        address += (words + 2) * 4
    for index, (words, used) in enumerate(blocks):
        next_block = addresses[index + 1] if index + 1 < len(blocks) else 0
        write(
            machine, addresses[index], next_block, words | (0x80000000 if used else 0)
        )
    write(
        machine, symbols["LastAllocation"], symbols["MemoryBase"] + 8 if active else 0
    )
    return addresses


def chain(machine, symbols=MAIN_SYMBOLS, *, limit=64):
    result, address = [], symbols["MemoryBase"]
    while address:
        if len(result) >= limit:
            raise ValueError("allocator chain did not terminate")
        next_block, words = read(machine, address, 2)
        result.append((address, words))
        address = next_block
    return result


def expect_layout(machine, blocks, symbols=MAIN_SYMBOLS):
    expected, address = [], symbols["MemoryBase"]
    for words, used in blocks:
        expected.append((address, words | (0x80000000 if used else 0)))
        address += (words + 2) * 4
    if chain(machine, symbols) != expected:
        raise ValueError(f"wrong block layout: {chain(machine, symbols)} != {expected}")


def check_moves(machines, routine, cases, symbols=MAIN_SYMBOLS):
    for name, blocks, index, arguments, expected, offset in cases:
        for machine in machines:
            addresses = initialize(machine, blocks, symbols=symbols)
            pointer = addresses[index] + 8
            payload = bytes(
                (index * 31 + 7) & 255 for index in range(blocks[index][0] * 4)
            )
            machine.cpu.mem_write(pointer & 0x1FFFFF, payload)
            result = machine.call(routine, pointer, *arguments) & 0xFFFFFFFF
            if result != symbols["MemoryBase"] + offset:
                raise ValueError(f"{name}: wrong result pointer {result:#x}")
            expect_layout(machine, expected, symbols)
            retained = min(len(payload), machine.call(symbols["vsize"], result))
            if (
                bytes(machine.cpu.mem_read(result & 0x1FFFFF, retained))
                != payload[:retained]
            ):
                raise ValueError(f"{name}: allocation contents changed")
            if result != pointer and read(machine, symbols["LastAllocation"]) != (
                result,
            ):
                raise ValueError(f"{name}: last-allocation marker differs")


def check_cases(machines, symbols=MAIN_SYMBOLS):
    cases = [
        (
            [(4, True), (8, False), (16, True)],
            0,
            [(symbols["MemoryBase"], 14), (symbols["MemoryBase"] + 64, 0x80000010)],
        ),
        (
            [(4, False), (8, True), (16, True)],
            1,
            [(symbols["MemoryBase"], 14), (symbols["MemoryBase"] + 64, 0x80000010)],
        ),
        ([(4, False), (8, True), (16, False)], 1, [(symbols["MemoryBase"], 32)]),
        (
            [(4, True), (8, True), (16, True)],
            1,
            [
                (symbols["MemoryBase"], 0x80000004),
                (symbols["MemoryBase"] + 24, 8),
                (symbols["MemoryBase"] + 64, 0x80000010),
            ],
        ),
    ]
    for blocks, index, expected in cases:
        for machine in machines:
            addresses = initialize(machine, blocks, symbols=symbols)
            pointer = addresses[index] + 8
            if machine.call(symbols["vsize"], pointer) != blocks[index][0] * 4:
                raise ValueError("allocated size query differs")
            if (
                machine.call(symbols["vfree"], pointer) != 0
                or chain(machine, symbols) != expected
            ):
                raise ValueError("free-list coalescing differs")
            snapshot = bytes(
                machine.cpu.mem_read(symbols["MemoryBase"] & 0x1FFFFF, 4096)
            )
            for invalid in [0, symbols["MemoryBase"] + 9, pointer]:
                if machine.call(symbols["vfree"], invalid) != 0:
                    raise ValueError("release must return null")
                if (
                    bytes(machine.cpu.mem_read(symbols["MemoryBase"] & 0x1FFFFF, 4096))
                    != snapshot
                ):
                    raise ValueError(
                        "unknown/interior/repeated release changed the list"
                    )
            maximum = max(
                (words * 4 for _, words in expected if not words & 0x80000000),
                default=0,
            )
            if machine.call(symbols["vsize"], 0) != maximum:
                raise ValueError("maximum free extent query differs")
            if read(machine, symbols["LastAllocation"]) != (symbols["MemoryBase"] + 8,):
                raise ValueError("release changed the last-allocation marker")
            write(machine, symbols["LastAllocation"], 0)
            if machine.call(symbols["vsize"], 0) != 0:
                raise ValueError("uninitialized allocator size query differs")
    allocation_sizes = [0, 1, 3, 4, 5, 15, 16, 17, 4095, 4096, 4097]
    for byte_count in allocation_sizes:
        for machine in machines:
            initialize(machine, [(0, False)], active=False, symbols=symbols)
            pointer = machine.call(symbols["valloc"], byte_count) & 0xFFFFFFFF
            if (
                pointer != symbols["MemoryBase"] + 8
                or machine.call(symbols["vsize"], pointer) != (byte_count + 3) // 4 * 4
            ):
                raise ValueError("retail allocation/size handoff differs")
            machine.call(symbols["vfree"], pointer)
            if machine.call(symbols["vsize"], 0) != symbols["MemoryCapacity"] * 4:
                raise ValueError("whole-pool release did not restore free capacity")
    for machine in machines:
        for byte_count, expected in [
            (12, [(3, True), (3, False), (4, True)]),
            (16, [(8, True), (4, True)]),
        ]:
            initialize(machine, [(8, False), (4, True)], symbols=symbols)
            if (
                machine.call(symbols["valloc"], byte_count) & 0xFFFFFFFF
                != symbols["MemoryBase"] + 8
            ):
                raise ValueError("allocation did not use the first free block")
            expect_layout(machine, expected, symbols)
        initialize(machine, [(0, False)], active=False, symbols=symbols)
        pointer = machine.call(symbols["vrealloc"], 0, 0) & 0xFFFFFFFF
        if (
            pointer != symbols["MemoryBase"] + 8
            or machine.call(symbols["vsize"], pointer) != 0
        ):
            raise ValueError("realloc(NULL, 0) must allocate a zero-size block")
        if machine.call(symbols["vrealloc"], pointer, 0) != 0:
            raise ValueError("realloc(pointer, 0) must free and return null")
        expect_layout(machine, [(symbols["MemoryCapacity"], False)], symbols)
    resize_cases = [
        (
            "shrink with small slack",
            [(16, True), (8, True)],
            0,
            [52],
            [(16, True), (8, True)],
            8,
        ),
        (
            "shrink and split",
            [(16, True), (8, True)],
            0,
            [44],
            [(11, True), (3, False), (8, True)],
            8,
        ),
        (
            "shrink and merge next",
            [(16, True), (8, False), (4, True)],
            0,
            [44],
            [(11, True), (13, False), (4, True)],
            8,
        ),
        (
            "grow and split next",
            [(4, True), (12, False), (4, True)],
            0,
            [32],
            [(8, True), (8, False), (4, True)],
            8,
        ),
        (
            "grow and consume next",
            [(4, True), (12, False), (4, True)],
            0,
            [56],
            [(18, True), (4, True)],
            8,
        ),
        (
            "grow past occupied neighbor",
            [(4, True), (4, True), (32, False)],
            0,
            [48],
            [(4, False), (4, True), (12, True), (18, False)],
            56,
        ),
        (
            "grow tail into earlier gap",
            [(32, False), (4, True)],
            1,
            [48],
            [(12, True), (24, False)],
            8,
        ),
    ]
    compact_cases = [
        ("already first", [(8, True), (16, False)], 0, [], [(8, True), (16, False)], 8),
        (
            "no earlier free block",
            [(4, True), (8, True), (16, False)],
            1,
            [],
            [(4, True), (8, True), (16, False)],
            32,
        ),
        (
            "move to split earlier gap",
            [(16, False), (4, True), (8, True)],
            2,
            [],
            [(8, True), (6, False), (4, True), (8, False)],
            8,
        ),
        (
            "consume small earlier slack",
            [(10, False), (4, True), (8, True)],
            2,
            [],
            [(10, True), (4, True), (8, False)],
            8,
        ),
        (
            "slide into adjacent gap",
            [(4, False), (16, True), (8, True)],
            1,
            [],
            [(16, True), (4, False), (8, True)],
            8,
        ),
        (
            "slide and merge following gap",
            [(4, False), (16, True), (8, False)],
            1,
            [],
            [(16, True), (14, False)],
            8,
        ),
        (
            "skip too-small nonadjacent gap",
            [(2, False), (4, True), (8, True)],
            2,
            [],
            [(2, False), (4, True), (8, True)],
            48,
        ),
    ]
    check_moves(machines, symbols["vrealloc"], resize_cases, symbols)
    check_moves(machines, symbols["vmemoryGC"], compact_cases, symbols)
    return (
        len(cases) + len(allocation_sizes) + 3 + len(resize_cases) + len(compact_cases)
    )


def check():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before memory checks")
    machines = [Machine(original), Machine(rebuilt)]
    count = check_cases(machines)
    print(
        f"Memory: {count} release/query/allocation/resize/compaction cases pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    check()
