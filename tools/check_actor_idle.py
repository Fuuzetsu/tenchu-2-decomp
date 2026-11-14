#!/usr/bin/env python3
"""Check idle AI and reuse the existing JP sentry, idle and sleep recordings.

RNG, steering and item selection execute directly. Sentry/idle recordings supply
action changes; sleep replay executes motion selection with the prior oracle's
tangent/contact boundaries. These instruction checks do not establish play.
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

from check_actor_actions import (
    CHANGE,
    CONTACTS,
    CURRENT,
    MOTION_GLOBAL,
    POSITION_GLOBAL,
    ROTATION_GLOBAL,
    VELOCITY_GLOBAL,
    load_actor_motions,
)
from check_actor_setup import read, write
from check_actor_thinking import DIFFICULTY, SEED, ThinkingMachine
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_motion import SELECT, TANGENTS

STEER, ITEM, LOOK, WANDER, SLEEP, WATCH = (
    0x80031E74,
    0x80032A88,
    0x80032B54,
    0x80032CFC,
    0x80033168,
    0x80033FD8,
)
BRAIN_GLOBAL, ALERT, VISIBILITY = 0x8008EB08, 0x8008E82C, 0x8008E83C
FACING, FLAGS, SCRIPT, NOTICE = 0x8008E830, 0x8008E834, 0x8008E974, 0x800C3D58
A, P, R, M, B = 0x801C0000, 0x801C1000, 0x801C1020, 0x801C2000, 0x801E0000
MINIMUM = -0x80000000


class IdleMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.action_mode = "ignore"
        self.actions = []
        self.boundaries = []
        self.trap = None
        for address in (CHANGE, TANGENTS, CONTACTS):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )
        for address in (0x80032BEC, 0x80031FAC, 0x80032018, 0x80032ED0, 0x80033010):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.on_trap, begin=address, end=address
            )

    def on_trap(self, cpu, address, size, data):
        self.trap = address

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address == CHANGE:
            if short(args[1]) != 1:
                raise ValueError("idle AI requested the wrong action speed mode")
            self.actions.append(short(args[0]))
            if self.action_mode == "real":
                return
            if self.action_mode == "apply":
                manager = read(self, MOTION_GLOBAL, "<I")[0]
                write(self, manager, "<h", short(args[0]))
        elif address == CONTACTS:
            self.boundaries.append((address, args[0], short(args[1])))
        else:
            self.boundaries.append((address, *args))
        cpu.reg_write(mips.UC_MIPS_REG_V0, 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine, brain=B):
    put(machine, A - 8, b"\x69" * 8 + b"\x53" * 360 + b"\x96" * 8)
    if brain == B:
        put(machine, B - 8, b"\x69" * 8 + b"\x37" * 92 + b"\x96" * 8)
    for address, pointer in (
        (CURRENT, A),
        (POSITION_GLOBAL, P),
        (MOTION_GLOBAL, A + 0x78),
        (ROTATION_GLOBAL, R),
        (VELOCITY_GLOBAL, A + 0x34),
        (BRAIN_GLOBAL, brain),
        (A + 0x2C, P),
        (A + 0x30, R),
        (A + 0x60, M),
    ):
        write(machine, address, "<I", pointer)
    write(machine, A, "<I", 0)
    write(machine, A + 8, "<h", 100)
    write(machine, A + 0x14, "<h", 32)
    write(machine, A + 0x78, "<3h", 0, 10, 0)
    write(machine, A + 0xF0, "<H", 0)
    write(machine, A + 0x34, "<4h", 10, 20, 30, -123)
    write(machine, A + 0x3C, "<4i", 10000, 0, 20000, -99)
    write(machine, A + 0x4C, "<4i", 1, 2, 3, -77)
    write(machine, P, "<4i", 10000, 0, 20000, -88)
    write(machine, R, "<4h", 10, 0, 20, -55)
    write(machine, brain + 2, "<h4B2h", 0, 0, 0, 0, 0, 0, 2)
    write(machine, brain + 0x18, "<7i", 1000, 0, 0, 0, 0, 0, 0)
    write(machine, brain + 0x10, "<H", 0)
    write(machine, ALERT, "<2h3ih", 0, 2, 0, 0, 0x7FFFFFFF, 1)
    write(machine, SCRIPT, "<i", 0)
    write(machine, NOTICE, "<4i", 0, 0, 0, 0)
    write(machine, SEED, "<I", 0)
    machine.random.clear()
    machine.actions.clear()
    machine.boundaries.clear()
    machine.action_mode = "ignore"
    machine.trap = None


def snapshot(machine, model=False):
    brain = read(machine, BRAIN_GLOBAL, "<I")[0]
    regions = [(A - 8, 376), (brain - 8, 108), (P, 40), (ALERT, 18)]
    regions += [(CURRENT, BRAIN_GLOBAL + 4 - CURRENT), (SCRIPT, 4), (NOTICE, 16)]
    if model:
        regions.append((M, 0x2800))
    return (
        [get(machine, start, size) for start, size in regions],
        read(machine, SEED, "<I"),
        machine.random[:],
        machine.actions[:],
        machine.boundaries[:],
    )


def equal_states(machines, label, model=False):
    if snapshot(machines[0], model) != snapshot(machines[1], model):
        raise ValueError(f"original/rebuilt idle state differs: {label}")


def next_random(seed):
    seed = (seed * 1103515245 + 12345) & 0xFFFFFFFF
    return seed, seed >> 16 & 32767


def check_look(machines):
    count = 0
    for turn, seed in itertools.product(
        (-32768, -1024, -32, -1, 1, 4, 8, 12, 32, 48, 1024, 2048, 32767),
        (0, 3, 0xFFFFFFFF),
    ):
        seed1, first = next_random(seed)
        seed2, second = next_random(seed1)
        for machine in machines:
            initialize(machine)
            expected = bytearray(get(machine, B - 8, 108))
            expected[12] = (1024 // abs(turn) * (-1 if turn < 0 else 1) + 1) & 255
            expected[13] = second % 21 + 180
            expected[15] = 1
            write(machine, A + 0x14, "<h", turn)
            before_actor = get(machine, A - 8, 376)
            write(machine, SEED, "<I", seed)
            result = machine.checked_call(LOOK)
            if (
                result != (0x20 if first & 1 else 0x80)
                or get(machine, B - 8, 108) != expected
                or get(machine, A - 8, 376) != before_actor
                or read(machine, SEED, "<I")[0] != seed2
                or machine.random != [seed, seed1]
                or machine.actions
            ):
                raise ValueError(
                    f"sentry turn width, sign or RNG differs: {turn, seed}"
                )
        count += 1
    for motion, remaining, pause, phase, health in itertools.product(
        (0, 0x707), (0, 1, 255), (0, 1, 92, 93), (1, 255), (0, 1)
    ):
        for machine in machines:
            initialize(machine)
            write(machine, A + 0x78, "<h", motion)
            write(machine, A + 8, "<h", health)
            write(machine, A + 0xF0, "<H", 0xFFFF)
            write(machine, B + 4, "<4B", remaining, pause, 77, phase)
            before = get(machine, A - 8, 376)
            expected = bytearray(get(machine, B - 8, 108))
            held, actions, random = 0, [], []
            if motion != 0x707:
                if remaining:
                    expected[12] -= 1
                    held = -1
                else:
                    expected[13] = (pause - 1) & 255
                    if pause == 1:
                        expected[15] = 0
                    if pause == 93 and health:
                        random, actions = [0], [0x707]
            if (
                machine.checked_call(LOOK) != held
                or get(machine, A - 8, 376) != before
                or get(machine, B - 8, 108) != expected
                or machine.actions != actions
                or machine.random != random
            ):
                raise ValueError("sentry action freeze, timer wrap or taunt differs")
        count += 1
    return count


def check_steering(machines):
    count = 0
    for turn, angle, flags, floor, left, right, forced in itertools.product(
        (-32, 0, 32),
        (-32768, -97, -96, -65, -64, 0, 64, 65, 95, 96, 32767),
        (0, 3, 0x8000, 0x40000, 0x48003),
        (MINIMUM, -100),
        (MINIMUM, 0),
        (MINIMUM, 0),
        (0, 0x12340001),
    ):
        input = 0x20 if angle > turn * 2 else 0x80 if angle < -turn * 2 else 0
        if abs(angle) < turn * 3:
            input |= 0x10
        next_forced = forced
        blocked = not flags & 3 and flags & 0x48000 and floor == MINIMUM and not forced
        can_turn = (input & 0x20 and right != MINIMUM) or (
            input & 0x80 and left != MINIMUM
        )
        if blocked and can_turn and not turn:
            continue  # The explicit trap checks cover division by zero.
        if blocked:
            if can_turn:
                next_forced = (
                    600 // abs(turn) * (-1 if turn < 0 else 1) + 1
                ) & 0xFFFFFFFF
                next_forced |= 0x200000 if input & 0x20 else 0x800000
            else:
                input = 0
        for machine in machines:
            initialize(machine)
            write(machine, A + 0x14, "<h", turn)
            write(machine, B + 2, "<h", angle)
            write(machine, B + 0x1C, "<4iI", floor, -77, left, right, forced)
            write(machine, FLAGS, "<I", flags)
            before_actor = get(machine, A - 8, 376)
            expected = bytearray(get(machine, B - 8, 108))
            struct.pack_into("<I", expected, 8 + 0x2C, next_forced)
            if (
                machine.checked_call(STEER, 0, 0) != input
                or get(machine, B - 8, 108) != expected
                or get(machine, A - 8, 376) != before_actor
                or machine.random
                or machine.actions
            ):
                raise ValueError(
                    "steering threshold, blocked flank or packed turn differs"
                )
        count += 1
    return count


def check_watch(machines):
    cases = [dict()]
    for field, values in {
        "phase": (1, 255),
        "distance": (MINIMUM, 15999, 16000, 0x7FFFFFFF),
        "facing": (MINIMUM, 299, 300, 0x7FFFFFFF),
        "loops": (-32768, -1, 0, 1, 7, 8, 9, 16),
        "difficulty": (-32768, -1, 0, 1, 2, 3, 32767),
        "seed": (0, 1, 2, 3, 4, 0xFFFFFFFF),
        "stock": (0, 1, 255),
        "script": (-1, 1, 2, 3),
    }.items():
        cases += [{field: value} for value in values]
    cases += [dict(script=2, phase=1), dict(script=2, phase=0)]
    for changes in cases:
        row = (
            dict(
                phase=0,
                distance=1000,
                facing=0,
                loops=1,
                difficulty=1,
                seed=0,
                stock=5,
                script=0,
            )
            | changes
        )
        for machine in machines:
            initialize(machine)
            write(machine, SCRIPT, "<i", row["script"])
            write(machine, B + 2, "<h", 100)
            write(machine, B + 4, "<4B", 0, 1, 77, row["phase"])
            write(machine, B + 0x18, "<i", row["distance"])
            write(machine, FACING, "<i", row["facing"])
            write(machine, A + 0x7C, "<h", row["loops"])
            write(machine, DIFFICULTY, "<h", row["difficulty"])
            write(machine, A + 0x154, "<B", row["stock"])
            write(machine, A + 0x158, "<B", row["stock"])
            write(machine, SEED, "<I", row["seed"])
            expected_actor = bytearray(get(machine, A - 8, 376))
            expected_brain = bytearray(get(machine, B - 8, 108))
            seed, random, phase, held = row["seed"], [], row["phase"], 0x20
            if row["script"] >= 2:
                held = 0
                if phase:
                    phase = 0
                    expected_brain[13] = expected_brain[15] = 0
                else:
                    random.append(seed)
                    seed, first = next_random(seed)
                    held = 0x20 if first & 1 else 0x80
                    random.append(seed)
                    seed, second = next_random(seed)
                    expected_brain[12:14] = bytes((33, second % 21 + 180))
                    expected_brain[15] = phase = 1
            if (
                not phase
                and row["distance"] < 16000
                and row["facing"] < 300
                and (row["loops"] == 1 or row["loops"] & 8)
                and row["difficulty"] == 1
            ):
                random.append(seed)
                seed, first = next_random(seed)
                item = 4 if first & 1 else 8
                if row["stock"]:
                    random.append(seed)
                    seed, second = next_random(seed)
                    if not second % 2:
                        expected_actor[8 + 0x1A] = item
                        expected_brain[15] = 1
                        held = 0x1000
            if (
                machine.checked_call(WATCH) != held
                or get(machine, A - 8, 376) != expected_actor
                or get(machine, B - 8, 108) != expected_brain
                or machine.random != random
                or read(machine, SEED, "<I")[0] != seed
                or machine.actions
            ):
                raise ValueError(
                    f"watch gates, script fallback or item RNG differs: {row}"
                )
        equal_states(machines, row)
    notices = ((0, -1000, 0), (0, 1000, 0x20), (1000, 0, 0x80), (-1000, 0, 0x20))
    for x, z, held in notices:
        for machine in machines:
            initialize(machine)
            write(machine, NOTICE, "<4i", 10000 + x, MINIMUM, 20000 + z, -1)
            before = snapshot(machine)
            if machine.checked_call(WATCH) != held or snapshot(machine) != before:
                raise ValueError(
                    "watch notice bearing, Y independence or retained state differs"
                )
    for item in (-1, 0, 4, 8, 255, 256, 0x12345678):
        for machine in machines:
            initialize(machine)
            expected = bytearray(get(machine, A - 8, 376))
            expected[8 + 0x1A] = item & 255
            if (
                machine.checked_call(ITEM, item) != 0x1000
                or get(machine, A - 8, 376) != expected
            ):
                raise ValueError(
                    "item input byte conversion or retained actor fields differ"
                )
    return len(cases) + len(notices) + 7


def check_sleep(machines):
    count = 0
    for x, flags, alert, wait, loops, changed in itertools.product(
        (4999, 5000, -5000, MINIMUM),
        (0, 0x100),
        (0, 1),
        (450, 451, 32767),
        (0, 1),
        (False, True),
    ):
        for machine in machines:
            initialize(machine)
            machine.action_mode = "apply" if changed else "ignore"
            write(machine, P, "<i", signed(10000 + x))
            write(machine, A, "<I", flags)
            write(machine, A + 0x7C, "<h", loops)
            write(machine, B + 4, "<4B", 1, 200, 0, 1)
            write(machine, B + 8, "<h", wait)
            write(machine, ALERT, "<h", alert)
            expected_actor = bytearray(get(machine, A - 8, 376))
            expected_brain = bytearray(get(machine, B - 8, 108))
            near = x in (4999, MINIMUM)
            actions = []
            if near and not flags:
                if loops and not alert:
                    actions = [0x70C]
            elif flags:
                struct.pack_into("<h", expected_brain, 16, 0)
            elif wait > 450 and not alert:
                actions = [0x70C]
                struct.pack_into("<h", expected_brain, 16, 0)
            else:
                struct.pack_into("<h", expected_brain, 16, short(wait + 1))
            sleeping = bool(actions and changed)
            if sleeping:
                struct.pack_into("<h", expected_actor, 8 + 0x78, 0x70C)
                struct.pack_into("<h", expected_brain, 18, -1)
            else:
                expected_brain[12] = 0
            if (
                machine.checked_call(SLEEP) != 0
                or get(machine, A - 8, 376) != expected_actor
                or get(machine, B - 8, 108) != expected_brain
                or read(machine, VISIBILITY, "<h")[0] != (-1 if sleeping else 1)
                or machine.actions != actions
                or machine.random
            ):
                raise ValueError(
                    f"sleep home edge, wait wrap or failed action differs: {x, flags, alert, wait, loops, changed}"
                )
        count += 1
    for alert, flags in itertools.product((0, -1, 1), (0, 0x100, 0x40000)):
        for machine in machines:
            initialize(machine)
            write(machine, A + 0x78, "<h", 0x70C)
            write(machine, A, "<I", flags)
            write(machine, ALERT, "<h", alert)
            expected = bytearray(get(machine, A - 8, 376))
            wake = bool(alert or flags & 0x40000)
            if wake:
                expected[8 + 0x4C : 8 + 0x5C] = get(machine, P, 16)
            if (
                machine.checked_call(SLEEP) != (0x2000 if wake else 0)
                or get(machine, A - 8, 376) != expected
                or read(machine, VISIBILITY, "<h")[0] != (1 if wake else -1)
                or machine.random
                or machine.actions
            ):
                raise ValueError("sleep alert/wake gate or full VECTOR copy differs")
        equal_states(machines, (alert, flags))
        count += 1
    return count


def check_traps(machines):
    cases = [(LOOK, 0, 0), (STEER, 0, 100), (STEER, 0, -100), (WANDER, 1, 0)]
    for entry, phase, angle in cases:
        traps = []
        for machine in machines:
            initialize(machine)
            write(machine, A + 0x14, "<h", 0)
            write(machine, A, "<I", 0x8000)
            write(machine, FLAGS, "<I", 0x8000)
            write(machine, B + 2, "<h", angle)
            write(machine, B + 7, "<B", phase)
            write(machine, B + 0x1C, "<i", MINIMUM)
            try:
                machine.checked_call(entry)
            except unicorn.UcError as error:
                pc = machine.trap
                if (
                    error.errno != unicorn.UC_ERR_EXCEPTION
                    or pc is None
                    or get(machine, pc, 4) != struct.pack("<I", 0x7000D)
                ):
                    raise
                traps.append((pc, machine.random[:]))
            else:
                raise ValueError(
                    "zero-speed AI unexpectedly suppressed the retail trap"
                )
        if traps[0] != traps[1]:
            raise ValueError("zero-speed AI trap position or preceding RNG differs")
    return len(cases)


def replay_sentry(machines, directory):
    count, current_run = 0, None
    with (directory / "jp-sentry-oracle.tsv").open() as records:
        for line in records:
            (
                run,
                tick,
                seed,
                turn,
                health,
                motion,
                held,
                result,
                action,
                next_seed,
                calls,
            ) = map(int, line.split())
            for machine in machines:
                if run != current_run:
                    initialize(machine)
                    put(machine, B, bytes(92))
                    write(machine, SEED, "<I", seed)
                write(machine, A + 8, "<h", health)
                write(machine, A + 0x14, "<h", turn)
                write(machine, A + 0x78, "<h", motion)
                write(machine, A + 0xF0, "<H", held)
                machine.actions.clear()
                before = get(machine, A - 8, 376)
                if (
                    machine.checked_call(LOOK) != short(result)
                    or machine.actions != ([] if action < 0 else [action])
                    or read(machine, SEED, "<I")[0] != next_seed
                    or len(machine.random) != calls
                    or get(machine, A - 8, 376) != before
                ):
                    raise ValueError(f"saved JP sentry record differs: {run, tick}")
            equal_states(machines, (run, tick))
            count += 1
            current_run = run
    return count


def replay_idle(machines, directory):
    counts = Counter()
    with (directory / "jp-idle-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["mode"] == "forced":
                continue  # The forced-input dispatcher fragment is not recovered here.
            for machine in machines:
                initialize(machine, A + 0x94)
                put(machine, A + 0x94, bytes(92))
                write(machine, A, "<I", row["flags"])
                write(machine, FLAGS, "<I", row["flags"])
                write(machine, A + 8, "<h", row["health"])
                write(machine, A + 0x14, "<h", row["turn"])
                write(machine, A + 0x78, "<3h", row["action"], 0, row["loops"])
                write(machine, A + 0x3C, "<3i", *row["home"])
                write(machine, A + 0x4C, "<3i", *row["destination"])
                write(machine, P, "<3i", *row["position"])
                write(machine, R + 2, "<h", row["yaw"])
                write(machine, A + 0x96, "<h", row["angle"])
                write(
                    machine,
                    A + 0x98,
                    "<4B",
                    row["remaining"],
                    row["turning"],
                    0,
                    row["phase"],
                )
                write(machine, A + 0xA4, "<H", row["material"])
                write(machine, A + 0xB0, "<i", row["height"])
                write(
                    machine,
                    A + 0xB8,
                    "<2iI",
                    0 if row["left"] else MINIMUM,
                    0 if row["right"] else MINIMUM,
                    row["forced"],
                )
                write(machine, SEED, "<I", row["seed"])
                args = (
                    row["destination"][0] - row["position"][0],
                    row["destination"][2] - row["position"][2],
                )
                result = machine.checked_call(
                    WANDER if row["mode"] == "wander" else STEER, *args
                )
                actual = (
                    result & 65535,
                    machine.actions[-1] if machine.actions else -1,
                    read(machine, A + 0xC0, "<I")[0],
                    read(machine, A + 0x9B, "<B")[0],
                    read(machine, A + 0x98, "<B")[0],
                    read(machine, A + 0x99, "<B")[0],
                    list(read(machine, A + 0x4C, "<3i")),
                    read(machine, SEED, "<I")[0],
                    len(machine.random),
                )
                expected = tuple(
                    row[key]
                    for key in (
                        "held",
                        "requested",
                        "next_forced",
                        "next_phase",
                        "next_remaining",
                        "next_turning",
                        "next_destination",
                        "next_seed",
                        "calls",
                    )
                )
                if actual != expected:
                    raise ValueError(
                        f"saved JP idle record {sum(counts.values())} differs: {actual} != {expected}"
                    )
            equal_states(machines, (row["mode"], sum(counts.values())))
            counts[row["mode"]] += 1
    return dict(counts)


def replay_sleep(machines, directory):
    registries = load_actor_motions(machines, directory, 0x80160000)
    count = 0
    with (directory / "jp-sleep-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            for machine in machines:
                initialize(machine, A + 0x94)
                put(machine, M, bytes(0x2800))
                write(machine, M, "<I", M + 0x1000)
                write(machine, M + 0x1006, "<h", 20)
                write(
                    machine,
                    A + 0x78,
                    "<4h5I",
                    -2,
                    0,
                    0,
                    0,
                    0xFFFFFFFF,
                    0,
                    M,
                    registries[row["kind"]],
                    M + 0x1800,
                )
                machine.call(SELECT, A + 0x78, 0)
                machine.call(SELECT, A + 0x78, row["action"])
                write(machine, A, "<IBB", row["flags"], row["kind"], row["action"] >> 8)
                write(machine, A + 8, "<h", row["health"])
                write(machine, A + 0x14, "<h", row["turn"])
                write(machine, A + 0x7A, "<2h", row["frame"], row["loops"])
                write(machine, A + 0x3C, "<3i", *row["home"])
                write(machine, P, "<3i", *row["position"])
                write(machine, R + 2, "<h", row["yaw"])
                write(machine, A + 0x98, "<4B", *row["sentry"])
                write(machine, A + 0x9C, "<h", row["wait"])
                write(machine, ALERT, "<h", row["alert"])
                write(machine, A + 0xF0, "<H", row["held"])
                write(machine, SEED, "<I", row["seed"])
                machine.action_mode = "real"
                machine.boundaries.clear()
                result = machine.checked_call(SLEEP)
                actual = dict(
                    held=result & 65535,
                    action=read(machine, A + 0x78, "<h")[0],
                    clip=read(machine, read(machine, A + 0x84, "<I")[0], "<h")[0],
                    frame=read(machine, A + 0x7A, "<h")[0],
                    loops=read(machine, A + 0x7C, "<h")[0],
                    state=read(machine, A + 5, "<B")[0],
                    velocity=list(read(machine, A + 0x34, "<3h")),
                    wait=read(machine, A + 0x9C, "<h")[0],
                    sentry=list(read(machine, A + 0x98, "<4B")),
                    visibility=read(machine, VISIBILITY, "<h")[0],
                    memory=read(machine, A + 0x9E, "<h")[0],
                    destination=list(read(machine, A + 0x4C, "<3i")),
                    seed=read(machine, SEED, "<I")[0],
                    random=len(machine.random),
                    actions=machine.actions[:],
                )
                if actual != row["expected"]:
                    raise ValueError(
                        f"saved JP sleep record {count} differs: {actual} != {row['expected']}"
                    )
            equal_states(machines, count, model=True)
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
        raise ValueError("run the exact GAME.EXE build before idle checks")
    machines = [IdleMachine(original), IdleMachine(rebuilt)]
    for label, check in (
        ("Look-around", check_look),
        ("Steering", check_steering),
        ("Watch/item", check_watch),
        ("Sleep", check_sleep),
        ("Division traps", check_traps),
    ):
        print(
            f"{label}: {check(machines)} owned cases pass original/rebuilt instructions",
            flush=True,
        )
    if args.private:
        for label, replay in (
            ("sentry", replay_sentry),
            ("idle", replay_idle),
            ("sleep", replay_sleep),
        ):
            print(
                f"Existing JP {label} oracle: {replay(machines, args.private)} records pass original/rebuilt instructions",
                flush=True,
            )


if __name__ == "__main__":
    main()
