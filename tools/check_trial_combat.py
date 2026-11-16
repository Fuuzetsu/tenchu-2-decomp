#!/usr/bin/env python3
"""Check shared trial melee controllers through the existing owned AI fixture.

Actual combat, chase, combo, command, item, steering and RNG code executes.
Action/voice requests remain supplied leaves. These are not play recordings.
"""

from collections import Counter
import hashlib
import itertools
import json
import re

import unicorn
from unicorn import mips_const as mips

from check_actor_combat import (
    BLADE_GUARD_TRAP,
    SEPARATE_MOTION,
    SEPARATE_ROTATION,
    blade_cases,
    heavy_cases,
    unarmed_cases,
)
from check_actor_idle import next_random
from check_actor_setup import read, write
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_trial_ai import (
    A,
    B,
    R,
    MODULE,
    SEED,
    AIMachine,
    base,
    bindings,
    independent_sources,
    initialize,
    snapshot,
)
from check_trial_engine import same

PROGRAMS = dict(
    blade="ThinkActorBlade", unarmed="ThinkActorUnarmed", heavy="ThinkActorHeavy"
)
GUARD_TRAP = 0xD04


class CombatMachine(AIMachine):
    def __init__(self, image, module, symbols, gp, sources=None):
        super().__init__(image, module, symbols, gp, sources)
        self.combat_entries = {
            symbols[name]: name
            for name in (
                *PROGRAMS.values(),
                "ThinkActorRanged",
                "GetActorComboInput",
                "ChooseActorCombatItem",
                "GetActorCommandInput",
                "GetActorChaseInput",
            )
        }
        for address in self.combat_entries.keys() - self.redirects.keys():
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )
        entry = symbols["ThinkActorBlade"]
        for start in {entry, self.redirects.get(entry, entry)}:
            address = start + GUARD_TRAP
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.on_trap, begin=address, end=address
            )
        self.trapped = False

    def on_trap(self, cpu, address, size, data):
        self.trapped = True

    def boundary(self, cpu, address, size, data):
        name = self.combat_entries.get(address)
        if not name:
            super().boundary(cpu, address, size, data)
            return
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2)]
        if name == "GetActorComboInput":
            self.events.append((name, signed(args[0]), short(args[1])))
        elif name in ("ChooseActorCombatItem", "GetActorCommandInput"):
            self.events.append((name, short(args[0])))
        elif name == "GetActorChaseInput":
            self.events.append((name, signed(args[0])))
        else:
            self.events.append((name,))
        if address in self.redirects:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])


def setup(machine, row):
    initialize(machine, row)
    s = machine.symbols
    if not row.get("separate_brain"):
        put(machine, A + 0x94, get(machine, B, 92))
        write(machine, s["CurrentActorThinking"], "<I", A + 0x94)
    write(machine, s["ActorPlayerInput"], "<H", row["player_held"])
    put(machine, SEPARATE_MOTION, b"\x73" * 28)
    if row.get("separate_motion"):
        write(machine, s["CurrentActorMotion"], "<I", SEPARATE_MOTION)
        write(
            machine, SEPARATE_MOTION, "<3h", 0, row["other_frame"], row["other_loops"]
        )
    write(machine, SEPARATE_ROTATION, "<4h", 13, row.get("other_yaw", 17), 19, -123)
    if row.get("separate_rotation"):
        write(machine, A + 0x30, "<I", SEPARATE_ROTATION)
    machine.trapped = False


