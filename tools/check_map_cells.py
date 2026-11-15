#!/usr/bin/env python3
"""Check the complete map-cell streaming updater against retail instructions.

Uses the existing map cache, models, file-read and ABI fixtures. Owned cell state
and priority/window expectations are independent of compiled code. File acquisition
is supplied for branch cases; the lifecycle checks execute actual begin/poll code
through the existing CD boundary. This is not disc transport or ordinary play.
"""

from contextlib import ExitStack
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, word
from check_files import (
    BEGIN_READ,
    CD_CONTROL,
    CD_CONTROL_B,
    CD_READ,
    CD_READ_SYNC,
    CD_READY,
    CD_SYNC,
    FIND_DISC,
    POLL_READ,
    cd_poll_stubs,
)
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_loading import (
    ACTOR,
    CELLS,
    CELL_X,
    CELL_Y,
    CELL_Z,
    CENTER_X,
    CENTER_Z,
    DISC_SIZE,
    FILE_BUFFER,
    FIXED,
    PATH,
    PLANE,
    PLAYER,
    POSITION,
    SETTINGS,
    STATS,
    STATS_POINTER,
    STREAM,
    model_bytes,
    release_cell,
)
from check_map_models import (
    CACHE,
    CELLS_POINTER,
    MOVE_MEMORY,
    ORIGIN_X,
    ORIGIN_Y,
    ORIGIN_Z,
    PAGES,
    REGION,
    RELEASE,
    RESIDENT,
    SCRATCH,
    SLOTS_POINTER,
    cache_state,
    expect_cache,
    owned,
)
from check_map_streaming import (
    AUDIO_STATE,
    BUSY,
    DELAY,
    FADE,
    FADE_UPDATE,
    PLAYING,
    SEQUENCE,
    TRACK,
    XA_STATE,
    StreamingMachine,
    expect_stop,
    mutate,
)
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

PREVIOUS, PENDING, READ_SIZE = 0x8008E958, 0x8008E95A, 0x8008EB28
CURSOR_X, CURSOR_Y, CURSOR_Z, CACHED_Y = (
    0x8008EB2C,
    0x8008EB2E,
    0x8008EB30,
    0x8008EB32,
)
MIN_X, MAX_X, MIN_Z, MAX_Z, MIN_Y, MAX_Y = (
    0x8008EB34,
    0x8008EB36,
    0x8008EB38,
    0x8008EB3A,
    0x8008EB3C,
    0x8008EB3E,
)
ALL_LOADED, FILE_STATE, SECTORS, REMAINING, TOTAL = (
    0x8008EB56,
    0x8008E48C,
    0x8008E4A0,
    0x8008E4A4,
    0x8008E49C,
)
FILE_NAME = 0x80081404


class MapStreamMachine(StreamingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.real_files = False
        self.begin_reply, self.poll_reply, self.file_size = 1, 0, 48
        self.file_mutations = {}
        for entry in (BEGIN_READ, POLL_READ, FIND_DISC, CACHE, RELEASE):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.file_boundary, begin=entry, end=entry
            )

    def call(self, address, *arguments):
        return ThinkingMachine.call(
            self, address, *arguments, instruction_limit=20000000
        )

    def audio_boundary(self, cpu, address, size, data):
        if self.real_files and address == CD_CONTROL:
            return
        super().audio_boundary(cpu, address, size, data)

    def observe_map(self, cpu, address, size, data):
        if (
            address == MOVE_MEMORY
            and PATH <= cpu.reg_read(mips.UC_MIPS_REG_A0) < PATH + 64
        ):
            return
        super().observe_map(cpu, address, size, data)

    def file_boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        result = None
        if address in (BEGIN_READ, FIND_DISC):
            path = get(self, args[0], 64).split(b"\0", 1)[0]
            self.events.append(("begin" if address == BEGIN_READ else "find", path))
            if address == BEGIN_READ:
                if (
                    read(self, FIXED, "<h")[0] != 1
                    or read(self, FILE_BUFFER, "<I")[0] != SCRATCH
                ):
                    raise ValueError(
                        "streamed cell lost fixed scratch-buffer ownership"
                    )
            if not self.real_files or address == FIND_DISC:
                put(self, DISC_SIZE, struct.pack("<I", self.file_size))
                result = self.begin_reply if address == BEGIN_READ else self.file_size
        elif address == POLL_READ:
            self.events.append(("poll",))
            if not self.real_files:
                result = self.poll_reply
        elif address == CACHE:
            self.events.append(
                ("cache", signed(args[0]), *(short(v) for v in args[1:]))
            )
        else:
            self.events.append(("release_model", short(args[0])))
        for target, fmt, value in self.file_mutations.pop(address, ()):
            put(self, target, struct.pack(fmt, value))
        if result is not None:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def value(expected, address, fmt="<h"):
    return struct.unpack(fmt, peek(expected, address, struct.calcsize(fmt)))[0]


