#!/usr/bin/env python3
"""Check collision iteration and replay the existing JP contact oracle.

The iterator draft is linked separately. Allocation, compaction/contact detection
and cover queries execute original instructions. Private replay uses the prior
oracle's bounded SDK matrix/transform hooks, not a complete GTE or play session.
"""

import argparse
import hashlib
import itertools
import json
import struct
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISION_COUNT, COLLISIONS, read, write
from check_geometry import ROOT, Machine, short, signed
from check_graphics import get, put

ITERATOR, DRAFT = 0x8002EDC4, 0x801A0000
CURSOR, DISTANCE = 0x8008EAE0, 0x8008EAF0
ALLOCATE, COMPUTE, COVER, TICK = 0x8002E8F8, 0x8002E9E8, 0x8002EF04, 0x8008EAA4
WORLD_MATRIX, LOCAL_SCREEN, TRANSFORM = 0x80074550, 0x80072F60, 0x800703A0
PARTS, QUERY = 0x80180000, 0x80170000
IDENTITY = [[4096, 0, 0], [0, 4096, 0], [0, 0, 4096]]


def physical(address):
    return address if 0x1F800000 <= address < 0x1F801000 else address & 0x1FFFFF


class CollisionMachine(Machine):
    def __init__(self, image, entry):
        super().__init__(image)
        self.entry = entry
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.matrices = {}
        self.matrix = None
        for address in (WORLD_MATRIX, LOCAL_SCREEN, TRANSFORM):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.sdk, begin=address, end=address
            )

    def sdk(self, cpu, address, size, data):
        source, destination = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if address == WORLD_MATRIX:
            self.matrix = self.matrices[(source - PARTS) // 0x80]
            payload = struct.pack(
                "<9h2x3i",
                *sum(self.matrix["rotation"], []),
                *self.matrix["translation"],
            )
            cpu.mem_write(physical(destination), payload)
        elif address == TRANSFORM:
            vector = struct.unpack("<3h", cpu.mem_read(physical(source), 6))
            output = []
            for axis in range(3):
                total = (self.matrix["translation"][axis] << 12) + sum(
                    self.matrix["rotation"][axis][i] * vector[i] for i in range(3)
                )
                total = ((total + (1 << 43)) & ((1 << 44) - 1)) - (1 << 43)
                output.append(signed(total >> 12))
            cpu.mem_write(physical(destination), struct.pack("<3i", *output))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def query(machine, part, index):
    result = machine.call(machine.entry, part, index)
    return result, read(machine, CURSOR, "<h")[0], read(machine, DISTANCE, "<4h")


def check_edges(machines):
    count = 0
    positions = [
        (signed(0x7FFFFFFF + i * 32769), signed(0x80000000 - i * 65535), i * 65537)
        for i in range(64)
    ]
    for mask, contacts, cursor, requested in itertools.product(
        (0, 1, 0x81, 1 << 63, 0xFFFFFFFFFFFFFFFF),
        (0, -1, 1),
        (-1, 7, 63),
        (-32768, -1, 0, 31, 63, 64, 32767),
    ):
        answers = []
        for machine in machines:
            put(machine, COLLISIONS - 8, b"\x69" * 8 + bytes(64 * 48) + b"\x96" * 8)
            for index, position in enumerate(positions):
                write(machine, COLLISIONS + index * 48 + 4, "<3i", *position)
            write(machine, PARTS + 0x56, "<h", 0)
            write(
                machine, COLLISION_COUNT, "<h", 0
            )  # Active count does not gate queries.
            write(machine, COLLISIONS + 0x10, "<i", contacts)
            write(machine, COLLISIONS + 0x28, "<Q", mask)
            write(machine, CURSOR, "<h", cursor)
            write(machine, DISTANCE, "<4h", 17, -29, 31, -12345)
            before = get(machine, COLLISIONS - 8, 64 * 48 + 16)
            answer = query(machine, PARTS, requested)
            if get(machine, COLLISIONS - 8, 64 * 48 + 16) != before:
                raise ValueError("iterator wrote contact slots or their guards")
            answers.append(answer)
        if contacts == 0:
            expected = (-1, cursor, (17, -29, 31, -12345))
        else:
            selected = (
                requested
                if requested >= 0
                else next((i for i in range(cursor + 1, 64) if mask & (1 << i)), 64)
            )
            delta = (
                tuple(short(a - b) for a, b in zip(positions[selected], positions[0]))
                + (-12345,)
                if selected < 64
                else (17, -29, 31, -12345)
            )
            expected = (selected if selected < 64 else -1, selected, delta)
        if answers != [expected, expected]:
            raise ValueError(
                f"iterator gates, bit order, direct lookup or signed distances differ: {mask, contacts, cursor, requested}: {answers}"
            )
        count += 1
    for part_index in (-32768, -1):
        for machine in machines:
            write(machine, PARTS + 0x56, "<h", part_index)
            write(machine, CURSOR, "<h", 23)
            write(machine, DISTANCE, "<4h", 1, 2, 3, 4)
            if query(machine, PARTS, 0) != (-1, 23, (1, 2, 3, 4)):
                raise ValueError("unregistered model changed cursor or distance")
            if query(machine, 0, 63) != (-1, -1, (1, 2, 3, 4)):
                raise ValueError("reset failed to preserve distance")
        count += 1
    return count


def replay(machines, directory):
    sequences = updates = queries = 0
    with (directory / "jp-contacts-oracle.jsonl").open() as records:
        for line in records:
            for machine in machines:
                put(machine, COLLISIONS, bytes(64 * 48))
                write(machine, COLLISION_COUNT, "<h", 0)
                machine.matrices.clear()
            for event in json.loads(line):
                op = event["op"]
                for machine in machines:
                    if op == "add":
                        part = PARTS + event["model"] * 0x80
                        write(machine, part + 0x56, "<h", -1)
                        if machine.call(ALLOCATE, part, 1) != event["index"]:
                            raise ValueError("saved collision allocation differs")
                        machine.matrices[event["model"]] = dict(
                            rotation=IDENTITY, translation=[0, 0, 0]
                        )
                    elif op == "cover_init":
                        machine.call(COVER, event["excluded"], QUERY)
                    elif op == "update":
                        for index, slot in enumerate(event["slots"]):
                            machine.matrices[slot["model"]] = slot["matrix"]
                            address = COLLISIONS + index * 48
                            write(
                                machine,
                                address + 0x14,
                                "<3hH3h",
                                *slot["offset"],
                                slot["flags"],
                                *slot["size"],
                            )
                            write(
                                machine,
                                address + 0x24,
                                "<I",
                                0
                                if slot["owner"] is None
                                else 0x80160000 + slot["owner"] * 0x200,
                            )
                    elif op == "remove":
                        machine.call(ALLOCATE, PARTS + event["model"] * 0x80, 0)
                    elif op == "compute":
                        machine.call(COMPUTE)
                        if read(machine, COLLISION_COUNT, "<h")[0] != len(
                            event["slots"]
                        ):
                            raise ValueError("saved contact compaction count differs")
                        for index, expected in enumerate(event["slots"]):
                            address = COLLISIONS + index * 48
                            part = read(machine, address, "<I")[0]
                            actual = dict(
                                model=(part - PARTS) // 0x80,
                                position=list(read(machine, address + 4, "<3i")),
                                contacts=read(machine, address + 0x28, "<Q")[0],
                                count=read(machine, address + 0x10, "<i")[0],
                            )
                            if (
                                actual != expected
                                or read(machine, part + 0x56, "<h")[0] != index
                            ):
                                raise ValueError(
                                    "saved computed contacts or model index differs"
                                )
                    elif op == "contacts":
                        part = PARTS + event["model"] * 0x80
                        query(machine, 0, 0)
                        actual = []
                        for _ in range(65):
                            index, _, distance = query(machine, part, -1)
                            if index < 0:
                                break
                            actual.append(
                                dict(index=index, distance=list(distance[:3]))
                            )
                        else:
                            raise ValueError("contact iteration did not terminate")
                        index, _, distance = query(machine, part, event["direct_index"])
                        direct = (
                            None
                            if index < 0
                            else dict(index=index, distance=list(distance[:3]))
                        )
                        if actual != event["contacts"] or direct != event["direct"]:
                            raise ValueError(
                                f"saved contact sequence differs at record {sequences}"
                            )
                    elif op == "cover":
                        write(machine, QUERY, "<3i", *event["position"])
                        write(machine, TICK, "<I", event["tick"])
                        if machine.call(COVER, 0, 0) != event["result"]:
                            raise ValueError("saved cover query differs")
                    else:
                        raise ValueError(f"unknown oracle operation: {op}")
                if op == "compute":
                    updates += 1
                elif op == "contacts":
                    queries += 1
                    snapshots = [
                        (
                            get(machine, CURSOR, 2),
                            get(machine, DISTANCE, 8),
                            get(machine, COLLISIONS, 64 * 48),
                        )
                        for machine in machines
                    ]
                    if snapshots[0] != snapshots[1]:
                        raise ValueError(
                            "iterator context or retained collision slots differ"
                        )
            sequences += 1
    return sequences, updates, queries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before collision checks")
    draft = compile_fixture(
        ROOT / "nonmatching/game.exe/collision_iterator.c",
        DRAFT,
        ("ModelCollisionCursor", "CurrentCollisionDistance"),
    )
    machines = [CollisionMachine(original, ITERATOR), CollisionMachine(rebuilt, DRAFT)]
    put(machines[1], DRAFT, draft)
    print(
        f"Collision iterator: {check_edges(machines)} gate, bit order, direct-slot and signed-distance edges pass original/draft instructions",
        flush=True,
    )
    if args.private:
        sequences, updates, queries = replay(machines, args.private)
        print(
            f"Existing JP contacts oracle: {sequences} sequences, {updates} collision updates and {queries} iterator/direct-query pairs pass original/draft instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
