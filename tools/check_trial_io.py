#!/usr/bin/env python3
"""Check shared trial pad/file C against retail and independently linked code.

Reuses the main pad, hash, pack, cleanup and CD-state fixtures with verified
trial bindings. Device calls, directory lookup and allocation are supplied;
these owned transitions do not establish disc I/O or ordinary controller play.
"""

from contextlib import contextmanager
import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_files import (
    NAME,
    PACK,
    cd_poll_stubs,
    check_cleanup,
    check_hashes,
    check_packs,
    poll_cases,
)
from check_geometry import ROOT
from check_memory import read, write
import check_pad as pad
from check_pad import get, halfwords, put
from check_trial_engine import TrialMachine, bindings, independent_sources, same
from disc import name_hash

LEAVES = {
    "CdInit": 0,
    "VSyncCallback": 1,
    "LoadDiscFile": 1,
    "FindDiscFile": 1,
    "SystemOut": 1,
    "vrealloc": 2,
    "vmemoryGC": 1,
    "vfree": 1,
}


def string(machine, address):
    data = get(machine, address, 256)
    return data[: data.index(0)]


class IOMachine(TrialMachine):
    def __init__(self, image, symbols, gp, sources=None):
        self.replies = None
        self.events = []
        super().__init__(image, symbols, gp, sources)
        self.leaf_names = {symbols[name]: name for name in LEAVES}
        for address in self.leaf_names:
            if address not in self.redirects:
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
                )

    def redirect(self, cpu, address, size, data):
        if self.replies is not None and address in self.leaf_names:
            self.boundary(cpu, address, size, data)
        else:
            super().redirect(cpu, address, size, data)

    def boundary(self, cpu, address, size, data):
        if self.replies is None:
            return
        name = self.leaf_names[address]
        if not self.replies.get(name):
            raise ValueError(f"unexpected trial I/O boundary: {name}")
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(LEAVES[name]))
        payload = None
        if name in ("LoadDiscFile", "FindDiscFile", "SystemOut"):
            payload = string(self, args[0])
        self.events.append((name, args, payload))
        result = self.replies[name].pop(0)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    @contextmanager
    def supplied(self, **replies):
        self.replies = {name: list(values) for name, values in replies.items()}
        self.events = []
        try:
            yield self.events
            assert not any(self.replies.values()), self.replies
        finally:
            self.replies = None


def poll_setup(machine, state, fixed):
    symbols = machine.symbols
    put(machine, symbols["FileReadState"], halfwords(state))
    put(machine, symbols["FixedFileReadBuffer"], halfwords(fixed))
    write(machine, symbols["FileReadBuffer"], PACK)
    write(machine, symbols["FileReadSectorCount"], 2, 7)
    write(machine, symbols["DiscFile"], 456, 20)
    put(machine, PACK - 8, b"\x69" * 8 + bytes(range(128)) + b"\x96" * 8)


def poll_state(machine):
    symbols = machine.symbols
    return (
        struct.unpack("<h", get(machine, symbols["FileReadState"], 2))[0],
        read(machine, symbols["FileReadRemainingSectors"])[0],
        read(machine, symbols["FileReadBuffer"])[0],
        get(machine, symbols["FixedFileReadBuffer"], 2),
    )


def check_poll_calls(calls, symbols):
    for address, args, parameters in calls:
        if address in (
            symbols["CdDiskReady"],
            symbols["CdSync"],
            symbols["CdReadSync"],
        ):
            assert args[0] == 1
        elif address == symbols["CdControlB"]:
            assert args[0] == 14 and args[2] == 0 and parameters == b"\x80\0\0"
        elif address == symbols["CdControl"]:
            assert (args[0], args[2], parameters) in (
                (0x15, 0, b"\0\x08\x06"),
                (9, 0, None),
            )
        elif address == symbols["CdRead"]:
            assert args == (2, PACK, 0x80)


