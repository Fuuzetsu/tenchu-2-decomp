#!/usr/bin/env python3
"""Check the complete GAME.EXE entry draft and matching VRAM-clear helper.

Reuses campaign routing, guarded-memory and saved-register fixtures. Runtime
constructor dispatch, campaign routing and the clear helper execute. Engine
initializers, phase handlers, pad/VSync, GPU and executable launch are supplied
boundaries; this is not a boot, displayed-output or ordinary-play test.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_campaign import (
    CampaignMachine,
    ExpectedCampaign,
    CHARACTER,
    CODE as CAMPAIGN_C,
    CURRENT,
    FLAGS,
    GP,
    MISSION,
    RUN as CAMPAIGN,
    SAVE,
    STARTS,
    TABLE,
    record,
    setup,
    synthetic,
)
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half

MAIN, CLEAR, MAIN_C, CLEAR_C = 0x80066244, 0x800663AC, 0x80180000, 0x80190000
RUNTIME, CONSTRUCTORS, GUARD = 0x80081180, 0x800811E8, 0x8008E438
SELECTED, EQUIPMENT, MENU = SAVE + 0x7BC, SAVE + 0x7BE, 0x80013368
BOUNDARIES = {
    RUNTIME: ("runtime", 0),
    CONSTRUCTORS: ("constructors", 2),
    0x8006ACC0: ("callbacks", 0),
    0x80014EE4: ("files", 1),
    0x8001715C: ("graphics", 0),
    0x80015BBC: ("pad_init", 0),
    0x800166B4: ("audio", 0),
    0x80047F58: ("map_storage", 0),
    0x80016B9C: ("xa", 2),
    0x80017280: ("present", 1),
    0x80015D38: ("pad", 0),
    0x8006AA90: ("vsync", 1),
    0x8006C524: ("display", 1),
    0x8006C5BC: ("sync", 1),
    0x8006C740: ("black", 4),
}


class ScanStop(Exception):
    """Stop a supplied unterminated sequence scan at its configured read limit."""


class EntryBoundaries:
    def boundary(self, name, *args):
        snapshot = (
            self.read(SELECTED, "<B"),
            self.read(EQUIPMENT, "<B"),
            self.read(GUARD, "<I"),
        )
        index = len(self.events)
        try:
            return super().boundary(name, *args)
        finally:
            self.events[index] = (*self.events[index], snapshot)


class EntryMachine(EntryBoundaries, CampaignMachine):
    def __init__(self, image, main=None, clear=None, campaign=None):
        super().__init__(image, campaign)
        self.source, self.execute_campaign = main is not None, True
        self.scans, self.scan_limit = [], None
        if self.source:
            put(self, MAIN_C, main)
            put(self, CLEAR_C, clear)
        for at in (MAIN, CLEAR, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.entry_boundary, begin=at, end=at
            )
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.scan_read)

    def observe(self, cpu, address, size, data):
        if address == CAMPAIGN:
            result = self.boundary("campaign")
            if not self.execute_campaign:
                self.return_boundary(result)
                return
        super().observe(cpu, address, size, data)

    def return_boundary(self, result):
        self.cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        self.cpu.reg_write(mips.UC_MIPS_REG_PC, self.cpu.reg_read(mips.UC_MIPS_REG_RA))

    def entry_boundary(self, cpu, address, size, data):
        if address in (MAIN, CLEAR):
            if address == CLEAR:
                self.boundary("clear")
            if self.source:
                cpu.reg_write(
                    mips.UC_MIPS_REG_PC, MAIN_C if address == MAIN else CLEAR_C
                )
            return
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        if name == "black":
            args = (struct.unpack("<4h", get(self, args[0], 8)), *args[1:])
        result = self.boundary(name, *args)
        if address not in (RUNTIME, CONSTRUCTORS):
            self.return_boundary(result)

    def scan_read(self, cpu, access, address, size, value, data):
        base = MAIN_C if self.source else MAIN
        # The draft's two kind loads retain their retail instruction offsets.
        if cpu.reg_read(mips.UC_MIPS_REG_PC) not in (base + 0xE8, base + 0x11C):
            return
        self.scans.append((address | 0x80000000, size))
        if self.scan_limit is not None and len(self.scans) == self.scan_limit:
            raise ScanStop


class ExpectedEntry(EntryBoundaries, ExpectedCampaign):
    def clear(self):
        self.boundary("clear")
        self.boundary("display", 0)
        self.boundary("sync", 0)
        self.boundary("black", (0, 0, 960, 512), 0, 0, 0)
        self.boundary("sync", 0)
        self.boundary("display", 1)

    def scan(self, sequence):
        at = TABLE + short(sequence) * 16
        self.scans.append((at, 2))
        if self.scan_limit is not None and len(self.scans) == self.scan_limit:
            raise ScanStop
        return self.read(at, "<H") & 0xF0

    def entry(self):
        self.boundary("runtime")
        if self.read(GUARD, "<I") == 0:
            word(self.state, GUARD, 1)
            self.boundary("constructors", 0x80012000, 0x80012000)
        for name, args in (
            ("callbacks", ()),
            ("files", (1,)),
            ("graphics", ()),
            ("pad_init", ()),
            ("audio", ()),
            ("map_storage", ()),
            ("xa", (0, 0)),
        ):
            self.boundary(name, *args)
        self.clear()
        patch(self.state, EQUIPMENT, b"\x80")
        self.boundary("present", 0)
        for _ in range(10):
            self.boundary("pad")
            self.boundary("vsync", 0)
        character = self.read(SELECTED, "<B")
        mission = self.read(MISSION, "<B")
        half(self.state, CHARACTER, character)
        half(self.state, CURRENT, self.read(STARTS + character * 22 + mission * 2))
        if self.read(FLAGS, "<B") & 0x10 and self.scan(self.read(CURRENT)) != 0x30:
            for _ in range(65536):
                sequence = short(self.read(CURRENT) + 1)
                kind = self.scan(sequence)
                half(self.state, CURRENT, sequence)
                if kind == 0x30:
                    break
            else:
                raise ValueError("supplied scan does not reach a mission")
        self.boundary("campaign")
        if self.execute_campaign:
            self.run()
        self.clear()
        self.boundary("launch", MENU, 0)
        return 0


def state_for(image, hero=0, mission=0, flags=0, guard=0):
    state = setup(image, hero=hero, mission=mission)
    state.update(owned((), ((GUARD - 8, 20),)))
    patch(state, SELECTED, bytes((hero,)))
    patch(state, FLAGS, bytes((flags,)))
    word(state, GUARD, guard)
    return state


def check_case(
    machines,
    state,
    label,
    *,
    execute_campaign=True,
    scan_limit=None,
    clear=False,
    **options,
):
    for machine in machines:
        machine.configure(default=-3, **options)
        machine.execute_campaign, machine.scan_limit, machine.scans = (
            execute_campaign,
            scan_limit,
            [],
        )
        for at, data in state.items():
            put(machine, at, bytes(data))
    expected = ExpectedEntry(state)
    expected.configure(default=-3, **options)
    expected.execute_campaign, expected.scan_limit, expected.scans = (
        execute_campaign,
        scan_limit,
        [],
    )
    stopped = False
    try:
        expected.clear() if clear else expected.entry()
    except ScanStop:
        stopped = True
    for index, machine in enumerate(machines):
        actual_stop = False
        try:
            result = machine.checked_call(CLEAR if clear else MAIN)
            if not clear and result != 0:
                raise ValueError(f"{label}: nonzero main return")
        except ScanStop:
            actual_stop = True
        if actual_stop != stopped or machine.scans != expected.scans:
            raise ValueError(
                f"{label}: sequence scan differs on machine {index}: {machine.scans} != {expected.scans}"
            )
        if machine.events != expected.events:
            mismatch = next(
                (i, a, b)
                for i, (a, b) in enumerate(
                    itertools.zip_longest(machine.events, expected.events)
                )
                if a != b
            )
            raise ValueError(f"{label}: machine {index} event differs: {mismatch}")
    try:
        verify(machines, state)
    except ValueError as error:
        raise ValueError(f"{label}: {error}") from error


def check():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before entry checks")
    main = compile_fixture(ROOT / "nonmatching/game.exe/main.c", MAIN_C)
    clear = compile_fixture(ROOT / "src/game.exe/clear_game_vram.c", CLEAR_C)
    campaign = compile_fixture(ROOT / "src/game.exe/campaign.c", CAMPAIGN_C, GP)
    machines = [
        EntryMachine(original),
        EntryMachine(rebuilt),
        EntryMachine(original, main, clear, campaign),
    ]
    if (
        original[MENU - 0x80011800 : MENU - 0x80011800 + 20]
        != b"\\TENCHU2\\MENU.EXE;1\0"
    ):
        raise ValueError("wrong menu executable path")
    count = 0
    for hero, mission, flags, guard in itertools.product(
        range(3), range(11), (0, 16), (0, 1, 0x80000000)
    ):
        check_case(
            machines,
            state_for(original, hero, mission, flags, guard),
            f"saved selection {hero, mission, flags, guard}",
        )
        count += 1
    for kind in (*range(256), 0x130, 0xFF3F, 0xFFFF):
        state = state_for(original, flags=16)
        half(state, STARTS, 1)
        record(state, 1, kind, following=8)
        record(state, 2, 0x20, following=7)
        record(state, 3, 0x3F)
        check_case(machines, state, f"linear kind scan {kind:#x}")
        count += 1
    for hero, mission in itertools.product((3, 127, 255), (0, 11, 127, 255)):
        state = state_for(original, hero, mission)
        at = STARTS + hero * 22 + mission * 2
        if not any(
            base <= at and at + 2 <= base + len(data) for base, data in state.items()
        ):
            state.update(owned((), ((at - 8, 18),)))
        half(state, at, 0xABCD)
        check_case(
            machines,
            state,
            f"unchecked selection {hero, mission}",
            execute_campaign=False,
        )
        count += 1
    for sequence, flags in itertools.product((-32768, -1, 0, 32767), (0, 16)):
        state = state_for(original, flags=flags)
        half(state, STARTS, sequence)
        record(state, sequence, 0x30)
        check_case(
            machines,
            state,
            f"signed sequence {sequence, flags}",
            execute_campaign=False,
        )
        count += 1
    state = state_for(original, flags=16)
    half(state, STARTS, 32767)
    record(state, 32767, 0x20)
    record(state, -32768, 0x3F)
    check_case(machines, state, "signed scan wrap", execute_campaign=False)
    count += 1
    changes = (
        {("constructors", 0): [(GUARD, struct.pack("<I", 9))]},
        {("audio", 0): [(EQUIPMENT, b"\x03")]},
        {("present", 0): [(SELECTED, b"\x01\x05"), (FLAGS, b"\x10")]},
        {("pad", 0): [(SELECTED, b"\x02\x03")]},
        {("vsync", 9): [(SELECTED, b"\x01\x07"), (FLAGS, b"\x10")]},
        {("campaign", 0): [(EQUIPMENT, b"\x77"), (CURRENT, struct.pack("<h", -1))]},
        {("display", 2): [(EQUIPMENT, b"\x22")]},
        {("launch", 0): [(FLAGS, b"\xff")]},
    )
    for index, mutation in enumerate(changes):
        check_case(
            machines,
            state_for(original),
            f"live boundary {index}",
            execute_campaign=False,
            changes=mutation,
        )
        count += 1
    for outcome in (-32768, -3, -2, 0, 1, 32767):
        state = synthetic(original, sequence=3)
        state.update(owned((), ((GUARD - 8, 20),)))
        patch(state, SELECTED, b"\0")
        patch(state, FLAGS, b"\0")
        word(state, GUARD, 0)
        half(state, STARTS, 3)
        record(state, 3, 0x30, 0, 0)
        check_case(
            machines,
            state,
            f"campaign return {outcome}",
            results={"mission": [outcome]},
        )
        count += 1
    for start in (1, -1):
        state = state_for(original, flags=16)
        half(state, STARTS, start)
        for sequence in range(start, start + 8):
            record(state, sequence, 0x20)
        check_case(machines, state, f"unterminated scan {start}", scan_limit=8)
        count += 1
    for flags in (0, 16, 255):
        check_case(
            machines,
            state_for(original, flags=flags),
            f"standalone VRAM clear {flags}",
            clear=True,
        )
        count += 1
    print(
        f"Game entry: {count} cases pass retail/rebuilt/independent main, campaign and clear C; selection, scan reads, ordered calls, state and ABI"
    )


if __name__ == "__main__":
    check()
