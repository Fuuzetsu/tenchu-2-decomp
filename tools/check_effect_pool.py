#!/usr/bin/env python3
"""Check effect-pool ownership, list order and exhaustion against JP instructions.

Uses the existing instruction machine; reset, allocation, registration, removal
and SDK memset execute directly. Null-record reads are explicit stopping points
for malformed/exhausted lists. This does not validate effect drawing or play.
"""

import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_geometry import ROOT, SQRT
from check_graphics import get, put

RESET, ALLOCATE, REGISTER, REMOVE = 0x8003B264, 0x8003B2BC, 0x8003B354, 0x8003B390
MEMSET = 0x8007FA10
STORAGE, CURSOR, CALLBACK, WEATHER = 0x8008EB10, 0x8008EB14, 0x8008EB24, 0x8008E91A
LIST, SLOTS = 0x800C4E10, 0x800C4F10
STRIDE, CAPACITY = 248, 64

MAIN_SYMBOLS = {
    "CreateWeaponTrail": 0x8003C848,
    "UpdateWeaponTrail": 0x8003C888,
    "DrawWeaponTrail": 0x8003C90C,
    "ResetEffects": RESET,
    "AllocateEffect": ALLOCATE,
    "RegisterEffect": REGISTER,
    "RemoveEffect": REMOVE,
    "memset": MEMSET,
    "EffectStorage": STORAGE,
    "EffectFreeCursor": CURSOR,
    "WeatherAfterUpdate": CALLBACK,
    "WeatherEnabled": WEATHER,
    "EffectList": LIST,
    "EffectFreeSlots": SLOTS,
}


class NullEffectRead(Exception):
    pass


class PoolMachine(ThinkingMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, gp=gp, sqrt_address=symbols.get("SquareRoot0", SQRT))
        self.symbols = symbols
        self.events = []
        self.redirects = {}
        for address, code, entries in sources:
            self.load_source(address, code, entries)
            for original, offset in entries:
                self.redirects[original] = address + offset
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
                )
        self.pool_entries = {
            self.redirects.get(symbols[name], symbols[name]): name
            for name in ("AllocateEffect", "RegisterEffect", "RemoveEffect", "memset")
        }
        for entry in self.pool_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe, begin=entry, end=entry
            )
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.null_read, begin=0, end=11)

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def observe(self, cpu, address, size, data):
        name = self.pool_entries[address]
        if name == "AllocateEffect":
            self.events.append(("allocate",))
        elif name == "memset":
            args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
            cursor = read(self, self.symbols["EffectFreeCursor"], "<I")[0]
            self.events.append(("clear", *args, cursor))
        else:
            self.events.append(
                (
                    "register" if name == "RegisterEffect" else "remove",
                    cpu.reg_read(mips.UC_MIPS_REG_A0),
                )
            )

    def null_read(self, cpu, access, address, size, value, data):
        raise NullEffectRead(address)


def patch(expected, address, data, machines=()):
    for base, region in expected.items():
        offset = address - base
        if 0 <= offset <= len(region) - len(data):
            region[offset : offset + len(data)] = data
            for machine in machines:
                put(machine, address, data)
            return
    raise ValueError(f"fixture patch outside owned regions: {address:#x}")


def word(expected, address, value, machines=()):
    patch(expected, address, struct.pack("<I", value & 0xFFFFFFFF), machines)


def verify(machines, expected):
    for machine in machines:
        for base, region in expected.items():
            if get(machine, base, len(region)) != region:
                raise ValueError(f"effect-pool state/guards differ at {base:#x}")


def run(machines, expected, entry, args=(), result=None, events=()):
    for machine in machines:
        machine.events.clear()
        actual = machine.checked_call(entry, *args) & 0xFFFFFFFF
        if result is not None and actual != result:
            raise ValueError(f"effect-pool result differs at {entry:#x}")
        if machine.events != list(events):
            raise ValueError(
                f"effect-pool call order differs: {machine.events} != {events}"
            )
    verify(machines, expected)


