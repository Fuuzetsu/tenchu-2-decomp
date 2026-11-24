#!/usr/bin/env python3
"""Check hurt playback against retail and the existing JP instruction records.

Movement, RNG, recovery and motion selection run directly in private replay.
Presentation, floor alignment, equipment and death retain the saved oracle's
supplied boundaries. Owned cases also supply selected recovery/change replies.
These checks do not establish ordinary-play or death-controller coverage.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_actions import (
    CHANGE,
    COMMIT_ROOT,
    CURRENT,
    PLAYER,
    TANGENTS,
    WORLD_POINT,
    load_actor_motions,
)
from check_actor_idle import next_random
from check_actor_input import assert_record
from check_actor_ledge import ACTOR, CLIPS, MODEL, POSITION, ROTATION, initialize
from check_actor_recovery import ACTION, CURRENT_MAP, INPUT, RECOVER, SPEED
from check_actor_setup import read, write
from check_actor_thinking import DIFFICULTY, SEED, ThinkingMachine
from check_geometry import MOVE_SPEED, ROOT, short, signed
from check_graphics import get, put

CONTROL, SOURCE = 0x8002BA28, 0x801A0000
VELOCITY, VOICE, RUMBLE = 0x8001F564, 0x8001EC68, 0x8001FCBC
POINT, BLOOD, RIPPLE, PARTICLES = 0x801D2000, 0x80042104, 0x8004518C, 0x8003DB48
HIDE, WEAPON, ALIGN, DEATH = 0x80053560, 0x8001F768, 0x8002D354, 0x8002C394
ALERT, SPLASH, DUST = 0x80031574, 0x8002D63C, 0x8003DDEC
FIELDS = {
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "health": (ACTOR + 8, "<h"),
    "flags": (ACTOR, "<I"),
    "position": (POSITION, "<3i"),
    "velocity": (ACTOR + 0x34, "<3h"),
    "rotation": (ROTATION, "<3h"),
    "root_rotation": (MODEL + 0xAC, "<3h"),
    "root_position": (MODEL + 0x74, "<3i"),
    "mask": (ACTOR + 0x80, "<I"),
    "motion": (ACTOR + 0x78, "<h"),
    "frame": (ACTOR + 0x7A, "<h"),
    "loops": (ACTOR + 0x7C, "<h"),
    "state": (ACTOR + 5, "<B"),
    "seed": (SEED, "<I"),
}
CHANGES = FIELDS | {
    "surface": (CURRENT + 8, "<i"),
    "material": (ACTOR + 0x114, "<H"),
    "ground": (ACTOR + 0x110, "<i"),
    "difficulty": (DIFFICULTY, "<h"),
    "map": (CURRENT_MAP, "<h"),
    "point": (POINT, "<3i"),
}


class HurtMachine(ThinkingMachine):
    def __init__(self, image, entry=CONTROL):
        super().__init__(image)
        self.entry, self.row, self.calls, self.events = entry, {}, [], []
        for address in (
            CHANGE,
            RECOVER,
            VELOCITY,
            MOVE_SPEED,
            COMMIT_ROOT,
            TANGENTS,
            WORLD_POINT,
            VOICE,
            RUMBLE,
            BLOOD,
            RIPPLE,
            PARTICLES,
            HIDE,
            WEAPON,
            ALIGN,
            DEATH,
            ALERT,
            SPLASH,
            DUST,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def mutate(self, event):
        index = sum(item[0] == event for item in self.events) - 1
        for key in (event, f"{event}_{index}"):
            for name, value in self.row.get("mutations", {}).get(key, {}).items():
                address, fmt = CHANGES[name]
                write(
                    self, address, fmt, *(value if isinstance(value, list) else [value])
                )

    def on_random(self, cpu, address, size, data):
        super().on_random(cpu, address, size, data)
        self.events.append(["random", self.random[-1]])
        self.mutate("random")

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        result = None
        if address in (CHANGE, RECOVER, VELOCITY, MOVE_SPEED):
            if address == CHANGE:
                event = ["change", short(args[0]), short(args[1])]
                result = self.row.get("change_reply")
            elif address == RECOVER:
                event = ["recover"]
                result = self.row.get("recover_reply")
            elif address == VELOCITY:
                event = ["velocity", short(args[0])]
            else:
                event = ["move", args[0], *(short(v) for v in args[1:])]
            self.events.append(event)
            self.mutate(event[0])
            if result is None:
                return
        elif address == WORLD_POINT:
            part = (args[0] - MODEL - 0x5C) // 0x58
            if part not in (0, 2) or args[:2] != [MODEL + 0x5C + part * 0x58, 0]:
                raise ValueError("hurt queried an unexpected joint")
            event = ["point", part]
            result = POINT
        elif address == COMMIT_ROOT:
            event = ["root"]
        elif address == TANGENTS:
            event = ["tangents", args[0]]
        elif address == VOICE:
            if args[0] != ACTOR:
                raise ValueError("hurt voice used an unexpected actor")
            event = ["voice", args[1]]
        elif address == RUMBLE:
            if args[0] != ACTOR:
                raise ValueError("hurt rumble used an unexpected actor")
            event = ["rumble", *args[1:3]]
        elif address == BLOOD:
            if args[0] != POINT:
                raise ValueError("hurt blood lost its joint-query result")
            event = ["blood", list(read(self, args[0], "<3i")), short(args[1])]
        elif address == RIPPLE:
            event = ["ripple", list(read(self, args[0], "<3i")), args[1]]
        elif address == PARTICLES:
            if args[:2] != [POSITION, ACTOR + 0x34]:
                raise ValueError("hurt particles used unexpected position/velocity")
            event = ["bubbles", args[2]]
        elif address == DUST:
            if args[0] != POSITION:
                raise ValueError("hurt dust used an unexpected position")
            event = ["dust", args[1]]
        elif address == SPLASH:
            event = ["splash", args[0]]
        elif address == WEAPON:
            event = ["weapon", args[0]]
        else:
            event = [
                {HIDE: "hide", ALIGN: "align", DEATH: "dead", ALERT: "alert"}[address]
            ]
            if address == DEATH:
                self.events.append(
                    [
                        "death_state",
                        *read(self, ACTOR + 5, "<B"),
                        *read(self, ACTOR + 0x7C, "<h"),
                    ]
                )
        if address not in (CHANGE, RECOVER, VELOCITY, MOVE_SPEED):
            self.events.append(event)
            if address != TANGENTS:
                self.calls.append(event)
            self.mutate(event[0])
        if result is not None:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def prepare(machine, row, registry):
    initialize(machine)
    machine.row = row
    for sequence in (
        machine.calls,
        machine.events,
        machine.random,
        machine.sqrt_inputs,
    ):
        sequence.clear()
    write(
        machine,
        ACTOR,
        "<I2B2x2h",
        row["flags"],
        row["kind"],
        10,
        row["health"],
        row["max_health"],
    )
    write(machine, ACTOR + 14, "<H", row["height"] & 65535)
    write(machine, ACTOR + 20, "<h", row["turn"])
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, ACTOR + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    write(machine, ACTOR + 0x80, "<2I", 0x12345, CLIPS + row["clip"] * 128)
    write(machine, ACTOR + 0x8C, "<I", registry)
    write(machine, ACTOR + 0x110, "<iH", row["ground"], row["material"])
    write(machine, POSITION, "<3i", *row["position"])
    write(machine, ROTATION, "<3h", *row["rotation"])
    write(machine, MODEL + 0xAC, "<3h", 10, 111, 20)
    write(machine, MODEL + 0x74, "<3i", 111, 222, 333)
    write(machine, POINT, "<4i", *row["point"], -7654321)
    write(machine, CURRENT + 8, "<i", row["surface"])
    write(
        machine,
        INPUT,
        "<H2h",
        row["input"],
        row.get("request", row["action"]),
        row.get("mode", 0),
    )
    write(machine, PLAYER, "<I", ACTOR if row["player"] else 0)
    write(machine, CURRENT_MAP, "<h", row["map"])
    write(machine, DIFFICULTY, "<h", row["difficulty"])
    write(machine, SEED, "<I", row["seed"])
    if "duration" in row:
        put(machine, CLIPS + row["clip"] * 128, bytes(128))
        write(
            machine,
            CLIPS + row["clip"] * 128,
            "<6h",
            row["clip"],
            row["duration"],
            20,
            10,
            *row.get("speeds", [0, 0]),
        )


def run(machines, row, registry=0):
    results = []
    for machine in machines:
        prepare(machine, row, registry)
        machine.checked_call(machine.entry)
        actual = {}
        for name, (address, fmt) in FIELDS.items():
            value = read(machine, address, fmt)
            actual[name] = value[0] if len(value) == 1 else list(value)
        actual.update(
            clip=read(machine, read(machine, ACTOR + 0x84, "<I")[0], "<h")[0],
            calls=machine.calls[:],
            random=len(machine.random),
        )
        results.append(
            (
                actual,
                (
                    get(machine, ACTOR - 8, 0x4010),
                    get(machine, CURRENT, 48),
                    get(machine, POINT, 16),
                    machine.events[:],
                    machine.random[:],
                    machine.sqrt_inputs[:],
                    read(machine, CURRENT_MAP, "<h"),
                    read(machine, DIFFICULTY, "<h"),
                ),
            )
        )
    if any(result != results[0] for result in results[1:]):
        raise ValueError(
            f"retail/rebuilt/independent hurt state or calls differ: {row}"
        )
    return results[0][0]


def case(**changes):
    return (
        dict(
            kind=0,
            clip=70,
            action=0xA00,
            frame=2,
            loops=0,
            flags=0,
            position=[1000, -2000, 3000],
            rotation=[10, 0, 20],
            velocity=[1, -5, -1],
            health=100,
            max_health=100,
            height=1600,
            turn=41,
            ground=2000,
            material=0,
            point=[123, 456, 789],
            input=0,
            player=False,
            seed=1,
            difficulty=1,
            map=0,
            surface=-1000,
            duration=31,
            change_reply=0,
            recover_reply=0,
        )
        | changes
    )


def owned(machines, row, **expected):
    actual = run(machines, row)
    assert_record({k: actual[k] for k in expected}, expected, f"owned hurt {row}")
    return actual


def check_recoil(machines):
    count = 0
    values = (-32768, -5, -4, -3, -1, 0, 1, 3, 4, 5, 32767)
    for action, x, z in itertools.product(range(0xA00, 0xA04), values, values):

        def damp(value):
            return value + (-4 if value > 0 else 4) if value else 0

        owned(
            machines,
            case(action=action, velocity=[x, -5, z]),
            velocity=[damp(x), -5, damp(z)],
            calls=[],
            random=0,
        )
        count += 1
    for turn, held, yaw in itertools.product(
        (-32768, -41, -1, 0, 1, 41, 32767), (0x20, 0x80, 0xA0), (-32768, 0, 32767)
    ):
        amount = abs(turn) // 2 * (-1 if turn < 0 else 1)
        owned(
            machines,
            case(turn=turn, input=held, rotation=[10, yaw, 20]),
            rotation=[10, short(yaw + (amount if held & 0x20 else -amount)), 20],
            velocity=[0, -5, 0],
        )
        count += 1
    for action in (-32768, -1, 0, 0x9FF, 0xA05, 0xA12, 0xA14, 0xA20, 0xA26, 32767):
        for loops in (-32768, -1, 0, 1, 32767):
            owned(
                machines,
                case(action=action, loops=loops),
                velocity=[1, -5, -1],
                calls=[],
                random=0,
            )
            assert machines[0].events == ([["recover"]] if loops > 0 else [])
            count += 1
    return count


def check_sleep(machines):
    count = 0
    for frame, loops in itertools.product(
        (-1, 0, 1, 2), (-32768, -201, -200, -199, -1, 0, 1, 32767)
    ):
        after = (
            loops if frame == 1 or loops == 0 else -1 if loops > 0 else short(loops - 1)
        )
        awake = frame != 1 and loops < 0 and after < -200
        owned(
            machines,
            case(action=0xA13, frame=frame, loops=loops, flags=0xA00),
            loops=after,
            action=0xA14 if awake else 0xA13,
            mode=int(awake),
            flags=0x200 if awake else 0xA00,
            velocity=[0, -5, 0] if frame != 1 and loops > 0 else [1, -5, -1],
            calls=[["voice", 13]] if frame == 1 else [],
            random=0,
        )
        count += 1
    for action, seed in itertools.product((0xA10, 0xA11, 0xA15), (0, 1, 3, 0xFFFFFFFF)):
        first_seed, first = next_random(seed)
        calls = [
            ["hide"],
            ["voice", 13 if action == 0xA10 or action == 0xA15 and first & 1 else 14],
        ]
        if action == 0xA11:
            calls += [["point", 2], ["blood", [123, 456, 789], -32768]]
        owned(
            machines,
            case(
                action=action,
                frame=1,
                player=True,
                flags=0xA00,
                rotation=[0, -32768, 0],
                seed=seed,
            ),
            flags=0x800 if action == 0xA10 else 0xA00,
            calls=calls,
            random=int(action == 0xA15),
            seed=first_seed if action == 0xA15 else seed,
        )
        count += 1
    return count


def check_downed(machines):
    count = 0
    for kind, flags, health, maximum in itertools.product(
        (0, 0xDF, 0xE0, 0xEF, 0xF0, 0xFF),
        (0, 0x800),
        (-32768, -1, 1, 100, 32767),
        (-32768, -1, 100, 32767),
    ):
        difference = maximum - health
        delay = (
            0
            if kind >= 0xE0
            else -60
            if flags
            else -(abs(difference) // 2 * (-1 if difference < 0 else 1))
        )
        for loops in {short(delay), short(delay + 1), -32768, 32767}:
            after = short(loops - 1)
            awake = after < short(delay)
            owned(
                machines,
                case(
                    action=0xA25,
                    kind=kind,
                    flags=flags,
                    health=health,
                    max_health=maximum,
                    loops=loops,
                ),
                loops=after,
                flags=0 if awake else flags,
                action=0xA26 if awake else 0xA25,
                mode=int(awake),
                state=10,
                calls=[],
                random=0,
            )
            count += 1
    for frame, player, loops in itertools.product(
        (-1, 0, 1, 2), (False, True), (-32768, 0, 1)
    ):
        calls = [["hide"]] if frame == 1 and player else []
        if frame >= 0:
            calls += ([["hide"]] if player else []) + [
                ["weapon", 3],
                ["align"],
                ["dead"],
            ]
        owned(
            machines,
            case(action=0xA25, frame=frame, player=player, health=0, loops=loops),
            state=11 if frame >= 0 else 10,
            loops=1 if frame >= 0 else loops,
            calls=calls,
            random=0,
        )
        if frame >= 0:
            assert ["death_state", 11, 1] in machines[0].events
        count += 1
    return count


def check_knockback(machines):
    count = 0
    for action, request, flags, height, ground, loops in itertools.product(
        (0xA21, 0xA22),
        (0xA21, 0xA22, 0x702),
        (0, 0x10000),
        (-32768, 1600, 32767),
        (1599, 1600, 1601, 20000, 20001),
        (-1, 0, 1),
    ):
        landing = bool(flags) or ground < height
        request_before_land = 0x702 if loops > 0 and ground > 20000 else request
        requested = (
            (0xA23 if request_before_land == 0xA21 else 0xA24)
            if landing
            else request_before_land
        )
        owned(
            machines,
            case(
                action=action,
                request=request,
                flags=flags,
                height=height,
                ground=ground,
                loops=loops,
                map=12,
            ),
            action=requested,
            mode=int(landing),
            loops=-1 if loops > 0 and ground <= 20000 else loops,
            velocity=[1, -130 if loops == 0 else -5, -1],
            random=0,
            calls=[],
        )
        changes = [event for event in machines[0].events if event[0] == "change"]
        assert changes == ([["change", requested, 1]] if landing else [])
        count += 1
    for duration, frame in itertools.product(
        (-32768, -3, -1, 0, 1, 3, 32767), (-32768, -1, 0, 2, 32767)
    ):
        owned(
            machines,
            case(action=0xA21, duration=duration, frame=frame, map=12),
            velocity=[1, short((frame - (duration >> 1)) * 10), -1],
        )
        count += 1
    for request in (0xA21, 0xA22, 0x702, -1):
        owned(
            machines,
            case(action=0xA22, frame=1, request=request, map=12),
            velocity=[0, -140, 100 if request == 0xA21 else -100],
        )
        count += 1
    return count


def check_water_and_landing(machines):
    count = 0
    for action, frame, loops, seed in itertools.product(
        (0xA04, 0xA16, 0xA21),
        (-32768, -15, -5, -3, 0, 2, 3, 5, 15, 32767),
        (-1, 0, 1),
        (0, 1, 3, 0xFFFFFFFF),
    ):
        calls, draws, next_seed = [], 0, seed
        divisor = 3 if action == 0xA16 else 5
        if frame % divisor == 0:
            next_seed, value = next_random(next_seed)
            draws += 1
            if action == 0xA04 and value & 1:
                calls = [["voice", 27], ["bubbles", 2]]
            if action == 0xA21 and value % 5 == 0:
                next_seed, angle = next_random(next_seed)
                draws += 1
                calls = [["point", 0], ["blood", [123, 456, 789], angle]]
            if action == 0xA16 and value & 1:
                next_seed, x = next_random(next_seed)
                next_seed, z = next_random(next_seed)
                next_seed, splash = next_random(next_seed)
                draws += 3
                calls = [
                    [
                        "ripple",
                        [
                            signed(2147483647 + x % 1000 - 500),
                            -1000,
                            signed(-2147483648 + z % 1000 - 500),
                        ],
                        512,
                    ]
                ]
                if splash & 1:
                    calls.append(["splash", 4])
        owned(
            machines,
            case(
                action=action,
                frame=frame,
                loops=loops,
                seed=seed,
                position=[2147483647, 17, -2147483648],
            ),
            calls=calls,
            random=draws,
            seed=next_seed,
            action=(0x530 if action == 0xA04 else 0x510)
            if loops > 0 and action != 0xA21
            else action,
        )
        count += 1
    for action, frame, loops, health, difficulty, material in itertools.product(
        (0xA23, 0xA24),
        (0, 1, 2),
        (-1, 0, 1),
        (0, -1, 100),
        (0, 1, 2),
        (0, 0x201, 0x300, 0xF00),
    ):
        calls = []
        if frame == 1:
            if health:
                calls.append(["rumble", 2, 1])
            if difficulty == 1:
                calls.append(["alert"])
            if material & 0xF00 == 0x200:
                calls += [["ripple", [1000, -2000, 3000], 2048], ["voice", 28]]
            elif material & 0xF00 == 0:
                calls += [["dust", 0], ["voice", 24]]
        next_action = 0xA25 if frame != 1 and loops > 0 else action
        owned(
            machines,
            case(
                action=action,
                frame=frame,
                loops=loops,
                health=health,
                difficulty=difficulty,
                material=material,
            ),
            action=next_action,
            mode=int(next_action == 0xA25),
            calls=calls,
        )
        count += 1
    return count


def check_callbacks(machines):
    cases = [
        (
            case(
                action=0xA00,
                frame=1,
                player=True,
                mutations={"hide": {"motion": 0xA10, "flags": 0x600}},
            ),
            dict(flags=0x400, calls=[["hide"], ["voice", 13]], velocity=[1, -5, -1]),
        ),
        (
            case(
                action=0xA10,
                frame=1,
                mutations={"voice": {"flags": 0xFFFFFFFF, "loops": 1}},
            ),
            dict(flags=0xFFFFFDFF, calls=[["voice", 13]]),
        ),
        (
            case(
                action=0xA11, frame=1, mutations={"point": {"rotation": [1, -12345, 2]}}
            ),
            dict(
                calls=[["voice", 14], ["point", 2], ["blood", [123, 456, 789], -12345]]
            ),
        ),
        (
            case(
                action=0xA23,
                frame=1,
                difficulty=2,
                mutations={"rumble": {"difficulty": 1}, "alert": {"material": 0x200}},
            ),
            dict(
                calls=[
                    ["rumble", 2, 1],
                    ["alert"],
                    ["ripple", [1000, -2000, 3000], 2048],
                    ["voice", 28],
                ]
            ),
        ),
        (
            case(
                action=0xA25,
                health=0,
                mutations={"align": {"state": 99, "loops": -32768}},
            ),
            dict(state=11, loops=1, calls=[["weapon", 3], ["align"], ["dead"]]),
        ),
        (
            case(
                action=0xA21, flags=0x10000, seed=0, mutations={"change": {"frame": 5}}
            ),
            dict(calls=[["point", 0], ["blood", [123, 456, 789], 21468]], random=2),
        ),
        (
            case(action=0xA21, frame=5, seed=0, mutations={"point": {"seed": 1}}),
            dict(calls=[["point", 0], ["blood", [123, 456, 789], 16838]], random=2),
        ),
    ]
    for row, expected in cases:
        owned(machines, row, **expected)
    return len(cases)


def replay(machines, directory):
    registries = load_actor_motions(machines, directory, CLIPS)
    counts = Counter()
    with (directory / "jp-hurt-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            actual = run(machines, row, registries[row["kind"]])
            expected = row["expected"]
            assert_record(
                {k: actual[k] for k in expected},
                expected,
                f"JP hurt {row['kind']}:{counts[row['kind']]}",
            )
            counts[row["kind"]] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before hurt checks")
    code = compile_fixture(
        ROOT / "src/game.exe/actor_hurt.c",
        SOURCE,
        ["CurrentAction", "CurrentActionSpeed", "CurrentInput"],
        SOURCE + 0x8000,
    )
    machines = [
        HurtMachine(original),
        HurtMachine(rebuilt),
        HurtMachine(original, SOURCE),
    ]
    put(machines[2], SOURCE, code)
    for name, check in (
        ("recoil", check_recoil),
        ("sleep", check_sleep),
        ("downed", check_downed),
        ("knockback", check_knockback),
        ("water/landing", check_water_and_landing),
        ("callbacks", check_callbacks),
    ):
        print(
            f"Hurt {name}: {check(machines)} owned cases pass retail/rebuilt/independent C",
            flush=True,
        )
    if args.private:
        counts = replay(machines, args.private)
        print(
            f"Existing JP hurt oracle: {sum(counts.values())} records across {len(counts)} kinds pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
