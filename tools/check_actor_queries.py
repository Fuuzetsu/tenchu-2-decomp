#!/usr/bin/env python3
"""Check actor kind/range queries and replay the existing JP aim-target oracle.

SDK square-root and normalization instructions run with the existing PC oracle's
bounded LZCS/SQR/GPF model. Only the bone-world-point result is supplied. No full
GTE, transformed model, input replay or ordinary-play validation is claimed.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import ACTORS, COUNT, read, write
from check_geometry import ROOT, SQRT, Machine, short, signed
from check_graphics import get, put

FIND = 0x8001C4C8
AIM = 0x8001C738
NORMALIZE = 0x8006FDF0
WORLD_POINT = 0x8002F05C
PLAYER = 0x8008E9C4
ACTOR_BASE = 0x80150000
ORIGIN = 0x801D0100
DIRECTION = 0x801D0200
MODEL = 0x801D1000
VECTOR_INPUT = 0x801D2000
VECTOR_OUTPUT = 0x801D2020


def actor_address(index):
    return ACTOR_BASE + 0x200 * index


class QueryMachine(Machine):
    def __init__(self, image):
        super().__init__(image)
        self.world_calls = []
        self.normal_inputs = []
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.world_point, begin=WORLD_POINT, end=WORLD_POINT
        )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMALIZE, end=0x8006FF0C
        )

    def world_point(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if args != (MODEL + 0xB4, 0):
            raise ValueError(
                f"aim origin did not request part one without offset: {args}"
            )
        self.world_calls.append(args)
        cpu.reg_write(mips.UC_MIPS_REG_V0, ORIGIN)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def normal(self, cpu, address, size, data):
        if address == NORMALIZE:
            self.normal_inputs.append(
                read(self, cpu.reg_read(mips.UC_MIPS_REG_A0), "<3i")
            )
        instruction = read(self, address, "<I")[0]
        if instruction >> 26 != 0x12:
            return
        rs, rt, rd = ((instruction >> shift) & 31 for shift in (21, 16, 11))
        if rs == 4:
            value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            self.gte[rd] = short(value) if rd in (8, 9, 10, 11) else value
            if rd == 30:
                self.gte[31] = (
                    32
                    - (value if value < 0x80000000 else value ^ 0xFFFFFFFF).bit_length()
                )
        elif rs == 0:
            cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.gte[rd] & 0xFFFFFFFF)
        elif instruction in (0x4AA00428, 0x4B90003D):
            for axis in range(3):
                value = short(self.gte[9 + axis])
                product = value * (
                    value if instruction == 0x4AA00428 else short(self.gte[8])
                )
                self.gte[25 + axis] = product
                self.gte[9 + axis] = max(
                    0 if instruction & 1024 else -32768, min(32767, product)
                )
        else:
            raise ValueError(
                f"unexpected normalization COP2 at {address:#x}: {instruction:#x}"
            )
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)


def setup(
    machine, actors, owner, player, count=None, origin=None, direction=(4096, 0, 0)
):
    for index, actor in enumerate(actors):
        address = actor_address(index)
        data = bytearray((i * 17 + 31) & 255 for i in range(0x200))
        struct.pack_into(
            "<IBB2xh",
            data,
            0,
            actor.get("flags", 0),
            actor.get("kind", 0x20),
            actor.get("state", 0),
            actor.get("health", 100),
        )
        struct.pack_into("<I", data, 0x2C, address + 0x190)
        struct.pack_into("<I", data, 0x60, MODEL)
        struct.pack_into("<3i", data, 0x190, *actor["position"])
        put(machine, address, bytes(data))
    write(
        machine,
        ACTORS,
        "<" + "I" * len(actors),
        *(actor_address(index) for index in range(len(actors))),
    )
    write(machine, COUNT, "<h", len(actors) if count is None else count)
    write(machine, PLAYER, "<I", 0 if player is None else actor_address(player))
    write(machine, ORIGIN, "<4i", *(origin or actors[owner]["position"]), 0x12345678)
    write(machine, DIRECTION, "<4i", *direction, -12345)
    machine.world_calls.clear()
    machine.normal_inputs.clear()
    return (
        get(machine, ACTOR_BASE, len(actors) * 0x200),
        get(machine, ACTORS, len(actors) * 4),
        get(machine, ORIGIN, 16),
        get(machine, DIRECTION, 16),
    )


def assert_unchanged(machine, before, actors):
    after = (
        get(machine, ACTOR_BASE, len(actors) * 0x200),
        get(machine, ACTORS, len(actors) * 4),
        get(machine, ORIGIN, 16),
        get(machine, DIRECTION, 16),
    )
    if before != after:
        raise ValueError(
            "target query changed actor, registry, position or direction data"
        )


def expected_find(machine, actors, owner, player, query, count):
    query = signed(query)
    magnitude = signed(abs(query))
    count = max(0, count)
    if not magnitude & ~255:
        return next(
            (
                index
                for index, actor in enumerate(actors[:count])
                if actor.get("kind", 0x20) == magnitude
            ),
            None,
        ), []
    distances, inputs = [], []
    for index, actor in enumerate(actors[:count]):
        if index == owner or actor.get("flags", 0) & 8:
            continue
        if query < 0 and (
            index == player
            or actor.get("health", 100) <= 0
            or actor.get("kind", 0x20) & 0xF0 in (0, 0x10, 0x60)
        ):
            continue
        delta = [
            signed(a - b) for a, b in zip(actor["position"], actors[owner]["position"])
        ]
        if signed(abs(delta[0])) > 32767 or signed(abs(delta[2])) > 32767:
            continue
        squared = sum(value * value for value in delta) & 0xFFFFFFFF
        inputs.append(squared)
        distances.append((machine.call(SQRT, squared), index))
    nearest, index = min(distances, default=(0x7FFFFFFF, None))
    return (index if nearest <= magnitude and nearest < 0x7FFFFFFF else None), inputs


def check_find(machines):
    worlds = [
        [
            dict(position=(100, -200, 300), kind=kind, health=0, flags=8)
            for kind in (0, 1, 2, 0x20, 0xFF)
        ],
        [
            dict(position=point, kind=kind, health=health, flags=flags)
            for point, kind, health, flags in (
                ((0, 0, 0), 0, 100, 0),
                ((300, 0, 400), 0x20, 100, 0),
                ((-300, 0, -400), 0x20, 100, 0),
                ((1, 0, 0), 0x60, 100, 0),
                ((2, 0, 0), 0x10, 100, 0),
                ((3, 0, 0), 0x21, 0, 0),
                ((4, 0, 0), 0x22, -1, 0),
                ((5, 0, 0), 0x23, 100, 8),
                ((6, 0, 0), 0xE0, 100, 0),
                ((7, 0, 0), 0xF0, 100, 0),
            )
        ],
        [
            dict(position=point)
            for point in (
                (0, 0, 0),
                (32767, 0, 0),
                (32768, 0, 0),
                (-32768, 0, 0),
                (0, 65536, 0),
                (0, 0, 32767),
                (0, 0, 32768),
                (-0x80000000, 0, 0),
                (32767, 32767, 32767),
                (0, -0x80000000, 0),
            )
        ],
    ]
    rng = random.Random(0x1C4C8)
    for _ in range(50):
        worlds.append(
            [
                dict(
                    position=tuple(rng.randrange(-50000, 50001) for _ in range(3)),
                    kind=rng.randrange(256),
                    health=rng.choice((-1, 0, 1, 100)),
                    flags=rng.choice((0, 0, 0, 8)),
                    state=rng.randrange(12),
                )
                for _ in range(12)
            ]
        )
    queries = (
        0,
        1,
        -1,
        2,
        0x20,
        -0x20,
        255,
        -255,
        256,
        -256,
        499,
        500,
        -500,
        16000,
        -16000,
        32767,
        -32768,
        0x7FFFFFFF,
        -0x80000000,
    )
    checked = 0
    for world in worlds:
        for owner, player, count in (
            (0, 1, len(world)),
            (1, 0, len(world)),
            (0, None, 0),
            (0, None, -1),
        ):
            for query in queries:
                expected, inputs = expected_find(
                    machines[0], world, owner, player, query, count
                )
                for machine in machines:
                    before = setup(machine, world, owner, player, count)
                    argument = (
                        0 if not signed(abs(query)) & ~255 else actor_address(owner)
                    )
                    result = machine.call(FIND, argument, query) & 0xFFFFFFFF
                    if (
                        result != (0 if expected is None else actor_address(expected))
                        or machine.sqrt_inputs != inputs
                    ):
                        raise ValueError(
                            f"kind/radius/eligibility search differs: {query, owner, player, count}"
                        )
                    assert_unchanged(machine, before, world)
                checked += 1
    return checked


def normal(machine, delta):
    write(machine, VECTOR_INPUT, "<4i", *delta, 0x12345678)
    write(machine, VECTOR_OUTPUT, "<4i", 11, 22, 33, 0x76543210)
    squared = machine.call(NORMALIZE, VECTOR_INPUT, VECTOR_OUTPUT)
    if read(machine, VECTOR_OUTPUT + 12, "<I")[0] != 0x76543210:
        raise ValueError("SDK normalization unexpectedly wrote pad")
    return squared, read(machine, VECTOR_OUTPUT, "<3i")


def expected_aim(machine, actors, owner, origin, direction, count):
    eligible, inputs = [], []
    for index, actor in enumerate(actors[: max(0, count)]):
        if (
            index == owner
            or actor.get("flags", 0) & 8
            or actor.get("state", 0) in (10, 11)
        ):
            continue
        delta = tuple(signed(a - b) for a, b in zip(actor["position"], origin))
        if signed(abs(delta[0])) > 16000 or signed(abs(delta[2])) > 16000:
            continue
        squared, direction_to_actor = normal(machine, delta)
        inputs.append(delta)
        facing = signed(
            direction_to_actor[0] * direction[0] + direction_to_actor[2] * direction[2]
        )
        if facing > 0xDDB3D7:
            eligible.append((squared, index))
    distance, index = min(eligible, default=(0x7FFFFFFF, None))
    return (index if distance < 0x7FFFFFFF else None), inputs


def check_aim(machines):
    cases = []
    for axis in (0, 1, 2):
        for value in (
            0,
            1,
            16000,
            16001,
            -16000,
            -16001,
            32767,
            -32768,
            65536,
            -0x80000000,
        ):
            position = [500, 0, 0]
            position[axis] = value
            for state, flags, health in (
                (0, 0, 100),
                (10, 0, 100),
                (11, 0, 100),
                (9, 8, 100),
                (9, 0, 0),
                (9, 0, -1),
            ):
                actors = [
                    dict(position=(0, 0, 0)),
                    dict(position=position, state=state, flags=flags, health=health),
                ]
                cases.append((actors, 0, (0, 0, 0), (4096, 0, 0), 2))
    # Construct exact threshold and neighboring dots using real SDK-normalized data.
    for point in ((5, 0, 2), (7, 0, 3), (17, 0, 5)):
        _, (nx, _, nz) = normal(machines[0], point)
        if math.gcd(nx, nz) == 1:
            break
    else:
        raise ValueError("threshold fixture needs coprime normalized X/Z")
    for dot in (0xDDB3D6, 0xDDB3D7, 0xDDB3D8):
        dx = (dot * pow(nx, -1, nz)) % nz
        dz = (dot - dx * nx) // nz
        cases.append(
            (
                [dict(position=(0, 0, 0)), dict(position=point)],
                0,
                (0, 0, 0),
                (dx, 0, dz),
                2,
            )
        )
    for count in (0, -1, -32768):
        cases.append(([dict(position=(0, 0, 0))], 0, (1, 2, 3), (4096, 0, 0), count))
    # Equal-distance ordering, Y narrowing, and a bone origin distinct from the actor root.
    cases += [
        (
            [
                dict(position=(0, 0, 0)),
                dict(position=(500, 0, 0)),
                dict(position=(500, 0, 0)),
            ],
            0,
            (0, 0, 0),
            (4096, 0, 0),
            3,
        ),
        (
            [
                dict(position=(10000, 0, 0)),
                dict(position=(500, 65536, 0)),
                dict(position=(600, 0, 0)),
            ],
            0,
            (0, 0, 0),
            (4096, 0, 0),
            3,
        ),
    ]
    for actors, owner, origin, direction, count in cases:
        expected, inputs = expected_aim(
            machines[0], actors, owner, origin, direction, count
        )
        for machine in machines:
            before = setup(machine, actors, owner, None, count, origin, direction)
            result = machine.call(AIM, actor_address(owner), DIRECTION) & 0xFFFFFFFF
            if (
                result != (0 if expected is None else actor_address(expected))
                or machine.normal_inputs != inputs
                or len(machine.world_calls) != 1
            ):
                raise ValueError(
                    f"aim cone, filters or squared-distance ordering differ: {actors, origin, direction, count}"
                )
            assert_unchanged(machine, before, actors)
    return len(cases)


def replay_aim(machines, directory):
    count = 0
    with (directory / "jp-aim-target-oracle.jsonl").open() as records:
        for line in records:
            record = json.loads(line)
            for machine in machines:
                before = setup(
                    machine,
                    record["actors"],
                    record["owner"],
                    None,
                    origin=record["origin"],
                    direction=record["direction"],
                )
                result = (
                    machine.call(AIM, actor_address(record["owner"]), DIRECTION)
                    & 0xFFFFFFFF
                )
                target = record["target"]
                if result != (0 if target is None else actor_address(target)):
                    raise ValueError(f"saved JP aim oracle differs: record {count}")
                assert_unchanged(machine, before, record["actors"])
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
        raise ValueError("run the exact GAME.EXE build before actor query checks")
    machines = [QueryMachine(original), QueryMachine(rebuilt)]
    lookups, aim = check_find(machines), check_aim(machines)
    print(
        f"Actor queries: {lookups} kind/range and {aim} aim edge cases pass original/rebuilt instructions"
    )
    if args.private:
        print(
            f"Existing JP aim oracle: {replay_aim(machines, args.private)} targets pass original/rebuilt instructions"
        )


if __name__ == "__main__":
    main()
