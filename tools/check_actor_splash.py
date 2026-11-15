#!/usr/bin/env python3
"""Check actor water-effect dispatch at its actual instruction boundaries.

RNG and recursive dispatch execute directly. Voices, posed points, alert setup
and effect constructors are supplied. Cases exercise argument truncation, cached
vectors, callback reloads and RNG ordering; they do not establish ordinary play.
"""

import hashlib
import itertools
import json

import unicorn
from unicorn import mips_const as mips

from check_actor_actions import CURRENT, PLAYER, WORLD_POINT
from check_actor_idle import next_random
from check_actor_input import assert_record
from check_actor_ledge import ACTOR, MODEL, POSITION, initialize
from check_actor_setup import read, write
from check_actor_thinking import SEED, ThinkingMachine
from check_geometry import ROOT, short, signed
from check_graphics import get, put

CONTROL, VOICE, ALERT = 0x8002D63C, 0x8001EC68, 0x800315BC
SPLASH, RIPPLE, PARTICLES = 0x8004518C, 0x80044F98, 0x8003DB48
POINT, OTHER = 0x801E0000, 0x801D0000
STACK_PAD = 0x5A5A5A5A
CHANGES = {
    "actor": (CURRENT, "<I"),
    "player": (PLAYER, "<I"),
    "motion": (ACTOR + 0x78, "<h"),
    "position": (POSITION, "<3i"),
    "floor": (ACTOR + 0x10C, "<i"),
    "surface": (CURRENT + 8, "<i"),
    "water": (CURRENT + 28, "<i"),
    "seed": (SEED, "<I"),
    "point": (POINT, "<4i"),
}


class SplashMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.row, self.events = {}, []
        for address in (CONTROL, VOICE, ALERT, SPLASH, RIPPLE, PARTICLES, WORLD_POINT):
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
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address == CONTROL:
            self.events.append(["dispatch", short(args[0])])
            return
        if address == VOICE:
            event = ["voice", args[0], signed(args[1])]
        elif address == ALERT:
            event = ["alert", short(args[0])]
        elif address in (SPLASH, RIPPLE):
            event = [
                "splash" if address == SPLASH else "ripple",
                list(read(self, args[0], "<4i")),
                signed(args[1]),
            ]
        elif address == PARTICLES:
            if args[1:] != [0, 2]:
                raise ValueError("breathing changed its null-velocity/mode-2 arguments")
            event = ["particles", list(read(self, args[0], "<4i")), args[1], args[2]]
        else:
            if args[:2] != [MODEL + 0x10C, 0]:
                raise ValueError("breathing queried the wrong model joint")
            event = ["point", 2]
            cpu.reg_write(mips.UC_MIPS_REG_V0, POINT)
        self.events.append(event)
        self.mutate(event[0])
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def case(**changes):
    return (
        dict(
            mode=0,
            water=0,
            position=[123, 456, 789],
            floor=-1234,
            surface=999,
            point=[1, 2, 3, -7654321],
            player=True,
            motion=0x512,
            seed=1,
        )
        | changes
    )


def check(machines, row, events, seed=None):
    states = []
    for machine in machines:
        initialize(machine)
        machine.row = row
        machine.events.clear()
        machine.random.clear()
        put(machine, 0x801FEF00, b"\x5a" * 256)
        put(machine, OTHER - 8, b"\x69" * 8 + bytes(0x200) + b"\x96" * 8)
        write(machine, OTHER + 0x60, "<I", MODEL)
        write(machine, OTHER + 0x10C, "<i", 777)
        write(machine, POSITION, "<3i", *row["position"])
        write(machine, ACTOR + 0x10C, "<i", row["floor"])
        write(machine, ACTOR + 0x78, "<h", row["motion"])
        write(machine, CURRENT + 8, "<i", row["surface"])
        write(machine, CURRENT + 28, "<i", row["water"])
        write(machine, PLAYER, "<I", ACTOR if row["player"] else OTHER)
        write(machine, POINT, "<4i", *row["point"])
        write(machine, SEED, "<I", row["seed"])
        machine.checked_call(CONTROL, row["mode"])
        actual = dict(events=machine.events[:], seed=read(machine, SEED, "<I")[0])
        expected = dict(events=events, seed=row["seed"] if seed is None else seed)
        assert_record(actual, expected, f"actor splash {row}")
        states.append(
            (
                get(machine, ACTOR - 8, 0x4010),
                get(machine, OTHER - 8, 0x210),
                get(machine, CURRENT, 48),
                get(machine, PLAYER, 4),
                get(machine, POINT, 16),
                get(machine, 0x801FEF00, 256),
                machine.events[:],
                machine.random[:],
            )
        )
    if states[0] != states[1]:
        raise ValueError(f"retail/rebuilt splash buffers or calls differ: {row}")


