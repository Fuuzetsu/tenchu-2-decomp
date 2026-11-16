#!/usr/bin/env python3
"""Compare the sight draft with retail instructions and the existing JP oracle.

Reuses the prior sight oracle's supplied nearby-cover boundary, the existing
MCD loader and bounded SquareRoot0 GTE hook. Private replay runs actual terrain
rays and height queries. This is instruction evidence, not ordinary play.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_actions import CURRENT, PLAYER
from check_actor_idle import A, P, R, FACING, SCRIPT, IdleMachine, initialize, snapshot
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import read, write
from check_geometry import ROOT, short
from check_graphics import get, put
from disc import File, volume_files

SIGHT, DRAFT = 0x80031748, 0x801F0000
COVER, RAY = 0x8002EF04, 0x8002E654
RANGES, TICK, HIT = 0x800C4B78, 0x8008EAA4, 0x800C3028
TARGET, HERO, OTHER, WEAPON = 0x801D0000, 0x801D4000, 0x801C4000, 0x801D8000
TP, HP, HR = TARGET + 0x170, HERO + 0x170, HERO + 0x190


class SightMachine(IdleMachine):
    def __init__(self, image):
        super().__init__(image)
        self.calls = []
        self.cover_result = -1
        self.ray_result = None
        for address in (COVER, RAY):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.sight_boundary, begin=address, end=address
            )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.on_trap, begin=0x80070BE0, end=0x80070BE0
        )

    def call(self, address, *arguments, instruction_limit=5000000):
        return super().call(address, *arguments, instruction_limit=instruction_limit)

    def sight_boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address == COVER:
            if args[:2] != [0, 0]:
                raise ValueError("sight changed nearby-cover query arguments")
            self.calls.append(("cover",))
            result = self.cover_result
        else:
            if read(self, TERRAIN + 12, "<I")[0] != 0:
                raise ValueError(
                    "sight failed to clear the terrain cache before its ray"
                )
            self.calls.append(
                (
                    "ray",
                    read(self, args[0], "<4i"),
                    read(self, args[1], "<3h"),
                    short(args[2]),
                )
            )
            if self.ray_result is None:
                return
            result = self.ray_result
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machine, row):
    initialize(machine, brain=A + 0x94)
    for address in (TARGET, HERO, OTHER):
        put(machine, address - 8, b"\x69" * 8 + b"\x53" * 360 + b"\x96" * 8)
    write(machine, PLAYER, "<I", HERO)
    write(machine, A + 0x5C, "<I", TARGET if row["present"] else 0)
    write(machine, A + 4, "<2B", row["kind"], row["state"])
    write(machine, A + 0xE, "<2h", short(row["height"]), row["range"])
    write(machine, A + 0x94, "<2h", row["slot"], 321)
    write(machine, A + 0xA0, "<h", -123)
    write(machine, A + 0xAC, "<i", 123)
    write(machine, A + 0x4C, "<4i", 100, 200, 300, -9876)
    write(machine, A + 0x11C, "<I", WEAPON)
    write(machine, WEAPON, "<h", short(row["weapon"]))
    write(machine, P, "<4i", *row["position"], -888)
    write(machine, R + 2, "<h", row["yaw"])
    write(machine, TARGET + 0x2C, "<I", TP)
    write(machine, TP, "<4i", *row["target"], -777)
    write(machine, TARGET, "<I", 0x2000 if row["water"] else 0)
    write(machine, TARGET + 5, "<B", row["target_state"])
    write(machine, TARGET + 0xE, "<h", short(row["target_height"]))
    write(machine, TARGET + 0x78, "<h", row["target_action"])
    write(machine, HERO + 0x2C, "<2I", HP, HR)
    write(machine, HP, "<4i", *row["player"], -666)
    write(machine, HR, "<4h", 0, row["player_yaw"], 0, -555)
    write(machine, TICK, "<I", row["tick"])
    write(machine, SCRIPT, "<i", row["script"])
    write(machine, FACING, "<i", -321)
    put(machine, RANGES - 8, b"\x69" * 40)
    write(machine, RANGES, "<6i", *row["initial_ranges"])
    write(machine, TERRAIN, "<I", MAP)
    for offset in (8, 12, 16, 24):
        write(machine, TERRAIN + offset, "<I", 0)
    put(machine, HIT, b"\x37" * 16)
    if row.get("other_current"):
        put(machine, OTHER, get(machine, A, 360))
        write(machine, CURRENT, "<I", OTHER)
        write(
            machine,
            OTHER + 4,
            "<2B",
            row.get("current_kind", row["kind"]),
            row.get("current_state", row["state"]),
        )
        write(machine, OTHER + 0x11C, "<I", WEAPON + 32)
        write(
            machine, WEAPON + 32, "<h", short(row.get("current_weapon", row["weapon"]))
        )
    machine.cover_result = row.get("cover_result", 0 if row["near"] else -1)
    machine.ray_result = row.get("ray_result")
    machine.calls.clear()


def run(machines, row):
    states = []
    for index, machine in enumerate(machines):
        setup(machine, row)
        before = get(machine, A - 8, 376)
        retained = [
            get(machine, start, length)
            for start, length in (
                (TARGET - 8, 376),
                (HERO - 8, 376),
                (OTHER - 8, 376),
                (P, 40),
                (TP, 16),
                (HP, 40),
            )
        ]
        try:
            result = machine.checked_call(SIGHT if index == 0 else DRAFT, A)
        except unicorn.UcError as error:
            if (
                row.get("expected_trap")
                and error.errno == unicorn.UC_ERR_EXCEPTION
                and machine.trap == row["expected_trap"]
            ):
                actual = dict(trap=machine.trap)
                expected_actor = bytearray(before)
                expected_actor[8 + 0xAC : 8 + 0xB0] = bytes(4)
                if get(machine, A - 8, 376) != expected_actor or machine.calls:
                    raise ValueError(
                        "ratan2 division trap changed prior sight writes"
                    ) from error
                states.append((actual, snapshot(machine), machine.sqrt_inputs[:]))
                continue
            address = machine.cpu.reg_read(mips.UC_MIPS_REG_PC)
            raise ValueError(f"sight exception at {address:#x}: {row}") from error
        if row.get("expected_trap"):
            raise ValueError("sight no longer reaches the original SDK division trap")
        actual = dict(
            result=result,
            distance=read(machine, A + 0xAC, "<i")[0],
            angle=read(machine, A + 0x96, "<h")[0],
            player_angle=read(machine, A + 0xA0, "<h")[0],
            destination=list(read(machine, A + 0x4C, "<3i")),
            ranges=list(read(machine, RANGES, "<6i")),
            cover_calls=machine.calls.count(("cover",)),
        )
        after = get(machine, A - 8, 376)
        preserved = bytearray(after)
        for offset, size in ((0x4C, 16), (0x96, 2), (0xA0, 2), (0xAC, 4)):
            preserved[8 + offset : 8 + offset + size] = before[
                8 + offset : 8 + offset + size
            ]
        if (
            preserved != before
            or retained
            != [
                get(machine, start, length)
                for start, length in (
                    (TARGET - 8, 376),
                    (HERO - 8, 376),
                    (OTHER - 8, 376),
                    (P, 40),
                    (TP, 16),
                    (HP, 40),
                )
            ]
            or get(machine, RANGES - 8, 8) != b"\x69" * 8
            or get(machine, RANGES + 24, 8) != b"\x69" * 8
            or machine.random
            or machine.actions
        ):
            raise ValueError(
                "sight changed retained actor, target, player, context or padding"
            )
        if not row["present"] and (
            after != before or actual["result"] != 0 or machine.calls
        ):
            raise ValueError("missing target changed sight state")
        if "result" in row:
            expected = {key: row[key] for key in actual}
            if actual != expected:
                raise ValueError(f"saved JP sight differs: {actual} != {expected}")
        if "expected_result" in row and result != row["expected_result"]:
            raise ValueError(
                f"sight boundary returned {result}, expected {row['expected_result']}: {row}"
            )
        if "expected_ray" in row:
            rays = [call[1:] for call in machine.calls if call[0] == "ray"]
            if rays != [row["expected_ray"]]:
                raise ValueError(
                    f"eye/step narrowing, signed halving or count differs: {rays}"
                )
        states.append(
            (
                actual,
                snapshot(machine),
                get(machine, RANGES - 8, 40),
                get(machine, TERRAIN, 28),
                get(machine, HIT, 16),
                machine.sqrt_inputs[:],
                machine.calls[:],
            )
        )
    if states[0] != states[1]:
        raise ValueError(f"original/separately linked sight state differs: {row}")
    return actual


def owned_cases():
    base = dict(
        position=[10000, 0, 20000],
        yaw=0,
        height=1600,
        kind=0x30,
        state=0,
        weapon=0x1000,
        range=24000,
        slot=0,
        target=[10000, 0, 17000],
        target_height=1600,
        target_state=0,
        target_action=0,
        water=False,
        present=True,
        player=[10000, 0, 17000],
        player_yaw=2048,
        tick=0,
        script=0,
        near=False,
        initial_ranges=[20000, 12000, 26000, 14000, 8400, 18200],
        ray_result=0,
    )
    cases = [
        dict(expected_result=1),
        dict(present=False, expected_result=0),
        dict(tick=1, expected_result=0),
        dict(target_action=0x804, expected_result=0),
        dict(target_action=0x400, expected_result=0),
        dict(state=4, expected_result=0),
        dict(target_state=4, expected_result=-2),
        dict(ray_result=HIT, expected_result=-2),
        dict(target_action=0x536, expected_result=-2),
        dict(target_action=0x536, state=5, expected_result=1),
        dict(target=[10000, 1, 17000], target_action=0x702, expected_result=0),
        dict(target=[10000, -3501, 17000], expected_result=-2),
        dict(target=[10000, -3501, 17000], weapon=0x4000, expected_result=1),
        dict(expected_ray=((10000, -1600, 20000, -888), (0, 0, -94), 32)),
        dict(target=[-2147473648, 0, 20000], expected_trap=0x80070BE0),
    ]
    for key, values in {
        "height": (-32768, -1, 0, 32767, 65535),
        "target_height": (-32768, -1, 0, 32767, 65535),
        "range": (-32768, -1, 0, 3000, 3001, 32767),
        "slot": (-32768, -1, 0, 1, 31, 32, 32767),
        "target": (
            [10000 + x, y, 20000 + z]
            for x, y, z in (
                (0, 0, 0),
                (0, 0, -100),
                (0, 0, -101),
                (32766, 0, 0),
                (32767, 0, 0),
                (-32768, 0, 0),
                (0, 65536, -3000),
                (0, -3500, -10000),
            )
        ),
        "yaw": (-32768, -701, -700, -699, -350, -349, 349, 350, 699, 700, 701, 32767),
        "initial_ranges": (
            [20000, -2147483648, 26000, 14000, 8400, 18200],
            [20000, 3000, 26000, 14000, 8400, 18200],
            [20000, 3001, 26000, 14000, 8400, 18200],
            [20000, 12000, 3000, 14000, 8400, 18200],
        ),
    }.items():
        cases.extend({key: value} for value in values)
    cases.extend(
        dict(
            target_state=state,
            target_action=action,
            water=water,
            weapon=weapon,
            near=near,
        )
        for state, action, water, weapon, near in itertools.product(
            (0, 2, 3, 4, 5),
            (0, 0x500, 0x501, 0x502),
            (False, True),
            (0x1000, 0x4000),
            (False, True),
        )
    )
    cases.extend(
        dict(script=script, kind=kind, other_current=True, current_kind=current)
        for script, kind, current in itertools.product(
            (-1, 1, 2, 3), (0x30, 0xE0), (0x30, 0xE0)
        )
    )
    cases += [
        dict(other_current=True, current_state=4, expected_result=0),
        dict(state=4, other_current=True, current_state=0, expected_result=1),
        dict(target_state=2, cover_result=65535),
        dict(target_state=2, cover_result=65536),
        dict(
            target=[10000, -3501, 17000],
            other_current=True,
            current_weapon=0x4000,
            expected_result=1,
        ),
    ]
    return [base | changes for changes in cases]


def owned(machines):
    cases = owned_cases()
    for row in cases:
        run(machines, row)
    return len(cases)


def replay(machines, directory, volume):
    files = volume_files(File(volume))
    map_id, count = None, 0
    with (directory / "jp-sight-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                load_map(machines, files, map_id)
            run(machines, row)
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
        raise ValueError("run the exact GAME.EXE build before sight checks")
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/actor_sight.c", DRAFT, ["ActorFacingAngle"]
    )
    machines = [SightMachine(original), SightMachine(rebuilt)]
    put(machines[1], DRAFT, code)
    print(
        f"Sight: {owned(machines)} owned timing, range, stance, ray and retention cases pass",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP sight oracle: {replay(machines, args.private, args.volume)} records pass with actual terrain queries",
            flush=True,
        )


if __name__ == "__main__":
    main()
