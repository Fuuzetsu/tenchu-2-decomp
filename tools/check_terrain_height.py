#!/usr/bin/env python3
"""Compare matching height queries and replay existing JP terrain instructions.

Probe/ray/traversal callers use a redirected entry on the independent C machine.
VectorNormal uses the existing private oracle's bounded SQR/GPF model;
this is not a full GTE implementation or ordinary-play verification.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, TERRAIN, TERRAIN_SCRATCH, load_map
from check_actor_setup import read, write
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_terrain_probe import (
    HEIGHT,
    MISSING,
    PROBE,
    SAVED,
    STACK,
    ProbeMachine,
    initialize,
    run,
)
from disc import File, volume_files

SOURCE, NORMAL = 0x80190000, 0x8006FE20
RAY, TRAVERSAL = 0x8002E654, 0x8002E1D4
POSITION, STEP, HIT = 0x801B0000, 0x801B0010, 0x800C3028
GP_EXTERNS = (
    "TerrainMaterial",
    "TerrainCurrentNode",
    "TerrainLastNode",
    "CurrentTerrain",
    "TerrainNodeIndex",
)


class HeightMachine(ProbeMachine):
    def __init__(self, image, source=False):
        super().__init__(image, PROBE)
        self.source = source
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMAL, end=NORMAL + 0xF0
        )

    def height(self, cpu, address, size, data):
        super().height(cpu, address, size, data)
        if self.source and self.responses is None:
            cpu.reg_write(mips.UC_MIPS_REG_PC, SOURCE)

    def normal(self, cpu, address, size, data):
        instruction = read(self, address, "<I")[0]
        if instruction >> 26 != 0x12:
            return
        rs, rt, rd = (
            (instruction >> 21) & 31,
            (instruction >> 16) & 31,
            (instruction >> 11) & 31,
        )
        if rs == 4:
            value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            if rd == 30:
                self.gte[31] = (
                    32
                    - (value if value < 0x80000000 else value ^ 0xFFFFFFFF).bit_length()
                )
            elif rd in (8, 9, 10, 11):
                self.gte[rd] = short(value)
            else:
                raise ValueError(f"unexpected normal GTE transfer: {instruction:#x}")
        elif rs == 0:
            cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.gte[rd] & 0xFFFFFFFF)
        elif instruction == 0x4AA00428:
            for index in range(3):
                self.gte[25 + index] = signed(self.gte[9 + index] ** 2)
        elif instruction == 0x4B90003D:
            for index in range(3):
                self.gte[25 + index] = signed(self.gte[8] * self.gte[9 + index])
        else:
            raise ValueError(f"unsupported normal GTE operation: {instruction:#x}")
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)


def floor(machines, position, mode):
    results = []
    for machine in machines:
        machine.events.clear()
        saved = [0x23450000 + index * 19 for index in range(len(SAVED))]
        for register, value in zip(SAVED, saved):
            machine.cpu.reg_write(register, value)
        result = machine.call(HEIGHT, *position, mode)
        if (
            machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != STACK
            or [machine.cpu.reg_read(register) for register in SAVED] != saved
        ):
            raise ValueError("height query failed to restore its stack/registers")
        results.append((result, get(machine, TERRAIN, 28)))
    if any(result != results[0] for result in results[1:]):
        raise ValueError(
            f"height implementations differ at {position}, mode {mode}: {results}"
        )
    return results[0][0]


def node(y=0, dy=0, bounds=(-100, -100, 100, 100), material=0, division=65535):
    return (y, dy, *bounds, material, division)


def cell(
    machines,
    nodes,
    starts=(0, 0, 0),
    minimum=None,
    maximum=None,
    count=None,
    size=2000,
    origin=(-1000, -1000),
    terrain_address=TERRAIN,
    default_probe=TERRAIN_SCRATCH,
):
    for machine in machines:
        initialize(machine, terrain_address, default_probe)
        put(machine, MAP, bytes(0x400))
        write(machine, MAP, "<I6h", 0xA0000000, *origin, 1, 1, size, 1)
        write(
            machine,
            MAP + 16,
            "<6hI",
            min(n[0] + min(n[1], 0) for n in nodes) if minimum is None else minimum,
            max(n[0] + max(n[1], 0) for n in nodes) if maximum is None else maximum,
            len(nodes) if count is None else count,
            *starts,
            MAP + 0x100,
        )
        for index, value in enumerate(nodes):
            write(machine, MAP + 0x100 + index * 16, "<6h2H", *value)
        write(machine, terrain_address + 16, "<H", 0x9876)
        write(machine, terrain_address + 24, "<I", 0x76543210)


def check_edges(machines):
    cases = []
    modes = (-32768, -1, 0, 1, 2, 3, 4, 32767, 65536, 65538)
    for material, y, mode in itertools.product(
        (0, 0x100, 0x200, 0x300, 0x400, 0x8000, 0xC000),
        (-655370, -11, -10, -9, 0, 9, 10, 655360),
        modes,
    ):
        cases.append(
            dict(nodes=[node(material=material)], position=[0, y, 0], mode=mode)
        )
    for x, z, mode in itertools.product(
        (-1001, -1000, -999, 999, 1000), (-1001, 999, 1000), (0, 1, 2)
    ):
        cases.append(dict(nodes=[node()], position=[x, 0, z], mode=mode))
    for material, dy, x, z in itertools.product(
        (0, 0x4000, 0x8000, 0xC000),
        (-32768, -101, 101, 32767),
        (-999, -1, 999),
        (-999, 1, 999),
    ):
        cases.append(
            dict(
                nodes=[node(dy=dy, material=material)], position=[x, -327680, z], mode=1
            )
        )
    for material, division, mode in itertools.product(
        (0, 0x4000, 0x8000, 0xC000), (0, 1, 0x8000, 0xFFFF), (0, 1, 2, 3)
    ):
        cases.append(
            dict(
                nodes=[node(division=division, material=material), node(y=100)],
                position=[0, 0, 0],
                mode=mode,
            )
        )
    for bounds, x, z in (
        ((-32768, -32768, 32767, 32767), 0, 0),
        ((-32768, -1, 1, 1), 0, 0),
        ((-1, -32768, 1, 1), 0, 0),
    ):
        for material, division in itertools.product(
            (0, 0x8000, 0xC000), (1, 0x8000, 0xFFFF)
        ):
            cases.append(
                dict(
                    nodes=[
                        node(
                            dy=100, bounds=bounds, material=material, division=division
                        )
                    ],
                    position=[x, -1000, z],
                    mode=1,
                )
            )
    for y, starts in itertools.product(
        (-1, 0, 9, 10, 19, 20, 29, 30, 40), ((1, 2, 3), (-1, 0, 4))
    ):
        cases.append(
            dict(
                nodes=[node(y=i, material=i) for i in range(5)],
                position=[0, y, 0],
                mode=1,
                starts=starts,
            )
        )
    for mode, cached, division in itertools.product(
        (0, 1, 2, 3), (0, 1), (0xFFFF, 0xFFFE)
    ):
        cases.append(
            dict(
                nodes=[node(y=0), node(y=100, division=division)],
                position=[0, -1, 0],
                mode=mode,
                cached=cached,
            )
        )
    for x, size, count in itertools.product(
        (-2147483648, -327680001, -20001, -10001, 10000, 20000, 2147483647),
        (-2000, 2000),
        (0, -1, 1),
    ):
        cases.append(
            dict(
                nodes=[node()],
                position=[x, -1, 0],
                mode=2,
                size=size,
                count=count,
                cached=0,
            )
        )
    for row in cases:
        cell(
            machines,
            row["nodes"],
            **{key: row[key] for key in ("starts", "size", "count") if key in row},
        )
        for machine in machines:
            write(machine, TERRAIN + 8, "<I", MAP + 0x100)
            if "cached" in row:
                write(machine, TERRAIN + 12, "<I", MAP + 0x100 + row["cached"] * 16)
        before = get(machines[0], MAP, 0x400)
        floor(machines, row["position"], row["mode"])
        if any(get(machine, MAP, 0x400) != before for machine in machines):
            raise ValueError("height query mutated its map")

    # Cache reuse reports index zero; base mode retains the prior index.
    cell(machines, [node(), node(y=100)])
    for machine in machines:
        write(machine, TERRAIN + 12, "<I", MAP + 0x110)
    if (
        floor(machines, (0, 0, 0), 0) != 1000
        or read(machines[0], TERRAIN + 24, "<I")[0] != 0x76543210
    ):
        raise ValueError("base query lost the cached node or retained index")
    if (
        floor(machines, (0, 0, 0), 1) != 1000
        or read(machines[0], TERRAIN + 24, "<I")[0] != 0
    ):
        raise ValueError("cached surface query did not use local index zero")
    if floor(machines, (0, 0, 0), 2) != 0:
        raise ValueError("uncached query failed to restart at the cell's first node")

    # Outside-cell failure preserves both cursors; a scanned hole clears only current.
    cell(machines, [node(division=0)])
    for machine in machines:
        write(machine, TERRAIN + 8, "<2I", MAP + 0x110, MAP + 0x100)
    if floor(machines, (20000, 0, 0), 2) != MISSING or read(
        machines[0], TERRAIN + 8, "<2I"
    ) != (MAP + 0x110, MAP + 0x100):
        raise ValueError("early cell failure changed the cursor")
    if floor(machines, (0, 0, 0), 2) != MISSING or read(
        machines[0], TERRAIN + 8, "<2I"
    ) != (MAP + 0x100, 0):
        raise ValueError("scanned hole failed to retain last and clear current")
    return len(cases) + 5


def cursor(machine, ids):
    return dict(
        current=ids[read(machine, TERRAIN + 12, "<I")[0]],
        last=ids[read(machine, TERRAIN + 8, "<I")[0]],
        material=read(machine, TERRAIN + 16, "<H")[0],
        index=read(machine, TERRAIN + 24, "<H")[0],
    )


def replay(machines, records, files):
    map_id, ids, counts = None, None, Counter()
    with records.open() as stream:
        for line in stream:
            row = json.loads(line)
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
                for machine in machines:
                    initialize(machine)
                    put(machine, HIT - 16, bytes(32))
            for machine in machines:
                machine.events.clear()
                if row["reset"]:
                    write(machine, TERRAIN + 12, "<I", 0)
            if row["kind"] == "floor":
                result = floor(machines, row["position"], row["mode"])
                actual = dict(result=None if result == MISSING else result)
            elif row["kind"] == "probe":
                actual = dict(probe=run(machines, row)["probe"])
            elif row["kind"] == "ray":
                results = []
                for machine in machines:
                    write(machine, POSITION, "<4i", *row["position"], 0)
                    write(machine, STEP, "<4h", *row["step"], 0)
                    result = machine.call(
                        TRAVERSAL if row.get("traversal") else RAY,
                        POSITION,
                        STEP,
                        row["count"],
                        instruction_limit=500000,
                    )
                    results.append(
                        (
                            result,
                            get(machine, HIT - 16, 32),
                            get(machine, TERRAIN, 28),
                            get(machine, POSITION, 24),
                        )
                    )
                if any(result != results[0] for result in results[1:]):
                    raise ValueError(
                        f"terrain ray implementations differ: {row}; {results}"
                    )
                actual = dict(
                    hit=list(read(machines[0], results[0][0], "<3i"))
                    if results[0][0]
                    else None
                )
            else:
                raise ValueError(f"unrecognized terrain record: {row['kind']}")
            actual.update(cursor(machines[0], ids))
            if actual != {key: row[key] for key in actual}:
                raise ValueError(
                    f"saved terrain record differs: {actual}; input: {row}"
                )
            counts[row["kind"] + ("_traversal" if row.get("traversal") else "")] += 1
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private replay requires both --private and --volume")
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before terrain checks")
    source = compile_fixture(ROOT / "src/game.exe/terrain_height.c", SOURCE, GP_EXTERNS)
    machines = [
        HeightMachine(original),
        HeightMachine(rebuilt),
        HeightMachine(rebuilt, source=True),
    ]
    put(machines[2], SOURCE, source)
    print(
        f"Terrain height: {check_edges(machines)} arithmetic, mask, slope, bucket and cache cases pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        files = volume_files(File(args.volume))
        for name in ("jp-terrain-oracle.jsonl", "jp-terrain-search-oracle.jsonl"):
            print(
                f"Existing {name}: {replay(machines, args.private / name, files)} pass retail/rebuilt/independent height C",
                flush=True,
            )


if __name__ == "__main__":
    main()
