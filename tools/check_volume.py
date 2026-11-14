#!/usr/bin/env python3
"""Compare the volume-lookup C draft with retail using bounded CD fixtures.

Only CD transport is stubbed. Hashing, position conversion and the lookup itself
execute as MIPS instructions. The draft runs at a spare RAM address and is not
included in matching-build coverage or ordinary-play evidence.
"""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import random
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, ROOT, compile_c, run
from check_files import (
    CD_CONTROL,
    CD_CONTROL_B,
    CD_READ,
    CD_READ_SYNC,
    CD_READY,
    FIND_DISC,
    NAME,
)
from check_geometry import Machine
from check_memory import read, write
from disc import name_hash, open_disc, u32

CD_SEARCH = 0x80066640
DRAFT_ADDRESS = 0x800F0000
VOLUME_BASE = 1234
CACHE = 0x8008F490
CACHED_SECTORS = 0x80093490
LRU = 0x800934B0
DISC_FILE = 0x800934D8
SENTINEL = (0x12345678, 0x87654321, 0x10203040, 0x50607080)
GP_SYMBOLS = (
    "VolumeFileCount",
    "VolumeDirectoryCount",
    "VolumeCacheSlot",
    "VolumePage",
    "VolumeSector",
)


def compile_draft():
    work = ROOT / ".build/fixtures/file_disc"
    obj = compile_c(ROOT / "nonmatching/game.exe/file_disc.c", work, GP_SYMBOLS)
    script = work.with_suffix(".ld")
    script.write_text(
        "_gp = 0x8008e464;\n"
        f'INCLUDE "{ROOT / "config/game.exe.symbols.ld"}"\n'
        f'SECTIONS {{ .text {DRAFT_ADDRESS:#x} : SUBALIGN(4) {{ "{obj}"(.text) }}\n'
        " .unexpected : { *(.data .rodata .sdata .sbss .bss COMMON) }\n"
        " /DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) }\n}\n"
        'ASSERT(SIZEOF(.unexpected) == 0, "unowned draft data/BSS")\n'
    )
    elf, binary = work.with_suffix(".elf"), work.with_suffix(".bin")
    run([PREFIX + "ld", "-EL", "--orphan-handling=error", "-T", script, "-o", elf])
    run([PREFIX + "objcopy", "-O", "binary", "-j", ".text", elf, binary])
    code = binary.read_bytes()
    if len(code) > 0x10000:
        raise ValueError("draft exceeds fixture RAM reservation")
    return code


def position(sector):
    minute, remainder = divmod(sector + 150, 4500)
    second, frame = divmod(remainder, 75)
    return bytes(
        ((value // 10) << 4) | (value % 10) for value in (minute, second, frame)
    )


def sector_number(value):
    minute, second, frame = ((byte >> 4) * 10 + (byte & 15) for byte in value)
    return (minute * 60 + second) * 75 + frame - 150


@dataclass
class Volume:
    pages: list[bytes]
    names: dict[str, tuple[int, int, int, int]]


@contextmanager
def transport(machine, volume, *, ready=2, retries=False):
    calls = []
    seeks = []
    reads = []
    remaining = {
        CD_SEARCH: int(retries),
        CD_CONTROL_B: int(retries),
        CD_READ_SYNC: int(retries),
    }
    current_sector = None

    def hook(cpu, address, count, data):
        nonlocal current_sector
        if address not in (
            CD_READY,
            CD_CONTROL,
            CD_CONTROL_B,
            CD_SEARCH,
            CD_READ,
            CD_READ_SYNC,
        ):
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + index) for index in range(3))
        result = 1
        detail = None
        if address == CD_READY:
            assert args[0] == 1
            result = ready
        elif address == CD_CONTROL:
            assert args[0] == 14 and args[2] == 0
            detail = bytes(cpu.mem_read(args[1] & 0x1FFFFF, 1))
            assert detail == b"\x80"
            result = 0  # The original ignores this command's result.
        elif address == CD_SEARCH:
            detail = bytes(cpu.mem_read(args[1] & 0x1FFFFF, 22)).split(b"\0")[0]
            assert detail == b"\\TENCHU2\\VOLUME.DAT;1"
            if remaining[CD_SEARCH]:
                remaining[CD_SEARCH] -= 1
                result = 0
            else:
                record = (
                    position(VOLUME_BASE)
                    + b"\0"
                    + struct.pack("<I", len(volume.pages) * 2048)
                )
                record += b"VOLUME.DAT;1".ljust(16, b"\0")
                cpu.mem_write(args[0] & 0x1FFFFF, record)
                result = args[0]
        elif address == CD_CONTROL_B:
            assert args[0] == 0x15 and args[2] == 0
            detail = bytes(cpu.mem_read(args[1] & 0x1FFFFF, 3))
            if remaining[CD_CONTROL_B]:
                remaining[CD_CONTROL_B] -= 1
                result = 0
            else:
                current_sector = sector_number(detail)
                seeks.append(current_sector)
        elif address == CD_READ:
            assert args[0] == 1 and args[2] == 0x80
            assert current_sector is not None
            page = current_sector - VOLUME_BASE
            assert 0 <= page < len(volume.pages)
            cpu.mem_write(args[1] & 0x1FFFFF, volume.pages[page])
            reads.append((current_sector, args[1]))
        else:
            assert args[:2] == (0, 0)
            result = -1 if remaining[CD_READ_SYNC] else 0
            remaining[CD_READ_SYNC] = 0
        # Pointer arguments can refer to different stack frames in the draft.
        calls.append((address, args[0] if address != CD_SEARCH else 0, detail, result))
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    handle = machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook)
    try:
        yield calls, seeks, reads
        assert not any(remaining.values()) or ready != 2
    finally:
        machine.cpu.hook_del(handle)