def state(
    machines,
    *,
    map_id=0,
    dimensions=(6, 3, 6),
    origin=(0, 0, 0),
    center=(2, 2),
    position=(40000, -8000, 40000),
    view=(1, 2, 1, 2, 1, 1),
    cached_y=None,
    flags=0,
    mode=0,
    suppressed=0,
    all_loaded=0,
    pending=-1,
    previous=-1,
    cursor=(2, 1, 2),
    cells=(),
    existing=(),
    exhausted=False,
    playback=-1,
    begin_reply=1,
    poll_reply=0,
    file_mutations=None,
    real_files=False,
):
    blocks = tuple(
        (slot, slot, 1) for slot in range(128 if exhausted else len(existing))
    )
    expected = cache_state((), blocks, origin, map_id)
    old_globals = expected.pop(SLOTS_POINTER - 8)
    old_pages = expected.pop(PAGES - 8)
    expected.update(
        owned(
            (),
            ((READ_SIZE - 8, len(old_globals) + 24), (PATH - 8, 64 + len(old_pages))),
        )
    )
    patch(expected, SLOTS_POINTER - 8, old_globals)
    patch(expected, PAGES - 8, old_pages)
    expected.update(
        owned(
            (),
            (
                (PREVIOUS - 8, 20),
                (XA_STATE - 8, 20),
                (SETTINGS + map_id * 20 - 8, 36),
                (PLAYER - 8, 20),
                (ACTOR - 8, 128),
                (POSITION - 8, 32),
                (STATS_POINTER - 8, 20),
                (STATS - 8, 40),
                (FILE_STATE - 8, 48),
                (DISC_SIZE - 12, 32),
                (FILE_NAME - 8, 80),
            ),
        )
    )
    word(expected, PLAYER, ACTOR)
    word(expected, ACTOR + 44, POSITION)
    patch(expected, POSITION, struct.pack("<3i", *position))
    word(expected, STATS_POINTER, STATS)
    patch(expected, STATS, bytes((mode, suppressed)))
    word(expected, SETTINGS + map_id * 20 + 4, flags)
    word(expected, CELLS_POINTER, CELLS)
    for target, val in zip((CELL_X, CELL_Y, CELL_Z), dimensions):
        half(expected, target, val)
    half(expected, PLANE, dimensions[1] * dimensions[2])
    for target, val in zip((MIN_X, MAX_X, MIN_Z, MAX_Z, MIN_Y, MAX_Y), view):
        half(expected, target, val)
    for target, val in (
        (CENTER_X, center[0]),
        (CENTER_Z, center[1]),
        (CACHED_Y, view[4] if cached_y is None else cached_y),
        (ALL_LOADED, all_loaded),
        (PENDING, pending),
        (PREVIOUS, previous),
        (XA_STATE, playback),
        (AUDIO_STATE, 7),
        (BUSY, -13),
        (FILE_STATE, -1),
        (FIXED, 0),
    ):
        half(expected, target, val)
    for target, val in zip((CURSOR_X, CURSOR_Y, CURSOR_Z), cursor):
        half(expected, target, val)
    word(expected, DISC_SIZE - 4, 456)
    word(expected, DISC_SIZE, 48)
    word(expected, SECTORS, 7)
    word(expected, REMAINING, 9)
    word(expected, TOTAL, 100)
    patch(expected, SCRATCH, model_bytes())
    patch(expected, CELLS - 32, b"\0\xc0" * (4096 + 16))
    for index, flags in cells:
        half(expected, CELLS + index * 2, flags)
    for slot, index in enumerate(existing):
        half(expected, CELLS + index * 2, slot)
    patch(
        expected,
        PATH,
        f"o:\\cdimage\\game\\stage\\map{map_id}\\mapfog.tim".encode() + b"\0",
    )
    for machine in machines:
        machine.real_files = real_files
        machine.begin_reply, machine.poll_reply, machine.file_size = (
            begin_reply,
            poll_reply,
            48,
        )
        machine.file_mutations = dict(file_mutations or {})
        for target, data in expected.items():
            put(machine, target, bytes(data))
    return expected


