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
            else:
                name = BOUNDARIES[address]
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
    machine.random.clear()
    machine.ledge_contexts.clear()
    write(machine, A, "<IBB", row["flags"], row["kind"], int(row["variant"] == "ready"))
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


def owned_case(machines, row, changes, *, status=None):
    for machine in machines:
        context(machine)
        setup(machine, row)
        machine.status_result = status
        expected = dict(observation(machine), **changes)
        buffers = [(A - 8, 376), (M - 8, 0x70), (C - 8, 28), (T - 8, 0x410)]
        before = [bytearray(get(machine, address, size)) for address, size in buffers]
        machine.checked_call(NORMAL if row["variant"] == "normal" else READY)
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
        machine.status_result = None


def owned(machines):
    count = 0

    def check(row, changes=None, **options):
        nonlocal count
        owned_case(machines, row, changes or {}, **options)
        count += 1

    for action, player, turn, direction, yaw in itertools.product(
        (1, 2, 3, 4),
        (False, True),
        (-32768, -33, -1, 0, 1, 33, 32767),
        (0x20, 0x80),
        (-32768, 0, 32767),
    ):
        held = direction | (0x10 if action == 3 else 0x40 if action == 4 else 0)
        row = base(action=action, player=player, turn=turn, input=held, yaw=yaw)
        if action < 3 and direction != (0x20 if action == 1 else 0x80):
            check(row, dict(action=0, mode=1))
            continue
        delta = (
            int(turn / 2)
            if action == 3 and player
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument(
        "--variants", nargs="+", choices=("normal", "ready"), default=["normal"]
    )
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before standing checks")
    machines = [StandingMachine(original), StandingMachine(rebuilt)]
    print(f"Standing: {owned(machines)} owned cases pass", flush=True)
    if args.private:
        print(
            f"Existing JP standing: {replay(machines, args.private, args.variants)} pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
