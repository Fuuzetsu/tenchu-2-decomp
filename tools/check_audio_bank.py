#!/usr/bin/env python3
"""Check game sound-bank ownership and audio setup against retail instructions.

Reuses the guarded-memory, ABI and allocator fixtures. Formatting and allocation
execute; file contents, SPU operations, VSync and cleanup registration are supplied.
This does not validate audible output, SPU transfer timing or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read, write
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_graphics import get, put
from check_map_models import owned
from check_memory import ALLOCATE, BASE, COMPACT, LAST_ALLOCATION, RELEASE, RESIZE, SIZE
from check_sprite_spawns import half

INIT, SHUTDOWN, MASTER, VOLUME, REVERB, LOAD = (
    0x800166B4,
    0x80016718,
    0x8001674C,
    0x80016784,
    0x800167D4,
    0x80016834,
)
DATA, NOTE, PREFIXES, BANK, LEVEL = (
    0x8008E4C8,
    0x8008E4CC,
    0x8008E4D0,
    0x8008EA50,
    0x8008EA52,
)
MONO, SAVED_VOLUME = 0x8001000A, 0x8001000C
OLD, FILE = BASE + 8, BASE + 272
HEAP_SIZE, SAMPLE_SIZE, TAIL_WORDS = 0x14000, 4096, 256
BOUNDARIES = {
    0x800757C0: ("init", 0),
    0x80077950: ("tick", 1),
    0x8007BAB0: ("stereo", 0),
    0x8007BAA0: ("mono", 0),
    0x800765C0: ("start", 0),
    0x80075710: ("end", 0),
    0x80075D30: ("quit", 0),
    0x80079430: ("reverb_type", 1),
    0x800789F0: ("reverb_setup_depth", 2),
    0x800795C0: ("reverb_off", 0),
    0x800795E0: ("reverb_on", 0),
    0x80076280: ("reverb_depth", 2),
    0x80076230: ("master", 2),
    0x80077CC0: ("key_off", 1),
    0x8007BAC0: ("close", 1),
    0x8007BEF0: ("open", 2),
    0x8007C6C0: ("transfer", 2),
    0x8007C870: ("complete", 1),
    0x8006AA90: ("vsync", 1),
    0x800146A8: ("cleanup", 1),
    0x80014F24: ("file", 1),
    0x80014ACC: ("fatal", 1),
    RELEASE: ("free", 1),
    RESIZE: ("resize", 2),
}
SOURCES = (
    ("audio_init", 0x80180000, {INIT: 0, SHUTDOWN: 100}, None),
    ("audio_effect_volume", 0x80190000, {VOLUME: 0}, None),
    ("audio_reverb", 0x801A0000, {REVERB: 0}, None),
    ("audio_bank", 0x801B0000, {LOAD: 0}, 0x801B8000),
    ("audio_volume", 0x801C0000, {MASTER: 0}, None),
    (
        "memory",
        0x801D0000,
        {ALLOCATE: 0, RESIZE: 284, RELEASE: 812, SIZE: 1004, COMPACT: 1108},
        None,
    ),
)
DEPTHS = {1: 48, 19: 48}
DEPTHS.update(dict.fromkeys((4, 11, 15, 18, 22), 32))
DEPTHS.update(dict.fromkeys((5, 6, 9, 10, 13, 16), 16))


class AudioFatal(Exception):
    pass


class BankMachine(ThinkingMachine):
    def __init__(self, image, source=False):
        super().__init__(image)
        self.events = []
        self.mutations = {}
        self.open_result = 7
        self.file_pointer = FILE
        self.cleanup_callback = 0
        self.redirects = (
            {
                entry: address + offset
                for _, address, entries, _ in SOURCES
                for entry, offset in entries.items()
            }
            if source
            else {}
        )
        self.reverse = {value: key for key, value in self.redirects.items()}
        for entry in self.redirects:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        for entry in BOUNDARIES:
            at = self.redirects.get(entry, entry)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def boundary(self, cpu, address, size, data):
        address = self.reverse.get(address, address)
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        result = 0
        if name in ("file", "fatal"):
            event = (name, get(self, args[0], 256).split(b"\0", 1)[0])
            result = self.file_pointer
        elif name == "cleanup":
            self.cleanup_callback = args[0]
            event = (name, self.reverse.get(args[0], args[0]))
        elif name in ("free", "resize"):
            event = (name, *args)
        elif name in ("open", "transfer"):
            event = (name, args[0], short(args[1]))
            result = self.open_result if name == "open" else -1
        else:
            event = (name, *(short(value) for value in args))
        snapshot = (
            read(self, DATA, "<I")[0],
            read(self, BANK, "<h")[0],
            read(self, LEVEL, "<h")[0],
            read(self, NOTE, "<h")[0],
            get(self, MONO, 3),
        )
        occurrence = sum(item[0][0] == name for item in self.events)
        self.events.append((event, snapshot))
        for target, fmt, value in self.mutations.get((name, occurrence), ()):
            write(self, target, fmt, value)
        if name == "fatal":
            raise AudioFatal(event[1])
        if name in ("free", "resize"):
            return
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initial(machines, *, programs=3, old=True, mono=0, volume=93, bank=7):
    expected = owned(
        (),
        (
            (BASE - 8, HEAP_SIZE + 16),
            (LAST_ALLOCATION - 8, 20),
            (DATA - 8, 32),
            (BANK - 8, 24),
            (0x80010000, 24),
        ),
    )
    header_size = 0xA20 + 512 * programs
    tail = FILE + header_size + SAMPLE_SIZE
    for address, next_block, words in (
        (BASE, FILE - 8, 0x80000040),
        (FILE - 8, tail, 0x80000000 | ((header_size + SAMPLE_SIZE) // 4)),
        (tail, 0, TAIL_WORDS),
    ):
        patch(expected, address, struct.pack("<2I", next_block, words))
    patch(expected, FILE, b"pBAV")
    word(expected, FILE + 12, header_size + SAMPLE_SIZE)
    half(expected, FILE + 18, programs)
    word(expected, LAST_ALLOCATION, OLD)
    word(expected, DATA, OLD if old else 0)
    half(expected, BANK, -17)
    half(expected, LEVEL, 85)
    half(expected, NOTE, 71)
    patch(expected, PREFIXES, b"RAT\0")
    patch(expected, MONO, bytes((mono, 51, volume)))
    for machine in machines:
        for address, data in expected.items():
            put(machine, address, bytes(data))
        machine.mutations = {}
        machine.open_result = bank
        machine.file_pointer = FILE
        machine.cleanup_callback = 0
    return expected


def run(machines, expected, entry, args=(), *, events, fatal=False):
    traces = []
    for machine in machines:
        machine.events.clear()
        try:
            machine.checked_call(entry, *args)
        except AudioFatal:
            if not fatal:
                raise
        else:
            if fatal:
                raise ValueError("failed bank open did not reach SystemOut")
        if [item[0] for item in machine.events] != events:
            raise ValueError(f"audio calls differ: {machine.events} != {events}")
        traces.append(machine.events[:])
    verify(machines, expected)
    if any(trace != traces[0] for trace in traces[1:]):
        raise ValueError("audio boundary-time state differs across machines")


def mute_events():
    return [
        ("master", 0, 0),
        ("key_off", 0),
        ("reverb_off",),
        ("reverb_depth", 0, 0),
    ]


def load_events(character, map_id, programs, *, old=True, mono=0, bank=7, free=OLD):
    character, map_id, bank = short(character), short(map_id), short(bank)
    events = mute_events()
    if old:
        events += [("close", -17), ("free", free)]
    events += [("mono" if mono else "stereo",)]
    if character < 0:
        return events
    path = (
        "o:\\cdimage\\menu\\sound\\menu.vab"
        if character == 255
        else f"o:\\cdimage\\game\\sound\\{'RAT'[character]}_E_{map_id:02d}.vab"
    )
    events += [("file", path.encode()), ("open", FILE, -1)]
    if bank == -1:
        return events + [("fatal", b"no-sound-buffer")]
    size = 0xA20 + 512 * programs
    events += [("transfer", FILE + size, bank), ("complete", 1), ("resize", FILE, size)]
    if map_id in DEPTHS:
        depth = DEPTHS[map_id]
        events += [("reverb_on",), ("reverb_depth", depth, depth)]
    return events + [("vsync", 30), ("master", 127, 127)]


def after_load(
    expected, character, programs, *, old=True, bank=7, volume=93, free=True
):
    half(expected, LEVEL, 0)
    if old:
        if free:
            word(expected, BASE + 4, 64)
        word(expected, DATA, 0)
    if short(character) < 0:
        return
    half(expected, NOTE, 36)
    half(expected, BANK, bank)
    if short(bank) == -1:
        return
    size = 0xA20 + 512 * programs
    word(expected, FILE - 8, FILE + size)
    word(expected, FILE - 4, 0x80000000 | (size // 4))
    patch(expected, FILE + size, struct.pack("<2I", 0, SAMPLE_SIZE // 4 + TAIL_WORDS))
    word(expected, LAST_ALLOCATION, FILE)
    word(expected, DATA, FILE)
    half(expected, LEVEL, volume)


def check_controls(machines):
    count = 0
    requests = (-65537, -32768, -1, 0, 1, 127, 255, 32767, 32768, 65535, 65536, 65537)
    for volume, saved in itertools.product(requests, (0, 1, 127, 255)):
        expected = initial(machines, volume=saved)
        value = short(volume)
        half(expected, LEVEL, saved if value < 0 else value)
        events = [("key_off", 0)] if value == 0 else []
        run(machines, expected, VOLUME, (volume,), events=events)
        count += 1
    for volume, old in itertools.product(requests, (False, True)):
        expected = initial(machines, old=old)
        value = short(volume) if old else 0
        run(
            machines,
            expected,
            REVERB,
            (volume,),
            events=[
                ("reverb_on" if value else "reverb_off",),
                ("reverb_depth", value, value),
            ],
        )
        count += 1
    return count


def check_setup(machines):
    count = 0
    for entry, old, mono in itertools.product(
        (INIT, SHUTDOWN), (False, True), (0, 255)
    ):
        expected = initial(machines, old=old, mono=mono)
        after_load(expected, -1, 3, old=old)
        events = load_events(-1, -1, 3, old=old, mono=mono)
        if entry == INIT:
            events = [
                ("init",),
                ("tick", 1),
                ("stereo",),
                ("start",),
                ("reverb_type", 2),
                ("reverb_setup_depth", 32, 32),
                *events,
                ("cleanup", SHUTDOWN),
            ]
        else:
            events += [("end",), ("quit",)]
        run(machines, expected, entry, events=events)
        if entry == INIT and any(
            machine.cleanup_callback != machine.redirects.get(SHUTDOWN, SHUTDOWN)
            for machine in machines
        ):
            raise ValueError("registered cleanup callback differs")
        count += 1
    return count


def check_loading(machines):
    cases = [
        (
            character,
            map_id,
            map_id % 5,
            bool(map_id & 1),
            map_id % 3,
            7,
            0 if map_id % 4 else 255,
        )
        for character, map_id in itertools.product((0, 1, 2, 255), range(-1, 24))
    ]
    cases += [
        (character, 19, 3, old, 0, 7, 93)
        for character, old in itertools.product(
            (-32768, -1, 65535, 65536, 65791), (False, True)
        )
    ]
    cases += [
        (2, map_id, 3, True, 0, 7, 93)
        for map_id in (-32769, -32768, 32767, 32768, 65537, 65558)
    ]
    cases += [
        (1, 19, programs, True, 1, bank, 93)
        for programs, bank in itertools.product(
            (0, 1, 127, 128), (0, 32767, 32768, 65534, 65537)
        )
    ]
    cases += [(2, 4, 3, True, 1, bank, 93) for bank in (-1, 65535, 131071)]
    for character, map_id, programs, old, mono, bank, volume in cases:
        expected = initial(
            machines, programs=programs, old=old, mono=mono, bank=bank, volume=volume
        )
        after_load(expected, character, programs, old=old, bank=bank, volume=volume)
        events = load_events(character, map_id, programs, old=old, mono=mono, bank=bank)
        run(
            machines,
            expected,
            LOAD,
            (character, map_id),
            events=events,
            fatal=short(bank) == -1,
        )
    return len(cases)


def check_callbacks(machines):
    cases = (
        ("close", DATA, "<I", 0),
        ("vsync", SAVED_VOLUME, "<B", 0),
        ("complete", FILE + 18, "<H", 127),
        ("key_off", LEVEL, "<h", 301),
    )
    for name, target, fmt, value in cases:
        expected = initial(machines)
        for machine in machines:
            machine.mutations = {(name, 0): [(target, fmt, value)]}
        patch(expected, target, struct.pack(fmt, value))
        after_load(
            expected, 1, 3, volume=0 if name == "vsync" else 93, free=name != "close"
        )
        events = load_events(1, 19, 3, free=0 if name == "close" else OLD)
        run(machines, expected, LOAD, (1, 19), events=events)
    for old in (False, True):
        expected = initial(machines, old=old)
        name = "reverb_on" if old else "reverb_off"
        pointer, volume = (0, 37) if old else (OLD, 0)
        word(expected, DATA, pointer)
        for machine in machines:
            machine.mutations = {(name, 0): [(DATA, "<I", pointer)]}
        run(
            machines,
            expected,
            REVERB,
            (37,),
            events=[(name,), ("reverb_depth", volume, volume)],
        )
    return len(cases) + 2


def check_lifecycle(machines):
    expected = initial(machines, old=False)
    after_load(expected, -1, 3, old=False)
    run(
        machines,
        expected,
        INIT,
        events=[
            ("init",),
            ("tick", 1),
            ("stereo",),
            ("start",),
            ("reverb_type", 2),
            ("reverb_setup_depth", 32, 32),
            *load_events(-1, -1, 3, old=False),
            ("cleanup", SHUTDOWN),
        ],
    )
    after_load(expected, 0, 3, old=False)
    run(machines, expected, LOAD, (0, 1), events=load_events(0, 1, 3, old=False))

    patch(expected, SAVED_VOLUME, b"\0", machines)
    half(expected, LEVEL, 0)
    run(machines, expected, VOLUME, (-1,), events=[])
    run(machines, expected, VOLUME, (0,), events=[("key_off", 0)])
    run(
        machines,
        expected,
        REVERB,
        (16,),
        events=[("reverb_on",), ("reverb_depth", 16, 16)],
    )
    half(expected, LEVEL, 73)
    run(machines, expected, VOLUME, (73,), events=[])

    half(expected, LEVEL, 0)
    word(expected, DATA, 0)
    word(expected, FILE - 8, 0)
    word(expected, FILE - 4, (0xA20 + 512 * 3 + SAMPLE_SIZE) // 4 + TAIL_WORDS + 2)
    run(
        machines,
        expected,
        LOAD,
        (-1, -1),
        events=[*mute_events(), ("close", 7), ("free", FILE), ("stereo",)],
    )
    run(
        machines,
        expected,
        SHUTDOWN,
        events=[*mute_events(), ("stereo",), ("end",), ("quit",)],
    )
    run(
        machines,
        expected,
        REVERB,
        (37,),
        events=[("reverb_off",), ("reverb_depth", 0, 0)],
    )
    return 9


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before sound-bank checks")
    machines = [
        BankMachine(original),
        BankMachine(rebuilt),
        BankMachine(rebuilt, source=True),
    ]
    units = {
        unit["source"]: unit
        for unit in json.loads((ROOT / "config/units.json").read_text())["game.exe"]
    }
    for name, address, _, rodata in SOURCES:
        path = f"src/game.exe/{name}.c"
        code = compile_fixture(
            ROOT / path, address, units[path].get("gp_externs", ()), rodata
        )
        put(machines[2], address, code)
    for name, check in (
        ("volume/reverb", check_controls),
        ("initialization/shutdown", check_setup),
        ("bank loading", check_loading),
        ("callback mutations", check_callbacks),
        ("persistent lifecycle", check_lifecycle),
    ):
        print(
            f"Sound {name}: {check(machines)} cases pass retail/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
