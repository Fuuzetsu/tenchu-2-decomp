#!/usr/bin/env python3
"""Check layout import/export with existing guarded-state and actor fixtures.

Policy cases supply actor/camera callbacks and execute formatting, memset and
allocator free. Integration cases execute actor/model/patrol lifetime bodies.
These isolated calls do not establish editor UI or ordinary mission play.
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
from check_actor_placement import (
    COUNT,
    CREATE,
    MOTION,
    PLACE,
    PLACEMENTS,
    PLAYER,
    ROUTES,
    WEAPON,
    change,
    setup_resources,
)
from check_actor_placement_lifecycle import (
    COLLISION,
    MEMSET,
    REMOVE_ALL,
    LifecycleMachine,
    clear_events,
    run as lifecycle_run,
    setup as lifecycle_setup,
)
from check_actor_setup import ACTORS, CAST, POSITION, read, write
from check_actor_thinking import ThinkingMachine
from check_backgrounds import ExpectedBackground, value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, signed
from check_graphics import get, put
from check_map_models import owned
from check_memory import ALLOCATE, BASE, RELEASE, chain
from check_mission_actors import SIZE, TABLE, layout
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

IMPORT, EXPORT, CAMERA = 0x8003999C, 0x80039C78, 0x80061A1C
FORMAT, FATAL, ERROR, MESSAGE = 0x80080710, 0x80014ACC, 0x800C3C58, 0x8001290C
CHARACTER, MAP = 0x8008E9BE, 0x8008E9C2
ACTOR, SECOND, OUTPUT, INPUT = 0x80110000, 0x80110400, 0x80120000, BASE + 8
BOUNDARIES = {
    REMOVE_ALL: ("remove_all", 0),
    RELEASE: ("free", 1),
    MEMSET: ("memset", 3),
    WEAPON: ("weapon", 2),
    MOTION: ("motion", 2),
    CAMERA: ("camera", 1),
    PLACE: ("place", 2),
    COLLISION: ("collision", 2),
    FORMAT: ("format", 4),
    FATAL: ("fatal", 1),
}


class ScanStop(Exception):
    pass


def digest(state):
    return hashlib.sha256(b"".join(bytes(data) for data in state.values())).digest()


class LayoutMachine(ThinkingMachine):
    def __init__(self, image, code):
        super().__init__(image)
        self.code = code
        for at, binary in code.values():
            put(self, at, binary)
        for entry in (IMPORT, EXPORT, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.scan)

    def boundary(self, cpu, address, size, data):
        if address in self.code:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.code[address][0])
        if address not in BOUNDARIES:
            return
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        state = {at: get(self, at, length) for at, length in self.regions}
        self.events.append((name, args, digest(state)))
        index = self.counts.get(name, 0)
        self.counts[name] = index + 1
        for at, changed in self.changes.get((name, index), ()):
            put(self, at, changed)
        if address in (RELEASE, MEMSET, FORMAT):
            return
        result = self.placed_actor if address == PLACE else 0xDEADBEEF
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def scan(self, cpu, access, address, size, data_value, data):
        base = self.code.get(IMPORT, (IMPORT,))[0]
        if cpu.reg_read(mips.UC_MIPS_REG_PC) != base + 0x280:
            return
        self.scans.append((address | 0x80000000, size))
        if self.scan_limit is not None and len(self.scans) == self.scan_limit:
            raise ScanStop


def state_for(data=None, *, character=0, map_id=2, kinds=(0x20, 0x6A)):
    state = owned(
        (),
        (
            (ERROR - 8, ROUTES + 2640 + 1500 - (ERROR - 8)),
            (ACTORS - 8, 40 * 4 + 16),
            (CHARACTER - 8, 32),
            (CAST - 512, 4096),
            (ACTOR - 8, 0x2100),
            (OUTPUT - 8, SIZE + 512),
            (BASE - 8, 0x2000),
        ),
    )
    patch(state, CAST - 512, b"\xff" * 4096)
    patch(
        state,
        CAST + map_id * 96 + character * 32,
        struct.pack("<" + "h" * (len(kinds) + 1), *kinds, -1),
    )
    half(state, CHARACTER, character)
    half(state, MAP, map_id)
    word(state, PLAYER, ACTOR)
    word(state, ACTORS, SECOND)
    for actor in (ACTOR, SECOND):
        word(state, actor + 44, actor + 0x200)
        word(state, actor + 48, actor + 0x240)
        patch(state, actor + 8, struct.pack("<2h", -17, 1234))
    data = layout() if data is None else data
    patch(state, INPUT, data)
    next_block = INPUT + len(data)
    patch(state, BASE, struct.pack("<2I", next_block, 0x80000000 | (len(data) // 4)))
    patch(state, next_block, struct.pack("<2I", 0, 128))
    return state


class ExpectedLayout(ExpectedBackground):
    def __init__(self, state, changes, placed_actor, scan_limit):
        self.memory, self.changes = state, changes
        self.events, self.counts, self.scans = [], {}, []
        self.placed_actor, self.scan_limit = placed_actor, scan_limit
        self.blocks = [
            [BASE, value(state, BASE + 4) & 0x7FFFFFFF, True],
            [value(state, BASE), 128, False],
        ]

    def event(self, name, *args):
        self.events.append(
            (name, tuple(arg & 0xFFFFFFFF for arg in args), digest(self.memory))
        )
        index = self.counts.get(name, 0)
        self.counts[name] = index + 1
        for at, changed in self.changes.get((name, index), ()):
            patch(self.memory, at, changed)

    def copy(self, destination, source, size):
        # Retail's inline memcpy loads each complete 16-byte block before stores.
        for offset in range(0, size, 16):
            patch(
                self.memory,
                destination + offset,
                peek(self.memory, source + offset, 16),
            )

    def export_layout(self, pointer, size):
        if signed(size) < SIZE:
            self.event("format", ERROR, MESSAGE, SIZE, size)
            message = (
                f"Layout Data Size Over ({SIZE})/({signed(size)})".encode() + b"\0"
            )
            patch(self.memory, ERROR, message)
            self.event("fatal", ERROR)
            return
        self.copy(pointer, value(self.memory, ACTORS) + 60, 16)
        self.copy(pointer + 16, PLACEMENTS, 960)
        self.copy(pointer + 976, ROUTES, 2640)

    def import_layout(self, pointer):
        m = self.memory
        self.event("remove_all")
        start = struct.unpack("<4I", peek(m, pointer, 16))
        self.copy(PLACEMENTS, pointer + 16, 960)
        self.copy(ROUTES, pointer + 976, 2640)
        self.release(pointer)
        actor = value(m, PLAYER)
        for axis in range(3):
            word(m, value(m, actor + 44) + axis * 4, start[axis])
        half(m, value(m, actor + 48) + 2, start[3])
        patch(m, actor + 5, b"\0")
        pad = value(m, PLAYER) + 0xF0
        health = value(m, actor + 10, "<H")
        patch(m, actor + 52, bytes(6))
        half(m, actor + 8, health)
        self.event("memset", pad, 0, 26)
        patch(m, pad, bytes(26))
        self.event("weapon", value(m, PLAYER), 1)
        self.event("motion", value(m, PLAYER) + 0x78, 0)
        self.event("camera", value(m, PLAYER))
        for i in range(40):
            placement = PLACEMENTS + i * 24
            kind = value(m, placement, "<h")
            half(m, placement, -1)
            cursor = CAST + value(m, MAP, "<h") * 96 + value(m, CHARACTER, "<h") * 32
            while True:
                self.scans.append((cursor, 2))
                if self.scan_limit is not None and len(self.scans) == self.scan_limit:
                    raise ScanStop
                candidate = value(m, cursor, "<h")
                if candidate == -1:
                    break
                if candidate == kind:
                    half(m, placement, candidate)
                    break
                cursor += 2
            if value(m, placement, "<h") != -1:
                self.event("place", i, 0)
                self.event("collision", self.placed_actor, 0)


def check_case(
    machines,
    state,
    entry,
    args,
    label,
    *,
    changes=None,
    placed_actor=SECOND,
    scan_limit=None,
):
    changes = changes or {}
    for machine in machines:
        machine.events, machine.counts, machine.scans = [], {}, []
        machine.changes, machine.placed_actor = changes, placed_actor
        machine.scan_limit = scan_limit
        machine.regions = [(at, len(data)) for at, data in state.items()]
        for at, data in state.items():
            put(machine, at, bytes(data))
    expected = ExpectedLayout(state, changes, placed_actor, scan_limit)
    try:
        if entry == IMPORT:
            expected.import_layout(*args)
        else:
            expected.export_layout(*args)
    except ScanStop:
        if scan_limit is None:
            raise
    else:
        if scan_limit is not None:
            raise ValueError(f"{label}: expected a bounded unterminated scan")
    for i, machine in enumerate(machines):
        try:
            machine.checked_call(entry, *args)
        except ScanStop:
            if scan_limit is None:
                raise
        else:
            if scan_limit is not None:
                raise ValueError(f"{label}: machine {i} unexpectedly returned")
        if machine.events != expected.events:
            mismatch = next(
                (
                    j
                    for j, pair in enumerate(zip(machine.events, expected.events))
                    if pair[0] != pair[1]
                ),
                min(len(machine.events), len(expected.events)),
            )
            raise ValueError(
                f"{label}: machine {i} boundary/state mismatch at event {mismatch}"
            )
        if machine.scans != expected.scans:
            raise ValueError(f"{label}: machine {i} cast read addresses differ")
    try:
        verify(machines, state)
    except ValueError as error:
        raise ValueError(f"{label}: {error}") from error


def check_policy(machines):
    count = 0
    destinations = [OUTPUT + offset for offset in range(4)] + [
        ACTOR + 60,
        PLACEMENTS - 32,
        PLACEMENTS - 16,
        PLACEMENTS + 4,
        ROUTES - 976,
    ]
    for size, pointer in itertools.product(
        (-2147483648, -1, 0, SIZE - 1, SIZE, SIZE + 1, 2147483647), destinations
    ):
        state = state_for()
        check_case(
            machines, state, EXPORT, (pointer, size), f"export {pointer:#x}/{size}"
        )
        count += 1
    for alignment in range(4):
        state = state_for()
        word(state, ACTORS, ACTOR + alignment)
        check_case(
            machines, state, EXPORT, (OUTPUT + 3, SIZE), f"home alignment {alignment}"
        )
        count += 1
    for hero, map_id in itertools.product(
        (-3, -1, 0, 1, 2, 3, 4), (-2, -1, 0, 2, 23, 24)
    ):
        state = state_for(character=hero, map_id=map_id)
        check_case(machines, state, IMPORT, (INPUT,), f"import cast {hero}/{map_id}")
        count += 1
    for index in range(20):
        state = state_for(kinds=tuple([0x123] * index + [0x20, -2]))
        check_case(machines, state, IMPORT, (INPUT,), f"cast match after {index}")
        count += 1
    for kind in (-32768, -2, -1, 0, 0x20, 0x6A, 0x100, 32767):
        for slots in ((), (0,), (39,), tuple(range(40))):
            data = bytearray(layout())
            for slot in range(40):
                struct.pack_into(
                    "<h", data, 16 + slot * 24, kind if slot in slots else -1
                )
            state = state_for(data, kinds=(kind,) if kind != -1 else ())
            check_case(
                machines, state, IMPORT, (INPUT,), f"kind {kind}, {len(slots)} active"
            )
            count += 1
    for pointer in (
        OUTPUT,
        OUTPUT + 4,
        PLACEMENTS - 32,
        PLACEMENTS - 16,
        PLACEMENTS,
        PLACEMENTS + 4,
    ):
        state = state_for()
        patch(state, pointer, layout())
        check_case(machines, state, IMPORT, (pointer,), f"source alias {pointer:#x}")
        count += 1
    for position, x in (
        (PLAYER, SECOND),
        (ACTOR + 44, ACTOR + 0x280),
        (ACTOR + 48, ACTOR + 0x260),
    ):
        state = state_for()
        word(state, ACTOR + 44, position)
        word(state, INPUT, x)
        check_case(
            machines, state, IMPORT, (INPUT,), f"player position alias {position:#x}"
        )
        count += 1
    mutations = (
        {
            ("remove_all", 0): [
                change(INPUT, "<4i", -11, 22, -33, -1),
                change(PLAYER, "<I", SECOND),
            ]
        },
        {("free", 0): [(INPUT, b"\xa5" * SIZE), change(PLAYER, "<I", SECOND)]},
        {("memset", 0): [change(PLAYER, "<I", SECOND)]},
        {("weapon", 0): [change(PLAYER, "<I", SECOND)]},
        {("motion", 0): [change(PLAYER, "<I", SECOND)]},
        {("camera", 0): [change(CHARACTER, "<h", 1)]},
        {
            ("place", 0): [
                change(PLACEMENTS + 39 * 24, "<h", 0x20),
                change(CAST + 2 * 96, "<2h", 0x20, -1),
            ]
        },
        {("collision", 0): [change(MAP, "<h", 0)]},
    )
    for i, changes in enumerate(mutations):
        check_case(
            machines, state_for(), IMPORT, (INPUT,), f"live change {i}", changes=changes
        )
        count += 1
    check_case(
        machines, state_for(), IMPORT, (INPUT,), "null placement result", placed_actor=0
    )
    count += 1
    for kind in (-1, 0x30):
        state = state_for()
        half(state, INPUT + 16, kind)
        patch(state, CAST + 2 * 96, struct.pack("<32h", *([0x20] * 32)))
        check_case(
            machines,
            state,
            IMPORT,
            (INPUT,),
            f"unterminated cast {kind}",
            scan_limit=24,
        )
        count += 1
    return count


def check_disc(machines, original, volume):
    module = json.loads((ROOT / "config/images.json").read_text())["game/datamng.bin"]
    binary = (ROOT / module["path"]).read_bytes()
    if hashlib.sha256(binary).hexdigest() != module["sha256"]:
        raise ValueError("wrong game data module")
    offset = CAST - int(module["load"], 0)
    cast = binary[offset : offset + 24 * 96]
    files = volume_files(File(volume))
    directory = name_hash(r"o:\cdimage\game\layout")
    count = 0
    for sequence in range(300):
        source = files.get((directory, name_hash(f"seq{sequence:03}.lay")))
        if source is None:
            continue
        kind, map_id = struct.unpack_from(
            "<2H", original, TABLE - 0x80011800 + sequence * 16
        )
        if kind & 0xF0 != 0x30 or map_id >= 24 or source.size < SIZE:
            raise ValueError("layout is outside the established mission format")
        for character in range(3):
            state = state_for(
                source.read(0, source.size), character=character, map_id=map_id
            )
            patch(state, CAST, cast)
            check_case(
                machines,
                state,
                IMPORT,
                (INPUT,),
                f"JP layout {sequence}, character {character}",
            )
            count += 1
    if not count:
        raise ValueError("no Japanese mission layouts found")
    return count


class LayoutLifecycleMachine(LifecycleMachine):
    def __init__(self, image, code):
        super().__init__(image, code)
        self.layout_calls = []
        for entry in (IMPORT, EXPORT, CAMERA):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.layout_entry, begin=entry, end=entry
            )

    def call(self, entry, *args, instruction_limit=100000):
        return super().call(
            entry,
            *args,
            instruction_limit=500000 if entry == IMPORT else instruction_limit,
        )

    def layout_entry(self, cpu, address, size, data):
        if address in self.code:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.code[address][0])
        if address == CAMERA:
            self.layout_calls.append(("camera", cpu.reg_read(mips.UC_MIPS_REG_A0)))
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0xDEADBEEF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def boundary(self, cpu, address, size, data):
        if address == CREATE:
            self.layout_calls.append(("create", cpu.reg_read(mips.UC_MIPS_REG_A0)))
        super().boundary(cpu, address, size, data)

    def cleanup(self, cpu, address, size, data):
        if address == RELEASE:
            self.layout_calls.append(("free", cpu.reg_read(mips.UC_MIPS_REG_A0)))
        super().cleanup(cpu, address, size, data)


def check_integration(original, rebuilt, code):
    machines = [
        LayoutLifecycleMachine(original, {}),
        LayoutLifecycleMachine(rebuilt, {}),
        LayoutLifecycleMachine(original, code),
    ]
    steps = 0

    def run(entry, *args):
        nonlocal steps
        clear_events(machines)
        for machine in machines:
            machine.layout_calls = []
        lifecycle_run(machines, entry, *args)
        if any(
            machine.layout_calls != machines[0].layout_calls for machine in machines[1:]
        ):
            raise ValueError("layout resource/camera order differs")
        steps += 1

    for ready in (False, True):
        lifecycle_setup(machines)
        setup_resources(machines, (0, 0x20, 0x6A, 0x10, 0x30), ready_motion=ready)
        extra = ((OUTPUT - 8, SIZE + 16), (CAST - 8, 24 * 96 + 16))
        owned(machines, extra)
        for machine in machines:
            machine.regions = (*machine.regions, *extra)
            put(machine, CAST, b"\xff" * (24 * 96))
            write(machine, CAST + 2 * 96, "<4h", 0x20, 0x6A, 0x10, -1)
            for i in range(40):
                write(machine, PLACEMENTS + i * 24, "<h", -1)
            write(machine, ROUTES + 132, "<2h", 2, 2)
        run(CREATE, 0, POSITION)
        player = read(machines[0], ACTORS, "<I")[0]
        retained = {
            base + 8 for base, words in chain(machines[0]) if words & 0x80000000
        }
        home = get(machines[0], player + 60, 16)
        for machine in machines:
            write(machine, PLAYER, "<I", player)
            position = read(machine, player + 44, "<I")[0]
            write(machine, position, "<3i", 123456, -654321, 777)
        for slot in (2, 7):
            for machine in machines:
                write(
                    machine,
                    PLACEMENTS + slot * 24,
                    "<4h4i",
                    0x20,
                    1,
                    0x2523,
                    -45,
                    slot * 123,
                    -77,
                    slot * -321,
                    -1,
                )
            run(PLACE, slot, 1)
        run(EXPORT, OUTPUT, SIZE)
        if any(get(machine, OUTPUT, 16) != home for machine in machines):
            raise ValueError(
                "export used live player position instead of slot-zero home"
            )
        data = bytearray(layout())
        for slot in range(40):
            struct.pack_into("<h", data, 16 + slot * 24, -1)
        for slot, kind, route in (
            (0, 0x20, 1),
            (1, 0x30, 1),
            (2, 0x6A, 2),
            (39, 0x10, 1),
        ):
            struct.pack_into("<2h", data, 16 + slot * 24, kind, route)
        pointers = []
        for machine in machines:
            pointer = machine.checked_call(ALLOCATE, SIZE) & 0xFFFFFFFF
            pointers.append(pointer)
            put(machine, pointer, bytes(data))
        if len(set(pointers)) != 1:
            raise ValueError("layout input allocation differs")
        run(IMPORT, pointers[0])
        trace = machines[0].layout_calls
        freed = trace.index(("free", pointers[0]))
        camera = trace.index(("camera", player))
        if (
            not freed
            < camera
            < next(i for i, event in enumerate(trace) if event[0] == "create")
        ):
            raise ValueError("input release/camera/actor recreation order differs")
        for machine in machines:
            if read(machine, COUNT, "<h") != (4,) or read(machine, ACTORS, "<I") != (
                player,
            ):
                raise ValueError(
                    "import did not retain the player and replace placed actors"
                )
            if read(machine, PLACEMENTS + 24, "<h") != (-1,):
                raise ValueError("import recreated an unavailable actor kind")
            if get(machine, player + 60, 16) != home:
                raise ValueError("import changed player home")
            position = read(machine, player + 44, "<I")[0]
            rotation = read(machine, player + 48, "<I")[0]
            if (
                get(machine, position, 12) != data[:12]
                or get(machine, rotation + 2, 2) != data[12:14]
            ):
                raise ValueError("import lost player start position/yaw")
            for index, slot in enumerate((0, 2, 39), 1):
                if read(machine, PLACEMENTS + slot * 24 + 20, "<i") != (index,):
                    raise ValueError("import lost placed-actor registry indices")
            for route in (1, 2):
                if (
                    get(machine, ROUTES + route * 132, 4)
                    != data[976 + route * 132 : 980 + route * 132]
                ):
                    raise ValueError("import unexpectedly relinked route owners")
        run(EXPORT, OUTPUT, SIZE)
        for machine in machines:
            if get(machine, OUTPUT, SIZE) != home + get(machine, PLACEMENTS, 960) + get(
                machine, ROUTES, 2640
            ):
                raise ValueError("post-import export changed the persistent layout")
        run(REMOVE_ALL)
        for machine in machines:
            remaining = {
                base + 8 for base, words in chain(machine) if words & 0x80000000
            }
            if remaining != retained or read(machine, COUNT, "<h") != (1,):
                raise ValueError(
                    "layout cycle leaked placed actors, models, patrols or input storage"
                )
    return steps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before layout checks")
    code = {}
    for i, (entry, name) in enumerate(
        ((IMPORT, "actor_layout_import"), (EXPORT, "actor_layout_export"))
    ):
        at = 0x80180000 + i * 0x10000
        code[entry] = (at, compile_fixture(ROOT / f"src/game.exe/{name}.c", at))
    machines = [
        LayoutMachine(original, {}),
        LayoutMachine(rebuilt, {}),
        LayoutMachine(original, code),
    ]
    print(
        f"Actor layouts: {check_policy(machines)} policy/alias/live-state cases pass retail/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Actor layout lifetime: {check_integration(original, rebuilt, code)} carried construction/export/import/removal steps pass with actor/model/patrol/allocator bodies executing",
        flush=True,
    )
    if args.volume:
        print(
            f"Japanese actor layouts: {check_disc(machines, original, args.volume)} disc-layout/character imports pass with actor callbacks supplied",
            flush=True,
        )


if __name__ == "__main__":
    main()
