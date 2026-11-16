#!/usr/bin/env python3
"""Check complete file-pack loading, ownership and relocation against retail.

Reuses the guarded-state, allocator and ABI fixtures. File existence/data replies
are supplied; heap queries, allocation/free and packed-file lookup execute.
Optional user-disc CAB files exercise full payloads, not CD transport or play.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_backgrounds import ExpectedBackground, value
from check_effect_pool import patch, verify, word
from check_files import FIND_PACKED
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_memory import ALLOCATE, BASE, LAST_ALLOCATION, RELEASE, SIZE
from disc import File, name_hash, volume_files

LOAD_PACK, EXISTS, LOAD_FILE = 0x8001515C, 0x80014FA4, 0x80014F24
PACK_POINTER, PACK_SIZE, DISC = 0x8008E484, 0x8008E488, 0x800934D8
CODE, PACK, NAME = 0x800F0000, 0x80110000, 0x80120000
CAPACITY = 0x2EBFE
BOUNDARIES = {
    RELEASE: "free",
    SIZE: "capacity",
    ALLOCATE: "allocate",
    EXISTS: "exists",
    LOAD_FILE: "load",
}


def digest(state):
    return hashlib.sha256(b"".join(bytes(data) for data in state.values())).digest()


class PackMachine(ThinkingMachine):
    def __init__(self, image, code=()):
        super().__init__(image)
        self.code = dict(code)
        for entry, (address, binary) in self.code.items():
            put(self, address, binary)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        for entry in BOUNDARIES:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.pending = None
        self.return_hook = None

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.code[address][0])

    def boundary(self, cpu, address, size, data):
        name = BOUNDARIES[address]
        argument = cpu.reg_read(mips.UC_MIPS_REG_A0)
        state = {at: get(self, at, size) for at, size in self.regions}
        self.events.append((name, argument, digest(state)))
        occurrence = self.counts.get(name, 0)
        self.counts[name] = occurrence + 1
        for at, content in self.changes.get((name, occurrence), ()):
            put(self, at, content)
        if address == EXISTS:
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.exists & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
        elif address == LOAD_FILE:
            if self.allocate:
                if self.pending is not None:
                    raise ValueError("overlapping file-allocation replies")
                self.pending = self.payload
                resume = cpu.reg_read(mips.UC_MIPS_REG_RA)
                self.return_hook = cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.loaded, begin=resume, end=resume
                )
                cpu.reg_write(mips.UC_MIPS_REG_A0, len(self.payload))
                cpu.reg_write(mips.UC_MIPS_REG_PC, ALLOCATE)
            else:
                if self.payload is not None:
                    put(self, self.result, self.payload)
                cpu.reg_write(mips.UC_MIPS_REG_V0, self.result)
                cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def loaded(self, cpu, address, size, data):
        put(self, cpu.reg_read(mips.UC_MIPS_REG_V0), self.pending)
        self.pending = None
        cpu.hook_del(self.return_hook)
        self.return_hook = None


class ExpectedPack(ExpectedBackground):
    def __init__(self, free_words=8192, active=True, extra=()):
        self.memory = owned(
            (),
            (
                (LAST_ALLOCATION - 16, 128),
                (DISC - 16, 80),
                (BASE - 8, (CAPACITY + 2) * 4 + 16),
                (PACK - 8, 0x1010),
                (NAME - 8, 144),
                *extra,
            ),
        )
        free = BASE + 34 * 4
        self.blocks = [
            [BASE, 32, True],
            [free, free_words, False],
            [free + (free_words + 2) * 4, 16, True],
        ]
        for index in range(len(self.blocks)):
            self.header(index)
        word(self.memory, LAST_ALLOCATION, BASE + 8 if active else 0)
        word(self.memory, PACK_POINTER, BASE + 8)
        word(self.memory, PACK_SIZE, 0x12345678)
        word(self.memory, DISC + 4, 64)
        patch(self.memory, NAME, b"GAME\\OWNED.CAB\0")
        self.events, self.counts, self.changes = [], {}, {}

    def event(self, name, argument):
        self.events.append((name, argument & 0xFFFFFFFF, digest(self.memory)))
        occurrence = self.counts.get(name, 0)
        self.counts[name] = occurrence + 1
        for at, data in self.changes.get((name, occurrence), ()):
            patch(self.memory, at, data)

    def load_pack(self, name, exists, payload, result, allocate):
        m = self.memory
        if name == 0 and value(m, PACK_POINTER):
            self.release(value(m, PACK_POINTER))
        word(m, PACK_POINTER, 0)
        if name in (0, 0xFFFFFFFF):
            return 0
        self.event("exists", name)
        if short(exists) == 0:
            return 0
        self.event("capacity", 0)
        largest = (
            max((words for _, words, used in self.blocks if not used), default=0) * 4
            if value(m, LAST_ALLOCATION)
            else 0
        )
        if value(m, DISC + 4) > ((largest - 0x4000) & 0xFFFFFFFF):
            return 0
        self.event("load", name)
        if allocate:
            result = self.allocate(len(payload))
        if payload is not None:
            patch(m, result, payload)
        reported_size = value(m, DISC + 4)
        count = signed(value(m, result))
        word(m, PACK_POINTER, result)
        word(m, PACK_SIZE, reported_size)
        index = 0
        while index < count:
            entry = result + 4 + index * 12
            word(m, entry, value(m, entry) + result + 4)
            index += 1
            count = signed(value(m, result))
        return value(m, value(m, PACK_POINTER), "<h")


def execute(
    machines,
    expected,
    name=NAME,
    *,
    exists=1,
    payload=None,
    result=PACK,
    allocate=False,
    changes=None,
):
    if payload is not None:
        payload = bytes(payload)
    before = {at: bytes(data) for at, data in expected.memory.items()}
    expected.events, expected.counts, expected.changes = [], {}, changes or {}
    wanted = expected.load_pack(name, exists, payload, result, allocate)
    for machine in machines:
        for at, data in before.items():
            put(machine, at, data)
        machine.regions = [(at, len(data)) for at, data in before.items()]
        machine.events, machine.counts, machine.changes = [], {}, changes or {}
        machine.exists, machine.payload = exists, payload
        machine.result, machine.allocate = result, allocate
        actual = machine.checked_call(LOAD_PACK, name)
        if actual != wanted or machine.events != expected.events:
            raise ValueError(
                f"pack return/call snapshots differ: {actual} != {wanted}; "
                f"{machine.events} != {expected.events}"
            )
        if machine.pending is not None or machine.return_hook is not None:
            raise ValueError("file allocation did not return")
    verify(machines, expected.memory)


def sample_pack(count=3):
    data = bytearray((i * 31 + 7) & 255 for i in range(512))
    struct.pack_into("<I", data, 0, count & 0xFFFFFFFF)
    for index, (directory, name) in enumerate(
        (("", "ROOT.BIN"), ("GAME", "ONE.BIN"), ("GAME\\SUB", "TWO.BIN"))
    ):
        struct.pack_into(
            "<III",
            data,
            4 + index * 12,
            0x100 + index * 64 - 4,
            name_hash(directory),
            name_hash(name),
        )
    return bytes(data)


def checks(machines):
    count = 0
    payload = sample_pack()
    for name, old in itertools.product((0, 0xFFFFFFFF), (0, BASE + 8, BASE + 12, PACK)):
        expected = ExpectedPack()
        word(expected.memory, PACK_POINTER, old)
        execute(machines, expected, name)
        count += 1
    for exists, old in itertools.product((0, 0x10000, -65536), (0, BASE + 8)):
        expected = ExpectedPack()
        word(expected.memory, PACK_POINTER, old)
        execute(machines, expected, exists=exists, payload=payload)
        count += 1
    for free_words in (0, 1, 4095, 4096, 4097, 8192):
        available = (free_words * 4 - 0x4000) & 0xFFFFFFFF
        for size in sorted({0, 1, available, (available + 1) & 0xFFFFFFFF, 0xFFFFFFFF}):
            expected = ExpectedPack(free_words)
            word(expected.memory, DISC + 4, size)
            execute(machines, expected, payload=payload)
            count += 1
    for entries in (0, 1, 2, 3, 32, -1, -65535, -32768, -2147483648):
        expected = ExpectedPack()
        execute(machines, expected, payload=sample_pack(entries))
        count += 1
    for exists in (1, -1, 32768, 65535, 65537):
        expected = ExpectedPack(active=False)
        execute(machines, expected, exists=exists, payload=payload)
        count += 1
    for offsets in ((0, -4, 0xFFFFFFFF), (0x7FFFFFFF, 0x80000000, -PACK - 4)):
        expected = ExpectedPack()
        data = bytearray(payload)
        for index, offset in enumerate(offsets):
            struct.pack_into("<I", data, 4 + index * 12, offset & 0xFFFFFFFF)
        execute(machines, expected, payload=data)
        count += 1
    for boundary, at, replacement, exists in (
        ("exists", PACK_POINTER, PACK + 128, 0),
        ("capacity", PACK_POINTER, PACK + 128, 1),
        ("capacity", DISC + 4, 0xFFFFFFFF, 1),
        ("load", DISC + 4, 12345, 1),
        ("load", PACK_POINTER, PACK + 128, 1),
        ("free", PACK_POINTER, PACK, 1),
    ):
        expected = ExpectedPack()
        changes = {(boundary, 0): [(at, struct.pack("<I", replacement))]}
        execute(
            machines,
            expected,
            0 if boundary == "free" else NAME,
            exists=exists,
            payload=payload,
            changes=changes,
        )
        count += 1
    for result in (PACK_POINTER, PACK_POINTER - 4):
        redirected = (2 * result + 4) & 0xFFFFFFFF
        expected = ExpectedPack(extra=((redirected - 8, 20),))
        word(expected.memory, redirected, 0x12349876)
        execute(machines, expected, result=result, payload=sample_pack(1)[:16])
        count += 1
    return count


def lifecycle(machines):
    expected = ExpectedPack()
    payload = sample_pack()
    changes = {("exists", 0): [(DISC + 4, struct.pack("<I", len(payload)))]}
    count = 0
    for name, allocate in (
        (NAME, True),
        (NAME, True),
        (0xFFFFFFFF, False),
        (0, False),
        (NAME, True),
        (0, False),
        (0, False),
    ):
        execute(
            machines,
            expected,
            name,
            payload=payload if allocate else None,
            allocate=allocate,
            changes=changes,
        )
        count += 1
        if name != NAME:
            continue
        base = value(expected.memory, PACK_POINTER)
        for path, offset, size in (
            (b"ROOT.BIN\0", 0x100, 64),
            (b"GAME\\ONE.BIN\0", 0x140, 64),
            (b"GAME\\SUB\\TWO.BIN\0", 0x180, 128),
        ):
            patch(expected.memory, NAME, path, machines)
            word(expected.memory, DISC + 4, size)
            for machine in machines:
                if (
                    machine.checked_call(FIND_PACKED, NAME) & 0xFFFFFFFF
                    != base + offset
                ):
                    raise ValueError("loaded pack lookup returned a wrong payload")
            verify(machines, expected.memory)
            count += 1
    execute(machines, expected, payload=payload, changes=changes)
    execute(machines, expected, changes=changes)
    count += 2
    return count


def disc_checks(machines, path):
    files = volume_files(File(path))
    directories = {
        name_hash("o:\\cdimage\\game\\cab\\game"),
        name_hash("o:\\cdimage\\game\\cab\\map"),
    }
    count = 0
    for (directory, name), span in sorted(files.items()):
        if directory not in directories:
            continue
        payload = span.read(0, span.size)
        entries = struct.unpack_from("<i", payload)[0]
        if entries < 0 or 4 + entries * 12 > len(payload):
            raise ValueError("CAB directory contained a non-pack resource")
        expected = ExpectedPack(CAPACITY - 52)
        word(expected.memory, DISC + 4, len(payload))
        execute(machines, expected, payload=payload, allocate=True)
        execute(machines, expected, 0)
        count += 1
    if not count:
        raise ValueError("no JP CAB resources found")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before pack checks")
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/file_pack_load.c",
        CODE,
        ("PackedFiles", "FilePackSize"),
    )
    lookup = compile_fixture(
        ROOT / "src/game.exe/file_pack.c",
        CODE + 0x1000,
        ("PackedFiles", "FilePackSize"),
    )
    machines = [
        PackMachine(original),
        PackMachine(rebuilt),
        PackMachine(
            original,
            ((LOAD_PACK, (CODE, code)), (FIND_PACKED, (CODE + 0x1000, lookup))),
        ),
    ]
    print(
        f"File packs: {checks(machines)} ownership/gate/relocation cases and "
        f"{lifecycle(machines)} carried load/lookup/release steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.volume:
        print(
            f"JP file packs: {disc_checks(machines, args.volume)} complete CAB payloads "
            "pass allocation, relocation and release on all three builds",
            flush=True,
        )


if __name__ == "__main__":
    main()
