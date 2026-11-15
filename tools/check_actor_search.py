#!/usr/bin/env python3
"""Verify waiting/pursuit AI and reuse all existing JP search records.

Private replay executes original terrain over the user's MCD resources, using
the existing bounded SDK normalization fixture. Action changes retain the saved
oracle's supplied boundary. These are instruction checks, not ordinary play.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from check_actor_alert_programs import AlertMachine, base as combat_base, setup
from check_actor_combat import SEPARATE_ROTATION
from check_actor_idle import A, R, ALERT, BRAIN_GLOBAL, FACING, FLAGS, snapshot
from check_actor_physics import MAP, TERRAIN, flat_map, load_map
from check_actor_setup import read, write
from check_actor_thinking import SEED
from check_geometry import ROOT, short
from check_graphics import get, put
from check_terrain_height import HIT, NORMAL, TRAVERSAL, HeightMachine
from disc import File, volume_files

FUNCTIONS = dict(wait=0x800383FC, pursue=0x80038844)
FINISH = 0x800387FC
SEPARATE_POSITION = 0x801E6200
TRAPS = (0x80038520, 0x80038608, 0x80038674, 0x80038D00, 0x80038DEC, 0x80038E58)


class SearchMachine(AlertMachine):
    normal = HeightMachine.normal

    def __init__(self, image):
        super().__init__(image)
        self.finished = False
        self.rays = []
        self.ray_results = None
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMAL, end=NORMAL + 0xF0
        )
        for address in (FINISH, TRAVERSAL):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.search_boundary, begin=address, end=address
            )
        for address in (*TRAPS, 0x80070BE0):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.on_trap, begin=address, end=address
            )

    def search_boundary(self, cpu, address, size, data):
        if address == FINISH:
            self.finished = True
            return
        position, step, count = (
            cpu.reg_read(mips.UC_MIPS_REG_A0 + index) for index in range(3)
        )
        if position != A + 0x4C or short(count) != 0:
            raise ValueError("pursuit changed the terrain traversal arguments")
        ray = (read(self, position, "<3i"), read(self, step, "<3h"))
        self.rays.append(ray)
        self.events.append(("traverse", *ray))
        if self.ray_results is not None:
            index = len(self.rays) - 1
            if index >= len(self.ray_results):
                raise ValueError("unexpected extra pursuit traversal")
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.ray_results[index])
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def base(**changes):
    return (
        combat_base(
            mode="wait",
            visibility=0,
            alert=2,
            align=False,
            timer=0,
            turning=0,
            position=[10000, 0, 10000],
            destination=[14000, 0, 10000],
            memory=[10000, 0, 10000],
        )
        | changes
    )


def run(machines, row, ids, private=False):
    states = []
    for machine in machines:
        setup(
            machine,
            row
            | dict(
                delay=row["timer"],
                return_delay=row["turning"],
                offset=row["memory"],
                target_position=row["destination"],
            ),
            private,
        )
        brain = read(machine, BRAIN_GLOBAL, "<I")[0]
        write(
            machine, brain + 0x58, "<I", FUNCTIONS["wait" if row["align"] else "pursue"]
        )
        write(machine, ALERT, "<h", row["alert"])
        write(machine, SEPARATE_ROTATION, "<4h", 13, row.get("other_yaw", 17), 19, -123)
        write(machine, SEPARATE_POSITION, "<4i", 123, -456, 789, -2222)
        if row.get("separate_rotation"):
            write(machine, A + 0x30, "<I", SEPARATE_ROTATION)
        if row.get("separate_position"):
            write(machine, A + 0x2C, "<I", SEPARATE_POSITION)
        write(machine, TERRAIN, "<I", MAP)
        for offset in (8, 12, 16, 24):
            write(machine, TERRAIN + offset, "<I", 0)
        put(machine, HIT - 16, b"\x37" * 32)
        machine.finished = False
        machine.rays.clear()
        machine.ray_results = row.get("rays")
        try:
            result = machine.checked_call(FUNCTIONS[row["mode"]])
        except unicorn.UcError as error:
            if (
                error.errno != unicorn.UC_ERR_EXCEPTION
                or not row.get("trap")
                or machine.trap != row["trap"]
            ):
                raise ValueError(f"search exception: {row}") from error
            result = 0
        else:
            if row.get("trap"):
                raise ValueError("search suppressed an original division trap")
        timer, turning, behavior, phase = read(machine, brain + 4, "<4B")
        elapsed = read(machine, brain + 8, "<h")[0]
        if row["mode"] == "wait":
            phase_state = dict(turning=timer, aligning=turning)
        elif phase < 3:
            phase_state = dict(phase="following", detour=phase != 0, elapsed=elapsed)
        elif phase == 3:
            phase_state = dict(phase="looking", elapsed=timer, turning=turning)
        else:
            phase_state = dict(phase="waiting", turning=timer, aligning=turning)
        actual = dict(
            held=result & 65535,
            flags=read(machine, FLAGS, "<I")[0],
            alert=read(machine, ALERT, "<h")[0],
            angle=read(machine, brain + 2, "<h")[0],
            yaw=read(machine, R + 2, "<h")[0],
            actor_yaw=read(machine, read(machine, A + 0x30, "<I")[0] + 2, "<h")[0],
            facing=read(machine, FACING, "<i")[0],
            forced=read(machine, brain + 0x2C, "<I")[0],
            seed=read(machine, SEED, "<I")[0],
            destination=list(read(machine, A + 0x4C, "<3i")),
            destination_pad=read(machine, A + 0x58, "<i")[0],
            memory=list(read(machine, brain + 0x34, "<3i")),
            memory_pad=read(machine, brain + 0x40, "<i")[0],
            phase=phase_state,
            phase_id=phase,
            timer=timer,
            turning=turning,
            behavior=behavior,
            elapsed=elapsed,
            current=ids[read(machine, TERRAIN + 12, "<I")[0]],
            last=ids[read(machine, TERRAIN + 8, "<I")[0]],
            material=read(machine, TERRAIN + 16, "<H")[0],
            index=read(machine, TERRAIN + 24, "<H")[0],
            random=len(machine.random),
            actions=machine.actions[:],
            finished=machine.finished,
            rays=machine.rays[:],
            roots=machine.sqrt_inputs[:],
        )
        wanted = row["expected"] if private else row.get("wanted", {})
        selected = {key: actual[key] for key in wanted}
        if selected != wanted:
            raise ValueError(f"search result: {selected} != {wanted}; {row}")
        if read(machine, SEPARATE_POSITION, "<4i") != (123, -456, 789, -2222):
            raise ValueError("search modified the actor's position buffer")
        states.append(
            (
                result,
                actual,
                snapshot(machine),
                get(machine, SEPARATE_ROTATION, 8),
                get(machine, TERRAIN, 28),
                get(machine, HIT - 16, 32),
                machine.events[:],
            )
        )
    if states[0] != states[1]:
        raise ValueError(f"original/rebuilt search state differs: {row}")


def owned(machines):
    ids = flat_map(machines)
    cases = []
    for visibility, alert, kind, cached in itertools.product(
        (-32768, -3, -2, -1, 0, 1, 2, 3, 32767),
        (0, 1, -1),
        (0x30, 0xDF, 0xE0, 0xFF),
        (0, 0x108003, 0x1234FFFF),
    ):
        cases.append(base(visibility=visibility, alert=alert, kind=kind, cached=cached))
    for align, turning, angle, forced in itertools.product(
        (False, True), (0, 249, 250, 255), (-2048, -201, 0, 201, 2048), (0, 0x200010)
    ):
        cases.append(
            base(
                align=align,
                alert=0,
                visibility=-1,
                turning=turning,
                angle=angle,
                forced=forced,
                cached=0x108003,
                timer=31,
                phase=4,
                elapsed=149,
                roaming=True,
            )
        )
    for mode, angle, distance, flags, turn, seed in itertools.product(
        FUNCTIONS,
        (-201, -200, 0, 200, 201),
        (1999, 2000, 4000, 4001),
        (0, 0x100000),
        (-32, 1, 32),
        (0, 3),
    ):
        cases.append(
            base(
                mode=mode,
                phase=3,
                angle=angle,
                distance=distance,
                flags=flags,
                turn=turn,
                seed=seed,
            )
        )
    for mode, timer, turning, held, loops in itertools.product(
        FUNCTIONS, (0, 1, 31, 250, 255), (0, 1, 250), (0, 0xFFFF), (-1, 0, 1)
    ):
        cases.append(
            base(
                mode=mode, phase=3, timer=timer, turning=turning, held=held, loops=loops
            )
        )
    for phase, x, y in itertools.product(
        (0, 1, 2, 3, 4, 5, 255),
        (499, 500, 3499, 3500),
        (-5001, -5000, -2001, -2000, 2000, 2001),
    ):
        cases.append(
            base(mode="pursue", phase=phase, destination=[10000 + x, y, 10000])
        )
    for phase, elapsed in itertools.product(
        (0, 1, 2), (-32768, -1, 0, 149, 150, 151, 32767)
    ):
        cases.append(
            base(
                mode="pursue",
                phase=phase,
                elapsed=elapsed,
                wanted=dict(
                    phase_id=3 if elapsed > 150 else phase, elapsed=short(elapsed + 1)
                ),
            )
        )
    for mode, distance, angle, seed, trap in (
        ("wait", 4001, 0, 0, TRAPS[0]),
        ("wait", 2000, 201, 3, TRAPS[1]),
        ("wait", 2000, 200, 0, TRAPS[2]),
        ("pursue", 4001, 0, 0, TRAPS[3]),
        ("pursue", 2000, 201, 3, TRAPS[4]),
        ("pursue", 2000, 200, 0, TRAPS[5]),
    ):
        cases.append(
            base(
                mode=mode,
                phase=3,
                distance=distance,
                angle=angle,
                seed=seed,
                flags=0x100000,
                turn=0,
                trap=trap,
            )
        )
    for mode in FUNCTIONS:
        cases.append(
            base(
                mode=mode,
                phase=3,
                separate_brain=True,
                separate_rotation=True,
                angle=301,
                yaw=123,
                other_yaw=32767,
                wanted=dict(yaw=123, actor_yaw=-32468, facing=0, angle=0),
            )
        )
    for mode in FUNCTIONS:
        cases.append(
            base(
                mode=mode,
                phase=4,
                separate_brain=True,
                alert=0,
                visibility=-2,
                cached=0x1234FFFF,
                timer=255,
                turning=255,
                elapsed=-32768,
                roaming=True,
                wanted=dict(
                    flags=0xFFFFFF7C,
                    held=0,
                    finished=True,
                    timer=0,
                    turning=0,
                    phase_id=0,
                    behavior=0,
                    elapsed=0,
                    memory=[0, 0, 0],
                    memory_pad=-5678,
                    actions=[0x701],
                ),
            )
        )
    for rays, destination in (([0], [11000, 0, 10000]), ([1, 0], [10000, 0, 12000])):
        cases.append(
            base(
                mode="pursue",
                destination=[10000, 0, 10000],
                memory=[11000, 0, 12000],
                elapsed=149,
                rays=rays,
                wanted=dict(
                    phase_id=1,
                    elapsed=149,
                    destination=destination,
                    destination_pad=-3456,
                ),
            )
        )
    cases += [
        base(
            mode="pursue",
            destination=[10000, 0, 10000],
            memory=[11000, 0, 12000],
            separate_position=True,
            rays=[1, 1],
            elapsed=149,
            wanted=dict(
                phase_id=3,
                elapsed=1,
                destination=[123, -456, 789],
                destination_pad=-2222,
            ),
        ),
        base(
            mode="pursue",
            destination=[10000, 0, 10000],
            memory=[75536, 0, 12000],
            rays=[0],
            wanted=dict(
                phase_id=1,
                destination=[10000, 0, 12000],
                rays=[((10000, 0, 10000), (0, 0, 2000))],
            ),
        ),
        base(
            mode="pursue",
            destination=[10000, 0, 10000],
            memory=[11000, -3001, 12000],
            rays=[],
            wanted=dict(phase_id=3, elapsed=1, rays=[], destination_pad=-3456),
        ),
        base(
            mode="pursue",
            phase=3,
            timer=91,
            held=0x20,
            elapsed=149,
            roaming=True,
            wanted=dict(phase_id=4, elapsed=0, timer=0, turning=0, behavior=0, held=0),
        ),
        base(mode="pursue", destination=[10000, 0, 10000], memory=[11000, 0, 12000]),
        base(mode="pursue", destination=[10000, 0, 10000], memory=[10000, 0, 12000]),
        base(
            mode="pursue",
            visibility=1,
            phase=4,
            alert=1,
            cached=0x1234FFFF,
            wanted=dict(flags=0x1234FFFE, phase_id=4, random=0, roots=[], held=0),
        ),
    ]
    counts = Counter()
    for row in cases:
        run(machines, row, ids)
        counts[row["mode"]] += 1
    return dict(counts)


def replay(machines, directory, volume):
    files = volume_files(File(volume))
    weapons = {
        row["kind"]: int(row["fields"][3], 16) & 65535
        for row in json.loads((directory / "jp-characters.json").read_text())
    }
    counts = Counter()
    map_id, ids = None, None
    with (directory / "jp-search-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
            run(
                machines,
                base() | row | dict(weapon=weapons[row["kind"]]),
                ids,
                private=True,
            )
            counts[row["mode"]] += 1
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private search replay requires both --private and --volume")
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before search checks")
    machines = [SearchMachine(original), SearchMachine(rebuilt)]
    print(f"Search AI: {owned(machines)} owned cases pass", flush=True)
    if args.private:
        print(
            f"Existing JP search: {replay(machines, args.private, args.volume)} pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
