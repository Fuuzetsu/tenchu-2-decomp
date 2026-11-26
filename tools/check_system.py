#!/usr/bin/env python3
"""Check GAME/TRIAL handoff/diagnostics and shared GAME/TRIAL/MENU/boot defaults.

Actual cleanup registration/RNG, save clears and diagnostic-menu code execute.
Loading, arbitrary cleanup callbacks, CD/Exec, font, pad, presentation and terminal
exit remain supplied boundaries. No executable transfer or ordinary play is proved.
"""

from contextlib import contextmanager
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import ROOT, compile_fixture
from check_actor_thinking import SAVED, ThinkingMachine
import check_debug_menu as menu
from check_effect_pool import verify
from check_geometry import SOURCE_ARENA
from check_graphics import get, put
from check_trial_camera import verified_images

EXEC_HEADER, NAME, CALLBACK = 0x801D0000, 0x801D0100, 0x801D0200
CLEANUP = (0x801D0300, 0x801D0340, 0x801D0380)
SAVE, SAVE_SIZE = 0x80010000, 0x828
CODE = SOURCE_ARENA
TRANSPORT = {
    "ShowLoadingScreen": 0,
    "VSyncCallback": 1,
    "VSync": 1,
    "CdFlush": 0,
    "CdInit": 0,
    "CdControlB": 3,
    "CdReadExec": 1,
    "StopCallback": 0,
    "Exec": 3,
}


class SystemMachine(ThinkingMachine):
    def __init__(self, image, symbols, gp, sources=(), *, load=0x80012000):
        # Standalone MENU loads elsewhere; retain the shared CPU/ABI setup.
        super().__init__(image[:2048], gp=gp)
        self.cpu.mem_write(load & 0x1FFFFF, image[2048:])
        self.symbols = symbols
        self.redirects = {}
        for original, address, code in sources:
            self.load_source(address, code)
            self.redirects[original] = address
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])


def source_pack(target, symbols):
    result, address = [], CODE
    for name, source, gp, size in (
        (
            "LaunchExecutable",
            "src/game.exe/executable.c",
            ("CleanupCallbackCount",),
            288,
        ),
        ("SystemOut", "src/game.exe/system_error.c", (), 36),
        ("InitSaveState", "src/game.exe/save_state.c", (), 316),
        (
            "RegisterCleanupCallback",
            "src/game.exe/cleanup.c",
            ("CleanupCallbackCount",),
            148,
        ),
    ):
        code = compile_fixture(ROOT / source, address, gp, target=target)
        if size is not None:
            assert len(code) == size
        result.append((symbols[name], address, code))
        address = (address + len(code) + 15) & ~15
    return result


def set_count(machine, count):
    put(machine, machine.symbols["CleanupCallbackCount"], struct.pack("<h", count))


@contextmanager
def launch_transport(machine, mode_results, read_results, change=None):
    s = machine.symbols
    modes, reads, calls = list(mode_results), list(read_results), []
    boundaries = {s[name]: name for name in TRANSPORT}
    boundaries.update({address: f"cleanup{i}" for i, address in enumerate(CLEANUP)})

    def hook(cpu, address, size, data):
        name = boundaries[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        result = 1
        if name == "CdControlB":
            calls.append((name, args[0], get(machine, args[1], 2), args[2]))
            assert modes, "unexpected CD mode attempt"
            result = modes.pop(0)
            if change == "mode":
                put(machine, args[1], b"\x21\x43")
        else:
            calls.append((name, *args[: TRANSPORT.get(name, 0)]))
        if name == "CdReadExec":
            assert reads, "unexpected executable read attempt"
            result = reads.pop(0)
        if address == CLEANUP[0]:
            if isinstance(change, int):
                set_count(machine, change)
            elif change == "replace":
                put(machine, s["CleanupCallbacks"] + 4, struct.pack("<I", CLEANUP[2]))
            elif change == "register":
                cpu.reg_write(mips.UC_MIPS_REG_A0, CLEANUP[2])
                entry = s["RegisterCleanupCallback"]
                cpu.reg_write(mips.UC_MIPS_REG_PC, machine.redirects.get(entry, entry))
                return
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    handles = [
        machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=at, end=at)
        for at in boundaries
    ]
    try:
        yield calls
        assert not modes and not reads, "launch did not exhaust expected retries"
    finally:
        for handle in handles:
            machine.cpu.hook_del(handle)