def reset(machines, pool=0x80100000, salt=19, symbols=MAIN_SYMBOLS):
    expected = {
        base: bytearray((i * 29 + salt) & 255 for i in range(size))
        for base, size in (
            (pool - 8, CAPACITY * STRIDE + 16),
            (
                symbols["EffectList"] - 8,
                symbols["EffectFreeSlots"]
                + CAPACITY * 4
                + 8
                - (symbols["EffectList"] - 8),
            ),
            (symbols["EffectStorage"] - 8, 40),
            (symbols["WeatherEnabled"] - 8, 18),
        )
    }
    word(expected, symbols["EffectStorage"], pool)
    for machine in machines:
        for base, region in expected.items():
            put(machine, base, bytes(region))
    for i in range(CAPACITY):
        word(expected, pool + i * STRIDE + 4, -1)
        word(expected, symbols["EffectFreeSlots"] + i * 4, pool + i * STRIDE)
    word(expected, symbols["EffectList"] + 8, 0)
    word(expected, symbols["EffectFreeCursor"], symbols["EffectFreeSlots"])
    word(expected, symbols["WeatherAfterUpdate"], 0)
    patch(expected, symbols["WeatherEnabled"], bytes(2))
    run(machines, expected, symbols["ResetEffects"])
    return expected


def seed_list(machines, expected, pool, priorities, order=None, symbols=MAIN_SYMBOLS):
    order = list(range(len(priorities))) if order is None else order
    active = [pool + i * STRIDE for i in order]
    word(expected, symbols["EffectList"] + 8, active[0] if active else 0, machines)
    for i, address in enumerate(active):
        patch(
            expected,
            address,
            struct.pack(
                "<iiI",
                priorities[i],
                -1234,
                active[i + 1] if i + 1 < len(active) else 0,
            ),
            machines,
        )
    word(
        expected,
        symbols["EffectFreeCursor"],
        symbols["EffectFreeSlots"] + 62 * 4,
        machines,
    )
    return active


def expect_unlink(expected, active, victim, cursor, symbols=MAIN_SYMBOLS):
    index = active.index(victim)
    predecessor = symbols["EffectList"] if index == 0 else active[index - 1]
    successor = active[index + 1] if index + 1 < len(active) else 0
    word(expected, predecessor + 8, successor)
    word(expected, symbols["EffectFreeCursor"], symbols["EffectFreeSlots"] + cursor * 4)
    word(expected, symbols["EffectFreeSlots"] + cursor * 4, victim)
    active.remove(victim)


def expect_allocate(expected, address, cursor, symbols=MAIN_SYMBOLS):
    patch(expected, address, bytes(STRIDE))
    word(expected, symbols["EffectFreeCursor"], symbols["EffectFreeSlots"] + cursor * 4)
    return ("clear", address, 0, STRIDE, symbols["EffectFreeSlots"] + cursor * 4)


def check_lifecycle(machines, symbols=MAIN_SYMBOLS):
    pool = 0x80100000
    expected = reset(machines, pool, symbols=symbols)
    active, count = [], 1
    for i in range(62):
        address = pool + i * STRIDE
        clear = expect_allocate(expected, address, i + 1, symbols)
        run(
            machines,
            expected,
            symbols["AllocateEffect"],
            result=address,
            events=[("allocate",), clear],
        )
        priority = (-2147483648, -1, 0, 1, 2, 3)[i % 6]
        if i in (17, 50):
            priority = 4 if i == 17 else 2147483647
        payload = struct.pack("<iiI", priority, i, 0xDEAD0000)
        payload += bytes((j + i * 13) & 255 for j in range(STRIDE - 12))
        patch(expected, address, payload, machines)
        word(expected, address + 8, 0)
        word(expected, (active[-1] if active else symbols["EffectList"]) + 8, address)
        run(
            machines,
            expected,
            symbols["RegisterEffect"],
            (address,),
            events=[("register", address)],
        )
        active.append(address)
        count += 2

    # A later higher-priority entry is not selected ahead of the first eligible one.
    for index in (17, 50):
        victim = pool + index * STRIDE
        expect_unlink(expected, active, victim, 61, symbols)
        clear = expect_allocate(expected, victim, 62, symbols)
        run(
            machines,
            expected,
            symbols["AllocateEffect"],
            result=victim,
            events=[("allocate",), ("remove", victim), ("allocate",), clear, clear],
        )
        word(expected, victim, 8, machines)
        word(expected, active[-1] + 8, victim)
        run(
            machines,
            expected,
            symbols["RegisterEffect"],
            (victim,),
            events=[("register", victim)],
        )
        active.append(victim)
        count += 2

    # Head, interior and tail removal retain payload/next and push in LIFO order.
    removed = [pool, pool + 34 * STRIDE, pool + 50 * STRIDE]
    for cursor, address in zip((61, 60, 59), removed):
        expect_unlink(expected, active, address, cursor, symbols)
        run(
            machines,
            expected,
            symbols["RemoveEffect"],
            (address,),
            events=[("remove", address)],
        )
        count += 1
    for missing in (removed[0], pool + 63 * STRIDE, 0, symbols["EffectList"]):
        run(
            machines,
            expected,
            symbols["RemoveEffect"],
            (missing,),
            events=[("remove", missing)],
        )
        count += 1
    for cursor, address in zip((60, 61, 62), reversed(removed)):
        clear = expect_allocate(expected, address, cursor, symbols)
        run(
            machines,
            expected,
            symbols["AllocateEffect"],
            result=address,
            events=[("allocate",), clear],
        )
        count += 1
    return count