def state(machine, result):
    s = machine.symbols
    brain = read(machine, s["CurrentActorThinking"], "<I")[0]
    events = machine.events
    values = dict(
        held=result & 65535,
        selected=read(machine, A + 0x1A, "<B")[0],
        delay=read(machine, brain + 4, "<B")[0],
        phase=read(machine, brain + 7, "<B")[0],
        offset=list(read(machine, brain + 0x34, "<3i")),
        decision=read(machine, brain + 0xE, "<h")[0],
        yaw=read(machine, R + 2, "<h")[0],
        actor_yaw=read(machine, read(machine, A + 0x30, "<I")[0] + 2, "<h")[0],
        angle=read(machine, brain + 2, "<h")[0],
        facing=read(machine, s["ActorFacingAngle"], "<i")[0],
        random=sum(e[0] == "rand" for e in events),
        actions=[e[1] for e in events if e[0] == "ChangeCurrentActorAction"],
        items=[e[1] & 255 for e in events if e[0] == "GetActorItemInput"],
        choices=[e[1] for e in events if e[0] == "ChooseActorCombatItem"],
        combos=[e[1:] for e in events if e[0] == "GetActorComboInput"],
    )
    return (
        values,
        snapshot(machine),
        get(machine, SEPARATE_MOTION, 28),
        get(machine, SEPARATE_ROTATION, 8),
        read(machine, s["PadCommands"], "<I"),
        machine.trapped,
    )


def check_random(machine, seed):
    for event in machine.events:
        if event[0] == "rand":
            if event[1] != seed:
                raise ValueError("trial combat RNG call order changed")
            seed, _ = next_random(seed)
    if read(machine, SEED, "<I")[0] != seed:
        raise ValueError("trial combat RNG state changed outside rand")


def check_controllers(machines):
    cases = heavy_cases() + blade_cases() + unarmed_cases()
    for mode in PROGRAMS:
        cases.append(
            base(
                mode=mode,
                phase=1,
                health=0,
                kind=0xF1 if mode == "blade" else 0x30,
                distance=3500 if mode == "heavy" else 2500,
                seed=2,
                wanted=dict(
                    held=0x8050 if mode == "blade" else 0x8000,
                    selected=0,
                    random=2,
                    choices=[3],
                    items=[],
                ),
            )
        )
        cases.append(
            base(
                mode=mode,
                phase=1,
                facing=300,
                player_held=0x40,
                wanted=dict(held=0, random=1, choices=[1], items=[], decision=555),
            )
        )
    cases.append(
        base(
            mode="unarmed",
            phase=1,
            distance=4500,
            difficulty=0,
            wanted=dict(held=0, random=0, choices=[2], items=[], phase=0, decision=1),
        )
    )
    counts = Counter()
    for source_row in cases:
        row = source_row.copy()
        # Main item-choice odds and their traps have no trial equivalent.
        # Keep the input states, but check the actual empty chooser instead.
        if "odds" in row:
            del row["odds"]
            row.pop("wanted", None)
        if row.get("trap") and row["trap"] != BLADE_GUARD_TRAP:
            del row["trap"]
            row["wanted"] = dict(held=0, random=2, decision=555, choices=[1], items=[])
        states = []
        for machine in machines:
            setup(machine, row)
            try:
                result = machine.call(PROGRAMS[row["mode"]])
            except unicorn.UcError as error:
                if (
                    error.errno != unicorn.UC_ERR_EXCEPTION
                    or not row.get("trap")
                    or not machine.trapped
                ):
                    raise ValueError(f"trial combat exception: {row}") from error
                result = 0
            else:
                if row.get("trap") or result != short(result):
                    raise ValueError("trial combat lost its trap or signed return")
            values = state(machine, result)
            for name, wanted in row.get("wanted", {}).items():
                if values[0][name] != wanted:
                    raise ValueError(
                        f"trial combat {name}: {values[0][name]} != {wanted}; {row}"
                    )
            check_random(machine, row["seed"])
            states.append((result, values))
        same(states, row)
        counts[row["mode"]] += 1
    return counts