def finish(expected):
    old, pending = value(expected, PREVIOUS), value(expected, PENDING)
    half(expected, BUSY, int(old != pending or old != -1))
    half(expected, PREVIOUS, pending)


def select(expected, xs, zs):
    """Apply scan cursor writes and return the first loadable cell, if any."""
    lower, upper = value(expected, MIN_Y), value(expected, MAX_Y)
    map_four = value(expected, RESIDENT) == 4
    first = short(lower - 1) if map_four else lower
    # The retail delay slot decrements the stored cursor on map four even when
    # the ternary's nonpositive branch keeps the original first comparison value.
    test = short(lower - 1) if map_four and lower > 0 else lower
    half(expected, CURSOR_X, xs.start)
    for x in xs:
        half(expected, CURSOR_X, x)
        half(expected, CURSOR_Z, zs.start)
        for z in zs:
            half(expected, CURSOR_Z, z)
            half(expected, CURSOR_Y, first)
            if test <= upper:
                for y in range(first, upper + 1):
                    half(expected, CURSOR_Y, y)
                    index = short(
                        y + x * value(expected, PLANE) + z * value(expected, CELL_Y)
                    )
                    bits = value(expected, CELLS + index * 2, "<H")
                    if bits & 0xC000 == 0x4000:
                        return index
                half(expected, CURSOR_Y, upper + 1)
        if len(zs):
            half(expected, CURSOR_Z, zs.stop)
    if len(xs):
        half(expected, CURSOR_X, xs.stop)
    return None


