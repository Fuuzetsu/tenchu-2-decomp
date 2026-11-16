#!/usr/bin/env python3
"""Check the complete nonmatching mission actor loader and existing JP layouts.

Uses the placement/ABI/owned-memory fixtures and existing volume reader. File
transport and actor bodies are bounded in policy/disc cases. An integration pass
executes actual actor, patrol and allocator bodies with synthetic resources.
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

from build import compile_fixture
from check_actor_placement import (
    ACTOR,
    CLEAR,
    CODE,
    COUNT,
    PATROL,
    PLACE,
    PLACEMENTS,
    PLAYER,
    ROUTES,
    PlacementMachine,
    change,
    expect_write,
    setup as placement_setup,
    setup_resources,
    snapshot,
    store,
)
from check_actor_setup import CAST, read, write
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_memory import ALLOCATE, RELEASE
from check_water_effects import peek
from disc import File, name_hash, volume_files

LOAD, FILE, DATA, SIZE = 0x8002F6F4, 0x80014F24, 0x80116000, 3616
DIFFICULTY, DEPTH, SIGHT, NOTICE = 0x8008E82E, 0x8008EA98, 0x800C4B78, 0x800C3D58
CURRENT, SAVE, TABLE = 0x8008E9BC, 0x80010000, 0x80084B2C
LOADER_CODE = CODE + 0x30000
GP = (
    "GameDifficulty",
    "ActorRadarValue",
    "ActorAlertTimer",
    "ActorFacingAngle",
    "ActorThinkingFlags",
    "ActorNearestDistance",
    "ActorVisibility",
    "ActorPlayerInput",
)


class LoaderMachine(PlacementMachine):
    def __init__(self, image, code=None):
        super().__init__(image, code)
        self.retail_cast = get(self, CAST, 24 * 96)
        self.loader_events = []
        self.file_pointer = DATA
        self.spawn_actors = self.release_file = False
        for entry in (LOAD, FILE, RELEASE):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address not in (LOAD, FILE, RELEASE, CLEAR, PLACE):
            return super().boundary(cpu, address, size, data)
        if address == LOAD:
            if address in self.code:
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.code[address][0])
            return
        argument = cpu.reg_read(mips.UC_MIPS_REG_A0)
        name = {FILE: "file", RELEASE: "free", CLEAR: "clear", PLACE: "place"}[address]
        observed = (
            get(self, argument, 128).split(b"\0", 1)[0]
            if address == FILE
            else (
                signed(argument),
                short(cpu.reg_read(mips.UC_MIPS_REG_A1)),
                get(self, PLACEMENTS + signed(argument) * 24, 24),
            )
            if address == PLACE
            else argument
            if address == RELEASE
            else None
        )
        self.loader_events.append((name, observed, get(self, DIFFICULTY, 2)))
        index = self.calls[name]
        self.calls[name] += 1
        for at, value in self.changes.get((name, index), ()):
            put(self, at, value)
        if address == CLEAR or (address == PLACE and self.spawn_actors):
            return super().boundary(cpu, address, size, data)
        if address == RELEASE and self.release_file:
            return
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.file_pointer if address == FILE else 0)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def layout():
    result = bytearray(
        struct.pack("<4i", 2147483647, -2147483648, -1234567, 0x1234ABCD)
    )
    for i in range(40):
        result += struct.pack(
            "<4h4i",
            (-1, 0x20, 0x21, 0x6A, 0x10, -2)[i % 6],
            i % 20,
            0x2523,
            short(i * 2111),
            i * 123,
            -i * 21,
            i * 997,
            -1234 - i,
        )
    for i in range(20):
        result += struct.pack("<2h", -20 - i, i % 9)
        for j in range(8):
            result += struct.pack(
                "<4i", i * 211 + j, signed(0x8000FFFF + j), -i * 111 - j, -1 - j * 65536
            )
    return bytes(result)


def setup(
    machines,
    data=None,
    *,
    sequence=94,
    character=1,
    map_id=3,
    difficulty=2,
    depth=1750,
    cast=(0x20, 0x6A),
    changes=None,
    retail_cast=False,
):
    data = layout() if data is None else data
    placement_setup(machines, changes=changes)
    extra = (
        (DATA - 8, len(data) + 16),
        (CAST - 96, 26 * 96),
        (SAVE, 32),
        (0x8008E818, 48),
        (DEPTH - 8, 20),
        (ACTOR + 0x800 - 8, 376),
    )
    owned(machines, extra)
    for machine in machines:
        machine.regions = (*machine.regions, *extra)
        machine.file_pointer = DATA
        machine.spawn_actors = machine.release_file = False
        machine.loader_events = []
        put(machine, DATA, data)
        put(machine, CAST - 96, b"\xff" * (26 * 96))
        if retail_cast:
            put(machine, CAST, machine.retail_cast)
        else:
            write(
                machine,
                CAST + short(map_id) * 96 + short(character) * 32,
                "<" + "h" * (len(cast) + 1),
                *cast,
                -1,
            )
        write(machine, CURRENT, "<4h", short(sequence), 2, -7, 19)
        write(machine, SAVE + 9, "<B", difficulty)
        write(machine, DEPTH, "<i", depth)
    return data


def wanted(machine, data, character, map_id):
    expected = {base: bytearray(value) for base, value in snapshot(machine).items()}
    store(expected, PLACEMENTS, data[16:976])
    store(expected, ROUTES, data[976:SIZE])
    for index in range(40):
        route = struct.unpack("<h", peek(expected, PLACEMENTS + index * 24 + 2, 2))[0]
        if route:
            expect_write(expected, ROUTES + route * 132, "<h", index)
    accepted = []
    for index in range(40):
        kind = struct.unpack("<h", peek(expected, PLACEMENTS + index * 24, 2))[0]
        if kind == -1:
            continue
        cursor = CAST + short(map_id) * 96 + short(character) * 32
        while (value := read(machine, cursor, "<h")[0]) != -1 and value != kind:
            cursor += 2
            if cursor > CAST + 25 * 96:
                raise ValueError("fixture cast has no sentinel")
        if value == kind:
            accepted.append(index)
        else:
            expect_write(expected, PLACEMENTS + index * 24, "<h", -1)
    expect_write(expected, DIFFICULTY, "<h", 3 - read(machine, SAVE + 9, "<B")[0])
    expect_write(expected, PLAYER, "<I", ACTOR)
    expect_write(expected, ACTOR + 0x94, "<h", 0)
    distance = signed(read(machine, DEPTH, "<i")[0] * 16)
    first = (signed(distance - 4000), distance >> 1, signed(distance + 2000))
    second = []
    for value in first:
        product = signed(value * 7)
        second.append(abs(product) // 10 * (-1 if product < 0 else 1))
    expect_write(expected, SIGHT, "<6i", *first, *second)
    expect_write(expected, NOTICE + 12, "<i", 0)
    for at, fmt in (
        (0x8008E824, "<i"),
        (0x8008E82C, "<h"),
        (0x8008E830, "<i"),
        (0x8008E834, "<i"),
        (0x8008E838, "<i"),
        (0x8008E83C, "<h"),
        (0x8008E83E, "<h"),
    ):
        expect_write(expected, at, fmt, 0)
    return expected, accepted


def run(machines, character=1, map_id=3, *, verify=True):
    data = get(machines[0], machines[0].file_pointer, SIZE)
    expected, accepted = (
        wanted(machines[0], data, character, map_id) if verify else (None, None)
    )
    results = []
    for machine in machines:
        machine.checked_call(LOAD, character, map_id)
        state = snapshot(machine)
        if expected is not None:
            for base, value in expected.items():
                if state[base] != value:
                    offset = next(
                        i for i, (a, b) in enumerate(zip(state[base], value)) if a != b
                    )
                    raise ValueError(
                        f"mission loader state differs at {base + offset:#x}"
                    )
            placed = [
                value[0] for name, value, _ in machine.loader_events if name == "place"
            ]
            if placed != accepted:
                raise ValueError("mission cast filtering/placement order differs")
            names = [name for name, _, _ in machine.loader_events]
            if names != ["file", "clear", "free", *(["place"] * len(accepted))]:
                raise ValueError("file copy/free/placement order differs")
            created = [(name, args) for name, args, _ in machine.events]
            if created != [
                ("create", (short(character), data[:16])),
                ("thinking", (ACTOR + 0x94, 1)),
            ]:
                raise ValueError("player start/assignment handoff differs")
            path = f"o:\\cdimage\\game\\layout\\seq{read(machine, CURRENT, '<h')[0]:03}.lay".encode()
            if machine.loader_events[0][1] != path:
                raise ValueError("mission layout path/sequence differs")
        results.append(
            (state, machine.events[:], machine.loader_events[:], machine.random[:])
        )
    if any(result != results[0] for result in results[1:]):
        raise ValueError(
            "mission actor loader original/rebuilt/independent draft differs"
        )


def check_policy(machines):
    count = 0
    for difficulty, sequence in itertools.product(
        (0, 1, 2, 3, 255), (-32768, -1, 0, 94, 32767)
    ):
        setup(machines, sequence=sequence, difficulty=difficulty)
        run(machines)
        count += 1
    for depth, character, map_id in itertools.product(
        (
            -2147483648,
            -268435457,
            -0x8000000,
            -0x4000000,
            -1750,
            -1,
            0,
            249,
            250,
            1750,
            0x4000000,
            0x8000000,
            0xFFFFFFF,
            0x10000000,
            0x7FFFFFFF,
        ),
        (-1, 0, 1, 2),
        (0, 3),
    ):
        setup(machines, depth=depth, character=character, map_id=map_id)
        run(machines, character, map_id)
        count += 1
    setup(machines, cast=tuple([0x123] * 16 + [0x20, -2]))
    run(machines)
    count += 1
    for route in (-2, -1, 20):
        data = bytearray(layout())
        struct.pack_into("<h", data, 18 + 39 * 24, route)
        setup(machines, bytes(data), cast=(0x20, 0x6A, 39))
        run(machines)
        count += 1
    return count


def check_callbacks(machines):
    cases = [
        {
            ("clear", 0): [
                change(DATA, "<4i", 1, 2, 3, 4),
                change(DATA + 16 + 24, "<h", 0x6A),
            ]
        },
        {("free", 0): [(DATA, b"\xa5" * SIZE)]},
        {("create", 0): [change(DEPTH, "<i", -1234567)]},
        {("thinking", 0): [change(PLAYER, "<I", ACTOR + 0x800)]},
        {
            ("place", 0): [
                change(PLACEMENTS + 39 * 24, "<2h", 0x20, 1),
                change(CAST + 3 * 96 + 32, "<2h", 0x20, -1),
                change(DEPTH, "<i", 251),
            ]
        },
    ]
    for index, changes in enumerate(cases):
        data = setup(machines, changes=changes)
        run(machines, verify=False)
        if machines[0].events[0][1] != (1, data[:16]):
            raise ValueError("mission start was not cached before clear/free")
        if index == 3 and read(machines[0], ACTOR + 0x800 + 0x94, "<h") != (0,):
            raise ValueError(
                "player pointer was not reloaded after thinking assignment"
            )
        if index == 4:
            if read(machines[0], ROUTES + 132, "<h") != (21,) or read(
                machines[0], SIGHT, "<3i"
            ) != (16, 2008, 6016):
                raise ValueError("mission loader relinked routes or cached model depth")
    return len(cases)


def check_layouts(machines, volume):
    files = volume_files(File(volume))
    directory = name_hash(r"o:\cdimage\game\layout")
    count = placements = 0
    for sequence in range(300):
        source = files.get((directory, name_hash(f"seq{sequence:03}.lay")))
        if source is None:
            continue
        data = source.read(0, source.size)
        kind, map_id = read(machines[0], TABLE + sequence * 16, "<2H")
        if kind & 0xF0 != 0x30 or map_id >= 24:
            raise ValueError("disc layout has no established mission descriptor")
        for character in range(3):
            setup(
                machines,
                data,
                sequence=sequence,
                character=character,
                map_id=map_id,
                retail_cast=True,
            )
            run(machines, character, map_id)
            count += 1
            placements += machines[0].calls["place"]
    if count == 0:
        raise ValueError("no Japanese mission layouts found")
    return count, placements


def check_integration(machines):
    kinds = (0, 0x20, 0x6A, 0x10, 0x30)
    data = bytearray(layout())
    for index in range(40):
        struct.pack_into("<h", data, 16 + index * 24, -1)
    for index, kind, route in ((0, 0x20, 1), (1, 0x30, 1), (2, 0x6A, 2), (39, 0x10, 1)):
        struct.pack_into("<2h", data, 16 + index * 24, kind, route)
    for ready_motion in (False, True):
        setup(machines, bytes(data), character=0, map_id=2, difficulty=0)
        setup_resources(machines, kinds, ready_motion=ready_motion)
        for machine in machines:
            write(machine, CAST + 2 * 96, "<4h", 0x20, 0x6A, 0x10, -1)
            machine.file_pointer = machine.checked_call(ALLOCATE, SIZE) & 0xFFFFFFFF
            put(machine, machine.file_pointer, bytes(data))
            machine.spawn_actors = machine.release_file = True
            machine.events, machine.loader_events, machine.calls = [], [], Counter()
            machine.random.clear()
        run(machines, 0, 2, verify=False)
        for machine in machines:
            if read(machine, COUNT, "<h") != (4,):
                raise ValueError(
                    "complete mission loader created the wrong actor population"
                )
            for index, slot in enumerate((0, 2, 39), 1):
                if read(machine, PLACEMENTS + slot * 24 + 20, "<i") != (index,):
                    raise ValueError(
                        "complete mission loader lost placement/actor registration"
                    )
            player = read(machine, PLAYER, "<I")[0]
            if read(machine, player + 0x94, "<h") != (0,):
                raise ValueError(
                    "complete mission loader did not initialize player thinking ID"
                )
            if read(machine, PLACEMENTS + 24, "<h") != (-1,):
                raise ValueError("complete mission loader created a filtered actor")
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before mission actor checks")
    code = {}
    for index, (entry, source) in enumerate(
        (
            (CLEAR, "actor_placement_clear"),
            (PATROL, "actor_patrol_create"),
            (PLACE, "actor_placement"),
        )
    ):
        address = CODE + index * 0x10000
        code[entry] = (
            address,
            compile_fixture(ROOT / f"src/game.exe/{source}.c", address),
        )
    code[LOAD] = (
        LOADER_CODE,
        compile_fixture(
            ROOT / "nonmatching/game.exe/mission_actors.c", LOADER_CODE, GP
        ),
    )
    machines = [
        LoaderMachine(original),
        LoaderMachine(rebuilt),
        LoaderMachine(original, code),
    ]
    print(
        f"Mission actors: {check_policy(machines)} owned policy/cast/arithmetic cases and {check_callbacks(machines)} live-callback cases pass original/rebuilt/independent draft",
        flush=True,
    )
    print(
        f"Complete mission actor loader: {check_integration(machines)} actual file allocation/free and player/placed actor construction cases pass",
        flush=True,
    )
    if args.volume:
        count, placements = check_layouts(machines, args.volume)
        print(
            f"Japanese disc layouts: {count} layout/character cases, {placements} accepted placements pass with actor construction bounded",
            flush=True,
        )


if __name__ == "__main__":
    main()
