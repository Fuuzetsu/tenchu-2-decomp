#!/usr/bin/env python3
"""Check water-effect construction with the real JP effect pool and RNG.

Reuses the existing bounded instruction fixture and optional surface-oracle
records. Rendering and particle updates are outside this construction check.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

from check_actor_idle import next_random
from check_actor_setup import read
from check_actor_thinking import SEED
from check_effect_pool import (
    CURSOR,
    LIST,
    REGISTER,
    SLOTS,
    STRIDE,
    PoolMachine,
    expect_allocate,
    expect_unlink,
    patch,
    reset,
    run,
    seed_list,
    word,
)
from check_geometry import ROOT, signed
from check_graphics import get, put

POINT_CREATE, RIPPLE_CREATE, RIPPLE, SPRAY = (
    0x8003CB84,
    0x800447E8,
    0x80044F98,
    0x80045008,
)
POOL, POSITION = 0x80100000, 0x801E0008


class WaterMachine(PoolMachine):
    def observe(self, cpu, address, size, data):
        super().observe(cpu, address, size, data)
        if address == REGISTER:
            event, record = self.events[-1]
            self.events[-1] = (event, record, get(self, record, STRIDE))

    def on_random(self, cpu, address, size, data):
        super().on_random(cpu, address, size, data)
        self.events.append(("random", self.random[-1]))


def peek(expected, address, size):
    for base, region in expected.items():
        offset = address - base
        if 0 <= offset <= len(region) - size:
            return bytes(region[offset : offset + size])
    raise ValueError("water fixture read outside owned memory")


def prepare(machines, count, position, seed):
    expected = reset(machines, POOL)
    active = seed_list(machines, expected, POOL, [i % 5 for i in range(count)])
    word(expected, CURSOR, SLOTS + count * 4, machines)
    expected[POSITION - 8] = bytearray(
        b"\x69" * 8 + struct.pack("<4i", *position) + b"\x96" * 8
    )
    expected[SEED - 8] = bytearray(b"\x71" * 8 + struct.pack("<I", seed) + b"\x17" * 8)
    for machine in machines:
        for base in (POSITION - 8, SEED - 8):
            put(machine, base, bytes(expected[base]))
        machine.random.clear()
    return expected, active


def construct(expected, active, priority, handler, events):
    events.append(("allocate",))
    if len(active) == 62:
        record = next(
            address
            for address in active
            if struct.unpack("<i", peek(expected, address, 4))[0] >= 4
        )
        expect_unlink(expected, active, record, 61)
        events.extend([("remove", record), ("allocate",)])
        clear = expect_allocate(expected, record, 62)
        events.extend([clear, clear])
    else:
        record = struct.unpack("<I", peek(expected, SLOTS + len(active) * 4, 4))[0]
        events.append(expect_allocate(expected, record, len(active) + 1))
    patch(expected, record, struct.pack("<ii", priority, handler))
    events.append(("register", record, peek(expected, record, STRIDE)))
    word(expected, (active[-1] if active else LIST) + 8, record)
    active.append(record)
    return record


def ripple(expected, active, source, speed, events):
    record = construct(expected, active, 12, 13, events)
    payload = record + 12
    # Input is sampled after allocation, registration and the parent-pointer store.
    word(expected, payload + 0x94, 0)
    patch(expected, payload, peek(expected, source, 16))
    patch(expected, payload + 0xA8, struct.pack("<h", 32))
    word(expected, payload + 0x64, speed)
    patch(expected, payload + 0x74, struct.pack("<h", 1))
    patch(expected, payload + 0x7C, struct.pack("<h", 1))
    return record


def spray(expected, active, source, size, events):
    seed = struct.unpack("<I", peek(expected, SEED, 4))[0]

    def random15():
        nonlocal seed
        events.append(("random", seed))
        seed, value = next_random(seed)
        return value

    for _ in range(4):
        record = construct(expected, active, 4, 1, events)
        payload = record + 12
        word(expected, payload + 0xE4, 0)
        position = list(struct.unpack("<4i", peek(expected, source, 16)))
        position[1] = signed(position[1] - (size >> 2))
        patch(expected, payload, struct.pack("<4i", *position))
        for i in range(12):
            x = (random15() & 63) + 64
            if random15() & 1:
                x = -x
            y = random15() & 511
            z = (random15() & 63) + 64
            if random15() & 1:
                z = -z
            patch(expected, payload + 0x10 + i * 8, struct.pack("<3h", x, y, z))
            patch(
                expected,
                payload + 0x70 + i * 8,
                struct.pack("<3h", x >> 2, -80, z >> 2),
            )
        patch(expected, payload + 0xD0, bytes((127, 127, 143)))
        patch(expected, payload + 0xDE, struct.pack("<3h", 32, 8, 1))
    word(expected, SEED, seed)


def check_construction(machines):
    count = 0
    for initial, (entry, priority, handler) in itertools.product(
        (0, 61, 62), ((POINT_CREATE, 4, 1), (RIPPLE_CREATE, 12, 13))
    ):
        expected, active = prepare(machines, initial, (1, 2, 3, -4), 0x12345678)
        events = []
        record = construct(expected, active, priority, handler, events)
        run(machines, expected, entry, result=record + 12, events=events)
        count += 1
    return count


def check_spawns(machines):
    positions = (
        (0, 0, 0, 17),
        (-1, -5, -32768, -19),
        (2147483647, -2147483648, -2147483648, 0x76543210),
    )
    speeds = (-2147483648, -65536, -1, 0, 20, 59, 32767, 65536, 2147483647)
    ripples = sprays = 0
    for initial, position, speed in itertools.product((0, 61, 62), positions, speeds):
        expected, active = prepare(machines, initial, position, 0x87654321)
        events = []
        ripple(expected, active, POSITION, speed, events)
        run(machines, expected, RIPPLE, (POSITION, speed), events=events)
        ripples += 1
    sizes = (-2147483648, -32768, -5, -4, -1, 0, 1, 3, 4, 1024, 65537, 2147483647)
    for initial, seed, size in itertools.product(
        (0, 60, 61, 62), (0, 1, 0xFFFFFFFF), sizes
    ):
        expected, active = prepare(
            machines, initial, positions[sprays % len(positions)], seed
        )
        events = []
        spray(expected, active, POSITION, size, events)
        run(machines, expected, SPRAY, (POSITION, size), events=events)
        if any(len(machine.random) != 240 for machine in machines):
            raise ValueError("water spray did not use exactly 240 RNG draws")
        sprays += 1
    return ripples, sprays


def check_aliases(machines):
    count = 0
    for entry, value in itertools.product((RIPPLE, SPRAY), (-5, 0, 1024, 2147483647)):
        for initial, source in (
            (0, POOL),
            (0, POOL + 12),
            (61, POOL + 60 * STRIDE),
            (62, POOL + 4 * STRIDE + 12),
        ):
            expected, active = prepare(machines, initial, (1, -2, 3, -4), 17)
            events = []
            (ripple if entry == RIPPLE else spray)(
                expected, active, source, value, events
            )
            run(machines, expected, entry, (source, value), events=events)
            count += 1
    return count


def decode_ripple(machine, record):
    payload = record + 12
    x, y, z = read(machine, payload, "<3i")
    return {
        "Ripple": {
            "position": dict(x=x, y=y, z=z),
            "parent": None
            if read(machine, payload + 0x94, "<I")[0] == 0
            else "unexpected",
            "age": read(machine, payload + 0x98, "<h")[0],
            "lifetime": read(machine, payload + 0xA8, "<h")[0],
            "speed": read(machine, payload + 0x64, "<i")[0],
            "plane": {
                "extent": [
                    read(machine, payload + offset, "<h")[0] for offset in (0x74, 0x7C)
                ],
                "slope": [
                    read(machine, payload + offset, "<h")[0] for offset in (0x84, 0x8C)
                ],
            },
        }
    }


def replay_ripples(machines, directory):
    count = 0
    with (directory / "jp-surface-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if not row["commands"] or any(
                c["name"] != "ripple" for c in row["commands"]
            ):
                continue
            expected, active = prepare(machines, 0, (0, 0, 0, 0), row["seed"])
            for command in row["commands"]:
                patch(
                    expected,
                    POSITION,
                    struct.pack("<4i", *command["position"], 0),
                    machines,
                )
                events = []
                ripple(expected, active, POSITION, command["speed"], events)
                run(
                    machines,
                    expected,
                    RIPPLE,
                    (POSITION, command["speed"]),
                    events=events,
                )
            for machine in machines:
                actual = [decode_ripple(machine, record) for record in active]
                if (
                    actual != row["before"]
                    or read(machine, SEED, "<I")[0] != row["seed_after"]
                ):
                    raise ValueError(
                        f"saved JP ripple construction differs: record {count}"
                    )
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before water-effect checks")
    machines = [WaterMachine(original), WaterMachine(rebuilt)]
    constructors = check_construction(machines)
    ripples, sprays = check_spawns(machines)
    aliases = check_aliases(machines)
    print(
        f"Water effects: {constructors} constructor, {ripples} ripple, {sprays} spray and {aliases} alias cases pass"
    )
    if args.private:
        print(
            f"Existing JP surface oracle: {replay_ripples(machines, args.private)} ripple construction records pass"
        )


if __name__ == "__main__":
    main()