def check_chooser(machines):
    rows = itertools.product(
        (-32768, -1, 0, 1, 2, 3, 32767), (-1, 0, 1, 2, 3), (0, 0xFFFFFFFF)
    )
    checked = 0
    for choices, difficulty, seed in rows:
        states = []
        for machine in machines:
            setup(machine, base(difficulty=difficulty, seed=seed))
            before = snapshot(machine)
            result = machine.call("ChooseActorCombatItem", choices)
            if result or machine.events != [("ChooseActorCombatItem", choices)]:
                raise ValueError(
                    "trial empty chooser returned input or called another body"
                )
            machine.events.clear()
            if snapshot(machine) != before:
                raise ValueError("trial empty chooser mutated owned state or RNG")
            states.append(state(machine, result))
        same(states, (choices, difficulty, seed))
        checked += 1
    return checked


def check_carried(machines):
    checked = 0
    programs = (
        "ThinkActorUnarmed",
        "ThinkActorBlade",
        "ThinkActorHeavy",
        "ThinkActorHeavy",
        "ThinkActorRanged",
        "ThinkActorBlade",
    )
    for category, separate in itertools.product(range(6), (False, True)):
        states = []
        for machine in machines:
            row = base(
                phase=1,
                weapon=category << 12,
                separate_brain=separate,
                delay=250,
                seed=3,
            )
            setup(machine, row)
            s = machine.symbols
            brain = read(machine, s["CurrentActorThinking"], "<I")[0]
            trace = []
            for tick in range(60):
                machine.events.clear()
                seed = read(machine, SEED, "<I")[0]
                phase = read(machine, s["ActorCombatPhase"], "<h")[0]
                write(machine, s["GameTick"], "<I", tick)
                write(machine, A + 0x7A, "<h", tick)
                write(machine, A + 5, "<B", 9 if tick % 13 == 0 else 0)
                write(machine, brain + 0x18, "<i", (1500, 2500, 3500, 5001)[tick // 15])
                write(machine, brain + 2, "<h", (-301, 0, 301)[tick % 3])
                write(machine, s["ActorFacingAngle"], "<i", (199, 500, 800)[tick % 3])
                result = machine.call("ThinkActorCombat")
                called = [e[0] for e in machine.events if e[0].startswith("ThinkActor")]
                if (
                    called != [programs[category]]
                    or read(machine, s["ActorCombatPhase"], "<h")[0]
                    != (phase + 0x6DB) & 4095
                ):
                    raise ValueError(
                        "trial carried combat lost dispatch or phase accumulation"
                    )
                check_random(machine, seed)
                write(machine, A + 0xF0, "<H", result & 65535)
                trace.append((result, state(machine, result)))
            states.append(trace)
        same(states, (category, separate, "carried combat"))
        checked += 60
    return checked


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    images = {}
    for target in ("trial.exe", MODULE):
        original = (ROOT / specs[target]["path"]).read_bytes()
        rebuilt = (ROOT / ".build" / target / "image.bin").read_bytes()
        if (
            hashlib.sha256(original).hexdigest() != specs[target]["sha256"]
            or original != rebuilt
        ):
            raise ValueError(f"rebuild the verified {target} before checking combat")
        images[target] = original, rebuilt
    symbols = bindings()
    for name, address in re.findall(
        r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
        (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
    ):
        value = int(address, 16)
        if symbols.setdefault(name, value) != value:
            raise ValueError(f"conflicting trial overlay reference: {name}")
    sources = independent_sources(symbols, MODULE)
    gp = int(specs[MODULE]["gp"], 0)
    machines = [
        CombatMachine(images["trial.exe"][i], images[MODULE][i], symbols, gp)
        for i in range(2)
    ]
    machines.append(
        CombatMachine(images["trial.exe"][0], images[MODULE][0], symbols, gp, sources)
    )
    counts = check_controllers(machines)
    counts["empty chooser"] = check_chooser(machines)
    counts["carried combat"] = check_carried(machines)
    print(
        f"trial combat: {sum(counts.values())} retail/rebuilt/independent-C cases; {dict(counts)}"
    )


if __name__ == "__main__":
    main()
