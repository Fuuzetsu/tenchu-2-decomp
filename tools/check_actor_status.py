#!/usr/bin/env python3
"""Check alert/radar source and the separately linked victory draft.

Reuses the four complete-function portions of the existing JP status oracle.
RNG executes directly; victory action changes retain its supplied boundary.
The dispatcher fragments and ordinary play are outside this fixture's scope.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct

from build import compile_fixture
from check_actor_idle import A, B, ALERT, IdleMachine, initialize, next_random, snapshot
from check_actor_setup import read, write
from check_actor_thinking import DIFFICULTY, SEED
from check_geometry import ROOT, short, signed
from check_graphics import get, put

RESET, RAISE, RADAR, VICTORY = 0x80031574, 0x800315BC, 0x80032204, 0x8003292C
DURATIONS, RESET_DURATIONS = 0x8008E840, 0x8008E850
DRAFT, STACK = 0x801F0000, 0x801FF000


def check_alerts(machines):
    count = 0
    original_tables = [
        (get(machine, DURATIONS, 6), get(machine, RESET_DURATIONS, 6))
        for machine in machines
    ]
    for level, values, cause in itertools.product(
        (1, 2, 3),
        ((600, 450, 300), (-32768, -3, 32767)),
        (-32768, -30000, -1, 0, 1, 2, 3, 4, 32767, 65535, 65537),
    ):
        narrowed = short(cause)
        duration = values[level - 1]
        expected = (
            short(-narrowed)
            if narrowed < 0
            else duration >> 1
            if narrowed == 1
            else (duration * 3) >> 2
            if narrowed == 2
            else duration
        )
        for machine in machines:
            initialize(machine)
            write(machine, DURATIONS, "<3h", *values)
            write(machine, RESET_DURATIONS, "<3h", 1234, -2345, 30000)
            write(machine, DIFFICULTY, "<h", level)
            write(machine, ALERT, "<h", -1234)
            before = bytearray(get(machine, ALERT - 8, 52))
            struct.pack_into("<h", before, 8, expected)
            retained = get(machine, A - 8, 376), get(machine, B - 8, 108)
            machine.checked_call(RAISE, cause)
            if (
                get(machine, ALERT - 8, 52) != before
                or retained != (get(machine, A - 8, 376), get(machine, B - 8, 108))
                or machine.random
                or machine.actions
            ):
                raise ValueError(
                    "alert cause conversion, signed shift or table identity differs"
                )
        count += 1
    for entry, level in itertools.product((RAISE, RESET), (-2, 0, 1, 2, 3, 4, 5)):
        for machine in machines:
            initialize(machine)
            # Sentinel words distinguish the two tables and unchecked indices.
            put(machine, DURATIONS - 8, b"\x5c\x36" * 16)
            write(machine, DURATIONS, "<3h", -32768, -3, 32767)
            write(machine, RESET_DURATIONS, "<3h", 1234, -2345, 30000)
            write(machine, DIFFICULTY, "<h", level)
            put(machine, STACK - 32, b"\xa5" * 48)
            stack = bytearray(get(machine, STACK - 32, 48))
            if entry == RESET:
                stack[24:30] = get(machine, RESET_DURATIONS, 6)
                expected = struct.unpack_from("<h", stack, 24 + (level - 1) * 2)[0]
            else:
                expected = read(machine, DURATIONS + (level - 1) * 2, "<h")[0]
            before = bytearray(get(machine, ALERT - 8, 52))
            struct.pack_into("<h", before, 8, expected)
            machine.checked_call(entry, 3)
            if (
                get(machine, ALERT - 8, 52) != before
                or get(machine, STACK - 32, 48) != stack
            ):
                raise ValueError(
                    "alert lookup added bounds or changed its local initializer/padding"
                )
        count += 1
    for machine, tables in zip(machines, original_tables):
        put(machine, DURATIONS, tables[0])
        put(machine, RESET_DURATIONS, tables[1])
    return count


def radar_value(limit, distance):
    limit, distance = signed(limit), signed(distance)
    if distance == 0x7FFFFFFF:
        return -32768
    if distance == 0:
        return -1
    if distance < signed(-limit):
        return -2
    if distance < 0:
        return 0
    if distance >= limit:
        return -32768
    numerator = signed((limit - distance) * 100)
    value = abs(numerator) // abs(limit) * (-1 if (numerator < 0) != (limit < 0) else 1)
    return value if value else -32768


def check_radar(machines):
    cases = []
    for limit in (
        -2147483648,
        -24000,
        -1,
        0,
        1,
        2,
        99,
        100,
        101,
        24000,
        0x7FFFFFFF,
        0x100000001,
    ):
        distances = {
            -2147483648,
            -24001,
            -24000,
            -1,
            0,
            1,
            239,
            23760,
            23761,
            23999,
            24000,
            0x7FFFFFFF,
        }
        distances.update(
            signed(value)
            for value in (-limit - 1, -limit, -limit + 1, limit - 1, limit, limit + 1)
        )
        cases.extend((limit, distance) for distance in sorted(distances))
    for limit, distance in cases:
        for machine in machines:
            initialize(machine)
            before = snapshot(machine)
            if (
                machine.checked_call(RADAR, limit, distance)
                != radar_value(limit, distance)
                or snapshot(machine) != before
            ):
                raise ValueError(
                    f"radar sentinel, signed boundary or wrapped percentage differs: {limit, distance}"
                )
    return len(cases)


def victory(machines, row, expected=None):
    states = []
    for index, machine in enumerate(machines):
        initialize(machine)
        write(machine, A, "<I", row["flags"])
        write(machine, A + 5, "<B", row["state"])
        write(machine, A + 8, "<h", row["health"])
        write(
            machine, B + 4, "<4B", row["remaining"], 73, row["behavior"], row["phase"]
        )
        write(machine, SEED, "<I", row["seed"])
        actor_before = get(machine, A - 8, 376)
        brain = bytearray(get(machine, B - 8, 108))
        seed, random, actions = row["seed"], [], []
        if row["health"] > 0:
            if row["behavior"] != 100:
                seed, value = next_random(seed)
                brain[12:16] = bytes((value % 50 + 10, 0, 100, 0))
                random = [row["seed"]]
            elif row["phase"] == 0:
                brain[12] = (brain[12] - 1) & 255
                if brain[12] == 0:
                    brain[15] = 1
            elif row["phase"] == 1:
                if row["flags"] & 3 > 1:
                    actions.append(0x70D)
                brain[15] = 2
            elif row["phase"] == 2 and row["state"] != 7 and row["flags"] & 0x40:
                actions.append(0x701)
                brain[15] = 3
        before_globals = get(machine, ALERT - 8, 52)
        result = machine.checked_call(VICTORY if index == 0 else DRAFT)
        if (
            result != 0
            or get(machine, A - 8, 376) != actor_before
            or get(machine, B - 8, 108) != brain
            or read(machine, SEED, "<I")[0] != seed
            or machine.random != random
            or machine.actions != actions
            or get(machine, ALERT - 8, 52) != before_globals
        ):
            raise ValueError(f"victory state, countdown or action order differs: {row}")
        phase = (
            read(machine, B + 7, "<B")[0]
            if read(machine, B + 6, "<B")[0] == 100
            else -1
        )
        actual = dict(
            phase=phase,
            remaining=read(machine, B + 4, "<B")[0] if phase == 0 else 0,
            seed=seed,
            random=len(machine.random),
            actions=machine.actions[:],
        )
        if expected is not None and actual != expected:
            raise ValueError(f"saved JP victory record differs: {actual} != {expected}")
        states.append(snapshot(machine))
    if states[0] != states[1]:
        raise ValueError("original/separately linked victory state differs")


def check_victory(machines):
    count = 0
    for health, behavior, phase, remaining, flags, state in itertools.product(
        (-32768, -1, 0, 1, 32767),
        (0, 99, 100),
        (0, 1, 2, 3, 255),
        (0, 1, 2, 255),
        (0, 1, 2, 0x43),
        (0, 7),
    ):
        victory(
            machines,
            dict(
                health=health,
                behavior=behavior,
                phase=phase,
                remaining=remaining,
                flags=flags,
                state=state,
                seed=3 if count & 1 else 0,
            ),
        )
        count += 1
    return count


def replay_status(machines, directory):
    counts = Counter()
    with (directory / "jp-status-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            mode = row["mode"]
            if mode in ("advance", "visibility"):
                continue
            if mode == "victory":
                row["behavior"] = 0 if row["phase"] < 0 else 100
                row["phase"] = max(0, row["phase"])
                victory(machines, row, row["expected"])
            else:
                states = []
                for machine in machines:
                    initialize(machine)
                    write(machine, DIFFICULTY, "<h", row["difficulty"])
                    write(machine, ALERT, "<h", row["alert"])
                    if mode == "radar":
                        actual = dict(
                            value=machine.checked_call(RADAR, 24000, row["distance"])
                        )
                    else:
                        machine.checked_call(
                            RESET if mode == "reset" else RAISE, row["cause"]
                        )
                        actual = dict(alert=read(machine, ALERT, "<h")[0])
                    if actual != row["expected"]:
                        raise ValueError(
                            f"saved JP status record differs: {mode}; {actual} != {row['expected']}"
                        )
                    states.append(snapshot(machine))
                if states[0] != states[1]:
                    raise ValueError("original/rebuilt status state differs")
            counts[mode] += 1
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before status checks")
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/actor_victory.c", DRAFT, ["CurrentActorThinking"]
    )
    machines = [IdleMachine(original), IdleMachine(rebuilt)]
    put(machines[1], DRAFT, code)
    print(
        f"Alert: {check_alerts(machines)} cause, table, signed shift and unchecked-index cases pass original/rebuilt instructions",
        flush=True,
    )
    print(
        f"Radar: {check_radar(machines)} sentinel, boundary and overflow cases pass original/rebuilt instructions",
        flush=True,
    )
    print(
        f"Victory draft: {check_victory(machines)} state, timer and action cases pass original/separately linked instructions",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP status oracle: {replay_status(machines, args.private)} complete-function records pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