def expect_update(
    expected, reset=0, *, begin_reply=1, poll_reply=0, file_mutations=None
):
    events = []
    mutations = file_mutations or {}
    if value(expected, STATS, "<B") in (3, 4):
        return events
    if short(reset):
        half(expected, PENDING, -1)
        half(expected, PREVIOUS, -1)
        return events
    if value(expected, ALL_LOADED) == 1:
        half(expected, BUSY, 0)
        return events
    position = struct.unpack("<3i", peek(expected, POSITION, 12))
    origin = [value(expected, a) for a in (ORIGIN_X, ORIGIN_Y, ORIGIN_Z)]
    dims = [value(expected, a) for a in (CELL_X, CELL_Y, CELL_Z)]
    resident = value(expected, RESIDENT)
    old_center = [value(expected, a) for a in (CENTER_X, CENTER_Z)]
    target_center = [
        (short(divide(position[i], 1000)) - origin[i]) >> 4 for i in (0, 2)
    ]
    for axis, dimension in enumerate((dims[0], dims[2])):
        if target_center[axis] == 0:
            target_center[axis] = 2
        if dimension >= 3:
            target_center[axis] = min(short(target_center[axis]), dimension - 3)
    distance = [
        signed(position[axis] - (origin[axis] + old_center[j] * 16 + 8) * 1000)
        for j, axis in enumerate((0, 2))
    ]
    moved = any(signed(abs(d)) >= 16000 for d in distance)
    vertical_change = resident == 4 and value(expected, CACHED_Y) != value(
        expected, MIN_Y
    )
    if not value(expected, SETTINGS + resident * 20 + 4, "<I") & 1 and (
        moved or vertical_change
    ):
        half(expected, CENTER_X, target_center[0])
        half(expected, CENTER_Z, target_center[1])
        for x, z, y in itertools.product(
            range(dims[0]), range(dims[2]), range(dims[1])
        ):
            kept = (
                target_center[0] - 2 <= x < target_center[0] + 3
                and target_center[1] - 2 <= z < target_center[1] + 3
            )
            if resident == 4:
                kept &= value(expected, MIN_Y) - 1 <= y <= value(expected, MAX_Y)
            index = short(y + x * value(expected, PLANE) + z * dims[1])
            if not kept and not value(expected, CELLS + index * 2, "<H") & 0xF000:
                events += release_cell(expected, index)
    half(expected, CACHED_Y, value(expected, MIN_Y))
    if value(expected, PENDING) != -1:
        events.append(("poll",))
        mutate(expected, mutations.get(POLL_READ, ()))
        if poll_reply:
            size = value(expected, DISC_SIZE, "<I")
            point = tuple(value(expected, a) for a in (CURSOR_X, CURSOR_Y, CURSOR_Z))
            events.append(("cache", signed(size), *point))
            free = [
                slot
                for slot in range(128)
                if value(expected, REGION + slot * 184 + 180) == -1
            ]
            result = 0x5000
            if free:
                page = next(
                    page
                    for page in range(1360)
                    if value(expected, PAGES + page * 2) == -1
                )
                events += expect_cache(expected, free[0], page, size, point)
                result = free[0]
            half(expected, CELLS + value(expected, PENDING) * 2, result)
            half(expected, PENDING, -1)
    elif not value(expected, STATS + 1, "<B"):
        selected = select(
            expected,
            range(value(expected, MIN_X), value(expected, MAX_X) + 1),
            range(value(expected, MIN_Z), value(expected, MAX_Z) + 1),
        )
        if selected is None:
            center = [value(expected, a) for a in (CENTER_X, CENTER_Z)]
            lower = [short(c - 2) if c >= 2 else 0 for c in center]
            upper = [
                short(min((c if lo else 2) + 3, d))
                for c, lo, d in zip(center, lower, (dims[0], dims[2]))
            ]
            selected = select(
                expected, range(lower[0], upper[0]), range(lower[1], upper[1])
            )
        if selected is not None:
            if value(expected, XA_STATE) != -1:
                half(expected, AUDIO_STATE, -1)
                return events
            directory = (
                peek(expected, PATH, 64).split(b"\0", 1)[0].rsplit(b"\\", 1)[0] + b"\\"
            )
            path = directory + f"map{selected:04d}.mdl".encode()
            patch(expected, PATH, path + b"\0")
            half(expected, FIXED, 1)
            word(expected, FILE_BUFFER, SCRATCH)
            events.append(("begin", path))
            word(expected, DISC_SIZE, 48)
            mutate(expected, mutations.get(BEGIN_READ, ()))
            if short(begin_reply) > 0:
                word(expected, READ_SIZE, value(expected, DISC_SIZE, "<I"))
                half(expected, PENDING, selected)
    finish(expected)
    return events


def case(machines, reset=0, **options):
    expected = state(machines, **options)
    events = expect_update(
        expected,
        reset,
        **{
            k: v
            for k, v in options.items()
            if k in ("begin_reply", "poll_reply", "file_mutations")
        },
    )
    run(machines, expected, STREAM, (reset,), events=events)