def launch(machine, count, change, callbacks, modes, reads, callback):
    s = machine.symbols
    initial = bytes(range(60))
    put(machine, EXEC_HEADER - 8, b"\x69" * 8 + initial + b"\x96" * 8)
    put(machine, NAME - 8, b"\x69" * 8 + b"\\PROGRAM.EXE;1\0" + b"\x96" * 8)
    header = get(machine, EXEC_HEADER - 8, 76)
    filename = get(machine, NAME - 8, 31)
    with launch_transport(machine, modes, reads, change) as calls:
        machine.checked_call(s["LaunchExecutable"], NAME, callback)
    expected = [
        ("ShowLoadingScreen",),
        ("VSyncCallback", 0),
        ("VSync", 10),
        *((f"cleanup{i}",) for i in callbacks),
        ("CdFlush",),
        ("CdInit",),
        ("VSyncCallback", callback),
        *(
            ("CdControlB", 14, b"\x21\x43" if change == "mode" and i else b"\x80\0", 0)
            for i in range(len(modes))
        ),
        *(("CdReadExec", NAME) for _ in reads),
        ("StopCallback",),
        ("VSync", 10),
        ("Exec", EXEC_HEADER, 0, 0),
    ]
    assert calls == expected, (calls, expected)
    wanted = header[:0x28] + struct.pack("<II", 0x801FFFF0, 0) + header[0x30:]
    assert get(machine, EXEC_HEADER - 8, 76) == wanted
    assert get(machine, NAME - 8, 31) == filename
    assert struct.unpack("<h", get(machine, s["CleanupCallbackCount"], 2))[0] == count


def check_launch(factory):
    scenarios = [
        (0, None, (), (1,), (EXEC_HEADER,), 0),
        (-1, None, (), (1,), (EXEC_HEADER,), CALLBACK),
        (-32768, None, (), (1,), (EXEC_HEADER,), 0),
        (3, None, (0, 1, 2), (0, 0, 1), (0, 0, EXEC_HEADER), CALLBACK),
        (1, 3, (0, 1, 2), (1,), (EXEC_HEADER,), CALLBACK),
        (3, 1, (0,), (0, 1), (0, EXEC_HEADER), CALLBACK),
        (3, -1, (0,), (1,), (EXEC_HEADER,), CALLBACK),
        (2, "replace", (0, 2), (1,), (EXEC_HEADER,), 0),
        (0, "mode", (), (0, 1), (0, EXEC_HEADER), CALLBACK),
        (32767, 0, (0,), (1,), (EXEC_HEADER,), CALLBACK),
    ]
    for count, change, callbacks, modes, reads, callback in scenarios:
        machine = factory()
        s = machine.symbols
        table = b"\x69" * 8 + struct.pack("<3I", *CLEANUP) + b"\x96" * 8
        counter = b"\x69" * 8 + struct.pack("<h", count) + b"\x96" * 8
        put(machine, s["CleanupCallbacks"] - 8, table)
        put(machine, s["CleanupCallbackCount"] - 8, counter)
        final_count = change if isinstance(change, int) else count
        launch(machine, final_count, change, callbacks, modes, reads, callback)
        if change == "replace":
            table = table[:12] + struct.pack("<I", CLEANUP[2]) + table[16:]
        assert get(machine, s["CleanupCallbacks"] - 8, len(table)) == table
        wanted = counter[:8] + struct.pack("<h", final_count) + counter[10:]
        assert get(machine, s["CleanupCallbackCount"] - 8, len(wanted)) == wanted
    return len(scenarios)


