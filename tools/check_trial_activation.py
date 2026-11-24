#!/usr/bin/env python3
"""Check trial activation policy and carried body-collision lifetimes.

Retail, rebuilt and independent source execute distance/direction arithmetic and
optional collision allocation/removal. Action, equipment and pose calls remain
supplied boundaries. These CPU checks do not add ordinary-play evidence.
"""

from collections import Counter
import hashlib
import itertools
import json

from unicorn import mips_const as mips

from check_actor_activation import actor
from check_actor_setup import read, write
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_trial_actor_controls import ControlMachine
from check_trial_engine import bindings, independent_sources, same

A, M, FOCUS, STRIDE = 0x80110000, 0x80120000, 0x80130000, 0x200
ENTRY = "UpdateActorActivation"
NAMES = {
    "GetHorizontalDistance": "distance",
    "GetDirection": "direction",
    "SetActorAction": "action",
    "SetActorWeapon": "weapon",
    "SetActorCollision": "body",
    "PlayMotion": "pose",
}


class ActivationMachine(ControlMachine):
    boundaries = dict(
        GetHorizontalDistance=2,
        GetDirection=3,
        SetActorAction=3,
        SetActorWeapon=2,
        SetActorCollision=2,
        PlayMotion=2,
    )

    def boundary(self, cpu, address, size, data):
        name = self.leaf_names[address]
        label = NAMES[name]
        index = self.calls[label]
        self.calls[label] += 1
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(self.boundaries[name])
        )
        if label == "distance":
            observed = tuple(read(self, at, "<4i") for at in args)
            args = (args[0],)  # Normalize the copied eye's stack address.
        elif label == "direction":
            args, observed = tuple(map(signed, args)), ()
        else:
            args = (args[0], *map(short, args[1:]))
            at = args[0] - 0x78 if label == "pose" else args[0]
            observed = (
                get(self, at, 360),
                read(self, read(self, at + 0x2C, "<I")[0], "<4i"),
            )
        self.events.append((label, args, observed))
        if name not in self.leaves:
            return
        if label == "action":
            write(self, args[0] + 0x78, "<h", args[1])
        for at, fmt, values in self.changes.get((label, index), ()):
            write(self, at, fmt, *values)
        reply = self.leaves[name]
        if isinstance(reply, list):
            if not reply:
                raise ValueError(f"unexpected activation boundary: {label}")
            reply = reply.pop(0)
        for register in [mips.UC_MIPS_REG_V1] + [
            mips.UC_MIPS_REG_T0 + i for i in range(8)
        ]:
            cpu.reg_write(register, 0xA5A50000 + register)
        cpu.reg_write(mips.UC_MIPS_REG_V0, reply & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(
    machines,
    rows=(),
    *,
    budget=6,
    packets=None,
    tick=30,
    count=None,
    camera_state=9,
    focus=None,
    actual_body=False,
    replies=None,
    changes=None,
    eye=(0, 0, 0),
    look=(0, 0, 4000),
):
    for machine in machines:
        s = machine.symbols
        machine.regions = (
            (A, max(1, len(rows)) * STRIDE),
            (M, max(1, len(rows)) * STRIDE),
            (FOCUS, 360),
            (s["Actors"], 160),
            (s["ActorCollisions"], 64 * 48),
        )
        for at, size in machine.regions:
            put(machine, at - 8, b"\x69" * 8 + bytes(size) + b"\x96" * 8)
        machine.leaves = dict(SetActorAction=0, SetActorWeapon=0, PlayMotion=0)
        if not actual_body:
            machine.leaves["SetActorCollision"] = 0
        for name, values in (replies or {}).items():
            machine.leaves[name] = list(values)
        machine.changes = changes or {}
        for i, row in enumerate(rows):
            at, model = A + i * STRIDE, M + i * STRIDE
            write(machine, at, "<IBB", row["flags"], row["kind"], row.get("state", 1))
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
            write(machine, s["Actors"] + i * 4, "<I", at)
        write(machine, FOCUS + 5, "<B", camera_state)
        write(
            machine,
            s["CameraActor"],
            "<I",
            FOCUS if focus is None else A + focus * STRIDE,
        )
        write(machine, s["ActorCollisionCount"], "<h", 0)
        write(machine, s["ActiveActorLimit"], "<h", budget)
        write(machine, s["ActorCount"], "<h", len(rows) if count is None else count)
        write(
            machine,
            s["DrawPacketBytes"],
            "<i",
            signed(0x12C78 - (budget + 1) * 5000) if packets is None else packets,
        )
        write(machine, s["ModelDepthLimit"], "<i", 1000)
        write(machine, s["GameTick"], "<i", tick)
        write(machine, s["CameraReferenceView"], "<8i", *eye, *look, 123, 0)


def execute(machines):
    snapshots = []
    for machine in machines:
        machine.events, machine.calls = [], Counter()
        machine.call(ENTRY)
        for at, size in machine.regions:
            assert get(machine, at - 8, 8) == b"\x69" * 8
            assert get(machine, at + size, 8) == b"\x96" * 8
        snapshots.append(
            (
                [get(machine, at, size) for at, size in machine.regions],
                [
                    get(machine, machine.symbols[name], size)
                    for name, size in (
                        ("ActiveActorLimit", 2),
                        ("ActorCount", 2),
                        ("ActorCollisionCount", 2),
                        ("CameraActor", 4),
                        ("CameraReferenceView", 32),
                        ("DrawPacketBytes", 4),
                        ("ModelDepthLimit", 4),
                        ("GameTick", 4),
                    )
                ],
                machine.events[:],
            )
        )
    same(snapshots, "trial activation guarded state and ordered boundaries")
    return machines[0].events


def calls(events, name):
    return [event[1] for event in events if event[0] == name]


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
        assert read(machines[0], machines[0].symbols["ActiveActorLimit"], "<h") == (
            short(expected),
        )
        count += 1
    for tick in (-2147483648, -60, -31, -30, -1, 0, 1, 29, 30, 31, 2147483647):
        setup(machines, [actor()], tick=tick)
        assert calls(execute(machines), "body") == ([(A, 0)] if tick % 30 == 0 else [])
        count += 1
    for amount in (-32768, -1, 0):
        setup(machines, [actor()], count=amount)
        assert not calls(execute(machines), "body")
        count += 1
    return count


def check_trial_policy(machines):
    count = 0
    for suspended, kind, focus in itertools.product(
        (False, True), range(256), (None, 0)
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
        exempt = not suspended and (focus == 0 or kind & 0xF0 == 0x10 or kind & 0x80)
        assert calls(execute(machines), "body") == (
            [] if exempt else [(A, int(suspended))]
        )
        count += 1
    for camera_state, corpses in itertools.product((0, 8, 9, 10), range(7)):
        rows = [
            actor(health=0 if i < corpses else 100, position=[7000, 0, 0])
            for i in range(6)
        ]
        setup(machines, rows, camera_state=camera_state)
        expected = (
            [(A, 0), (A + STRIDE, 0)] if camera_state != 9 and corpses > 3 else []
        )
        assert calls(execute(machines), "body") == expected
        count += 1
    for camera_state, active in itertools.product((0, 9), range(7)):
        rows = [actor(kind=0x10, position=[0, 0, 0]) for _ in range(active)]
        rows += [actor(flags=8, position=[0, 0, -24000]) for _ in range(8)]
        setup(machines, rows, camera_state=camera_state)
        amount = 4 if camera_state != 9 and active < 5 else max(0, 6 - active)
        assert calls(execute(machines), "body") == [
            (A + (active + i) * STRIDE, 1) for i in range(amount)
        ]
        count += 1
    for total, active in itertools.product((11, 12, 13, 36), (0, 4, 6, 7, 8)):
        rows = [actor(kind=0x10) for _ in range(active)]
        rows += [actor(flags=8, position=[18000, 0, 0]) for _ in range(total - active)]
        setup(machines, rows)
        amount = total - active if total < 12 else max(0, 7 - active)
        assert calls(execute(machines), "body") == [
            (A + (active + i) * STRIDE, 1) for i in range(amount)
        ]
        count += 1
    health = (100, 0, 100, 0, 0, 100)
    rows = [actor(health=value) for value in health]
    rows += [actor(flags=8, health=value, position=[18000, 0, 0]) for value in health]
    setup(machines, rows)
    assert calls(execute(machines), "body") == [
        (A + i * STRIDE, 0) for i in (4, 1, 3, 2, 0, 5)
    ] + [(A + 6 * STRIDE, 1)]
    # Retirement does not replenish the captured active count; at twelve actors
    # only one range-band actor resumes despite all six active actors retiring.
    count += 1
    setup(machines, [actor() for _ in range(36)])
    assert calls(execute(machines), "body") == [(A + i * STRIDE, 0) for i in range(36)]
    return count + 1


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
        assert calls(execute(machines), "body") == (
            [(A, int(suspended))] if signed(abs(y)) < 16000 else []
        )
        count += 1
    for health, loops, visible, distance in itertools.product(
        (-1, 0, 1), (-32768, -1), (False, True), (5999, 6000, 6001, 19999, 20000, 20001)
    ):
        rows = [
            actor(
                health=health,
                loops=loops,
                flags=0x100000 if visible else 0,
                position=[distance, 0, 0],
            )
        ]
        rows += [actor(kind=0x80) for _ in range(6)]
        # Supply exact gate values; retail's approximate square root does not
        # return 6001 for a 6001-unit axis displacement. Other groups use it.
        setup(
            machines, rows, budget=4, replies={"GetHorizontalDistance": [distance, 0]}
        )
        retire = (
            distance >= 20000
            or not visible
            and (distance > 6000 or health == 0 and loops == -32768)
        )
        assert calls(execute(machines), "body") == ([(A, 0)] if retire else [])
        count += 1
    for health, distance, angle in itertools.product(
        (-32768, -1, 0, 1),
        (6000, 6001, 15999, 16000, 19999, 20000, 32767),
        (-32768, -1025, -1024, 0, 1024, 1025, 32767),
    ):
        setup(
            machines,
            [actor(flags=8, health=health, position=[distance, 0, 0])],
            replies={"GetHorizontalDistance": [distance], "GetDirection": [0, angle]},
        )
        events = execute(machines)
        activate = (
            16000 <= distance < 20000
            or health != 0
            and distance > 6000
            and abs(angle) > 1024
        )
        assert calls(events, "body") == ([(A, 1)] if activate else [])
        assert calls(events, "weapon") == ([(A, 2)] if activate and health > 0 else [])
        assert calls(events, "pose") == ([(A + 0x78, 0)] if activate else [])
        count += 1
    return count


def check_home_and_callbacks(machines):
    count = 0
    for health, flags, distance in itertools.product(
        (-1, 0, 1), (0, 0x40), (19999, 20000, 20001)
    ):
        row = actor(health=health, flags=flags, home=[-distance, 0, 0])
        setup(machines, [row], replies={"GetHorizontalDistance": [24000, distance]})
        events = execute(machines)
        reset = health != 0 and distance > 20000
        position = (*(row["home"] if reset else row["position"]), row["position_pad"])
        previous = position if reset else (*row["position"], row["previous_pad"])
        home = position if health == 0 else (*row["home"], row["home_pad"])
        assert (
            read(machines[0], A + 0x180, "<4i"),
            read(machines[0], A + 0x1C, "<4i"),
            read(machines[0], A + 0x3C, "<4i"),
        ) == (position, previous, home)
        assert calls(events, "action") == (
            [(A, 0x100 if flags else 0, 1)] if reset else []
        )
        assert read(machines[0], A + 0xD8, "<2h") == ((0, 1) if reset else (3, 0))
        count += 1
    s = machines[0].symbols
    setup(
        machines,
        [actor(), actor(flags=8, position=[18000, 0, 0])],
        changes={
            ("body", 0): [(s["ActorCount"], "<h", (0,)), (s["Actors"] + 4, "<I", (0,))]
        },
    )
    assert calls(execute(machines), "body") == [(A, 0), (A + STRIDE, 1)]
    setup(
        machines,
        [actor(), actor()],
        changes={("body", 0): [(s["CameraActor"], "<I", (A + STRIDE,))]},
    )
    assert calls(execute(machines), "body") == [(A, 0)]
    setup(
        machines,
        [actor(), actor(flags=8, position=[18000, 0, 0])],
        eye=(1, 2, 3),
        look=(4, 5, 6),
        changes={
            ("body", 0): [
                (s["CameraReferenceView"], "<6i", (100, 200, 300, 400, 500, 600))
            ]
        },
    )
    events = execute(machines)
    assert calls(events, "direction")[0] == (300, 300, 0)
    assert all(
        event[2][1] == (1, 2, 3, 4) for event in events if event[0] == "distance"
    )
    return count + 3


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
            enabled, index = step != 1, 1 if step == 2 else 0
            assert calls(execute(machines), "body") == [(A, int(enabled))]
            for machine in machines:
                s = machine.symbols
                assert read(machine, M + 0xB2, "<h") == (index if enabled else -1,)
                assert read(machine, s["ActorCollisionCount"], "<h") == (
                    2 if step == 2 else 1,
                )
                record = s["ActorCollisions"] + index * 48
                assert read(machine, record, "<I") == (M + 0x5C,)
                assert read(machine, record + 26, "<H3h") == (
                    0x2000 if enabled else 0x2400,
                    400,
                    225 if health == 0 else 900,
                    400,
                )
                assert read(machine, record + 36, "<I") == (A,)
            count += 1
    return count


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact trial build before activation checks")
    symbols, gp = bindings(), int(spec["gp"], 0)
    sources = independent_sources(symbols)
    machines = [
        ActivationMachine(original, symbols, gp),
        ActivationMachine(rebuilt, symbols, gp),
        ActivationMachine(original, symbols, gp, sources),
    ]
    for label, check in (
        ("budget/cadence", check_budget),
        ("trial policy", check_trial_policy),
        ("ranges/headings", check_ranges),
        ("home/callbacks", check_home_and_callbacks),
        ("carried body lifecycle", check_body_lifecycle),
    ):
        print(
            f"Trial activation {label}: {check(machines)} cases pass retail/rebuilt/independent C; buffers/ABI",
            flush=True,
        )


if __name__ == "__main__":
    main()