def check_cells(machines):
    cases = []
    for mode, reset, loaded in itertools.product(
        (0, 3, 4, 255), (-1, 0, 1, 65536), (-1, 0, 1, 2)
    ):
        cases.append(
            dict(
                mode=mode,
                reset=reset,
                all_loaded=loaded,
                suppressed=1,
                pending=19,
                previous=37,
            )
        )
    for bits in (0x1000, 0x2000, 0x4000, 0x5000, 0x6000, 0x8000, 0xC000, 0xFFFF):
        for playback in (-1, 0, 4):
            cases.append(dict(cells=((22, bits), (1, 0x4000)), playback=playback))
    for reply, previous in itertools.product(
        (-65537, -1, 0, 1, 32767, 65536, 65537), (-1, 19)
    ):
        cases.append(dict(cells=((22, 0x4000),), begin_reply=reply, previous=previous))
    for map_id, y_range in itertools.product(
        (0, 4), ((0, 0), (1, 1), (2, 2), (0, -1), (-1, -1))
    ):
        cases.append(
            dict(
                map_id=map_id,
                view=(1, 1, 1, 1, *y_range),
                cells=tuple((i, 0x4000) for i in range(-4, 108)),
            )
        )
    for map_id, flags, pos in itertools.product(
        (0, 4),
        (0, 1),
        (
            (55999, 0, 40000),
            (56000, 0, 40000),
            (24001, 0, 40000),
            (24000, 0, 40000),
            (40000, 0, 56000),
            (-1001, 0, -999),
            (2147483647, 0, -2147483648),
        ),
    ):
        cases.append(
            dict(
                map_id=map_id,
                flags=flags,
                position=pos,
                existing=(0, 1, 36, 37, 106, 107),
                suppressed=1,
            )
        )
    for map_id, y_range, flags in itertools.product(
        (0, 4), ((0, 0), (1, 1), (2, 2)), (0, 1)
    ):
        cases.append(
            dict(
                map_id=map_id,
                view=(1, 1, 1, 1, *y_range),
                cached_y=7,
                flags=flags,
                existing=(42, 43, 44, 45, 46, 47),
                suppressed=1,
            )
        )
    for pending, previous, reply in itertools.product(
        (0, 22, 300), (-1, 22), (0, SCRATCH)
    ):
        cases.append(
            dict(pending=pending, previous=previous, poll_reply=reply, suppressed=1)
        )
    cases += [
        dict(pending=22, poll_reply=SCRATCH, exhausted=True, flags=1),
        dict(pending=22, poll_reply=SCRATCH, playback=4),
        dict(flags=1, position=(56000, 0, 40000), cells=((22, 0x4000),)),
        dict(cells=((1, 0x4000),), view=(5, 2, 3, 2, 1, 1)),
        dict(dimensions=(0, 0, 0), view=(0, -1, 0, -1, 0, -1)),
        dict(
            cells=((22, 0x4000),),
            file_mutations={BEGIN_READ: ((DISC_SIZE, "<I", 49), (PREVIOUS, "<h", 22))},
        ),
        dict(
            pending=22,
            poll_reply=SCRATCH,
            file_mutations={POLL_READ: ((PENDING, "<h", 23), (CURSOR_Y, "<h", 2))},
        ),
    ]
    for options in cases:
        try:
            case(machines, **options)
        except Exception as error:
            raise ValueError(f"map streaming case failed: {options}") from error
    return len(cases)