def check_poll(machines, symbols):
    cases = poll_cases(symbols)
    for state, replies, next_state, remaining in cases:
        results = []
        for machine in machines:
            poll_setup(machine, state, True)
            with cd_poll_stubs(machine, replies, symbols) as calls:
                result = machine.call("PollFileRead")
            assert result == 0
            assert poll_state(machine) == (next_state, remaining, PACK, halfwords(1))
            check_poll_calls(calls, symbols)
            results.append((result, poll_state(machine), calls))
        same(results, (state, replies))

    # Carry the original retry/seek/read/completion state without resetting it.
    steps = [
        ({"CdDiskReady": [0]}, 0, 7),
        ({"CdDiskReady": [2], "CdControlB": [0, 1], "CdControl": [1]}, 1, 7),
        ({"CdSync": [0]}, 1, 7),
        ({"CdSync": [5]}, 0, 7),
        ({"CdDiskReady": [2], "CdControlB": [1], "CdControl": [1]}, 1, 7),
        ({"CdSync": [2], "CdRead": [1]}, 2, 7),
        ({"CdReadSync": [1]}, 2, 1),
        ({"CdReadSync": [-1]}, 0, 0xFFFFFFFF),
        ({"CdDiskReady": [2], "CdControlB": [1], "CdControl": [1]}, 1, 0xFFFFFFFF),
        ({"CdSync": [2], "CdRead": [1]}, 2, 0xFFFFFFFF),
        ({"CdReadSync": [0], "CdControl": [1]}, -1, 0),
        ({}, -1, 0),
    ]
    for fixed in (False, True):
        for machine in machines:
            poll_setup(machine, 0, fixed)
        for index, (replies, next_state, remaining) in enumerate(steps):
            results = []
            complete = index == len(steps) - 2
            buffer = PACK if fixed or index < len(steps) - 2 else PACK + 64
            for machine in machines:
                allocation = (
                    {"vrealloc": [PACK + 32], "vmemoryGC": [PACK + 64]}
                    if complete and not fixed
                    else {}
                )
                device = {symbols[name]: values for name, values in replies.items()}
                # CD mode is handled by the same boundary as the other device calls.
                with (
                    machine.supplied(**allocation),
                    cd_poll_stubs(machine, device, symbols) as calls,
                ):
                    result = machine.call("PollFileRead") & 0xFFFFFFFF
                assert result == (buffer if complete else 0)
                assert poll_state(machine) == (
                    next_state,
                    remaining,
                    buffer,
                    halfwords(fixed if index < len(steps) - 2 else 0),
                )
                expected = (
                    [
                        ("vrealloc", (PACK, 20), None),
                        ("vmemoryGC", (PACK + 32,), None),
                    ]
                    if complete and not fixed
                    else []
                )
                assert machine.events == expected
                assert get(machine, PACK - 8, 144) == (
                    b"\x69" * 8 + bytes(range(128)) + b"\x96" * 8
                )
                check_poll_calls(calls, symbols)
                # Stack addresses may move with the independently linked source.
                events = [(address, args[0], data) for address, args, data in calls]
                results.append((result, poll_state(machine), events, machine.events))
            same(results, (fixed, index))
    return len(cases) + len(steps) * 2


def check_bundles(machines):
    rows = [(0, ()), (1, (0xFFFFFFFC,)), (3, (0, 16, 0xFFFFFFFC))]
    rows += [(0x80000000, (17,)), (0xFFFFFFFF, (0, 16))]
    for count, entries in rows:
        expected_entries = (
            entries
            if count & 0x80000000
            else tuple((entry + PACK + 4) & 0xFFFFFFFF for entry in entries)
        )
        expected = (count | 0x80000000, *expected_entries)
        for machine in machines:
            put(machine, PACK - 8, b"\x69" * 8 + b"\x5a" * 32 + b"\x96" * 8)
            write(machine, PACK, count, *entries)
            before = get(machine, PACK - 8, 48)
            for _ in range(2):
                assert machine.call("RelocatePointerBundle", PACK) & 0xFFFFFFFF == PACK
                assert read(machine, PACK, len(expected)) == expected
                after = get(machine, PACK - 8, 48)
                assert after[:8] == before[:8]
                assert after[8 + len(expected) * 4 :] == before[8 + len(expected) * 4 :]
    counts = (0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF)
    for count in counts:
        for machine in machines:
            write(machine, PACK, count)
            replies = {"vfree": [0]} if count & 0x80000000 else {}
            with machine.supplied(**replies) as calls:
                assert machine.call("FreePointerBundle", PACK) == 0
            assert calls == ([("vfree", (PACK,), None)] if replies else [])
            assert read(machine, PACK) == (count,)
    return len(rows) + len(counts)


