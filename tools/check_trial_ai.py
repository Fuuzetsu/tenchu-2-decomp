#!/usr/bin/env python3
"""Check the trial AI overlay with owned state and independently linked C.

Reuses the main AI row layout and ranged/dog edge cases. The actual trial RNG,
steering, item and combo helpers execute. Action, voice, controller acquisition
and file transport are supplied leaves; these are not ordinary-play records.
"""

from collections import Counter
import hashlib
import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_alert_programs import base, ATTACKS, WEAPON, TARGET
from check_actor_combat import ranged_dog_cases
from check_actor_idle import A, B, P, R, MINIMUM, next_random
from check_actor_setup import read, write
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_trial_engine import TrialMachine, bindings, independent_sources, same

MODULE = "trial/datamng.bin"
SEED = 0x800CBE38
REGIONS = (
    (A, 360),
    (B, 92),
    (P, 16),
    (R, 8),
    (TARGET, 408),
    (WEAPON, 36),
    (ATTACKS, 256),
)
LEAVES = (
    "ChangeCurrentActorAction",
    "PlayActorVoice",
    "GetPadInput",
    "LoadFile",
    "GetActorPatrolInput",
)
TRACE = ("GetActorMovementInput", "GetActorItemInput")
PROGRAMS = {
    "archer": "ThinkActorRanged",
    "dog": "ThinkActorDog",
    "look": "ThinkActorLookAround",
    "wander": "ThinkActorWander",
    "watch": "ThinkActorWatch",
    "investigate": "ThinkActorInvestigate",
    "flee": "ThinkActorFlee",
}