def check_read_lifecycle(machines):
    expected = state(
        machines,
        cells=((22, 0x4000), (23, 0x4000)),
        view=(1, 1, 1, 1, 1, 2),
        real_files=True,
    )
    steps = (
        ({CD_READY: [0]}, 0, 1, False),
        ({CD_READY: [2], CD_CONTROL_B: [0, 1], CD_CONTROL: [0]}, 1, 1, False),
        ({CD_SYNC: [5]}, 0, 1, False),
        ({CD_READY: [2], CD_CONTROL_B: [1], CD_CONTROL: [1]}, 1, 1, False),
        ({CD_SYNC: [2], CD_READ: [0]}, 0, 1, False),
        ({CD_READY: [2], CD_CONTROL_B: [1], CD_CONTROL: [1]}, 1, 1, False),
        ({CD_SYNC: [2], CD_READ: [1]}, 2, 1, False),
        ({CD_READ_SYNC: [3]}, 2, 3, False),
        ({CD_READ_SYNC: [0], CD_CONTROL: [1]}, -1, 0, True),
        ({CD_READY: [0]}, 0, 1, False),
        ({CD_READY: [2], CD_CONTROL_B: [1], CD_CONTROL: [1]}, 1, 1, False),
        ({CD_SYNC: [2], CD_READ: [1]}, 2, 1, False),
        ({CD_READ_SYNC: [0], CD_CONTROL: [1]}, -1, 0, True),
        ({}, -1, 0, False),
    )
    for tick, (replies, next_state, remaining, completed) in enumerate(steps):
        events = expect_update(expected, poll_reply=SCRATCH if completed else 0)
        if tick in (0, 9):
            path = events[0][1]
            events += [("find", path), ("poll",)]
            patch(expected, FILE_NAME, path + b"\0")
            word(expected, SECTORS, 1)
            word(expected, TOTAL, 101 if tick == 0 else 102)
        half(expected, FILE_STATE, next_state)
        word(expected, REMAINING, remaining)
        if completed:
            half(expected, FIXED, 0)
        with ExitStack() as stack:
            calls = [
                stack.enter_context(cd_poll_stubs(machine, replies))
                for machine in machines
            ]
            run(machines, expected, STREAM, (0,), events=events)
        for observed in calls:
            for address, args, parameters in observed:
                if address in (CD_READY, CD_SYNC, CD_READ_SYNC) and args[0] != 1:
                    raise ValueError("streaming file poll became a blocking query")
                if address == CD_CONTROL_B and (
                    args[0] != 14 or parameters != b"\x80\0\0" or args[2] != 0
                ):
                    raise ValueError("streaming retry changed CD speed-mode arguments")
                if address == CD_CONTROL and (
                    (args[0] == 21 and (parameters != b"\0\x08\x06" or args[2] != 0))
                    or (args[0] == 9 and args != (9, 0, 0))
                    or args[0] not in (9, 21)
                ):
                    raise ValueError("streaming seek/pause arguments differ")
                if address == CD_READ and args != (1, SCRATCH, 0x80):
                    raise ValueError(
                        "streaming read lost sector count/buffer ownership"
                    )
    return len(steps)


def check_audio_handoff(machines):
    expected = state(machines, playback=4, cells=((22, 0x4000),))
    for target, val in ((FADE, 4), (DELAY, 0), (TRACK, 29), (SEQUENCE, 30)):
        half(expected, target, val)
    word(expected, PLAYING, 0x80160008)
    for machine in machines:
        machine.cd_replies = [0, 1]
        for target, data in expected.items():
            put(machine, target, bytes(data))
    events = expect_update(expected)
    run(machines, expected, STREAM, (0,), events=events)

    half(expected, FADE, 0)
    half(expected, DELAY, 1)
    events = expect_stop(expected, (0, 1))
    half(expected, FADE, 127)
    half(expected, AUDIO_STATE, 0)
    half(expected, TRACK, -1)
    half(expected, DELAY, 2)
    half(expected, BUSY, 1)
    run(machines, expected, FADE_UPDATE, events=events)

    events = expect_update(expected)
    run(machines, expected, STREAM, (0,), events=events)
    return 3


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before map-cell checks")
    machines = [MapStreamMachine(original), MapStreamMachine(rebuilt)]
    print(
        f"Map-cell streaming: {check_cells(machines)} window/priority/read cases pass"
    )
    print(
        f"Map/file lifecycle: {check_read_lifecycle(machines)} seek/retry/read/cache ticks pass"
    )
    print(f"Map/XA handoff: {check_audio_handoff(machines)} coupled updates pass")


if __name__ == "__main__":
    main()
