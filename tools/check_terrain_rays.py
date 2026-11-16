#!/usr/bin/env python3
"""Check matching terrain queries, ray stepping and node traversal together.

The independent machine executes C height, probe, ray and traversal bodies.
Supplied-height cases isolate termination, material transitions and the zero-mask branch,
which ordinary successful surface queries do not expose. Private replay uses
the existing terrain records and the bounded VectorNormal GTE fixture.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, TERRAIN
from check_actor_setup import read, write
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_terrain_height import (
    GP_EXTERNS as HEIGHT_GP_EXTERNS,
    SOURCE as HEIGHT_SOURCE,
    HIT,
    NORMAL,
    POSITION,
    RAY,
    STEP,
    TRAVERSAL,
    HeightMachine,
    cell,
    node,
    replay,
)
from check_terrain_probe import (
    GP_EXTERNS as PROBE_GP_EXTERNS,
    MISSING,
    PROBE,
    SAVED,
    STACK,
)
from disc import File, volume_files

SOURCE_ENTRIES = {TRAVERSAL: 0x801A0000, PROBE: 0x801C0000, RAY: 0x801D0000}


class RayMachine(HeightMachine):
    def __init__(self, image, source=False):
        super().__init__(image, source=source)
        self.query_responses = None
        self.normal_inputs = []
        self.normal_address = None
        if source:
            self.entry = SOURCE_ENTRIES[PROBE]
            for entry in (RAY, TRAVERSAL):
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
                )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, SOURCE_ENTRIES[address])

    def normal(self, cpu, address, size, data):
        self.normal_address = address
        if address == NORMAL:
            source = cpu.reg_read(mips.UC_MIPS_REG_A0)
            self.normal_inputs.append(read(self, source, "<4h"))
        super().normal(cpu, address, size, data)

    def height(self, cpu, address, size, data):
        if self.query_responses is None:
            return super().height(cpu, address, size, data)
        self.events.append(
            tuple(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4))
        )
        index = len(self.events) - 1
        if index >= len(self.query_responses):
            raise ValueError("unexpected extra scripted height query")
        response = self.query_responses[index]
        write(
            self,
            MAP + 0x100,
            "<6h2H",
            *node(
                bounds=response.get("bounds", (-100, -100, 100, 100)),
                material=response.get("material", 0),
                division=response.get("division", 65535),
            ),
        )
        write(
            self,
            TERRAIN + 8,
            "<2I",
            MAP + 0x100,
            MAP + 0x100 if response.get("current", True) else 0,
        )
        write(self, TERRAIN + 16, "<H", response.get("material", 0))
        write(self, TERRAIN + 24, "<I", index)
        cpu.reg_write(mips.UC_MIPS_REG_V0, response.get("height", 0) & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def run(machines, row, entry):
    cell(machines, row.get("nodes", [node()]))
    results = []
    for machine in machines:
        machine.query_responses = row.get("responses")
        machine.events.clear()
        machine.normal_inputs.clear()
        machine.normal_address = None
        put(machine, HIT - 16, b"\x53" * 32)
        write(machine, POSITION, "<4i", *row.get("position", [0, -1, 0]), 0x12345678)
        write(machine, STEP, "<4h", *row["step"], -1234)
        saved = [0x34560000 + i * 23 for i in range(len(SAVED))]
        for register, value in zip(SAVED, saved):
            machine.cpu.reg_write(register, value)
        inputs = get(machine, POSITION, 24)
        try:
            result = machine.call(
                entry, POSITION, STEP, row["count"], instruction_limit=500000
            )
        except unicorn.UcError as error:
            if (
                error.errno != unicorn.UC_ERR_EXCEPTION
                or not row.get("overflow")
                or machine.normal_address != row["overflow"]
            ):
                raise ValueError(
                    f"unexpected ray exception: {entry:#x}; {row}"
                ) from error
            result = ("overflow", machine.normal_address)
            if get(machine, HIT - 16, 32) != b"\x53" * 32 or machine.events:
                raise ValueError("normalization overflow changed ray output or terrain")
        else:
            if row.get("overflow"):
                raise ValueError("normalization no longer traps on signed overflow")
        if not row.get("overflow") and (
            machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != STACK
            or [machine.cpu.reg_read(register) for register in SAVED] != saved
        ):
            raise ValueError("ray failed to restore its stack/registers")
        if inputs != get(machine, POSITION, 24):
            raise ValueError("ray changed its input position/direction")
        target = HIT if entry == RAY else HIT - 16
        results.append(
            dict(
                result=result,
                hit=read(machine, target, "<4i"),
                buffers=get(machine, HIT - 16, 32),
                context=get(machine, TERRAIN, 28),
                nodes=get(machine, MAP, 0x400),
                queries=machine.events[:],
                normals=machine.normal_inputs[:],
                roots=machine.sqrt_inputs[:],
            )
        )
    if any(result != results[0] for result in results[1:]):
        differences = {
            key: [result[key] for result in results]
            for key in results[0]
            if any(result[key] != results[0][key] for result in results[1:])
        }
        raise ValueError(f"ray {entry:#x} differs: {differences}; input: {row}")
    actual = results[0]
    if "expected_position" in row and actual["hit"] != (
        *row["expected_position"],
        0x12345678,
    ):
        raise ValueError(f"wrong ray position: {actual['hit']}; input: {row}")
    if "expected_return" in row and actual["result"] != (
        signed(HIT if entry == RAY else HIT - 16) if row["expected_return"] else 0
    ):
        raise ValueError(f"wrong ray return: {actual['result']}; input: {row}")
    if "expected_queries" in row and len(actual["queries"]) != row["expected_queries"]:
        raise ValueError(f"wrong ray query count: {actual['queries']}; input: {row}")
    if "expected_current" in row and read(machines[0], TERRAIN + 12, "<I")[0] != (
        MAP + 0x100 if row["expected_current"] else 0
    ):
        raise ValueError(f"wrong traversal cache reset: {row}")
    return actual


def check_edges(machines):
    cases = []
    for step, count, material in itertools.product(
        (
            (0, 0, 0),
            (0, 100, 0),
            (127, 0, 127),
            (128, 0, 128),
            (-127, -1, 0),
            (-128, 1, 0),
            (1, 0, 0),
            (300, -300, 100),
            (-32768, 32767, -32768),
            (-32768, -32768, 0),
        ),
        (-32768, -1, 0, 1, 2, 62, 65536, 65537),
        (0, 0x100, 0x200, 0x300),
    ):
        cases.append(dict(step=step, count=count, nodes=[node(material=material)]))
    for position, step in itertools.product(
        ((999, 0, 999), (1000, 0, 0), (-1001, -1, 0), (0x7FFFFFFF, -1, -0x80000000)),
        ((127, 0, 0), (128, 0, 0), (-128, 0, -128)),
    ):
        cases.append(dict(position=position, step=step, count=2))
    for row in cases:
        squares = [value * value for value in row["step"]]
        if short(row["count"]) <= 0 and sum(squares) > 0x7FFFFFFF:
            row["overflow"] = (
                0x8006FE70 if sum(squares[:2]) > 0x7FFFFFFF else 0x8006FE74
            )
    for entry, row in itertools.product((RAY, TRAVERSAL), cases):
        run(machines, row, entry)
    checked = len(cases) * 2

    for entry in (RAY, TRAVERSAL):
        # Initial failure returns the supplied start; zero normalized length
        # returns before copying either shared result.
        run(
            machines,
            dict(
                step=(100, 0, 0),
                count=1,
                responses=[dict(height=MISSING, current=False)],
                expected_position=(0, -1, 0),
                expected_return=True,
                expected_queries=1,
            ),
            entry,
        )
        zero = run(
            machines,
            dict(step=(0, 0, 0), count=0, expected_return=False, expected_queries=0),
            entry,
        )
        if zero["buffers"] != b"\x53" * 32:
            raise ValueError("zero normalized ray changed a shared result")
        for current in (False, True):
            backtrack = entry == RAY or current
            run(
                machines,
                dict(
                    step=(100, 10, -100),
                    count=1,
                    responses=[{}, dict(height=MISSING, current=current)],
                    expected_position=(-100, -11, 100) if backtrack else (0, -1, 0),
                    expected_return=True,
                    expected_queries=2,
                ),
                entry,
            )
        run(
            machines,
            dict(
                step=(100, 0, 0),
                count=1,
                responses=[{}] * 3,
                expected_position=(200 if entry == RAY else 100, -1, 0),
                expected_return=False,
                expected_queries=3 if entry == RAY else 2,
            ),
            entry,
        )
        checked += 5
        for initial, final in itertools.product(
            (0, 0x200, 0x300, 0x400, 0x700), repeat=2
        ):
            run(
                machines,
                dict(
                    step=(128, 0, 0),
                    count=1,
                    responses=[dict(material=initial)] + [dict(material=final)] * 2,
                ),
                entry,
            )
            checked += 1
        for dx, dz in itertools.product((-128, -127, 0, 127, 128), repeat=2):
            actual = run(
                machines, dict(step=(dx, 0, dz), count=1, responses=[{}] * 3), entry
            )
            if entry == TRAVERSAL and dx == dz == 0:
                if actual["buffers"] != b"\x53" * 32 or actual["queries"]:
                    raise ValueError("vertical-only traversal changed terrain state")
            else:
                mode = 2 if abs(dx) < 128 and abs(dz) < 128 else 1
                if [query[3] for query in actual["queries"]] != [1] + [mode] * (
                    len(actual["queries"]) - 1
                ):
                    raise ValueError("ray changed its cached/uncached query threshold")
            checked += 1

    # The zero-mask skip code is retained even though ordinary successful
    # surface queries require a set occupancy bit. Supply that boundary here.
    for y in (-0x80000000, -500, -499, 499, 500):
        run(
            machines,
            dict(
                position=(0, y, 0),
                step=(100, 0, 0),
                count=1,
                responses=[{}, dict(division=0)],
                expected_position=(1100, y, 0),
                expected_return=False,
                expected_queries=2,
                expected_current=y == -0x80000000 or abs(y) < 500,
            ),
            TRAVERSAL,
        )
        checked += 1
    for step, position, bounds in itertools.product(
        ((100, 10, 0), (-100, -10, 0), (0, 10, 100), (0, -10, -100), (1, 0, 1)),
        ((0, -1, 0), (1001, -1, -1001)),
        (
            (-100, -100, 100, 100),
            (-32768, -32768, 32767, 32767),
            (100, 100, -100, -100),
        ),
    ):
        run(
            machines,
            dict(
                position=position,
                step=step,
                count=1,
                responses=[
                    {},
                    dict(division=0, bounds=bounds),
                    dict(height=MISSING, current=False),
                ],
            ),
            TRAVERSAL,
        )
        checked += 1
    return checked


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
        raise ValueError("run the exact GAME.EXE build before ray checks")
    machines = [
        RayMachine(original),
        RayMachine(rebuilt),
        RayMachine(rebuilt, source=True),
    ]
    for name, address, externs in (
        ("height", HEIGHT_SOURCE, HEIGHT_GP_EXTERNS),
        ("probe", SOURCE_ENTRIES[PROBE], PROBE_GP_EXTERNS),
        ("ray", SOURCE_ENTRIES[RAY], ("TerrainCurrentNode",)),
        ("traversal", SOURCE_ENTRIES[TRAVERSAL], ("TerrainCurrentNode",)),
    ):
        source = compile_fixture(
            ROOT / f"src/game.exe/terrain_{name}.c", address, externs
        )
        put(machines[2], address, source)
    print(
        f"Terrain rays: {check_edges(machines)} map, normalization, count, material, boundary and skip cases pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        files = volume_files(File(args.volume))
        for machine in machines:
            machine.query_responses = None
        for name in ("jp-terrain-oracle.jsonl", "jp-terrain-search-oracle.jsonl"):
            print(
                f"Existing {name}: {replay(machines, args.private / name, files)} pass retail/rebuilt/independent height, probe, ray and traversal C",
                flush=True,
            )


if __name__ == "__main__":
    main()
