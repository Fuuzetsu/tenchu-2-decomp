#!/usr/bin/env python3
"""Check matching terrain probing against retail and existing private JP records.

Owned boundary cases supply height-query results to isolate probe decisions.
Flat-cell and private MCD cases execute the matching height-query body. The
private replay seeds the cursor once from the preceding recorded ray, then
carries actual probe state forward. It does not revalidate the earlier rays
or establish ordinary play.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, TERRAIN, TERRAIN_SCRATCH, flat_map, load_map
from check_actor_setup import read, write
from check_geometry import ROOT, Machine, short, signed
from check_graphics import get, put
from disc import File, volume_files

PROBE, HEIGHT, SOURCE = 0x8002DED0, 0x8002D960, 0x80190000
RESULT, STACK, SPAD = 0x801B0020, 0x801FF000, 0x1F800000
MISSING = -0x80000000
GP_EXTERNS = (
    "TerrainCurrentNode",
    "TerrainMaterial",
    "TerrainOptions",
    "TerrainAvoidWater",
)
SAVED = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]


class ProbeMachine(Machine):
    def __init__(self, image, entry):
        super().__init__(image)
        self.entry = entry
        self.responses = None
        self.events = []
        self.cpu.mem_map(SPAD, 0x1000)
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.height, begin=HEIGHT, end=HEIGHT)

    def height(self, cpu, address, size, data):
        arguments = tuple(
            signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4)
        )
        self.events.append(
            (
                arguments,
                cpu.reg_read(mips.UC_MIPS_REG_SP),
                read(self, TERRAIN + 12, "<I")[0],
            )
        )
        if self.responses is None:
            return
        index = len(self.events) - 1
        if index >= len(self.responses):
            raise ValueError("probe made an unexpected extra height query")
        height, material = self.responses[index]
        write(self, TERRAIN + 8, "<2I", MAP + 32 + index * 16, MAP + 32 + index * 16)
        write(self, TERRAIN + 16, "<H", material)
        write(self, TERRAIN + 24, "<H", index)
        cpu.reg_write(mips.UC_MIPS_REG_V0, height & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine, terrain=TERRAIN, default_probe=TERRAIN_SCRATCH):
    put(machine, terrain, bytes(28))
    write(machine, terrain, "<I", MAP)
    write(machine, terrain + 18, "<h", 37)  # Adjacent collision counter.
    for address in (RESULT, default_probe):
        put(machine, address - 8, b"\x69" * 8 + bytes(16) + b"\x96" * 8)


def invoke(machine, row):
    machine.responses = row.get("responses")
    machine.events.clear()
    machine.cpu.mem_write(SPAD, b"\x71" * 0x1000)
    write(machine, TERRAIN + 4, "<I", row.get("avoid", 0))
    write(machine, TERRAIN + 20, "<I", row.get("ignore", 0))
    destination = TERRAIN_SCRATCH if row.get("null") else RESULT
    write(machine, destination, "<ii4H", *row.get("previous", [0] * 6))
    write(machine, STACK + 16, "<I", 0 if row.get("null") else destination)
    saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
    for register, value in zip(SAVED, saved):
        machine.cpu.reg_write(register, value)
    result = machine.call(machine.entry, *row["position"], row["width"])
    if result != signed(destination):
        raise ValueError(f"wrong result pointer: {result:#x} != {destination:#x}")
    if (
        machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != STACK
        or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != 0x8008E464
        or [machine.cpu.reg_read(register) for register in SAVED] != saved
    ):
        raise ValueError("probe failed to restore its stack or saved registers")
    if not machine.events or len(machine.events) not in (1, 5):
        raise ValueError(f"unexpected height-query count: {machine.events}")
    position, width = row["position"], short(row["width"])
    corners = [(-1, -1), (1, -1), (-1, 1), (1, 1)]
    expected = [tuple(position) + (2,)] + [
        (
            signed(position[0] + x * width),
            position[1],
            signed(position[2] + z * width),
            2,
        )
        for x, z in corners
    ]
    for index, (arguments, stack, _) in enumerate(machine.events):
        if arguments != expected[index] or stack != (
            STACK - 56 if index == 0 else SPAD + 0xE4
        ):
            raise ValueError(f"wrong query arguments/stack: {machine.events}")
    if bytes(machine.cpu.mem_read(SPAD + 0x100, 0xF00)) != b"\x71" * 0xF00:
        raise ValueError("probe wrote outside its scratchpad stack reservation")
    return dict(
        probe=list(read(machine, destination, "<ii4H")),
        context=get(machine, TERRAIN, 28),
        result=get(machine, RESULT - 8, 32),
        default=get(machine, TERRAIN_SCRATCH - 8, 32),
        events=machine.events[:],
    )


def run(machines, row):
    results = [invoke(machine, row) for machine in machines]
    if any(result != results[0] for result in results[1:]):
        differences = {
            key: [result[key] for result in results]
            for key in results[0]
            if any(result[key] != results[0][key] for result in results[1:])
        }
        raise ValueError(
            f"terrain probe implementations differ: {differences}; input: {row}"
        )
    return results[0]


def boundary_case(**changes):
    return dict(position=[0, 0, 0], width=450, responses=[(0, 0)] * 5) | changes


def check_edges(machines):
    cases = [
        boundary_case(
            null=True,
            previous=[17, 1999, 0x3000, 9, 0, 0],
            responses=[(0, 0x1000)] * 5,
            expected=[0, 0, 0x1000, 0, 0, 0],
        ),
        boundary_case(
            avoid=1,
            responses=[(0, 0x200)] + [(0, 0)] * 4,
            expected=[0, 0, 0x200, 0, 0, 0],
        ),
        boundary_case(
            responses=[(MISSING, 0x200)], expected=[MISSING, 0, 0x200, 15, 0, 0]
        ),
        boundary_case(
            responses=[(0, 0), (0, 0), (1, 0), (-1, 0), (MISSING, 0)],
            expected=[0, 0, 0, 8, 2, 4],
        ),
        boundary_case(
            responses=[(0, 0), (-500, 0), (-501, 0), (-501, 0x8000), (1, 0)],
            expected=[0, 0, 0, 2, 8, 5],
        ),
        boundary_case(
            avoid=1,
            responses=[(0, 0), (0, 0x200), (0, 0x1200), (0, 0x300), (0, 0x201)],
            expected=[0, 0, 0, 11, 0, 0],
        ),
    ]
    for old, centre, corner, options in itertools.product(
        range(4), range(4), range(4), (0, 1, 2, 3)
    ):
        cases.append(
            boundary_case(
                previous=[0, 0, old << 12, 0, 0, 0],
                ignore=options,
                responses=[(0, centre << 12)] + [(0, corner << 12)] * 4,
            )
        )
    for height, width, drop, material in itertools.product(
        (1799, 1800, 1801), (450, 0, -450), (499, 500, 501), (0, 0x8000)
    ):
        cases.append(
            boundary_case(
                position=[0, -height, 0],
                width=width,
                responses=[(0, material)] + [(-drop, 0)] * 4,
            )
        )
    for width in (-32768, -450, -1, 0, 1, 32767, 65535, 65536):
        cases.append(boundary_case(position=[0x7FFFFFFF, -11, MISSING], width=width))
    for avoid in (0, 1, 2, 32768, 65535, 65536):
        for material in (0x200, 0x201, 0x1200, 0xA200, 0x100, 0x300):
            cases.append(
                boundary_case(avoid=avoid, responses=[(0, 0)] + [(0, material)] * 4)
            )
    for previous, null in itertools.product(
        (
            [0, 1999, 0x3000, 15, 0, 0],
            [0, 2000, 0x3000, 15, 0, 0],
            [0, -1, 0x3000, 15, 1, 0],
            [0, -1, 0x3000, 15, 0, 0x8000],
        ),
        (False, True),
    ):
        cases.append(boundary_case(previous=previous, null=null))
    for centre, y, corner in (
        (0x7FFFFFFF, -1, -1),
        (-0x7FFFFFFF, 1, 0x7FFFFFFF),
        (0, MISSING, -501),
    ):
        cases.append(
            boundary_case(
                position=[0, y, 0], responses=[(centre, 0)] + [(corner, 0)] * 4
            )
        )
    for row in cases:
        for machine in machines:
            initialize(machine)
            write(machine, TERRAIN + 8, "<2I", MAP + 48, MAP + 32)
        actual = run(machines, row)
        previous = row.get("previous", [0] * 6)
        cache = 0 if previous[1] >= 2000 or previous[4] or previous[5] else MAP + 32
        if actual["events"][0][2] != cache:
            raise ValueError(f"wrong centre-query cache invalidation: {row}")
        if "expected" in row and actual["probe"] != row["expected"]:
            raise ValueError(
                f"wrong probe boundary result: {actual['probe']} != {row['expected']}"
            )
    return len(cases)


def check_flat_maps(machines):
    count = 0
    for material in (0, 0x100, 0x200, 0x300, 0x400, 0x8000):
        flat_map(machines, ((0, material),))
        for position, width, null in itertools.product(
            ((0, -1000, 0), (99990, 0, 99990), (100000, 0, 0), (-100010, 1, 0)),
            (-450, 0, 450),
            (False, True),
        ):
            for machine in machines:
                initialize(machine)
            run(machines, dict(position=position, width=width, null=null, avoid=1))
            count += 1
    return count


def replay_private(machines, directory, volume):
    files = volume_files(File(volume))
    map_id, ids, previous, count = None, None, None, 0
    with (directory / "jp-terrain-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if row["kind"] != "probe":
                previous = row
                continue
            if row["map"] != map_id:
                map_id = row["map"]
                ids = load_map(machines, files, map_id)
                reverse = {
                    tuple(node) if node is not None else None: address
                    for address, node in ids.items()
                }
                if (
                    previous is None
                    or previous["map"] != map_id
                    or previous["kind"] != "ray"
                ):
                    raise ValueError("missing recorded pre-probe cursor")
                for machine in machines:
                    initialize(machine)
                    for offset, name in ((8, "last"), (12, "current")):
                        node = previous[name]
                        write(
                            machine,
                            TERRAIN + offset,
                            "<I",
                            reverse[tuple(node) if node is not None else None],
                        )
                    write(machine, TERRAIN + 16, "<H", previous["material"])
                    write(machine, TERRAIN + 24, "<H", previous["index"])
            actual = run(machines, row)
            cursor = dict(
                current=ids[read(machines[0], TERRAIN + 12, "<I")[0]],
                last=ids[read(machines[0], TERRAIN + 8, "<I")[0]],
                material=read(machines[0], TERRAIN + 16, "<H")[0],
                index=read(machines[0], TERRAIN + 24, "<H")[0],
                probe=actual["probe"],
            )
            if cursor != {key: row[key] for key in cursor}:
                raise ValueError(
                    f"saved JP probe {count} differs: {cursor}; input: {row}"
                )
            count += 1
    return count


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
    source = compile_fixture(ROOT / "src/game.exe/terrain_probe.c", SOURCE, GP_EXTERNS)
    machines = [
        ProbeMachine(original, PROBE),
        ProbeMachine(rebuilt, PROBE),
        ProbeMachine(rebuilt, SOURCE),
    ]
    put(machines[2], SOURCE, source)
    print(
        f"Terrain probe: {check_edges(machines)} owned boundary cases and {check_flat_maps(machines)} flat-map cases pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP terrain oracle: {replay_private(machines, args.private, args.volume)} sequential probes pass retail/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
