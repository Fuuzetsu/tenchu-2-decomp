#!/usr/bin/env python3
"""Check the bait AI draft and replay the existing JP bait records.

Reuses the sight/idle instruction fixtures and MCD loader. Private replay runs
actual terrain with supplied movement/look callbacks, as in bait-ai-oracle.py.
Owned integration cases also execute those matching callbacks directly.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_actions import PLAYER
from check_actor_idle import (
    A,
    B,
    P,
    R,
    ALERT,
    BRAIN_GLOBAL,
    FACING,
    SCRIPT,
    VISIBILITY,
    STEER,
    LOOK,
    initialize,
    snapshot,
)
from check_actor_notice import BAIT, PLACEMENTS
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import read, write
from check_actor_sight import SightMachine, RANGES, TICK, HIT, HERO, HP
from check_actor_thinking import registrations
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from disc import File, volume_files

DRAFT, BAIT_POSITION = 0x801F0000, 0x801D8000


class BaitMachine(SightMachine):
    def __init__(self, image):
        super().__init__(image)
        self.supply_callbacks = True
        self.callback_result = 0
        for address in (STEER, LOOK):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.bait_boundary, begin=address, end=address
            )

    def bait_boundary(self, cpu, address, size, data):
        if address == STEER:
            self.calls.append(
                (
                    "move",
                    *(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(2)),
                )
            )
        else:
            self.calls.append(("look",))
        if not self.supply_callbacks:
            return
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.callback_result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machine, row, private):
    brain = B if row.get("separate_brain") else A + 0x94
    initialize(machine, brain=brain)
    put(machine, HERO - 8, b"\x69" * 8 + b"\x53" * 360 + b"\x96" * 8)
    write(machine, HERO + 0x2C, "<I", HP)
    write(machine, HP, "<4i", *row["player"], -888)
    write(machine, PLAYER, "<I", HERO)
    write(machine, HERO + 5, "<B", row["player_state"])
    write(machine, HERO + 0xE, "<h", short(row["player_height"]))
    write(machine, HERO + 0x78, "<h", row["player_action"])
    write(machine, A + 5, "<B", row["state"])
    write(machine, A + 0xE, "<2h", short(row["height"]), row["range"])
    write(machine, A + 0x4C, "<4i", 100, 200, 300, -777)
    write(machine, A + 0x5C, "<I", 0)
    write(machine, P, "<4i", *row["position"], -999)
    write(machine, R + 2, "<h", row["yaw"])
    write(machine, BAIT_POSITION, "<4i", *row["bait"], -666)
    for current in {A + 0x94, brain}:
        slot = (
            row.get("actor_slot", row["slot"]) if current == A + 0x94 else row["slot"]
        )
        write(machine, current, "<h", slot)
        write(machine, current + 4, "<4Bh", 3, 4, 5, 6, -123)
        write(machine, current + 0x30, "<I", BAIT_POSITION)
        write(machine, current + 0x4C, "<I", BAIT)
        if not private:
            write(
                machine, PLACEMENTS + slot * 24 + 4, "<H", row.get("mode", 3) | 0xABC0
            )
    if not row.get("present", True):
        write(machine, A + 0xC4, "<I", 0)
    if private:
        # Preserve the saved generator's 12-byte placement write and its history.
        # Retail restoration still reads 24-byte records; callback identity was
        # not recorded, so compare that field directly between both machines.
        write(machine, PLACEMENTS + row["slot"] * 12 + 4, "<H", 3)
    write(machine, TICK, "<I", row["tick"] & 0xFFFFFFFF)
    write(machine, SCRIPT, "<i", row["script"])
    write(machine, ALERT, "<h", row["alert"])
    write(machine, FACING, "<i", 123)
    write(machine, VISIBILITY, "<h", 1)
    distance = row["distance"]
    ranges = [distance - 4000, distance >> 1, distance + 2000]
    ranges += [value * 7 // 10 for value in ranges]
    put(machine, RANGES - 8, b"\x69" * 40)
    write(machine, RANGES, "<6i", *row.get("initial_ranges", ranges))
    write(machine, TERRAIN, "<I", MAP)
    put(machine, TERRAIN + 4, bytes(24))
    put(machine, HIT, b"\x37" * 16)
    machine.ray_result = row.get("ray_result")
    machine.supply_callbacks = not row.get("real_callbacks", False)
    machine.callback_result = row.get("callback_result", 0)
    if not machine.supply_callbacks:
        write(machine, brain + 4, "<4Bh", 0, 0, 0, 0, 0)
    machine.calls.clear()


def run(machines, row, private=False):
    states = []
    for index, machine in enumerate(machines):
        setup(machine, row, private)
        brain = read(machine, BRAIN_GLOBAL, "<I")[0]
        before_actor = get(machine, A - 8, 376)
        before_brain = get(machine, brain, 92)
        untouched = [
            get(machine, address, size)
            for address, size in (
                (HERO - 8, 376),
                (HP, 16),
                (BAIT_POSITION, 16),
                (PLACEMENTS - 24, 1008),
            )
        ]
        result = machine.checked_call(BAIT if index == 0 else DRAFT)
        events = [call for call in machine.calls if call[0] in ("move", "look")]
        if machine.supply_callbacks:
            expected_return = short(machine.callback_result) if events else 0
            if result != expected_return or len(events) > 1:
                raise ValueError("bait callback count or short return differs")
            # All writes outside destination/target and the six reset bytes,
            # bait pointer and first callback must retain their initial bytes.
            after_actor = bytearray(get(machine, A - 8, 376))
            after_brain = bytearray(get(machine, brain, 92))
            for start, size in ((0x4C, 20), (0x98, 6), (0xC4, 4), (0xE0, 4)):
                after_actor[8 + start : 8 + start + size] = before_actor[
                    8 + start : 8 + start + size
                ]
            for start, size in ((4, 6), (0x30, 4), (0x4C, 4)):
                after_brain[start : start + size] = before_brain[start : start + size]
            if after_actor != before_actor or after_brain != before_brain:
                raise ValueError("bait changed retained actor/thinking fields")
        if untouched != [
            get(machine, address, size)
            for address, size in (
                (HERO - 8, 376),
                (HP, 16),
                (BAIT_POSITION, 16),
                (PLACEMENTS - 24, 1008),
            )
        ]:
            raise ValueError("bait changed player, bait position or placement records")
        actual = dict(
            result=read(machine, VISIBILITY, "<h")[0],
            facing=read(machine, FACING, "<i")[0],
            destination=list(read(machine, A + 0x4C, "<3i")),
            ranges=list(read(machine, RANGES, "<6i")),
            resume=read(machine, A + 0xC4, "<I")[0] == 0,
            movement=list(events[0][1:]) if events and events[0][0] == "move" else None,
            look=bool(events and events[0][0] == "look"),
        )
        if row["alert"] or (
            actual["result"] == 1 and any(call[0] == "ray" for call in machine.calls)
        ):
            callback_brain = A + 0x94 if row["alert"] else brain
            slot = read(machine, callback_brain, "<h")[0]
            mode = read(machine, PLACEMENTS + slot * 24 + 4, "<H")[0] & 15
            if (
                read(machine, callback_brain + 0x4C, "<I")[0]
                != registrations(machine)[mode]
                or get(machine, brain + 4, 6) != bytes(6)
                or read(machine, callback_brain + 0x30, "<I")[0] != 0
                or read(machine, A + 0x5C, "<I")[0] != HERO
            ):
                raise ValueError(
                    "bait restoration used the wrong context, callback or reset"
                )
        if private:
            expected = {key: row[key] for key in actual}
            if actual != expected:
                raise ValueError(f"saved bait record differs: {actual} != {expected}")
        for key, expected in row.get("expected", {}).items():
            if actual[key] != expected:
                raise ValueError(
                    f"bait boundary {key}: {actual[key]} != {expected}; {row}"
                )
        if "expected_ray" in row:
            rays = [call[1:] for call in machine.calls if call[0] == "ray"]
            if rays != [row["expected_ray"]]:
                raise ValueError(f"bait eye/step/count differs: {rays}")
        states.append(
            (
                actual,
                result,
                snapshot(machine),
                get(machine, RANGES - 8, 40),
                get(machine, TERRAIN, 28),
                get(machine, HIT, 16),
                machine.calls[:],
                machine.sqrt_inputs[:],
            )
        )
    if states[0] != states[1]:
        raise ValueError(f"original/separately linked bait state differs: {row}")


def owned(machines):
    base = dict(
        position=[10000, 0, 20000],
        player=[10000, 0, 17000],
        bait=[10000, 0, 16000],
        yaw=0,
        height=1600,
        player_height=1600,
        state=0,
        player_state=0,
        player_action=0,
        slot=0,
        tick=0,
        script=0,
        alert=0,
        range=14000,
        distance=16000,
        ray_result=0,
    )
    cases = [
        dict(expected=dict(result=1, resume=True, movement=None)),
        dict(alert=-1, expected=dict(result=2, resume=True, facing=123)),
        dict(
            present=False, expected=dict(result=1, resume=True, look=True, facing=123)
        ),
        dict(
            tick=1,
            expected=dict(result=-1, resume=False, movement=[0, -4000], facing=123),
        ),
        dict(ray_result=HIT, expected=dict(result=-2, movement=None, resume=False)),
        dict(script=1, expected=dict(result=-2, movement=[0, -4000])),
        dict(player_action=0x804, expected=dict(result=0, movement=[0, -4000])),
        dict(
            player_state=2, expected_ray=((10000, -1200, 20000, -999), (0, 25, -94), 32)
        ),
        dict(
            player_state=3, expected_ray=((10000, -1200, 20000, -999), (0, 0, -94), 32)
        ),
        dict(expected_ray=((10000, -1200, 20000, -999), (0, 0, -94), 32)),
        dict(
            player=[10000, 0, -45537],
            expected_ray=((10000, -1200, 20000, -999), (0, 0, -1), 1),
            expected=dict(result=1, resume=True),
        ),
        dict(range=2996, expected=dict(result=-1, resume=False, movement=[0, -4000])),
        dict(range=2997, expected=dict(result=1, resume=True)),
        dict(
            initial_ranges=[20000, 2996, 22000, 14000, 2097, 15400],
            expected=dict(result=-1, resume=False, destination=[10000, 0, 17000]),
        ),
        dict(
            initial_ranges=[20000, 2997, 22000, 14000, 2098, 15400],
            expected=dict(result=1, resume=True),
        ),
        dict(player=[10000, 5000, 8000], expected=dict(result=-2, movement=[0, -4000])),
        dict(
            player=[10000, 4999, 8000],
            expected=dict(result=-1, destination=[10000, 4999, 8000]),
        ),
        dict(
            tick=1, bait=[10000, 2001, 17000], expected=dict(look=True, movement=None)
        ),
        dict(
            tick=1,
            bait=[10000, 2000, 17000],
            expected=dict(look=False, movement=[0, -3000]),
        ),
        dict(
            tick=1, bait=[10000, 5000, 20000], expected=dict(look=False, movement=None)
        ),
    ]
    for key, values in {
        "slot": (-32768, -1, 1, 31, 32, 32767),
        "tick": (0, 1, 31, 32, 0xFFFFFFFF),
        "script": (-1, 0, 1, 2, 3),
        "alert": (-32768, -1, 1, 32767),
        "height": (-32768, -501, -1, 0, 1, 1801, 32767, 65535),
        "player_height": (-32768, -501, -1, 0, 1, 1801, 32767, 65535),
        "yaw": (-32768, -700, -699, -350, -349, 349, 350, 699, 700, 32767),
        "range": (-32768, -1, 0, 2996, 2997, 32767),
        "player_action": (0, 0x400, 0x401, 0x536, 0x702, 0x804),
        "player_state": range(9),
        "player": (
            [10000 + x, y, 20000 + z]
            for x, y, z in (
                (0, 0, 0),
                (0, 0, -100),
                (0, 0, -101),
                (0, 0, -32768),
                (0, 0, -65537),
                (0, 4999, -12000),
                (0, 5000, -12000),
                (0, -4999, -12000),
                (0, -5000, -12000),
                (0, 65536, -3000),
            )
        ),
    }.items():
        cases.extend({key: value} for value in values)
    cases.extend(
        dict(tick=1, bait=[10000, y, 20000 - z])
        for y, z in itertools.product(
            (-2001, -2000, 0, 2000, 2001), (299, 300, 301, 3999, 4000, 4001)
        )
    )
    cases.extend(
        dict(
            separate_brain=True, slot=slot, actor_slot=slot + 1, mode=mode, alert=alert
        )
        for slot, mode, alert in itertools.product(
            (-1, 0, 39), (0, 1, 3, 4, 5, 6, 8), (0, 1)
        )
    )
    cases.extend(
        dict(tick=1, present=present, callback_result=result)
        for present, result in itertools.product(
            (False, True), (0, -1, 0x8123, 0x12348001)
        )
    )
    cases.extend(
        dict(tick=1, present=present, bait=bait, real_callbacks=True)
        for present, bait in itertools.product(
            (False, True), ([10000, 0, 16000], [10000, 2001, 17000])
        )
    )
    for changes in cases:
        run(machines, base | changes)
    return len(cases)


def replay(machines, directory, volume):
    files = volume_files(File(volume))
    for machine in machines:
        put(machine, PLACEMENTS, bytes(960))
    count = 0
    with (directory / "jp-bait-ai-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            load_map(machines, files, row["map"])
            run(machines, row, private=True)
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("--private and --volume must be supplied together")
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before bait checks")
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/actor_bait.c",
        DRAFT,
        [
            "CurrentActorThinking",
            "ActorAlertTimer",
            "ActorFacingAngle",
            "ActorVisibility",
        ],
    )
    machines = [BaitMachine(original), BaitMachine(rebuilt)]
    put(machines[1], DRAFT, code)
    print(
        f"Bait AI: {owned(machines)} owned perception, restoration, pursuit and integration cases pass",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP bait oracle: {replay(machines, args.private, args.volume)} records pass with actual terrain queries",
            flush=True,
        )


if __name__ == "__main__":
    main()
