#!/usr/bin/env python3
"""Check file hashes, pack lookup and read setup with bounded instruction fixtures.

CD lookup/poll calls are stubbed only for read-setup branch fixtures; no disc I/O
or ordinary-play validation is claimed. Other code runs from the checked images.
"""

from contextlib import contextmanager
import hashlib
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, Machine
from check_memory import initialize, read, write
from disc import name_hash

HASH = 0x80015508
FIND_PACKED = 0x80014FE0
BEGIN_READ = 0x800152D0
FIND_DISC = 0x800155C0
POLL_READ = 0x80015394
REGISTER_CLEANUP = 0x800146A8
PACK = 0x801E0000
NAME = 0x801E8000


def write_short(machine, address, value):
    machine.cpu.mem_write(address & 0x1FFFFF, struct.pack("<H", value & 0xFFFF))


@contextmanager
def read_setup_stubs(machine, size, final_sectors=None):
    calls = []

    def hook(cpu, address, count, data):
        if address not in (FIND_DISC, POLL_READ):
            return
        calls.append(address)
        if address == POLL_READ and final_sectors is not None:
            write(machine, 0x8008E4A0, final_sectors)
        cpu.reg_write(
            mips.UC_MIPS_REG_V0, (size if address == FIND_DISC else 0) & 0xFFFFFFFF
        )
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    handle = machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook)
    try:
        yield calls
    finally:
        machine.cpu.hook_del(handle)


def check_hashes(machines):
    rng = random.Random(0x15508)
    names = ["", "GAME", "event.bin", "GAME\\EVENT.BIN", "a" * 255]
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.\\"
    names += [
        "".join(rng.choice(alphabet) for _ in range(rng.randrange(1, 80)))
        for _ in range(200)
    ]
    for name in names:
        for machine in machines:
            machine.cpu.mem_write(NAME & 0x1FFFFF, name.encode("ascii") + b"\0")
            if machine.call(HASH, NAME) & 0xFFFFFFFF != name_hash(name):
                raise ValueError(f"filename hash differs: {name!r}")
    # Preserve the SDK's byte classification, including high-byte quirks. Do not
    # replace its result with Unicode or ASCII-only uppercasing in game logic.
    for value in range(128, 256):
        for machine in machines:
            machine.cpu.mem_write(NAME & 0x1FFFFF, bytes([value, 0]))
            upper = machine.call(0x80081080, value) & 0xFF
            expected = sum(((upper >> bit) & 1) << (bit * 4) for bit in range(8))
            if machine.call(HASH, NAME) & 0xFFFFFFFF != expected:
                raise ValueError(f"high-byte hash differs: {value:#x}")
    return len(names) + 128


def check_packs(machines):
    entries = [
        (PACK + 0x100, 0, name_hash("ROOT.BIN")),
        (PACK + 0x120, name_hash("GAME"), name_hash("EVENT.BIN")),
        (PACK + 0x144, name_hash("GAME\\SUB"), name_hash("X.BIN")),
    ]
    cases = [
        ("root.bin", PACK + 0x100, 0x20),
        ("game\\event.bin", PACK + 0x120, 0x24),
        ("GAME\\SUB\\x.bin", PACK + 0x144, 0x1C),
        ("game/event.bin", 0, 0x12345678),
        ("\\ROOT.BIN", 0, 0x12345678),
        ("GAME\\MISSING", 0, 0x12345678),
    ]
    for machine in machines:
        write(
            machine, PACK, len(entries), *(word for entry in entries for word in entry)
        )
        write(machine, 0x8008E484, PACK, 0x160)
        for name, expected_pointer, expected_size in cases:
            original = name.encode("ascii") + b"\0"
            machine.cpu.mem_write(NAME & 0x1FFFFF, original)
            write(machine, 0x800934DC, 0x12345678)
            result = machine.call(FIND_PACKED, NAME) & 0xFFFFFFFF
            if result != expected_pointer or read(machine, 0x800934DC) != (
                expected_size,
            ):
                raise ValueError(f"pack lookup differs: {name!r}")
            if bytes(machine.cpu.mem_read(NAME & 0x1FFFFF, len(original))) != original:
                raise ValueError("pack lookup did not restore the path separator")
        write(machine, 0x8008E484, 0)
        if machine.call(FIND_PACKED, 0) != 0:
            raise ValueError("absent pack must return before touching the path")