def check_modes(machines):
    count = 0
    for water, mode in itertools.product((-2147483648, -1, 0, 3, 2147483647), range(6)):
        row = case(mode=mode, water=water)
        position = [123, -1234 if water == -1 else 999, 789, STACK_PAD]
        seed, value = next_random(1)
        effects = {
            0: [["voice", ACTOR, 28], ["splash", position, 1024], ["alert", 1]],
            1: [["voice", ACTOR, 28], ["splash", position, 2048], ["alert", 1]],
            2: [
                ["voice", ACTOR, 26],
                ["random", 1],
                ["ripple", position, value % 20 + 40],
            ],
            3: [["random", 1], ["ripple", position, value % 20 + 40]],
            4: [["splash", position, 0], ["random", 1], ["voice", ACTOR, 25]],
            5: [["point", 2], ["particles", row["point"], 0, 2], ["voice", ACTOR, 27]],
        }[mode]
        check(
            machines,
            row,
            [["dispatch", mode], *effects],
            seed if mode in (2, 3, 4) else 1,
        )
        count += 1
    for player, motion, mode in itertools.product(
        (False, True), (-32768, 0x512, 0x513, 0x514), (0, 1)
    ):
        check(
            machines,
            case(player=player, motion=motion, mode=mode),
            [
                ["dispatch", mode],
                ["voice", ACTOR, 28],
                ["splash", [123, 999, 789, STACK_PAD], 1024 if mode == 0 else 2048],
            ]
            + ([["alert", 1]] if player and motion != 0x513 else []),
        )
        count += 1
    for raw in (
        -2147483647,
        -65536,
        -32768,
        -1,
        6,
        32767,
        65535,
        65536,
        65537,
        65541,
        0x12340005,
    ):
        mode = short(raw)
        if mode in (0, 1):
            effects = [
                ["voice", ACTOR, 28],
                ["splash", [123, 999, 789, STACK_PAD], 1024 if mode == 0 else 2048],
                ["alert", 1],
            ]
        elif mode == 5:
            effects = [
                ["point", 2],
                ["particles", [1, 2, 3, -7654321], 0, 2],
                ["voice", ACTOR, 27],
            ]
        else:
            effects = []
        check(machines, case(mode=raw), [["dispatch", mode], *effects])
        count += 1
    for mode, seed in itertools.product((2, 3, 4), (*range(20), 0xFFFFFFFF)):
        following, value = next_random(seed)
        position = [123, 999, 789, STACK_PAD]
        events = [["dispatch", mode]]
        if mode == 2:
            events.append(["voice", ACTOR, 26])
        if mode == 4:
            events.append(["splash", position, 0])
        events.append(["random", seed])
        if mode in (2, 3):
            events.append(["ripple", position, value % 20 + 40])
        else:
            if value % 10 == 0:
                events += [["dispatch", 3], ["random", following]]
                following, value = next_random(following)
                events.append(["ripple", position, value % 20 + 40])
            events.append(["voice", ACTOR, 25])
        check(machines, case(mode=mode, seed=seed), events, following)
        count += 1
    return count


def check_callbacks(machines):
    first_seed, first = next_random(0)
    second_seed, second = next_random(first_seed)
    cases = [
        (
            case(
                mutations={
                    "voice": {"position": [-1, -2, -3], "surface": -99},
                    "splash": {"motion": 0x513},
                }
            ),
            [
                ["dispatch", 0],
                ["voice", ACTOR, 28],
                ["splash", [123, 999, 789, STACK_PAD], 1024],
            ],
            1,
        ),
        (
            case(
                motion=0x513,
                player=False,
                mutations={"splash": {"player": ACTOR, "motion": 0x512}},
            ),
            [
                ["dispatch", 0],
                ["voice", ACTOR, 28],
                ["splash", [123, 999, 789, STACK_PAD], 1024],
                ["alert", 1],
            ],
            1,
        ),
        (
            case(mutations={"splash": {"actor": OTHER, "player": OTHER}}),
            [
                ["dispatch", 0],
                ["voice", ACTOR, 28],
                ["splash", [123, 999, 789, STACK_PAD], 1024],
                ["alert", 1],
            ],
            1,
        ),
        (
            case(mode=2, mutations={"voice": {"seed": 0, "position": [-1, -2, -3]}}),
            [
                ["dispatch", 2],
                ["voice", ACTOR, 26],
                ["random", 0],
                ["ripple", [123, 999, 789, STACK_PAD], first % 20 + 40],
            ],
            first_seed,
        ),
        (
            case(
                mode=4,
                mutations={
                    "splash": {
                        "seed": 0,
                        "actor": OTHER,
                        "water": -1,
                        "position": [-1, -2, -3],
                    }
                },
            ),
            [
                ["dispatch", 4],
                ["splash", [123, 999, 789, STACK_PAD], 0],
                ["random", 0],
                ["dispatch", 3],
                ["random", first_seed],
                ["ripple", [-1, 777, -3, STACK_PAD], second % 20 + 40],
                ["voice", OTHER, 25],
            ],
            second_seed,
        ),
        (
            case(
                mode=5,
                mutations={
                    "point": {"point": [-2147483648, 2147483647, -1, 12345]},
                    "particles": {"actor": OTHER, "point": [0, 0, 0, 0]},
                },
            ),
            [
                ["dispatch", 5],
                ["point", 2],
                ["particles", [-2147483648, 2147483647, -1, 12345], 0, 2],
                ["voice", OTHER, 27],
            ],
            1,
        ),
    ]
    for row, events, seed in cases:
        check(machines, row, events, seed)
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before splash checks")
    machines = [SplashMachine(original), SplashMachine(rebuilt)]
    for name, check in (("dispatch", check_modes), ("callbacks", check_callbacks)):
        print(
            f"Actor splash {name}: {check(machines)} owned cases pass retail/rebuilt instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
