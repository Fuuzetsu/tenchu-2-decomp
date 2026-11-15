#!/usr/bin/env python3
"""Check the complete AI dispatcher and replay the existing JP AI records.

Entry and behavior records retain their original fragment boundaries. Runtime
records execute four actors' complete AI updates over saved world inputs, with
controller reads and action/voice requests supplied as in the existing oracle.
Terrain and AI helpers run directly, using the shared bounded SDK math hooks.
These instruction records do not establish ordinary-play equivalence.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from check_actor_actions import (
    CHANGE,
    CURRENT,
    MOTION_GLOBAL,
    POSITION_GLOBAL,
    ROTATION_GLOBAL,
    VELOCITY_GLOBAL,
)
from check_actor_alert_programs import ATTACKS, ATTACK_POINTER, TICK, VOICE
from check_actor_idle import (
    A,
    P,
    R,
    ALERT,
    BRAIN_GLOBAL,
    FACING,
    FLAGS,
    SCRIPT,
    NOTICE,
    VISIBILITY,
    next_random,
)
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import read, write
from check_actor_thinking import (
    ASSIGN,
    DIFFICULTY,
    SEED,
    ThinkingMachine,
    registrations,
)
from check_geometry import ROOT, RETURN, short, signed
from check_graphics import get, put
from check_terrain_height import NORMAL, HeightMachine
from disc import File, volume_files

ENTRY, PERCEPTION, FORCED, AFTER_BEHAVIOR = (
    0x8002FCE4,
    0x80030524,
    0x8003113C,
    0x80031124,
)
RADAR, NEAREST, SPOTTER = 0x8008E824, 0x8008E838, 0x8008E820
MAP_ID, PLAYER, SEQUENCE = 0x8008E9C2, 0x8008E9C4, 0x8008E9BC
PHASE, CORPSE, RANGES, DETECTIONS = 0x8008E85A, 0x8008E858, 0x800C4B78, 0x800107E8
ACTOR_COUNT, ACTORS, PAD, READPAD = 0x8008E7D6, 0x800C2F58, 0x80016390, 0x80016290
SIGHT, FIND, SAMPLE = 0x80031748, 0x8001C4C8, 0x8003A2AC
B, T, CALLBACK, ROUTE, WEAPON = (
    0x801D0000,
    0x801D8000,
    0x801F1000,
    0x801E2000,
    0x801E0000,
)
CALLBACKS = {
    CALLBACK: "idle",
    CALLBACK + 16: "suspicious",
    CALLBACK + 32: "combat",
    CALLBACK + 48: "search",
    0x8003292C: "victory",
    0x80033394: "corpses",
    0x800346F0: "confusion",
}
MINIMUM = -0x80000000
STATUS_FRAGMENTS = {
    "advance": (0x8003028C, 0x800302B4),
    "visibility": (PERCEPTION, 0x800305EC),
}
GUARD_TRAP = 0x80030F14


class InputMachine(ThinkingMachine):
    normal = HeightMachine.normal

    def call(self, address, *arguments, instruction_limit=2000000):
        return super().call(address, *arguments, instruction_limit=instruction_limit)

    def __init__(self, image):
        super().__init__(image)
        self.mode = "entry"
        self.row = {}
        self.calls = []
        self.stops = set()
        self.current_index = 0
        self.trap = None
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMAL, end=NORMAL + 0xF0
        )
        for address in (
            CHANGE,
            VOICE,
            READPAD,
            SIGHT,
            FIND,
            SAMPLE,
            *CALLBACKS,
            PERCEPTION,
            FORCED,
            AFTER_BEHAVIOR,
            *(end for _, end in STATUS_FRAGMENTS.values()),
            GUARD_TRAP,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def supply(self, value):
        self.cpu.reg_write(mips.UC_MIPS_REG_V0, value & 0xFFFFFFFF)
        self.cpu.reg_write(mips.UC_MIPS_REG_PC, self.cpu.reg_read(mips.UC_MIPS_REG_RA))

    def boundary(self, cpu, address, size, data):
        if address == GUARD_TRAP:
            self.trap = address
            return
        if address in self.stops:
            cpu.emu_stop()
            return
        first, second = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if address == CHANGE:
            if short(second) != 1:
                raise ValueError("AI requested an unexpected action speed mode")
            call = ["action"]
            if self.mode == "runtime":
                call.append(self.current_index)
            self.calls.append([*call, first & 65535])
            value = (
                cpu.reg_read(mips.UC_MIPS_REG_V0)
                if self.mode == "entry"
                else 0
                if self.row.get("changed", False)
                else -1
            )
            self.supply(value)
        elif address == VOICE:
            call = ["voice"]
            if self.mode == "runtime":
                call.append(read(self, first + 4, "<B")[0])
            elif first != A:
                raise ValueError("AI voice used an unexpected actor")
            self.calls.append([*call, second & 255])
            self.supply(cpu.reg_read(mips.UC_MIPS_REG_V0))
        elif address == READPAD:
            self.supply(self.row["controllers"][second])
        elif self.mode in ("entry", "owned"):
            if address in CALLBACKS:
                self.calls.append([CALLBACKS[address]])
                if "callback_flags" in self.row:
                    write(self, FLAGS, "<I", self.row["callback_flags"])
                self.supply(self.row["routine_held"])
            elif address == SIGHT:
                self.calls.append(["sight"])
                write(self, A + 0x96, "<h", self.row["next_angle"])
                write(self, A + 0xAC, "<i", self.row["next_distance"])
                self.supply(self.row["next_visibility"])
            elif address == FIND:
                self.calls.append(["nearest", signed(second)])
                self.supply([0, A, B, T][self.row["nearest_target"]])
            elif address == SAMPLE:
                self.calls.append(["sample", first])
                self.supply(cpu.reg_read(mips.UC_MIPS_REG_V0))

    def fragment(self, start):
        cpu = self.cpu
        cpu.reg_write(mips.UC_MIPS_REG_SP, 0x801FF000)
        cpu.reg_write(mips.UC_MIPS_REG_GP, 0x8008E464)
        cpu.reg_write(mips.UC_MIPS_REG_RA, RETURN)
        cpu.emu_start(start, RETURN, count=100000)
        pc = cpu.reg_read(mips.UC_MIPS_REG_PC)
        if pc not in self.stops | {RETURN}:
            raise ValueError(f"AI fragment instruction budget exceeded at {pc:#x}")
        return pc


def context(machine, actor, position, rotation):
    for address, pointer in (
        (CURRENT, actor),
        (POSITION_GLOBAL, position),
        (MOTION_GLOBAL, actor + 0x78),
        (ROTATION_GLOBAL, rotation),
        (VELOCITY_GLOBAL, actor + 0x34),
        (BRAIN_GLOBAL, actor + 0x94),
        (actor + 0x2C, position),
        (actor + 0x30, rotation),
    ):
        write(machine, address, "<I", pointer)


def begin(machine, row):
    machine.row = row
    machine.calls.clear()
    machine.random.clear()
    machine.trap = None


def assert_record(actual, expected, label):
    if actual != expected:
        differences = {
            key: (actual.get(key), expected.get(key))
            for key in actual.keys() | expected.keys()
            if actual.get(key) != expected.get(key)
        }
        raise ValueError(f"{label}: {differences}")


def observation(machine):
    return dict(
        seed=read(machine, SEED, "<I")[0],
        random=len(machine.random),
        calls=machine.calls[:],
    )


def terrain_state(machine, ids):
    return dict(
        current=ids[read(machine, TERRAIN + 12, "<I")[0]],
        last=ids[read(machine, TERRAIN + 8, "<I")[0]],
        material=read(machine, TERRAIN + 16, "<H")[0],
        index=read(machine, TERRAIN + 24, "<H")[0],
    )


def entry_setup(machine, row):
    for address in (A, B, T):
        put(machine, address, bytes(0x200))
    context(machine, A, P, R)
    write(machine, A, "<I2B", row["flags"], row["kind"], row["state"])
    write(machine, A + 8, "<2h", row["health"], row["max_health"])
    write(machine, A + 0x78, "<h2xh", row["action"], row["loops"])
    write(machine, A + 0x5C, "<I", [0, A, B, T][row["target"]])
    write(machine, A + 0x152, "<B", row["stock"])
    write(machine, A + 0x1A, "<B", row["selected"])
    write(machine, A + 0xE0, "<2I", CALLBACK, CALLBACK if row["has_suspicious"] else 0)
    write(machine, PLAYER, "<I", A if row["is_player"] else B)
    write(machine, B + 8, "<h", row["player_health"])
    write(machine, T + 4, "<B", row["candidate_kind"])
    write(machine, B + 0x2C, "<I", B + 0x170)
    write(machine, T + 0x2C, "<I", T + 0x170)
    write(machine, P, "<4i", *row["position"], 0)
    write(machine, B + 0x170, "<4i", *row["player_position"], 0)
    write(machine, A + 0x94, "<2h", row["slot"], row["angle"])
    write(machine, A + 0xAC, "<i", row["distance"])
    write(machine, A + 0xC0, "<I", row["forced"])
    write(machine, A + 0x98, "<4B", *row["timers"])
    write(machine, A + 0x9C, "<h", row["elapsed"])
    write(machine, A + 0xC8, "<4i", *row["memory"], 0)
    write(machine, A + 0xF0, "<3H", row["held"], row["previous"], row["padtime"])
    write(machine, A + 0xFC, "<7H", *row["history"])
    write(machine, TICK, "<I", row["tick"])
    write(machine, MAP_ID, "<h", row["map"])
    write(machine, DIFFICULTY, "<h", 2)
    write(machine, ALERT, "<h", row["alert"])
    write(machine, RADAR, "<2i", row["radar"], row["previous_radar"])
    write(machine, NEAREST, "<i", row["nearest"])
    write(machine, FLAGS + 10, "<H", row["player_held"])
    write(machine, PHASE, "<h", row["phase"])
    write(machine, NOTICE, "<4i", *row["shared"], int(row["valid"]))
    write(machine, VISIBILITY, "<h", row["visibility"])
    write(machine, SEED, "<I", row["seed"])
    begin(machine, row)


def entry_state(machine, pc):
    perception = pc == PERCEPTION
    result = machine.cpu.reg_read(
        mips.UC_MIPS_REG_S1 if perception else mips.UC_MIPS_REG_V0
    )
    return dict(
        perception=perception,
        result=signed(result) if perception else result & 65535,
        flags=read(machine, A, "<I")[0],
        cached=read(machine, FLAGS, "<I")[0],
        target=[0, A, B, T].index(read(machine, A + 0x5C, "<I")[0]),
        selected=read(machine, A + 0x1A, "<B")[0],
        alert=read(machine, ALERT, "<h")[0],
        shared=list(read(machine, NOTICE, "<3i")),
        valid=bool(read(machine, NOTICE + 12, "<I")[0]),
        radar=read(machine, RADAR, "<i")[0],
        previous_radar=read(machine, RADAR + 4, "<i")[0],
        nearest=read(machine, NEAREST, "<i")[0],
        player_held=read(machine, FLAGS + 10, "<H")[0],
        phase=read(machine, PHASE, "<h")[0],
        angle=read(machine, A + 0x96, "<h")[0],
        distance=read(machine, A + 0xAC, "<i")[0],
        visibility=read(machine, VISIBILITY, "<h")[0],
        forced=read(machine, A + 0xC0, "<I")[0],
        timers=list(read(machine, A + 0x98, "<4B")),
        elapsed=read(machine, A + 0x9C, "<h")[0],
        memory=list(read(machine, A + 0xC8, "<3i")),
        pad=list(read(machine, A + 0xF0, "<3H")),
        history=list(read(machine, A + 0xFC, "<7H")),
        **observation(machine),
    )


def base():
    return dict(
        kind=0x30,
        state=1,
        flags=0x12,
        health=100,
        max_health=100,
        loops=1,
        action=0x100,
        is_player=False,
        player_health=100,
        target=2,
        candidate_kind=0x30,
        slot=0,
        tick=10,
        map=1,
        has_suspicious=True,
        stock=0,
        selected=7,
        seed=0,
        position=[10000, 0, 20000],
        player_position=[10000, 0, 16000],
        alert=0,
        valid=True,
        shared=[111, 222, 333],
        nearest=10000,
        radar=50,
        previous_radar=49,
        player_held=0,
        phase=17,
        angle=0,
        distance=4000,
        visibility=0,
        forced=0,
        timers=[3, 4, 5, 6],
        elapsed=7,
        memory=[11, 22, 33],
        held=0,
        previous=0,
        padtime=0,
        history=[0] * 7,
        routine_held=0,
        next_angle=0,
        next_distance=4000,
        next_visibility=0,
        nearest_target=0,
        script=0,
        sequence=4,
        detections=0,
        facing=0,
        floor=0,
        rear_floor=0,
        material=0,
        rear_material=0,
        terrain_floor=0,
        wanted={},
    )


def owned_cases():
    cases = []
    for held, ticks in itertools.product(
        (0, 0x10, 0x20, 0x80, 0xA0, 0x8000, 0xFFFF),
        (0, 1, 2, 32767, 32768, 32769, 65535),
    ):
        forced = held << 16 | ticks
        next_force, seed, draws = forced, 0, 0
        if forced:
            remaining = short(ticks - 1)
            if remaining:
                next_force = (held << 16 | remaining) & 0xFFFFFFFF
            elif held & 0xA0:
                seed, random = next_random(0)
                draws = 1
                next_force = 0x100000 | ((random % 3 + 1) * 30)
            else:
                next_force = 0
        cases.append(
            dict(
                forced=forced,
                wanted=dict(result=held, forced=next_force, seed=seed, random=draws),
            )
        )
    for alert in (-32768, -2, -1, 0, 1, 2, 32767):
        after = short(alert - 1) if alert else 0
        clear = after < 0
        cases.append(
            dict(
                is_player=True,
                flags=0,
                has_suspicious=False,
                alert=alert,
                routine_held=0x8000,
                wanted=dict(
                    result=0x8000,
                    alert=0 if clear else after,
                    valid=not clear,
                    previous_radar=50,
                    nearest=0x7FFFFFFF,
                    player_held=0x8000,
                    phase=0,
                ),
            )
        )
    for flags, state, health in (
        (0x12, 1, -1),
        (2, 1, -1),
        (0x12, 10, 0),
        (0x12, 11, 0),
    ):
        cases.append(
            dict(
                flags=flags,
                state=state,
                health=health,
                routine_held=0xFFFF,
                callback_flags=0x12345678,
                forced=0x200010,
                wanted=dict(
                    flags=flags,
                    result=0xFFFF if health < 0 and flags & 0x10 else 0,
                    forced=0x200010 if health < 0 else 0,
                ),
            )
        )
    for flags in (0x10, 0x11, 0x12, 0x13):
        cases.append(
            dict(
                flags=flags,
                callback_flags=flags | 0x1000000,
                wanted=dict(flags=flags | 0x1000000),
            )
        )
    for front, rear, water in itertools.product(
        (0, 0x100, 0x200, 0x300, 0x400, 0x800), repeat=3
    ):
        if water not in (0, 0x200):
            continue
        held = 0xC050
        if water:
            held &= 0xBFFF
        else:
            if front & 0x700:
                held &= 0xBFEF
            if rear & 0x700:
                held &= 0xBFBF
        cases.append(
            dict(
                flags=0x13 | (0x2000 if water else 0),
                material=front,
                rear_material=rear,
                routine_held=0xC050,
                wanted=dict(result=held, forced=0),
            )
        )
    for height in (
        MINIMUM,
        -5001,
        -5000,
        -2000,
        -1999,
        -801,
        -800,
        0,
        2000,
        2001,
        4999,
        5000,
        5001,
    ):
        for target_y in (0, 10000):
            jump = -2000 < height < -800 or 2000 < height < 5000 and height < target_y
            held = 0x4010 if jump else 0x10
            if height != MINIMUM and abs(height) > 5000:
                held = 0
            cases.append(
                dict(
                    flags=0x13,
                    floor=height,
                    routine_held=0x10,
                    position=[10000, 20000, 20000],
                    player_position=[10000, target_y, 16000],
                    wanted=dict(result=held, forced=0x10000F if jump else 0),
                )
            )
    for held, flags in itertools.product((0, 0x4000), (0x13, 0x1013)):
        cases.append(
            dict(
                flags=flags,
                held=held,
                floor=-1000,
                routine_held=0x10,
                wanted=dict(
                    result=0x10 if held or flags & 0x1000 else 0x4010, forced=0x10000F
                ),
            )
        )
    for floor, target, y in itertools.product((MINIMUM, 0), (0, 2), (-1, 0, 1)):
        cases.append(
            dict(
                state=4,
                terrain_floor=floor,
                target=target,
                player_position=[10000, y, 16000],
                routine_held=0x8000,
                forced=0x200002,
                wanted=dict(
                    result=0x40 if floor != MINIMUM and target and y < 0 else 0x10,
                    forced=0x200001,
                ),
            )
        )
    for kind, script, sequence in itertools.product(
        (0, 0x10, 0x30, 0x6A, 0x70, 0xE0, 0xF0), (0, 2, 3), (4, 200)
    ):
        local = 0x6A <= kind <= 0x6E or kind & 0xF0 == 0x10
        visible = 1 if local or script < 2 or script < 3 and kind & 0xE0 == 0xE0 else -2
        detected = (
            visible == 1
            and kind & 0xF0 not in (0, 0x10, 0x70, 0xE0, 0xF0)
            and not script
            and sequence != 200
        )
        cases.append(
            dict(
                flags=0x10,
                kind=kind,
                script=script,
                sequence=sequence,
                action=0x70C,
                next_visibility=1,
                detections=255,
                wanted=dict(
                    flags=0x12 if visible == 1 else 0x10,
                    visibility=visible,
                    detections=0 if detected else 255,
                    spotter=A if detected else 0,
                ),
            )
        )
    for tick, target, candidate in itertools.product(
        (0, 1, 31, 32), (0, 2, 3), (0, 2, 3)
    ):
        changed = tick == 1 and candidate != target and candidate == 3
        forgotten = tick == 1 and candidate == 0 and target != 0
        wanted = dict(
            target=3 if changed else 0 if forgotten else target,
            memory=[0, 0, 0] if changed or forgotten else [11, 22, 33],
        )
        cases.append(
            dict(
                kind=0x6A,
                flags=0x10,
                target=target,
                nearest_target=candidate,
                tick=tick,
                wanted=wanted,
            )
        )
    return cases


def owned(machines):
    count = 0
    for values in owned_cases():
        row = base() | values
        states = []
        for machine in machines:
            machine.mode = "owned"
            machine.stops.clear()
            entry_setup(machine, row)
            write(machine, A + 0x14, "<h", 32)
            if row["flags"] & 0x10:
                write(machine, A + 0xE0, "<4I", *(CALLBACK + i * 16 for i in range(4)))
            write(machine, A + 0xB0, "<4i", row["floor"], row["rear_floor"], 0, 0)
            write(machine, A + 0xA4, "<4H", row["material"], row["rear_material"], 0, 0)
            write(machine, A + 0x10C, "<i", row["terrain_floor"])
            write(machine, SCRIPT, "<i", row["script"])
            write(machine, SEQUENCE, "<h", row["sequence"])
            write(machine, DETECTIONS, "<B", row["detections"])
            write(machine, SPOTTER, "<I", 0)
            write(machine, FACING, "<i", row["facing"])
            write(machine, RANGES, "<i", 10000)
            result = machine.checked_call(ENTRY)
            actual = entry_state(machine, RETURN) | dict(
                detections=read(machine, DETECTIONS, "<B")[0],
                spotter=read(machine, SPOTTER, "<I")[0],
            )
            if result != short(actual["result"]):
                raise ValueError("dispatcher return did not sign-extend its halfword")
            assert_record(
                {key: actual[key] for key in row["wanted"]},
                row["wanted"],
                f"owned {count}: {values}",
            )
            states.append((actual, get(machine, A, 0x200), get(machine, NOTICE, 16)))
        if states[0] != states[1]:
            raise ValueError(f"original/rebuilt full AI state differs: {row}")
        count += 1
    for machine in machines:
        entry_setup(machine, base())
        write(machine, A + 0xE8, "<I", CALLBACK + 32)
        write(machine, B + 0x78, "<h", 0x803)
        write(machine, DIFFICULTY, "<h", -1)
        try:
            machine.checked_call(ENTRY)
        except unicorn.UcError as error:
            if error.errno != unicorn.UC_ERR_EXCEPTION or machine.trap != GUARD_TRAP:
                raise
        else:
            raise ValueError(
                "dispatcher suppressed the original difficulty -1 division trap"
            )
        if machine.random != [0] or read(machine, SEED, "<I")[0] != next_random(0)[0]:
            raise ValueError("dispatcher changed RNG before its division trap")
    return count + 1


def replay_status(machines, directory):
    counts = Counter()
    for machine in machines:
        machine.mode = "status"
        context(machine, A, P, R)
    with (directory / "jp-status-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["mode"] not in STATUS_FRAGMENTS:
                continue
            start, end = STATUS_FRAGMENTS[row["mode"]]
            for machine in machines:
                machine.stops = {end}
                write(machine, A + 4, "<B", row["kind"])
                write(machine, FLAGS, "<I", row["cached"])
                write(machine, ALERT, "<h", row["alert"])
                write(machine, SCRIPT, "<i", row["script"])
                write(machine, VISIBILITY, "<h", row["visibility"])
                write(machine, NOTICE + 12, "<I", int(row["valid"]))
                machine.fragment(start)
                actual = (
                    dict(
                        alert=read(machine, ALERT, "<h")[0],
                        valid=bool(read(machine, NOTICE + 12, "<I")[0]),
                    )
                    if row["mode"] == "advance"
                    else dict(visibility=read(machine, VISIBILITY, "<h")[0])
                )
                assert_record(actual, row["expected"], f"status {row['mode']}")
            counts[row["mode"]] += 1
    return dict(counts)


def replay_entry(machines, directory):
    counts = Counter()
    for machine in machines:
        machine.mode = "entry"
        machine.stops = {PERCEPTION}
    with (directory / "jp-entry-oracle.jsonl").open() as records:
        for index, line in enumerate(records):
            row = json.loads(line)
            for machine in machines:
                entry_setup(machine, row)
                pc = machine.fragment(ENTRY)
                assert_record(
                    entry_state(machine, pc), row["expected"], f"entry {index}"
                )
            counts["perception" if pc == PERCEPTION else "returned"] += 1
    return dict(counts)


def private_assets(machines, directory):
    attacks = (directory / "jp-attacks.bin").read_bytes()
    if len(attacks) > 0x10000:
        raise ValueError("attack table exceeds fixture extent")
    for machine in machines:
        put(machine, ATTACKS, attacks)
        write(machine, ATTACK_POINTER, "<I", ATTACKS)
    return {
        row["kind"]: int(row["fields"][3], 16) & 65535
        for row in json.loads((directory / "jp-characters.json").read_text())
    }


def setup_route(machine, pointer, definition):
    for index, point in enumerate(
        [*definition["route"], [definition["home"][0], definition["home"][2], 0, -1]]
    ):
        write(machine, pointer + index * 12, "<2i2h", *point)


def behavior_setup(machine, initial, weapons):
    context(machine, A, P, R)
    put(machine, A + 0x94, bytes(0x5C))
    write(machine, A + 0xDC, "<I", ROUTE)
    setup_route(machine, ROUTE, initial)
    write(machine, SEED, "<I", initial["seed"])
    write(machine, MAP_ID, "<h", 1)
    write(machine, DIFFICULTY, "<h", initial["difficulty"])
    machine.checked_call(ASSIGN, A + 0x94, initial["code"])
    write(
        machine,
        A,
        "<I2B",
        0x10 | (0x40 if initial["run"] % 2 else 0),
        initial["kind"],
        0,
    )
    write(machine, A + 8, "<2h", 100, 100)
    write(machine, A + 0x14, "<h", initial["turn"])
    write(machine, A + 0x5C, "<I", B)
    write(machine, PLAYER, "<I", B)
    write(machine, B + 0x2C, "<I", B + 0x170)
    for address in (P, A + 0x3C, A + 0x4C):
        write(machine, address, "<3i", *initial["home"])
    write(machine, A + 0xF0, "<3H", 0, 0, 0)
    write(machine, A + 0xFC, "<7H", *([0] * 7))
    write(machine, A + 0x150, "<20B", *([5] * 20))
    write(machine, A + 0x1A, "<B", 0)
    write(machine, A + 0x11C, "<I", WEAPON)
    write(machine, WEAPON, "<H", weapons[initial["kind"]])
    write(machine, ALERT, "<h", 0)
    write(machine, NOTICE + 12, "<I", 0)
    write(machine, PHASE, "<h", 0)
    write(machine, R, "<3h", 0, 0, 0)
    write(machine, TERRAIN, "<I", MAP)
    for offset in (8, 12, 16, 24):
        write(machine, TERRAIN + offset, "<I", 0)


def replay_behavior(machines, directory, files):
    weapons = private_assets(machines, directory)
    ids = load_map(machines, files, 1)
    reverse = {address: code for code, address in registrations(machines[0]).items()}
    for machine in machines:
        machine.mode = "behavior"
        machine.stops = {AFTER_BEHAVIOR, FORCED}
    count = 0
    with (directory / "jp-behavior-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            for machine in machines:
                if row["initial"]:
                    behavior_setup(machine, row["initial"], weapons)
                if row["corpse_event"]:
                    write(machine, A, "<I", read(machine, A, "<I")[0] & ~3 | 0x81)
                    write(machine, A + 0x98, "<4B", 0, 0, 0, 0)
                    write(machine, A + 0x9C, "<h", 0)
                    write(machine, A + 0xC8, "<3i", *row["target_position"])
                alert = read(machine, ALERT, "<h")[0]
                if alert:
                    write(machine, ALERT, "<h", short(alert - 1))
                write(machine, P, "<3i", *row["position"])
                write(machine, R, "<3h", 0, row["yaw"], 0)
                write(machine, A + 5, "<B", row["state"])
                write(
                    machine, A + 0x78, "<3h", row["action"], row["frame"], row["loops"]
                )
                write(machine, A + 0x18, "<B", row["attack"])
                write(machine, B, "<I", row["target_flags"])
                write(machine, B + 5, "<B", row["target_state"])
                write(machine, B + 8, "<h", 100)
                write(machine, B + 0x78, "<h", row["target_action"])
                write(machine, B + 0x170, "<3i", *row["target_position"])
                flags = read(machine, A, "<I")[0]
                write(machine, FLAGS, "<Ii", flags, 0x7FFFFFFF)
                write(machine, FACING, "<i", abs(row["angle"]))
                write(machine, FLAGS + 10, "<H", row["player_held"])
                write(machine, A + 0x96, "<h", row["angle"])
                write(machine, A + 0xA0, "<h", row["bearing"])
                write(machine, A + 0xAC, "<i", row["distance"])
                write(machine, VISIBILITY, "<h", row["visibility"])
                write(machine, SCRIPT, "<i", row["script"])
                write(machine, TICK, "<I", row["step"])
                write(machine, SEQUENCE, "<h", 4)
                write(machine, RANGES, "<i", 10000)
                write(machine, DETECTIONS, "<B", 0)
                write(machine, SPOTTER, "<I", 0)
                begin(machine, row)
                machine.cpu.reg_write(mips.UC_MIPS_REG_S0, 0)
                machine.cpu.reg_write(mips.UC_MIPS_REG_S3, flags & ~0x83)
                machine.cpu.reg_write(mips.UC_MIPS_REG_S1, row["distance"])
                machine.fragment(PERCEPTION)
                held = machine.cpu.reg_read(mips.UC_MIPS_REG_S0) & 65535
                actual = dict(
                    held=held,
                    flags=read(machine, FLAGS, "<I")[0],
                    visibility=read(machine, VISIBILITY, "<h")[0],
                    alert=read(machine, ALERT, "<h")[0],
                    nearest=read(machine, NEAREST, "<i")[0],
                    spotted=bool(read(machine, DETECTIONS, "<B")[0]),
                    forced=read(machine, A + 0xC0, "<I")[0],
                    angle=read(machine, A + 0x96, "<h")[0],
                    facing=read(machine, FACING, "<i")[0],
                    yaw=read(machine, R + 2, "<h")[0],
                    destination=list(read(machine, A + 0x4C, "<3i")),
                    home=list(read(machine, A + 0x3C, "<3i")),
                    idle=reverse[read(machine, A + 0xE0, "<I")[0]],
                    phase=read(machine, PHASE, "<h")[0],
                    selected=read(machine, A + 0x1A, "<B")[0],
                    pad=list(read(machine, A + 0xF0, "<3H")),
                    history=list(read(machine, A + 0xFC, "<7H")),
                    **terrain_state(machine, ids),
                    **observation(machine),
                )
                assert_record(actual, row["expected"], f"behavior {count}")
                write(machine, A, "<I", actual["flags"])
                machine.checked_call(PAD, A + 0xF0, held)
            count += 1
    return count


def runtime_setup(machine, initial, weapons, actors):
    write(machine, SEED, "<I", initial["seed"])
    write(machine, MAP_ID, "<h", initial["map"])
    write(machine, DIFFICULTY, "<h", initial["difficulty"])
    write(machine, ACTOR_COUNT, "<h", len(actors))
    write(machine, PLAYER, "<I", actors[0])
    write(machine, ALERT, "<h", 0)
    write(machine, NOTICE + 12, "<I", 0)
    write(machine, PHASE, "<h", 0)
    write(machine, CORPSE, "<h", 0)
    write(machine, RADAR, "<2i", 0, -32768)
    write(machine, NEAREST, "<i", 0)
    write(machine, VISIBILITY, "<hH", 0, 0)
    write(machine, FACING, "<i", 0)
    write(machine, DETECTIONS, "<B", 0)
    write(machine, SPOTTER, "<I", 0)
    write(machine, TERRAIN + 18, "<h", 0)
    write(machine, CURRENT + 0x32, "<2h", -1, -1)
    write(machine, CURRENT + 0x38, "<I", actors[0] + 0x170)
    write(machine, RANGES, "<6i", 12000, 8000, 18000, 8400, 5600, 12600)
    write(machine, TERRAIN, "<I", MAP)
    for offset in (8, 12, 16, 24):
        write(machine, TERRAIN + offset, "<I", 0)
    for index, (actor, definition) in enumerate(zip(actors, initial["actors"])):
        put(machine, actor, bytes(0x200))
        write(machine, ACTORS + index * 4, "<I", actor)
        write(machine, actor + 0x2C, "<2I", actor + 0x170, actor + 0x180)
        write(machine, actor + 0x5C, "<I", actors[0] if index else 0)
        write(machine, actor + 0x11C, "<I", WEAPON + index * 4)
        write(machine, WEAPON + index * 4, "<H", weapons[definition["kind"]])
        write(machine, actor + 0x94, "<h", index)
        write(machine, actor + 0xDC, "<I", ROUTE + index * 0x100)
        setup_route(machine, ROUTE + index * 0x100, definition)
        machine.checked_call(ASSIGN, actor + 0x94, definition["code"])
        write(machine, actor, "<I2B", 0x10 if index else 0, definition["kind"], 0)
        write(machine, actor + 8, "<2h", 100, 100)
        write(machine, actor + 0xE, "<2h", 1800, 12000)
        write(machine, actor + 0x14, "<h", definition["turn"])
        for offset in (0x170, 0x3C, 0x4C):
            write(machine, actor + offset, "<3i", *definition["home"])
        write(machine, actor + 0x150, "<20B", *([5] * 20))


def actor_state(machine, actor, ids):
    return dict(
        flags=read(machine, actor, "<I")[0],
        target=ids[read(machine, actor + 0x5C, "<I")[0]],
        position=list(read(machine, actor + 0x170, "<3i")),
        yaw=read(machine, actor + 0x182, "<h")[0],
        forced=read(machine, actor + 0xC0, "<I")[0],
        destination=list(read(machine, actor + 0x4C, "<3i")),
        home=list(read(machine, actor + 0x3C, "<3i")),
        selected=read(machine, actor + 0x1A, "<B")[0],
        pad=list(read(machine, actor + 0xF0, "<3H")),
        history=list(read(machine, actor + 0xFC, "<7H")),
        distance=read(machine, actor + 0xAC, "<i")[0],
        angle=read(machine, actor + 0x96, "<h")[0],
        bearing=read(machine, actor + 0xA0, "<h")[0],
        heights=list(read(machine, actor + 0xB0, "<4i")),
        materials=list(read(machine, actor + 0xA4, "<4H")),
    )


def replay_runtime(machines, directory, files):
    weapons = private_assets(machines, directory)
    actors = [A + index * 0x400 for index in range(4)]
    actor_ids = {0: None} | {actor: index for index, actor in enumerate(actors)}
    for machine in machines:
        machine.mode = "runtime"
        machine.stops.clear()
    count, map_id, ids = 0, None, None
    with (directory / "jp-runtime-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["initial"] and row["initial"]["map"] != map_id:
                map_id = row["initial"]["map"]
                ids = load_map(machines, files, map_id)
            for machine in machines:
                if row["initial"]:
                    runtime_setup(machine, row["initial"], weapons, actors)
                write(machine, SEQUENCE, "<h", 4)
                write(machine, SCRIPT, "<h", row["script"])
                write(machine, TICK, "<I", row["step"])
                for actor, data in zip(actors, row["inputs"]):
                    write(machine, actor + 0x170, "<3i", *data["position"])
                    write(machine, actor + 0x180, "<3h", 0, data["yaw"], 0)
                    write(machine, actor + 5, "<B", data["action"] >> 8)
                    write(machine, actor + 8, "<h", data["health"])
                    write(
                        machine,
                        actor + 0x78,
                        "<3h",
                        data["action"],
                        data["frame"],
                        data["loops"],
                    )
                    write(machine, actor + 0x18, "<B", data["attack"])
                begin(machine, row)
                held = []
                for index, actor in enumerate(actors):
                    machine.current_index = index
                    context(machine, actor, actor + 0x170, actor + 0x180)
                    try:
                        held.append(machine.checked_call(ENTRY) & 65535)
                    except (ValueError, unicorn.UcError) as error:
                        pc = machine.cpu.reg_read(mips.UC_MIPS_REG_PC)
                        raise ValueError(
                            f"runtime {count}, actor {index}, PC {pc:#x}"
                        ) from error
                actual = dict(
                    held=held,
                    actors=[actor_state(machine, actor, actor_ids) for actor in actors],
                    visibility=read(machine, VISIBILITY, "<h")[0],
                    facing=read(machine, FACING, "<i")[0],
                    alert=read(machine, ALERT, "<h")[0],
                    alert_position=list(read(machine, NOTICE, "<3i"))
                    if read(machine, NOTICE + 12, "<I")[0]
                    else None,
                    nearest=read(machine, NEAREST, "<i")[0],
                    radar=read(machine, RADAR, "<i")[0],
                    previous_radar=read(machine, RADAR + 4, "<i")[0],
                    player_held=read(machine, FLAGS + 10, "<H")[0],
                    phase=read(machine, PHASE, "<h")[0],
                    corpse=read(machine, CORPSE, "<h")[0],
                    detections=read(machine, DETECTIONS, "<B")[0],
                    spotter=actor_ids[read(machine, SPOTTER, "<I")[0]],
                    ranges=list(read(machine, RANGES, "<6i")),
                    **terrain_state(machine, ids),
                    **observation(machine),
                )
                assert_record(actual, row["expected"], f"runtime {count}")
            count += 1
    return dict(steps=count, actor_updates=count * len(actors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    parser.add_argument(
        "--mode", action="append", choices=("entry", "behavior", "runtime", "status")
    )
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private AI replay requires both --private and --volume")
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before AI input checks")
    print(
        f"Complete AI dispatcher: {owned([InputMachine(original), InputMachine(rebuilt)])} owned cases pass",
        flush=True,
    )
    if args.private:
        files = volume_files(File(args.volume))
        for mode in args.mode or ("entry", "behavior", "runtime", "status"):
            machines = [InputMachine(original), InputMachine(rebuilt)]
            if mode == "entry":
                count = replay_entry(machines, args.private)
            elif mode == "behavior":
                count = replay_behavior(machines, args.private, files)
            elif mode == "runtime":
                count = replay_runtime(machines, args.private, files)
            else:
                count = replay_status(machines, args.private)
            print(f"Existing JP {mode}: {count} pass", flush=True)


if __name__ == "__main__":
    main()