def check_read_setup(machines):
    name = b"GAME\\EVENT.BIN\0"
    for machine in machines:
        for state, size, fixed, final in [
            (0, 500, False, None),
            (-1, -1, False, None),
            (-1, 0, False, None),
            (-1, 2047, False, None),
            (-1, 2048, False, None),
            (-1, 4096, False, None),
            (-1, 2048, True, None),
            (-1, 2048, True, 0x8001),
        ]:
            initialize(machine, [(0, False)], active=False)
            machine.cpu.mem_write(NAME & 0x1FFFFF, name)
            write_short(machine, 0x8008E48C, state)
            write_short(machine, 0x8008E494, int(fixed))
            write(machine, 0x8008E490, 0x800D0610)
            write(machine, 0x8008E49C, 123, 0, 0)
            with read_setup_stubs(machine, size, final) as calls:
                result = machine.call(BEGIN_READ, NAME)
            if bytes(machine.cpu.mem_read(0x81404, len(name))) != name:
                raise ValueError("read setup must copy its name even while busy")
            if state != -1 or size <= 0:
                expected_calls = [] if state != -1 else [FIND_DISC]
                expected_result = 0 if state == -1 and size == 0 else -1
                if calls != expected_calls or result != expected_result:
                    raise ValueError("busy/missing/retry read status differs")
                if read(machine, 0x8008E49C, 3) != (123, 0, 0):
                    raise ValueError("unsuccessful read changed sector counters")
                continue
            sectors = size // 2048 + 1
            final_count = sectors if final is None else final
            signed_count = (final_count + 0x8000) % 0x10000 - 0x8000
            if calls != [FIND_DISC, POLL_READ] or result != signed_count:
                raise ValueError("read setup status/poll ordering differs")
            if read(machine, 0x8008E49C, 3) != (
                123 + sectors,
                final_count,
                final_count,
            ):
                raise ValueError("read sector counters differ")
            expected_buffer = 0x800D0610 if fixed else 0x80141008
            if read(machine, 0x8008E490) != (expected_buffer,):
                raise ValueError("read setup buffer selection differs")
            if not fixed and read(machine, expected_buffer - 4) != (
                0x80000000 | sectors * 512,
            ):
                raise ValueError("read buffer allocation size differs")


def check_cleanup(machines):
    for machine in machines:
        write_short(machine, 0x8008E468, 0)
        write(machine, 0x80010004, 0x12345678)
        machine.call(REGISTER_CLEANUP, 0x80011000)
        if read(machine, 0x8008EC50) != (0x80011000,) or read(machine, 0x800D05E0) != (
            0x12345678,
        ):
            raise ValueError("cleanup registration/seed differs")
        write(machine, 0x80010004, 0x98765432)
        machine.call(REGISTER_CLEANUP, 0x80011000)
        if read(machine, 0x800D05E0) != (0x12345678,):
            raise ValueError("duplicate cleanup registration reseeded RNG")
        machine.call(REGISTER_CLEANUP, 0x80011020)
        if read(machine, 0x8008EC50, 2) != (0x80011000, 0x80011020):
            raise ValueError("cleanup callback insertion order differs")
        if bytes(machine.cpu.mem_read(0x8E468, 2)) != b"\2\0" or read(
            machine, 0x800D05E0
        ) != (0x98765432,):
            raise ValueError("cleanup count/seed differs")


def check():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before file checks")
    machines = [Machine(original), Machine(rebuilt)]
    hashes = check_hashes(machines)
    check_packs(machines)
    check_read_setup(machines)
    check_cleanup(machines)
    print(
        f"Files: {hashes} hashes, pack lookup/path restoration, eight read-setup "
        "branches and cleanup/RNG registration pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    check()
