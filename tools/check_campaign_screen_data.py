#!/usr/bin/env python3
"""Execute complete movie, preparation and results source with relocated tables.

The existing consumers supply acquisition, display, audio and input boundaries.
The results routine still executes every framebuffer row. These authored CPU
checks establish table/source behavior, not movie decoding or ordinary play.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import subprocess

import unicorn

from build import PREFIX, compile_fixture
from check_effect_pool import patch
from check_geometry import ROOT, memory_address
from check_graphics import get, put
import check_mission_prepare as preparation
import check_mission_results as results
import check_movie_sequence as movie
from check_trial_camera import verified_images

TABLE, SIZE, DATA_OFFSET = 0x80085BA0, 140, 0x9000
OFFSETS = {"GameMovieFrameCounts": 0, "MissionRankRewards": 52, "MissionTitles": 68}


def source_image(source, address, gp, payload):
    wrapper = ROOT / ".build/fixtures" / (Path(source).stem + "_screen_tables.c")
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '#include "../../src/game.exe/campaign_screen_data.c"\n'
        f'#include "../../{source}"\n'
    )
    code = compile_fixture(wrapper, address, gp, data_address=address + DATA_OFFSET)
    if code[DATA_OFFSET:] != payload:
        raise ValueError("complete independently linked campaign screen data differs")
    linked = {
        name: int(at, 16) & 0xFFFFFFFF
        for at, _, name in (
            line.split()
            for line in subprocess.check_output(
                [PREFIX + "nm", "--defined-only", wrapper.with_suffix(".elf")],
                text=True,
            ).splitlines()
        )
    }
    if any(
        linked[name] != address + DATA_OFFSET + offset
        for name, offset in OFFSETS.items()
    ):
        raise ValueError("campaign screen table boundaries did not relocate")
    return code


class TableAccess:
    """Move fixture inputs, never CPU accesses, to the linked C table address.

    Existing cases express mutations and expected state at retail addresses.
    Before execution their table inputs/guards move to the source allocation,
    and callback writes are translated. Original storage is poisoned and CPU
    reads rejected. After checking both allocations, copy results back only for
    the existing host-side state comparison. No CPU mapping or instruction is
    changed to make the source's references reach the new tables.
    """

    def __init__(self, *args, table=TABLE, witness, lane, neighbors=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.table, self.witness, self.lane = table, witness, lane
        self.table_calls, self.table_active = 0, False
        self.table_reads, self.seen = [], set()
        self.margin = 8 if neighbors else 0
        for base in {TABLE, table}:
            for alias in (base, memory_address(base)):
                self.cpu.hook_add(
                    unicorn.UC_HOOK_MEM_READ,
                    self.read_table,
                    begin=alias - self.margin,
                    end=alias + SIZE + self.margin - 1,
                )

    def read_table(self, cpu, access, address, size, value, data):
        if not self.table_active:
            return
        at = memory_address(address) | 0x80000000
        if (
            self.table != TABLE
            and TABLE - self.margin <= at < TABLE + SIZE + self.margin
        ):
            raise ValueError(f"source read the original campaign screen table: {at:#x}")
        offset = at - self.table
        self.table_reads.append((offset, size, get(self, at, size)))
        self.seen.update(range(offset, offset + size))

    def call(self, *args, **kwargs):
        before = get(self, TABLE - 8, SIZE + 16)
        maps = {name: getattr(self, name, {}) for name in ("changes", "draw_changes")}
        poison = b"\xd3" * (SIZE + self.margin * 2)
        if self.table != TABLE:
            put(self, self.table - 8, before)
            put(self, TABLE - self.margin, poison)
            for name, changes in maps.items():
                setattr(
                    self,
                    name,
                    {
                        key: [
                            (
                                at + self.table - TABLE
                                if TABLE - 8 <= at < TABLE + SIZE + 8
                                else at,
                                data,
                            )
                            for at, data in writes
                        ]
                        for key, writes in changes.items()
                    },
                )
        self.table_reads, self.table_active = [], True
        try:
            result = super().call(*args, **kwargs)
        finally:
            self.table_active = False
            for name, changes in maps.items():
                setattr(self, name, changes)
        expected, indices = bytearray(before), Counter()
        for event in self.events:
            name, index = event[0], indices[event[0]]
            writes = list(maps["changes"].get((name, index), ()))
            if name == "draw_sprite":
                writes += maps["draw_changes"].get(index, ())
            for at, data in writes:
                if TABLE - 8 <= at < TABLE + SIZE + 8:
                    offset = at - TABLE + 8
                    expected[offset : offset + len(data)] = data
            indices[name] += 1
        if get(self, self.table - 8, SIZE + 16) != expected:
            raise ValueError(
                "campaign screen table/guard changed outside supplied mutations"
            )
        if self.table != TABLE:
            if get(self, TABLE - self.margin, len(poison)) != poison:
                raise ValueError("source wrote original campaign screen storage")
            put(self, TABLE - 8, bytes(expected))
        trace = tuple(self.table_reads)
        if self.lane == 0:
            self.witness.append(trace)
        elif trace != self.witness[self.table_calls]:
            raise ValueError("campaign screen table read order/value differs")
        self.table_calls += 1
        return result


class PrepareTables(TableAccess, preparation.PrepareMachine):
    pass


class MovieTables(TableAccess, movie.MovieMachine):
    pass


class ResultsTables(TableAccess, results.ResultsMachine):
    pass


def prepare_checks(original, rebuilt, payload, private):
    code = source_image(
        "nonmatching/game.exe/mission_prepare.c",
        preparation.CODE,
        preparation.GP,
        payload,
    )
    witness = []
    machines = [
        PrepareTables(original, witness=witness, lane=0),
        PrepareTables(rebuilt, witness=witness, lane=1),
        PrepareTables(
            original,
            code,
            table=preparation.CODE + DATA_OFFSET,
            witness=witness,
            lane=2,
        ),
    ]
    count = preparation.owned_checks(machines, original)
    count += preparation.replay(machines, original, private)
    print(
        f"Campaign screen data: {count} preparation regression/entry cases pass",
        flush=True,
    )
    count = 0
    for hero in range(3):
        for map_id in (*range(256), -1, 32767):
            state = preparation.synthetic(original, hero=hero, map_id=map_id)
            patch(state, preparation.TITLES, payload[68:])
            preparation.case(machines, state, 1)
            count += 1
    for hero in range(3):
        state = preparation.synthetic(original, hero=hero)
        patch(state, preparation.TITLES, payload[68:])
        preparation.case(
            machines,
            state,
            1,
            {("results", 0): [(preparation.TITLES + hero * 24, bytes((3, 254)))]},
        )
        count += 1
    if not set(range(68, SIZE, 2)) <= machines[-1].seen:
        raise ValueError("not all 36 title-map entries executed")
    print(f"Campaign screen data: {count} retail title-map selections pass", flush=True)


def movie_checks(original, rebuilt, payload):
    units = json.loads((ROOT / "config/units.json").read_text())["game.exe"]
    gp = next(
        u.get("gp_externs", ())
        for u in units
        if u.get("source") == "src/game.exe/movie_sequence.c"
    )
    code = source_image("src/game.exe/movie_sequence.c", movie.CODE, gp, payload)
    storage_path = "src/game.exe/map_model_storage.c"
    storage_gp = next(
        unit.get("gp_externs", ())
        for unit in units
        if unit.get("source") == storage_path
    )
    storage = compile_fixture(ROOT / storage_path, movie.STORAGE_C, storage_gp)
    witness = []
    machines = [
        MovieTables(original, witness=witness, lane=0, neighbors=True),
        MovieTables(rebuilt, witness=witness, lane=1, neighbors=True),
        MovieTables(
            original,
            code,
            storage,
            table=movie.CODE + DATA_OFFSET,
            witness=witness,
            lane=2,
            neighbors=True,
        ),
    ]
    for resource, count in enumerate(struct.unpack("<13i", payload[:52])):
        movie.check_case(
            machines,
            resource=resource,
            frame_counts=payload[:52],
            frames=(count - 4, count - 3),
        )
    count = 13
    for resource in (-1, 0, 12, 13):
        for length in (0, 1, 2, 3, 4, -1, -2147483648, 2147483647):
            movie.check_case(
                machines, resource=resource, count=length, frames=(0x7FFFFFFF,)
            )
            count += 1
    for changes in (
        {("pad", 0): ((movie.COUNTS + 4, struct.pack("<i", 3)),)},
        {
            ("decode", 0): (
                (movie.RESOURCE, struct.pack("<h", 2)),
                (movie.COUNTS + 8, struct.pack("<i", 1000)),
            )
        },
    ):
        movie.check_case(machines, changes=changes, frames=(97, 997))
        count += 1
    if not set(range(52)) <= machines[-1].seen:
        raise ValueError("not all 13 movie counts executed")
    print(
        f"Campaign screen data: {count} movie lengths/unchecked edges/live changes pass",
        flush=True,
    )


def results_checks(original, rebuilt, payload, private):
    code = source_image(
        "nonmatching/game.exe/mission_results.c", results.FULL_CODE, results.GP, payload
    )
    number = compile_fixture(
        ROOT / "src/game.exe/result_number.c",
        results.NUMBER_CODE,
        ["ResultNumberSprite"],
    )
    witness = []
    machines = [
        ResultsTables(original, witness=witness, lane=0),
        ResultsTables(rebuilt, witness=witness, lane=1),
        ResultsTables(
            original,
            code,
            number,
            table=results.FULL_CODE + DATA_OFFSET,
            witness=witness,
            lane=2,
        ),
    ]
    rows = [
        json.loads(line)
        for line in (private / "jp-results-oracle.jsonl").read_text().splitlines()
    ]
    selected = {}
    for row in rows:
        selected.setdefault(row["expected"]["rank"], row)
    frame = [
        struct.pack("<320H", *((y * 320 * 43 + x * 43) & 65535 for x in range(320)))
        for y in range(240)
    ]
    if len(rows) != 600:
        raise ValueError("incomplete saved results input/expected records")
    for index, row in enumerate(rows):
        for machine in machines:
            put(machine, TABLE, payload)
        results.check_full_case(machines, row, 0, index & 1, 0x2000, frame)
    reversed_rewards = b"".join(
        payload[index : index + 2] for index in reversed(range(52, 66, 2))
    )
    count = len(rows)
    for row in selected.values():
        for page in (0, 1):
            for machine in machines:
                put(machine, TABLE, payload)
            results.check_full_case(
                machines,
                row,
                0,
                page,
                0x2000,
                frame,
                draw_changes={0: [(results.REWARDS, reversed_rewards)]},
            )
            count += 1
    if not set(range(52, 66)) <= machines[-1].seen:
        raise ValueError("not all seven reward rows executed")
    print(
        f"Campaign screen data: {count} complete results/reward cases / "
        f"{count * 240} framebuffer rows pass",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("game.exe", specs)
    offset = TABLE - 0x80011800
    payload = original[offset : offset + SIZE]
    prepare_checks(original, rebuilt, payload, args.private)
    movie_checks(original, rebuilt, payload)
    results_checks(original, rebuilt, payload, args.private)


if __name__ == "__main__":
    main()
