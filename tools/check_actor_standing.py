#!/usr/bin/env python3
"""Check standing controllers and reuse the existing JP standing oracle.

Status, command recognition, motion velocity and recovery execute normally.
Action requests, ledge decisions and presentation calls retain standing-oracle.py's
supplied boundaries. These instruction checks do not establish ordinary play.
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

from check_actor_input import assert_record
from check_actor_setup import read, write
from check_actor_thinking import DISABLED, SEED, ThinkingMachine
from check_geometry import ROOT, MOVE_SPEED, short, signed
from check_graphics import get, put

NORMAL, READY, STATUS = 0x800238A4, 0x80023F98, 0x8001FD24
A, M, C, T = 0x80180000, 0x80160000, 0x80185000, 0x80186000
P, R = M + 0x1C, M + 0x54
CURRENT, PLAYER = 0x8008EAB0, 0x8008E9C4
INPUT, ACTION, SPEED = 0x8008EAD8, 0x8008EADA, 0x8008EADC
STORY, SECRET = 0x8008E9C8, 0x8008EA98
STANDING, JUMPING, COMMANDS = 0x80083410, 0x800834B0, 0x8008EA48
CLIP = (70, 12, 1, 0, 125, -37)

BOUNDARIES = {
    0x8001F5D8: "root",
    0x8001EC68: "voice",
    0x8002D63C: "water",
    0x8003DB48: "dust",
    0x80021F5C: "ledge",
    0x8005E1B8: "surface",
    0x80031684: "alert",
    0x8001ECB4: "sound",
    0x80016A14: "sample",
    0x8005B774: "hidden_carry",
    0x80022DE4: "jump",
    0x80023010: "attack",
    0x8002364C: "item",
    0x8001FCBC: "rumble",
}
STATUS_CALLS = (0x8002D4F8, 0x80016B9C, 0x80016C68, 0x80062264)
FIELDS = {
    "flags": (A, "<I"),
    "health": (A + 8, "<h"),
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "motion": (A + 0x78, "<h"),
    "state": (A + 5, "<B"),
    "frame": (A + 0x7A, "<h"),
    "loops": (A + 0x7C, "<h"),
    "yaw": (R + 2, "<h"),
    "velocity": (A + 0x34, "<3h"),
    "position": (P, "<3i"),
    "ground": (A + 0x110, "<i"),
    "mask": (A + 0x80, "<I"),
    "history": (A + 0xFC, "<7H"),
    "trigger": (STORY, "<h"),
    "secret": (SECRET, "<i"),
    "seed": (SEED, "<I"),
}


class StandingMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.calls = []
        self.arguments = []
        self.ledge_contexts = []
        self.status_result = None
        self.row = {}
        for address in (*BOUNDARIES, *STATUS_CALLS, STATUS):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        if address == STATUS:
            if self.status_result is None:
                return
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.status_result & 0xFFFFFFFF)
        else:
            args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + index) for index in range(3)]
            if address in STATUS_CALLS:
                self.calls.append(["status", STATUS_CALLS.index(address)])
                self.arguments.append(("status", [STATUS_CALLS.index(address), *args]))
            else:
                name = BOUNDARIES[address]
                self.arguments.append((name, args))
                call = [name]
                if name in ("voice", "sound"):
                    call += [args[1]]
                elif name in ("water", "alert"):
                    call += [args[0]]
                elif name == "sample":
                    call += args[:2]
                elif name == "rumble":
                    call += args[1:3]
                elif name in ("ledge", "surface"):
                    cpu.reg_write(mips.UC_MIPS_REG_V0, int(self.row[name]))
                    if name == "ledge":
                        self.ledge_contexts.append(
                            (read(self, P, "<3i"), read(self, A + 0x110, "<i")[0])
                        )
                elif name == "jump":
                    write(self, ACTION, "<2h", 0x600, 0)
                    write(self, A + 0x78, "<3h", 0x600, -5, 0)
                    write(self, A + 5, "<B", 6)
                elif name == "attack":
                    write(self, ACTION, "<2h", 0x900, 0)
                elif name == "item":
                    write(self, ACTION, "<2h", 0x802, 1)
                self.calls.append(call)
        # Preserve V0 for callbacks without a supplied result, like the oracle.
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def context(machine):
    for address, size in ((A, 360), (M, 0x60), (C, 12), (T, 0x400)):
        put(machine, address - 8, b"\x69" * 8 + bytes(size) + b"\x96" * 8)
    for address, value in (
        (CURRENT, A),
        (CURRENT + 12, P),
        (CURRENT + 16, A + 0x78),
        (CURRENT + 20, R),
        (CURRENT + 24, A + 0x34),
        (A + 0x2C, P),
        (A + 0x30, R),
        (A + 0x60, M),
        (A + 0x84, C),
        (T + 0x5C, T + 0x200),
    ):
        write(machine, address, "<I", value)


def setup(machine, row, clip=CLIP):
    machine.row = row
    machine.calls.clear()
    machine.arguments.clear()
    machine.random.clear()
    machine.ledge_contexts.clear()
    write(
        machine,
        A,
        "<IBB",
        row["flags"],
        row["kind"],
        row.get("state", int(row["variant"] == "ready")),
    )
    write(machine, A + 8, "<h", row["health"])
    write(machine, A + 14, "<H", row["height"])
    write(machine, A + 0x12, "<2h", row["skill"], row["turn"])
    write(machine, A + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    write(machine, A + 0x80, "<I", row["mask"])
    write(machine, C, "<6h", *clip)
    write(machine, R, "<3h", 0, row["yaw"], 0)
    write(machine, A + 0x34, "<3h", *row["velocity"])
    write(machine, P, "<3i", *row["position"])
    write(machine, A + 0x20, "<i", signed(row["position"][1] + row["dy"]))
    write(machine, A + 0xE0, "<I", DISABLED + int(row["enabled"]) * 8)
    write(machine, A + 0x110, "<iH", row["ground"], row["material"])
    write(machine, A + 0xF2, "<H", row["previous"])
    write(machine, A + 0xFC, "<7H", *row["history"])
    write(machine, PLAYER, "<I", A if row["player"] else T)
    write(machine, A + 0x5C, "<I", T + 0x200)
    write(machine, T + 0x278, "<h", row["carried"])
    write(machine, 0x8008E9C2, "<h", row["map"])
    write(machine, 0x8008E9BC, "<h", row["sequence"])
    write(machine, INPUT, "<H2h", row["input"], row["action"], 0)
    write(machine, CURRENT + 28, "<i", row["water"])
    write(machine, SEED, "<I", row["seed"])
    write(machine, STORY, "<h", int(row["trigger"]))
    write(machine, SECRET, "<i", row.get("secret", 0))
    write(machine, 0x8008EB66, "<h", row.get("death_voice", 0))


def observation(machine):
    result = {}
    for key, (address, fmt) in FIELDS.items():
        values = read(machine, address, fmt)
        result[key] = values[0] if len(values) == 1 else list(values)
    return dict(result, calls=machine.calls[:], random=len(machine.random))


def base(**changes):
    return dict(
        dict(
            variant="normal",
            kind=0,
            action=0,
            frame=2,
            loops=0,
            flags=0,
            health=50,
            skill=0,
            input=0,
            previous=0,
            history=[0] * 7,
            player=True,
            enabled=True,
            map=0,
            sequence=0,
            trigger=False,
            carried=0,
            water=-1,
            ground=1800,
            height=1800,
            material=0,
            position=[1234, -1000, -5678],
            dy=0,
            turn=33,
            yaw=32760,
            velocity=[111, -222, 333],
            seed=0,
            ledge=False,
            surface=0,
            mask=0x12345678,
        ),
        **changes,
    )


def owned_case(machines, row, changes, *, status=None, entry=None, result=None):
    for machine in machines:
        context(machine)
        setup(machine, row)
        machine.status_result = status
        expected = dict(observation(machine), **changes)
        buffers = [(A - 8, 376), (M - 8, 0x70), (C - 8, 28), (T - 8, 0x410)]
        before = [bytearray(get(machine, address, size)) for address, size in buffers]
        value = machine.checked_call(
            entry or (NORMAL if row["variant"] == "normal" else READY)
        )
        if result is not None and value != result:
            raise ValueError(f"standing status result differs: {value} != {result}")
        assert_record(observation(machine), expected, f"owned standing {row}")
        for (address, size), wanted in zip(buffers, before):
            for key, (field, fmt) in FIELDS.items():
                if address <= field < address + size:
                    value = expected[key]
                    struct.pack_into(
                        fmt,
                        wanted,
                        field - address,
                        *(value if isinstance(value, list) else [value]),
                    )
            if get(machine, address, size) != wanted:
                raise ValueError(
                    f"standing changed unobserved actor/model fields at {address:#x}"
                )
        if machine.ledge_contexts:
            position = row["position"][:]
            position[1] = signed(position[1] - 1)
            if machine.ledge_contexts != [(tuple(position), short(row["height"]))]:
                raise ValueError(
                    "ledge did not see temporary Y and signed actor height"
                )
        for name, arguments in machine.arguments:
            if name == "hidden_carry" and arguments != [T + 0x200, 0, 15]:
                raise ValueError(
                    "hidden carry did not request item 15 from the player target"
                )
            if name == "dust" and arguments != [P, A + 0x34, 0]:
                raise ValueError("dash dust did not use global position/velocity")
            if name == "status":
                index, *args = arguments
                expected_args = (
                    [A, 0],
                    [0x80012294, 0x80081244],
                    [row["kind"] * 2 + 14],
                    [A],
                )[index]
                if args[: len(expected_args)] != expected_args:
                    raise ValueError(
                        "status notification actor, archive or track arguments differ"
                    )
        machine.status_result = None


def owned(machines):
    count = 0

    def check(row, changes=None, **options):
        nonlocal count
        owned_case(machines, row, changes or {}, **options)
        count += 1

    for variant, action, player, turn, direction, yaw in itertools.product(
        ("normal", "ready"),
        (1, 2, 3, 4),
        (False, True),
        (-32768, -33, -1, 0, 1, 33, 32767),
        (0x20, 0x80),
        (-32768, 0, 32767),
    ):
        held = direction | (0x10 if action == 3 else 0x40 if action == 4 else 0)
        origin = 0x100 if variant == "ready" else 0
        row = base(
            variant=variant,
            action=origin + action,
            player=player,
            turn=turn,
            input=held,
            yaw=yaw,
        )
        if action < 3 and direction != (0x20 if action == 1 else 0x80):
            check(row, dict(action=origin, mode=1))
            continue
        delta = (
            int(turn / 2)
            if action == 3 and (player or variant == "ready")
            else turn * (2 if action == 4 else 1)
        )
        after = short(yaw + delta * (1 if direction == 0x20 else -1))
        changes = dict(yaw=after)
        if action >= 3:
            machines[0].call(MOVE_SPEED, 0x801E0000, CLIP[4], CLIP[5], after)
            dx, _, dz = read(machines[0], 0x801E0000, "<3h")
            changes.update(velocity=[dx, -222, dz], mode=1)
        check(row, changes)
    for buttons in range(1 << 7):
        masks = (0x8000, 0x2000, 0x800, 0x4000, 0x1000, 0x10, 0x40)
        held = sum(bit for index, bit in enumerate(masks) if buttons >> index & 1)
        changes = {}
        if held & 0x8000:
            changes = dict(action=0x900, mode=0, calls=[["attack"]])
        elif held & 0x2000:
            changes = dict(action=0x110, mode=1)
        elif held & 0x800:
            changes = dict(action=0x200, mode=1)
        elif held & 0x4000:
            changes = dict(
                action=0x600, motion=0x600, frame=-5, loops=0, state=6, calls=[["jump"]]
            )
        elif held & 0x1000:
            changes = dict(action=0x802, mode=1, calls=[["item"]])
        elif held & 0x10:
            changes = dict(action=3, mode=1)
        elif held & 0x40:
            changes = dict(action=4, mode=1)
        check(base(input=held), changes)
    for result in (-32768, -1, 1, 32767, 65536, 65537):
        changes = {} if short(result) else dict(action=0x900, calls=[["attack"]])
        check(base(input=0x8000), changes, status=result)
    for dy in (-0x80000000, -1, 1000, 1001, 0x7FFFFFFF):
        check(base(dy=dy), dict(action=0x703) if dy > 1000 else {})
    for height, success in itertools.product((1800, 32768, 65535), (False, True)):
        row = base(action=3, flags=0x8000, height=height, ledge=success, input=0x10)
        changes = dict(calls=[["ledge"]])
        if success:
            changes.update(position=[1234, -1001, -5678], ground=short(height))
        else:
            changes["mode"] = 1
        check(row, changes)
    for x, y, z in itertools.product(
        (33999, 34000, 34999, 35000),
        (-16000, -15999, -15000, -14999),
        (22999, 23000, 23999, 24000),
    ):
        inside = 34000 <= x < 35000 and -16000 < y <= -15000 and 23000 <= z < 24000
        check(
            base(map=8, action=0, loops=5, position=[x, y, z], secret=0x12340000),
            dict(trigger=1, secret=0x6D6, calls=[["sound", 1]]) if inside else {},
        )
    # A recognized command consumes history and returns before any button action.
    table = STANDING
    while read(machines[0], table, "<h")[0] != -1:
        action, *history = read(machines[0], table, "<h7H")
        check(
            base(input=0xFFFF, history=history),
            dict(action=action, mode=1, history=[0, *history[1:]]),
        )
        table += 16
    return count


def replay(machines, directory, variants):
    clips = json.loads((directory / "jp-motion-library.json").read_text())
    counts = Counter()
    for machine in machines:
        context(machine)
    with (directory / "jp-standing-oracle.jsonl").open() as records:
        for index, line in enumerate(records):
            row = json.loads(line)
            if row["variant"] not in variants:
                continue
            clip = clips[str(row["clip"])]
            header = (
                row["clip"],
                clip["duration"],
                clip["bones"],
                clip["blend"],
                clip["forward"],
                clip["side"],
            )
            for machine in machines:
                setup(machine, row, header)
                machine.checked_call(NORMAL if row["variant"] == "normal" else READY)
                assert_record(
                    observation(machine),
                    row["expected"],
                    f"JP standing {index} {row['variant']}",
                )
            counts[row["variant"]] += 1
    return dict(counts)


def owned_ready(machines):
    count = 0

    def check(changes, expected=None):
        nonlocal count
        row = base(variant="ready", action=0x100)
        row.update(changes)
        owned_case(machines, row, expected or {})
        count += 1

    # Guard returns before attack, jumping, item and the general splash tail.
    masks = (0x800, 0x10, 0x40, 0x20, 0x80)
    actions = (0x200, 0x111, 0x112, 0x113, 0x114)
    for bits in range(32):
        held = 0xF000 | sum(
            mask for index, mask in enumerate(masks) if bits >> index & 1
        )
        action = next(
            (action for mask, action in zip(masks, actions) if held & mask), 0x110
        )
        check(
            dict(action=0x110, frame=0, water=1, input=held),
            dict(action=action, mode=int(bool(bits))),
        )
    for flags, health in itertools.product((0, 0x40), (0, 50)):
        check(
            dict(
                action=0x110, frame=0, water=1, input=0xD000, flags=flags, health=health
            ),
            dict(
                action=0xB00 if not health else 0x100 if flags else 0,
                mode=1,
                mask=0xFFFFFFFF,
                calls=[["root"]],
            ),
        )
    for action, water, flags, fresh_jump in itertools.product(
        (0x111, 0x112, 0x113, 0x114), (-1, 1), (0, 0x40), (False, True)
    ):
        row = dict(
            action=action,
            frame=1,
            loops=1,
            water=water,
            flags=flags,
            input=0xC000,
            previous=0 if fresh_jump else 0x4000,
        )
        jumped = action in (0x111, 0x112) and fresh_jump
        if jumped:
            expected = dict(
                action=0x600, motion=0x600, frame=-5, loops=0, state=6, calls=[["jump"]]
            )
        else:
            expected = dict(
                action=0x100 if flags else 0, mode=1, mask=0xFFFFFFFF, calls=[["root"]]
            )
            expected["calls"] += (
                [["dust"], ["voice", 0x13]]
                if water == -1
                else [["water", 2], ["water", 4]]
            )
        if flags:
            expected.update(action=0x900, mode=0)
            expected["calls"].append(["attack"])
        check(row, expected)
    for frame, loops, held, turn in itertools.product(
        (-1, 0),
        (-32768, -1, 0, 1),
        (0, 0x10, 0x20, 0x80, 0x30, 0x90, 0xB0),
        (-32768, -33, 32767),
    ):
        row = dict(
            action=0x120,
            frame=frame,
            loops=loops,
            input=held | 0x2000,
            turn=turn,
            carried=0xB09,
        )
        expected = {}
        if frame >= 0:
            if not held:
                if loops >= 0:
                    expected.update(loops=-1, velocity=[0, -222, 0])
            else:
                if loops < 0:
                    expected["loops"] = 0
                yaw = 32760
                if held & 0xA0:
                    delta = int(turn / 2) if held & 0x10 else turn
                    yaw = short(yaw + delta * (1 if held & 0x20 else -1))
                    expected["yaw"] = yaw
                machines[0].call(MOVE_SPEED, 0x801E0000, CLIP[4], CLIP[5], yaw)
                dx, _, dz = read(machines[0], 0x801E0000, "<3h")
                expected["velocity"] = [dx, -222, dz]
        check(row, expected)
    for x, z, player in itertools.product(
        (-17000, -16999, -16000, -15999), (77999, 78000, 78999, 79000), (False, True)
    ):
        triggered = -17000 < x <= -16000 and 78000 <= z < 79000
        expected = dict(
            action=0, mode=1, mask=0xFFFFFFFF, loops=-1, velocity=[0, -222, 0]
        )
        expected["calls"] = (
            [["hidden_carry"]] * 10 + [["sound", 1]] if triggered else []
        ) + [["root"]]
        if triggered:
            expected["trigger"] = 1
        check(
            dict(
                action=0x120,
                frame=1,
                loops=5,
                map=12,
                position=[x, -1000, z],
                player=player,
            ),
            expected,
        )
    for kind, sequence, guard in itertools.product(
        (0, 1, 2, 0x80), (93, 94), (False, True)
    ):
        blocked = kind == 2 or (kind == 0 and sequence > 93)
        check(
            dict(
                kind=kind,
                sequence=sequence,
                flags=0x40,
                loops=1,
                input=0x2000 if guard else 0x8000,
                previous=0x8000,
                history=[0x2000, 0x2000, 0, 0, 0, 0, 0],
            ),
            dict(action=0x100 if blocked else 0x701, mode=0 if blocked else 1),
        )
    for table in (STANDING, JUMPING):
        while read(machines[0], table, "<h")[0] != -1:
            action, *history = read(machines[0], table, "<h7H")
            accepted = table < JUMPING or action == 0x910
            expected = dict(
                action=action if accepted else 0x900,
                mode=1 if accepted else 0,
                history=[0, *history[1:]],
            )
            if not accepted:
                expected["calls"] = [["attack"]]
            check(dict(input=0x8000, history=history), expected)
            for machine in machines:
                expected_table = STANDING if table < JUMPING else JUMPING
                if read(machine, COMMANDS, "<I")[0] != expected_table:
                    raise ValueError(
                        "ready command fallback left the wrong table selected"
                    )
            table += 16
    return count


def owned_status(machines):
    count = 0

    def check(changes, expected, result):
        nonlocal count
        row = base(**changes)
        owned_case(machines, row, expected, entry=STATUS, result=result)
        count += 1

    def random(seed):
        seed = (seed * 0x41C64E6D + 12345) & 0xFFFFFFFF
        return seed, seed >> 16 & 32767

    for flags, kind in itertools.product((0x100, 0x200, 0x400, 0xF00), (0, 0x70, 0xE5)):
        check(
            dict(flags=flags, kind=kind, enabled=False, frame=1, loops=1, health=4),
            {},
            0,
        )
    for kind, health, material, previous in itertools.product(
        range(256), (0, 1), (0, 0x200), (0, 0xA10)
    ):
        flags = 0xA5000F00
        expected = dict(action=0xA10, mode=1)
        if previous != 0xA10:
            expected["calls"] = [["rumble", 4, 1]]
            if kind & 0xF0 in (0x70, 0xE0, 0xF0) or kind == 0x1A:
                expected["flags"] = flags & ~0xF00
            if kind & 0xF0 == 0x70 or kind in (0x1A, 0xE5):
                expected["action"] = 0xA00 if health else 0xB0A if material else 0xB00
        check(
            dict(
                flags=flags,
                kind=kind,
                health=health,
                material=material,
                action=previous,
                player=False,
                enabled=False,
            ),
            expected,
            1,
        )
    for health, skill, player, voice, seed in itertools.product(
        (-32768, -32767, -1, 0, 4, 5, 6, 32767),
        (-1, 0, 7, 8, 9),
        (False, True),
        (0, 1),
        (0, 1),
    ):
        next_seed, roll = random(seed)
        after = short(health - 5)
        calls = []
        if after <= 0:
            calls.append(["status", 0])
            calls += (
                [["status", 1], ["status", 2]]
                if player and not voice
                else [["voice", 15]]
            )
        if not player:
            calls.append(["status", 3])
        calls.append(["rumble", 4, 1])
        expected = dict(
            flags=0 if roll % 10 <= skill else 0x100,
            health=max(after, 0),
            action=0xB07 if after <= 0 else 0xA11,
            mode=1,
            seed=next_seed,
            random=1,
            calls=calls,
        )
        check(
            dict(
                flags=0x100,
                health=health,
                skill=skill,
                player=player,
                kind=0 if player else 0x20,
                death_voice=voice,
                seed=seed,
                frame=1,
                loops=1,
            ),
            expected,
            2,
        )
    for seed, previous in itertools.product(range(24), (0, 0xA15)):
        next_seed, roll = random(seed)
        expected = dict(seed=next_seed, random=1)
        result = 0
        if roll % 3 == 0:
            next_seed, choice = random(next_seed)
            result = 3 if choice & 1 else 0
            expected.update(
                seed=next_seed,
                random=2,
                action=0xA15,
                mode=1,
                flags=0x400 if result else 0,
            )
            if previous != 0xA15:
                expected["calls"] = [["rumble", 4, 1]]
        check(dict(flags=0x400, seed=seed, action=previous), expected, result)
    for flags, frame, loops in (
        (0x100, 0, 1),
        (0x100, 2, 1),
        (0x500, 1, -1),
        (0x500, 1, 0),
    ):
        check(dict(flags=flags, frame=frame, loops=loops, state=0), {}, 0)
    next_seed, _ = random(0)
    for loops in (-32768, -1, 0):
        check(
            dict(flags=0x100, frame=1, loops=loops, state=9),
            dict(
                flags=0,
                health=45,
                action=0xA11,
                mode=1,
                seed=next_seed,
                random=1,
                calls=[["rumble", 4, 1]],
            ),
            2,
        )
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument(
        "--variants",
        nargs="+",
        choices=("normal", "ready"),
        default=["normal", "ready"],
    )
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before standing checks")
    machines = [StandingMachine(original), StandingMachine(rebuilt)]
    print(
        f"Standing: {owned(machines) + owned_ready(machines)} owned cases pass",
        flush=True,
    )
    print(f"Controller status: {owned_status(machines)} owned cases pass", flush=True)
    if args.private:
        print(
            f"Existing JP standing: {replay(machines, args.private, args.variants)} pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
