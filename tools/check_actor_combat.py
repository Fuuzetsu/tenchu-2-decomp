#!/usr/bin/env python3
"""Check combat tactics/items against retail and the existing JP oracles.

Action requests retain the saved oracle's supplied boundary; RNG, steering,
combo, item selection and mathematical SDK functions execute directly.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from check_actor_alert_programs import (
    ATTACKS,
    TARGET,
    WEAPON,
    AlertMachine,
    base,
    setup,
)
from check_actor_actions import MOTION_GLOBAL
from check_actor_idle import (
    A,
    BRAIN_GLOBAL,
    FACING,
    FLAGS,
    ITEM,
    R,
    VISIBILITY,
    snapshot,
)
from check_actor_setup import read, write
from check_actor_thinking import SEED
from check_geometry import ROOT, short
from check_graphics import get, put

FUNCTIONS = dict(
    fighter=0x80034840,
    approach=0x80034974,
    home=0x800350FC,
    flank=0x800354E8,
    items=0x80035874,
    archer=0x80037E70,
    dog=0x800382E8,
    dog_caller=0x8003694C,
    heavy=0x80037538,
    blade=0x80035C28,
    unarmed=0x8003694C,
)
TABLE, ODDS, PHASE, CALLBACK = 0x80083684, 0x8008E85C, 0x8008E85A, 0x801E8000
SEPARATE_MOTION = 0x801E6000
SEPARATE_ROTATION = 0x801E6100
TRAPS = (0x800358E0, 0x80035978, 0x80035A3C, 0x80035AD4, 0x80035B8C)
BLADE_GUARD_TRAP = 0x800368C4


class CombatMachine(AlertMachine):
    def __init__(self, image):
        super().__init__(image)
        self.table = get(self, TABLE - 32, 96)
        self.odds = get(self, ODDS - 8, 24)
        self.row = {}
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.item, begin=ITEM, end=ITEM)
        for address in (*TRAPS, BLADE_GUARD_TRAP):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.on_trap, begin=address, end=address
            )
        for category in range(-8, 8):
            address = CALLBACK + (category + 8) * 8
            put(self, address, b"\x08\x00\xe0\x03\x00\x00\x00\x00")
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.dispatch, begin=address, end=address
            )

    def item(self, cpu, address, size, data):
        self.events.append(("item", cpu.reg_read(mips.UC_MIPS_REG_A0) & 255))

    def dispatch(self, cpu, address, size, data):
        brain = read(self, BRAIN_GLOBAL, "<I")[0]
        category = (address - CALLBACK) // 8 - 8
        self.events.append(("dispatch", category, read(self, brain + 4, "<B")[0]))
        if "callback_state" in self.row:
            write(self, A + 5, "<B", self.row["callback_state"])
        if "callback_delay" in self.row:
            write(self, brain + 4, "<B", self.row["callback_delay"])
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.row["program"] & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def on_random(self, cpu, address, size, data):
        super().on_random(cpu, address, size, data)
        if len(self.random) == self.row.get("trap_draw"):
            write(self, ODDS + (self.row["difficulty"] - 1) * 2, "<h", 0)


def run(machines, row, private=False):
    states = []
    for machine in machines:
        put(machine, TABLE - 32, machine.table)
        put(machine, ODDS - 8, machine.odds)
        setup(machine, row, private)
        machine.row = row
        brain = read(machine, BRAIN_GLOBAL, "<I")[0]
        put(machine, SEPARATE_MOTION, b"\x73" * 28)
        if row.get("separate_motion"):
            write(machine, MOTION_GLOBAL, "<I", SEPARATE_MOTION)
            write(
                machine,
                SEPARATE_MOTION,
                "<3h",
                0,
                row["other_frame"],
                row["other_loops"],
            )
        write(machine, SEPARATE_ROTATION, "<4h", 13, row.get("other_yaw", 17), 19, -123)
        if row.get("separate_rotation"):
            write(machine, A + 0x30, "<I", SEPARATE_ROTATION)
        if "program" in row:
            category = short(row["weapon"]) >> 12
            write(machine, TABLE + category * 4, "<I", CALLBACK + (category + 8) * 8)
        if "odds" in row:
            write(machine, ODDS + (row["difficulty"] - 1) * 2, "<h", row["odds"])
        if row.get("null_target"):
            write(machine, A + 0x5C, "<I", 0)
        retained = (
            get(machine, TARGET - 8, 408),
            get(machine, WEAPON, 36),
            get(machine, ATTACKS + row["attack"] * 16, 16),
            get(machine, TABLE - 32, 96),
            get(machine, SEPARATE_MOTION, 28),
        )
        actor_before = bytearray(get(machine, A - 8, 376))
        args = (row["choices"],) if row["mode"] == "items" else ()
        try:
            result = machine.checked_call(FUNCTIONS[row["mode"]], *args)
        except unicorn.UcError as error:
            if (
                error.errno != unicorn.UC_ERR_EXCEPTION
                or not row.get("trap")
                or machine.trap != row["trap"]
            ):
                raise ValueError(f"combat exception: {row}") from error
            result = 0
        else:
            if row.get("trap"):
                raise ValueError("combat suppressed a retail division trap")
        if retained != (
            get(machine, TARGET - 8, 408),
            get(machine, WEAPON, 36),
            get(machine, ATTACKS + row["attack"] * 16, 16),
            get(machine, TABLE - 32, 96),
            get(machine, SEPARATE_MOTION, 28),
        ):
            raise ValueError(
                "combat changed retained target/weapon/attack/dispatch data"
            )
        phase = read(machine, brain + 7, "<B")[0]
        actual = dict(
            held=result & 65535,
            selected=read(machine, A + 0x1A, "<B")[0],
            delay=read(machine, brain + 4, "<B")[0],
            return_delay=read(machine, brain + 5, "<B")[0],
            phase=phase,
            waiting=phase,
            decision=read(machine, brain + 0xE, "<h")[0],
            engaged=bool(phase),
            used=bool(phase),
            roaming=bool(read(machine, brain + 6, "<B")[0]),
            offset=list(read(machine, brain + 0x34, "<3i")),
            angle=read(machine, brain + 2, "<h")[0],
            yaw=read(machine, R + 2, "<h")[0],
            actor_yaw=read(machine, read(machine, A + 0x30, "<I")[0] + 2, "<h")[0],
            facing=read(machine, FACING, "<i")[0],
            forced=read(machine, brain + 0x2C, "<I")[0],
            pad=list(read(machine, A + 0xF0, "<3H")),
            history=list(read(machine, A + 0xFC, "<7H")),
            visibility=read(machine, VISIBILITY, "<h")[0],
            rotation_phase=read(machine, PHASE, "<h")[0],
            seed=read(machine, SEED, "<I")[0],
            random=len(machine.random),
            actions=machine.actions[:],
            items=[event[1] for event in machine.events if event[0] == "item"],
            dispatch=[event[1:] for event in machine.events if event[0] == "dispatch"],
            combos=[event[1:] for event in machine.events if event[0] == "combo"],
            steers=[event[1:] for event in machine.events if event[0] == "steer"],
            voices=[event[1] for event in machine.events if event[0] == "voice"],
        )
        wanted = row["expected"] if private else row.get("wanted", {})
        selected = {key: actual[key] for key in wanted}
        if selected != wanted:
            raise ValueError(f"combat result: {selected} != {wanted}; {row}")
        if row["mode"] == "items":
            actor_before[8 + 0x1A] = actual["selected"]
            if get(machine, A - 8, 376) != actor_before:
                raise ValueError(
                    "item choice changed actor fields other than selection"
                )
        states.append(
            (
                result,
                actual,
                snapshot(machine),
                get(machine, FLAGS, 0x40),
                get(machine, SEPARATE_ROTATION, 8),
                machine.events[:],
                machine.sqrt_inputs[:],
            )
        )
    if states[0] != states[1]:
        raise ValueError(f"original/rebuilt combat state differs: {row}")


def owned(machines, modes):
    cases = []
    for kind, tick, delay, state, program, held in itertools.product(
        (0x30, 0xDF, 0xE0, 0xFF),
        (0, 1),
        (0, 254, 255),
        (0, 9),
        (0, 0x8000, 0x12348021),
        (0, 0x8000),
    ):
        entered = (delay + int(kind >= 0xE0 or tick == 0)) & 255
        finished = 0 if program & 0x8000 else min(entered + int(state != 9), 255)
        cases.append(
            base(
                mode="fighter",
                kind=kind,
                tick=tick,
                delay=delay,
                state=state,
                program=program,
                held=held,
                wanted=dict(
                    delay=finished,
                    held=program & (0x7FFF if held else 0xFFFF),
                    dispatch=[(1, entered)],
                    rotation_phase=0x6DB,
                    random=0,
                ),
            )
        )
    cases.extend(
        base(
            mode="fighter",
            weapon=category << 12,
            rotation_phase=phase,
            program=0,
            separate_brain=True,
            wanted=dict(
                dispatch=[(category, 1)], rotation_phase=(phase + 0x6DB) & 4095
            ),
        )
        for category, phase in itertools.product(
            range(-8, 8), (-32768, -1, 4095, 32767)
        )
    )
    cases += [
        base(
            mode="fighter",
            program=0,
            callback_state=9,
            callback_delay=77,
            wanted=dict(delay=77),
        ),
        base(
            mode="fighter",
            program=0,
            state=9,
            callback_state=0,
            callback_delay=77,
            wanted=dict(delay=78),
        ),
    ]
    for choices, level, flags in itertools.product(
        (0, 1, 2, 3), (1, 2, 3), (0, 0x100, 0x200, 0x80000)
    ):
        cases.append(
            base(
                mode="items",
                choices=choices,
                difficulty=level,
                target_flags=flags,
                odds=1,
            )
        )
    for item, draws, choices, flags in (
        (6, 1, 3, 0),
        (10, 2, 3, 0),
        (4, 3, 3, 0),
        (8, 4, 3, 0),
        (15, 5, 3, 0),
        (15, 1, 0, 0x80000),
    ):
        stock = [0] * 20
        stock[item] = 1
        cases.append(
            base(
                mode="items",
                choices=choices,
                target_flags=flags,
                odds=1,
                stock=stock,
                health=0,
                wanted=dict(selected=item, held=0x1000, random=draws, items=[item]),
            )
        )
    for choices in (0, 1, 2, 3, -1, 0x10003):
        cases.append(
            base(
                mode="items",
                choices=choices,
                odds=1,
                stock=[0] * 20,
                null_target=True,
                wanted=dict(
                    held=0, random=1 + 2 * bool(choices & 1) + 2 * bool(choices & 2)
                ),
            )
        )
    for health, maximum, selected in (
        (-2, -3, 15),
        (-1, -3, 0),
        (49, 100, 15),
        (50, 100, 0),
    ):
        cases.append(
            base(
                mode="items",
                choices=0,
                odds=1,
                health=health,
                max_health=maximum,
                null_target=True,
                wanted=dict(selected=selected, random=1),
            )
        )
    for level in (-1, 0, 4):
        cases.append(
            base(
                mode="items",
                choices=1,
                odds=1,
                difficulty=level,
                wanted=dict(selected=6, random=1),
            )
        )
    for draw, trap in enumerate(TRAPS, 1):
        cases.append(
            base(
                mode="items",
                choices=3,
                stock=[0] * 20,
                trap_draw=draw,
                trap=trap,
                wanted=dict(random=draw, items=[]),
            )
        )
    for mode, state, distance, visibility in itertools.product(
        ("home", "flank"), (8, 9), (9999, 10000), (-2, 1)
    ):
        wanted = dict(
            visibility=0 if distance < 10000 and visibility != -2 else visibility
        )
        if mode == "flank" and state == 9:
            wanted |= dict(roaming=False, offset=[0, 0, 0])
        if state == 8:
            wanted |= dict(held=0, random=0, dispatch=[])
        cases.append(
            base(
                mode=mode,
                state=state,
                distance=distance,
                visibility=visibility,
                wanted=wanted,
            )
        )
    for distance, pause, home in itertools.product(
        (3999, 4000), (0, 254, 255), (4000, 4096)
    ):
        cases.append(
            base(
                mode="home",
                roaming=True,
                program=0,
                distance=distance,
                return_delay=pause,
                home=[10000 + home, 1000, 20000],
            )
        )
    for bearing, distance, facing, target_state in itertools.product(
        (-1025, -1024, 0, 1024, 1025), (1999, 2000, 3999, 4000), (511, 512), (0, 9)
    ):
        cases.append(
            base(
                mode="flank",
                bearing=bearing,
                distance=distance,
                facing=facing,
                target_state=target_state,
            )
        )
    cases += [
        base(
            mode="home",
            frame=0,
            seed=0,
            held=0x8000,
            wanted=dict(actions=[0x70D], random=1, held=0, roaming=True),
        ),
        base(
            mode="home",
            weapon=0x4000,
            program=0,
            wanted=dict(rotation_phase=0x6DB, delay=2),
        ),
        base(
            mode="home", roaming=True, program=0, wanted=dict(rotation_phase=0, delay=0)
        ),
        base(
            mode="home",
            roaming=True,
            program=0,
            return_delay=255,
            home=[14096, 1000, 20000],
            wanted=dict(roaming=False, return_delay=0),
        ),
        base(
            mode="flank",
            roaming=True,
            program=0x8000,
            held=0x8000,
            delay=255,
            wanted=dict(held=0, delay=0, rotation_phase=0),
        ),
        base(mode="flank", roaming=True, program=0, delay=255, wanted=dict(delay=255)),
    ]
    for x, material, height, flags in itertools.product(
        (1999, 2000, 2048, 10000, 65537),
        (0, 0x200),
        (-0x80000000, 4000, 4001),
        (0, 0x2000, 0x8000, 0x80000),
    ):
        cases.append(
            base(
                mode="home",
                home=[10000 + x, 1000, 20000],
                material=material,
                height=height,
                flags=flags,
            )
        )
    cases.extend(
        base(mode=mode, separate_brain=True, choices=3)
        for mode in ("fighter", "items", "home", "flank")
    )
    cases.extend(approach_cases())
    cases.extend(ranged_dog_cases())
    cases.extend(heavy_cases())
    cases.extend(blade_cases())
    cases.extend(unarmed_cases())
    counts = Counter()
    for row in cases:
        if row["mode"] not in modes:
            continue
        run(machines, row)
        counts[row["mode"]] += 1
    return dict(counts)


def approach_cases():
    cases = []
    for category, state, distance, visibility in itertools.product(
        (0, 1, 4, 5, 8, 15), (8, 9), (1000, 10000, 14000), (-2, 1)
    ):
        wanted = dict(visibility=visibility, decision=-123 if state == 8 else 10)
        if state == 8:
            wanted |= dict(held=0, random=0, combos=[])
        else:
            wanted["combos"] = [(20000, 500) if category == 4 else (3000, 1200)]
        cases.append(
            base(
                mode="approach",
                weapon=category << 12,
                state=state,
                distance=distance,
                visibility=visibility,
                wanted=wanted,
            )
        )
    for category, distance, facing, seed in itertools.product(
        (0, 1, 4, 5),
        (1999, 2000, 2249, 2250, 3499, 3500, 4000, 8000, 9999, 10000, 13999, 14000),
        (199, 200, 399, 400, 511, 512, 1200, 1201, 1279, 1280),
        (0, 3),
    ):
        cases.append(
            base(
                mode="approach",
                weapon=category << 12,
                distance=distance,
                facing=facing,
                seed=seed,
            )
        )
    for kind, health, maximum, target_state, bearing in itertools.product(
        (0x30, 0xE0, 0xE2, 0xEE),
        (-2, 0, 49, 50),
        (-3, 100),
        (0, 9),
        (-512, -511, 511, 512),
    ):
        cases.append(
            base(
                mode="approach",
                kind=kind,
                health=health,
                max_health=maximum,
                target_state=target_state,
                bearing=bearing,
                facing=512,
                stock=[0] * 20,
                seed=0,
            )
        )
    for phase, flags, distance, angle, facing in itertools.product(
        (0, 1), (0, 0x80000), (3299, 3300), (-201, 0, 201), (0, 300)
    ):
        cases.append(
            base(
                mode="approach",
                target_flags=0x200,
                phase=phase,
                cached=flags,
                distance=distance,
                angle=angle,
                facing=facing,
            )
        )
    for bearing, player_held, loops, count in itertools.product(
        (-1401, -1400, 1400, 1401), (0, 0x40, 0x8000), (2, 3, 5, 6), (0, 1, 8)
    ):
        cases.append(
            base(
                mode="approach",
                bearing=bearing,
                player_held=player_held,
                loops=loops,
                frame=count,
                distance=4500,
                facing=0,
                seed=3,
            )
        )
    cases += [
        base(mode="approach", separate_brain=True, target_flags=0x200, distance=3300),
        base(
            mode="approach",
            state=8,
            distance=1000,
            wanted=dict(decision=-123, visibility=1),
        ),
        base(
            mode="approach",
            frame=0,
            distance=10000,
            seed=0,
            loops=6,
            wanted=dict(actions=[0x70D], random=2),
        ),
        base(
            mode="approach",
            frame=0,
            distance=10000,
            facing=1280,
            seed=3,
            stock=[0] * 20,
            wanted=dict(selected=5, items=[5], decision=44),
        ),
        base(
            mode="approach",
            kind=0xEE,
            facing=1280,
            held=0x8000,
            wanted=dict(held=0x50, decision=0),
        ),
        base(
            mode="approach",
            kind=0xE2,
            facing=1280,
            distance=999,
            wanted=dict(held=0x8050),
        ),
        base(
            mode="approach",
            kind=0xE2,
            facing=1280,
            distance=1000,
            wanted=dict(held=0x10),
        ),
        base(
            mode="approach",
            weapon=0x4000,
            facing=1280,
            kind=0xEE,
            angle=301,
            yaw=32767,
            held=0x8000,
            wanted=dict(held=0x50, angle=0, yaw=-32468),
        ),
        base(
            mode="approach",
            frame=0,
            separate_motion=True,
            other_frame=1,
            other_loops=6,
            distance=4400,
            seed=3,
            wanted=dict(items=[], actions=[]),
        ),
        base(
            mode="approach",
            frame=1,
            separate_motion=True,
            other_frame=0,
            other_loops=3,
            distance=4400,
            seed=3,
            difficulty=1,
            wanted=dict(items=[6], actions=[]),
        ),
    ]
    return cases


def ranged_dog_cases():
    cases = []
    for state, forced, distance, visibility in itertools.product(
        (0, 6, 8, 9), (0, 0x200010), (19999, 20000), (-2, 1)
    ):
        wanted = dict(
            visibility=0 if distance < 20000 and visibility != -2 else visibility
        )
        if forced or state in (6, 8):
            wanted |= dict(held=0, random=0, phase=77, delay=254)
        cases.append(
            base(
                mode="archer",
                state=state,
                forced=forced,
                distance=distance,
                visibility=visibility,
                phase=77,
                delay=254,
                flags=0x80000,
                wanted=wanted,
            )
        )
    for distance, facing, angle in itertools.product(
        (-0x80000000, -1, 1499, 1500, 3000, 3001, 3500, 3501, 5499, 5500, 15000, 15001),
        (199, 200, 999, 1000),
        (-201, -200, 0, 200, 201),
    ):
        cases.append(
            base(
                mode="archer",
                distance=distance,
                facing=facing,
                angle=angle,
                weapon=0x4004,
                phase=1,
                delay=31,
                seed=0,
            )
        )
    for phase, stock, seed in itertools.product((0, 1, 255), (0, 1), (0, 3)):
        inventory = [0] * 20
        inventory[5] = stock
        cases.append(
            base(
                mode="archer",
                distance=3501,
                facing=1000,
                phase=phase,
                stock=inventory,
                seed=seed,
            )
        )
    for weapon, target_state, delay, level in itertools.product(
        (0x4000, 0x4004, 0x40FF),
        (0, 5),
        (0, 9, 10, 20, 21, 30, 31, 250, 255),
        (1, 2, 3),
    ):
        cases.append(
            base(
                mode="archer",
                weapon=weapon,
                target_state=target_state,
                delay=delay,
                difficulty=level,
                distance=15001,
                flags=0x80000,
                stock=[0] * 20,
            )
        )
    for mode, state, phase, forced in itertools.product(
        ("dog", "dog_caller"),
        (0, 6, 8, 9),
        (0, 28, 29, 30, 88, 89, 90, 254, 255),
        (0, 0x200010),
    ):
        cases.append(
            base(
                mode=mode,
                kind=0x1A,
                weapon=0,
                state=state,
                phase=phase,
                forced=forced,
                distance=2000,
                wanted=dict(voices=[]),
            )
        )
    for phase in (0, 28, 29, 30, 88, 89, 90, 254, 255):
        after = (phase + 1) & 255
        cases.append(
            base(
                mode="dog",
                phase=phase,
                distance=2000,
                wanted=dict(
                    phase=after,
                    held=0x10 if after < 30 or after >= 90 else 0,
                    voices=[],
                ),
            )
        )
    cases += [
        base(
            mode="archer",
            distance=1500,
            seed=0,
            held=0x8000,
            angle=100,
            yaw=32767,
            wanted=dict(held=0x8000, angle=0, yaw=-32669, decision=2, phase=0),
        ),
        base(
            mode="archer", distance=3000, seed=0, wanted=dict(held=0x8000, decision=2)
        ),
        base(
            mode="archer",
            distance=3001,
            seed=0,
            wanted=dict(held=0x40, decision=1, random=0),
        ),
        base(
            mode="archer",
            distance=5500,
            delay=31,
            stock=[0] * 20,
            weapon=0x4004,
            target_state=0,
            wanted=dict(held=0x8000, decision=10, random=2),
        ),
        base(
            mode="archer",
            distance=15001,
            delay=31,
            stock=[0] * 20,
            weapon=0x4004,
            target_state=5,
            wanted=dict(held=0, decision=-123, random=2, steers=[]),
        ),
        base(
            mode="archer",
            distance=15001,
            delay=0,
            stock=[0] * 20,
            wanted=dict(held=0x10, random=0, steers=[(0, 0)]),
        ),
        base(
            mode="archer",
            distance=5500,
            delay=31,
            stock=[0] * 20,
            flags=0x80000,
            wanted=dict(delay=41, held=0x8000),
        ),
        base(
            mode="archer",
            distance=5500,
            delay=250,
            stock=[0] * 20,
            flags=0x80000,
            wanted=dict(delay=4, held=0, random=0),
        ),
        base(
            mode="archer",
            distance=5500,
            delay=0,
            target_flags=0x80000,
            difficulty=3,
            wanted=dict(items=[6], held=0x1000, random=1),
        ),
        base(mode="dog", held=0x8000, wanted=dict(held=0x8000, phase=0)),
        base(
            mode="dog",
            forced=0x200010,
            held=0x8000,
            phase=90,
            wanted=dict(held=0x8000, phase=90),
        ),
        base(
            mode="dog_caller",
            kind=0x1A,
            weapon=0,
            forced=0x200010,
            phase=90,
            wanted=dict(held=0, phase=90),
        ),
        base(mode="dog", state=8, distance=1999, facing=199, wanted=dict(held=0x8000)),
        base(
            mode="dog",
            state=8,
            distance=2000,
            facing=199,
            wanted=dict(held=0x10, phase=1),
        ),
        base(
            mode="dog",
            state=8,
            distance=1999,
            facing=200,
            wanted=dict(held=0x10, phase=1),
        ),
        base(mode="archer", separate_brain=True, distance=15001, delay=31),
        base(
            mode="dog",
            separate_brain=True,
            phase=255,
            distance=2000,
            wanted=dict(phase=0, held=0x10, voices=[]),
        ),
    ]
    return cases


def heavy_cases():
    cases = []
    for state, forced, action in itertools.product(
        (0, 6, 8, 9), (0, 1), (0x112, 0x113, 0x114, 0x115, 0x916)
    ):
        cases.append(
            base(
                mode="heavy",
                state=state,
                forced=forced,
                action=action,
                phase=1,
                flags=0x80000,
                delay=250,
            )
        )
    for frame, distance, target_state, facing, level in itertools.product(
        (-32768, -11, -10, -1, 0, 1, 9, 10, 32767),
        (2999, 3000, 3999, 4000, 5000, 5001),
        (0, 9, 10),
        (199, 512),
        (0, 2),
    ):
        cases.append(
            base(
                mode="heavy",
                frame=frame,
                distance=distance,
                target_state=target_state,
                facing=facing,
                difficulty=level,
                phase=1,
                held=0xFFFF,
                delay=31,
                **(dict(odds=1) if level == 0 else {}),
            )
        )
    for phase, cached, distance, facing, frame in itertools.product(
        (0, 1), (0, 0x8000, 0x80000), (2999, 3000, 8000, 8001), (99, 100), (0, 1)
    ):
        cases.append(
            base(
                mode="heavy",
                phase=phase,
                cached=cached,
                distance=distance,
                facing=facing,
                frame=frame,
            )
        )
    for bearing, facing, delay, level in itertools.product(
        (-513, -512, -511, 0, 511, 512, 513),
        (199, 200, 511, 512, 1279, 1280),
        (20, 21),
        (1, 2),
    ):
        cases.append(
            base(
                mode="heavy",
                phase=1,
                bearing=bearing,
                facing=facing,
                delay=delay,
                difficulty=level,
                target_state=9,
                player_held=0x40,
            )
        )
    for height, facing, seed, health in itertools.product(
        (-0x80000000, -1, 2999, 3000), (499, 500), (0, 1, 3, 8), (0, 100)
    ):
        cases.append(
            base(
                mode="heavy",
                phase=1,
                height=height,
                facing=facing,
                seed=seed,
                health=health,
                distance=4000,
            )
        )
    for target_state, kind, health, maximum in itertools.product(
        (0, 10), (0x30, 0xE1), (-2, 0, 49, 50), (-3, 100)
    ):
        cases.append(
            base(
                mode="heavy",
                phase=1,
                target_state=target_state,
                kind=kind,
                health=health,
                max_health=maximum,
                distance=3500,
                seed=3,
            )
        )
    cases += [
        base(
            mode="heavy",
            phase=1,
            frame=-10,
            distance=3000,
            facing=199,
            difficulty=0,
            delay=31,
            trap=TRAPS[0],
            wanted=dict(random=2, decision=555),
        ),
        base(
            mode="heavy",
            forced=1,
            flags=0x80000,
            phase=1,
            delay=250,
            wanted=dict(held=0, delay=250, decision=-123, phase=1),
        ),
        base(
            mode="heavy",
            state=6,
            distance=2999,
            held=0x8000,
            wanted=dict(held=0x8000, decision=-123),
        ),
        base(mode="heavy", state=6, distance=3000, wanted=dict(held=0)),
        base(
            mode="heavy",
            action=0x916,
            phase=1,
            flags=0x80000,
            delay=250,
            wanted=dict(held=0x40, delay=250, decision=-123, random=1),
        ),
        base(
            mode="heavy",
            phase=1,
            distance=5001,
            health=0,
            wanted=dict(held=0x1000, selected=1, phase=0, offset=[0, 0, 0], decision=1),
        ),
        base(
            mode="heavy",
            phase=1,
            frame=1,
            distance=5001,
            held=0xFFFF,
            wanted=dict(held=0x6FFF, phase=1, decision=777),
        ),
        base(
            mode="heavy",
            phase=1,
            frame=-1,
            distance=2999,
            difficulty=0,
            bearing=513,
            seed=3,
            wanted=dict(held=0x8000, random=1, decision=777),
        ),
        base(
            mode="heavy",
            phase=1,
            frame=-1,
            distance=2999,
            difficulty=0,
            bearing=512,
            seed=3,
            wanted=dict(held=0, random=1, decision=777),
        ),
        base(
            mode="heavy",
            phase=0,
            separate_motion=True,
            other_frame=0,
            other_loops=0,
            frame=1,
            distance=8001,
            wanted=dict(held=0x4010, decision=202, delay=0),
        ),
        base(
            mode="heavy",
            phase=1,
            action=0x113,
            angle=301,
            yaw=123,
            separate_rotation=True,
            other_yaw=32767,
            distance=5001,
            wanted=dict(yaw=123, actor_yaw=-32468, angle=0, facing=0),
        ),
        base(
            mode="heavy",
            phase=1,
            separate_brain=True,
            distance=5001,
            wanted=dict(phase=0, offset=[0, 0, 0], decision=1),
        ),
    ]
    return cases


def blade_cases():
    cases = [
        row | dict(mode="blade")
        for row in heavy_cases()
        if not row.get("wanted") and not row.get("trap")
    ]
    for action, facing in itertools.product(
        (-32768, -1, 0x112, 0x113, 0x114, 0x115, 32767), (199, 200)
    ):
        aligned = action in (0x113, 0x114) and facing < 200
        cases.append(
            base(
                mode="blade",
                phase=1,
                action=action,
                facing=facing,
                angle=301,
                yaw=123,
                separate_rotation=True,
                other_yaw=32767,
                distance=5001,
                difficulty=3,
                wanted=dict(
                    actor_yaw=-32468 if aligned else 32767,
                    yaw=123,
                    angle=0 if aligned else 301,
                    facing=0 if aligned else facing,
                ),
            )
        )
    for kind, facing, distance in itertools.product(
        (0x30, 0xE0, 0xE2, 0xEE, 0xF1),
        (199, 200, 499, 500, 511, 512, 799, 800, 1280),
        (999, 1000, 1999, 2000, 2999, 3000, 3900, 3901),
    ):
        cases.append(
            base(
                mode="blade",
                kind=kind,
                phase=1,
                facing=facing,
                distance=distance,
                health=0,
                seed=2,
            )
        )
    for item in (1, 4, 6, 10, 8):
        stock = [0] * 20
        for available in (1, 4, 6, 10, 8)[(1, 4, 6, 10, 8).index(item) :]:
            stock[available] = 1
        cases.append(
            base(
                mode="blade",
                phase=1,
                distance=4000,
                bearing=200,
                health=0,
                stock=stock,
                wanted=dict(
                    selected=item, held=0x1000, items=[item], random=2, decision=31
                ),
            )
        )
    cases += [
        base(
            mode="blade",
            forced=1,
            state=9,
            phase=1,
            delay=250,
            flags=0x80000,
            wanted=dict(held=0, random=0, phase=1, delay=250, decision=-1),
        ),
        base(
            mode="blade",
            state=9,
            wanted=dict(combos=[(3000, 800)], held=0x8000, decision=-123),
        ),
        base(
            mode="blade",
            action=0x111,
            distance=3500,
            phase=1,
            difficulty=3,
            wanted=dict(held=0x10, decision=30),
        ),
        base(
            mode="blade",
            action=0x111,
            distance=3501,
            phase=1,
            wanted=dict(held=0x4000, decision=-11, random=0),
        ),
        base(
            mode="blade",
            frame=1,
            phase=1,
            distance=5001,
            held=0xFFFF,
            wanted=dict(held=0xEFFF, phase=1, decision=777),
        ),
        base(
            mode="blade",
            phase=0,
            frame=1,
            distance=8001,
            seed=0,
            wanted=dict(held=0x4010, delay=0, decision=202),
        ),
        base(
            mode="blade",
            phase=0,
            distance=8001,
            seed=21,
            height=-0x80000000,
            wanted=dict(decision=204, random=2),
        ),
        base(
            mode="blade",
            phase=1,
            distance=5001,
            health=0,
            wanted=dict(held=0x1000, selected=1, phase=0, offset=[0, 0, 0], decision=1),
        ),
        base(
            mode="blade",
            phase=1,
            distance=5001,
            difficulty=3,
            wanted=dict(held=0, random=0, phase=0, offset=[0, 0, 0], decision=1),
        ),
        base(
            mode="blade",
            phase=1,
            distance=2500,
            kind=0xF1,
            health=0,
            odds=1,
            seed=2,
            wanted=dict(held=0x8050, selected=6, items=[6], random=3),
        ),
        base(
            mode="blade",
            phase=1,
            distance=3000,
            kind=0xE0,
            seed=0,
            wanted=dict(actions=[0x70D], held=0, decision=555, random=1),
        ),
        base(
            mode="blade",
            phase=1,
            distance=3000,
            kind=0xF1,
            seed=0,
            wanted=dict(held=0x8050, decision=555, random=1),
        ),
        base(
            mode="blade",
            phase=1,
            distance=3000,
            facing=799,
            player_held=0x8000,
            difficulty=1,
            seed=0,
            wanted=dict(held=0x40, decision=30, random=2),
        ),
        base(
            mode="blade",
            phase=1,
            distance=3000,
            facing=800,
            player_held=0x8000,
            difficulty=1,
            seed=0,
            wanted=dict(held=0x10, decision=30, random=2),
        ),
        base(
            mode="blade",
            phase=1,
            distance=3000,
            facing=500,
            difficulty=-1,
            trap=BLADE_GUARD_TRAP,
            wanted=dict(random=2),
        ),
        base(
            mode="blade",
            phase=1,
            separate_brain=True,
            distance=5001,
            health=0,
            wanted=dict(phase=0, offset=[0, 0, 0], decision=1),
        ),
    ]
    return cases


def unarmed_cases():
    cases = [
        row | dict(mode="unarmed")
        for row in heavy_cases()
        if "wanted" not in row and "trap" not in row
    ]
    for distance, facing, frame, angle in itertools.product(
        (2499, 2500), (999, 1000), (-11, -10, 0, 1), (-501, -500, 500, 501)
    ):
        wanted = {}
        if distance == 2499 and facing == 999:
            deciding = frame % 10 == 0
            turn = 0x20 if angle > 500 else 0x80 if angle < -500 else 0
            wanted = dict(
                held=0x8000 | turn if deciding else 0,
                phase=int(deciding),
                decision=100 if deciding else -123,
                random=0,
                delay=4,
            )
        cases.append(
            base(
                mode="unarmed",
                phase=0,
                distance=distance,
                facing=facing,
                frame=frame,
                angle=angle,
                flags=0x80000,
                delay=250,
                wanted=wanted,
            )
        )
    for facing, distance, angle, seed in itertools.product(
        (499, 500, 511, 512),
        (2999, 3000, 3500, 3501, 4000, 4001),
        (-1, 0, 1),
        (0, 1, 3),
    ):
        cases.append(
            base(
                mode="unarmed",
                phase=1,
                kind=0xE9,
                facing=facing,
                distance=distance,
                angle=angle,
                seed=seed,
            )
        )
    for action, facing in itertools.product(
        (-32768, -1, 0x112, 0x113, 0x114, 0x115, 32767), (199, 200)
    ):
        aligned = action in (0x113, 0x114) and facing < 200
        cases.append(
            base(
                mode="unarmed",
                phase=1,
                action=action,
                facing=facing,
                angle=301,
                yaw=123,
                separate_rotation=True,
                other_yaw=32767,
                distance=4001,
                difficulty=3,
                wanted=dict(
                    yaw=123,
                    actor_yaw=-32468 if aligned else 32767,
                    angle=0 if aligned else 301,
                    facing=0 if aligned else facing,
                ),
            )
        )
    for selected in (1, 4, 6, 10, 8):
        priority = (1, 4, 6, 10, 8)
        stock = [0] * 20
        for item in priority[priority.index(selected) :]:
            stock[item] = 1
        cases.append(
            base(
                mode="unarmed",
                phase=1,
                distance=3501,
                bearing=200,
                health=0,
                seed=0,
                stock=stock,
                wanted=dict(
                    held=0x1000,
                    selected=selected,
                    items=[selected],
                    random=2,
                    decision=20,
                ),
            )
        )
    for distance in (4001, 5000, 5001):
        cases.append(
            base(
                mode="unarmed",
                phase=1,
                distance=distance,
                health=0,
                separate_brain=True,
                wanted=dict(
                    held=0x10 if distance > 5000 else 0x1000,
                    selected=1,
                    items=[1],
                    phase=0,
                    offset=[10000, 1000, 19000],
                    decision=1,
                    random=0,
                ),
            )
        )
    cases += [
        base(
            mode="unarmed",
            forced=1,
            kind=0x1A,
            phase=90,
            flags=0x80000,
            delay=250,
            wanted=dict(held=0, delay=250, decision=-123, phase=90, random=0),
        ),
        base(
            mode="unarmed",
            kind=0x1A,
            state=8,
            phase=90,
            wanted=dict(held=0x8000, phase=90, decision=-123, random=0),
        ),
        base(
            mode="unarmed",
            state=9,
            wanted=dict(held=0x8000, combos=[(2500, 1000)], decision=-123),
        ),
        base(
            mode="unarmed",
            phase=1,
            distance=2000,
            frame=1,
            held=0xFFFF,
            wanted=dict(held=0xEFFF, random=0, decision=777, phase=1),
        ),
        base(
            mode="unarmed",
            phase=1,
            distance=1999,
            facing=200,
            frame=1,
            wanted=dict(random=1, decision=777, phase=1),
        ),
        base(
            mode="unarmed",
            phase=1,
            distance=1999,
            facing=299,
            delay=31,
            wanted=dict(held=0x8050, random=2, decision=10),
        ),
        base(
            mode="unarmed",
            phase=1,
            distance=1999,
            facing=300,
            delay=31,
            wanted=dict(held=0, random=0, decision=555),
        ),
        base(
            mode="unarmed",
            phase=1,
            distance=3000,
            kind=0xE9,
            seed=3,
            facing=511,
            wanted=dict(held=0x8050, random=1, decision=20),
        ),
        base(
            mode="unarmed",
            phase=1,
            distance=3000,
            kind=0xE9,
            seed=3,
            facing=512,
            angle=1,
            wanted=dict(held=0x8020, random=1, decision=20),
        ),
        base(
            mode="unarmed",
            phase=1,
            distance=3000,
            kind=0xE9,
            seed=3,
            facing=512,
            angle=0,
            wanted=dict(held=0x8080, random=1, decision=20),
        ),
        base(
            mode="unarmed",
            phase=1,
            distance=2000,
            difficulty=0,
            trap=TRAPS[0],
            wanted=dict(random=2, decision=555),
        ),
    ]
    return cases


def replay(machines, directory, modes):
    attacks = (directory / "jp-attacks.bin").read_bytes()
    if len(attacks) > 0x10000:
        raise ValueError("attack table exceeds fixture extent")
    for machine in machines:
        put(machine, ATTACKS, attacks)
    weapons = {
        row["kind"]: int(row["fields"][3], 16) & 65535
        for row in json.loads((directory / "jp-characters.json").read_text())
    }
    counts = Counter()
    for filename in (
        "jp-combat-oracle.jsonl",
        "jp-tactics-oracle.jsonl",
        "jp-dog-oracle.jsonl",
        "jp-heavy-oracle.jsonl",
        "jp-blade-oracle.jsonl",
        "jp-unarmed-oracle.jsonl",
    ):
        with (directory / filename).open() as records:
            for line in records:
                row = json.loads(line)
                if filename == "jp-dog-oracle.jsonl":
                    row["mode"] = "dog_caller"
                    row["phase"] = row["waiting"]
                elif filename in (
                    "jp-heavy-oracle.jsonl",
                    "jp-blade-oracle.jsonl",
                    "jp-unarmed-oracle.jsonl",
                ):
                    row["mode"] = filename.split("-")[1]
                    row["phase"] = int(row["engaged"])
                if row["mode"] not in modes:
                    continue
                combined = base() | row | dict(weapon=weapons[row["kind"]])
                del combined["combo_frame"]
                if "used" in row:
                    combined["phase"] = int(row["used"])
                run(machines, combined, private=True)
                counts[row["mode"]] += 1
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--mode", action="append", choices=FUNCTIONS)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before combat checks")
    machines = [CombatMachine(original), CombatMachine(rebuilt)]
    modes = args.mode or FUNCTIONS
    print(
        f"Combat tactics/items: {owned(machines, modes)} owned cases pass", flush=True
    )
    if args.private:
        print(
            f"Existing JP combat/tactics: {replay(machines, args.private, modes)} pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