def check_exhaustion(machines, symbols=MAIN_SYMBOLS):
    pool, count = 0x80160004, 0
    for index in (0, 1, 30, 61):
        for priority in (4, 5, 2147483647):
            expected = reset(machines, pool, symbols=symbols)
            priorities = [(-2147483648, -1, 0, 1, 2, 3)[i % 6] for i in range(62)]
            priorities[index] = priority
            if index < 61:
                priorities[index + 1] = 4
            active = seed_list(
                machines, expected, pool, priorities, list(reversed(range(62))), symbols
            )
            victim = active[index]
            expect_unlink(expected, active, victim, 61, symbols)
            clear = expect_allocate(expected, victim, 62, symbols)
            run(
                machines,
                expected,
                symbols["AllocateEffect"],
                result=victim,
                events=[("allocate",), ("remove", victim), ("allocate",), clear, clear],
            )
            count += 1

    for length in (0, 1, 62):
        expected = reset(machines, pool, symbols=symbols)
        seed_list(
            machines, expected, pool, [i % 4 for i in range(length)], symbols=symbols
        )
        for machine in machines:
            machine.events.clear()
            try:
                machine.call(symbols["AllocateEffect"])
            except NullEffectRead as failure:
                if failure.args != (0,):
                    raise ValueError("unexpected exhausted-list access") from failure
            else:
                raise ValueError("exhausted pool did not attempt a null record read")
            if machine.events != [("allocate",)]:
                raise ValueError("exhausted pool changed ownership before null read")
        verify(machines, expected)
        count += 1
    return count


def check_duplicate_registration(machines, symbols=MAIN_SYMBOLS):
    pool = 0x80100000
    for index in (0, 1, 2):
        expected = reset(machines, pool, symbols=symbols)
        active = seed_list(machines, expected, pool, [4, 5, 6], symbols=symbols)
        address = active[index]
        # Retail neither rejects nor removes an already-linked record. Registering
        # the tail creates a self-link; earlier entries cut off part of the list.
        word(expected, address + 8, 0)
        word(expected, active[-1] + 8, address)
        run(
            machines,
            expected,
            symbols["RegisterEffect"],
            (address,),
            events=[("register", address)],
        )
    return 3


def check_trail_lifecycle(machines, symbols=MAIN_SYMBOLS):
    pool = 0x80100000
    expected = reset(machines, pool, symbols=symbols)
    for _ in range(6):
        clear = expect_allocate(expected, pool, 1, symbols)
        patch(expected, pool + 12 + 0xC2, struct.pack("<h", 4))
        word(expected, symbols["EffectList"] + 8, pool)
        run(
            machines,
            expected,
            symbols["CreateWeaponTrail"],
            result=pool + 12,
            events=[("allocate",), clear, ("register", pool)],
        )
        patch(expected, pool + 12 + 0xC2, bytes(2))
        run(machines, expected, symbols["UpdateWeaponTrail"], (pool + 12, 0))
        patch(expected, pool + 12 + 0xC8, struct.pack("<h", 1))
        word(expected, symbols["EffectList"] + 8, 0)
        word(expected, symbols["EffectFreeCursor"], symbols["EffectFreeSlots"])
        run(
            machines,
            expected,
            symbols["DrawWeaponTrail"],
            (pool,),
            events=[("remove", pool)],
        )
    return 6


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before effect-pool checks")
    machines = [PoolMachine(original), PoolMachine(rebuilt)]
    for pool in (0x80100000, 0x80160004):
        for salt in (0, 19, 255):
            reset(machines, pool, salt)
    print(
        f"Effect pool: 6 reset, {check_lifecycle(machines)} lifecycle, "
        f"{check_exhaustion(machines)} exhaustion and "
        f"{check_duplicate_registration(machines)} duplicate-registration cases pass; "
        f"{check_trail_lifecycle(machines)} real trail create/finish/remove cycles pass"
    )


if __name__ == "__main__":
    main()
