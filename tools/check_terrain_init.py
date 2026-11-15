#!/usr/bin/env python3
"""Check terrain initialization, path selection and collision-map relocation.

SDK memset/sprintf and all relocation instructions execute directly. File
acquisition supplies guarded synthetic or user-disc MCD buffers. These checks
cover the initializer, not file transport or ordinary-play behavior.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read, write
from check_actor_thinking import ThinkingMachine
from check_geometry import ROOT, short
from check_graphics import get, put
from disc import File, name_hash, volume_files

INIT, LOAD, CLEAR = 0x8002D86C, 0x80014F24, 0x8007FA10
CONTEXT, POOL, SEQUENCE = 0x8008E804, 0x800C3038, 0x8008E9BC
MAP, OLD = 0x80100000, 0x801E0000
POOL_SIZE = 64 * 48


class InitMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.events, self.mutations = [], {}
        for address in (LOAD, CLEAR):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def call(self, address, *args, instruction_limit=1000000):
        return super().call(address, *args, instruction_limit=instruction_limit)

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address == CLEAR:
            if args != [POOL, 0, POOL_SIZE]:
                raise ValueError("terrain reset changed its collision pool extent")
            event = [
                "clear",
                *read(self, CONTEXT + 4, "<h"),
                *read(self, CONTEXT + 18, "<h"),
            ]
        else:
            path = get(self, args[0], 256).split(b"\0", 1)[0].decode("ascii")
            event = [
                "load",
                path,
                *read(self, CONTEXT, "<I"),
                *read(self, CONTEXT + 4, "<h"),
                *read(self, CONTEXT + 18, "<h"),
            ]
        self.events.append(event)
        for location, fmt, value in self.mutations.get(event[0], ()):
            write(self, location, fmt, value)
        if address == LOAD:
            cpu.reg_write(mips.UC_MIPS_REG_V0, MAP)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def buffer(count, offsets=()):
    data = bytearray((i * 17 + 31) & 255 for i in range(16 + max(count, 1) * 16 + 32))
    struct.pack_into("<I6h", data, 0, 0xA0000000, -20, 30, 1, 1, 100, count)
    for i in range(max(count, 1)):
        struct.pack_into(
            "<I", data, 28 + i * 16, offsets[i % len(offsets)] if offsets else 0
        )
    return bytes(data)


def check(machines, raw_map, sequence, data, mutations=None, repeat=False):
    count = struct.unpack_from("<h", data, 14)[0]
    if len(data) < 16 + max(count, 0) * 16:
        raise ValueError("fixture MCD has a truncated cell table")
    before = b"\x69" * 8 + data + b"\x96" * 8
    before_context = bytearray(b"\xa5" * 28)
    struct.pack_into("<Ih", before_context, 0, OLD, 0x4321)
    struct.pack_into("<h", before_context, 18, 0x2345)
    wanted_pool = b"\x69" * 8 + bytes(POOL_SIZE) + b"\x96" * 8
    states = []
    for machine in machines:
        put(machine, MAP - 8, before)
        put(machine, CONTEXT, bytes(before_context))
        put(machine, POOL - 8, b"\x69" * 8 + b"\x5a" * POOL_SIZE + b"\x96" * 8)
        write(machine, SEQUENCE, "<h", sequence)
        machine.mutations = mutations or {}
        expected_data = bytearray(data)
        expected_context = bytearray(before_context)
        expected_sequence = sequence
        for _ in range(2 if repeat else 1):
            machine.events.clear()
            machine.checked_call(INIT, raw_map)
            expected_events = [
                ["clear", 0, struct.unpack_from("<h", expected_context, 18)[0]]
            ]
            struct.pack_into("<h", expected_context, 4, 0)
            for location, fmt, value in machine.mutations.get("clear", ()):
                if location == SEQUENCE:
                    expected_sequence = value
                else:
                    struct.pack_into(fmt, expected_context, location - CONTEXT, value)
            struct.pack_into("<h", expected_context, 18, 0)
            if short(raw_map) >= 0:
                filename = {179: "map2.mcd", 216: "map2.mcd", 245: "map3.mcd"}.get(
                    expected_sequence, "map.mcd"
                )
                path = rf"o:\cdimage\game\stage\map{short(raw_map)}\{filename}"
                expected_events.append(
                    [
                        "load",
                        path,
                        struct.unpack_from("<I", expected_context)[0],
                        struct.unpack_from("<h", expected_context, 4)[0],
                        0,
                    ]
                )
                for location, fmt, value in machine.mutations.get("load", ()):
                    if location == SEQUENCE:
                        expected_sequence = value
                    else:
                        struct.pack_into(
                            fmt, expected_context, location - CONTEXT, value
                        )
                struct.pack_into("<I", expected_context, 0, MAP)
                for i in range(max(count, 0)):
                    offset = struct.unpack_from("<I", expected_data, 28 + i * 16)[0]
                    if offset:
                        struct.pack_into(
                            "<I",
                            expected_data,
                            28 + i * 16,
                            (MAP + offset) & 0xFFFFFFFF,
                        )
            expected = (
                expected_events,
                wanted_pool,
                bytes(expected_context),
                b"\x69" * 8 + bytes(expected_data) + b"\x96" * 8,
                expected_sequence,
            )
            actual = (
                machine.events[:],
                get(machine, POOL - 8, POOL_SIZE + 16),
                get(machine, CONTEXT, 28),
                get(machine, MAP - 8, len(before)),
                read(machine, SEQUENCE, "<h")[0],
            )
            if actual != expected:
                changed = [
                    name
                    for name, a, b in zip(
                        ("events", "pool", "context", "MCD", "sequence"),
                        actual,
                        expected,
                    )
                    if a != b
                ]
                raise ValueError(
                    f"terrain init differs in {changed}: map={raw_map}, sequence={sequence}, count={count}; events {actual[0]} != {expected[0]}"
                )
        states.append(actual)
    if states[0] != states[1]:
        raise ValueError("retail/rebuilt terrain initialization differs")


def owned(machines):
    count = 0
    for map_id, sequence in itertools.product(
        (-2147483648, -65536, -32768, -1, 0, 23, 32767, 32768, 65535, 65536, 65559),
        (-32768, 178, 179, 180, 215, 216, 217, 244, 245, 246, 32767),
    ):
        check(machines, map_id, sequence, buffer(4, (0, 64, 0xFFFFFFF0, 0x80100000)))
        count += 1
    for cells in (-32768, -1, 0, 1, 7, 64, 4096, 32767):
        check(machines, 2, 0, buffer(cells, (0, 32, 0xFFFFFFFF, 0x10000)), repeat=True)
        count += 1
    check(
        machines,
        7,
        0,
        buffer(3, (0, 32, 64)),
        mutations={
            "clear": ((SEQUENCE, "<h", 245), (CONTEXT + 18, "<h", 99)),
            "load": (
                (CONTEXT, "<I", OLD + 16),
                (CONTEXT + 4, "<h", -7),
                (CONTEXT + 18, "<h", 5),
                (SEQUENCE, "<h", 179),
            ),
        },
    )
    check(
        machines,
        -1,
        179,
        buffer(3, (0, 32, 64)),
        mutations={
            "clear": (
                (CONTEXT, "<I", OLD + 16),
                (CONTEXT + 4, "<h", -7),
                (CONTEXT + 18, "<h", 99),
            ),
        },
    )
    return count + 2


def disc_maps(machines, volume):
    files = volume_files(File(volume))
    count, cells = 0, 0
    for map_id in range(24):
        directory = name_hash(r"o:\cdimage\game\stage\map" + str(map_id))
        for name, sequence in (("map.mcd", 0), ("map2.mcd", 179), ("map3.mcd", 245)):
            source = files.get((directory, name_hash(name)))
            if source is None or source.size < 16:
                continue
            data = source.read(0, source.size)
            if len(data) >= OLD - MAP - 16:
                raise ValueError("MCD fixture exceeds its RAM reservation")
            check(machines, map_id, sequence, data)
            count += 1
            cells += max(struct.unpack_from("<h", data, 14)[0], 0)
    return count, cells


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before terrain init checks")
    machines = [InitMachine(original), InitMachine(rebuilt)]
    print(
        f"Terrain initialization: {owned(machines)} owned cases pass retail/rebuilt instructions",
        flush=True,
    )
    if args.volume:
        maps, cells = disc_maps(machines, args.volume)
        print(
            f"Disc terrain relocation: {maps} MCD files / {cells} cells pass retail/rebuilt instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
