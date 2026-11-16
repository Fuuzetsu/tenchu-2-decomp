#!/usr/bin/env python3
"""Verify alert programs, combo input and the corpse-reaction draft.

Reuses the existing JP alert/combat oracles. Steering, RNG, item selection and
combo input execute directly; action/voice requests retain their supplied
boundaries. Owned cases execute the matching alert timer helper too.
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
from check_actor_actions import CHANGE
from check_actor_equipment import ATTACK_POINTER
from check_actor_idle import (
    A,
    B,
    P,
    R,
    ALERT,
    BRAIN_GLOBAL,
    FACING,
    FLAGS,
    SCRIPT,
    NOTICE,
    VISIBILITY,
    LOOK,
    WANDER,
    WATCH,
    STEER,
    IdleMachine,
    initialize,
    snapshot,
)
from check_actor_setup import read, write
from check_actor_thinking import DIFFICULTY, SEED
from check_geometry import ROOT, short, signed
from check_graphics import get, put

FUNCTIONS = dict(
    watch=WATCH,
    investigate=0x8003419C,
    corpse=0x80034298,
    flee=0x80034590,
    confusion=0x800346F0,
    combo=0x80035740,
)
DRAFT, ATTACKS, WEAPON, TARGET = 0x801F0000, 0x80190000, 0x801E4000, 0x801D0000
RAISE, VOICE, TICK = 0x800315BC, 0x8001EC68, 0x8008EAA4
TRAPS = (0x800341EC, 0x80034544, 0x800346A4, 0x800357D8)


class AlertMachine(IdleMachine):
    def __init__(self, image):
        super().__init__(image)
        self.events = []
        self.supply_alert = False
        for address in (RAISE, VOICE, STEER, FUNCTIONS["combo"]):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.alert_boundary, begin=address, end=address
            )
        for address in (*TRAPS, DRAFT + TRAPS[1] - FUNCTIONS["corpse"]):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.on_trap, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        if address == CHANGE:
            self.events.append(("action", short(cpu.reg_read(mips.UC_MIPS_REG_A0))))
        super().boundary(cpu, address, size, data)

    def on_random(self, cpu, address, size, data):
        self.events.append(("random", read(self, SEED, "<I")[0]))
        super().on_random(cpu, address, size, data)

    def alert_boundary(self, cpu, address, size, data):
        first, second = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if address == STEER:
            self.events.append(("steer", signed(first), signed(second)))
            return
        if address == FUNCTIONS["combo"]:
            self.events.append(("combo", signed(first), short(second)))
            return
        if address == RAISE:
            self.events.append(("alert", short(first)))
            if not self.supply_alert:
                return
        else:
            if first != A:
                raise ValueError("corpse voice used the wrong actor context")
            self.events.append(("voice", short(second)))
        cpu.reg_write(mips.UC_MIPS_REG_V0, 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machine, row, private):
    brain = B if row.get("separate_brain") else A + 0x94
    initialize(machine, brain)
    write(machine, A, "<I2B", row["flags"], row["kind"], row["state"])
    write(machine, A + 8, "<2h", row["health"], row["max_health"])
    write(machine, A + 0x14, "<h", row["turn"])
    write(machine, A + 0x18, "<B", row["attack"])
    write(machine, A + 0x1A, "<B", row["selected"])
    write(machine, A + 0x150, "<20B", *row["stock"])
    write(machine, A + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    write(machine, A + 0xF0, "<3H", row["held"], row["previous"], row["padtime"])
    write(machine, A + 0xFC, "<7H", *row["history"])
    write(machine, R, "<4h", 0, row["yaw"], 0, -99)
    write(machine, P, "<4i", *row["position"], -1234)
    write(machine, A + 0x3C, "<4i", *row["home"], -2345)
    write(machine, A + 0x4C, "<4i", *row["target_position"], -3456)
    write(machine, A + 0x5C, "<I", TARGET)
    put(machine, TARGET - 8, b"\x69" * 8 + b"\x53" * 360 + b"\x96" * 8)
    write(machine, TARGET, "<I", row["target_flags"])
    write(machine, TARGET + 5, "<B", row["target_state"])
    write(machine, TARGET + 0x2C, "<I", TARGET + 0x170)
    write(machine, TARGET + 0x170, "<4i", *row["target_position"], -4567)
    write(machine, A + 0x11C, "<I", WEAPON)
    write(machine, WEAPON, "<h", short(row["weapon"]))
    write(machine, ATTACK_POINTER, "<I", ATTACKS)
    if "combo_frame" in row:
        write(machine, ATTACKS + row["attack"] * 16 + 4, "<B", row["combo_frame"])
    write(
        machine,
        brain + 2,
        "<h4B2h",
        row["angle"],
        row["delay"],
        row["return_delay"],
        int(row["roaming"]),
        row["phase"],
        row["elapsed"],
        row["remembered"],
    )
    write(machine, brain + 0xC, "<2hH", row["bearing"], -123, row["material"])
    write(machine, brain + 0x18, "<2i", row["distance"], row["height"])
    write(
        machine,
        brain + 0x24,
        "<2iI",
        0 if row["left"] else -0x80000000,
        0 if row["right"] else -0x80000000,
        row["forced"],
    )
    write(machine, brain + 0x34, "<4i", *row["offset"], -5678)
    write(machine, brain + 0x4C, "<I", 0)
    write(machine, FLAGS, "<I", row["cached"])
    write(machine, FACING, "<i", row["facing"])
    write(machine, DIFFICULTY, "<h", row["difficulty"])
    write(machine, VISIBILITY, "<hH", row["visibility"], row["player_held"])
    write(machine, FLAGS + 0x26, "<h", row["rotation_phase"])
    write(machine, TICK, "<I", row["tick"])
    write(machine, SCRIPT, "<i", row["script"])
    write(
        machine,
        NOTICE,
        "<4i",
        *(row["shared"] or [0, 0, 0]),
        int(row["shared"] is not None),
    )
    write(machine, SEED, "<I", row["seed"])
    write(machine, ALERT, "<h", -1234)
    machine.supply_alert = private
    machine.events.clear()


def run(machines, row, private=False):
    states = []
    for index, machine in enumerate(machines):
        setup(machine, row, private)
        brain = read(machine, BRAIN_GLOBAL, "<I")[0]
        entry = FUNCTIONS[row["mode"]]
        if row["mode"] == "corpse" and index:
            entry = DRAFT
        args = (row["reach"], row["cone"]) if row["mode"] == "combo" else ()
        untouched = (
            get(machine, TARGET - 8, 408),
            get(machine, WEAPON, 36),
            get(machine, ATTACKS + row["attack"] * 16, 16),
        )
        try:
            result = machine.checked_call(entry, *args)
        except unicorn.UcError as error:
            trap = row.get("trap")
            if trap and row["mode"] == "corpse" and index:
                trap += DRAFT - FUNCTIONS["corpse"]
            if (
                error.errno != unicorn.UC_ERR_EXCEPTION
                or not trap
                or machine.trap != trap
            ):
                raise ValueError(f"alert program exception: {row}") from error
            result = 0
        else:
            if row.get("trap"):
                raise ValueError("alert program suppressed a retail division trap")
        if untouched != (
            get(machine, TARGET - 8, 408),
            get(machine, WEAPON, 36),
            get(machine, ATTACKS + row["attack"] * 16, 16),
        ):
            raise ValueError("alert program changed retained target/weapon/attack data")
        actual = dict(
            held=result & 65535,
            selected=read(machine, A + 0x1A, "<B")[0],
            delay=read(machine, brain + 4, "<B")[0],
            return_delay=read(machine, brain + 5, "<B")[0],
            phase=read(machine, brain + 7, "<B")[0],
            home=list(read(machine, A + 0x3C, "<3i")),
            elapsed=read(machine, brain + 8, "<h")[0],
            idle={0: 0, LOOK: 3, WANDER: 4}[read(machine, brain + 0x4C, "<I")[0]],
            forced=read(machine, brain + 0x2C, "<I")[0],
            visibility=read(machine, VISIBILITY, "<h")[0],
            seed=read(machine, SEED, "<I")[0],
            random=len(machine.random),
            actions=machine.actions[:],
            cues=[
                event[0] for event in machine.events if event[0] in ("alert", "voice")
            ],
        )
        if row["mode"] == "combo":
            actual |= dict(
                used=bool(read(machine, brain + 7, "<B")[0]),
                angle=read(machine, brain + 2, "<h")[0],
                yaw=read(machine, R + 2, "<h")[0],
            )
        if private:
            wanted = row["expected"]
            selected = {key: actual[key] for key in wanted}
            if selected != wanted:
                raise ValueError(
                    f"saved JP {row['mode']} record differs: {selected} != {wanted}"
                )
        for key, value in row.get("wanted", {}).items():
            if actual[key] != value:
                raise ValueError(
                    f"owned {row['mode']} {key}: {actual[key]} != {value}; {row}"
                )
        if "decision" in row and read(machine, brain + 0xE, "<h")[0] != row["decision"]:
            raise ValueError("flee decision-code store changed")
        if row["mode"] == "corpse" and any(
            event[0] == "voice" for event in machine.events
        ):
            if ("voice", 9) not in machine.events or actual["phase"] != 1:
                raise ValueError("corpse arrival lost its voice or phase")
            if get(machine, A + 0x3C, 16) != get(machine, P, 16):
                raise ValueError("corpse arrival did not copy the full home VECTOR")
        states.append(
            (
                actual,
                result,
                snapshot(machine),
                machine.events[:],
                machine.sqrt_inputs[:],
            )
        )
    if states[0] != states[1]:
        raise ValueError(f"original/rebuilt alert program state differs: {row}")


def base(**changes):
    row = dict(
        mode="investigate",
        kind=0x30,
        state=0,
        health=100,
        max_health=100,
        turn=32,
        attack=0,
        frame=10,
        combo_frame=10,
        action=0,
        loops=1,
        selected=0,
        stock=[5] * 20,
        weapon=0x1000,
        flags=0x40,
        cached=0,
        held=0,
        previous=0,
        padtime=0,
        history=[0] * 7,
        yaw=0,
        position=[10000, 1000, 20000],
        home=[10000, 1000, 20000],
        target_position=[10000, 1000, 16000],
        target_flags=0,
        target_state=0,
        offset=[10000, 1000, 19000],
        angle=0,
        facing=0,
        distance=1000,
        difficulty=2,
        seed=0,
        delay=0,
        return_delay=0,
        phase=0,
        roaming=False,
        elapsed=0,
        remembered=0,
        bearing=0,
        material=0,
        height=0,
        left=True,
        right=True,
        forced=0,
        visibility=1,
        player_held=0,
        rotation_phase=0,
        tick=0,
        script=0,
        shared=None,
        reach=2000,
        cone=500,
    )
    return row | changes


def owned_cases():
    cases = []
    cases.extend(
        base(cached=flags, forced=forced, remembered=remembered, turn=turn, angle=angle)
        for flags, forced, remembered, turn, angle in itertools.product(
            (0, 0x8000), (0, 0x200010), (-2, -1, 0, 1, 2), (-32, 32, 1024), (-1, 0, 1)
        )
    )
    cases.extend(
        base(
            mode="flee",
            flags=flags,
            forced=forced,
            angle=angle,
            facing=facing,
            visibility=seen,
            distance=distance,
        )
        for flags, forced, angle, facing, seen, distance in itertools.product(
            (0, 0x8000), (0, 1), (-1, 0, 1), (999, 1000, 1001), (-2, 1), (14999, 15000)
        )
    )
    cases.extend(
        base(
            mode="confusion",
            phase=phase,
            return_delay=pause,
            delay=delay,
            held=held,
            weapon=weapon,
        )
        for phase, pause, delay, held, weapon in itertools.product(
            (0, 1, 255),
            (0, 1, 2, 255),
            (0, 1, 30, 255),
            (0, 0x8000, 0x8080),
            (0x1000, 0x4000, 0xFFFF),
        )
    )
    cases.extend(
        base(mode="corpse", phase=phase, delay=delay, held=held, loops=loops)
        for phase, delay, held, loops in itertools.product(
            (0, 1, 2, 255), (0, 1, 255), (0, 0x8000), (-1, 0, 1, 2)
        )
    )
    cases.extend(
        base(
            mode="corpse",
            offset=[10000 + distance, 1000, 20000],
            elapsed=elapsed,
            kind=kind,
        )
        for distance, elapsed, kind in itertools.product(
            (0, 1999, 2000, 2048, 9000),
            (-32768, -1, 299, 300, 32767),
            (0x10, 0x69, 0x6A, 0x6E, 0x6F),
        )
    )
    cases.extend(
        base(
            mode="combo",
            angle=angle,
            facing=facing,
            distance=distance,
            held=held,
            difficulty=level,
            seed=seed,
        )
        for angle, facing, distance, held, level, seed in itertools.product(
            (-301, -300, 0, 300, 301),
            (499, 500),
            (1999, 2000),
            (0, 0x8000),
            (1, 2, 3),
            (0, 3),
        )
    )
    cases.extend(
        base(mode="combo", attack=attack, frame=frame, combo_frame=combo)
        for attack, frame, combo in itertools.product(
            (0, 255), (-32768, -1, 0, 1, 255, 256), (0, 1, 255)
        )
    )
    cases.extend(
        base(mode="confusion", state=9, frame=frame, held=held, angle=angle)
        for frame, held, angle in itertools.product(
            (9, 10), (0, 0x8000), (-301, 0, 301)
        )
    )
    cases += [
        base(cached=0x8000, angle=1, wanted=dict(forced=0x200011, held=0)),
        base(cached=0x8000, angle=0, wanted=dict(forced=0x800011, held=0)),
        base(cached=0x8000, turn=-32, wanted=dict(forced=0xFFFFFFF1)),
        base(
            mode="flee",
            flags=0x8000,
            facing=1000,
            wanted=dict(forced=0, held=0x10),
            decision=8,
        ),
        base(
            mode="flee",
            flags=0x8000,
            facing=1001,
            angle=1,
            wanted=dict(forced=0x800020, held=0x90),
            decision=20,
        ),
        base(mode="flee", forced=1, wanted=dict(held=0, visibility=1), decision=-123),
        base(
            mode="confusion",
            phase=1,
            return_delay=1,
            delay=0,
            wanted=dict(delay=255, phase=1),
        ),
        base(
            mode="corpse",
            flags=0,
            wanted=dict(actions=[0x700], cues=["alert", "voice"], phase=1, random=1),
        ),
        base(mode="corpse", kind=0x6A, wanted=dict(cues=["voice"], phase=1, random=1)),
        base(
            mode="corpse",
            offset=[19000, 1000, 20000],
            elapsed=299,
            wanted=dict(elapsed=300, idle=0, random=0),
        ),
        base(
            mode="corpse",
            offset=[19000, 1000, 20000],
            elapsed=300,
            wanted=dict(elapsed=300, idle=3, random=1),
        ),
        base(mode="combo", angle=301, wanted=dict(held=0x8020, random=0)),
        base(mode="combo", angle=-301, held=0x8000, wanted=dict(held=0x80, random=0)),
        base(mode="combo", frame=9, wanted=dict(held=0, random=0)),
        base(mode="combo", cone=65536, wanted=dict(random=1)),
        base(cached=0x8000, turn=0, trap=TRAPS[0], wanted=dict(random=0)),
        base(mode="corpse", phase=1, turn=0, trap=TRAPS[1], wanted=dict(random=1)),
        base(
            mode="flee",
            flags=0x8000,
            facing=1001,
            turn=0,
            trap=TRAPS[2],
            wanted=dict(random=0),
        ),
        base(
            mode="combo",
            distance=2000,
            difficulty=-1,
            trap=TRAPS[3],
            wanted=dict(random=1),
        ),
    ]
    cases.extend(base(mode=mode, separate_brain=True) for mode in FUNCTIONS)
    return cases


def owned(machines):
    counts = Counter()
    for row in owned_cases():
        run(machines, row)
        counts[row["mode"]] += 1
    return dict(counts)


def replay(machines, directory):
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
    for filename in ("jp-alert-oracle.jsonl", "jp-combat-oracle.jsonl"):
        with (directory / filename).open() as records:
            for line in records:
                row = json.loads(line)
                if row["mode"] not in FUNCTIONS:
                    continue
                combined = base() | row | dict(weapon=weapons[row["kind"]])
                del combined["combo_frame"]
                if row["mode"] == "combo":
                    combined["phase"] = int(row["used"])
                run(machines, combined, private=True)
                counts[row["mode"]] += 1
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before alert-program checks")
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/actor_corpse.c",
        DRAFT,
        ["CurrentActorThinking", "ActorThinkingFlags", "ActorFacingAngle"],
    )
    machines = [AlertMachine(original), AlertMachine(rebuilt)]
    put(machines[1], DRAFT, code)
    print(f"Alert programs/combo: {owned(machines)} owned cases pass", flush=True)
    if args.private:
        print(
            f"Existing JP alert/combo records: {replay(machines, args.private)} pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
