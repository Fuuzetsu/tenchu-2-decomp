#!/usr/bin/env python3
"""Check the game movie engine with the existing guarded MIPS/ABI fixture.

CD transport, MDEC/VLC, GPU/audio and allocation are supplied leaves. The eleven
streaming bodies execute in retail, rebuilt and independently linked C. This
checks control/state ownership, not decoded pixels, device timing or ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_backgrounds import value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half
from check_water_effects import peek

LOAD, DEC, FILE, TABLE = 0x800D0610, 0x800D2900, 0x800D28D0, 0x800D2930
FRAME, WIDTH, HEIGHT, POINTERS = 0x800D28C0, 0x800D28C4, 0x800D28C8, 0x800D28E8
MODE, ORIGIN, SUPPRESS, INTR = 0x800D191C, 0x800D1920, 0x800D1928, 0x800C6C54
RGB, SAVE = 0x8008E4D8, 0x80010000
HEADER, DRAW, PATH, PAYLOAD, POSITION = (
    0x80150000,
    0x80150100,
    0x80150200,
    0x80150300,
    0x80150500,
)
BUFFERS = (0x80110000, 0x80121000, 0x80131000, 0x80141000, 0x80145000)
SIZES = (65536, 0xF000, 0xF000, 0x3000, 0x3000)
LOC, BACKLOC = b"\x01\x23\x45\x67", b"\x21\x43\x65\x87"
MOVIE_PATH = b"\\TENCHU2\\MOVIE\\MOV01S.STR;1"
FILE_RECORD = LOC + struct.pack("<I", 123456) + b"MOV01S.STR;1".ljust(16, b"\0")
ENTRIES = {
    "open": 0x800D0668,
    "decode": 0x800D07AC,
    "close": 0x800D088C,
    "volume": 0x800D0914,
    "init": 0x800D0958,
    "stream": 0x800D09D4,
    "callback": 0x800D0A3C,
    "next_vlc": 0x800D0B94,
    "get_frame": 0x800D0C18,
    "sync": 0x800D0CC8,
    "start": 0x800D0D3C,
}
LEAVES = {
    0x800728D0: ("graph", 5),
    0x80075DF0: ("serial", 3),
    0x8006C740: ("clear", 4),
    0x8006C5BC: ("draw_sync", 1),
    0x800140BC: ("allocate", 1),
    0x800143E8: ("free", 1),
    0x80066640: ("search", 2),
    0x80077840: ("serial_volume", 3),
    0x800D0E1C: ("reset", 1),
    0x800D0F80: ("input", 2),
    0x800D0FFC: ("output", 2),
    0x800D10B8: ("out_callback", 1),
    0x800D14DC: ("vlc", 3),
    0x800D182C: ("vlc_table", 1),
    0x80066430: ("ring", 2),
    0x800670C0: ("unset_ring", 0),
    0x800671EC: ("backloc", 1),
    0x80067250: ("stream_mode", 5),
    0x800672E0: ("free_ring", 1),
    0x800673D0: ("get_next", 2),
    0x800674B0: ("cd_interrupt", 0),
    0x80066FB0: ("read", 1),
    0x800696C0: ("control", 3),
    0x80069930: ("control_b", 3),
    0x8006AA90: ("vsync", 1),
    0x8006CDB8: ("draw_env", 1),
    0x8006C868: ("upload", 2),
}


def u32(number):
    return number & 0xFFFFFFFF


def rect(state, at):
    return struct.unpack("<4h", peek(state, at, 8))


def rectangle(state, at, values):
    patch(state, at, struct.pack("<4h", *map(short, values)))


def slice_words(width, height):
    # MDEC receives whole macroblock rows; signed division truncates toward zero.
    rows = (abs(height - 1) // 16) * (-1 if height < 1 else 1) + 1
    return signed(width * rows * 16) // 2


class StreamMachine(ThinkingMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image)
        put(self, LOAD, module)
        self.routes = {}
        for start, end, at, code in replacements:
            put(self, at, code)
            self.routes.update(
                (entry, at + entry - start)
                for entry in ENTRIES.values()
                if start <= entry < end
            )
        self.names = {address: name for name, address in ENTRIES.items()}
        self.names.update((at, self.names[entry]) for entry, at in self.routes.items())
        self.originals = {at: entry for entry, at in self.routes.items()}
        for address in LEAVES:
            put(self, address, bytes.fromhex("0800e00300000000"))
        for address in (*self.names, *LEAVES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )
        self.events, self.counts = [], Counter()
        self.options, self.changes, self.supplied = {}, {}, ()

    def boundary(self, cpu, address, size, data):
        if address in self.names:
            name = self.names[address]
            if name not in self.supplied:
                if address in self.routes:
                    cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
                return
            count = 1 if name == "start" else 0
        else:
            name, count = LEAVES[address]
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(min(4, count))]
        if count == 5:
            args.append(
                struct.unpack(
                    "<I", get(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, 4)
                )[0]
            )
        event = (name, *args)
        index, result = self.counts[name], 0
        if name == "allocate":
            result = BUFFERS[index]
        elif name == "search":
            event = (name, args[0], get(self, args[1], 64).split(b"\0", 1)[0])
            result = FILE if index >= self.options.get("search_after", 0) else 0
            if result:
                put(self, FILE, FILE_RECORD)
        elif name == "clear":
            event = (name, struct.unpack("<4h", get(self, args[0], 8)), *args[1:])
        elif name == "out_callback":
            event = (name, self.originals.get(args[0], args[0]))
        elif name == "control":
            event = (
                name,
                args[0],
                get(self, args[1], 4 if args[0] == 2 else 1),
                args[2],
            )
            key = "setloc" if args[0] == 2 else "setmode"
            index = self.counts[key]
            self.counts[key] += 1
            result = int(index >= self.options.get(key + "_after", 0))
        elif name == "read":
            result = int(index >= self.options.get("read_after", 0))
            if result:
                result = self.options.get("read_result", 1)
        elif name == "get_next":
            event = (name,)
            result = int(index < self.options.get("get_after", 0))
            if result == 0:
                put(self, args[0], struct.pack("<I", PAYLOAD))
                put(self, args[1], struct.pack("<I", HEADER))
        elif name == "get_frame":
            result = PAYLOAD if index >= self.options.get("frame_after", 0) else 0
        elif name == "next_vlc":
            result = self.options.get("next_result", 0)
        elif name == "vlc":
            result = self.options.get("vlc_result", 0)
        elif name == "backloc":
            event = (name,)
            put(self, args[0], BACKLOC)
            result = self.options.get("back_result", 1)
        elif name == "start":
            event = (name, get(self, args[0], 4))
        elif name == "output" and self.options.get("complete_output"):
            put(self, DEC + 40, struct.pack("<I", 1))
        elif name == "draw_env":
            event = (name,)
            put(self, args[0], get(self, DRAW, 92))
            result = args[0]
        elif name == "upload":
            event = (name, struct.unpack("<4h", get(self, args[0], 8)), args[1])
        self.events.append(event)
        index = self.counts[name]
        self.counts[name] += 1
        for at, changed in self.changes.get((name, index), ()):
            put(self, at, changed)
        for register in (
            *range(mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_T7 + 1),
            mips.UC_MIPS_REG_T8,
            mips.UC_MIPS_REG_T9,
            mips.UC_MIPS_REG_V1,
        ):
            cpu.reg_write(register, 0xBADC0000 + register)
        cpu.reg_write(mips.UC_MIPS_REG_V0, u32(result))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initial(rgb24=0, width=320, height=240, frame=17):
    state = owned(
        (),
        (
            (MODE - 8, 40),
            (FRAME - 8, TABLE + 34816 * 2 + 8 - (FRAME - 8)),
            (INTR - 8, 20),
            (RGB - 8, 24),
            (SAVE - 8, 40),
            (HEADER - 8, 0x520),
            *((at - 8, size + 16) for at, size in zip(BUFFERS, SIZES)),
        ),
    )
    word(state, MODE, 0x1E0)
    word(state, ORIGIN, 0x12340007)
    word(state, ORIGIN + 4, 0x9876FFF7)
    half(state, SUPPRESS, 0)
    word(state, INTR, 0)
    patch(state, RGB, b"\x12\x34\x56")
    patch(state, SAVE + 11, b"\xff")
    patch(state, PATH, MOVIE_PATH + b"\0")
    patch(state, POSITION, LOC)
    patch(state, FILE, LOC)
    for offset, number in enumerate(BUFFERS):
        word(state, POINTERS + offset * 4, number)
    patch(
        state,
        DEC,
        struct.pack("<6I", BUFFERS[1], BUFFERS[2], 0, BUFFERS[3], BUFFERS[4], 0),
    )
    rectangle(state, DEC + 24, (7, -9, width, height))
    rectangle(state, DEC + 32, (7, -9, 24 if rgb24 else 16, height))
    word(state, DEC + 40, 0)
    word(state, DEC + 44, rgb24)
    word(state, HEADER + 8, frame)
    half(state, HEADER + 16, width)
    half(state, HEADER + 18, height)
    half(state, DRAW + 8, -11)
    half(state, DRAW + 10, 25)
    return state


def initialized(state, rgb24):
    for offset, number in (
        (0, value(state, POINTERS + 4)),
        (4, value(state, POINTERS + 8)),
        (8, 0),
        (12, value(state, POINTERS + 12)),
        (16, value(state, POINTERS + 16)),
        (20, 0),
        (40, 0),
        (44, rgb24),
    ):
        word(state, DEC + offset, number)
    for offset in (24, 32):
        half(state, DEC + offset, value(state, ORIGIN))
        half(state, DEC + offset + 2, value(state, ORIGIN + 4))
    half(state, DEC + 36, 24 if rgb24 else 16)


def frame_received(state):
    width, height = struct.unpack("<2H", peek(state, HEADER + 16, 4))
    word(state, FRAME, value(state, HEADER + 8))
    word(state, WIDTH, width)
    word(state, HEIGHT, height)
    half(state, DEC + 28, width * 3 // 2 if value(state, DEC + 44) else width)
    half(state, DEC + 30, height)
    half(state, DEC + 38, height)


def start_events(position=LOC, mode=0x1E0):
    return [
        ("control", 2, position, 0),
        ("control", 14, b"\x80", 0),
        ("vsync", 3),
        ("read", u32(mode)),
    ]


def stream_events(rgb24):
    return [
        ("reset", 0),
        ("out_callback", ENTRIES["callback"]),
        ("ring", BUFFERS[0], 32),
        ("stream_mode", u32(rgb24), 0, 0xFFFFFFFF, 0, 0),
        *start_events(),
    ]


def check(
    machines,
    name,
    state,
    expected,
    events=(),
    args=(),
    result=None,
    supplied=(),
    changes=None,
    **options,
):
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
        machine.events, machine.counts = [], Counter()
        machine.options, machine.changes, machine.supplied = (
            options,
            changes or {},
            supplied,
        )
        actual = machine.checked_call(ENTRIES[name], *args)
        if result is not None and u32(actual) != u32(result):
            raise ValueError(f"movie {name} result {actual} != {result}")
        if machine.events != list(events):
            first = next(
                (
                    i
                    for i, pair in enumerate(zip(machine.events, events))
                    if pair[0] != pair[1]
                ),
                min(len(machine.events), len(events)),
            )
            raise ValueError(
                f"movie {name} events differ at {first}: {machine.events[first : first + 2]} != {events[first : first + 2]}"
            )
    verify(machines, expected)


def copy_state(state):
    return {at: bytearray(data) for at, data in state.items()}


def check_setup(machines):
    count = 0
    for rgb24 in (0, 1, -1, 0x10000, 0x80000000):
        state = initial(rgb24)
        for offset in (8, 20, 40):
            word(state, DEC + offset, 0x87654321)
        expected = copy_state(state)
        initialized(expected, rgb24)
        check(machines, "init", state, expected, args=(rgb24,))
        check(
            machines,
            "stream",
            expected,
            expected,
            stream_events(rgb24),
            args=(POSITION,),
        )
        count += 2
    for volume in (-32768, -1, 0, 1, 127, 255, 32767):
        for saved in (0, 63, 255):
            state = initial()
            patch(state, SAVE + 11, bytes((saved,)))
            level = saved if volume < 0 else volume
            check(
                machines,
                "volume",
                state,
                state,
                [("serial_volume", 0, level, level)],
                args=(volume,),
            )
            count += 1
    for rgb24, attempts in itertools.product((0, 1, 0x10000, -1), (0, 3)):
        state = initial(rgb24)
        half(state, SUPPRESS, -1)
        expected = copy_state(state)
        half(expected, SUPPRESS, 0)
        patch(expected, FILE, FILE_RECORD)
        initialized(expected, rgb24)
        frame_received(expected)
        word(expected, DEC + 8, 1)
        events = [
            ("graph", 320, 240, 0x34, 1, rgb24 & 65535),
            ("serial", 0, 0, 1),
            ("clear", (0, 0, 512, 512), 0x12, 0x34, 0x56),
            ("draw_sync", 0),
        ]
        events += [("allocate", size) for size in SIZES]
        events += [("search", FILE, MOVIE_PATH)] * (attempts + 1)
        events += [
            *stream_events(rgb24),
            ("vlc_table", TABLE),
            ("get_next",),
            ("vlc", PAYLOAD, BUFFERS[2], TABLE),
            ("free_ring", PAYLOAD),
        ]
        check(
            machines,
            "open",
            state,
            expected,
            events,
            args=(PATH, rgb24),
            search_after=attempts,
            vlc_result=-1,
        )
        count += 1
        if rgb24 in (0, 1) and attempts == 0:
            # Carry the opened decoder through frames and close, with actual
            # acquisition/VLC/synchronization control and supplied SDK leaves.
            for frame in range(18, 22):
                state = expected
                word(state, HEADER + 8, frame)
                half(state, HEADER + 16, 320 if frame & 1 else 160)
                half(state, HEADER + 18, 240 if frame & 1 else 120)
                expected = copy_state(state)
                vlc = value(state, DEC + 8)
                _, _, width, height = rect(state, DEC + 32)
                events = [
                    ("input", BUFFERS[1 + vlc], 3 if rgb24 else 2),
                    ("output", BUFFERS[3], u32(slice_words(width, height))),
                    *[("get_next",)] * 3,
                    ("vlc", PAYLOAD, BUFFERS[1 + (vlc ^ 1)], TABLE),
                    ("free_ring", PAYLOAD),
                ]
                frame_received(expected)
                word(expected, DEC + 8, vlc ^ 1)
                check(
                    machines,
                    "decode",
                    state,
                    expected,
                    events,
                    result=frame,
                    get_after=2,
                    complete_output=True,
                )
                count += 1
            events = [("out_callback", 0), ("unset_ring",), ("control_b", 9, 0, 0)]
            events += [("free", pointer) for pointer in BUFFERS]
            check(machines, "close", expected, expected, events)
            count += 1
    for mutate in (False, True):
        state = initial()
        expected = copy_state(state)
        changes = (
            {("free", 0): ((POINTERS + 4, struct.pack("<I", BUFFERS[2])),)}
            if mutate
            else {}
        )
        if mutate:
            word(expected, POINTERS + 4, BUFFERS[2])
        events = [("out_callback", 0), ("unset_ring",), ("control_b", 9, 0, 0)]
        events += [
            ("free", value(expected, POINTERS + index * 4)) for index in range(5)
        ]
        check(machines, "close", state, expected, events, changes=changes)
        count += 1
    return count


def check_transport(machines):
    count = 0
    for failures in ((0, 0, 0), (1, 2, 3), (3, 1, 0)):
        state = initial()
        loc, mode, read = failures
        events = [("control", 2, LOC, 0)] * (loc + 1)
        events += [("control", 14, b"\x80", 0)] * (mode + 1)
        events += [("vsync", 3), ("read", 0x1E0)]
        events += start_events() * read
        check(
            machines,
            "start",
            state,
            state,
            events,
            args=(POSITION,),
            setloc_after=loc,
            setmode_after=mode,
            read_after=read,
            read_result=-1,
        )
        count += 1
    state = initial()
    expected = copy_state(state)
    word(expected, MODE, 0x87654321)
    changes = {("vsync", 0): ((MODE, struct.pack("<I", 0x87654321)),)}
    check(
        machines,
        "start",
        state,
        expected,
        start_events(mode=0x87654321),
        args=(POSITION,),
        changes=changes,
    )
    count += 1
    for rgb24, width, height in itertools.product(
        (0, 1, -1), (0, 1, 319, 320, 65535), (0, 1, 240, 32768, 65535)
    ):
        state = initial(rgb24, width, height, 0xFEDCBA98)
        expected = copy_state(state)
        frame_received(expected)
        check(machines, "get_frame", state, expected, [("get_next",)], result=PAYLOAD)
        count += 1
    for wait in (1, 4499, 4500):
        state = initial()
        expected = copy_state(state)
        if wait < 4500:
            frame_received(expected)
        check(
            machines,
            "get_frame",
            state,
            expected,
            [("get_next",)] * min(wait + 1, 4500),
            result=PAYLOAD if wait < 4500 else 0,
            get_after=wait,
        )
        count += 1
    for current, wait in itertools.product((0, 1), (0, 1, 4499, 4500)):
        state = initial()
        word(state, DEC + 8, current)
        expected = copy_state(state)
        events = [("get_frame",)] * min(wait + 1, 4500)
        if wait < 4500:
            word(expected, DEC + 8, current ^ 1)
            events += [
                ("vlc", PAYLOAD, BUFFERS[1 + (current ^ 1)], TABLE),
                ("free_ring", PAYLOAD),
            ]
        check(
            machines,
            "next_vlc",
            state,
            expected,
            events,
            result=0 if wait < 4500 else -1,
            supplied=("get_frame",),
            frame_after=wait,
            vlc_result=-1,
        )
        count += 1
    for done in (0, 1, -1):
        state = initial()
        word(state, DEC + 40, done)
        half(state, DEC + 32, 103)
        half(state, DEC + 34, 109)
        expected = copy_state(state)
        word(expected, DEC + 40, 0)
        if not done:
            patch(expected, DEC + 32, peek(state, DEC + 24, 4))
        check(machines, "sync", state, expected)
        count += 1
    return count


def check_decode(machines):
    count = 0
    for rgb24, width, height, next_result, back_result in itertools.product(
        (0, 1),
        (16, 24, -32768),
        (-32768, -17, 0, 1, 16, 17, 240, 32767),
        (-1, 0, 1),
        (-1, 0, 1),
    ):
        if next_result != -1 and back_result != 1:
            continue
        state = initial(rgb24)
        half(state, DEC + 36, width)
        half(state, DEC + 38, height)
        word(state, DEC + 8, 1)
        word(state, DEC + 20, 1)
        word(state, FRAME, 0xFEDCBA98)
        events = [
            ("input", BUFFERS[2], 3 if rgb24 else 2),
            ("output", BUFFERS[4], u32(slice_words(width, height))),
            ("next_vlc",),
        ]
        if next_result == -1:
            events += [("backloc",), ("start", BACKLOC if back_result > 0 else LOC)]
        events.append(("sync",))
        check(
            machines,
            "decode",
            state,
            state,
            events,
            result=0xFEDCBA98,
            supplied=("next_vlc", "start", "sync"),
            next_result=next_result,
            back_result=back_result,
        )
        count += 1
    return count


def callback_expected(state, changes=None):
    events, changes = [], changes or {}

    def emit(name, *args):
        events.append((name, *args))
        for at, changed in changes.get((name, 0), ()):
            patch(state, at, changed)

    if value(state, DEC + 44) and value(state, INTR):
        emit("cd_interrupt")
        word(state, INTR, 0)
    image = value(state, DEC + 20)
    x, y, width, height = rect(state, DEC + 32)
    fx, fy, fw, _ = rect(state, DEC + 24)
    word(state, DEC + 20, image ^ 1)
    advanced = short(x + width)
    half(state, DEC + 32, advanced)
    if advanced < fx + fw:
        emit(
            "output",
            value(state, DEC + 12 + (image ^ 1) * 4),
            u32(slice_words(width, height)),
        )
    else:
        word(state, DEC + 40, 1)
        half(state, DEC + 32, fx)
        half(state, DEC + 34, fy)
    dx, dy = struct.unpack("<2h", peek(state, DRAW + 8, 4))
    emit("draw_env")
    if value(state, SUPPRESS, "<h") == 0:
        emit(
            "upload",
            (short(x + dx), short(y + dy), width, height),
            value(state, DEC + 12 + image * 4),
        )
    return events


def check_callback(machines):
    count = 0
    for rgb24, interrupt, suppress, image, x in itertools.product(
        (0, 1, -1), (0, 7), (0, -1), (0, 1), (7, 303, 32760)
    ):
        state = initial(rgb24)
        word(state, INTR, interrupt)
        half(state, SUPPRESS, suppress)
        word(state, DEC + 20, image)
        half(state, DEC + 32, x)
        expected = copy_state(state)
        events = callback_expected(expected)
        check(machines, "callback", state, expected, events)
        count += 1
    mutations = (
        {
            ("cd_interrupt", 0): (
                (DEC + 20, struct.pack("<I", 1)),
                (INTR, struct.pack("<I", 99)),
            )
        },
        {("output", 0): ((DEC + 12, struct.pack("<I", BUFFERS[4])),)},
        {("draw_env", 0): ((SUPPRESS, struct.pack("<h", -1)),)},
        {("draw_env", 0): ((DEC + 12, struct.pack("<I", BUFFERS[4])),)},
    )
    for changes in mutations:
        state = initial(1)
        word(state, INTR, 7)
        expected = copy_state(state)
        events = callback_expected(expected, changes)
        check(machines, "callback", state, expected, events, changes=changes)
        count += 1
    for width, height in itertools.product(
        (-32768, -1, 1, 32767), (-32768, -1, 0, 1, 32767)
    ):
        state = initial()
        rectangle(state, DEC + 24, (0, 0, 32767, height))
        rectangle(state, DEC + 32, (0, 0, width, height))
        expected = copy_state(state)
        events = callback_expected(expected)
        check(machines, "callback", state, expected, events)
        count += 1
    for x, y, dx, dy in itertools.product((-32760, 32760), repeat=4):
        state = initial()
        rectangle(state, DEC + 32, (x, y, 16, 240))
        half(state, DRAW + 8, dx)
        half(state, DRAW + 10, dy)
        expected = copy_state(state)
        events = callback_expected(expected)
        check(machines, "callback", state, expected, events)
        count += 1
    for rgb24 in (0, 1):
        state = initial(rgb24, 480 if rgb24 else 320)
        for index in range(20):
            expected = copy_state(state)
            events = callback_expected(expected)
            check(machines, "callback", state, expected, events)
            if value(expected, DEC + 40) != int(index == 19):
                raise ValueError("twenty-slice frame completion differs")
            state = expected
            count += 1
    return count


def main():
    images = json.loads((ROOT / "config/images.json").read_text())
    inputs = []
    for target in ("game.exe", "game/movie.bin"):
        spec = images[target]
        original = (ROOT / spec["path"]).read_bytes()
        rebuilt = (ROOT / ".build" / target / "image.bin").read_bytes()
        if (
            hashlib.sha256(original).hexdigest() != spec["sha256"]
            or original != rebuilt
        ):
            raise ValueError(f"run the exact {target} build before movie checks")
        inputs.append((original, rebuilt))
    replacements = [
        (
            start,
            end,
            address,
            compile_fixture(
                ROOT / "src/game/movie.bin" / source,
                address,
                rodata_address=rodata,
                target="game/movie.bin",
            ),
        )
        for source, start, end, address, rodata in (
            (
                "movie_open.c",
                ENTRIES["open"],
                ENTRIES["callback"],
                0x800F0000,
                0x800F0800,
            ),
            (
                "movie_callback.c",
                ENTRIES["callback"],
                ENTRIES["next_vlc"],
                0x800F2000,
                None,
            ),
            ("movie_frames.c", ENTRIES["next_vlc"], 0x800D0DBC, 0x800F1000, None),
        )
    ]
    machines = [
        StreamMachine(inputs[0][0], inputs[1][0]),
        StreamMachine(inputs[0][1], inputs[1][1]),
        StreamMachine(inputs[0][1], inputs[1][1], replacements),
    ]
    for label, check_group in (
        ("setup/volume/open/close", check_setup),
        ("CD retries/frame headers/VLC/timeouts", check_transport),
        ("decode arithmetic/restart", check_decode),
        ("slice callback/buffer swaps/live mutations", check_callback),
    ):
        print(
            f"Game movie stream: {check_group(machines)} {label} cases pass retail/rebuilt/independent C, guarded state and ABI",
            flush=True,
        )


if __name__ == "__main__":
    main()