def check_retained(factory, seed_address):
    machine = factory()
    s = machine.symbols
    table = bytearray(b"\x69" * 8 + b"\xcd" * 12 + b"\x96" * 8)
    put(machine, s["CleanupCallbacks"] - 8, bytes(table))
    put(machine, s["CleanupCallbackCount"] - 8, b"\x69" * 8 + bytes(2) + b"\x96" * 8)
    put(machine, s["BootRandomSeed"], struct.pack("<I", 0x71234567))
    registrations = []
    for callback in (CLEANUP[0], CLEANUP[1], CLEANUP[1]):
        put(machine, seed_address, struct.pack("<I", 0x12345678))
        machine.checked_call(s["RegisterCleanupCallback"], callback)
        if callback not in registrations:
            struct.pack_into("<I", table, 8 + 4 * len(registrations), callback)
            registrations.append(callback)
            expected_seed = 0x71234567
        else:
            expected_seed = 0x12345678
        assert struct.unpack("<I", get(machine, seed_address, 4))[0] == expected_seed
        assert get(machine, s["CleanupCallbacks"] - 8, len(table)) == table
    launch(machine, 3, "register", (0, 1, 2), (0, 1), (0, EXEC_HEADER), CALLBACK)
    struct.pack_into("<I", table, 16, CLEANUP[2])
    assert get(machine, s["CleanupCallbacks"] - 8, len(table)) == table
    assert struct.unpack("<I", get(machine, seed_address, 4))[0] == 0x71234567
    put(machine, seed_address, struct.pack("<I", 0x76543210))
    launch(machine, 3, "register", (0, 1, 2), (1,), (EXEC_HEADER,), 0)
    assert get(machine, s["CleanupCallbacks"] - 8, len(table)) == table
    assert struct.unpack("<I", get(machine, seed_address, 4))[0] == 0x76543210
    assert (
        get(machine, s["CleanupCallbackCount"] - 8, 18)
        == b"\x69" * 8 + b"\x03\0" + b"\x96" * 8
    )
    return {"registrations": 3, "launches": 2, "callbacks": 6}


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


def check_save(factory):
    expected = save_defaults()
    rng = random.Random(0x14990)
    seeds = [bytes(SAVE_SIZE), b"\xff" * SAVE_SIZE, rng.randbytes(SAVE_SIZE), expected]
    for seed in seeds:
        machine = factory()
        s = machine.symbols
        put(machine, SAVE - 16, b"\xa5" * 16 + seed + b"\x5a" * 16)
        clears = []

        def on_memset(cpu, address, size, data):
            clears.append(
                tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
            )

        handle = machine.cpu.hook_add(
            unicorn.UC_HOOK_CODE, on_memset, begin=s["memset"], end=s["memset"]
        )
        try:
            machine.checked_call(s["InitSaveState"])
        finally:
            machine.cpu.hook_del(handle)
        assert (
            get(machine, SAVE - 16, SAVE_SIZE + 32)
            == b"\xa5" * 16 + expected + b"\x5a" * 16
        )
        assert clears == [
            (SAVE, 0, SAVE_SIZE),
            *((SAVE + 0x18 + hero * 30, 255, 30) for hero in range(3)),
        ]
    return len(seeds)


class ExitReached(Exception):
    pass


