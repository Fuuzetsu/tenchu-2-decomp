#!/usr/bin/env python3
"""Check paper construction/motion and replay the existing JP paper records.

Reuses the quad/pool/SDK arithmetic fixtures. Model world points are supplied;
projection and final submission retain the quad fixture's explicit boundaries.
Saved records are instruction evidence, not GPU or ordinary-play validation.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_actor_thinking import SEED
from check_effect_pool import LIST, patch, run, word
from check_geometry import COS, ROOT, SIN, Machine, short, signed
from check_graphics import put
from check_quad_effects import (
    DRAW,
    MOTIONS,
    QuadMachine,
    construct_quad,
    decoded,
    field,
    seed_quad,
    setup,
)
from check_sprite_spawns import half, random15
from check_water_effects import POSITION, peek

SPAWN, WORLD, PAPER_QUAD = 0x80043FE8, 0x8002F05C, 0x800C54C0
OUTWARD, RISING, BURST, SCATTER = MOTIONS
ACTOR, MODEL, SECOND = 0x801C0008, 0x801C2008, 0x801E1008


class PaperMachine(QuadMachine):
    def __init__(self, image):
        super().__init__(image)
        self.world_sources = {MODEL + 0xB4: POSITION, MODEL + 0x10C: SECOND}
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.world, begin=WORLD, end=WORLD)

    def world(self, cpu, address, size, data):
        coordinate, offset = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2)]
        self.events.append(("world", coordinate, offset))
        if offset != 0:
            raise ValueError("paper constructor supplied an unexpected model offset")
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.world_sources[coordinate])
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def prepare_paper(machines, initial=0, seed=1):
    expected, active = setup(machines, initial, seed)
    expected[ACTOR - 8] = bytearray((i * 53 + 19) & 255 for i in range(0x78))
    word(expected, ACTOR + 0x60, MODEL)
    expected[SECOND - 8] = bytearray(
        b"\x71" * 8
        + struct.pack("<4i", 2147483647, -2147483648, 65537, -21)
        + b"\x17" * 8
    )
    expected[PAPER_QUAD - 8] = bytearray(b"\x61" * 8 + bytes(40) + b"\x16" * 8)
    for machine in machines:
        for base in (ACTOR - 8, SECOND - 8, PAPER_QUAD - 8):
            put(machine, base, bytes(expected[base]))
    return expected, active


def radial(math_machine, radius, yaw):
    # The SDK trig tables execute; the independent expectation keeps fixed-point
    # multiplication, signed shifts and halfword wrapping explicit.
    return tuple(
        short(signed(-math_machine.call(entry, short(yaw)) * short(radius)) >> 12)
        for entry in (SIN, COS)
    )


def spawn(expected, active, kind, events, math_machine):
    events.append(("world", MODEL + 0xB4, 0))
    source = POSITION
    for _ in range(16):
        data = construct_quad(expected, active, events) + 12
        patch(expected, data, peek(expected, source, 16))
        word(expected, data + 0xD0, PAPER_QUAD)
        half(expected, data + 0xDA, 8)
        half(expected, data + 0xD8, 1)
        for i, (x, y) in enumerate(((-80, -80), (80, -80), (-80, 80), (80, 80))):
            patch(expected, data + 0xB0 + i * 8, struct.pack("<3h", x, y, 0))
        if kind not in (0, 1):
            events.append(("world", MODEL + 0x10C, 0))
            source = SECOND
            patch(expected, data, peek(expected, source, 16))
        for i in range(8):
            offset, rotation, velocity = (
                data + 0x10 + i * 8,
                data + 0x50 + i * 6,
                data + 0x80 + i * 6,
            )
            if kind in (0, 1):
                if kind == 0:
                    for axis in (0, 2):
                        half(
                            expected,
                            offset + axis * 2,
                            (random15(expected, events) & 2047) - 1024,
                        )
                half(expected, offset + 2, 512 - (random15(expected, events) & 2047))
                for axis in range(3):
                    half(
                        expected, rotation + axis * 2, random15(expected, events) & 4095
                    )
                half(
                    expected,
                    offset + 6,
                    signed(
                        field(expected, offset + 2)
                        - field(expected, data + 4, "<i")
                        - 2048
                    )
                    >> 3,
                )
            else:
                half(expected, velocity + 2, -48 - (random15(expected, events) & 63))
                half(expected, rotation + 2, random15(expected, events) & 4095)
                if kind == 2:
                    half(expected, rotation + 2, random15(expected, events) & 4095)
                    half(
                        expected,
                        velocity,
                        (
                            (random15(expected, events) & 63)
                            - field(expected, velocity + 2)
                        )
                        >> 3,
                    )
                else:
                    radius = (
                        (random15(expected, events) & 31)
                        - field(expected, velocity + 2)
                    ) >> 3
                    x, z = radial(math_machine, radius, field(expected, rotation + 2))
                    half(expected, velocity, x)
                    half(expected, velocity + 4, z)
                for axis in (0, 2):
                    half(
                        expected, rotation + axis * 2, random15(expected, events) & 4095
                    )
        age, lifetime, motion = {
            0: (0, 30, OUTWARD),
            1: (0, 120, RISING),
            2: (-30, 36, BURST),
        }.get(kind, (-30, 80, SCATTER))
        word(expected, data + 0xDC, age)
        word(expected, data + 0xE0, lifetime)
        word(expected, data + 0xE4, motion)


def check_construction(machines, math_machine):
    count = 0
    for initial, kind, seed in itertools.product(
        (0, 48, 61, 62), (-2147483648, -1, 0, 1, 2, 3, 2147483647), (0, 0xFFFFFFFF)
    ):
        expected, active = prepare_paper(machines, initial, seed)
        events = []
        spawn(expected, active, kind, events, math_machine)
        run(machines, expected, SPAWN, (ACTOR, kind), events=events)
        count += 1
    return count


def motion(expected, data, entry, math_machine):
    age = field(expected, data + 0xDC, "<i")
    if entry in (BURST, SCATTER) and age < 0:
        return
    for i in range(max(0, field(expected, data + 0xDA))):
        offset, rotation, velocity = (
            data + 0x10 + i * 8,
            data + 0x50 + i * 6,
            data + 0x80 + i * 6,
        )
        half(expected, rotation, field(expected, rotation) + 341)
        half(expected, rotation + 4, field(expected, rotation + 4) + 113)
        if entry == SCATTER:
            for axis in (0, 2):
                half(
                    expected,
                    offset + axis * 2,
                    field(expected, offset + axis * 2)
                    + field(expected, velocity + axis * 2),
                )
        else:
            if entry == OUTWARD:
                half(expected, offset + 2, field(expected, offset + 2) + 40)
            delta = {
                OUTWARD: 240 - 4 * age,
                RISING: (age + 10) * 11,
                BURST: (age >> 2) * 11,
            }[entry]
            half(expected, rotation + 2, field(expected, rotation + 2) + delta)
            if entry == BURST:
                half(
                    expected,
                    offset + 6,
                    field(expected, offset + 6) + field(expected, velocity),
                )
            x, z = radial(
                math_machine, field(expected, offset + 6), field(expected, rotation + 2)
            )
            half(expected, offset, x)
            half(expected, offset + 4, z)
        if entry in (BURST, SCATTER) or (
            entry == RISING and field(expected, velocity + 2) > 0
        ):
            half(
                expected,
                offset + 2,
                field(expected, offset + 2) + field(expected, velocity + 2),
            )
            half(
                expected,
                velocity + 2,
                field(expected, velocity + 2) + (-10 if entry == RISING else 5),
            )
    if entry in (RISING, BURST) and age >= signed(
        field(expected, data + 0xE0, "<i") - 1
    ):
        word(expected, data + 0xE0, 60 if entry == RISING else 15)
        word(expected, data + 0xDC, 0)
        word(expected, data + 0xE4, OUTWARD if entry == RISING else RISING)


def check_motion(machines, math_machine):
    count = 0
    for entry, particles, age, lifetime in itertools.product(
        MOTIONS,
        (-32768, -1, 0, 1, 8, 9),
        (-2147483648, -31, -1, 0, 14, 15, 35, 36, 59, 60, 119, 120, 2147483647),
        (-2147483648, 0, 15, 36, 120, 2147483647),
    ):
        expected, active = setup(machines, 1)
        data = seed_quad(machines, expected, active[0], particles, age, lifetime, entry)
        for i, speed in enumerate((-32768, -1, 0, 1, 9, 10, 11, 32767)):
            patch(expected, data + 0x82 + i * 6, struct.pack("<h", speed), machines)
        motion(expected, data, entry, math_machine)
        run(machines, expected, entry, (data,))
        count += 1
    return count


def active_records(machine):
    result = []
    record = read(machine, LIST + 8, "<I")[0]
    while record:
        if record in result or len(result) == 62:
            raise ValueError(
                "paper active list repeats or exceeds the original capacity"
            )
        result.append(record)
        record = read(machine, record + 8, "<I")[0]
    return result


def replay_private(machines, directory):
    cases = commands = calls = 0
    for line in (directory / "jp-paper-oracle.jsonl").read_text().splitlines():
        row = json.loads(line)
        prepare_paper(machines, seed=row["seed"])
        for machine in machines:
            for command in row["commands"]:
                for source in (POSITION, SECOND):
                    put(machine, source, struct.pack("<4i", *command["position"], 0))
                machine.events.clear()
                machine.checked_call(SPAWN, ACTOR, command["kind"])
                commands += 1
            active = active_records(machine)
            if (
                decoded(machine, active) != row["before"]
                or read(machine, SEED, "<I")[0] != row["seed_after"]
            ):
                raise ValueError(
                    f"saved paper construction/seed differs at case {cases}"
                )
            for record, particle in zip(active, row["initial"], strict=True):
                put(machine, record + 12 + 0xDC, struct.pack("<i", particle["age"]))
            if decoded(machine, active) != row["initial"]:
                raise ValueError(f"saved paper initial state differs at case {cases}")
            machine.zero_projection = True
            for _ in range(row["ticks"]):
                for record in active_records(machine):
                    machine.events.clear()
                    machine.checked_call(DRAW, record)
                    calls += 1
            if decoded(machine, active_records(machine)) != row["after"]:
                raise ValueError(f"saved paper motion/dispatch differs at case {cases}")
        cases += 1
    return cases, commands // len(machines), calls // len(machines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before paper checks")
    machines = [PaperMachine(original), PaperMachine(rebuilt)]
    math_machine = Machine(original)
    constructors = check_construction(machines, math_machine)
    motions = check_motion(machines, math_machine)
    print(
        f"Paper effects: {constructors} construction/exhaustion and {motions} motion/transition cases pass",
        flush=True,
    )
    if args.private:
        cases, commands, calls = replay_private(machines, args.private)
        print(
            f"Existing JP paper records: {cases} cases / {commands} constructors / {calls} dispatcher calls pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