def check_loads(machines, symbols):
    directories = (-32768, -1, 0, 1, 32767, 32768, 65535)
    for directory in directories:
        for machine in machines:
            write(machine, symbols["FileVSyncCallback"], 0x80011000)
            put(machine, symbols["FileDirectory"], b"\x5a" * 4)
            with (
                machine.supplied(CdInit=[1]) as calls,
                cd_poll_stubs(machine, {symbols["CdControlB"]: [0]}, symbols) as device,
            ):
                machine.call("InitFileSystem", directory)
            assert read(machine, symbols["FileVSyncCallback"]) == (0,)
            assert (
                get(machine, symbols["FileDirectory"], 4)
                == halfwords(directory) + b"ZZ"
            )
            assert calls == [("CdInit", (), None)]
            assert len(device) == 1
            assert device[0][1][0] == 14 and device[0][1][2] == 0
            assert device[0][2][:2] == b"\x80\0"

    for packed, reply in (
        (True, 0),
        (False, PACK + 0x200),
        (False, 0),
        (False, 0xFFFFFFFF),
    ):
        results = []
        for machine in machines:
            put(machine, NAME, b"root.bin\0")
            write(machine, PACK, 1, PACK + 0x100, 0, name_hash("ROOT.BIN"))
            write(machine, symbols["PackedFiles"], PACK if packed else 0, 0x160)
            write(machine, symbols["FileVSyncCallback"], 0x80011000)
            replies = (
                {} if packed else {"VSyncCallback": [0, 0], "LoadDiscFile": [reply]}
            )
            if not packed and not reply:
                replies["SystemOut"] = [0]
            with machine.supplied(**replies) as calls:
                result = machine.call("LoadFile", NAME) & 0xFFFFFFFF
            assert result == (PACK + 0x100 if packed else reply)
            expected = (
                []
                if packed
                else [
                    ("VSyncCallback", (0x80011000,), None),
                    ("LoadDiscFile", (NAME,), b"root.bin"),
                    ("VSyncCallback", (0,), None),
                ]
            )
            if not packed and not reply:
                message = string(machine, symbols["MissingFileFormat"]) % b"root.bin"
                assert calls[-1][0] == "SystemOut" and calls[-1][2] == message
                calls = calls[:-1]
            assert calls == expected
            assert get(machine, NAME, 9) == b"root.bin\0"
            results.append((result, calls))
        same(results, (packed, reply))

    lookup_rows = ((), (0,), (20,), (-1, 0), (-1, -2, 123), (0x7FFFFFFF,))
    for sizes in lookup_rows:
        for machine in machines:
            write(machine, symbols["PackedFiles"], 0 if sizes else PACK)
            with machine.supplied(
                **({"FindDiscFile": sizes} if sizes else {})
            ) as calls:
                result = machine.call("FileExists", NAME)
            assert result == (int(sizes[-1] != 0) if sizes else 1)
            assert calls == [("FindDiscFile", (NAME,), b"root.bin")] * len(sizes)
    return len(directories) + 4 + len(lookup_rows)


def check():
    original = (ROOT / "discs/jp/trial.exe").read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("run the exact TRIAL.EXE build before I/O checks")
    symbols = bindings()
    symbols.update(
        RandomSeed=0x800CBE38,
        PadUpdateFlag=0x800838EC,
        DiscFileSize=symbols["DiscFile"] + 4,
    )
    sources = independent_sources(symbols)
    images = ((original, None), (rebuilt, None), (original, sources))

    def factory(pair):
        image, code = pair
        return IOMachine(image, symbols, int(spec["gp"], 0), code)

    machines = [factory(pair) for pair in images]
    counts = {
        "input": pad.check_inputs(machines, symbols),
        "history": pad.check_history(machines, symbols),
        "vibration": pad.check_vibration(machines, symbols),
        "pad ports": pad.check_port_reads(machines, symbols),
        "pad lifecycle": pad.check_lifecycle(images, symbols, factory),
        "hashes": check_hashes(machines, symbols),
    }
    check_packs(machines, symbols)
    check_cleanup(machines, symbols)
    counts.update(
        packs=7,
        cleanup=3,
        polls=check_poll(machines, symbols),
        bundles=check_bundles(machines),
        loads=check_loads(machines, symbols),
    )
    print(
        f"Trial I/O: {sum(counts.values())} owned cases and command recognition/injection "
        "pass retail/rebuilt/independent C ("
        + ", ".join(f"{v} {k}" for k, v in counts.items())
        + ")"
    )


if __name__ == "__main__":
    check()