def synthetic_volume():
    rng = random.Random(0x155C0)
    names = {}
    hashes = set()
    while len(names) < 1200:
        name = (
            "".join(
                rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(12)
            )
            + ".BIN"
        )
        key = name_hash(name)
        if key in hashes:
            continue
        hashes.add(key)
        names[name] = key
    rows = [("GAME\\" + name, name_hash("GAME"), key) for name, key in names.items()]
    rows += [
        ("ROOT.BIN", 0, name_hash("ROOT.BIN")),
        ("OTHER\\LAST.BIN", name_hash("OTHER"), name_hash("LAST.BIN")),
    ]
    rows.sort(key=lambda row: row[1:])
    records, directories, paths = [], [], {}
    for index, (name, directory, key) in enumerate(rows):
        if not directories or directories[-1][0] != directory:
            directories.append((directory, index))
        record = (100 + index * 3, 37 + index * 19, directory, key)
        paths[name] = record
        records.append(struct.pack("<4I", *record))
    header = struct.pack("<4I", 0xA0A28433, 0, len(records), len(directories))
    header += b"".join(struct.pack("<2I", *directory) for directory in directories)
    table = b"".join(records)
    table = table.ljust((len(table) + 2047) // 2048 * 2048, b"\0")
    return Volume(
        [header.ljust(2048, b"\0")]
        + [table[index : index + 2048] for index in range(0, len(table), 2048)],
        paths,
    )


def retail_volume(path, original):
    source = open_disc(path)["TENCHU2/VOLUME.DAT"]
    header = source.read(0, 2048)
    count, directories = u32(header, 8), u32(header, 12)
    if u32(header) != 0xA0A28433 or directories > 254 or count > 16384:
        raise ValueError("unsupported Japanese volume header")
    pages = [
        source.read(index * 2048, 2048) for index in range(1 + (count + 127) // 128)
    ]
    rows = struct.iter_unpack("<4I", b"".join(pages[1:])[: count * 16])
    identities = {(row[2], row[3]): row for row in rows}
    candidates = set()
    for value in re.findall(rb"[a-zA-Z]:\\[^\x00\r\n]{1,200}\x00", original):
        try:
            candidates.add(value[:-1].decode("ascii"))
        except UnicodeDecodeError:
            continue
    specs = json.loads((ROOT / "config/images.json").read_text())
    candidates.update(
        spec["volume_path"] for spec in specs.values() if "volume_path" in spec
    )
    names = {}
    for name in sorted(candidates):
        directory, filename = name.rsplit("\\", 1)
        key = name_hash(directory), name_hash(filename)
        if key in identities:
            names[name] = identities[key]
    if not names:
        raise ValueError("no executable resource paths found in volume")
    return Volume(pages, names)


def state(machine):
    ranges = ((0x8E4A8, 8), (0x8EA30, 16), (0x8EC90, 0x4858))
    return tuple(bytes(machine.cpu.mem_read(address, size)) for address, size in ranges)


def run_sequence(original, draft, volume, names, *, retries=False, ready=2):
    outcomes = []
    identities = {(record[2], record[3]): record for record in volume.names.values()}
    for compiled in (False, True):
        machine = Machine(original)
        if compiled:
            machine.cpu.mem_write(DRAFT_ADDRESS & 0x1FFFFF, draft)
        write(machine, 0x8008E4A8, 0, 0)
        write(machine, DISC_FILE, *SENTINEL)
        results = []
        with transport(machine, volume, retries=retries, ready=ready) as (
            calls,
            seeks,
            reads,
        ):
            for name in names:
                encoded = name.encode("ascii") + b"\0"
                machine.cpu.mem_write(NAME & 0x1FFFFF, encoded)
                old_record = read(machine, DISC_FILE, 4)
                old_page = read(machine, 0x8008EA34)[0]
                cached = read(machine, CACHED_SECTORS, 8)
                read_count = len(reads)
                result = machine.call(DRAFT_ADDRESS if compiled else FIND_DISC, NAME)
                separator = name.rfind("\\")
                directory, filename = (
                    (name[:separator], name[separator + 1 :])
                    if separator > 0
                    else ("", name)
                )
                expected = identities.get((name_hash(directory), name_hash(filename)))
                if ready != 2:
                    assert result == -1 and read(machine, DISC_FILE, 4) == old_record
                elif expected is None:
                    assert result == 0 and read(machine, DISC_FILE, 4) == old_record
                else:
                    sector, size, directory, key = expected
                    assert result == size
                    assert read(machine, DISC_FILE, 4) == (
                        sector + VOLUME_BASE,
                        size,
                        directory,
                        key,
                    )
                    page = read(machine, 0x8008EA34)[0]
                    if page == old_page or page in cached:
                        assert len(reads) == read_count
                assert (
                    bytes(machine.cpu.mem_read(NAME & 0x1FFFFF, len(encoded)))
                    == encoded
                )
                if ready == 2:
                    order = struct.unpack(
                        "<8h", machine.cpu.mem_read(LRU & 0x1FFFFF, 16)
                    )
                    assert sorted(order) == list(range(8))
                    slot = struct.unpack("<h", machine.cpu.mem_read(0x8EA38, 2))[0]
                    assert slot == order[0]
                    assert read(machine, 0x8008EA30)[0] == CACHE + slot * 2048
                    assert read(machine, CACHED_SECTORS + slot * 4) == read(
                        machine, 0x8008EA34
                    )
                results.append((result, state(machine), len(reads)))
        outcomes.append((results, calls, seeks, reads))
    if outcomes[0] != outcomes[1]:
        raise ValueError(
            "volume draft differs from original lookup/cache/transport behavior"
        )
    return len(names), len(outcomes[0][3])


def check(path=None):
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"]:
        raise ValueError("wrong GAME.EXE revision")
    draft = compile_draft()
    volume = synthetic_volume()
    names = list(volume.names)
    sequence = ["ABSENT\\FILE.BIN"]
    sequence += [
        names[index]
        for index in (
            0,
            1,
            126,
            127,
            128,
            129,
            255,
            256,
            384,
            512,
            640,
            768,
            896,
            1024,
            1152,
            1201,
            10,
            10,
            300,
            15,
        )
    ]
    sequence += [
        "GAME\\MISSING.BIN",
        "GAME\\ZZZZZZZZZZZZZZZZZZZZ.BIN",
        "ROOT.BIN",
        "root.bin",
        names[300].lower(),
        "\\ROOT.BIN",
        "game/file.bin",
        "OTHER\\LAST.BIN",
    ]
    calls, reads = run_sequence(original, draft, volume, sequence, retries=True)
    run_sequence(original, draft, volume, ["ROOT.BIN"], ready=0)
    print(
        f"Volume: {calls + 1} synthetic lookups, {reads} sector reads, retries/cache eviction/path restoration pass original/draft instructions"
    )
    if path is not None:
        volume = retail_volume(path, original)
        calls, reads = run_sequence(original, draft, volume, list(volume.names))
        print(
            f"Volume: {calls} Japanese disc resource paths, {reads} metadata-sector reads pass original/draft instructions"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--disc", type=Path, help="optional CUE/BIN/ISO/extracted disc directory"
    )
    check(parser.parse_args().disc)
