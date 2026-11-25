#!/usr/bin/env python3
"""Verify patrol transitions and replay the existing persistent JP patrol oracle.

Runs real RNG, direction and SDK square root with the shared bounded GTE hook.
Action changes are supplied as in patrol-oracle.py; this is not ordinary play.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn

from check_actor_actions import PLAYER
from check_actor_idle import (
    A,
    B,
    MINIMUM,
    P,
    R,
    IdleMachine,
    initialize,
    next_random,
    snapshot,
)
from check_actor_setup import read, write
from check_actor_thinking import SEED
from check_geometry import ROOT, SQRT, short
from check_graphics import get, put

PATROL, PROGRAM = 0x800322AC, 0x80033850
POINTS, OTHER, OTHER_POSITION = 0x801E1000, 0x801D0000, 0x801D1000
ROUTE = ((3000, 0, 1, 20), (-7000, -2000, 2, 0), (500, 4000, 4, 30), (0, 0, 0, -1))


def owned(machines, expected, **changes):
    row = (
        dict(
            present=True,
            action=0,
            health=100,
            turn=32,
            flags=0,
            held=0xFFFF,
            ticks=0,
            wait=0,
            index=0,
            direction=0,
            pause=0,
            seed=3,
            target=(0, 0),
            floor=0,
            material=0,
            forced=0,
            separate=False,
        )
        | changes
    )
    seed, _ = next_random(row["seed"])
    wanted = (
        dict(
            held=0,
            index=row["index"],
            wait=short(row["wait"] - 1),
            ticks=row["ticks"],
            forced=row["forced"],
            seed=seed,
            random=[row["seed"]],
            actions=[],
            sqrt=[0],
        )
        | expected
    )
    states = []
    for machine in machines:
        initialize(machine)
        write(machine, A + 0x14, "<h", row["turn"])
        write(machine, A, "<I", row["flags"])
        write(machine, A + 0xF0, "<H", row["held"])
        put(machine, OTHER - 8, get(machine, A - 8, 376))
        actor, position = (OTHER, OTHER_POSITION) if row["separate"] else (A, P)
        write(machine, actor + 0x2C, "<I", position)
        write(machine, actor + 0x78, "<h", row["action"])
        write(machine, actor + 8, "<h", row["health"])
        write(machine, position, "<4i", 0, 777, 0, -88)
        write(
            machine,
            actor + 0xD8,
            "<2hI",
            row["index"],
            row["wait"],
            POINTS - row["index"] * 12 if row["present"] else 0,
        )
        put(
            machine,
            POINTS - 8,
            b"\x69" * 8
            + struct.pack(
                "<2iBBh", *row["target"], row["direction"], 0xA5, row["pause"]
            )
            + b"\x96" * 8,
        )
        write(machine, B + 4, "<B", row["ticks"])
        write(machine, B + 0x1C, "<i", row["floor"])
        write(machine, B + 0x10, "<H", row["material"])
        write(machine, B + 0x2C, "<I", row["forced"])
        write(machine, SEED, "<I", row["seed"])
        buffers = [
            bytearray(get(machine, address, size))
            for address, size in ((A - 8, 376), (OTHER - 8, 376), (B - 8, 108))
        ]
        before_points = get(machine, POINTS - 8, 28)
        route = buffers[int(row["separate"])]
        struct.pack_into("<2h", route, 8 + 0xD8, wanted["index"], wanted["wait"])
        buffers[2][12] = wanted["ticks"]
        struct.pack_into("<I", buffers[2], 8 + 0x2C, wanted["forced"])
        result = machine.checked_call(PATROL, actor)
        actual = dict(
            held=result,
            index=read(machine, actor + 0xD8, "<h")[0],
            wait=read(machine, actor + 0xDA, "<h")[0],
            ticks=read(machine, B + 4, "<B")[0],
            forced=read(machine, B + 0x2C, "<I")[0],
            seed=read(machine, SEED, "<I")[0],
            random=machine.random[:],
            actions=machine.actions[:],
            sqrt=machine.sqrt_inputs[:],
        )
        if actual != wanted:
            raise ValueError(f"patrol edge differs: {row}; {actual} != {wanted}")
        after = [
            get(machine, address, size)
            for address, size in ((A - 8, 376), (OTHER - 8, 376), (B - 8, 108))
        ]
        if buffers != after or get(machine, POINTS - 8, 28) != before_points:
            raise ValueError("patrol changed retained actor/thinking/route bytes")
        states.append(
            (
                snapshot(machine),
                after,
                get(machine, OTHER_POSITION, 16),
                machine.sqrt_inputs[:],
            )
        )
    if any(state != states[0] for state in states[1:]):
        raise ValueError("original/rebuilt patrol context or saved state differs")


def check_edges(machines):
    count = 0
    for present, action, health, ticks, wait in itertools.product(
        (False, True), (0, 0x707), (0, 1), (0, 255), (-32768, 0, 1, 32767)
    ):
        if present and action != 0x707 and not health:
            continue
        taunt = present and action != 0x707
        owned(
            machines,
            dict(
                wait=wait,
                seed=12345 if taunt else 0,
                random=[0] if taunt else [],
                actions=[0x707] if taunt else [],
                sqrt=[],
            ),
            present=present,
            action=action,
            health=health,
            ticks=ticks,
            wait=wait,
            seed=0,
        )
        count += 1
    for ticks, held, wait, separate in itertools.product(
        (1, 255), (0, 0x8000, 0xFFFF), (-32768, 0, 1, 32767), (False, True)
    ):
        owned(
            machines,
            dict(held=short(held), ticks=ticks - 1, wait=wait),
            ticks=ticks,
            held=held,
            wait=wait,
            separate=separate,
        )
        count += 1
    for wait in (1, 2, 32767):
        owned(machines, {}, wait=wait)
        count += 1
    for direction, pause, turn, wait, index in itertools.product(
        (0, 1, 2, 4, 255),
        (0, -1, -32768, 1, 32767),
        (-32768, -32, -1, 1, 4, 32, 32767),
        (-32768, 0),
        (-32768, 0, 32767),
    ):
        length = 2048 if direction == 4 else 1024
        turning = bool(pause and direction in (1, 2, 4))
        ticks = (
            (length // abs(turn) * (-1 if turn < 0 else 1) + 1) & 255 if turning else 0
        )
        owned(
            machines,
            dict(
                index=0 if pause == -1 else short(index + 1),
                wait=0 if pause == -1 else pause if pause else short(wait - 1),
                ticks=ticks,
                held=0x80 if turning and direction == 1 else 0x20 if turning else 0,
            ),
            direction=direction,
            pause=pause,
            turn=turn,
            wait=wait,
            index=index,
        )
        count += 1
    for z in (-32768, -32767, -32766, -3001, -501, -500, 500, 501, 32766, 32767):
        distance = machines[0].call(SQRT, z * z) if abs(z) < 32767 else 32767
        arrived = distance <= 500
        owned(
            machines,
            dict(
                index=int(arrived),
                held=0 if arrived else 0x10 if z < 0 else 0x20,
                sqrt=[z * z] if abs(z) < 32767 else [],
            ),
            target=(0, z),
        )
        count += 1
    for flags, turn in itertools.product(
        (0x8000, 0x40000, 0x48000, 0x408000), (-32, 32)
    ):
        blocked = not flags & 0x400000
        seed1, _ = next_random(3)
        seed2, random = next_random(seed1)
        forced = ((600 // abs(turn) * (-1 if turn < 0 else 1)) & 0xFFFFFFFF) | (
            0x200000 if random & 1 else 0x800000
        )
        owned(
            machines,
            dict(
                held=0 if blocked else 0x20,
                forced=forced if blocked else 0,
                seed=seed2 if blocked else seed1,
                random=[3, seed1] if blocked else [3],
                sqrt=[1000000],
            ),
            target=(0, 1000),
            flags=flags,
            turn=turn,
        )
        count += 1
    for flags, floor, material in itertools.product(
        (0, 0x2000), (MINIMUM, 4000, 4001), (0, 0x100)
    ):
        blocked = not flags and floor != MINIMUM and (floor > 4000 or material)
        seed1, _ = next_random(3)
        seed2, random = next_random(seed1)
        held = (0x20 if random & 1 else 0x80) if blocked else 0x10
        owned(
            machines,
            dict(
                held=held,
                forced=(held << 16 | 1100 // 32) if blocked else 0,
                seed=seed2 if blocked else seed1,
                random=[3, seed1] if blocked else [3],
                sqrt=[16000000],
            ),
            target=(0, -4000),
            flags=flags,
            floor=floor,
            material=material,
        )
        count += 1
    return count


def check_wrapper(machines):
    count = 0
    for forced, flags, health, seed in itertools.product(
        (0, 0x200001), (0, 0x40), (-1, 0, 1), (0, 3)
    ):
        states = []
        for machine in machines:
            initialize(machine, A + 0x94)
            write(machine, PLAYER, "<I", OTHER)
            write(machine, OTHER + 0x2C, "<I", OTHER_POSITION)
            write(machine, OTHER_POSITION, "<3i", 10030, 0, 20040)
            write(machine, A, "<I", flags)
            write(machine, A + 8, "<h", health)
            write(machine, A + 0xD8, "<2hI", 0, 0, POINTS)
            write(machine, POINTS, "<2i2h", 10000, 20000, 0, 0)
            write(machine, A + 0xC0, "<I", forced)
            write(machine, SEED, "<I", seed)
            calls = []
            if not forced and flags & 0x40 and health > 0:
                calls.append(0x701)
            taunt = not forced and seed == 0 and health > 0
            if taunt:
                calls.append(0x707)
            expected_sqrt = [2500] + ([] if forced or taunt else [0])
            before = bytearray(get(machine, A - 8, 376))
            if not forced and not taunt:
                struct.pack_into("<2h", before, 8 + 0xD8, 1, -1)
            if (
                machine.checked_call(PROGRAM) != 0
                or machine.actions != calls
                or machine.sqrt_inputs != expected_sqrt
                or machine.random != ([] if forced else [seed])
                or get(machine, A - 8, 376) != before
            ):
                raise ValueError(
                    "patrol wrapper distance, forced gate or action order differs"
                )
            states.append(snapshot(machine))
        if any(state != states[0] for state in states[1:]):
            raise ValueError("original/rebuilt patrol wrapper state differs")
        count += 1
    return count


def check_traps(machines):
    cases = [(1, 0x8003269C), (2, 0x80032710), (4, 0x80032710)]
    for direction, address in cases:
        for machine in machines:
            initialize(machine)
            machine.trap = None
            handle = machine.cpu.hook_add(
                unicorn.UC_HOOK_CODE, machine.on_trap, begin=address, end=address
            )
            write(machine, A + 0x14, "<h", 0)
            write(machine, A + 0xD8, "<2hI", 0, 0, POINTS)
            write(machine, POINTS, "<2i2h", 10000, 20000, direction, 1)
            write(machine, SEED, "<I", 3)
            try:
                machine.checked_call(PATROL, A)
            except unicorn.UcError as error:
                if (
                    error.errno != unicorn.UC_ERR_EXCEPTION
                    or machine.trap != address
                    or machine.random != [3]
                ):
                    raise
            else:
                raise ValueError(
                    "patrol waypoint turn suppressed the retail zero-speed trap"
                )
            finally:
                machine.cpu.hook_del(handle)
    return len(cases)


def replay_patrol(machines, directory):
    count, current_run = 0, None
    with (directory / "jp-patrol-oracle.tsv").open() as records:
        for line in records:
            (
                run,
                tick,
                seed,
                x,
                z,
                yaw,
                turn,
                action,
                health,
                held,
                flags,
                floor,
                material,
                result,
                requested,
                forced,
                index,
                wait,
                ticks,
                next_seed,
                calls,
            ) = map(int, line.split())
            states = []
            for machine in machines:
                if run != current_run:
                    initialize(machine, A + 0x94)
                    put(machine, A + 0x94, bytes(0x48))
                    write(machine, A + 0xDC, "<I", POINTS)
                    put(
                        machine,
                        POINTS,
                        b"".join(struct.pack("<2i2h", *point) for point in ROUTE),
                    )
                    write(machine, SEED, "<I", seed)
                write(machine, P, "<3i", x, 0, z)
                write(machine, R + 2, "<h", yaw)
                write(machine, A, "<I", flags)
                write(machine, A + 8, "<h", health)
                write(machine, A + 0x14, "<h", turn)
                write(machine, A + 0x78, "<h", action)
                write(machine, A + 0xF0, "<H", held)
                write(machine, A + 0xB0, "<i", floor)
                write(machine, A + 0xA4, "<H", material)
                write(machine, A + 0xC0, "<I", 0)
                machine.actions.clear()
                output = machine.checked_call(PATROL, A)
                actual = (
                    output & 65535,
                    machine.actions[-1] if machine.actions else -1,
                    read(machine, A + 0xC0, "<I")[0],
                    *read(machine, A + 0xD8, "<2h"),
                    read(machine, A + 0x98, "<B")[0],
                    read(machine, SEED, "<I")[0],
                    len(machine.random),
                )
                if actual != (
                    result,
                    requested,
                    forced,
                    index,
                    wait,
                    ticks,
                    next_seed,
                    calls,
                ):
                    raise ValueError(
                        f"saved JP patrol record differs: {run, tick}; {actual}"
                    )
                states.append(
                    (
                        snapshot(machine),
                        get(machine, POINTS, 48),
                        machine.sqrt_inputs[:],
                    )
                )
            if states[0] != states[1]:
                raise ValueError(
                    f"original/rebuilt persistent patrol state differs: {run, tick}"
                )
            current_run = run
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
        raise ValueError("run the exact GAME.EXE build before patrol checks")
    machines = [IdleMachine(original), IdleMachine(rebuilt)]
    print(
        f"Patrol: {check_edges(machines)} route, pause, turn and terrain edge cases pass original/rebuilt instructions",
        flush=True,
    )
    print(
        f"Patrol wrapper: {check_wrapper(machines)} distance and action-order cases pass original/rebuilt instructions",
        flush=True,
    )
    print(
        f"Patrol traps: {check_traps(machines)} zero-speed cases preserve retail exceptions",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP patrol oracle: {replay_patrol(machines, args.private)} persistent records pass original/rebuilt instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
