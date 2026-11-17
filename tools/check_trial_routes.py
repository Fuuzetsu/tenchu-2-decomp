#!/usr/bin/env python3
"""Check trial initialization, routes and waiting with the existing AI machine.

Actual route/steering/RNG/distance/assignment code executes. Creation and action
requests are supplied boundaries; owned carried routes do not establish play.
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
from check_actor_alert_programs import base
from check_actor_patrol import POINTS
from check_actor_setup import read, write
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_motion import divide
from check_trial_ai import (
    A,
    B,
    P,
    R,
    TARGET,
    MODULE,
    MINIMUM,
    AIMachine,
    actual,
    bindings,
    independent_sources,
    initialize,
    snapshot,
)
from check_trial_engine import same

DRAFT = 0x8018E000
ROUTE = ((0, 0, 2, 0), (1000, 0, 2, 0), (2000, 0, 2, 0), (0, 0, 0, -1))
ROUTE_TRAPS = (0x31C, 0x37C, 0x4EC, 0x530)


class RouteMachine(AIMachine):
    def __init__(self, image, module, symbols, gp, sources=None):
        super().__init__(image, module, symbols, gp, sources)
        self.leaves.remove("GetActorPatrolInput")
        self.row = {}
        self.trap = None
        hooked = self.entries.keys() | self.redirects.keys()
        for name in ("CreateActor", "SetupActorThinking"):
            address = symbols[name]
            if address not in hooked:
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
                )
        entry = symbols["GetActorPatrolInput"]
        self.trap_offsets = {
            start + offset: offset
            for start in {entry, self.redirects.get(entry, entry)}
            for offset in ROUTE_TRAPS
        }
        for address in self.trap_offsets:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.on_trap, begin=address, end=address
            )

    def on_trap(self, cpu, address, size, data):
        self.trap = self.trap_offsets[address]

    def boundary(self, cpu, address, size, data):
        s = self.symbols
        if address == s["CreateActor"]:
            kind, position = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
            self.events.append(
                (
                    "create",
                    signed(kind),
                    read(self, position, "<4i"),
                    read(self, s["GameDifficulty"], "<h")[0],
                )
            )
            if "created_depth" in self.row:
                write(self, s["ModelDepthLimit"], "<i", self.row["created_depth"])
            for i, register in enumerate(
                [
                    mips.UC_MIPS_REG_V1,
                    *range(mips.UC_MIPS_REG_T0, mips.UC_MIPS_REG_T7 + 1),
                ]
            ):
                cpu.reg_write(register, 0xABCD1000 + i)
            cpu.reg_write(mips.UC_MIPS_REG_V0, A)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
            return
        if address == s["SetupActorThinking"]:
            self.events.append(
                (
                    "setup",
                    cpu.reg_read(mips.UC_MIPS_REG_A0),
                    short(cpu.reg_read(mips.UC_MIPS_REG_A1)),
                )
            )
            if self.row.get("swap_player"):
                write(self, s["PlayerActor"], "<I", TARGET)
        if address == s["ChangeCurrentActorAction"] and self.row.get("live"):
            write(self, s["CurrentActor"], "<I", TARGET)
            write(self, s["CurrentActorThinking"], "<I", A + 0x94)
        super().boundary(cpu, address, size, data)


def route_row(**changes):
    return (
        base(
            flags=0,
            cached=0,
            position=[0, 0, 0],
            seed=3,
            present=True,
            separate=False,
            alias=False,
            actor_forced=0,
            points=ROUTE,
            index=0,
            step=1,
            actor_turn=32,
            actor_yaw=0,
            ahead=0,
            left_height=0,
            right_height=0,
            ahead_material=0,
            left_material=0,
            right_material=0,
            wanted={},
        )
        | changes
    )


def initialize_route(machine, row):
    initialize(machine, row)
    machine.row = row
    machine.trap = None
    actor = TARGET if row["separate"] else A
    if row["separate"]:
        put(machine, TARGET, get(machine, A, 360))
        write(machine, TARGET + 0x2C, "<2I", TARGET + 0x170, TARGET + 0x180)
        write(machine, TARGET + 0x170, "<4i", *row["position"], -87)
        write(machine, TARGET + 0x180, "<4h", 0, row["actor_yaw"], 0, -99)
    else:
        write(machine, R + 2, "<h", row["actor_yaw"])
    put(machine, actor + 0x94, get(machine, B, 92))
    write(machine, actor + 0x14, "<h", row["actor_turn"])
    write(machine, actor + 0xC0, "<I", row["actor_forced"])
    write(
        machine,
        actor + 0xB0,
        "<4i",
        row["ahead"],
        0,
        row["left_height"],
        row["right_height"],
    )
    write(
        machine,
        actor + 0xA4,
        "<4H",
        row["ahead_material"],
        0,
        row["left_material"],
        row["right_material"],
    )
    write(
        machine,
        actor + 0xD8,
        "<2hI",
        row["index"],
        row["step"],
        POINTS if row["present"] else 0,
    )
    data = b"".join(struct.pack("<2i2h", *point) for point in row["points"])
    put(machine, POINTS - 8, b"\x69" * 8 + data + b"\x96" * 8)
    brain = actor + 0x94 if row["alias"] else B
    write(machine, machine.symbols["CurrentActorThinking"], "<I", brain)
    return actor, brain, data


def run_route(machines, row):
    states = []
    for machine in machines:
        actor, brain, points = initialize_route(machine, row)
        try:
            result = machine.call("GetActorPatrolInput", actor)
        except unicorn.UcError as error:
            if error.errno != unicorn.UC_ERR_EXCEPTION or machine.trap != row.get(
                "trap"
            ):
                raise ValueError(f"unexpected trial route exception: {row}") from error
            result = 0
        else:
            if row.get("trap") or result != short(result):
                raise ValueError("trial route suppressed a trap or lost signed input")
        values = actual(machine, result) | dict(
            index=read(machine, actor + 0xD8, "<h")[0],
            step=read(machine, actor + 0xDA, "<h")[0],
            ticks=read(machine, brain + 4, "<B")[0],
            pause=read(machine, brain + 5, "<B")[0],
            forced=read(machine, brain + 0x2C, "<I")[0],
            loops=read(machine, A + 0x7C, "<h")[0],
            roots=machine.sqrt_inputs[:],
        )
        for name, wanted in row["wanted"].items():
            if values[name] != wanted:
                raise ValueError(
                    f"trial route {name}: {values[name]} != {wanted}; {row}"
                )
        if (
            get(machine, POINTS - 8, len(points) + 16)
            != b"\x69" * 8 + points + b"\x96" * 8
        ):
            raise ValueError("trial route changed waypoint data or its guards")
        states.append((result, snapshot(machine), machine.trap))
    same(states, row)


def check_routes(machines):
    rows = []
    for health in (-1, 0, 1):
        rows.append(
            route_row(
                health=health,
                seed=0,
                wanted=dict(
                    held=0,
                    random=1,
                    seed=12345,
                    index=0 if health > 0 else 1,
                    roots=[] if health > 0 else [0, 0],
                ),
            )
        )
    for present, forced, action in itertools.product((False, True), (0, 1), (0, 0x707)):
        if present and not forced and not action:
            continue
        rows.append(
            route_row(
                present=present,
                actor_forced=forced,
                action=action,
                wanted=dict(held=0, random=0, roots=[], index=0),
            )
        )
    for separate, ticks, held in itertools.product(
        (False, True), (1, 2, 255), (0, 0x8000, 0xFFFF)
    ):
        rows.append(
            route_row(
                separate=separate,
                delay=ticks,
                held=held,
                loops=7,
                wanted=dict(
                    held=held,
                    ticks=ticks - 1,
                    loops=0 if ticks == 1 else 7,
                    roots=[0, 0],
                    index=0,
                ),
            )
        )
    for pause, loops in itertools.product((1, 2, 255), (-1, 0, 1, 2, 255)):
        rows.append(
            route_row(
                return_delay=pause,
                loops=loops,
                wanted=dict(held=0, pause=0 if loops >= pause else pause, index=0),
            )
        )
    for x, z in (
        (0, -32768),
        (0, -32767),
        (0, -32766),
        (32767, 0),
        (32766, 0),
        (65536, 0),
        (0, -500),
        (0, -502),
    ):
        square = (x * x + z * z) & 0xFFFFFFFF
        rows.append(
            route_row(
                points=((x, z, 2, 0), *ROUTE[1:]),
                wanted=dict(
                    roots=[square] * (2 if abs(x) < 32767 and abs(z) < 32767 else 1)
                ),
            )
        )
    for index, step, closed in itertools.product((0, 1, 2), (-1, 1), (False, True)):
        points = list(ROUTE)
        if closed:
            points[2] = points[0]
        x, z = points[index][:2]
        next_index = (
            1
            if index == 0 and step < 0
            else 0
            if index == 2 and closed
            else 1
            if index == 2
            else index + step
        )
        next_step = (
            1
            if index == 0 and step < 0 or index == 2 and closed
            else -1
            if index == 2
            else step
        )
        rows.append(
            route_row(
                index=index,
                step=step,
                points=points,
                position=[x, 0, z],
                held=0x8123,
                wanted=dict(index=next_index, step=next_step, held=0x8123),
            )
        )
    for direction, wait, yaw, turn, separate in itertools.product(
        range(4), (1, 255, 256, 32767), (0, 2048, 32767), (-32, 1, 32), (False, True)
    ):
        difference = ((2048, 3072, 0, 1024)[direction] - yaw) & 4095
        angle = difference if difference <= 2048 else 4096 - difference
        rows.append(
            route_row(
                points=((0, 0, direction, wait), *ROUTE[1:]),
                actor_yaw=yaw,
                turn=turn,
                actor_turn=123 if separate else turn,
                separate=separate,
                wanted=dict(
                    index=1,
                    ticks=(divide(angle, turn) + 1) & 255,
                    pause=wait & 255,
                    held=0x20 if difference <= 2048 else 0x80,
                    loops=0,
                ),
            )
        )
    for ahead, material, distance, left, right, cached in itertools.product(
        (MINIMUM, -5001, 5000, 5001),
        (0, 0x100, 0x400),
        (3000, 4000),
        (False, True),
        (False, True),
        (0, 0x48000),
    ):
        blocked = (
            cached or ahead in (-5001, 5001) or material == 0x100 and distance > 3000
        )
        forced = (0x800000 if left else 0x200000 if right else 0) | (
            18 if blocked and (left or right) else 0
        )
        rows.append(
            route_row(
                points=((0, -distance, 2, 0), *ROUTE[1:]),
                cached=cached,
                ahead=ahead,
                ahead_material=material,
                left_height=0 if left else MINIMUM,
                right_material=0 if right else 0x200,
                wanted=dict(held=0x10, forced=forced if blocked else 0, random=1),
            )
        )
    for direction, trap in ((0, 0x4EC), (1, 0x530)):
        rows.append(
            route_row(
                points=((0, 0, direction, 1), *ROUTE[1:]),
                turn=0,
                actor_turn=0,
                trap=trap,
            )
        )
    for left, trap in ((True, 0x31C), (False, 0x37C)):
        rows.append(
            route_row(
                points=((0, -4000, 2, 0), *ROUTE[1:]),
                actor_turn=0,
                cached=0x48000,
                left_height=0 if left else MINIMUM,
                trap=trap,
            )
        )
    for row in rows:
        run_route(machines, row)
    return len(rows)


def check_wait(machines):
    checked = 0
    for mission, kind, visibility, live in itertools.product(
        (0, 2, 3, 4, 5, 0x14),
        (0x10, 0x30, 0x60, 0x6A, 0xE0),
        (-2, -1, 0, 1, 2),
        (False, True),
    ):
        row = base(
            flags=0x40,
            cached=0x1234FFFF,
            visibility=visibility,
            delay=7,
            return_delay=11,
            elapsed=13,
            phase=3,
            roaming=True,
            kind=kind,
        )
        states = []
        for machine in machines:
            initialize(machine, row)
            machine.row = dict(live=live)
            s = machine.symbols
            put(machine, A + 0x94, get(machine, B, 92))
            write(machine, TARGET + 4, "<B", kind)
            write(machine, A + 0x5C, "<I", 0)
            write(machine, s["TrialMissionFlags"], "<H", mission)
            write(machine, s["Actors"] + 4, "<I", TARGET)
            result = machine.call("ThinkActorWait")
            output = TARGET if live and visibility in (-2, -1, 2) else A
            wanted = (
                TARGET
                if visibility < 0 and mission & 15 in (3, 4) and kind & 0xF0 != 0x60
                else 0
            )
            if result or read(machine, output + 0x5C, "<I")[0] != wanted:
                raise ValueError(
                    f"trial wait retarget differs: {mission, kind, visibility, live}"
                )
            if read(machine, s["ActorAlertTimer"], "<h")[0]:
                raise ValueError("trial wait applied the main e0/f0 alert override")
            states.append(
                (result, snapshot(machine), read(machine, s["CurrentActor"], "<I"))
            )
        same(states, (mission, kind, visibility, live))
        checked += 1
    for alert, angle, distance, flags, turn, seed in itertools.product(
        (-1, 1),
        (-201, -200, 0, 200, 201),
        (1999, 2000, 4000, 4001),
        (0, 0x100000),
        (-32, 32),
        (0, 3),
    ):
        states = []
        for machine in machines:
            initialize(
                machine,
                base(angle=angle, distance=distance, flags=flags, turn=turn, seed=seed),
            )
            machine.row = {}
            write(machine, machine.symbols["ActorAlertTimer"], "<h", alert)
            result = machine.call("ThinkActorWait")
            states.append((result, snapshot(machine)))
        same(states, (alert, angle, distance, flags, turn, seed))
        checked += 1
    for align, pause, angle, forced, visibility in itertools.product(
        (False, True), (0, 249, 250, 255), (-201, 0, 201), (0, 0x200010), (-1, 0)
    ):
        states = []
        for machine in machines:
            initialize(
                machine,
                base(
                    flags=0x40,
                    cached=0x108003,
                    visibility=visibility,
                    delay=31,
                    return_delay=pause,
                    angle=angle,
                    forced=forced,
                    phase=4,
                    elapsed=149,
                    roaming=True,
                ),
            )
            machine.row = {}
            s = machine.symbols
            entry = s["ThinkActorWait"] if align else s["ThinkActorPursue"]
            # The independently linked function compares against its own address.
            callback = machine.redirects.get(entry, entry) if align else entry
            write(machine, B + 0x58, "<I", callback)
            write(machine, A + 0x5C, "<I", 0)
            write(machine, s["TrialMissionFlags"], "<H", 4)
            write(machine, s["Actors"] + 4, "<I", TARGET)
            result = machine.call("ThinkActorWait")
            turning = align and pause < 250 and angle != 0
            wanted_input = (0x80 if angle < 0 else 0x20) if turning else 0
            forgotten = visibility == -1 and not turning
            wanted_pause = 0 if forgotten else min(pause + 1, 250) if align else pause
            if result != wanted_input:
                raise ValueError("trial wait changed the alignment-only input")
            if (
                read(machine, B + 5, "<B")[0] != wanted_pause
                or read(machine, A + 0x5C, "<I")[0] != (TARGET if forgotten else 0)
                or read(machine, B + 0x58, "<I")[0] != callback
            ):
                raise ValueError(
                    "trial wait changed timer saturation, callback identity or deferred retargeting"
                )
            # Normalize only the verified, unchanged callback for state comparison.
            write(machine, B + 0x58, "<I", entry)
            states.append((result, snapshot(machine)))
        same(states, (align, pause, angle, forced, visibility))
        checked += 1
    return checked


def check_initialization(machines):
    checked = 0
    for kind, depth, swap in itertools.product(
        (-32768, 0, 2, 0x10001),
        (-1, 0, 249, 250, 1125, 0x7FFFFFFF, -0x80000000),
        (False, True),
    ):
        states = []
        for machine in machines:
            initialize(machine, base())
            machine.row = dict(created_depth=depth, swap_player=swap)
            s = machine.symbols
            put(machine, A + 0x94, b"\x37" * 92)
            put(machine, TARGET + 0x94, b"\x53" * 92)
            before = {
                actor: bytearray(get(machine, actor, 360)) for actor in (A, TARGET)
            }
            write(machine, s["ModelDepthLimit"], "<i", 99)
            for name, fmt in (
                ("ActorRadarValue", "<i"),
                ("ActorAlertTimer", "<h"),
                ("ActorFacingAngle", "<i"),
                ("ActorThinkingFlags", "<i"),
                ("ActorNearestDistance", "<i"),
                ("ActorVisibility", "<h"),
                ("ActorPlayerInput", "<h"),
            ):
                write(machine, s[name], fmt, -77)
            write(machine, s["ActorNoticePosition"], "<4i", 11, 22, 33, 44)
            machine.call("LoadMissionActors", kind, 0x10003)
            player = TARGET if swap else A
            struct.pack_into("<I", before[A], 0xE0, s["ReadCurrentActorPad1"])
            struct.pack_into("<h", before[player], 0x94, 0)
            distance = signed(depth * 16)
            first = (signed(distance - 4000), distance >> 1, signed(distance + 2000))
            ranges = (*first, *(divide(signed(value * 7), 10) for value in first))
            if (
                machine.events
                != [("create", short(kind), (0, 0, 0, 0), 2), ("setup", A + 0x94, 1)]
                or any(
                    get(machine, actor, 360) != data for actor, data in before.items()
                )
                or read(machine, s["PlayerActor"], "<I")[0] != player
                or read(machine, s["GameDifficulty"], "<h")[0] != 2
                or read(machine, s["ActorSightRanges"], "<6i") != ranges
                or read(machine, s["ActorNoticePosition"], "<4i") != (11, 22, 33, 0)
            ):
                raise ValueError(
                    f"trial player creation, assignment or sight ranges differ: {kind, depth, swap}"
                )
            for name, fmt in (
                ("ActorRadarValue", "<i"),
                ("ActorAlertTimer", "<h"),
                ("ActorFacingAngle", "<i"),
                ("ActorThinkingFlags", "<i"),
                ("ActorNearestDistance", "<i"),
                ("ActorVisibility", "<h"),
                ("ActorPlayerInput", "<h"),
            ):
                if read(machine, s[name], fmt)[0]:
                    raise ValueError(f"trial initializer retained {name}")
            states.append(snapshot(machine))
        same(states, (kind, depth, swap))
        checked += 1
    return checked


def check_carried(machines):
    states = []
    for machine in machines:
        row = route_row(
            alias=True,
            points=((0, 0, 2, 1), (0, -1000, 2, 1), (0, -2000, 2, 1), (0, 0, 0, -1)),
        )
        initialize_route(machine, row)
        trace = []
        visited = []
        for tick in range(120):
            index = read(machine, A + 0xD8, "<h")[0]
            visited.append(index)
            x, z = row["points"][index][:2]
            write(machine, P, "<3i", x, 0, z)
            write(machine, A + 0x7C, "<h", 2)
            result = machine.call("ThinkActorPatrol")
            write(machine, A + 0xF0, "<H", result & 65535)
            write(machine, machine.symbols["GameTick"], "<I", tick + 1)
            trace.append((result, snapshot(machine)))
        if set(visited) != {0, 1, 2} or visited.count(0) < 2:
            raise ValueError(
                "carried trial route did not reverse and revisit its start"
            )
        states.append(trace)
    same(states, "carried patrol wrapper, route direction and animation waits")
    return 120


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
            raise ValueError(f"rebuild verified {target} before checking routes")
        images[target] = original, rebuilt
    symbols = bindings()
    for name, value in re.findall(
        r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
        (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
    ):
        address = int(value, 16)
        if symbols.setdefault(name, address) != address:
            raise ValueError(f"conflicting trial binding: {name}")
    sources = independent_sources(symbols, MODULE)
    draft = compile_fixture(
        ROOT / "nonmatching/trial/datamng.bin/mission_actors.c", DRAFT, target=MODULE
    )
    if len(draft) != 312:
        raise ValueError("review changed trial initializer draft extent")
    if any(
        address < DRAFT + len(draft) and DRAFT < address + len(code)
        for address, code, _ in sources
    ):
        raise ValueError("trial source set overlaps the initialization draft")
    sources.append((DRAFT, draft, [(symbols["LoadMissionActors"], 0)]))
    gp = int(specs[MODULE]["gp"], 0)
    machines = [
        RouteMachine(images["trial.exe"][i], images[MODULE][i], symbols, gp)
        for i in range(2)
    ]
    machines.append(
        RouteMachine(images["trial.exe"][0], images[MODULE][0], symbols, gp, sources)
    )
    counts = Counter(
        routes=check_routes(machines),
        waiting=check_wait(machines),
        initialization=check_initialization(machines),
        carried=check_carried(machines),
    )
    print(
        f"trial routes: {sum(counts.values())} retail/rebuilt/independent-source cases; {dict(counts)}"
    )


if __name__ == "__main__":
    main()
