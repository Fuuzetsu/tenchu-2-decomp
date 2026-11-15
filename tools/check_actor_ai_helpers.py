#!/usr/bin/env python3
"""Check AI geometry/command helpers and the separately linked chase draft.

Reuses the existing instruction fixture, real SDK trig/RNG, steering and pad
history routines. These owned boundary checks do not establish ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_idle import (
    A,
    B,
    P,
    R,
    ALERT,
    FACING,
    FLAGS,
    NOTICE,
    STEER,
    IdleMachine,
    initialize,
    next_random,
    snapshot,
)
from check_actor_setup import read, write
from check_actor_thinking import DIFFICULTY, SEED
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_pad import SET_COMMAND

VECTOR, FLAT, RANGE = 0x8002F374, 0x800316E8, 0x80031728
RAISE_POSITION, CHASE, COMMAND = 0x80031684, 0x80032068, 0x800327A8
SIN, COS, DRAFT = 0x8006FB50, 0x8006FC20, 0x801F0000
TARGET, TARGET_POSITION, OUTPUT = 0x801D0000, 0x801D1000, 0x801D2000
COMMANDS, STANDING, JUMPING = 0x8008EA48, 0x80083410, 0x800834B0


class HelperMachine(IdleMachine):
    def __init__(self, image):
        super().__init__(image)
        self.calls = []
        for address in (VECTOR, STEER, SET_COMMAND):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe, begin=address, end=address
            )

    def observe(self, cpu, address, size, data):
        self.calls.append(
            (address, *(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)))
        )


def velocity(machine, forward, side, angle):
    sine = -machine.checked_call(SIN, short(angle))
    cosine = -machine.checked_call(COS, short(angle))
    forward, side = short(forward), short(side)
    return signed(sine * forward - cosine * side), signed(
        cosine * forward + sine * side
    )


def check_vectors(machines):
    cases = itertools.product(
        (-65537, -32768, -1, 0, 79, 32767, 65535),
        (-32768, -13, 0, 32767),
        (-32768, -1024, 0, 1, 1024, 32767, 65536),
    )
    count = 0
    for forward, side, angle in cases:
        for machine in machines:
            initialize(machine)
            x, z = velocity(machine, forward, side, angle)
            for entry in (VECTOR, FLAT):
                before = snapshot(machine)
                put(machine, OUTPUT - 8, b"\x69" * 32)
                expected = bytearray(get(machine, OUTPUT - 8, 32))
                if entry == VECTOR:
                    struct.pack_into("<3i", expected, 8, x, 0, z)
                    args = forward, side, angle
                else:
                    struct.pack_into(
                        "<3h", expected, 8, short(x >> 12), 0, short(z >> 12)
                    )
                    args = angle, forward, side
                machine.checked_call(entry, OUTPUT, *args)
                if (
                    get(machine, OUTPUT - 8, 32) != expected
                    or snapshot(machine) != before
                ):
                    raise ValueError(
                        f"velocity width, scale, Y or retained padding differs: {entry:x}, {args}"
                    )
            machine.calls.clear()
        count += 2
    return count


def check_range(machines):
    values = (-2147483648, -1, 0, 1, 2147483647, 0x100000000)
    count = 0
    for value, lower, upper in itertools.product(values, repeat=3):
        for machine in machines:
            initialize(machine)
            before = snapshot(machine)
            if (
                machine.checked_call(RANGE, value, lower, upper)
                != (signed(lower) < signed(value) < signed(upper))
                or snapshot(machine) != before
            ):
                raise ValueError(
                    "strict signed range comparison or retained state differs"
                )
        count += 1
    return count


def check_notice(machines):
    count = 0
    for level, cause, pointer in itertools.product(
        (1, 2, 3), (-32768, -1, 0, 1, 2, 3, 65537), (P, NOTICE, ALERT)
    ):
        cause = short(cause)
        base = (600, 450, 300)[level - 1]
        duration = (
            short(-cause)
            if cause < 0
            else base >> 1
            if cause == 1
            else base * 3 >> 2
            if cause == 2
            else base
        )
        for machine in machines:
            initialize(machine)
            write(machine, DIFFICULTY, "<h", level)
            write(machine, NOTICE, "<4i", -1234, 0x7FFFFFFF, -2147483648, -99)
            notice_before = get(machine, NOTICE - 8, 32)
            actor, brain = get(machine, A - 8, 376), get(machine, B - 8, 108)
            globals_before = bytearray(get(machine, ALERT - 8, 52))
            struct.pack_into("<h", globals_before, 8, duration)
            position = (
                bytes(globals_before[8:24])
                if pointer == ALERT
                else get(machine, pointer, 16)
            )
            wanted = (
                notice_before[:8]
                + position[:12]
                + struct.pack("<i", 1)
                + notice_before[24:]
            )
            machine.checked_call(RAISE_POSITION, cause, pointer)
            if (
                get(machine, NOTICE - 8, 32) != wanted
                or get(machine, ALERT - 8, 52) != globals_before
                or get(machine, A - 8, 376) != actor
                or get(machine, B - 8, 108) != brain
                or machine.random
            ):
                raise ValueError(
                    "alert update-before-copy, alias, vector padding or duration differs"
                )
        count += 1
    return count


def check_commands(machines):
    ids = set((-32768, -1, 0, 0x910, 0x10910, 0x8000910, 0xFFFF, 0x7FFFFFFF))
    for table in (STANDING, JUMPING):
        index = 0
        while (command := read(machines[0], table + index * 16, "<h")[0]) != -1:
            ids.add(command)
            index += 1
    count = 0
    for command, held, age in itertools.product(
        sorted(ids), (0, 0x10, 0x8000, 0xFFFF), (0, 7, 32767, 65535)
    ):
        for machine in machines:
            initialize(machine)
            write(
                machine,
                A + 0xF0,
                "<4H4B7H",
                held,
                0x1234,
                age,
                55,
                1,
                2,
                3,
                4,
                *range(1, 8),
            )
            before = get(machine, A - 8, 376)
            table = JUMPING if short(command) == 0x910 else STANDING
            write(machine, COMMANDS, "<I", table)
            expected_result = machine.checked_call(SET_COMMAND, A + 0xF0, command)
            expected = snapshot(machine)
            put(machine, A - 8, before)
            write(machine, COMMANDS, "<I", 0x12345678)
            machine.calls.clear()
            result = machine.checked_call(COMMAND, command)
            if (
                result != expected_result
                or snapshot(machine) != expected
                or read(machine, COMMANDS, "<I")[0] != table
                or len(machine.calls) != 1
                or machine.calls[0][1:3] != (A + 0xF0, short(command) & 0xFFFFFFFF)
            ):
                raise ValueError(
                    "actor command table, signed ID, input pointer or pad history differs"
                )
        count += 1
    return count


def check_chase(machines):
    cases = [dict()]
    for key, values in {
        "present": (False,),
        "distance": (-2147483648, 0, 999, 1000, 2147483647),
        "reach": (-2147483648, -32769, -1, 0, 32767, 32768, 65536, 2147483647),
        "target": (
            (10499, 20499),
            (10500, 20499),
            (10499, 20500),
            (-2147473648, 20000),
        ),
        "offset": (
            (0, 0, 0, -55),
            (1, -99, 0, -55),
            (0, 99, -1, -55),
            (-2147483648, 0, 2147483647, -55),
        ),
        "yaw": (-32768, -2048, 0, 1024, 32767),
        "facing": (-2147483648, 299, 300, 301),
        "flags": (0, 1, 0x8000, 0x48000),
        "seed": (0, 3, 0xFFFFFFFF),
    }.items():
        cases.extend({key: value} for value in values)
    cases.extend(
        dict(flags=flags, facing=facing, target=target, offset=(1, 55, 0, -55))
        for flags, facing, target in itertools.product(
            (0, 0x8000, 0x48000), (299, 300), ((10000, 10000), (20000, 20000))
        )
    )
    for changes in cases:
        row = (
            dict(
                present=True,
                distance=20000,
                reach=1000,
                target=(12000, 23000),
                offset=(0, 77, 0, -55),
                yaw=1023,
                facing=300,
                flags=0,
                seed=3,
            )
            | changes
        )
        states = []
        for index, machine in enumerate(machines):
            initialize(machine)
            write(machine, A + 0x5C, "<I", TARGET if row["present"] else 0)
            put(machine, TARGET - 8, b"\x69" * 376)
            write(machine, TARGET + 0x2C, "<I", TARGET_POSITION)
            write(
                machine,
                TARGET_POSITION,
                "<4i",
                row["target"][0],
                1234,
                row["target"][1],
                -123,
            )
            write(machine, B + 0x18, "<i", row["distance"])
            write(machine, B + 0x34, "<4i", *row["offset"])
            write(machine, R + 2, "<h", row["yaw"])
            write(machine, FACING, "<i", row["facing"])
            write(machine, FLAGS, "<I", row["flags"])
            write(machine, SEED, "<I", row["seed"])
            x = signed(row["target"][0] + row["offset"][0] - 10000)
            z = signed(row["target"][1] + row["offset"][2] - 20000)
            moving = (
                row["present"]
                and not (signed(abs(x)) < 500 and signed(abs(z)) < 500)
                and row["distance"] >= row["reach"]
            )
            seed, random = row["seed"], []
            offset = row["offset"]
            if moving and not (offset[0] | offset[2]):
                random = [seed]
                seed, angle = next_random(seed)
                angle &= 2047
                side = short(
                    signed(machine.checked_call(COS, angle) * row["reach"]) >> 12
                )
                forward = short(
                    signed(machine.checked_call(SIN, angle) * row["reach"]) >> 12
                )
                vx, vz = velocity(machine, forward, side, row["yaw"])
                offset = vx >> 12, 0, vz >> 12, offset[3]
            retained = (
                get(machine, A - 8, 376),
                get(machine, TARGET - 8, 376),
                get(machine, TARGET_POSITION, 16),
            )
            machine.calls.clear()
            result = machine.checked_call(CHASE if index == 0 else DRAFT, row["reach"])
            steering = [call for call in machine.calls if call[0] == STEER]
            if (
                read(machine, B + 0x34, "<4i") != offset
                or read(machine, SEED, "<I")[0] != seed
                or machine.random != random
                or retained
                != (
                    get(machine, A - 8, 376),
                    get(machine, TARGET - 8, 376),
                    get(machine, TARGET_POSITION, 16),
                )
                or len(steering) != int(moving)
                or (moving and steering[0][1:3] != (x & 0xFFFFFFFF, z & 0xFFFFFFFF))
                or (not moving and result != 0)
            ):
                raise ValueError(
                    f"chase cutoff, old-offset steering, RNG or retained fields differs: {row}"
                )
            states.append((result, snapshot(machine), machine.calls[:]))
        if states[0] != states[1]:
            raise ValueError(f"original/separately linked chase differs: {row}")
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before AI-helper checks")
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/actor_chase_input.c",
        DRAFT,
        ["CurrentActorThinking", "ActorThinkingFlags", "ActorFacingAngle"],
    )
    machines = [HelperMachine(original), HelperMachine(rebuilt)]
    put(machines[1], DRAFT, code)
    for label, check in [
        ("Movement vectors", check_vectors),
        ("Open range", check_range),
        ("Alert position", check_notice),
        ("Actor commands", check_commands),
        ("Chase draft", check_chase),
    ]:
        print(
            f"{label}: {check(machines)} owned cases pass original/rebuilt instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
