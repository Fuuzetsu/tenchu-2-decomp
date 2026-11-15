#!/usr/bin/env python3
"""Check player distance, alternating terrain probes and saved JP navigation.

Owned probe cases supply height results to expose query order, narrowing and
untouched slots. Private records execute actual MCD terrain and retain the
existing navigation oracle's complete-sampler/final-dispatcher boundaries.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_input import (
    A,
    B,
    P,
    R,
    T,
    ALERT,
    BRAIN_GLOBAL,
    CURRENT,
    FACING,
    MAP,
    MAP_ID,
    MINIMUM,
    PLAYER,
    SAMPLE,
    SEED,
    TERRAIN,
    TICK,
    AFTER_BEHAVIOR,
    InputMachine,
    assert_record,
    begin,
    context,
    terrain_state,
)
from check_actor_physics import load_map
from check_actor_setup import read, write
from check_geometry import ROOT, RETURN, SIN, COS, SQRT, short, signed
from check_graphics import get, put
from disc import File, volume_files

DISTANCE, HEIGHT, FINISH = 0x8003280C, 0x8002D960, 0x80031518
BRAIN = 0x801E5000


class NavigationMachine(InputMachine):
    def __init__(self, image):
        super().__init__(image)
        self.mode = "navigation"
        self.height_results = None
        self.queries = []
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.height, begin=HEIGHT, end=HEIGHT)
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=FINISH, end=FINISH)

    def height(self, cpu, address, size, data):
        args = [signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + index)) for index in range(4)]
        self.queries.append(args)
        if self.height_results is not None:
            height, material = self.height_results.pop(0)
            write(self, TERRAIN + 16, "<H", material)
            self.supply(height)


def owned_distance(machines):
    count = 0
    edges = (MINIMUM, -32768, -32767, -32766, -1, 0, 1, 32766, 32767, 32768, 0x7FFFFFFF)
    for x, y, z in itertools.product(edges, (MINIMUM, -65536, -1, 0, 1, 65536), edges):
        squared = signed(x * x + y * y + z * z)
        valid = signed(abs(x)) < 32767 and signed(abs(z)) < 32767
        expected = machines[0].call(SQRT, squared) if valid else 0x7FFFFFFF
        for machine in machines:
            context(machine, A, P, R)
            write(machine, CURRENT, "<I", B)
            write(machine, PLAYER, "<I", T)
            write(machine, T + 0x2C, "<I", T + 0x170)
            position = (10000, -20000, 30000)
            write(machine, P, "<4i", *position, 0x12345678)
            write(
                machine,
                T + 0x170,
                "<4i",
                *(signed(a + b) for a, b in zip(position, (x, y, z))),
                -1234,
            )
            before = [
                get(machine, address, size)
                for address, size in ((A, 360), (P, 16), (T, 0x180))
            ]
            actual = machine.checked_call(DISTANCE, A)
            if actual != expected or machine.sqrt_inputs != (
                [squared & 0xFFFFFFFF] if valid else []
            ):
                raise ValueError(f"player-distance limit/overflow differs: {x, y, z}")
            if before != [
                get(machine, address, size)
                for address, size in ((A, 360), (P, 16), (T, 0x180))
            ]:
                raise ValueError(
                    "player-distance query modified its actors or positions"
                )
        count += 1
    return count


def owned_probes(machines):
    count = 0
    for tick, distance, yaw, heights in itertools.product(
        (0, 1, -2, -1),
        (-32768, -1, 0, 1000, 1500, 32767, 65537),
        (0, 1024, 3072, 4095),
        ((MINIMUM, MINIMUM), (2000, -2000), (MINIMUM + 1, 0x7FFFFFFF)),
    ):
        distance_short = short(distance)
        sine = short(-machines[0].call(SIN, yaw))
        cosine = short(-machines[0].call(COS, yaw))
        forward, side = (0, distance_short) if tick & 1 else (distance_short, 0)
        dx = short(signed(sine * forward - cosine * side) >> 12)
        dz = short(signed(cosine * forward + sine * side) >> 12)
        first = 2 if tick & 1 else 0
        for machine in machines:
            context(machine, A, P, R)
            # Actor-owned contexts differ from the globals used by this helper.
            write(machine, A + 0x2C, "<2I", A + 0x170, A + 0x180)
            write(machine, A + 0x170, "<3i", 111, 222, 333)
            write(machine, A + 0x180, "<3h", 9, 2048, 8)
            write(machine, BRAIN_GLOBAL, "<I", BRAIN)
            put(machine, BRAIN - 8, b"\x69" * 8 + b"\x37" * 92 + b"\x96" * 8)
            write(machine, TICK, "<I", tick & 0xFFFFFFFF)
            position = (0x7FFFFFFF, MINIMUM + 1999, MINIMUM)
            write(machine, P, "<4i", *position, -1234)
            write(machine, R, "<4h", 17, yaw, 19, -99)
            initial = get(machine, BRAIN - 8, 108)
            expected = bytearray(initial)
            for index, (height, material) in enumerate(
                zip(heights, (0x1234, 0xABCD)), first
            ):
                struct.pack_into(
                    "<i",
                    expected,
                    8 + 0x1C + index * 4,
                    MINIMUM if height == MINIMUM else signed(height - 2000),
                )
                struct.pack_into("<H", expected, 8 + 0x10 + index * 2, material)
            machine.height_results = list(zip(heights, (0x1234, 0xABCD)))
            machine.queries.clear()
            untouched = get(machine, A, 0x200), get(machine, P, 40)
            machine.checked_call(SAMPLE, distance)
            queries = [
                [
                    signed(position[0] + sign * dx),
                    signed(position[1] - 2000),
                    signed(position[2] + sign * dz),
                    3,
                ]
                for sign in (1, -1)
            ]
            if (
                get(machine, BRAIN - 8, 108) != expected
                or machine.queries != queries
                or machine.height_results
                or read(machine, TERRAIN + 16, "<H")[0] != 0xABCD
                or untouched != (get(machine, A, 0x200), get(machine, P, 40))
            ):
                raise ValueError(
                    f"alternating probe narrowing/order/untouched state differs: {tick, distance, yaw, heights}"
                )
        count += 1
    for machine in machines:
        machine.height_results = None
    return count


def replay(machines, directory, volume):
    files = volume_files(File(volume))
    counts = Counter()
    map_id, ids = None, None
    for machine in machines:
        context(machine, A, P, R)
        write(machine, PLAYER, "<I", B)
        write(machine, B + 0x2C, "<I", B + 0x170)
    with (directory / "jp-navigation-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
            for machine in machines:
                write(machine, P, "<3i", *row["position"])
                write(machine, R, "<3h", 0, row["yaw"], 0)
                write(machine, TICK, "<I", row["tick"])
                write(machine, SEED, "<I", row["seed"])
                write(machine, A, "<I", row["flags"])
                write(machine, A + 5, "<B", row["state"])
                write(machine, A + 8, "<h", 100)
                write(machine, A + 0xF0, "<H", row["old_held"])
                write(machine, A + 0x10C, "<i", row["floor"])
                write(machine, A + 0x5C, "<I", B if row["target"] else 0)
                write(machine, B + 0x170, "<3i", *row["target_position"])
                write(machine, B + 8, "<h", 100 if row["alive"] else 0)
                write(machine, FACING, "<i", row["facing"])
                write(machine, ALERT, "<h", row["alert"])
                write(machine, A + 0xC0, "<I", row["forced"])
                write(machine, A + 0xA4, "<4H", *row["materials"])
                write(machine, A + 0xB0, "<4i", *row["heights"])
                write(machine, TERRAIN, "<I", MAP)
                write(machine, MAP_ID, "<h", row["map"])
                for offset in (8, 12, 16, 24):
                    write(machine, TERRAIN + offset, "<I", 0)
                begin(machine, row)
                machine.queries.clear()
                if row["mode"] == "probe":
                    machine.stops.clear()
                    machine.checked_call(SAMPLE, row["probe_distance"])
                    actual = dict(
                        heights=list(read(machine, A + 0xB0, "<4i")),
                        materials=list(read(machine, A + 0xA4, "<4H")),
                        **terrain_state(machine, ids),
                    )
                else:
                    machine.stops = {FINISH}
                    machine.cpu.reg_write(mips.UC_MIPS_REG_S0, row["held"])
                    pc = machine.fragment(AFTER_BEHAVIOR)
                    if pc == RETURN:
                        raise ValueError(
                            "navigation fragment missed its saved boundary"
                        )
                    actual = dict(
                        held=machine.cpu.reg_read(mips.UC_MIPS_REG_S0) & 65535,
                        forced=read(machine, A + 0xC0, "<I")[0],
                        seed=read(machine, SEED, "<I")[0],
                        random=len(machine.random),
                    )
                assert_record(
                    actual,
                    row["expected"],
                    f"navigation {row['mode']} {counts[row['mode']]}",
                )
            counts[row["mode"]] += 1
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private navigation replay requires both --private and --volume")
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before navigation checks")
    machines = [NavigationMachine(original), NavigationMachine(rebuilt)]
    print(f"Player distance: {owned_distance(machines)} owned cases pass", flush=True)
    print(f"Surroundings: {owned_probes(machines)} owned cases pass", flush=True)
    if args.private:
        print(
            f"Existing JP navigation: {replay(machines, args.private, args.volume)} pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
