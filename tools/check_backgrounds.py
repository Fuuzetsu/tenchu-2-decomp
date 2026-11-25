#!/usr/bin/env python3
"""Check background cells, allocator ownership, drawing dispatch and disposal.

Reuses the guarded-memory/ABI and allocator fixture machinery. Allocation/free
and SDK texture-page/CLUT helpers execute; GsSortBg is a submission boundary.
No GPU pixels, disc assets or ordinary-play evidence are claimed.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_graphics import get, put
from check_map_models import owned
from check_memory import ALLOCATE, BASE, LAST_ALLOCATION, RELEASE, expect_layout
from check_memory import MAIN_SYMBOLS as MEMORY_SYMBOLS
from check_model_draw import CURRENT_OT
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

CREATE, DRAW, FREE = 0x8001798C, 0x80017CB0, 0x80017CD8
PAGE, CLUT, SORT, FATAL, MESSAGE = (
    0x8006F2B0,
    0x8006F2F0,
    0x80070DB0,
    0x80014ACC,
    0x80012000,
)
CODE, MEMORY_C, SOURCE, OT = 0x80190000, 0x801A0000, 0x80120000, 0x80130000
PREFIX_WORDS, CAPACITY = 62, 8192
HEAP = BASE + (PREFIX_WORDS + 2) * 4
BACKGROUND, MAP = HEAP + 8, HEAP + 52


MAIN_SYMBOLS = {
    **MEMORY_SYMBOLS,
    "CreateBackground": CREATE,
    "DrawBackground": DRAW,
    "FreeBackground": FREE,
    "GetTPage": PAGE,
    "GetClut": CLUT,
    "GsSortBg": SORT,
    "SystemOut": FATAL,
    "OutOfMemoryMessage": MESSAGE,
    "MemoryBase": BASE,
    "BackgroundHeap": HEAP,
    "BackgroundBuffer": BACKGROUND,
    "BackgroundMap": MAP,
    "LastAllocation": LAST_ALLOCATION,
    "CurrentOrderingTable": CURRENT_OT,
    "valloc": ALLOCATE,
    "vfree": RELEASE,
}


class AllocationFailure(Exception):
    pass


def value(expected, address, fmt="<I"):
    return struct.unpack(fmt, peek(expected, address, struct.calcsize(fmt)))[0]


class BackgroundMachine(ThinkingMachine):
    def __init__(
        self, image, routes=(), *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()
    ):
        super().__init__(image, gp=gp)
        self.symbols = symbols
        self.routes = dict(routes)
        for address, data, entries in sources:
            self.load_source(address, data, entries)
            self.routes.update((entry, address + offset) for entry, offset in entries)
        self.canonical = {target: entry for entry, target in self.routes.items()}
        self.events, self.counts, self.changes = [], {}, {}
        for entry in self.routes:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        for entry in (
            symbols["valloc"],
            symbols["vfree"],
            symbols["GetTPage"],
            symbols["GetClut"],
            symbols["GsSortBg"],
            symbols["SystemOut"],
        ):
            at = self.routes.get(entry, entry)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def call(self, entry, *args, instruction_limit=100000):
        symbols = self.symbols
        return super().call(
            entry,
            *args,
            instruction_limit=1000000
            if entry == symbols["CreateBackground"]
            else instruction_limit,
        )

    def observe(self, cpu, address, size, data):
        symbols = self.symbols
        entry = self.canonical.get(address, address)
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        name = {
            symbols["valloc"]: "allocate",
            symbols["vfree"]: "free",
            symbols["GetTPage"]: "page",
            symbols["GetClut"]: "clut",
            symbols["GsSortBg"]: "sort",
            symbols["SystemOut"]: "fatal",
        }[entry]
        if entry == symbols["GsSortBg"]:
            event = (name, *args[:3], get(self, args[0], 36))
        else:
            count = (
                4
                if entry == symbols["GetTPage"]
                else 2
                if entry == symbols["GetClut"]
                else 1
            )
            event = (name, *args[:count])
        self.events.append(event)
        key = (name, self.counts.get(name, 0))
        self.counts[name] = key[1] + 1
        for at, changed in self.changes.get(key, ()):
            put(self, at, changed)
        if entry == symbols["SystemOut"]:
            raise AllocationFailure(args[0])
        if entry == symbols["GsSortBg"]:
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedBackground:
    symbols = MAIN_SYMBOLS

    def __init__(self, machines, image, capacity, symbols=MAIN_SYMBOLS):
        self.symbols = symbols
        self.memory = owned(
            (),
            (
                (
                    symbols["MemoryBase"] - 8,
                    symbols["BackgroundHeap"]
                    - symbols["MemoryBase"]
                    + (CAPACITY + 2) * 4
                    + 16,
                ),
                (SOURCE - 8, 44),
                (symbols["LastAllocation"] - 8, 20),
                (symbols["CurrentOrderingTable"] - 8, 20),
            ),
        )
        self.blocks = [
            [symbols["MemoryBase"], PREFIX_WORDS, True],
            [symbols["BackgroundHeap"], capacity, False],
        ]
        self.events, self.counts, self.changes = [], {}, {}
        self.header(0)
        self.header(1)
        word(self.memory, symbols["LastAllocation"], symbols["MemoryBase"] + 8)
        word(self.memory, symbols["CurrentOrderingTable"], OT)
        patch(self.memory, SOURCE, image)
        for machine in machines:
            for at, data in self.memory.items():
                put(machine, at, bytes(data))

    def header(self, index):
        at, words, used = self.blocks[index]
        following = self.blocks[index + 1][0] if index + 1 < len(self.blocks) else 0
        patch(self.memory, at, struct.pack("<2I", following, words | (int(used) << 31)))

    def event(self, name, *args):
        self.events.append(
            (name, *(arg & 0xFFFFFFFF if isinstance(arg, int) else arg for arg in args))
        )
        key = (name, self.counts.get(name, 0))
        self.counts[name] = key[1] + 1
        for at, data in self.changes.get(key, ()):
            patch(self.memory, at, data)

    def allocate(self, size):
        symbols = self.symbols
        size &= 0xFFFFFFFF
        self.event("allocate", size)
        words = (size + 3) // 4
        for i, (at, available, used) in enumerate(self.blocks):
            if used or words > available:
                continue
            if available - words >= 5:
                self.blocks[i][1] = words
                self.blocks.insert(
                    i + 1, [at + (words + 2) * 4, available - words - 2, False]
                )
                self.header(i + 1)
            self.blocks[i][2] = True
            self.header(i)
            word(self.memory, symbols["LastAllocation"], at + 8)
            return at + 8
        self.event("fatal", symbols["OutOfMemoryMessage"])
        raise AllocationFailure(symbols["OutOfMemoryMessage"])

    def release(self, pointer):
        self.event("free", pointer)
        for i, (at, words, _) in enumerate(self.blocks):
            if at + 8 != pointer:
                continue
            self.blocks[i][2] = False
            self.header(i)
            if i and not self.blocks[i - 1][2]:
                self.blocks[i - 1][1] += words + 2
                self.blocks.pop(i)
                i -= 1
                self.header(i)
            if i + 1 < len(self.blocks) and not self.blocks[i + 1][2]:
                self.blocks[i][1] += self.blocks[i + 1][1] + 2
                self.blocks.pop(i + 1)
                self.header(i)
            break

    def create(self):
        m = self.memory
        background = self.allocate(36)
        mode = value(m, SOURCE)
        width = short(value(m, SOURCE + 8, "<H") << ((2 - mode) & 31))
        height = value(m, SOURCE + 10, "<h")
        word(m, background, (mode << 24) | 0x08000000)
        patch(m, background + 4, struct.pack("<6h", 0, 0, width, height, 0, 0))
        patch(m, background + 16, b"\x80\x80\x80")
        patch(
            m,
            background + 24,
            struct.pack("<4hi", divide(width, 2), divide(height, 2), 4096, 4096, 0),
        )
        map_address = self.allocate(16)
        word(m, background + 20, map_address)
        patch(m, map_address, bytes((16, 16)))
        half(m, map_address + 2, divide(value(m, background + 8, "<h"), 16))
        half(m, map_address + 4, divide(value(m, background + 10, "<h"), 16))
        count = short(value(m, map_address + 2, "<H") * value(m, map_address + 4, "<H"))
        cells = self.allocate(count * 8)
        word(m, value(m, background + 20) + 8, cells)
        indices = self.allocate(count * 2)
        word(m, value(m, background + 20) + 12, indices)
        y = 0
        while y < value(m, value(m, background + 20) + 4, "<H"):
            x = 0
            while x < value(m, value(m, background + 20) + 2, "<H"):
                at = value(m, background + 20)
                index = short(y * value(m, at + 2, "<H") + x)
                cell = value(m, at + 8) + index * 8
                half(m, value(m, at + 12) + index * 2, index)
                at, mode = value(m, background + 20), value(m, SOURCE)
                shift = (2 - mode) & 31
                px = short(
                    value(m, SOURCE + 4, "<h") + x * (value(m, at, "<B") >> shift)
                )
                py = short(value(m, SOURCE + 6, "<h") + y * value(m, at + 1, "<B"))
                patch(
                    m,
                    cell,
                    bytes(((px << shift) & (255 >> (mode & 31)) & 255, py & 255)),
                )
                self.event("page", mode, 0, px, py)
                page = (
                    ((mode & 3) << 7)
                    | ((px & 1023) >> 6)
                    | ((py & 256) >> 4)
                    | ((py & 512) << 2)
                )
                half(m, cell + 6, page)
                cx, cy = value(m, SOURCE + 16, "<h"), value(m, SOURCE + 18, "<h")
                self.event("clut", cx, cy)
                half(m, cell + 2, (cy << 6) | ((cx >> 4) & 63))
                half(m, cell + 4, 0)
                x = short(x + 1)
            y = short(y + 1)
        return background

    def draw(self, background, priority):
        symbols = self.symbols
        self.event(
            "sort",
            background,
            value(self.memory, symbols["CurrentOrderingTable"]),
            priority & 65535,
            peek(self.memory, background, 36),
        )

    def free(self, background):
        m = self.memory
        self.release(value(m, value(m, background + 20) + 8))
        self.release(value(m, value(m, background + 20) + 12))
        self.release(value(m, background + 20))
        self.release(background)


def execute(machines, expected, entry, *args, changes=None):
    symbols = expected.symbols
    expected.events, expected.counts, expected.changes = [], {}, changes or {}
    failed, result = False, None
    try:
        if entry == symbols["CreateBackground"]:
            result = expected.create()
        elif entry == symbols["DrawBackground"]:
            expected.draw(*args)
        else:
            expected.free(*args)
    except AllocationFailure:
        failed = True
    for machine in machines:
        machine.events, machine.counts, machine.changes = [], {}, expected.changes
        try:
            actual = machine.checked_call(entry, *args) & 0xFFFFFFFF
            if failed or (result is not None and actual != result):
                raise ValueError("background allocation result differs")
        except AllocationFailure as failure:
            if not failed or failure.args != (symbols["OutOfMemoryMessage"],):
                raise ValueError(
                    "unexpected background allocation failure"
                ) from failure
        if machine.events != expected.events:
            first = next(
                (
                    i
                    for i, (a, b) in enumerate(zip(machine.events, expected.events))
                    if a != b
                ),
                min(len(machine.events), len(expected.events)),
            )
            raise ValueError(
                f"background call order differs at {first}: {machine.events[first : first + 2]} != {expected.events[first : first + 2]}"
            )
        expect_layout(
            machine,
            [(words, used) for _, words, used in expected.blocks],
            symbols=symbols,
        )
    verify(machines, expected.memory)
    return result, failed


def image(mode=0, x=63, y=255, width=80, height=48, cx=-1, cy=511):
    return struct.pack(
        "<IhhHHIhhHHI", mode, x, y, width, height, 0x80111110, cx, cy, 16, 1, 0x80122220
    )


def lifecycle(
    machines,
    descriptor,
    *,
    capacity=CAPACITY,
    symbols=MAIN_SYMBOLS,
    changes=None,
    priority=0x12345678,
    free_changes=None,
):
    expected = ExpectedBackground(machines, descriptor, capacity, symbols=symbols)
    background, failed = execute(
        machines, expected, symbols["CreateBackground"], SOURCE, changes=changes
    )
    if not failed:
        execute(machines, expected, symbols["DrawBackground"], background, priority)
        if free_changes is not None:
            free_changes(expected, machines)
        execute(
            machines,
            expected,
            symbols["FreeBackground"],
            background,
            changes=expected.changes if free_changes else None,
        )
    return failed


def check(machines, symbols=MAIN_SYMBOLS):
    passed = failed = 0
    for mode, parameters in itertools.product(
        (0, 1, 2, 3, 31, 32, 0x80000001, 0xFFFFFFFF),
        (
            (0, 0, 0, 0),
            (63, 255, 1, 1),
            (64, 256, 5, 17),
            (1023, 511, 80, 240),
            (-32768, 32767, 33, 33),
            (32767, -32768, 65535, 1),
        ),
    ):
        failed += lifecycle(machines, image(mode, *parameters), symbols=symbols)
        passed += 1
    for parameters in (
        (2, 0, 0, 32767, 16),
        (2, 0, 0, 16, 32767),
        (2, 0, 0, 32768, 16),
        (2, 0, 0, 65520, 16),
        (2, 0, 0, 16, 65520),
        (2, 0, 0, 4096, 2048),
    ):
        failed += lifecycle(machines, image(*parameters), symbols=symbols)
        passed += 1
    for capacity in (8, 9, 16, 22, 24, 25, 32):
        failed += lifecycle(
            machines, image(2, width=16, height=16), capacity=capacity, symbols=symbols
        )
        passed += 1
    print(
        f"Background resources: {passed} construction/draw/disposal cases pass, including {failed} fatal allocation boundaries",
        flush=True,
    )

    for priority in (
        -2147483648,
        -32769,
        -32768,
        -1,
        0,
        1,
        32767,
        65535,
        65536,
        2147483647,
    ):
        lifecycle(
            machines, image(2, width=16, height=16), priority=priority, symbols=symbols
        )
    print(
        "Background drawing: 10 signed/narrowed priority cases pass at the SDK boundary",
        flush=True,
    )

    mutations = (
        {("allocate", 0): ((SOURCE, image(1, -1, 511, 33, 35)),)},
        {
            ("allocate", 1): (
                (symbols["BackgroundBuffer"] + 8, struct.pack("<2h", 48, 32)),
            )
        },
        {("allocate", 2): ((symbols["BackgroundMap"] + 2, struct.pack("<H", 1)),)},
        {("page", 0): ((SOURCE + 16, struct.pack("<2h", -32768, 32767)),)},
        {("clut", 0): ((SOURCE, image(0x80000001, -32768, 32767, 8, 16)),)},
        {("clut", 0): ((symbols["BackgroundMap"] + 2, struct.pack("<H", 0)),)},
    )
    for changes in mutations:
        lifecycle(
            machines, image(2, width=32, height=32), changes=changes, symbols=symbols
        )

    def alternate_map(expected, machines):
        m = expected.memory
        word(
            m,
            symbols["MemoryBase"] + 8 + 12,
            value(m, symbols["BackgroundMap"] + 12),
            machines,
        )
        expected.changes = {
            ("free", 0): (
                (
                    symbols["BackgroundBuffer"] + 20,
                    struct.pack("<I", symbols["MemoryBase"] + 8),
                ),
            )
        }

    lifecycle(
        machines,
        image(2, width=16, height=16),
        free_changes=alternate_map,
        symbols=symbols,
    )
    print(
        "Background resources: 7 allocator/SDK/free boundary mutations pass with complete owned heap and globals",
        flush=True,
    )
    return passed + 17


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before background checks")
    units = {
        unit["source"]: unit
        for unit in json.loads((ROOT / "config/units.json").read_text())["game.exe"]
    }
    code, memory = (
        compile_fixture(ROOT / path, address, units[path].get("gp_externs", ()))
        for path, address in (
            ("src/game.exe/background.c", CODE),
            ("src/game.exe/memory.c", MEMORY_C),
        )
    )
    routes = (
        (CREATE, CODE),
        (DRAW, CODE + 804),
        (FREE, CODE + 844),
        (ALLOCATE, MEMORY_C),
        (RELEASE, MEMORY_C + 812),
    )
    machines = [
        BackgroundMachine(original),
        BackgroundMachine(rebuilt),
        BackgroundMachine(rebuilt, routes),
    ]
    put(machines[2], CODE, code)
    put(machines[2], MEMORY_C, memory)
    check(machines)


if __name__ == "__main__":
    main()
