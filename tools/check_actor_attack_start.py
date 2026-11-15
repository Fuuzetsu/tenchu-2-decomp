#!/usr/bin/env python3
"""Check the attack starter, including the complete paired stealth setup.

Reuses the existing entry and stealth oracles, motion loader and bounded MIPS
machine. Target search, root, equipment, collision and kill notifications retain
their original supplied boundaries. Motion selection and velocity run directly.
Entry records stop at the original internal marker; separate stealth records and
owned cases execute through return. This is not ordinary-play evidence.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_actions import load_actor_motions
from check_actor_input import assert_record
from check_actor_setup import read, write
from check_actor_start import (
    ACTOR,
    MODEL,
    MANAGER,
    STATS,
    CONTROLS,
    CLIPS,
    POSITION,
    ROTATION,
    ACTION,
    SPEED,
    SELECT,
    StartMachine,
    base,
    context,
    setup,
    observation,
)
from check_actor_thinking import SAVED
from check_geometry import ROOT, RETURN, MOVE_SPEED, short, signed
from check_graphics import get, put

ATTACK, DRAFT, STEALTH = 0x80023010, 0x801F0000, 0x800232AC
FIND, VULNERABLE, DIRECTION = 0x8001C4C8, 0x800200D4, 0x8002F4AC
DRAW, WEAPON, BODY, KILL = 0x8001F768, 0x8001F728, 0x8001EB44, 0x8002D4F8
EVENT_TABLE, EVENT, ORIGIN = 0x800D7430, 0x8008E7F8, 0x800C2FF8
CHARACTER, DAMAGE, ACTIONS = 0x8008E9BE, 0x8008E9CC, 0x80083540
TARGET, TP, TR, TM, TC = 0x80182000, 0x80183000, 0x80183040, 0x80190000, 0x80192000
REGISTRY, EVENTS = 0x801A1000, 0x801A0000
BUFFERS = (
    (ACTOR, 360),
    (MODEL, 0x1000),
    (CONTROLS, 420),
    (STATS, 64),
    (TARGET, 360),
    (TP, 16),
    (TR, 8),
    (TM, 0x1000),
    (TC, 420),
    (ORIGIN, 16),
)


class AttackMachine(StartMachine):
    def __init__(self, image, entry):
        super().__init__(image)
        self.entry = entry
        self.present = False
        self.direction = None
        self.vulnerable = None
        self.partial = False
        self.style = None
        self.sequence = []
        for address in (
            FIND,
            VULNERABLE,
            DIRECTION,
            DRAW,
            WEAPON,
            BODY,
            KILL,
            SELECT,
            entry + STEALTH - ATTACK,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address == self.entry + STEALTH - ATTACK:
            self.style = cpu.reg_read(mips.UC_MIPS_REG_S0)
            if self.partial:
                cpu.reg_write(mips.UC_MIPS_REG_PC, RETURN)
            return
        if address == FIND:
            self.calls.append(["find", args[0], signed(args[1])])
            result = TARGET if self.present else 0
        elif address == VULNERABLE:
            self.calls.append(["vulnerable", args[0]])
            if self.vulnerable is None:
                return
            result = self.vulnerable
        elif address == DIRECTION:
            self.calls.append(
                ["direction", signed(args[0]), signed(args[1]), short(args[2])]
            )
            if self.direction is None:
                return
            result = self.direction
        elif address == DRAW:
            if args[0] != 0:
                raise ValueError("attack starter used the wrong weapon draw mode")
            self.calls.append(["draw"])
            write(self, ACTOR, "<I", read(self, ACTOR, "<I")[0] | 0x40)
            result = None
        elif address in (WEAPON, BODY, KILL):
            name = {WEAPON: "weapon", BODY: "body", KILL: "kill"}[address]
            self.calls.append(
                [name, args[0], args[1] if address == KILL else short(args[1])]
            )
            self.sequence.append((name, state(self)))
            result = None
        elif address == SELECT:
            if args[0] == TARGET + 0x78:
                self.calls.append(["select", args[0], short(args[1])])
                self.sequence.append(("select", state(self)))
            return
        else:
            return super().boundary(cpu, address, size, data)
        if result is not None:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def attack(self):
        self.style = None
        self.sequence.clear()
        if not self.partial:
            self.checked_call(self.entry)
            return
        saved = [0x12340000 + i * 17 for i in range(len(SAVED))]
        for register, value in zip(SAVED, saved):
            self.cpu.reg_write(register, value)
        self.call(self.entry)
        if self.style is None and (
            self.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
            or [self.cpu.reg_read(r) for r in SAVED] != saved
        ):
            raise ValueError("returning attack entry did not preserve its ABI")


def initialize(machine, row):
    context(machine)
    for address, size in BUFFERS[4:]:
        put(machine, address - 8, b"\x69" * 8 + bytes(size) + b"\x96" * 8)
    setup(machine, row)
    for address, pointer in (
        (TARGET + 0x2C, TP),
        (TARGET + 0x30, TR),
        (TARGET + 0x60, TM),
        (TM, TM + 0x1000),
    ):
        write(machine, address, "<I", pointer)
    write(machine, TM + 0x1006, "<h", 20)
    write(machine, TARGET + 0x78, "<4h5I", 0, 3, -1, 0, 0x12345, CLIPS, TM, 0, TC)
    target = row.get("target")
    machine.present = target is not None
    if target:
        write(
            machine, TARGET, "<IB3xh", target["flags"], target["kind"], target["health"]
        )
        write(machine, TARGET + 0x78, "<h", target["action"])
        write(machine, TP, "<4i", *target["position"], -8765432)
        write(machine, TR, "<4h", 12, target["angle"], 34, -4321)
    write(machine, TARGET + 0x34, "<4h", 4, 5, 6, -123)
    write(machine, EVENT, "<I", 0)
    write(machine, DAMAGE, "<i", row.get("damage", 0))
    write(machine, CHARACTER, "<h", row.get("hero", 0))
    write(machine, STATS + 8, "<B", row.get("penalties", 0))
    machine.direction = row.get("direction")
    machine.vulnerable = row.get("vulnerable")
    machine.partial = False


def actor_state(machine, actor, position, rotation, model):
    clip = read(machine, actor + 0x84, "<I")[0]
    return dict(
        flags=read(machine, actor, "<I")[0],
        health=read(machine, actor + 8, "<h")[0],
        target=bool(read(machine, actor + 0x5C, "<I")[0]),
        position=list(read(machine, position, "<3i")),
        rotation=list(read(machine, rotation, "<3h")),
        velocity=list(read(machine, actor + 0x34, "<3h")),
        root_rotation=list(read(machine, model + 0xAC, "<3h")),
        root_position=list(read(machine, model + 0x74, "<3i")),
        mask=read(machine, actor + 0x80, "<I")[0],
        motion=read(machine, actor + 0x78, "<h")[0],
        clip=read(machine, clip, "<h")[0],
        frame=read(machine, actor + 0x7A, "<h")[0],
        loops=read(machine, actor + 0x7C, "<h")[0],
        state=read(machine, actor + 5, "<B")[0],
    )


def state(machine):
    return dict(
        actor=actor_state(machine, ACTOR, POSITION, ROTATION, MODEL),
        victim=actor_state(machine, TARGET, TP, TR, TM),
        action=read(machine, ACTION, "<h")[0],
        mode=read(machine, SPEED, "<h")[0],
        origin=list(read(machine, ORIGIN, "<3i")),
        event=read(machine, EVENT, "<I")[0],
        penalties=read(machine, STATS + 8, "<B")[0],
        story_damage=read(machine, DAMAGE, "<i")[0],
    )


def snapshot(machine):
    return [get(machine, address - 8, size + 16) for address, size in BUFFERS]


def setup_manager(machine, actor, model, control, clip, action, registry=0):
    write(
        machine,
        actor + 0x78,
        "<4h5I",
        action,
        2,
        0,
        0,
        0x12345,
        clip,
        model,
        registry,
        control,
    )


def owned_normal(machines):
    count = 0
    for flags, old, request, bits, blocked, reply in itertools.product(
        (0, 0x40, 0x1000, 0x1040),
        (0x100, 0x200, 0x600),
        (0x103, 0x111, 0x112, 0x702),
        range(16),
        (0, -1),
        (-1, 0x10000),
    ):
        row = base(
            flags=flags,
            old=old,
            action=request,
            input=bits * 16,
            blocked=blocked,
            player=False,
        )
        expected_action, mode, frame, calls, replies = request, -1, 2, [], []
        if not flags & 0x40:
            if not flags & 0x1000:
                expected_action, mode = 0x700, 1
                if old == 0x200:
                    calls, replies = [["change", 0x700, 1]], [(reply, None)]
                    if short(reply) >= 0:
                        frame = -10
        elif not (flags & 0x1000 and blocked):
            mode = 0
            selected = (
                0x911
                if old == 0x600 or request == 0x702
                else 0x914
                if old == 0x200
                else 0x910
                if request == 0x111
                else 0x913
                if request == 0x112
                else (0x915 if bits & 4 else 0x900)
                if bits & 1
                else 0x907
                if bits & 2
                else 0x90A
                if bits & 8
                else 0x900
            )
            calls = [["change", selected, 0 if selected == 0x911 else 1]]
            replies = [(reply, None)]
            expected_action = old if short(reply) < 0 else selected
            if short(reply) >= 0:
                calls.append(["root"])
        for machine in machines:
            initialize(machine, row)
            write(machine, CLIPS, "<6h", 70, 30, 0, 0, 0, 0)
            setup_manager(machine, ACTOR, MODEL, CONTROLS, CLIPS, old)
            before = snapshot(machine)
            machine.changes = replies[:]
            machine.attack()
            wanted = dict(
                observation(machine),
                action=expected_action,
                mode=mode,
                frame=frame,
                motion=old,
                velocity=row["velocity"],
                flags=flags,
                history=row["history"],
                roots=calls.count(["root"]),
            )
            assert_record(observation(machine), wanted, f"normal attack {row}")
            if machine.calls != calls or machine.changes or machine.style is not None:
                raise ValueError(
                    f"attack priority/call order differs: {machine.calls} != {calls}"
                )
            before[0] = bytearray(before[0])
            struct.pack_into("<h", before[0], 8 + 0x7A, frame)
            if snapshot(machine) != before:
                raise ValueError(
                    "normal attack changed an unrelated field or buffer guard"
                )
        count += 1
    return count


def stealth_row(**changes):
    return base(
        flags=0x40,
        target=dict(
            kind=0x22,
            flags=0,
            health=30,
            action=0,
            position=[1000, -1000, 2500],
            angle=0,
        ),
        **changes,
    )


def owned_stealth_case(machines, row, style, fallback=0x900, draw=False):
    pairs = (
        (0x926, 0xB16),
        (0x924, 0xB14),
        (0x925, 0xB15),
        (0x920, 0xB10),
        (0x921, 0xB11),
        (0x922, 0xB12),
        (0x923, 0xB13),
    )
    for machine in machines:
        if read(machine, ACTIONS, "<14h") != tuple(
            value for pair in pairs for value in pair
        ):
            raise ValueError("reviewed stealth action table differs")
        initialize(machine, row)
        machine.changes = [(fallback, None)] if style is None else []
        setup_manager(machine, ACTOR, MODEL, CONTROLS, CLIPS, row["old"], REGISTRY)
        write(machine, CLIPS, "<6hI", 70, 30, 0, 0, 0, 0, 0)
        # The original search ignores registry terminators and uses the attacker.
        write(machine, REGISTRY, "<hhI", -1, -1, 0)
        for index, (_, victim_action) in enumerate(pairs):
            clip = CLIPS + (index + 1) * 128
            write(
                machine,
                clip,
                "<6hI",
                100 + index,
                40,
                0,
                row.get("blend", 7),
                101,
                -13,
                clip + 96,
            )
            write(
                machine,
                REGISTRY + (index + 1) * 8,
                "<hhI",
                victim_action,
                100 + index,
                clip,
            )
        for index in range(21):
            write(machine, EVENT_TABLE + index * 4, "<I", EVENTS + index * 8)
            write(
                machine,
                EVENTS + index * 8,
                "<hBBhBB",
                2,
                row.get("effect", 0),
                21,
                -1,
                4,
                0,
            )
        expected = state(machine)
        expected["actor"]["flags"] |= 0x40 if draw else 0
        before = [bytearray(data) for data in snapshot(machine)]

        def patch(address, fmt, *values):
            for index, (start, size) in enumerate(BUFFERS):
                if start <= address < start + size:
                    struct.pack_into(fmt, before[index], address - start + 8, *values)
                    return
            raise ValueError("owned mutation outside guarded buffers")

        patch(ACTOR, "<I", expected["actor"]["flags"])
        if style is None:
            expected["action"], expected["mode"] = fallback, 0
        else:
            target = row["target"]
            action, victim_action = pairs[style]
            clip = CLIPS + (style + 1) * 128
            event = EVENTS + (row.get("hero", 0) * 7 + style) * 8
            if row.get("effect", 0) == 0 and target["flags"] & 3 == 2:
                event += 4
            penalties = row.get("penalties", 0)
            if style in (0, 1) and penalties and row["flags"] & 2:
                penalties -= 1
            write(machine, CONTROLS + 400, "<4h", 4, 5, 6, -123)
            machine.call(MOVE_SPEED, CONTROLS + 400, 101, -13, row["angle"])
            velocity = list(read(machine, CONTROLS + 400, "<3h"))
            # Clear only the scratch result; these bytes are not motion controls.
            put(machine, CONTROLS + 400, bytes(20))
            expected.update(
                action=action,
                mode=1,
                event=event,
                penalties=penalties,
                origin=[1000, -1000, 2000],
                story_damage=signed(
                    row.get("damage", 0) + (target["health"] + 100) * 10
                ),
            )
            expected["actor"]["target"] = True
            expected["victim"].update(
                health=0,
                state=11,
                position=[1000, target["position"][1], 2000],
                rotation=[12, row["angle"], 34],
                velocity=velocity,
                motion=victim_action,
                frame=short(-row.get("blend", 7)),
                loops=0,
                mask=0x80012345,
                clip=100 + style,
            )
            patch(ACTOR + 0x5C, "<I", TARGET)
            patch(TARGET + 8, "<h", 0)
            patch(TARGET + 5, "<B", 11)
            patch(TARGET + 0x34, "<3h", *velocity)
            patch(
                TARGET + 0x78,
                "<4hII",
                victim_action,
                short(-row.get("blend", 7)),
                0,
                0,
                0x80012345,
                clip,
            )
            patch(TP, "<i", 1000)
            patch(TP + 8, "<i", 2000)
            patch(TR + 2, "<h", row["angle"])
            patch(TC, "<I", clip + 96)
            patch(TC + 10, "<h", 40)
            patch(STATS + 8, "<B", penalties)
            patch(ORIGIN, "<4i", 1000, -1000, 2000, -1234567)
        machine.calls.clear()
        machine.attack()
        assert_record(state(machine), expected, f"owned paired attack {row}")
        if snapshot(machine) != before:
            for (address, _), actual, wanted in zip(BUFFERS, snapshot(machine), before):
                if actual != wanted:
                    offsets = [
                        i - 8 for i, (a, b) in enumerate(zip(actual, wanted)) if a != b
                    ]
                    raise ValueError(
                        f"paired attack unobserved fields {address:#x} + {offsets}"
                    )
        if machine.style != style or machine.changes:
            raise ValueError(
                f"stealth variant/restoration differs: {machine.style} != {style}"
            )
        if (["draw"] in machine.calls) != draw:
            raise ValueError("weapon draw eligibility/order differs")
        if style is not None:
            expected_tail = [
                ["weapon", TARGET, 3],
                ["body", TARGET, 0],
                ["select", TARGET + 0x78, -1],
                ["move", TARGET + 0x34, 101, -13, row["angle"]],
                ["kill", TARGET, ACTOR],
            ]
            if machine.calls[-5:] != expected_tail:
                raise ValueError(f"paired attack call order differs: {machine.calls}")
            for name, at_call in machine.sequence:
                if (
                    at_call["victim"]["health"] != 0
                    or at_call["action"] != expected["action"]
                ):
                    raise ValueError("paired victim/attacker requests changed too late")
                if at_call["victim"]["motion"] != (
                    pairs[style][1] if name == "kill" else row["target"]["action"]
                ):
                    raise ValueError(
                        "victim action changed before equipment/collision/selection"
                    )
                if (
                    at_call["story_damage"] != expected["story_damage"]
                    or at_call["event"] != expected["event"]
                ):
                    raise ValueError("stealth damage/events changed after notification")
        if (
            machine.calls
            and machine.calls[0][0] == "find"
            and machine.calls[0] != ["find", ACTOR, short(row.get("height", 1800))]
        ):
            raise ValueError("stealth search lost signed actor height")


def owned_stealth(machines):
    count = 0

    def check(row, style, fallback=0x900, draw=False):
        nonlocal count
        owned_stealth_case(machines, row, style, fallback, draw)
        count += 1

    for direction, style in (
        (-32768, 4),
        (-1537, 4),
        (-1536, 6),
        (-512, 6),
        (-511, 3),
        (0, 3),
        (511, 3),
        (512, 5),
        (1536, 5),
        (1537, 4),
        (32767, 4),
        (0x10000 + 511, 3),
        (0x18000, 4),
    ):
        check(stealth_row(direction=direction), style)
    for kind in range(256):
        row = stealth_row()
        row["target"]["kind"] = kind
        check(row, None if kind & 0xF0 in (0, 0x10, 0x60, 0x70, 0xE0, 0xF0) else 3)
    for desired, hero, map_id in itertools.product(range(7), range(3), (0, 12)):
        row = stealth_row(
            kind=hero,
            hero=hero,
            map=map_id,
            old=0x600 if desired == 1 else 0x200 if desired == 2 else 0x100,
            action=0x600 if desired == 1 else 0x200 if desired == 2 else 0x100,
            direction={4: 2048, 5: 1024, 6: -1024}.get(desired, 0),
        )
        row["target"]["action"] = 0x700 if desired == 0 else 0
        row["target"]["position"][1] = 0 if desired == 1 else -1000
        style = (
            (None if desired == 1 else 0)
            if hero == 2 and map_id == 12
            else 4
            if hero == 2 and desired == 0
            else desired
        )
        check(row, style, 0x911)
    for kind, desired in itertools.product(range(0x55, 0x5C), (1, 2, 3, 4, 5, 6)):
        row = stealth_row(
            kind=2,
            old=0x600 if desired == 1 else 0x200 if desired == 2 else 0x100,
            direction={4: 2048, 5: 1024, 6: -1024}.get(desired, 0),
        )
        row["target"]["kind"] = kind
        row["target"]["position"][1] = 0 if desired == 1 else -1000
        denied = kind in range(0x56, 0x5B) and desired in (1, 3, 4)
        check(row, None if denied else desired, 0x911 if desired == 1 else 0x900)
    for style, penalties, flags, effect, target_flags in itertools.product(
        (0, 1, 3), (0, 1, 255), (0x40, 0x42), (0, 1, 4), (0, 1, 2, 3)
    ):
        row = stealth_row(
            penalties=penalties, effect=effect, old=0x600 if style == 1 else 0x100
        )
        row["flags"] = flags
        row["target"].update(action=0x700 if style == 0 else 0, flags=target_flags)
        row["target"]["position"][1] = 0 if style == 1 else -1000
        check(row, style)
    for health, damage, blend, yaw in itertools.product(
        (-32768, -1, 0, 1, 32767),
        (0x7FFFFFFF, -0x80000000),
        (-32768, 32767),
        (0, -32768, 32767),
    ):
        row = stealth_row(damage=damage, blend=blend, angle=yaw, vulnerable=0x10001)
        row["target"]["health"] = health
        check(row, 3)
    for flags in (0x2000, 0x4000, 0x8000, 0x20000):
        row = stealth_row()
        row["flags"] |= flags
        check(row, None)
        row = stealth_row()
        row["target"]["flags"] |= flags
        check(row, None)
    for flags in (0, 0x1000):
        row = stealth_row()
        row["flags"] = flags
        if flags == 0:
            row["target"]["position"][1] = 0
        check(row, None, draw=True)
    for value in (0, 0x10000):
        check(stealth_row(vulnerable=value), None)
    for action in (0x70C, 0xA13):
        row = stealth_row()
        row["target"]["action"] = action
        check(row, None)
    for health in (-32768, -1, 0):
        row = stealth_row()
        row["target"]["health"] = health
        check(row, None)
    for blocked in (-32768, -1, 1, 32767):
        check(stealth_row(blocked=blocked), None)
    row = stealth_row(old=0x600)
    row["flags"] |= 0x1000
    row["target"]["position"][1] = 0
    check(row, 1)
    for height in (32768, 65535, 0, 32767):
        check(stealth_row(height=height), 3)
    return count


def restore_actor(machine, actor, position, rotation, model, control, registry, row):
    write(machine, actor, "<I", row["flags"])
    write(machine, actor + 5, "<B", row["state"])
    write(machine, actor + 8, "<h", row["health"])
    write(
        machine,
        actor + 0x5C,
        "<I",
        (TARGET if actor == ACTOR else ACTOR) if row["target"] else 0,
    )
    write(machine, position, "<3i", *row["position"])
    write(machine, rotation, "<3h", *row["rotation"])
    write(machine, actor + 0x34, "<3h", *row["velocity"])
    write(machine, model + 0xAC, "<3h", *row["root_rotation"])
    write(machine, model + 0x74, "<3i", *row["root_position"])
    setup_manager(
        machine,
        actor,
        model,
        control,
        CLIPS + row["clip"] * 128,
        row["motion"],
        registry,
    )
    write(machine, actor + 0x7A, "<2h", row["frame"], row["loops"])
    write(machine, actor + 0x80, "<I", row["mask"])


def replay(machines, directory):
    registries = load_actor_motions(machines, directory)
    entry_count = partial_count = stealth_count = 0
    with (directory / "jp-attack-entry-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            snapshots = []
            for machine in machines:
                initialize(machine, row)
                machine.changes = None
                setup_manager(
                    machine, ACTOR, MODEL, CONTROLS, 0, -2, registries[row["kind"]]
                )
                machine.checked_call(SELECT, MANAGER, row["old"])
                write(machine, MANAGER + 2, "<2h", row["frame"], row["loops"])
                machine.calls.clear()
                machine.partial = True
                machine.attack()
                observed = dict(
                    observation(machine),
                    draw=["draw"] in machine.calls,
                    stealth=machine.style,
                )
                assert_record(
                    observed, row["expected"], f"JP attack entry {entry_count}"
                )
                snapshots.append((snapshot(machine), machine.calls[:]))
            if snapshots[0] != snapshots[1]:
                raise ValueError(
                    "attack entry original/draft state or ordered calls differ"
                )
            entry_count += 1
            partial_count += row["expected"]["stealth"] is not None
    with (directory / "jp-stealth-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            snapshots = []
            for machine in machines:
                initialize(
                    machine,
                    base(
                        kind=row["hero"],
                        old=row["actor"]["motion"],
                        action=row["actor"]["motion"],
                        mode=0,
                        hero=row["hero"],
                        map=row["map"],
                        penalties=row["penalties"],
                    ),
                )
                for actor, position, rotation, model, control, kind, initial in (
                    (
                        ACTOR,
                        POSITION,
                        ROTATION,
                        MODEL,
                        CONTROLS,
                        row["hero"],
                        row["actor"],
                    ),
                    (TARGET, TP, TR, TM, TC, row["victim_kind"], row["victim"]),
                ):
                    write(machine, actor + 4, "<B", kind)
                    restore_actor(
                        machine,
                        actor,
                        position,
                        rotation,
                        model,
                        control,
                        registries[kind],
                        initial,
                    )
                machine.present, machine.changes = True, None
                machine.calls.clear()
                machine.attack()
                observed = state(machine)
                event = read(
                    machine, EVENT_TABLE + (row["hero"] * 7 + machine.style) * 4, "<I"
                )[0]
                observed["next"] = (observed.pop("event") - event) // 4
                observed["style"] = machine.style
                observed["calls"] = [
                    [call[0], *call[2:]] if call[0] in ("weapon", "body") else [call[0]]
                    for call in machine.calls
                    if call[0] in ("draw", "weapon", "body", "kill")
                ]
                assert_record(
                    observed, row["expected"], f"JP paired stealth {stealth_count}"
                )
                snapshots.append(
                    (snapshot(machine), machine.calls[:], machine.sequence[:])
                )
            if snapshots[0] != snapshots[1]:
                raise ValueError(
                    "paired stealth original/draft buffers or ordered states differ"
                )
            stealth_count += 1
    return entry_count, partial_count, stealth_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before attack checks")
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/actor_attack_start.c",
        DRAFT,
        ["CurrentAction", "CurrentInput", "CurrentActionSpeed", "CurrentStealthEvent"],
    )
    if (
        len(code) != 1596
        or code[STEALTH - ATTACK : STEALTH - ATTACK + 4]
        != original[STEALTH - 0x80011800 : STEALTH - 0x80011800 + 4]
    ):
        raise ValueError(
            "review the draft's internal stealth marker after layout changes"
        )
    machines = [AttackMachine(original, ATTACK), AttackMachine(rebuilt, DRAFT)]
    put(machines[1], DRAFT, code)
    print(
        f"Attack initiation: {owned_normal(machines)} owned normal cases pass",
        flush=True,
    )
    print(
        f"Paired stealth: {owned_stealth(machines)} owned cases pass through return",
        flush=True,
    )
    if args.private:
        entries, partial, stealth = replay(machines, args.private)
        print(
            f"Existing JP attack entry: {entries} pass ({partial} stop at the saved stealth boundary)",
            flush=True,
        )
        print(
            f"Existing JP paired stealth: {stealth} complete starts pass original/draft instructions",
            flush=True,
        )


if __name__ == "__main__":
    main()
