#!/usr/bin/env python3
"""Check trial perception/corpse drafts with the existing owned AI fixture.

Reuses main sight, corpse-notice and reaction rows. Actual direction, distance,
steering, alerts and RNG execute; terrain rays, cover, action and voice are
supplied boundaries. These checks do not establish ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_alert_programs import owned_cases as alert_cases
from check_actor_notice import owned_cases as notice_cases
from check_actor_sight import owned_cases as sight_cases
from check_actor_setup import read, write
from check_geometry import ROOT, short
from check_graphics import get, put
from check_trial_ai import (
    A,
    B,
    P,
    R,
    TARGET,
    WEAPON,
    REGIONS,
    MODULE,
    SEED,
    AIMachine,
    base,
    bindings,
    independent_sources,
    initialize,
)
from check_trial_engine import SOURCE, SOURCE_CAPACITY, same

HERO, OTHER, OTHER_WEAPON = 0x801D4000, 0x801C4000, 0x801E4100
DRAFTS = (
    ("CheckActorSight", "game.exe/actor_sight.c", 1840),
    ("GetActorChaseInput", "game.exe/actor_chase_input.c", 432),
    ("ThinkActorVictory", "game.exe/actor_victory.c", 352),
    ("NoticeCurrentActorCorpse", "trial/datamng.bin/actor_corpse_notice.c", 1156),
    ("ThinkActorCorpse", "trial/datamng.bin/actor_corpse.c", 708),
)


def source_units(symbols):
    sources = independent_sources(symbols, MODULE)
    address = max(start + len(code) for start, code, _ in sources)
    for name, source, size in DRAFTS:
        address = (address + 255) & ~255
        code = compile_fixture(ROOT / "nonmatching" / source, address, target=MODULE)
        if len(code) != size:
            raise ValueError(f"trial draft extent changed: {source}")
        sources.append((address, code, [(symbols[name], 0)]))
        address += len(code)
    if address > SOURCE + SOURCE_CAPACITY:
        raise ValueError("trial perception source exceeds reserved fixture space")
    return sources


class PerceptionMachine(AIMachine):
    def __init__(self, image, module, symbols, gp, sources=None):
        super().__init__(image, module, symbols, gp, sources)
        self.perception_entries = {
            symbols[name]: name
            for name in ("TraceTerrainRay", "FindNearbyCollision", "SetActorAlert")
        }
        for address in self.perception_entries.keys() - self.redirects.keys():
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )
        self.traps = {}
        for name, offset in (
            ("NoticeCurrentActorCorpse", 0x78),
            ("ThinkActorCorpse", 0x274),
            ("ratan2", 0x90),
        ):
            entry = symbols[name]
            self.traps[entry + offset] = name
            if entry in self.redirects:
                relocated = self.redirects[entry]
                if name == "NoticeCurrentActorCorpse":
                    offset -= 4
                self.traps[relocated + offset] = name
        for address in self.traps:
            if get(self, address, 4) != struct.pack("<I", 0x7000D):
                raise ValueError(f"trial perception trap binding differs: {address:#x}")
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.on_trap, begin=address, end=address
            )
        self.trapped = None
        self.ray_result = 0
        self.cover_result = -1
        self.regions = REGIONS

    def on_trap(self, cpu, address, size, data):
        self.trapped = self.traps[address]

    def boundary(self, cpu, address, size, data):
        name = self.perception_entries.get(address)
        if not name:
            super().boundary(cpu, address, size, data)
            return
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if name == "SetActorAlert":
            self.events.append((name, short(args[0])))
            if address in self.redirects:
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])
            return
        if name == "TraceTerrainRay":
            if read(self, self.symbols["TerrainCurrentNode"], "<I")[0]:
                raise ValueError("trial perception did not clear the terrain cache")
            self.events.append(
                (
                    name,
                    read(self, args[0], "<4i"),
                    read(self, args[1], "<3h"),
                    short(args[2]),
                )
            )
            result = self.ray_result
        else:
            if args[:2] != [0, 0]:
                raise ValueError("trial cover query arguments changed")
            self.events.append((name,))
            result = self.cover_result
        for i, register in enumerate(
            [mips.UC_MIPS_REG_V1, *range(mips.UC_MIPS_REG_T0, mips.UC_MIPS_REG_T7 + 1)]
        ):
            cpu.reg_write(register, 0xABCD1000 + i)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def reset(machine, row=None):
    initialize(machine, row or base())
    machine.regions = REGIONS
    machine.trapped = None
    machine.ray_result = 0
    machine.cover_result = -1
    write(machine, machine.symbols["TerrainCurrentNode"], "<I", 0x12345678)


def guarded(machine, regions):
    for address, size in regions:
        put(machine, address - 8, b"\x69" * 8 + bytes(size) + b"\x96" * 8)


def state(machine, result):
    records = []
    for address, size in machine.regions:
        if (
            get(machine, address - 8, 8) != b"\x69" * 8
            or get(machine, address + size, 8) != b"\x96" * 8
        ):
            raise ValueError(f"trial perception crossed an owned buffer: {address:#x}")
        records.append(get(machine, address - 8, size + 16))
    s = machine.symbols
    return (
        result,
        records,
        get(machine, 0x800D9954, len(machine.module_state)),
        get(machine, s["CurrentActor"], 0x5C),
        read(machine, s["PlayerActor"], "<I"),
        get(machine, s["CurrentTerrain"], 28),
        read(machine, SEED, "<I"),
        machine.events[:],
        machine.sqrt_inputs[:],
        machine.trapped,
    )


def invoke(machine, name, *args, trap=None):
    try:
        result = machine.call(name, *args)
    except unicorn.UcError as error:
        if (
            error.errno != unicorn.UC_ERR_EXCEPTION
            or machine.trapped != trap
            or not trap
        ):
            raise ValueError(
                f"unexpected trial perception exception in {name}"
            ) from error
        return None
    if trap:
        raise ValueError(f"trial perception suppressed {trap} trap")
    return result


def check_sight(machines):
    rows = sight_cases()
    for row in rows:
        states = []
        for machine in machines:
            reset(machine)
            s = machine.symbols
            extra = ((HERO, 408), (OTHER, 360), (OTHER_WEAPON, 2))
            guarded(machine, extra)
            machine.regions = (*REGIONS, *extra)
            write(machine, s["PlayerActor"], "<I", HERO)
            write(machine, A + 0x5C, "<I", TARGET if row["present"] else 0)
            write(machine, A + 4, "<2B", row["kind"], row["state"])
            write(machine, A + 0xE, "<2h", short(row["height"]), row["range"])
            write(machine, A + 0x94, "<2h", row["slot"], 321)
            write(machine, A + 0xA0, "<h", -123)
            write(machine, A + 0xAC, "<i", 123)
            write(machine, A + 0x4C, "<4i", 100, 200, 300, -9876)
            write(machine, WEAPON, "<h", short(row["weapon"]))
            write(machine, P, "<4i", *row["position"], -888)
            write(machine, R + 2, "<h", row["yaw"])
            write(machine, TARGET + 0x170, "<4i", *row["target"], -777)
            write(machine, TARGET, "<I", 0x2000 if row["water"] else 0)
            write(machine, TARGET + 5, "<B", row["target_state"])
            write(machine, TARGET + 0xE, "<h", short(row["target_height"]))
            write(machine, TARGET + 0x78, "<h", row["target_action"])
            write(machine, HERO + 0x2C, "<2I", HERO + 0x170, HERO + 0x190)
            write(machine, HERO + 0x170, "<4i", *row["player"], -666)
            write(machine, HERO + 0x190, "<4h", 0, row["player_yaw"], 0, -555)
            write(machine, s["GameTick"], "<I", row["tick"])
            write(machine, s["ConcealmentMode"], "<i", row["script"])
            write(machine, s["ActorFacingAngle"], "<i", -321)
            write(machine, s["ActorSightRanges"], "<6i", *row["initial_ranges"])
            if row.get("other_current"):
                put(machine, OTHER, get(machine, A, 360))
                write(machine, s["CurrentActor"], "<I", OTHER)
                write(
                    machine,
                    OTHER + 4,
                    "<2B",
                    row.get("current_kind", row["kind"]),
                    row.get("current_state", row["state"]),
                )
                write(machine, OTHER + 0x11C, "<I", OTHER_WEAPON)
                write(
                    machine,
                    OTHER_WEAPON,
                    "<h",
                    short(row.get("current_weapon", row["weapon"])),
                )
            machine.ray_result = row["ray_result"]
            machine.cover_result = row.get("cover_result", 0 if row["near"] else -1)
            before = get(machine, A, 360)
            result = invoke(
                machine,
                "CheckActorSight",
                A,
                trap="ratan2" if row.get("expected_trap") else None,
            )
            if "expected_result" in row and result != row["expected_result"]:
                raise ValueError(f"trial sight return differs: {result}; {row}")
            if "expected_ray" in row and [
                e[1:] for e in machine.events if e[0] == "TraceTerrainRay"
            ] != [row["expected_ray"]]:
                raise ValueError("trial sight eye, short ray or scale differs")
            if not row["present"] and (
                before != get(machine, A, 360) or machine.events
            ):
                raise ValueError("trial sight without a target changed state")
            states.append(state(machine, result))
        same(states, row)
    return len(rows)


def notice_setup(machine, row):
    reset(machine)
    s = machine.symbols
    machine.regions = tuple((A + slot * 0x200, 408) for slot in range(5))
    guarded(machine, machine.regions)
    for slot in range(5):
        actor = A + slot * 0x200
        write(machine, s["Actors"] + slot * 4, "<I", actor)
        write(machine, actor + 0x2C, "<2I", actor + 0x170, actor + 0x180)
        write(machine, actor, "<I", row["body_flags"] if slot == 3 else row["flags"])
        write(
            machine,
            actor + 4,
            "<2B",
            row["body_kind"] if slot == 3 else row["kind"],
            11 if slot == 3 else row["state"],
        )
        write(machine, actor + 0xE, "<h", row["height"])
        write(
            machine,
            actor + 0x78,
            "<3h",
            row["action"],
            0,
            row["loops"] if slot == 3 else 0,
        )
        write(
            machine,
            actor + 0x170,
            "<4i",
            *(row["body"] if slot == 3 else row["position"]),
            -100 - slot,
        )
        write(machine, actor + 0x180, "<4h", 0, row["yaw"], 0, -123)
        put(machine, actor + 0x98, b"\x73" * 6)
    write(machine, s["CurrentActor"], "<I", A + 0x600)
    write(machine, s["PlayerActor"], "<I", A)
    write(machine, s["ActorCount"], "<h", row.get("count", 5))
    write(machine, s["CorpseObserverIndex"], "<h", row["last"])
    write(machine, s["GameDifficulty"], "<h", row["difficulty"])
    write(machine, s["ActorAlertTimer"], "<h", -1234)
    write(machine, s["ActorSightRanges"], "<i", row["distance"])
    for slot in (-4, -3, -2, -1):
        write(machine, s["Actors"] + slot * 4, "<I", A + 0x200)
    machine.ray_result = row["ray_result"]


def check_notice(machines):
    rows = notice_cases()
    # T2 trial removes both main kind-6a..6e exemptions.
    rows += [
        rows[0] | {"body_kind": body, "kind": kind, "found": 1}
        for body, kind in itertools.product((0x69, 0x6A, 0x6E, 0x6F), repeat=2)
    ]
    for row in rows:
        states = []
        for machine in machines:
            notice_setup(machine, row)
            s = machine.symbols
            before = [
                bytearray(get(machine, address, size))
                for address, size in machine.regions
            ]
            trapped = row.get("count", 5) == 0
            result = invoke(
                machine,
                "NoticeCurrentActorCorpse",
                trap="NoticeCurrentActorCorpse" if trapped else None,
            )
            if trapped:
                if (
                    machine.events
                    or read(machine, s["CorpseObserverIndex"], "<h")[0] != row["last"]
                ):
                    raise ValueError(
                        "trial corpse scan mutated state before its count trap"
                    )
            else:
                if result != 0:
                    raise ValueError("trial corpse notice lost its zero return")
                voices = [e for e in machine.events if e[0] == "PlayActorVoice"]
                found = (voices[0][1] - A) // 0x200 if voices else None
                if "found" in row and found != row["found"]:
                    raise ValueError(f"trial corpse observer differs: {found}; {row}")
                if found is not None:
                    if machine.events[-2:] != [
                        ("SetActorAlert", 3),
                        ("PlayActorVoice", A + found * 0x200, 7),
                    ]:
                        raise ValueError("trial corpse alert/voice order differs")
                    struct.pack_into("<I", before[3], 0, row["body_flags"] | 0x80)
                    struct.pack_into("<I", before[found], 0, (row["flags"] & ~3) | 0x81)
                    before[found][0xC8:0xD8] = get(machine, A + 0x770, 16)
                    before[found][0x98:0x9E] = bytes(6)
                if before != [
                    get(machine, address, size) for address, size in machine.regions
                ]:
                    raise ValueError("trial corpse discovery changed retained fields")
                expected_alert = (
                    (600, 450, 300)[row["difficulty"] - 1]
                    if found is not None
                    else -1234
                )
                if read(machine, s["ActorAlertTimer"], "<h")[0] != expected_alert:
                    raise ValueError("trial corpse alert duration differs")
            states.append(state(machine, result))
        same(states, row)
    return len(rows)


def check_corpse(machines):
    rows = [row for row in alert_cases() if row["mode"] == "corpse"]
    for original in rows:
        row = original.copy()
        wanted = row.get("wanted", {}).copy()
        if row["phase"] == 0 and "random" in wanted:
            wanted["random"] = 0
        if row["kind"] == 0x6A and "cues" in wanted:
            wanted["cues"] = ["alert", "voice"]
        states = []
        for machine in machines:
            reset(machine, row)
            s = machine.symbols
            brain = B if row.get("separate_brain") else A + 0x94
            if brain != B:
                put(machine, brain, get(machine, B, 92))
                write(machine, s["CurrentActorThinking"], "<I", brain)
            result = invoke(
                machine,
                "ThinkActorCorpse",
                trap="ThinkActorCorpse" if row.get("trap") else None,
            )
            callback = read(machine, brain + 0x4C, "<I")[0]
            values = dict(
                held=(result or 0) & 65535,
                phase=read(machine, brain + 7, "<B")[0],
                elapsed=read(machine, brain + 8, "<h")[0],
                idle=3 if callback == s["ThinkActorLookAround"] else 0,
                random=sum(e[0] == "rand" for e in machine.events),
                actions=[
                    e[1] for e in machine.events if e[0] == "ChangeCurrentActorAction"
                ],
                cues=[
                    "alert" if e[0] == "SetActorAlert" else "voice"
                    for e in machine.events
                    if e[0] in ("SetActorAlert", "PlayActorVoice")
                ],
            )
            for key, value in wanted.items():
                if values[key] != value:
                    raise ValueError(
                        f"trial corpse {key}: {values[key]} != {value}; {row}"
                    )
            if row["phase"] == 0 and (values["phase"] == 1 or row["elapsed"] >= 300):
                if (
                    callback != s["ThinkActorLookAround"]
                    or get(machine, A + 0x3C, 16) != get(machine, P, 16)
                    or values["random"]
                ):
                    raise ValueError("trial corpse idle callback, home or RNG differs")
            states.append(state(machine, result))
        same(states, row)
    return len(rows)


def check_helpers(machines):
    counts = Counter()
    for health, behavior, phase, delay, flags, actor_state in itertools.product(
        (-1, 0, 1), (99, 100), (0, 1, 2, 3, 255), (0, 1, 255), (0, 2, 0x43), (0, 7)
    ):
        states = []
        for machine in machines:
            reset(
                machine,
                base(
                    health=health,
                    phase=phase,
                    delay=delay,
                    flags=flags,
                    state=actor_state,
                ),
            )
            write(machine, B + 5, "<2B", 73, behavior)
            result = invoke(machine, "ThinkActorVictory")
            if result or (health <= 0 and machine.events):
                raise ValueError("trial victory return or dead-actor gate differs")
            states.append(state(machine, result))
        same(states, (health, behavior, phase, delay, flags, actor_state))
        counts["victory"] += 1
    for present, reach, offset, facing, seed in itertools.product(
        (False, True),
        (0, 1000, 32768, 0x7FFFFFFF),
        ((0, 77, 0), (1, -99, -1)),
        (299, 300),
        (0, 3, 0xFFFFFFFF),
    ):
        states = []
        for machine in machines:
            row = base(
                distance=20000,
                position=[10000, 1000, 20000],
                target_position=[12000, 1234, 23000],
                offset=list(offset),
                facing=facing,
                seed=seed,
                yaw=1023,
            )
            reset(machine, row)
            if not present:
                write(machine, A + 0x5C, "<I", 0)
            before = state(machine, 0)
            result = invoke(machine, "GetActorChaseInput", reach)
            if not present and state(machine, result) != before:
                raise ValueError("trial chase without a target mutated state")
            states.append(state(machine, result))
        same(states, (present, reach, offset, facing, seed))
        counts["chase"] += 1
    for name, phase, delay, forced, actor_state in itertools.product(
        (
            "ThinkActorConfusion",
            "func_800cf630",
            "func_800cf638",
            "func_800d0490",
            "func_800d0bbc",
        ),
        (0, 1, 255),
        (0, 255),
        (0, 0x200011),
        (0, 9),
    ):
        states = []
        for machine in machines:
            reset(
                machine,
                base(phase=phase, delay=delay, forced=forced, state=actor_state),
            )
            before = state(machine, 0)
            result = invoke(machine, name)
            if state(machine, result) != before:
                raise ValueError(f"trial empty body changed input or state: {name}")
            states.append(state(machine, result))
        same(states, (name, phase, delay, forced, actor_state))
        counts["empty programs"] += 1
    return counts


def check_carried(machines):
    states = []
    for machine in machines:
        reset(machine, base(health=100, phase=0, seed=3))
        write(machine, B + 6, "<B", 0)
        trace = []
        for tick in range(90):
            machine.events.clear()
            write(machine, A, "<I", 0x43)
            result = invoke(machine, "ThinkActorVictory")
            trace.append(state(machine, result))
        if read(machine, B + 7, "<B")[0] != 3:
            raise ValueError("carried trial victory never reached its terminal phase")
        states.append(trace)
    same(states, "carried victory")
    return 90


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
            raise ValueError(
                f"rebuild the verified {target} before checking perception"
            )
        images[target] = original, rebuilt
    symbols = bindings()
    for name, address in re.findall(
        r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
        (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
    ):
        value = int(address, 16)
        if symbols.setdefault(name, value) != value:
            raise ValueError(f"conflicting trial overlay reference: {name}")
    sources = source_units(symbols)
    gp = int(specs[MODULE]["gp"], 0)
    machines = [
        PerceptionMachine(images["trial.exe"][i], images[MODULE][i], symbols, gp)
        for i in range(2)
    ]
    machines.append(
        PerceptionMachine(
            images["trial.exe"][0], images[MODULE][0], symbols, gp, sources
        )
    )
    counts = Counter(
        sight=check_sight(machines),
        notice=check_notice(machines),
        corpse=check_corpse(machines),
    )
    counts.update(check_helpers(machines))
    counts["carried victory"] = check_carried(machines)
    print(
        f"trial perception: {sum(counts.values())} retail/rebuilt/independent-source cases; {dict(counts)}"
    )


if __name__ == "__main__":
    main()