class AIMachine(TrialMachine):
    def __init__(self, image, module, symbols, gp, sources=None):
        super().__init__(image, symbols, gp)
        for address, code, entries in sources or ():
            self.load_source(address, code, entries)
            self.redirects.update(
                (original, address + offset) for original, offset in entries
            )
        put(self, 0x800CC2C8, module)
        self.module_state = module[0x800D9954 - 0x800CC2C8 :]
        self.events = []
        self.leaf_value = 0
        self.leaves = set(LEAVES)
        self.entries = {symbols[name]: name for name in (*LEAVES, *TRACE, "rand")}
        for address in self.entries.keys() | self.redirects.keys():
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        name = self.entries.get(address)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2)]
        if name == "rand":
            self.events.append((name, read(self, SEED, "<I")[0]))
            return
        if name == "GetActorPatrolInput":
            self.events.append((name, args[0]))
        elif name:
            self.events.append((name, *args))
        if name not in self.leaves:
            if address in self.redirects:
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])
            return
        for i, register in enumerate(
            [mips.UC_MIPS_REG_V1, *range(mips.UC_MIPS_REG_T0, mips.UC_MIPS_REG_T7 + 1)]
        ):
            cpu.reg_write(register, 0xABCD0000 + i)
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.leaf_value & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine, row):
    s = machine.symbols
    put(machine, s["ActorAlertTimer"] - 8, machine.module_state)
    for address, size in REGIONS:
        put(machine, address - 8, b"\x69" * 8 + bytes(size) + b"\x96" * 8)
    for name, pointer in (
        ("CurrentActor", A),
        ("CurrentActorThinking", B),
        ("CurrentActorPosition", P),
        ("CurrentActorMotion", A + 0x78),
        ("CurrentActorRotation", R),
        ("CurrentActorVelocity", A + 0x34),
        ("PlayerActor", TARGET),
        ("AttackDefinitions", ATTACKS),
    ):
        write(machine, s[name], "<I", pointer)
    write(machine, A, "<I2B", row["flags"], row["kind"], row["state"])
    write(machine, A + 8, "<2h", row["health"], row["max_health"])
    write(machine, A + 0x14, "<h", row["turn"])
    write(machine, A + 0x18, "<B", row["attack"])
    write(machine, A + 0x1A, "<B", row["selected"])
    write(machine, A + 0x2C, "<2I", P, R)
    write(machine, A + 0x150, "<20B", *row["stock"])
    write(machine, A + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    write(machine, A + 0xF0, "<3H", row["held"], row["previous"], row["padtime"])
    write(machine, A + 0xFC, "<7H", *row["history"])
    write(machine, R, "<4h", 0, row["yaw"], 0, -99)
    write(machine, P, "<4i", *row["position"], -1234)
    write(machine, A + 0x3C, "<4i", *row["home"], -2345)
    write(machine, A + 0x4C, "<4i", *row["target_position"], -3456)
    write(machine, A + 0x5C, "<I", TARGET)
    write(machine, TARGET, "<I", row["target_flags"])
    write(machine, TARGET + 5, "<B", row["target_state"])
    write(machine, TARGET + 0x2C, "<I", TARGET + 0x170)
    write(machine, TARGET + 0x170, "<4i", *row["target_position"], -4567)
    write(machine, A + 0x11C, "<I", WEAPON)
    write(machine, WEAPON, "<h", short(row["weapon"]))
    write(machine, ATTACKS + row["attack"] * 16 + 4, "<B", row["combo_frame"])
    write(
        machine,
        B + 2,
        "<h4B2h",
        row["angle"],
        row["delay"],
        row["return_delay"],
        int(row["roaming"]),
        row["phase"],
        row["elapsed"],
        row["remembered"],
    )
    write(machine, B + 0xC, "<2hH", row["bearing"], -123, row["material"])
    write(machine, B + 0x18, "<2i", row["distance"], row["height"])
    write(
        machine,
        B + 0x24,
        "<2iI",
        0 if row["left"] else MINIMUM,
        0 if row["right"] else MINIMUM,
        row["forced"],
    )
    write(machine, B + 0x34, "<4i", *row["offset"], -5678)
    for name, fmt, value in (
        ("ActorThinkingFlags", "<I", row["cached"]),
        ("ActorFacingAngle", "<i", row["facing"]),
        ("GameDifficulty", "<h", row["difficulty"]),
        ("ActorVisibility", "<h", row["visibility"]),
        ("ActorCombatPhase", "<h", row["rotation_phase"]),
        ("GameTick", "<I", row["tick"]),
        ("ConcealmentMode", "<i", 0),
        ("ActorAlertTimer", "<h", 0),
    ):
        write(machine, s[name], fmt, value)
    write(
        machine,
        s["ActorNoticePosition"],
        "<4i",
        *(row["shared"] or [0, 0, 0]),
        int(row["shared"] is not None),
    )
    write(machine, SEED, "<I", row["seed"])
    machine.events.clear()
    machine.sqrt_inputs.clear()


def snapshot(machine):
    for address, size in REGIONS:
        if (
            get(machine, address - 8, 8) != b"\x69" * 8
            or get(machine, address + size, 8) != b"\x96" * 8
        ):
            raise ValueError(f"trial AI crossed an owned buffer at {address:#x}")
    return (
        [get(machine, address - 8, size + 16) for address, size in REGIONS],
        get(machine, 0x800D9954, len(machine.module_state)),
        read(machine, SEED, "<I"),
        machine.events[:],
        machine.sqrt_inputs[:],
    )


def actual(machine, result):
    s = machine.symbols
    return dict(
        held=result & 65535,
        selected=read(machine, A + 0x1A, "<B")[0],
        delay=read(machine, B + 4, "<B")[0],
        return_delay=read(machine, B + 5, "<B")[0],
        phase=read(machine, B + 7, "<B")[0],
        elapsed=read(machine, B + 8, "<h")[0],
        forced=read(machine, B + 0x2C, "<I")[0],
        visibility=read(machine, s["ActorVisibility"], "<h")[0],
        seed=read(machine, SEED, "<I")[0],
        random=sum(e[0] == "rand" for e in machine.events),
        angle=read(machine, B + 2, "<h")[0],
        yaw=read(machine, R + 2, "<h")[0],
        decision=read(machine, B + 0xE, "<h")[0],
        voices=[
            short(event[2]) for event in machine.events if event[0] == "PlayActorVoice"
        ],
        steers=[
            tuple(signed(value) for value in event[1:])
            for event in machine.events
            if event[0] == "GetActorMovementInput"
        ],
        items=[
            event[1] & 255
            for event in machine.events
            if event[0] == "GetActorItemInput"
        ],
    )


def check_programs(machines):
    cases = [row for row in ranged_dog_cases() if row["mode"] in ("archer", "dog")]
    cases += [
        base(mode=mode, phase=phase, delay=delay, seed=seed, angle=angle, forced=forced)
        for mode, phase, delay, seed, angle, forced in itertools.product(
            ("look", "wander", "watch", "investigate", "flee"),
            (0, 1, 3),
            (0, 1, 255),
            (0, 3),
            (-201, 201),
            (0, 0x200010),
        )
    ]
    counts = Counter()
    for row in cases:
        states = []
        for machine in machines:
            initialize(machine, row)
            result = machine.call(PROGRAMS[row["mode"]])
            values = actual(machine, result)
            for name, wanted in row.get("wanted", {}).items():
                if values[name] != wanted:
                    raise ValueError(
                        f"trial {row['mode']} {name}: {values[name]} != {wanted}; {row}"
                    )
            states.append((result, snapshot(machine)))
        same(states, row)
        counts[row["mode"]] += 1
    return counts


def check_assignment(machines):
    codes = [0, 1, 2] + [
        idle | notice | combat | lost
        for idle, notice, combat, lost in itertools.product(
            (3, 4, 5, 6, 8),
            (0x10, 0x20),
            (0x100, 0x200, 0x300, 0x400, 0x500),
            (0x1000, 0x2000),
        )
    ]
    checked = 0
    for code, difficulty, map_id in itertools.product(codes, (1, 3), (0, 2, 18)):
        states = []
        for machine in machines:
            initialize(machine, base(difficulty=difficulty))
            table = dict(
                read(
                    machine,
                    machine.symbols["ActorThinkingRegistrations"] + i * 8,
                    "<h2xI",
                )
                for i in range(17)
            )
            write(machine, machine.symbols["CurrentMap"], "<h", map_id)
            put(machine, B, b"\x71" * 92)
            before = bytearray(get(machine, B, 92))
            if code < 3:
                struct.pack_into("<I", before, 0x4C, table[code])
            else:
                struct.pack_into(
                    "<4I",
                    before,
                    0x4C,
                    *(table[code & (15 << (i * 4))] for i in range(4)),
                )
            result = machine.call("SetupActorThinking", B, code)
            if (
                result != (0 if code < 3 else 16)
                or get(machine, B, 92) != before
                or machine.events
            ):
                raise ValueError(
                    f"trial AI assignment changed slots or applied a main-map override: {code:#x}"
                )
            states.append(snapshot(machine))
        same(states, (code, difficulty, map_id))
        checked += 1
    for name in (
        "IgnoreActorInput",
        "ThinkActorStationary",
        "ThinkActorSleep",
        "ThinkActorApproach",
        "ThinkActorGuardHome",
        "ThinkActorFlank",
    ):
        for machine in machines:
            initialize(machine, base())
            before = snapshot(machine)
            if machine.call(name) != 0 or snapshot(machine) != before:
                raise ValueError(f"trial no-input entry changed state: {name}")
        checked += 1
    return checked


def check_alerts(machines):
    checked = 0
    for difficulty, cause in itertools.product(
        (1, 2, 3), (-32768, -32767, -1, 0, 1, 2, 3, 32767)
    ):
        states = []
        for machine in machines:
            initialize(machine, base(difficulty=difficulty))
            duration = read(
                machine,
                machine.symbols["ActorAlertDurations"] + (difficulty - 1) * 2,
                "<h",
            )[0]
            expected = short(
                -cause
                if cause < 0
                else duration >> 1
                if cause == 1
                else duration * 3 >> 2
                if cause == 2
                else duration
            )
            machine.call("SetActorAlertPosition", cause, P)
            if read(machine, machine.symbols["ActorAlertTimer"], "<h")[
                0
            ] != expected or read(
                machine, machine.symbols["ActorNoticePosition"], "<4i"
            ) != (*base()["position"], 1):
                raise ValueError("trial alert duration or notice-vector copy changed")
            states.append(snapshot(machine))
        same(states, (difficulty, cause))
        checked += 1
    for difficulty, duration in enumerate((600, 450, 300), 1):
        for machine in machines:
            initialize(machine, base(difficulty=difficulty))
            machine.call("AlertActorDamage")
            if read(machine, machine.symbols["ActorAlertTimer"], "<h")[0] != duration:
                raise ValueError("trial damage alert lost its relocated initializer")
        checked += 1
    for distance, expected in (
        (0x7FFFFFFF, -32768),
        (-24001, -2),
        (-24000, 0),
        (-1, 0),
        (0, -1),
        (1, 99),
        (12000, 50),
        (23999, -32768),
        (24000, -32768),
    ):
        for machine in machines:
            if machine.call("GetActorRadarValue", 24000, distance) != expected:
                raise ValueError("trial radar sentinel or integer percentage changed")
        checked += 1
    return checked


def check_patrol(machines):
    cases = []
    for kind, mission, forced, health, flags in itertools.product(
        (0x10, 0x11, 0x12, 0x30),
        (3, 4, 0x14),
        (0, 0x200001),
        (-1, 0, 1),
        (0, 0x40),
    ):
        cases.append(
            base(
                kind=kind,
                mission=mission,
                forced=forced,
                health=health,
                flags=flags,
                target_position=[0, 0, 0],
                wanted=dict(
                    held=0 if forced else 0x8123,
                    routes=0 if forced else 1,
                    actions=[0x701] if not forced and flags and health > 0 else [],
                ),
            )
        )
    for alias, angle in itertools.product(
        (False, True), (-301, -300, -299, 0, 299, 300, 301)
    ):
        cases.append(
            base(
                kind=0x10,
                mission=0x14,
                escort=2,
                alias=alias,
                angle=angle,
                yaw=-angle if alias else 0,
                target_position=[0, 0, -1000],
                forced=0x200001,
                wanted=dict(
                    held=0x20 if angle > 300 else 0x80 if angle < -300 else 0,
                    routes=0,
                    stored_angle=angle if alias else 0,
                    angle=angle,
                ),
            )
        )
    for kind, alert, tick, held, seed in itertools.product(
        (0x10, 0x11),
        (-32768, -1, 1),
        (0, 29, 30, 31, 0xFFFFFFE2, 0xFFFFFFFF),
        (0, 0x20, 0x8123),
        (0, 3),
    ):
        expired = signed(tick) % 30 == 0
        draws = kind == 0x10 and expired and not held & 0xA0
        next_seed, random = next_random(seed)
        expected = 0
        if draws:
            expected = 0x80 if random & 1 else 0x20
        elif kind == 0x10 and not expired and held & 0xA0:
            expected = held
        cases.append(
            base(
                kind=kind,
                mission=4,
                alert=alert,
                tick=tick,
                held=held,
                seed=seed,
                forced=0x200001,
                wanted=dict(
                    held=expected,
                    routes=0,
                    random=int(draws),
                    seed=next_seed if draws else seed,
                    voices=[],
                ),
            )
        )
    for kind, tick, (x, z) in itertools.product(
        (0x10, 0x11),
        (119, 120),
        ((8000, 0), (8001, 0), (-8001, 0), (0, 8001), (0, -8001), (65536, 0)),
    ):
        far = (x, z) != (8000, 0)
        wanted = dict(
            routes=0,
            voices=[8] if far and kind == 0x11 and tick == 120 else [],
            steers=[(x - 100, z - 200)]
            if far and kind == 0x10
            else [(x, z)]
            if not far and kind == 0x11
            else [],
        )
        if kind == 0x10 and not far or kind == 0x11 and far:
            wanted["held"] = 0
        cases.append(
            base(
                kind=kind,
                mission=4,
                tick=tick,
                target_position=[x, 0, z],
                cached_position=[100, 0, 200],
                forced=0x200001,
                wanted=wanted,
            )
        )
    for height, (x, z) in itertools.product(
        (MINIMUM, -5001, -5000, 5000, 5001), ((0, -1000), (1000, 0))
    ):
        cases.append(
            base(
                kind=0x11,
                height=height,
                target_position=[x, 0, z],
                forced=0x200001,
                wanted=dict(
                    routes=0,
                    held=0x80 if x else 0 if height in (-5001, 5001) else 0x10,
                    steers=[(x, z)],
                ),
            )
        )
    for distance in (748, 750, 752, 1000):
        cases.append(base(kind=0x11, target_position=[0, 0, -distance]))
    for row in cases:
        states = []
        row["position"] = [0, 0, 0]
        for machine in machines:
            initialize(machine, row)
            s = machine.symbols
            write(machine, s["TrialMissionFlags"], "<H", row.get("mission", 0))
            write(machine, s["TrialProtectionPhase"], "<h", row.get("escort", 0))
            write(machine, s["ActorAlertTimer"], "<h", row.get("alert", 0))
            if row.get("alias"):
                put(machine, A + 0x94, get(machine, B, 92))
                write(machine, s["CurrentActorThinking"], "<I", A + 0x94)
            if "cached_position" in row:
                write(machine, TARGET + 0x180, "<4i", *row["cached_position"], -87)
                write(machine, s["CurrentActorPosition"], "<I", TARGET + 0x180)
            machine.leaf_value = 0x8123
            result = machine.call("ThinkActorPatrol")
            values = actual(machine, result)
            values.update(
                routes=sum(e[0] == "GetActorPatrolInput" for e in machine.events),
                actions=[
                    e[1] for e in machine.events if e[0] == "ChangeCurrentActorAction"
                ],
                stored_angle=read(machine, A + 0x96, "<h")[0],
                angle=read(machine, A + 0x96 if row.get("alias") else B + 2, "<h")[0],
            )
            for name, wanted in row.get("wanted", {}).items():
                if values[name] != wanted:
                    raise ValueError(
                        f"trial patrol {name}: {values[name]} != {wanted}; {row}"
                    )
            x, _, z = row["target_position"]
            if (
                result != short(result)
                or machine.sqrt_inputs != [(x * x + z * z) & 0xFFFFFFFF]
                or any(
                    e != ("GetActorPatrolInput", A)
                    for e in machine.events
                    if e[0] == "GetActorPatrolInput"
                )
            ):
                raise ValueError(
                    "trial patrol lost signed input, unconditional distance or actor handoff"
                )
            states.append((result, snapshot(machine)))
        same(states, row)
    return len(cases)


def check_carried(machines):
    states = []
    for machine in machines:
        initialize(machine, base(phase=0, turn=32))
        trace = []
        for tick in range(420):
            result = machine.call("ThinkActorLookAround")
            write(machine, A + 0xF0, "<H", result & 65535)
            write(machine, machine.symbols["GameTick"], "<I", tick + 1)
            trace.append((result, snapshot(machine)))
        if not any(event[0] == "rand" for event in machine.events):
            raise ValueError("carried trial sentry never advanced RNG")
        states.append(trace)
    same(states, "carried sentry input and RNG")
    # Check that the first turn really consumed the retail LCG twice.
    seed, _ = next_random(0)
    seed, _ = next_random(seed)
    if states[0][0][1][2] != (seed,):
        raise ValueError("trial sentry RNG seed binding differs")
    return 420


def check_handoffs(machines):
    checked = 0
    for port, value in itertools.product((1, 2), (0, 0x1234, 0x8000, 0xFFFF)):
        states = []
        for machine in machines:
            initialize(machine, base())
            machine.leaf_value = value
            before = [get(machine, address, size) for address, size in REGIONS]
            result = machine.call(f"ReadCurrentActorPad{port}")
            if result != short(value) or machine.events != [
                ("GetPadInput", A + 0xF0, port - 1)
            ]:
                raise ValueError(
                    "trial controller wrapper changed its port or signed input"
                )
            if before != [get(machine, address, size) for address, size in REGIONS]:
                raise ValueError("trial controller wrapper changed owned records")
            states.append(snapshot(machine))
        same(states, (port, value))
        checked += 1
    for pointer in (0, ATTACKS, ATTACKS + 16):
        states = []
        for machine in machines:
            initialize(machine, base())
            machine.leaf_value = pointer
            machine.call("InitMissionEquipment")
            path = machine.symbols["MissionAttackTablePath"]
            if (
                len(machine.events) != 1
                or machine.events[0][:2] != ("LoadFile", path)
                or read(machine, machine.symbols["AttackDefinitions"], "<I")[0]
                != pointer
            ):
                raise ValueError("trial equipment loader lost the file result or path")
            # LoadFile takes only A0; the caller's unused A1 is not part of its ABI.
            machine.events[0] = machine.events[0][:2]
            states.append(snapshot(machine))
        same(states, pointer)
        checked += 1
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
            raise ValueError(f"rebuild the verified {target} before checking AI")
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
        AIMachine(images["trial.exe"][i], images[MODULE][i], symbols, gp)
        for i in range(2)
    ]
    machines.append(
        AIMachine(images["trial.exe"][0], images[MODULE][0], symbols, gp, sources)
    )
    counts = check_programs(machines)
    counts["assignment/stubs"] = check_assignment(machines)
    counts["alerts/radar"] = check_alerts(machines)
    counts["escort/patrol"] = check_patrol(machines)
    counts["carried sentry"] = check_carried(machines)
    counts["controller/file handoff"] = check_handoffs(machines)
    print(
        f"trial AI: {sum(counts.values())} retail/rebuilt/independent-C cases; {dict(counts)}"
    )


if __name__ == "__main__":
    main()
