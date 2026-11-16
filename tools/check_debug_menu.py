#!/usr/bin/env python3
"""Check the complete debug-menu draft with existing owned-state/ABI machinery.

SDK title comparison/copy execute. Font output, presentation, pad samples and
VSync are supplied boundaries; these are CPU transitions, not UI or play tests.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_layout import digest
from check_actor_thinking import ThinkingMachine
from check_backgrounds import value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, Machine, short, signed
from check_graphics import get, put
from check_map_models import owned

MENU, CODE = 0x80014AF0, 0x800F0000
LOAD, OPEN, PRINT = 0x8006B800, 0x8006B8A0, 0x8006BE78
PRESENT, PAD, VSYNC = 0x80017280, 0x80015D38, 0x8006AA90
COMPARE, COPY = 0x8007FC30, 0x8007FCB0
NEXT, TITLES, SELECTIONS, COLORS = 0x8008E470, 0x8008EC10, 0x8008EBF0, 0x8008E4D8
TITLE_FORMAT, ROW_FORMAT, MORE = 0x80012038, 0x8008E474, 0x80012050
SELECTED, OTHER = 0x80012044, 0x8008E47C
ENTRIES, TITLE, TEXT = 0x80110000, 0x80120000, 0x80130000
BOUNDARIES = {
    LOAD: ("load", 2),
    OPEN: ("open", 6),
    PRINT: ("print", 0),
    PRESENT: ("present", 1),
    PAD: ("pad", 0),
    VSYNC: ("vsync", 1),
    COMPARE: ("compare", 3),
    COPY: ("copy", 3),
}


def string(image, state, at, limit=256):
    result = bytearray()
    for offset in range(limit):
        address = (at + offset) & 0xFFFFFFFF
        for base, region in state.items():
            if base <= address < base + len(region):
                byte = region[address - base]
                break
        else:
            byte = image[address - 0x80011800]
        if not byte:
            return bytes(result)
        result.append(byte)
    return bytes(result)


def event(image, state, name, args):
    args = tuple(arg & 0xFFFFFFFF for arg in args)
    texts = ()
    if name == "print":
        texts = tuple(string(image, state, at) for at in args)
    return name, args, texts, digest(state)


class MenuMachine(ThinkingMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.image, self.code = image, code
        if code:
            put(self, CODE, code)
        for entry in (MENU, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def call(self, entry, *args):
        return Machine.call(self, entry, *args, instruction_limit=1000000)

    def boundary(self, cpu, address, size, data):
        if address == MENU:
            if self.code:
                cpu.reg_write(mips.UC_MIPS_REG_PC, CODE)
            return
        name, count = BOUNDARIES[address]
        if address == PRINT:
            template = cpu.reg_read(mips.UC_MIPS_REG_A0)
            count = {TITLE_FORMAT: 2, ROW_FORMAT: 3, MORE: 1}[template]
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(min(count, 4))
        )
        if count > 4:
            args += struct.unpack(
                "<2I", get(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, 8)
            )
        state = {at: get(self, at, length) for at, length in self.regions}
        self.events.append(event(self.image, state, name, args))
        index = self.counts.get(name, 0)
        self.counts[name] = index + 1
        for at, changed in self.changes.get((name, index), ()):
            put(self, at, changed)
        if address in (COMPARE, COPY):
            return
        if address == PAD:
            if not self.samples:
                raise ValueError("debug menu requested an unexpected pad sample")
            result = self.samples.pop(0)
        else:
            result = 0xDEADBEEF
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def state_for(
    image, count=3, cached=None, selection=0, title=b"route-edit", next_title=0
):
    state = owned(
        (),
        (
            (NEXT - 8, 32),
            (COLORS - 8, 24),
            (SELECTIONS - 128, 384),
            (ENTRIES - 256, 1024),
            (TITLE - 8, 272),
            (TEXT - 8, 1536 + 16),
        ),
    )
    start = NEXT - 8 - 0x80011800
    patch(state, NEXT - 8, image[start : start + 32])
    word(state, NEXT, next_title)
    patch(state, TITLES, bytes(64))
    patch(state, SELECTIONS, bytes(32))
    patch(state, TITLE, title + b"\0")
    if cached is not None:
        patch(state, TITLES + cached * 8, title[:8].ljust(8, b"\0"))
        word(state, SELECTIONS + cached * 4, selection)
    for i in range(-32, 64):
        text = TEXT + (i + 32) * 16
        patch(state, text, f"row {i}".encode() + b"\0")
        patch(
            state,
            ENTRIES + i * 8,
            struct.pack("<2I", (i * 17 - 100) & 0xFFFFFFFF, text),
        )
    word(state, ENTRIES + count * 8 + 4, 0)
    return state


class ExpectedMenu:
    def __init__(self, image, state, samples, changes):
        self.image, self.state, self.samples, self.changes = (
            image,
            state,
            list(samples),
            changes,
        )
        self.events, self.counts = [], {}

    def boundary(self, name, *args):
        self.events.append(event(self.image, self.state, name, args))
        index = self.counts.get(name, 0)
        self.counts[name] = index + 1
        for at, changed in self.changes.get((name, index), ()):
            patch(self.state, at, changed)
        if name == "pad":
            return short(self.samples.pop(0))
        if name == "compare":
            return string(self.image, self.state, args[0], 8) == string(
                self.image, self.state, args[1], 8
            )
        if name == "copy":
            destination, source, size = args
            ended = False
            for i in range(size):
                byte = (
                    0 if ended else value(self.state, (source + i) & 0xFFFFFFFF, "<B")
                )
                patch(self.state, (destination + i) & 0xFFFFFFFF, bytes((byte,)))
                ended |= byte == 0
        return None

    def find(self, title):
        for index in range(8):
            if self.boundary("compare", TITLES + index * 8, title, 8):
                return index
        return None

    def run(self, title, entries):
        m = self.state
        self.boundary("load", 960, 256)
        self.boundary("open", -144, -104, 288, 208, 0, 2048)
        patch(m, COLORS, bytes(3))
        selection = top = count = 0
        if entries:
            while value(m, entries + count * 8 + 4):
                count += 1
            cached = self.find(title)
            selection = 0 if cached is None else value(m, SELECTIONS + cached * 4, "<i")
            if selection >= count:
                selection = count - 1
            top = max(0, signed(selection - 10))
        buttons = repeat = 0
        while buttons not in (0x2000, 0x4000):
            self.boundary("print", TITLE_FORMAT, title)
            if entries:
                row = top
                for visible in range(20):
                    text = value(m, (entries + row * 8 + 4) & 0xFFFFFFFF)
                    if not text:
                        break
                    self.boundary(
                        "print",
                        ROW_FORMAT,
                        SELECTED if row == selection else OTHER,
                        text,
                    )
                    row = signed(row + 1)
                else:
                    if value(m, (entries + signed(top + 20) * 8 + 4) & 0xFFFFFFFF):
                        self.boundary("print", MORE)
            self.boundary("present", 0)
            previous, buttons = buttons, self.boundary("pad")
            if previous:
                if previous == buttons:
                    repeat = signed(repeat + 1)
                if repeat < 31:
                    continue
            if not buttons or not entries:
                continue
            if buttons == 0x40 and selection < count - 1:
                selection = signed(selection + 1)
            elif buttons == 0x10 and selection > 0:
                selection -= 1
            elif buttons == 0x20 and selection < count - 1:
                selection = min(selection + 20, count - 1)
            elif buttons == 0x80 and selection > 0:
                selection = max(selection - 20, 0)
            if selection >= signed(top + 20):
                top = signed(selection - 19)
            elif selection < top:
                top = selection
            repeat = 28 if previous == buttons else 0
        while self.boundary("pad"):
            self.boundary("vsync", 0)
        if entries:
            index = self.find(title)
            if index is None:
                index = value(m, NEXT, "<i")
                following = signed(index + 1)
                word(m, NEXT, abs(following) % 8 * (-1 if following < 0 else 1))
            self.boundary("copy", (TITLES + index * 8) & 0xFFFFFFFF, title, 8)
            word(m, (SELECTIONS + index * 4) & 0xFFFFFFFF, selection)
        self.boundary("present", 0)
        return (
            value(m, (entries + selection * 8) & 0xFFFFFFFF, "<i")
            if entries and buttons == 0x2000
            else -1
        )


def check_case(machines, image, state, args, samples, label, changes=None, fresh=True):
    changes = changes or {}
    for machine in machines:
        machine.events, machine.counts, machine.changes = [], {}, changes
        machine.samples = list(samples)
        machine.regions = [(at, len(data)) for at, data in state.items()]
        if fresh:
            for at, data in state.items():
                put(machine, at, bytes(data))
    expected = ExpectedMenu(image, state, samples, changes)
    result = expected.run(*args)
    if expected.samples:
        raise ValueError(f"{label}: unused expected pad samples")
    for i, machine in enumerate(machines):
        actual = machine.checked_call(MENU, *args)
        if actual != result or machine.events != expected.events or machine.samples:
            raise ValueError(
                f"{label}: machine {i} return, boundary order/state or pad samples differ"
            )
    verify(machines, state)


def check():
    image = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(image).hexdigest() != spec["sha256"] or rebuilt != image:
        raise ValueError("run the exact GAME.EXE build first")
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/debug_menu.c", CODE, ("DebugMenuNextTitle",)
    )
    machines = [MenuMachine(image), MenuMachine(rebuilt), MenuMachine(image, code)]
    count = 0
    for size, cached, selection in itertools.product(
        (0, 1, 19, 20, 21, 41),
        (None, 0, 3, 7),
        (-2147483648, -2147483647, -3, 0, 10, 20, 40, 99),
    ):
        state = state_for(image, size, cached, selection)
        check_case(
            machines,
            image,
            state,
            (TITLE, ENTRIES),
            (0x2000, 0),
            f"selection {size, cached, selection}",
        )
        count += 1
    schedules = (
        [0x4000, 0],
        [0x12000, 0x10000],
        [0, 0x6000, 0, 0x2000, 1, 2, 0],
        [0x40, 0x10, 0x40, 0x2000, 0],
        [0x40] * 40 + [0x2000, 0],
        [0x40] * 20 + [0x10] * 20 + [0x2000, 0],
        [0x40] * 35 + [0x20, 0x2000, 0],
        [0x8000, 0, 0x40, 0, 0x2000, 0],
        [0x20, 0, 0x20, 0, 0x80, 0, 0x10, 0, 0x2000, 0],
        [0x80, 0, 0x10, 0, 0x40, 0, 0x2000, 0],
    )
    for entries, size, schedule in itertools.product(
        (0, ENTRIES), (0, 1, 41), schedules
    ):
        check_case(
            machines,
            image,
            state_for(image, size),
            (TITLE, entries),
            schedule,
            f"pad {entries, size, schedule}",
        )
        count += 1
    for next_title in (-2147483648, -9, -2, -1, 0, 7, 8, 9, 2147483647):
        check_case(
            machines,
            image,
            state_for(image, next_title=next_title),
            (TITLE, ENTRIES),
            (0x2000, 0),
            f"cache cursor {next_title}",
        )
        count += 1
    for title in (b"", b"a", b"seven77", b"eight888", b"eight888suffix", b"nine99999"):
        check_case(
            machines,
            image,
            state_for(image, title=title),
            (TITLE, ENTRIES),
            (0x2000, 0),
            f"title length {len(title)}",
        )
        count += 1
    for title in (TITLES + 24, TEXT):
        state = state_for(image, cached=3, selection=2)
        check_case(
            machines,
            image,
            state,
            (title, ENTRIES),
            (0x2000, 0),
            f"aliased title {title:#x}",
        )
        count += 1
    for offset in (-1, 1):
        state = state_for(image)
        patch(state, TITLES - 1, bytes(range(33, 98)) + b"\0")
        check_case(
            machines,
            image,
            state,
            (TITLES + offset, ENTRIES),
            (0x2000, 0),
            f"overlapping title copy {offset}",
        )
        count += 1
    mutations = (
        {("print", 1): [(ENTRIES + 12, bytes(4))]},
        {("present", 0): [(TITLE, b"changed-title\0")]},
        {("present", 1): [(ENTRIES, struct.pack("<i", -1234567))]},
        {("compare", 0): [(TITLES, b"route-ed"), (SELECTIONS, struct.pack("<i", 2))]},
        {("copy", 0): [(TITLE, b"new\0")]},
        {("pad", 1): [(NEXT, struct.pack("<i", 7))]},
        {("present", 0): [(TITLES + 48, b"route-ed")]},
    )
    for change in mutations:
        check_case(
            machines,
            image,
            state_for(image),
            (TITLE, ENTRIES),
            (0x2000, 0),
            f"live mutation {change}",
            change,
        )
        count += 1
    state = state_for(image, 41)
    for index in range(20):
        patch(
            state,
            TITLE,
            f"menu-{index % 12:03}-long\0".encode(),
            machines if index else (),
        )
        check_case(
            machines,
            image,
            state,
            (TITLE, ENTRIES),
            (0x20, 0, 0x40, 0, 0x2000, 0),
            f"carried menu {index}",
            fresh=index == 0,
        )
    print(
        f"Debug menu: {count} transition/cache/alias cases and 20 carried menus pass retail/rebuilt/independent draft; actual strncmp/strncpy, rendered text arguments, live data, full guarded state and ABI; font/presentation/pad/VSync supplied"
    )


if __name__ == "__main__":
    check()
