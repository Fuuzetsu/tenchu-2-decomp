#!/usr/bin/env python3
"""Check collision iteration and replay the existing JP contact oracle.

The iterator draft is linked separately; contact generation runs original/rebuilt
C bodies. Allocation and cover queries remain original. Private replay uses the prior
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
        self.events = []
        for address in (WORLD_MATRIX, LOCAL_SCREEN, TRANSFORM):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.sdk, begin=address, end=address
            )

    def sdk(self, cpu, address, size, data):
        source, destination = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        self.events.append(
            (address, source)
            if address == LOCAL_SCREEN
            else (address, source, destination)
            if address == WORLD_MATRIX
            else (address, source, destination, cpu.reg_read(mips.UC_MIPS_REG_A2))
        )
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


def compute_state(machine):
    return (
        get(machine, COLLISION_COUNT, 2),
        get(machine, COLLISIONS - 8, 64 * 48 + 16),
        tuple(
            get(machine, PARTS + index * 0x80, 0x80)
            for index in sorted(machine.matrices)
        ),
        bytes(machine.cpu.mem_read(0x1F800000, 0xA0)),
        get(machine, CURSOR, 2),
        get(machine, DISTANCE, 8),
        machine.events[:],
    )


def compute(machines, slots, count=None):
    snapshots = []
    for machine in machines:
        machine.matrices.clear()
        machine.events.clear()
        put(machine, COLLISIONS - 8, b"\x69" * 8 + b"\x5a" * (64 * 48) + b"\x96" * 8)
        machine.cpu.mem_write(0x1F800000, b"\x71" * 0x1000)
        write(machine, CURSOR, "<h", 37)
        write(machine, DISTANCE, "<4h", 11, 22, 33, 44)
        write(machine, COLLISION_COUNT, "<h", len(slots) if count is None else count)
        for index, slot in enumerate(slots):
            address, part = COLLISIONS + index * 48, PARTS + index * 0x80
            flags = slot.get("flags", 0)
            put(machine, part, b"\x53" * 0x80)
            write(machine, part + 0x56, "<h", -1 if flags & 0x400 else index)
            write(
                machine,
                address,
                "<I4i",
                part,
                *slot.get("retained", [101, 102, 103]),
                7,
            )
            write(
                machine,
                address + 0x14,
                "<3hH4hI",
                *slot.get("offset", [0, 0, 0]),
                flags,
                *slot.get("size", [10, 10, 10]),
                -5432,
                slot.get("owner", 0),
            )
            write(machine, address + 0x28, "<Q", 0x1234000000005678)
            machine.matrices[index] = dict(
                rotation=slot.get("rotation", IDENTITY),
                translation=slot.get("position", [0, 0, 0]),
            )
        before = get(machine, COLLISIONS, 64 * 48)
        machine.call(COMPUTE, instruction_limit=300000)
        length = read(machine, COLLISION_COUNT, "<h")[0]
        if (
            get(machine, COLLISIONS - 8, 8) != b"\x69" * 8
            or get(machine, COLLISIONS + 64 * 48, 8) != b"\x96" * 8
        ):
            raise ValueError("contact generation overwrote table guards")
        if (
            length >= 0
            and get(machine, COLLISIONS + length * 48, (64 - length) * 48)
            != before[length * 48 :]
        ):
            raise ValueError("compaction changed the vacated or inactive tail")
        if read(machine, CURSOR, "<h")[0] != 37 or read(machine, DISTANCE, "<4h") != (
            11,
            22,
            33,
            44,
        ):
            raise ValueError("contact generation changed iterator context")
        snapshots.append(compute_state(machine))
    if snapshots[0] != snapshots[1]:
        raise ValueError(f"original/rebuilt contact generation differs: {slots}")
    machine = machines[0]
    return [
        dict(
            model=(read(machine, COLLISIONS + i * 48, "<I")[0] - PARTS) // 0x80,
            position=list(read(machine, COLLISIONS + i * 48 + 4, "<3i")),
            count=read(machine, COLLISIONS + i * 48 + 0x10, "<i")[0],
            mask=read(machine, COLLISIONS + i * 48 + 0x28, "<Q")[0],
        )
        for i in range(max(0, read(machine, COLLISION_COUNT, "<h")[0]))
    ]


def check_generation(machines):
    cases = 0
    for count in (-32768, -1, 0):
        if compute(machines, [], count):
            raise ValueError("empty collision table gained contacts")
        cases += 1
    for count, removed, expected in (
        (1, (), [0]),
        (1, (0,), []),
        (4, (1, 3), [0, 2]),
        (5, (0, 2, 4), [3, 1]),
        (6, (0, 1), [5, 4, 2, 3]),
        (6, (5,), [0, 1, 2, 3, 4]),
        (6, tuple(range(6)), []),
    ):
        result = compute(
            machines, [dict(flags=0x400 if i in removed else 0) for i in range(count)]
        )
        if [slot["model"] for slot in result] != expected:
            raise ValueError("tail replacement changed collision ordering")
        for machine in machines:
            if any(
                read(machine, PARTS + model * 0x80 + 0x56, "<h")[0] != index
                for index, model in enumerate(expected)
            ):
                raise ValueError("compaction failed to repair a model's slot index")
        cases += 1
    for axis, distance, owners in itertools.product(
        (1, 0, 2),
        (-21, -20, 0, 20, 21, -2147483648),
        ((0, 0), (1, 1), (1, 2)),
    ):
        position = [0, 0, 0]
        position[axis] = distance
        result = compute(
            machines, [dict(owner=owners[0]), dict(owner=owners[1], position=position)]
        )
        touching = owners != (1, 1) and (abs(distance) <= 20 or distance == -2147483648)
        if [slot["mask"] for slot in result] != ([2, 1] if touching else [0, 0]):
            raise ValueError(
                "inclusive overlap, owner exclusion or INT_MIN arithmetic differs"
            )
        if [slot["count"] for slot in result] != [int(touching)] * 2:
            raise ValueError("overlap contact counts differ")
        cases += 1
    for size, expected in ((-1, [0, 0]), (0, [2, 1]), (32767, [2, 1])):
        result = compute(machines, [dict(size=[size] * 3), dict(size=[size] * 3)])
        if [slot["mask"] for slot in result] != expected:
            raise ValueError("signed collision extents were clamped or narrowed")
        cases += 1
    result = compute(
        machines, [dict(flags=0x8000, position=[8000, 9000, 10000]), {}, {}]
    )
    if result[0] != dict(
        model=0, position=[101, 102, 103], count=7, mask=0x1234000000005678
    ):
        raise ValueError("disabled collision lost its frozen position or contacts")
    if [slot["mask"] for slot in result[1:]] != [4, 2]:
        raise ValueError("disabled collision entered the active pair list")
    cases += 1
    result = compute(machines, [{} for _ in range(64)])
    if any(
        slot["mask"] != (0xFFFFFFFFFFFFFFFF ^ (1 << i)) or slot["count"] != 63
        for i, slot in enumerate(result)
    ):
        raise ValueError("64-slot contact mask or count differs")
    cases += 1
    return cases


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
                        machine.events.clear()
                        machine.call(COMPUTE, instruction_limit=300000)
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
                    snapshots = [compute_state(machine) for machine in machines]
                    if snapshots[0] != snapshots[1]:
                        raise ValueError(
                            "contact generation changed retained slots, models, scratchpad or SDK call order"
                        )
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
    print(
        f"Contact generation: {check_generation(machines)} compaction, frozen-state, overlap and mask cases pass original/rebuilt instructions",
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
