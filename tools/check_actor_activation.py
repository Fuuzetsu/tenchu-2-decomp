#!/usr/bin/env python3
"""Check complete actor activation and replay the existing JP activation records.

Uses the existing instruction, math, ABI and guarded-memory fixtures. Action,
weapon and pose calls retain the recorder's supplied boundaries. Optional body
integration executes real collision allocation/removal. No ordinary play claimed.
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
from check_actor_actions import SET_ACTION
from check_actor_helpers import SET_COLLISION, SET_WEAPON
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read, write
from check_actor_thinking import ThinkingMachine
from check_geometry import DIRECTION, ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned

ENTRY, DISTANCE, POSE = 0x8001E318, 0x8002F428, 0x8001ACDC
LIST, LIMIT, COUNT = 0x800C2F58, 0x8008E7D4, 0x8008E7D6
PACKETS, DEPTH, TICK, FOCUS, VIEW = (
    0x8008EA90,
    0x8008EA98,
    0x8008EAA4,
    0x8008EBD4,
    0x80094608,
)
A, M, CODE, STRIDE = 0x80110000, 0x80120000, 0x801A0000, 0x200
BOUNDARIES = {
    DISTANCE: ("distance", 2),
    DIRECTION: ("direction", 3),
    SET_ACTION: ("action", 3),
    SET_WEAPON: ("weapon", 2),
    SET_COLLISION: ("body", 2),
    POSE: ("pose", 2),
}


class ActivationMachine(ThinkingMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.code = code
        if code:
            put(self, CODE, code)
        for entry in (ENTRY, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address == ENTRY:
            if self.code:
                cpu.reg_write(mips.UC_MIPS_REG_PC, CODE)
            return
        name, count = BOUNDARIES[address]
        index = self.calls[name]
        self.calls[name] += 1
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        if address == DIRECTION:
            args = tuple(signed(value) for value in args)
            observed = ()
        elif address == DISTANCE:
            observed = tuple(read(self, at, "<4i") for at in args)
            args = (args[0],)  # The second pointer is the caller's local eye copy.
        else:
            args = (args[0], *(short(value) for value in args[1:]))
            actor = args[0] - 0x78 if address == POSE else args[0]
            observed = (
                get(self, actor, 360),
                read(self, read(self, actor + 0x2C, "<I")[0], "<4i"),
            )
        self.events.append((name, args, observed, read(self, LIMIT, "<h")[0]))
        if address == SET_ACTION:
            write(self, args[0] + 0x78, "<h", args[1])
        elif address == SET_COLLISION:
            self.bodies[(args[0] - A) // STRIDE] = args[1]
        for at, value in self.changes.get((name, index), ()):
            put(self, at, value)
        if address in (DISTANCE, DIRECTION):
            if index not in self.replies.get(name, {}):
                return
            result = self.replies[name][index]
        elif address == SET_COLLISION and self.actual_body:
            return
        else:
            result = 0
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def actor(**changes):
    row = dict(
        flags=0,
        kind=0,
        health=100,
        position=[24000, 0, 0],
        home=[0, 0, 0],
        action=0x100,
        loops=-1,
        turn=0,
        next=3,
        position_pad=12345,
        home_pad=-12345,
        previous_pad=-77,
        width=801,
        height=1801,
    )
    row.update(changes)
    return row


def setup(
    machines,
    rows=(),
    *,
    budget=6,
    packets=None,
    view=16000,
    depth=None,
    tick=30,
    eye=(0, 0, 0),
    look=(0, 0, 4000),
    focus=None,
    count=None,
    replies=None,
    changes=None,
    actual_body=False,
):
    capacity = max(len(rows), 1)
    regions = (
        (A - 8, capacity * STRIDE + 16),
        (M - 8, capacity * STRIDE + 16),
        (LIST - 8, 176),
        (COLLISIONS - 8, 64 * 48 + 16),
    )
    owned(machines, regions)
    for machine in machines:
        machine.regions = regions
        machine.rows = rows
        machine.replies, machine.changes = replies or {}, changes or {}
        machine.actual_body = actual_body
        for i, row in enumerate(rows):
            at, model = A + i * STRIDE, M + i * STRIDE
            put(machine, at, bytes(360))
            write(machine, at, "<IB", row["flags"], row["kind"])
            write(machine, at + 8, "<h", row["health"])
            write(machine, at + 12, "<2H", row["width"] & 65535, row["height"] & 65535)
            write(machine, at + 0x2C, "<I", at + 0x180)
            write(machine, at + 0x180, "<4i", *row["position"], row["position_pad"])
            write(machine, at + 0x1C, "<4i", *row["position"], row["previous_pad"])
            write(machine, at + 0x3C, "<4i", *row["home"], row["home_pad"])
            write(machine, at + 0x60, "<I", model)
            write(machine, at + 0x78, "<h", row["action"])
            write(machine, at + 0x7C, "<h", row["loops"])
            write(machine, at + 0xD8, "<2h", row["next"], row["turn"])
            write(machine, model + 0xB2, "<h", -1)
            write(machine, LIST + i * 4, "<I", at)
        write(machine, COLLISION_COUNT, "<h", 0)
        write(machine, LIMIT, "<2h", budget, len(rows) if count is None else count)
        write(
            machine,
            PACKETS,
            "<i",
            0x12C78 - (budget + 1) * 5000 if packets is None else packets,
        )
        write(machine, DEPTH, "<i", view // 16 if depth is None else depth)
        write(machine, TICK, "<i", tick)
        write(machine, FOCUS, "<I", 0 if focus is None else A + focus * STRIDE)
        write(machine, VIEW, "<8i", *eye, *look, 123, 0)


def execute(machines):
    snapshots = []
    for machine in machines:
        before = {at: get(machine, at, size) for at, size in machine.regions}
        machine.events, machine.calls = [], Counter()
        machine.bodies = [None] * len(machine.rows)
        machine.checked_call(ENTRY)
        after = [get(machine, at, size) for at, size in machine.regions]
        for (at, _), region in zip(machine.regions, after, strict=True):
            if (region[:8], region[-8:]) != (before[at][:8], before[at][-8:]):
                raise ValueError(f"activation changed owned guards at {at:#x}")
        snapshots.append(
            (
                after,
                [
                    get(machine, at, size)
                    for at, size in (
                        (LIMIT - 8, 20),
                        (COLLISION_COUNT - 8, 18),
                        (PACKETS - 8, 36),
                        (FOCUS - 8, 20),
                        (VIEW - 8, 48),
                    )
                ],
                machine.events[:],
                machine.bodies[:],
            )
        )
    if any(value != snapshots[0] for value in snapshots[1:]):
        raise ValueError(
            "activation builds differ in full owned memory or boundary-time state"
        )
    return machines[0].events


def calls(events, name):
    return [event[1] for event in events if event[0] == name]


def change(at, fmt, *values):
    return at, struct.pack(fmt, *values)


def check_budget(machines):
    count = 0
    samples = [
        (budget, 0x12C78 - (desired + 1) * 5000)
        for budget, desired in itertools.product(
            (-32768, -1, 0, 3, 4, 5, 7, 8, 9, 32767), (-32768, -1, 0, 4, 5, 8, 9, 32767)
        )
    ]
    samples += list(
        itertools.product((4, 8), (-2147483648, -1, 0, 76919, 76920, 81920, 2147483647))
    )
    for budget, packets in samples:
        difference = signed(0x12C78 - packets)
        desired = short(
            (-(abs(difference) // 5000) if difference < 0 else difference // 5000) - 1
        )
        expected = (
            budget + 1
            if budget < 8 and budget < desired
            else budget - 1
            if budget > 4 and budget > desired
            else budget
        )
        setup(machines, budget=budget, packets=packets)
        execute(machines)
        if read(machines[0], LIMIT, "<h") != (short(expected),):
            raise ValueError(
                "packet budget division, narrowing or gradual adjustment differs"
            )
        count += 1
    for tick in (-2147483648, -60, -31, -30, -1, 0, 1, 29, 30, 31, 2147483647):
        setup(machines, [actor()], tick=tick)
        events = execute(machines)
        if calls(events, "body") != ([(A, 0)] if tick % 30 == 0 else []) or read(
            machines[0], A, "<I"
        )[0] != (8 if tick % 30 == 0 else 0):
            raise ValueError("signed activation cadence or skipped-tick state differs")
        count += 1
    for amount in (-32768, -1, 0):
        setup(machines, [actor()], count=amount)
        if calls(execute(machines), "body") or read(machines[0], A, "<I") != (0,):
            raise ValueError("nonpositive actor count reached actor lifecycle calls")
        count += 1
    return count


def check_partitions(machines):
    health = (100, 0, 100, 0, 0, 100)
    rows = [actor(health=value) for value in health] + [
        actor(flags=8, health=value, position=[18000, 0, 0]) for value in health
    ]
    setup(machines, rows)
    events = execute(machines)
    expected = [(A + i * STRIDE, 0) for i in (4, 1, 3, 2, 0, 5)] + [
        (A + i * STRIDE, 1) for i in (6, 11, 8, 9, 10, 7)
    ]
    if calls(events, "body") != expected or read(machines[0], COUNT, "<h") != (12,):
        raise ValueError("corpse/living partition order or fixed population differs")
    # All six retire, but their old count still leaves no new heading-based slots.
    setup(
        machines,
        [actor() for _ in range(6)] + [actor(flags=8, position=[-24000, 0, 0])],
    )
    events = execute(machines)
    if calls(events, "body") != [(A + i * STRIDE, 0) for i in range(6)] or calls(
        events, "direction"
    ):
        raise ValueError(
            "retirement incorrectly replenished the captured activation budget"
        )
    for suspended in (False, True):
        rows = [
            actor(
                flags=8 if suspended else 0,
                health=0 if i & 1 else 100,
                position=[18000 if suspended else 24000, 0, 0],
            )
            for i in range(36)
        ]
        setup(machines, rows)
        events = execute(machines)
        if (
            len(calls(events, "body")) != 36
            or len(set(args[0] for args in calls(events, "body"))) != 36
        ):
            raise ValueError("full 36-entry activation partition lost an actor")
    return 4


def check_ranges(machines):
    count = 0
    for suspended, y in itertools.product(
        (False, True),
        (-2147483648, -16001, -16000, -15999, 0, 15999, 16000, 16001, 2147483647),
    ):
        setup(
            machines,
            [
                actor(
                    flags=8 if suspended else 0,
                    position=[18000 if suspended else 24000, y, 0],
                )
            ],
        )
        events = execute(machines)
        inside = signed(abs(y)) < 16000
        if calls(events, "body") != ([(A, int(suspended))] if inside else []):
            raise ValueError(
                "vertical range boundary or INT_MIN absolute value differs"
            )
        count += 1
    for health, loops, visible, distance in itertools.product(
        (-1, 0, 1),
        (-32768, -1),
        (False, True),
        (11999, 12000, 12001, 19999, 20000, 20001),
    ):
        row = actor(health=health, loops=loops, flags=0x100000 if visible else 0)
        setup(
            machines,
            [row] + [actor(kind=0x80) for _ in range(6)],
            budget=4,
            replies={"distance": {0: distance}},
        )
        events = execute(machines)
        retire = (
            distance >= 20000
            or not visible
            and (distance > 12000 or health == 0 and loops == -32768)
        )
        if calls(events, "body") != ([(A, 0)] if retire else []):
            raise ValueError(
                "active range, excess budget, visibility or finished corpse gate differs"
            )
        count += 1
    for health, distance, angle in itertools.product(
        (-32768, -1, 0, 1),
        (12000, 12001, 15999, 16000, 19999, 20000, 32767),
        (-32768, -1025, -1024, 0, 1024, 1025, 32767),
    ):
        setup(
            machines,
            [actor(flags=8, health=health)],
            replies={"distance": {0: distance}, "direction": {0: 0, 1: angle}},
        )
        events = execute(machines)
        activate = (
            16000 <= distance < 20000
            or health != 0
            and distance > 12000
            and abs(angle) > 1024
        )
        if (
            calls(events, "body") != ([(A, 1)] if activate else [])
            or calls(events, "weapon") != ([(A, 2)] if activate and health > 0 else [])
            or calls(events, "pose") != ([(A + 0x78, 0)] if activate else [])
        ):
            raise ValueError(
                "suspended range band, heading, signed health or resume sequence differs"
            )
        count += 1
    for suspended, kind, focus in itertools.product(
        (False, True), (0, 0x1E, 0x5E, 0x5F, 0x7E, 0x7F, 0x80, 0xFE, 0xFF), (None, 0)
    ):
        setup(
            machines,
            [
                actor(
                    flags=8 if suspended else 0,
                    kind=kind,
                    position=[18000 if suspended else 24000, 0, 0],
                )
            ],
            focus=focus,
        )
        exempt = not suspended and (
            focus == 0 or kind & 0x5E == 0x5E or kind & 0x80 != 0
        )
        if calls(execute(machines), "body") != (
            [] if exempt else [(A, int(suspended))]
        ):
            raise ValueError(
                "kind/focus exemptions were applied to the wrong partition"
            )
        count += 1
    return count


def check_home_and_callbacks(machines):
    count = 0
    for health, flags, home_distance in itertools.product(
        (-1, 0, 1), (0, 0x40), (19999, 20000, 20001)
    ):
        row = actor(health=health, flags=flags, home=[-24000, -2000, 500])
        setup(machines, [row], replies={"distance": {0: 24000, 1: home_distance}})
        events = execute(machines)
        reset = health != 0 and home_distance > 20000
        position = (
            (*row["home"], row["position_pad"])
            if reset
            else (*row["position"], row["position_pad"])
        )
        previous = position if reset else (*row["position"], row["previous_pad"])
        home = position if health == 0 else (*row["home"], row["home_pad"])
        if (
            (
                read(machines[0], A + 0x180, "<4i"),
                read(machines[0], A + 0x1C, "<4i"),
                read(machines[0], A + 0x3C, "<4i"),
            )
            != (position, previous, home)
            or calls(events, "action")
            != ([(A, 0x100 if flags else 0, 1)] if reset else [])
            or read(machines[0], A + 0xD8, "<2h") != ((0, 1) if reset else (3, 0))
        ):
            raise ValueError(
                "home/reset threshold, XYZ versus four-word copies or patrol reset differs"
            )
        count += 1
    setup(
        machines,
        [actor(), actor(flags=8, position=[18000, 0, 0])],
        changes={("body", 0): [change(COUNT, "<h", 0), change(LIST + 4, "<I", 0)]},
    )
    if calls(execute(machines), "body") != [(A, 0), (A + STRIDE, 1)]:
        raise ValueError("partition traversal reread the live actor count/list")
    count += 1
    setup(
        machines,
        [actor(), actor()],
        changes={("body", 0): [change(FOCUS, "<I", A + STRIDE)]},
    )
    if calls(execute(machines), "body") != [(A, 0)]:
        raise ValueError("retirement cached the camera owner")
    count += 1
    setup(
        machines,
        [actor(), actor(flags=8, position=[18000, 0, 0])],
        eye=(1, 2, 3),
        look=(4, 5, 6),
        changes={("body", 0): [change(VIEW, "<6i", 100, 200, 300, 400, 500, 600)]},
    )
    events = execute(machines)
    if calls(events, "direction")[0] != (300, 300, 0) or any(
        event[2][1] != (1, 2, 3, 4) for event in events if event[0] == "distance"
    ):
        raise ValueError("cached four-word eye or live heading reads differ")
    count += 1
    setup(
        machines,
        [actor(home=[-24000, 0, 0])],
        changes={
            ("action", 0): [change(A, "<I", 0x400000), change(A + 0xD8, "<2h", 77, 88)]
        },
    )
    execute(machines)
    if read(machines[0], A, "<I") != (0x400008,) or read(
        machines[0], A + 0xD8, "<2h"
    ) != (0, 1):
        raise ValueError("retirement lost live action flags or final patrol reset")
    count += 1
    setup(
        machines,
        [actor(flags=8, position=[18000, 0, 0])],
        changes={("weapon", 0): [change(A, "<I", 0x400000), change(A + 8, "<h", 0)]},
    )
    events = execute(machines)
    if [event[0] for event in events if event[0] in ("weapon", "body", "pose")] != [
        "weapon",
        "body",
        "pose",
    ] or read(machines[0], A, "<I") != (0x400000,):
        raise ValueError("resume rewrote callback flags or reordered collision/pose")
    return count + 1


def check_body_lifecycle(machines):
    count = 0
    for health in (-1, 0, 100):
        setup(
            machines,
            [actor(flags=8, health=health, position=[18000, 0, 0])],
            actual_body=True,
        )
        for step, x in enumerate((18000, 24000, 18000)):
            for machine in machines:
                write(machine, A + 0x180, "<i", x)
            events = execute(machines)
            enabled = step != 1
            index = 1 if step == 2 else 0
            if (
                calls(events, "body") != [(A, int(enabled))]
                or read(machines[0], M + 0xB2, "<h") != (index if enabled else -1,)
                or read(machines[0], COLLISION_COUNT, "<h") != (2 if step == 2 else 1,)
            ):
                raise ValueError(
                    "actual body collision did not allocate/disable/reactivate"
                )
            record = COLLISIONS + index * 48
            if (
                read(machines[0], record, "<I") != (M + 0x5C,)
                or read(machines[0], record + 26, "<H3h")
                != (
                    0x2000 if enabled else 0x2400,
                    400,
                    225 if health == 0 else 900,
                    400,
                )
                or read(machines[0], record + 36, "<I") != (A,)
            ):
                raise ValueError(
                    "actual body ownership, flags or corpse height differs"
                )
            count += 1
    return count


def replay(machines, directory):
    count = 0
    with (directory / "jp-activation-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            rows = [
                actor(**entry, position_pad=0, home_pad=0, previous_pad=0)
                for entry in row["actors"]
            ]
            setup(
                machines,
                rows,
                budget=row["budget"],
                view=row["view"],
                eye=row["eye"],
                look=row["look"],
                focus=row["focus"],
                tick=row["tick"],
            )
            execute(machines)
            observed = []
            for i in range(len(rows)):
                at = A + i * STRIDE
                observed.append(
                    dict(
                        flags=read(machines[0], at, "<I")[0],
                        position=list(read(machines[0], at + 0x180, "<3i")),
                        previous=list(read(machines[0], at + 0x1C, "<3i")),
                        home=list(read(machines[0], at + 0x3C, "<3i")),
                        action=read(machines[0], at + 0x78, "<h")[0],
                        turn=read(machines[0], at + 0xDA, "<h")[0],
                        next=read(machines[0], at + 0xD8, "<h")[0],
                        body=machines[0].bodies[i],
                    )
                )
            if observed != row["expected"]:
                raise ValueError(f"saved JP activation record {count} differs")
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before activation checks")
    code = compile_fixture(
        ROOT / "src/game.exe/actor_activation.c",
        CODE,
        ("ActiveActorLimit", "ActorCount"),
    )
    machines = [
        ActivationMachine(original),
        ActivationMachine(rebuilt),
        ActivationMachine(original, code),
    ]
    print(
        f"Actor activation: {check_budget(machines)} budget/cadence and {check_partitions(machines)} partition/capacity cases pass original/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Actor activation: {check_ranges(machines)} range/health/heading and {check_home_and_callbacks(machines)} home/live-state cases pass original/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Actual body collision: {check_body_lifecycle(machines)} allocation/retirement/reactivation steps pass",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP activation oracle: {replay(machines, args.private)} twelve-actor cases pass original/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
