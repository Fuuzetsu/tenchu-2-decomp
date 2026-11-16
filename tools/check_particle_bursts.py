#!/usr/bin/env python3
"""Check weighted particle initialization and directed spread against JP code.

Uses the existing guarded effect-pool instruction fixture. Table values come
from the user's executable or owned synthetic edge cases; no assets are saved.
"""

import hashlib
import itertools
import json
import struct

from check_effect_pool import patch, run
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_water_effects import (
    MAIN_SYMBOLS as WATER_SYMBOLS,
    POSITION,
    WaterMachine,
    peek,
    prepare,
)

POINT, DIRECTED, RECTANGLE = 0x8003CBC4, 0x8003CD78, 0x8003D190
TABLES, CONTROLS = 0x80083770, 0x801B0008
WEIGHTS = (TABLES, TABLES + 240)
SHIFTS = (TABLES + 192, TABLES + 432)


MAIN_SYMBOLS = {
    **WATER_SYMBOLS,
    "InitPointBurst": POINT,
    "InitDirectedPointBurst": DIRECTED,
    "InitRectangleBurst": RECTANGLE,
    "PointBurstWeights": WEIGHTS[0],
    "RectangleBurstWeights": WEIGHTS[1],
    "PointBurstShifts": SHIFTS[0],
    "RectangleBurstShifts": SHIFTS[1],
}


def weights(symbols):
    return symbols["PointBurstWeights"], symbols["RectangleBurstWeights"]


def shifts(symbols):
    return symbols["PointBurstShifts"], symbols["RectangleBurstShifts"]


def integer(expected, address, fmt):
    return struct.unpack(fmt, peek(expected, address, struct.calcsize(fmt)))[0]


def initialize(
    expected, payload, source, controls, gravity, table, symbols=MAIN_SYMBOLS
):
    patch(expected, payload, peek(expected, source, 16))
    for i in range(12):
        for axis in range(3):
            value = 0
            for j in range(4):
                control = integer(expected, controls + j * 8 + axis * 2, "<h")
                weight = integer(
                    expected, weights(symbols)[table] + i * 16 + j * 4, "<i"
                )
                value = signed(value + control * weight)
            patch(
                expected,
                payload + 0x70 + i * 8 + axis * 2,
                struct.pack("<h", short(value >> 4)),
            )
        for axis in range(3):
            value = integer(expected, payload + 0x70 + i * 8 + axis * 2, "<h")
            shift = integer(expected, shifts(symbols)[table] + i * 4, "<I") & 31
            patch(
                expected,
                payload + 0x10 + i * 8 + axis * 2,
                struct.pack("<h", short(value << shift)),
            )
    patch(expected, payload + 0xE0, struct.pack("<h", short(gravity)))


def setup(machines, tables, case, synthetic, symbols=MAIN_SYMBOLS):
    positions = (
        (0, 0, 0, 17),
        (-1, -17, -32768, -19),
        (-2147483648, 2147483647, -1, 0x76543210),
    )
    expected, active = prepare(machines, 3, positions[case % 3], 0x12345678, symbols)
    payload = active[1] + 12
    patch(
        expected,
        payload,
        bytes((i * 71 + case * 23) & 255 for i in range(236)),
        machines,
    )
    vectors = [
        short(value)
        for value in (
            -32768,
            32767,
            case * 371,
            17,
            case * -731,
            -1,
            32767,
            -19,
            32767,
            case * 71,
            -32768,
            0x4321,
            -1,
            -32768,
            case * -101,
            -1234,
        )
    ]
    expected[CONTROLS - 8] = bytearray(
        b"\x69" * 8 + struct.pack("<16h", *vectors) + b"\x96" * 8
    )
    expected[symbols["PointBurstWeights"] - 8] = bytearray(
        b"\x59" * 8 + tables + b"\x95" * 8
    )
    if synthetic:
        coefficient_values = (-2147483648, 2147483647, -65537, -17, -1, 0, 1, 16, 65537)
        shift_values = (0, 1, 15, 16, 31, 32, 33, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF)
        for table in range(2):
            for i in range(48):
                patch(
                    expected,
                    weights(symbols)[table] + i * 4,
                    struct.pack(
                        "<i",
                        coefficient_values[
                            (i + case + table) % len(coefficient_values)
                        ],
                    ),
                )
            for i in range(12):
                patch(
                    expected,
                    shifts(symbols)[table] + i * 4,
                    struct.pack(
                        "<I", shift_values[(i + case + table) % len(shift_values)]
                    ),
                )
    for machine in machines:
        for base in (CONTROLS - 8, symbols["PointBurstWeights"] - 8):
            put(machine, base, bytes(expected[base]))
        # The wrapper leaves each local control vector's pad uninitialized.
        put(machine, 0x801FEE00, b"\x73" * 512)
    aliases = (
        (POSITION, CONTROLS),
        (payload, CONTROLS),
        (payload + 0x10, CONTROLS),
        (POSITION, payload),
        (POSITION, payload + 0x70),
        (payload + 0x10, payload + 0x10),
    )
    source, controls = aliases[case % len(aliases)]
    return expected, payload, source, controls


def check_bursts(machines, tables, symbols=MAIN_SYMBOLS):
    count = 0
    gravities = (-2147483648, -65537, -32768, -1, 0, 1, 32767, 65536, 2147483647)
    for table, synthetic, case in itertools.product(range(2), (False, True), range(48)):
        expected, payload, source, controls = setup(
            machines, tables, case, synthetic, symbols
        )
        gravity = gravities[case % len(gravities)]
        initialize(expected, payload, source, controls, gravity, table, symbols)
        run(
            machines,
            expected,
            (symbols["InitPointBurst"], symbols["InitRectangleBurst"])[table],
            (payload, source, controls, gravity),
        )
        count += 1
    return count


def initialize_directed(
    expected, payload, source, direction, spread, symbols=MAIN_SYMBOLS
):
    spread = short(spread)
    x = integer(expected, direction, "<h")
    z = integer(expected, direction + 4, "<h")
    dx, dz = signed(spread * z) >> 4, signed(spread * x) >> 4
    vectors = (
        (x + dx, spread, z - dz),
        (x - dx, spread, z + dz),
        (x + dx, -spread, z - dz),
        (x - dx, -spread, z + dz),
    )
    # Expected-only controls: the original wrapper forms these on its stack.
    control_copy = 0x801A0000
    controls = bytearray().join(
        struct.pack("<4h", *map(short, vector), 0x7373) for vector in vectors
    )
    initialize(
        expected | {control_copy: controls},
        payload,
        source,
        control_copy,
        0,
        0,
        symbols,
    )


def check_directed(machines, tables, symbols=MAIN_SYMBOLS):
    count = 0
    spreads = (-2147483648, -65537, -32768, -17, -1, 0, 1, 32767, 65536, 2147483647)
    for synthetic, alias, spread in itertools.product((False, True), range(6), spreads):
        expected, payload, source, direction = setup(
            machines, tables, alias, synthetic, symbols
        )
        initialize_directed(expected, payload, source, direction, spread, symbols)
        run(
            machines,
            expected,
            symbols["InitDirectedPointBurst"],
            (payload, source, direction, spread),
        )
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before burst checks")
    machines = [WaterMachine(original), WaterMachine(rebuilt)]
    tables = get(machines[0], TABLES, 480)
    print(
        f"Particle bursts: {check_bursts(machines, tables)} weighted and {check_directed(machines, tables)} directed cases pass"
    )


if __name__ == "__main__":
    main()
