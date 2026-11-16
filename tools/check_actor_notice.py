#!/usr/bin/env python3
"""Check matching bait setup/restore and the corpse-notice draft.

Reuses the existing JP corpse oracle and MCD loader. Terrain and direction run
normally in private replay; voice and alert callbacks retain that oracle's
supplied boundaries. Owned cases also run the matching alert helper directly.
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
from check_actor_actions import CURRENT, PLAYER
from check_actor_idle import A, P, ALERT, initialize
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import read, write
from check_actor_sight import SightMachine
from check_actor_thinking import DIFFICULTY, TABLE, registrations
from check_geometry import ROOT, short
from check_graphics import get, put
from disc import File, volume_files

NOTICE, DRAFT = 0x80033394, 0x801F0000
SET_BAIT, RESTORE, BAIT = 0x80032AA0, 0x80032AD4, 0x80033928
PLACEMENTS, SCAN, COUNT, ACTORS = 0x800C3D68, 0x8008E858, 0x8008E7D6, 0x800C2F58
RAISE, VOICE, RANGES, HIT = 0x800315BC, 0x8001EC68, 0x800C4B78, 0x800C3028
BODY = A + 3 * 0x200


class NoticeMachine(SightMachine):
    def __init__(self, image, trap):
        super().__init__(image)
        self.supply_alert = False
        for address in (RAISE, VOICE):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.notice_boundary, begin=address, end=address
            )
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.on_trap, begin=trap, end=trap)
        self.division_trap = trap

    def notice_boundary(self, cpu, address, size, data):
        first, second = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if address == RAISE:
            self.calls.append(("alert", short(first)))
            if not self.supply_alert:
                return
        else:
            self.calls.append(("voice", (first - A) // 0x200, short(second)))
        cpu.reg_write(mips.UC_MIPS_REG_V0, 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def check_bait(machines):
    count = 0
    for pointer in (0, P, A + 0x4C):
        for machine in machines:
            initialize(machine)
            write(machine, A + 0x5C, "<I", 0x801D0000)
            before = bytearray(get(machine, A - 8, 376))
            struct.pack_into("<I", before, 8 + 0xE0, BAIT)
            struct.pack_into("<I", before, 8 + 0xC4, pointer)
            struct.pack_into("<I", before, 8 + 0x5C, 0)
            before[8 + 0x98 : 8 + 0x9E] = bytes(6)
            globals_before = get(machine, CURRENT, 0x5C)
            if (
                machine.checked_call(SET_BAIT, A, pointer) != 0
                or get(machine, A - 8, 376) != before
                or get(machine, CURRENT, 0x5C) != globals_before
            ):
                raise ValueError(
                    "bait setup changed timers, target, pointer or retained AI slots"
                )
        count += 1
    for slot, code, high, difficulty in itertools.product(
        (-1, 0, 1, 39, 40), (0, 1, 2, 3, 4, 5, 6, 8), (0, 0xFFF0), (1, 3)
    ):
        for machine in machines:
            initialize(machine)
            write(machine, A + 0x94, "<h", slot)
            write(machine, PLACEMENTS + slot * 24 + 4, "<H", high | code)
            write(machine, PLAYER, "<I", 0x801D0000)
            write(machine, DIFFICULTY, "<h", difficulty)
            before = bytearray(get(machine, A - 8, 376))
            struct.pack_into("<I", before, 8 + 0xE0, registrations(machine)[code])
            struct.pack_into("<I", before, 8 + 0xC4, 0)
            struct.pack_into("<I", before, 8 + 0x5C, 0x801D0000)
            placement_before = get(machine, PLACEMENTS + slot * 24, 24)
            if (
                machine.checked_call(RESTORE, A) != 0
                or get(machine, A - 8, 376) != before
                or get(machine, PLACEMENTS + slot * 24, 24) != placement_before
                or machine.random
            ):
                raise ValueError(
                    "idle restoration lost signed stride, nibble lookup or retained state"
                )
        count += 1
    # Retail has no registry bound: a controlled extra entry proves it is scanned.
    for machine in machines:
        initialize(machine)
        write(machine, A + 0x94, "<h", 0)
        write(machine, PLACEMENTS + 4, "<H", 15)
        saved = get(machine, TABLE + 17 * 8, 8)
        write(machine, TABLE + 17 * 8, "<h2xI", 15, 0x801E4000)
        machine.checked_call(RESTORE, A)
        if read(machine, A + 0xE0, "<I")[0] != 0x801E4000:
            raise ValueError("idle registry search acquired a new bound")
        put(machine, TABLE + 17 * 8, saved)
    return count + 1


def setup(machine, row, private):
    initialize(machine)
    for slot in range(5):
        actor = A + slot * 0x200
        put(machine, actor - 8, b"\x69" * 8 + b"\x53" * 360 + b"\x96" * 8)
        write(machine, ACTORS + slot * 4, "<I", actor)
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
            0xB00 if slot == 3 else row["action"],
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
    write(machine, CURRENT, "<I", BODY)
    write(machine, PLAYER, "<I", A)
    write(machine, COUNT, "<h", row.get("count", 5))
    write(machine, SCAN, "<h", row["last"])
    write(machine, DIFFICULTY, "<h", row["difficulty"])
    write(machine, ALERT, "<h", -1234)
    write(machine, RANGES, "<i", row["distance"])
    write(machine, TERRAIN, "<I", MAP)
    for offset in (8, 12, 16, 24):
        write(machine, TERRAIN + offset, "<I", 0)
    put(machine, HIT, b"\x37" * 16)
    # Negative signed remainders address before the table; keep that edge mapped.
    for slot in (-4, -3, -2, -1):
        write(machine, ACTORS + slot * 4, "<I", A + 0x200)
    machine.supply_alert = private
    machine.ray_result = row.get("ray_result")
    machine.calls.clear()


def run(machines, row, private=False, record_ids=None):
    states = []
    for index, machine in enumerate(machines):
        setup(machine, row, private)
        before = [get(machine, A + slot * 0x200 - 8, 408) for slot in range(5)]
        try:
            result = machine.checked_call(NOTICE if index == 0 else DRAFT)
        except unicorn.UcError as error:
            if (
                row.get("count", 5) == 0
                and error.errno == unicorn.UC_ERR_EXCEPTION
                and machine.trap == machine.division_trap
            ):
                if machine.calls or read(machine, SCAN, "<h")[0] != row["last"]:
                    raise ValueError(
                        "zero-count trap changed scan index before division"
                    ) from error
                states.append(
                    (
                        "divide by zero",
                        [get(machine, A + slot * 0x200 - 8, 408) for slot in range(5)],
                    )
                )
                continue
            raise ValueError(f"corpse-notice exception: {row}") from error
        if row.get("count", 5) == 0:
            raise ValueError("corpse scan lost its zero-count division trap")
        if result != 0:
            raise ValueError("corpse notice changed its zero return")
        voices = [event for event in machine.calls if event[0] == "voice"]
        found = voices[0][1] if voices else None
        expected = [bytearray(buf) for buf in before]
        if found is not None:
            if voices != [("voice", found, 7)] or machine.calls[-2:] != [
                ("alert", 3),
                ("voice", found, 7),
            ]:
                raise ValueError("corpse alert/voice order or observer differs")
            struct.pack_into("<I", expected[3], 8, row["body_flags"] | 0x80)
            struct.pack_into("<I", expected[found], 8, (row["flags"] & ~3) | 0x81)
            expected[found][8 + 0xC8 : 8 + 0xD8] = get(machine, BODY + 0x170, 16)
            expected[found][8 + 0x98 : 8 + 0x9E] = bytes(6)
        after = [get(machine, A + slot * 0x200 - 8, 408) for slot in range(5)]
        if after != expected:
            raise ValueError(
                "corpse flags, memory, timer resets or retained actors differ"
            )
        expected_alert = (
            (600, 450, 300)[row["difficulty"] - 1]
            if found is not None and not private
            else -1234
        )
        if read(machine, ALERT, "<h")[0] != expected_alert:
            raise ValueError("corpse alert cause/duration differs")
        actual = dict(observer=read(machine, SCAN, "<h")[0], found=found)
        if "found" in row and found != row["found"]:
            raise ValueError(f"corpse owned boundary found {found}: {row}")
        if private:
            actual |= dict(
                material=read(machine, TERRAIN + 16, "<H")[0],
                index=read(machine, TERRAIN + 24, "<H")[0],
                current=record_ids.get(read(machine, TERRAIN + 12, "<I")[0]),
                last=record_ids.get(read(machine, TERRAIN + 8, "<I")[0]),
            )
            if actual != row["expected"]:
                raise ValueError(
                    f"saved corpse record differs: {actual} != {row['expected']}"
                )
        states.append(
            (
                actual,
                after,
                get(machine, TERRAIN, 28),
                get(machine, HIT, 16),
                get(machine, ALERT, 46),
                machine.sqrt_inputs[:],
                machine.calls[:],
            )
        )
    if states[0] != states[1]:
        raise ValueError(f"original/separately linked corpse state differs: {row}")


def owned_cases():
    base = dict(
        position=[10000, 0, 20000],
        body=[10000, 0, 17000],
        yaw=0,
        height=1600,
        difficulty=2,
        distance=20000,
        last=0,
        body_kind=0x20,
        kind=0x30,
        body_flags=0,
        flags=0,
        state=0,
        action=0,
        loops=-32768,
        ray_result=0,
    )
    cases = [
        dict(found=1),
        dict(ray_result=HIT, found=None),
        dict(count=0),
        dict(last=-32768, found=1),
        dict(last=32767, found=1),
        dict(last=-1, found=None),
        dict(body=[10000, 0, 15904], distance=4096, found=1),
        dict(body=[10000, 0, 15904], distance=4095, found=None),
        # The retail SDK table returns 2996 for sqrt(3000 * 3000).
        dict(distance=2996, found=1),
        dict(distance=2995, found=None),
    ]
    for key, values in {
        "last": range(5),
        "loops": (-32767, -1, 0, 1, 32767),
        "body_kind": (0x10, 0x1F, 0x69, 0x6A, 0x6E, 0x6F),
        "kind": (0x10, 0x1F, 0x69, 0x6A, 0x6E, 0x6F),
        "body_flags": (0x80, 0x81),
        "flags": (1, 2, 3, 4, 8, 0x40, 0x80, 0x100),
        "difficulty": (1, 2, 3),
        "state": (0, 9, 10, 11),
        "action": (0, 0x70C),
        "yaw": (-32768, -700, -699, 699, 700, 32767),
        "height": (-32768, -501, -1, 0, 1, 1801, 32767),
        "body": (
            [10000, y, 20000 + z]
            for y, z in (
                (0, -32768),
                (0, -32767),
                (0, -32766),
                (0, -100),
                (0, -101),
                (-5000, -1000),
                (-1000, -4000),
                (0, 0),
            )
        ),
    }.items():
        cases.extend({key: value} for value in values)
    return [base | changes for changes in cases]


def owned(machines):
    cases = owned_cases()
    for row in cases:
        run(machines, row)
    return len(cases)


def replay(machines, directory, volume):
    files = volume_files(File(volume))
    map_id, count, record_ids = None, 0, {}
    with (directory / "jp-corpse-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                record_ids = load_map(machines, files, map_id)
            run(machines, row, private=True, record_ids=record_ids)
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
        raise ValueError("run the exact GAME.EXE build before notice checks")
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/actor_corpse_notice.c",
        DRAFT,
        ["CorpseObserverIndex", "GameDifficulty"],
    )
    trap_offset = code.index(bytes.fromhex("0d000700"))
    machines = [
        NoticeMachine(original, 0x8003341C),
        NoticeMachine(rebuilt, DRAFT + trap_offset),
    ]
    put(machines[1], DRAFT, code)
    print(
        f"Bait setup/restore: {check_bait(machines)} pointer, timer, registry and retention cases pass",
        flush=True,
    )
    print(
        f"Corpse notice: {owned(machines)} owned scan, category, geometry, ray and retention cases pass",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP corpse oracle: {replay(machines, args.private, args.volume)} records pass with actual terrain queries",
            flush=True,
        )


if __name__ == "__main__":
    main()