def check_fatal(image, symbols, gp, menu_code=None, error_source=None):
    s = symbols
    scenarios = [
        (message, samples)
        for message in (0, menu.TITLE)
        for samples in ((0x2000, 0), (0x4000, 1, 0), (0, 0x40, 0, 0x2000, 0))
    ]
    for message, samples in scenarios:
        machine = menu.MenuMachine(image, menu_code, symbols=s, gp=gp)
        if error_source:
            original, address, code = error_source
            machine.load_source(address, code)

            def redirect(cpu, pc, size, data):
                cpu.reg_write(mips.UC_MIPS_REG_PC, address)

            machine.cpu.hook_add(
                unicorn.UC_HOOK_CODE, redirect, begin=original, end=original
            )
        state = menu.state_for(image, symbols=s)
        for at, data in state.items():
            put(machine, at, bytes(data))
        machine.regions = [(at, len(data)) for at, data in state.items()]
        machine.events, machine.counts, machine.changes = [], {}, {}
        machine.samples = list(samples)
        expected = menu.ExpectedMenu(image, state, samples, {}, s)
        assert expected.run(message or s["DefaultErrorTitle"], 0) == -1
        assert not expected.samples
        saved = [0x12340000 + i * 17 for i in range(len(SAVED))]
        for register, value in zip(SAVED, saved):
            machine.cpu.reg_write(register, value)
        exits = []

        def terminal(cpu, address, size, data):
            exits.append(cpu.reg_read(mips.UC_MIPS_REG_A0))
            raise ExitReached

        machine.cpu.hook_add(
            unicorn.UC_HOOK_CODE, terminal, begin=s["exit"], end=s["exit"]
        )
        try:
            machine.call(s["SystemOut"], message)
        except ExitReached:
            pass
        else:
            raise ValueError("fatal diagnostic returned without its terminal exit")
        assert (
            exits == [0] and machine.events == expected.events and not machine.samples
        )
        assert machine.cpu.reg_read(mips.UC_MIPS_REG_SP) == 0x801FF000 - 24
        assert machine.cpu.reg_read(mips.UC_MIPS_REG_GP) == gp
        assert [machine.cpu.reg_read(register) for register in SAVED] == saved
        verify([machine], state)
    return len(scenarios)


def check():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target, seed in (("game.exe", 0x800D05E0), ("trial.exe", 0x800CBE38)):
        original, rebuilt = verified_images(target, specs)
        symbols = menu.bindings(target)
        gp = int(specs[target]["gp"], 0)
        sources = source_pack(target, symbols)
        menu_code = compile_fixture(
            ROOT / "nonmatching/game.exe/debug_menu.c",
            menu.CODE,
            ("DebugMenuNextTitle",),
            target=target,
        )
        results = []
        for image, source in ((original, False), (rebuilt, False), (original, True)):

            def factory():
                return SystemMachine(image, symbols, gp, sources if source else ())

            results.append(
                dict(
                    launches=check_launch(factory),
                    retained=check_retained(factory, seed),
                    saves=check_save(factory),
                    fatal=check_fatal(
                        image,
                        symbols,
                        gp,
                        menu_code if source else None,
                        sources[1] if source else None,
                    ),
                )
            )
        assert results == [results[0]] * 3
        print(
            f"{target} system: {results[0]}; retail/rebuilt/independent C, full guarded state, live callback changes, actual registration/RNG/memset/menu; transport/font/pad/presentation/exit supplied",
            flush=True,
        )

    for target in ("menu.exe", "slps_030.40"):
        original, rebuilt = verified_images(target, specs)
        symbols = menu.bindings(target)
        gp, load = (int(specs[target][key], 0) for key in ("gp", "load"))
        code = compile_fixture(ROOT / "src/game.exe/save_state.c", CODE, target=target)
        assert len(code) == 316
        sources = [(symbols["InitSaveState"], CODE, code)]
        results = []
        for image, source in ((original, ()), (rebuilt, ()), (original, sources)):
            results.append(
                check_save(lambda: SystemMachine(image, symbols, gp, source, load=load))
            )
        assert results == [4] * 3
        print(
            f"{target} save defaults: {results[0]} guarded whole-state cases; "
            "retail/rebuilt/independent C, actual memset, clear order and ABI",
            flush=True,
        )


if __name__ == "__main__":
    check()
