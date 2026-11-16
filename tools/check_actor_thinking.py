#!/usr/bin/env python3
"""Check AI assignment and actor controller entry points against retail.

Reuses the existing private ai-oracle.tsv assignment records. RNG and pad
decoding execute directly; no AI program body or ordinary play is implied.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_actions import CURRENT
from check_actor_setup import read, write
from check_geometry import ROOT, SQRT, Machine, short
from check_graphics import get, put
from check_pad import PORTS

ASSIGN, TABLE, RANDOM = 0x8002FB20, 0x800835FC, 0x8007FA40
DISABLED, PAD1, PAD2, STATIONARY = 0x800328C4, 0x800328CC, 0x800328FC, 0x80033160
MAP, DIFFICULTY, SEED = 0x8008E9C2, 0x8008E82E, 0x800D05E0
THINKING, ACTOR = 0x80110000, 0x801C0000
SAVED = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]
OVERRIDE_MAPS = (2, 3, 9, 10, 11, 12, 16, 18, 19)


class ThinkingMachine(Machine):
    def __init__(self, image, *, gp=0x8008E464, sqrt_address=SQRT):
        super().__init__(image, gp=gp, sqrt_address=sqrt_address)
        self.random = []
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.on_random, begin=RANDOM, end=RANDOM
        )

    def on_random(self, cpu, address, size, data):
        self.random.append(read(self, SEED, "<I")[0])

    def checked_call(self, entry, *args):
        saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
        for register, value in zip(SAVED, saved):
            self.cpu.reg_write(register, value)
        result = self.call(entry, *args)
        if (
            self.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
            or self.cpu.reg_read(mips.UC_MIPS_REG_GP) != self.gp
            or [self.cpu.reg_read(register) for register in SAVED] != saved
        ):
            raise ValueError(
                "thinking routine failed to restore stack or saved registers"
            )
        return result


def registrations(machine):
    return dict(read(machine, TABLE + index * 8, "<h2xI") for index in range(17))


def assignment(machines, code, map_id, difficulty, seed, initial, expected):
    states = []
    for machine in machines:
        machine.random.clear()
        table = registrations(machine)
        before = b"\x69" * 8 + bytes((i * 13 + 31) & 255 for i in range(0x4C))
        before += struct.pack("<4I", *(table[value] for value in initial)) + b"\x96" * 8
        put(machine, THINKING - 8, before)
        write(machine, MAP, "<h", map_id)
        write(machine, DIFFICULTY, "<h", difficulty)
        write(machine, SEED, "<I", seed)
        result = machine.checked_call(ASSIGN, THINKING, code)
        after = get(machine, THINKING - 8, len(before))
        reverse = {address: code for code, address in table.items()}
        functions = tuple(
            reverse[value] for value in read(machine, THINKING + 0x4C, "<4I")
        )
        actual = (result, read(machine, SEED, "<I")[0], len(machine.random), *functions)
        if actual != expected:
            raise ValueError(
                f"AI assignment differs: {code, map_id, difficulty, seed}; {actual} != {expected}"
            )
        wanted = (
            before[:0x54]
            + struct.pack("<4I", *(table[value] for value in expected[3:]))
            + before[-8:]
        )
        if after != wanted:
            raise ValueError("AI assignment changed fields outside its callback slots")
        if (read(machine, MAP, "<h")[0], read(machine, DIFFICULTY, "<h")[0]) != (
            map_id,
            difficulty,
        ):
            raise ValueError("AI assignment changed mission or difficulty")
        states.append((after, machine.random[:], get(machine, TABLE, 17 * 8)))
    if states[0] != states[1]:
        raise ValueError("AI assignment original/rebuilt state differs")


def check_assignments(machines):
    count = 0
    initial = (3, 0x20, 0x300, 0x2000)
    for code, map_id, difficulty, seed in itertools.product(
        (0, 1, 2, 3, 6, 0x2523, 0x2326, 0x1508, 0x114, 0x10001, 0x10003),
        (-32768, -1, 0, 1, 2, 3, 4, 9, 12, 16, 19, 20, 23, 32767),
        (-1, 0, 1, 2, 3, 4),
        (0, 3),
    ):
        mode = code & 65535
        programs = (
            [mode, *initial[1:]]
            if mode < 3
            else [mode & (15 << (4 * slot)) for slot in range(4)]
        )
        next_seed, calls = seed, 0
        if mode >= 3 and map_id in OVERRIDE_MAPS:
            if difficulty == 3 and programs[0] == 3:
                next_seed = (seed * 0x41C64E6D + 12345) & 0xFFFFFFFF
                calls = 1
                if next_seed >> 16 & 1:
                    programs[0] = 6
            elif difficulty == 1 and programs[0] == 6:
                programs[0] = 3
        expected = (0 if mode < 3 else 16, next_seed, calls, *programs)
        assignment(machines, code, map_id, difficulty, seed, initial, expected)
        count += 1
    return count


def check_player_inputs(machines):
    count = 0
    for entry, buttons, axes in itertools.product(
        (PAD1, PAD2),
        (0, 0x100, 0x8000, 0xFFFF),
        (
            (0x12, 0x34, x, y)
            for x, y in (
                (0, 0),
                (63, 63),
                (64, 64),
                (127, 128),
                (128, 127),
                (191, 191),
                (192, 192),
                (255, 255),
            )
        ),
    ):
        port = int(entry == PAD2)
        expected = buttons if buttons != 0xFFFF else 0
        if axes[2] & 64:
            expected |= 0x80 if axes[2] & 128 else 0x20
        if axes[3] & 64:
            expected |= 0x10 if axes[3] & 128 else 0x40
        snapshots = []
        for machine in machines:
            actor = bytearray(bytes((i * 7 + 11) & 255 for i in range(376)))
            put(machine, ACTOR - 8, bytes(actor))
            ports = bytearray(b"\xa5" * 152)
            struct.pack_into("<H4B", ports, port * 38 + 4, buttons, *axes)
            put(machine, PORTS, bytes(ports))
            write(machine, CURRENT, "<I", ACTOR)
            if machine.checked_call(entry) != short(expected):
                raise ValueError("actor controller returned the wrong signed input")
            actor[0x100:0x104] = bytes(axes)
            struct.pack_into("<H", ports, port * 38 + 4, expected)
            if (
                get(machine, ACTOR - 8, 376) != actor
                or get(machine, PORTS, 152) != ports
            ):
                raise ValueError(
                    "actor controller changed history, another actor field or the other port"
                )
            snapshots.append((bytes(actor), bytes(ports), read(machine, CURRENT, "<I")))
        if snapshots[0] != snapshots[1]:
            raise ValueError("actor controller original/rebuilt state differs")
        count += 1
    for entry in (DISABLED, STATIONARY):
        for machine in machines:
            # These distinct program identities must not read actor or pad memory.
            write(machine, CURRENT, "<I", 0x12345678)
            before = get(machine, ACTOR - 8, 376), get(machine, PORTS, 152)
            if machine.checked_call(entry) != 0 or before != (
                get(machine, ACTOR - 8, 376),
                get(machine, PORTS, 152),
            ):
                raise ValueError("empty actor input program changed state")
        count += 1
    return count


def replay_assignments(machines, directory):
    count = 0
    with (directory / "jp-ai-oracle.tsv").open() as records:
        for line in records:
            code, map_id, difficulty, seed, *values = map(int, line.split())
            assignment(
                machines, code, map_id, difficulty, seed, values[:4], tuple(values[4:])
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
        raise ValueError("run the exact GAME.EXE build before thinking checks")
    machines = [ThinkingMachine(original), ThinkingMachine(rebuilt)]
    print(
        f"AI assignment: {check_assignments(machines)} mode, mission, difficulty, RNG and retained-slot cases pass original/rebuilt instructions",
        flush=True,
    )
    print(
        f"Actor input: {check_player_inputs(machines)} port, analog, signed-return and empty-program cases pass original/rebuilt instructions",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP assignment oracle: {replay_assignments(machines, args.private)} records pass original/rebuilt instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
