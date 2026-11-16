#!/usr/bin/env python3
"""Check complete actor update/draw traversal and actual trail-buffer writes.

Reuses actor-update, ABI and guarded-memory fixtures. Projection, model drawing
and shadows are supplied boundaries; integration cases execute UpdateActor with
its existing physics/pose/terrain boundaries. No pixels or ordinary play claimed.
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

from build import compile_fixture
from check_actor_setup import read, write
from check_actor_thinking import ThinkingMachine
from check_actor_update import (
    ACTOR,
    AVOID_WATER,
    CONTEXT,
    DRAW_COUNT,
    DRAW_LIST,
    MODEL,
    PLAYER,
    STATS,
    TARGET,
    TRACKED,
    TRAVEL,
    UPDATE,
    UpdateMachine,
    case,
    initialize,
)
from check_geometry import ROOT, short
from check_graphics import get, put
from check_map_models import owned
from check_weapon_trails import PUSH

FRAME, DRAW, SHADOW, SCREEN = 0x8001C8F0, 0x800183C0, 0x8003FDB8, 0x8002F0B4
ACTORS, COUNT, MODE = 0x800C2F58, 0x8008E7D6, 0x8008E4F0
ATTACK_POINTER, SCREEN_RESULT = 0x800D74E0, 0x8008EAF8
CODE, WEAPONS, ATTACKS, TRAILS = 0x801A0000, 0x801B0000, 0x801B1000, 0x801B3000
SPAD, CALL_STACK = 0x1F800000, 0x801FF000 - 72
A, B, C = ACTOR, ACTOR + 0x400, ACTOR + 0x800
WEAPON_MODELS = tuple(MODEL + 0x2C00 + i * 16 for i in range(5))
BOUNDARIES = {
    UPDATE: "update",
    DRAW: "draw",
    SHADOW: "shadow",
    SCREEN: "screen",
    PUSH: "trail",
}
REGIONS = (
    (ACTOR - 8, 0xC10),
    (MODEL - 8, 0x3010),
    (WEAPONS - 8, 0x210),
    (ATTACKS - 8, 0x1010),
    (TRAILS - 8, 0x410),
    (DRAW_LIST - 8, 336),
    (SCREEN_RESULT - 8, 24),
)
PROJECTIONS = (
    (-32768, 32767, 123),
    (17, -19, -32768),
    (32767, -32768, -4),
    (-23, 31, 32767),
)


class FrameMachine(UpdateMachine):
    checked_call = ThinkingMachine.checked_call

    def __init__(self, image, code=None):
        super().__init__(image)
        self.code = code
        self.cpu.mem_map(SPAD, 0x1000)
        if code:
            put(self, CODE, code)
        for entry in (FRAME, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address == FRAME:
            if self.code:
                cpu.reg_write(mips.UC_MIPS_REG_PC, CODE)
            return
        if address not in BOUNDARIES:
            return super().boundary(cpu, address, size, data)
        name = BOUNDARIES[address]
        index = self.frame_counts[name]
        self.frame_counts[name] += 1
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        stack = cpu.reg_read(mips.UC_MIPS_REG_SP)
        if stack != (SPAD + 0x3E4 if address == SHADOW else CALL_STACK):
            raise ValueError(
                f"actor frame lost its caller/scratchpad stack: {name}; {stack:#x}"
            )
        payload = (args[0],)
        if address == SCREEN:
            payload = args
        elif address == PUSH:
            payload = (args[0], read(self, args[1], "<4hi"))
        self.frame_events.append(
            (
                name,
                payload,
                read(self, MODE, "<2h"),
                read(self, DRAW_COUNT, "<h")[0],
                read(self, COUNT, "<h")[0],
            )
        )
        for at, value in self.changes.get((name, index), ()):
            put(self, at, value)
        if address == UPDATE:
            if self.actual_update:
                return
            for actor in self.visible.get(index, (args[0],)):
                count = read(self, DRAW_COUNT, "<h")[0]
                write(self, DRAW_LIST + count * 4, "<I", actor)
                write(self, DRAW_COUNT, "<h", short(count + 1))
        elif address == SCREEN:
            write(self, SCREEN_RESULT, "<3h", *PROJECTIONS[index % len(PROJECTIONS)])
            cpu.reg_write(mips.UC_MIPS_REG_V0, SCREEN_RESULT)
        elif address == PUSH:
            return
        elif address == SHADOW:
            saved = struct.unpack("<I", cpu.mem_read(SPAD + 0x3FC, 4))[0]
            if saved != CALL_STACK:
                raise ValueError("shadow boundary lost the saved caller stack")
            cpu.mem_write(SPAD + 0x3C4, b"\x6a" * 32)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(
    machines,
    *,
    row=None,
    actors=(A,),
    count=None,
    state=None,
    weapon_models=0,
    weapons=((0, 0),),
    mask=0xFFFFFFFF,
    attack=0,
    trails=(0, 1, 2, 3),
    visible=None,
    changes=None,
    actual_update=False,
):
    owned(machines, REGIONS)
    for machine in machines:
        initialize(machine, row or case())
        machine.actual_update = actual_update
        machine.visible = visible or {}
        machine.changes = changes or {}
        for index, actor in enumerate((A, B, C)):
            if actor != A:
                put(machine, actor, bytes(360))
                write(machine, actor + 4, "<2B", 0x20, 1)
                write(machine, actor + 8, "<h", 100)
                write(machine, actor + 0x60, "<I", MODEL + index * 0x1000)
            write(
                machine,
                actor + 0x64,
                "<5I",
                *(
                    model if weapon_models & (1 << i) else 0
                    for i, model in enumerate(WEAPON_MODELS)
                ),
            )
            write(machine, actor + 0x11C, "<I", WEAPONS)
            write(
                machine,
                actor + 0x140,
                "<4I",
                *(0 if slot is None else TRAILS + slot * 0x100 for slot in trails),
            )
        if state is not None:
            write(machine, A + 5, "<B", state)
        write(machine, A + 0x18, "<B", attack)
        write(machine, ATTACK_POINTER, "<I", ATTACKS)
        put(machine, ATTACKS, bytes(0x1000))
        write(machine, ATTACKS + attack * 16 + 12, "<I", mask)
        put(machine, WEAPONS, bytes(0x200))
        for i, (radius, part) in enumerate(weapons):
            at = WEAPONS + i * 36
            write(machine, at, "<h", 7)
            write(machine, at + 8, "<4h", 11 + i, -22, 33, part)
            write(machine, at + 16, "<4h", -44, 55 + i, -66, -123)
            write(machine, at + 30, "<h", radius)
        write(machine, WEAPONS + len(weapons) * 36, "<h", 8)
        for i in range(4):
            write(machine, TRAILS + i * 0x100 + 0xC0, "<6h", 2, 4, 7, 15, -1, 14)
        write(machine, ACTORS, f"<{len(actors)}I", *actors)
        write(machine, DRAW_LIST, "<3I", A, B, C)
        write(machine, COUNT, "<h", len(actors) if count is None else count)
        write(machine, DRAW_COUNT, "<h", 37)
        write(machine, MODE, "<2h", 73, 17)


def execute(machines):
    snapshots = []
    for machine in machines:
        before = {at: get(machine, at, size) for at, size in REGIONS}
        machine.frame_events = []
        machine.frame_counts = Counter()
        machine.events.clear()
        machine.feet.clear()
        machine.pose = None
        machine.cpu.mem_write(SPAD, b"\x71" * 0x1000)
        machine.checked_call(FRAME)
        for at, size in REGIONS:
            after = get(machine, at, size)
            if (after[:8], after[-8:]) != (before[at][:8], before[at][-8:]):
                raise ValueError(f"actor frame changed owned guards at {at:#x}")
        scratch = bytearray(b"\x71" * 0x1000)
        if machine.frame_counts["shadow"]:
            scratch[0x3C4:0x3E4] = b"\x6a" * 32
            struct.pack_into("<I", scratch, 0x3FC, CALL_STACK)
        if machine.cpu.mem_read(SPAD, 0x1000) != scratch:
            raise ValueError("actor shadow changed memory outside its scratchpad stack")
        snapshots.append(
            (
                [get(machine, at, size) for at, size in REGIONS],
                [
                    get(machine, at, size)
                    for at, size in (
                        (MODE - 8, 20),
                        (DRAW_COUNT - 8, 32),
                        (PLAYER - 8, 20),
                        (ATTACK_POINTER - 8, 20),
                        (STATS, 64),
                        (TARGET, 360),
                    )
                ],
                [read(machine, at, "<I") for at in (*CONTEXT, TRACKED, TRAVEL)],
                read(machine, AVOID_WATER, "<h"),
                machine.frame_events[:],
                machine.events[:],
                machine.feet[:],
                machine.pose,
            )
        )
    if any(value != snapshots[0] for value in snapshots[1:]):
        raise ValueError(
            "actor frame builds differ in full owned state or boundary order"
        )
    return machines[0].frame_events


def payloads(events, name):
    return [event[1] for event in events if event[0] == name]


def check_gates(machines):
    count = 0
    for amount in (-32768, -1, 0):
        setup(machines, count=amount)
        if (
            execute(machines)
            or read(machines[0], DRAW_COUNT, "<h") != (0,)
            or read(machines[0], MODE, "<2h") != (73, 17)
        ):
            raise ValueError("empty actor traversal changed rendering state")
        count += 1
    for player, health, kind, action, state in itertools.product(
        (False, True),
        (-1, 0, 1),
        (0x20, 0x70, 0x7F, 0x80),
        (0x100, 0x520, 0x521),
        (1, 4, 9),
    ):
        setup(
            machines,
            row=case(player=player, health=health, kind=kind, action=action),
            state=state,
        )
        events = execute(machines)
        shadow = health > 0 and kind & 0xF0 != 0x70
        mode = short(0x8000 if player else 0x8001)
        bias = -10 if player and (state == 4 or action == 0x520) else 17
        if (
            [event[0] for event in events]
            != ["update", "draw"] + (["shadow"] if shadow else [])
            or events[0][3] != 0
            or payloads(events, "draw") != [(MODEL,)]
            or payloads(events, "shadow") != ([(A,)] if shadow else [])
            or any(event[2] != (mode, bias) for event in events[1:])
            or read(machines[0], DRAW_COUNT, "<h") != (1,)
            or read(machines[0], MODE, "<2h") != (short(0xC001), 0)
        ):
            raise ValueError("actor drawing mode, player bias or shadow gate differs")
        count += 1
    for selected in range(32):
        setup(machines, row=case(player=True), state=4, weapon_models=selected)
        events = execute(machines)
        models = [MODEL] + [WEAPON_MODELS[i] for i in range(3) if selected & (1 << i)]
        drawing = [event for event in events if event[0] == "draw"]
        if payloads(events, "draw") != [(model,) for model in models] or any(
            event[2] != (short(0xC001), -10) for event in drawing[1:]
        ):
            raise ValueError("three weapon-model slots or retained player bias differ")
        count += 1
    return count


def check_trails(machines):
    count = 0
    point = (*PROJECTIONS[0][:2], *PROJECTIONS[1][:2], PROJECTIONS[1][2])
    for part, mask, radius, attack, present in itertools.product(
        (-32768, -1, 0, 1, 31, 32, 32767),
        (0, 1, 2, 0x80000000, 0xFFFFFFFF),
        (-32768, 0, 32767),
        (0, 255),
        (False, True),
    ):
        setup(
            machines,
            state=9,
            weapons=((radius, part),),
            mask=mask,
            attack=attack,
            trails=(0 if present else None, 1, 2, 3),
        )
        events = execute(machines)
        emit = radius != 0 and present and bool(mask & (1 << (part & 31)))
        coordinate = (MODEL + 0x5C + part * 88) & 0xFFFFFFFF
        if payloads(events, "screen") != (
            [(coordinate, WEAPONS + 8), (coordinate, WEAPONS + 16)] if emit else []
        ) or payloads(events, "trail") != ([(TRAILS, point)] if emit else []):
            raise ValueError(
                "weapon radius, masked part shift, attack index or signed sample differs"
            )
        count += 1
    # A skipped radius or masked bone must leave the same trail slot available.
    setup(machines, state=9, weapons=((0, 0), (1, 1), (-1, 2), (1, 3)), mask=0b1100)
    events = execute(machines)
    if [args[0] for args in payloads(events, "trail")] != [TRAILS, TRAILS + 0x100] or [
        args[1] for args in payloads(events, "screen")
    ] != [WEAPONS + 80, WEAPONS + 88, WEAPONS + 116, WEAPONS + 124]:
        raise ValueError("skipped weapon definition consumed a trail slot")
    setup(machines, state=9, weapons=((1, 0), (1, 1), (1, 2)), trails=(0, None, 2, 3))
    if len(payloads(execute(machines), "trail")) != 1:
        raise ValueError("null current trail slot was skipped")
    setup(machines, state=9, weapons=((1, 0), (1, 1)), trails=(0, 0, 2, 3))
    expected = bytearray(get(machines[0], TRAILS, 0xCC))
    next_slot, oldest, amount = 15, 7, 14
    for _ in range(20):
        events = execute(machines)
        expected_points = [
            point,
            (*PROJECTIONS[2][:2], *PROJECTIONS[3][:2], PROJECTIONS[3][2]),
        ]
        if payloads(events, "trail") != [
            (TRAILS, sample) for sample in expected_points
        ]:
            raise ValueError(
                "aliased trail ownership or projected endpoint copies differ"
            )
        for sample in expected_points:
            struct.pack_into("<4hi", expected, next_slot * 12, *sample)
            next_slot = (next_slot + 1) & 15
            if amount < 15:
                amount += 1
            else:
                oldest = (oldest + 1) & 15
        struct.pack_into("<6h", expected, 0xC0, 2, 4, oldest, next_slot, -1, amount)
        if get(machines[0], TRAILS, 0xCC) != expected:
            raise ValueError(
                "actual trail buffer lost samples, wrap or retained fields"
            )
    return count + 22


def change(at, fmt, *values):
    return at, struct.pack(fmt, *values)


def check_live_state(machines):
    count = 0
    for amount in (-1, 0, 1, 2, 3, 4):
        setup(
            machines,
            actors=(A, B, C, A),
            count=3,
            changes={("update", 0): [change(COUNT, "<h", amount)]},
        )
        events = execute(machines)
        wanted = [A, B, C, A][: max(1, amount)]
        if payloads(events, "update") != [(actor,) for actor in wanted] or [
            event[0] for event in events[: len(wanted)]
        ] != ["update"] * len(wanted):
            raise ValueError("actor count was cached or drawing preceded updates")
        count += 1
    setup(
        machines, actors=(A, B), changes={("update", 0): [change(ACTORS + 4, "<I", C)]}
    )
    if payloads(execute(machines), "update") != [(A,), (C,)]:
        raise ValueError("actor list entry was cached before update")
    count += 1
    for amount in (-1, 0, 1, 2, 3):
        setup(machines, changes={("draw", 0): [change(DRAW_COUNT, "<h", amount)]})
        events = execute(machines)
        if payloads(events, "draw") != [
            (MODEL + i * 0x1000,) for i in range(max(1, amount))
        ]:
            raise ValueError("visible count was cached across drawing")
        count += 1
    setup(
        machines,
        actors=(A, B),
        changes={
            ("draw", 0): [change(DRAW_LIST, "<2I", B, C), change(PLAYER, "<I", C)]
        },
    )
    events = execute(machines)
    if payloads(events, "shadow") != [(A,), (C,)] or [
        event[2][0] for event in events if event[0] == "draw"
    ] != [short(0x8001), short(0x8000)]:
        raise ValueError("current actor cache or live visible/player reads differ")
    count += 1
    setup(
        machines,
        changes={
            ("draw", 0): [
                change(A + 8, "<h", 0),
                change(A + 0x64, "<I", WEAPON_MODELS[0]),
                change(MODE + 2, "<h", -123),
            ]
        },
    )
    events = execute(machines)
    if (
        payloads(events, "shadow")
        or payloads(events, "draw") != [(MODEL,), (WEAPON_MODELS[0],)]
        or events[-1][2] != (short(0xC001), -123)
    ):
        raise ValueError("post-model health, weapon or bias reads differ")
    count += 1
    setup(
        machines,
        state=9,
        weapons=((1, 0), (1, 1)),
        changes={
            ("screen", 0): [
                change(A + 0x60, "<I", MODEL + 0x1000),
                change(A + 0x140, "<I", TRAILS + 0x200),
                change(ATTACKS + 12, "<I", 0),
            ]
        },
    )
    events = execute(machines)
    if [args[0] for args in payloads(events, "screen")] != [MODEL + 0x5C] * 2 + [
        MODEL + 0x1000 + 0xB4
    ] * 2 or [args[0] for args in payloads(events, "trail")] != [
        TRAILS + 0x200,
        TRAILS + 0x100,
    ]:
        raise ValueError("cached coordinate/mask or live model/trail reload differs")
    count += 1
    setup(
        machines,
        state=9,
        weapons=((1, 0), (1, 1), (1, 2)),
        changes={("trail", 0): [change(A + 0x11C, "<I", WEAPONS + 108)]},
    )
    if len(payloads(execute(machines), "trail")) != 1:
        raise ValueError("weapon group termination cached the old kind")
    return count + 1


def observation(machine):
    return dict(
        flags=read(machine, A, "<I")[0],
        head=list(read(machine, MODEL + 0x15C, "<3h")),
        travel=read(machine, TRAVEL, "<i")[0],
        effort=read(machine, STATS + 10, "<H")[0],
        tracked=read(machine, TRACKED, "<I")[0] != 0,
        foot_points=list(read(machine, A + 0x120, "<8i")),
        pose=machine.pose,
        feet=list(machine.feet),
    )


def check_actual_update(machines, directory=None):
    count = 0
    for player, visible, suspended, action in itertools.product(
        (False, True), (False, True), (False, True), (0x100, 0x700, 0x900)
    ):
        row = case(
            player=player, visible=visible, flags=8 if suspended else 2, action=action
        )
        setup(machines, row=row, weapons=((1, 0), (1, 1)), actual_update=True)
        events = execute(machines)
        drawn = not suspended and (player or visible)
        if payloads(events, "draw") != ([(MODEL,)] if drawn else []) or read(
            machines[0], DRAW_COUNT, "<h"
        ) != (int(drawn),):
            raise ValueError("actual actor update and draw-list consumption disagree")
        if len(payloads(events, "trail")) != (2 if drawn and action == 0x900 else 0):
            raise ValueError("actual actor update and trail emission disagree")
        count += 1
    saved = 0
    if directory:
        with (directory / "jp-actor-tail-oracle.jsonl").open() as records:
            for line in records:
                row = json.loads(line)
                setup(machines, row=row, actual_update=True)
                execute(machines)
                if observation(machines[0]) != row["expected"]:
                    raise ValueError(
                        f"actor tail differs through complete frame: {saved}"
                    )
                saved += 1
    return count, saved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before actor frame checks")
    code = compile_fixture(
        ROOT / "src/game.exe/actor_frame.c", CODE, ("ActorCount", "VisibleActorCount")
    )
    machines = [
        FrameMachine(original),
        FrameMachine(rebuilt),
        FrameMachine(original, code),
    ]
    print(
        f"Actor frame: {check_gates(machines)} drawing/shadow/weapon gates pass original/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Actor trails: {check_trails(machines)} sampling/ring steps pass original/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Actor frame: {check_live_state(machines)} live-state changes pass original/rebuilt/independent C",
        flush=True,
    )
    actual, saved = check_actual_update(machines, args.private)
    print(
        f"Actual UpdateActor through frame: {actual} owned and {saved} saved JP tail cases pass original/rebuilt/independent C",
        flush=True,
    )


if __name__ == "__main__":
    main()
