#!/usr/bin/env python3
"""Check executable-launch sequencing and the nonmatching save initializer.

Launch fixtures stub the loading screen, cleanup callbacks and SDK transport.
The save fixture runs the real SDK memset and checks all saved bytes and clears.
Neither fixture launches another program or validates ordinary play.
"""

from contextlib import contextmanager
import hashlib
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import ROOT, compile_fixture
from check_geometry import Machine, memory_address
from check_memory import read, write

LAUNCH = 0x80014870
INIT_SAVE = 0x80014990
DRAFT_ADDRESS = 0x800F0000
SHOW_LOADING = 0x8001473C
VSYNC_CALLBACK = 0x8006AD50
VSYNC = 0x8006AA90
CD_FLUSH = 0x80069640
CD_INIT = 0x80066460
CD_CONTROL_B = 0x80069930
CD_READ_EXEC = 0x8006A830
STOP_CALLBACK = 0x8006ADB4
EXEC = 0x80066410
EXEC_HEADER = 0x801D0000
NAME = 0x801D0100
CALLBACK = 0x801D0200
CLEANUP = (0x801D0300, 0x801D0340, 0x801D0380)
SAVE = 0x80010000
SAVE_SIZE = 0x828
MEMSET = 0x8007FA10


def get(machine, address, size):
    return bytes(machine.cpu.mem_read(memory_address(address), size))


def put(machine, address, value):
    machine.cpu.mem_write(memory_address(address), value)


def set_cleanup_count(machine, count):
    put(machine, 0x8008E468, struct.pack("<H", count & 0xFFFF))


@contextmanager
def launch_transport(machine, mode_results, read_results, count_change):
    modes, reads = list(mode_results), list(read_results)
    calls = []

    def hook(cpu, address, size, data):
        if address not in (
            SHOW_LOADING,
            VSYNC_CALLBACK,
            VSYNC,
            CD_FLUSH,
            CD_INIT,
            CD_CONTROL_B,
            CD_READ_EXEC,
            STOP_CALLBACK,
            EXEC,
            *CLEANUP,
        ):
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        result = 1
        if address in (VSYNC, VSYNC_CALLBACK, CD_READ_EXEC):
            calls.append((address, args[0]))
        elif address == CD_CONTROL_B:
            calls.append((address, args[0], get(machine, args[1], 2), args[2]))
            assert modes, "unexpected CD mode attempt"
            result = modes.pop(0)
        elif address == EXEC:
            calls.append((address, args))
        else:
            calls.append((address,))
        if address == CD_READ_EXEC:
            assert reads, "unexpected executable read attempt"
            result = reads.pop(0)
        if address == CLEANUP[0] and count_change is not None:
            set_cleanup_count(machine, count_change)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    handle = machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook)
    try:
        yield calls
        assert not modes and not reads, "launch did not exhaust expected retries"
    finally:
        machine.cpu.hook_del(handle)


def check_launch(images):
    scenarios = [
        (0, None, (), (1,), (EXEC_HEADER,), 0),
        (-1, None, (), (1,), (EXEC_HEADER,), CALLBACK),
        (-32768, None, (), (1,), (EXEC_HEADER,), 0),
        (3, None, CLEANUP, (0, 0, 1), (0, 0, EXEC_HEADER), CALLBACK),
        (1, 3, CLEANUP, (1,), (EXEC_HEADER,), CALLBACK),
        (3, 1, CLEANUP[:1], (0, 1), (0, EXEC_HEADER), CALLBACK),
        (3, -1, CLEANUP[:1], (1,), (EXEC_HEADER,), CALLBACK),
    ]
    for image in images:
        for count, change, callbacks, modes, reads, callback in scenarios:
            machine = Machine(image)
            initial = bytes(range(60))
            name = b"\\PROGRAM.EXE;1\0"
            put(machine, EXEC_HEADER, initial)
            put(machine, NAME, name)
            write(machine, 0x8008EC50, *CLEANUP)
            set_cleanup_count(machine, count)
            with launch_transport(machine, modes, reads, change) as calls:
                machine.call(LAUNCH, NAME, callback)
            expected = [
                (SHOW_LOADING,),
                (VSYNC_CALLBACK, 0),
                (VSYNC, 10),
                *((address,) for address in callbacks),
                (CD_FLUSH,),
                (CD_INIT,),
                (VSYNC_CALLBACK, callback),
                *((CD_CONTROL_B, 14, b"\x80\0", 0) for _ in modes),
                *((CD_READ_EXEC, NAME) for _ in reads),
                (STOP_CALLBACK,),
                (VSYNC, 10),
                (EXEC, (EXEC_HEADER, 0, 0)),
            ]
            assert calls == expected, "executable-launch call order differs"
            assert get(machine, EXEC_HEADER, 60) == (
                initial[:0x20] + struct.pack("<II", 0x801FFFF0, 0) + initial[0x28:]
            ), "launch changed fields beyond EXEC's initial stack address/size"
            assert get(machine, NAME, len(name)) == name
            assert read(machine, 0x8008EC50, 3) == CLEANUP
    return len(scenarios)


def save_defaults():
    expected = bytearray(SAVE_SIZE)
    struct.pack_into("<I", expected, 0, 0x19991201)
    expected[9] = expected[15] = 1
    expected[11] = expected[12] = 127
    struct.pack_into("<I", expected, 0x820, 180)
    for hero in range(3):
        struct.pack_into("<i", expected, 0x78 + hero * 88, 59999)
        stock = bytearray(b"\xff" * 30)
        for item, count in ((1, 3), (4, 10), (5, 10), (12, 5), (15, 0)):
            stock[item] = count
        expected[0x18 + hero * 30 : 0x18 + (hero + 1) * 30] = stock
    for slot in range(96):
        struct.pack_into("<i", expected, 0x17C + slot * 16, -1)
    return expected


def check_save(original):
    draft = compile_fixture(ROOT / "nonmatching/game.exe/save_state.c", DRAFT_ADDRESS)
    expected = save_defaults()
    rng = random.Random(0x14990)
    seeds = [bytes(SAVE_SIZE), b"\xff" * SAVE_SIZE, rng.randbytes(SAVE_SIZE), expected]
    for seed in seeds:
        for address in (INIT_SAVE, DRAFT_ADDRESS):
            machine = Machine(original)
            put(machine, DRAFT_ADDRESS, draft)
            put(machine, SAVE - 16, b"\xa5" * 16 + seed + b"\x5a" * 16)
            clears = []

            def on_memset(cpu, address, size, data):
                clears.append(
                    tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
                )

            handle = machine.cpu.hook_add(
                unicorn.UC_HOOK_CODE, on_memset, begin=MEMSET, end=MEMSET
            )
            try:
                machine.call(address)
            finally:
                machine.cpu.hook_del(handle)
            assert get(machine, SAVE - 16, SAVE_SIZE + 32) == (
                b"\xa5" * 16 + expected + b"\x5a" * 16
            ), "saved-state defaults or guard bytes differ"
            assert clears == [
                (SAVE, 0, SAVE_SIZE),
                *((SAVE + 0x18 + hero * 30, 255, 30) for hero in range(3)),
            ], "saved-state clear order or stock extent differs"
    return len(seeds)


def check():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before system checks")
    launches = check_launch((original, rebuilt))
    saves = check_save(original)
    print(
        f"System: {launches} launch retry/cleanup sequences pass original/rebuilt instructions; {saves} complete save initializations pass original/nonmatching draft"
    )


if __name__ == "__main__":
    check()
