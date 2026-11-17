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

from check_geometry import ROOT, Machine, memory_address
from check_memory import expect_layout, initialize, read, write
from disc import name_hash

HASH = 0x80015508
FIND_PACKED = 0x80014FE0
BEGIN_READ = 0x800152D0
FIND_DISC = 0x800155C0
POLL_READ = 0x80015394
REGISTER_CLEANUP = 0x800146A8
RELOCATE_BUNDLE = 0x80015B24
FREE_BUNDLE = 0x80015B8C
CD_READY = 0x8006A6F0
CD_CONTROL = 0x800696C0
CD_CONTROL_B = 0x80069930
CD_SYNC = 0x80069660
CD_READ = 0x8006A1B0
CD_READ_SYNC = 0x8006A34C
PACK = 0x801E0000
NAME = 0x801E8000


MAIN_SYMBOLS = {
    "HashFileName": HASH,
    "FindPackedFile": FIND_PACKED,
    "RegisterCleanupCallback": REGISTER_CLEANUP,
    "CdDiskReady": CD_READY,
    "CdControl": CD_CONTROL,
    "CdControlB": CD_CONTROL_B,
    "CdSync": CD_SYNC,
    "CdRead": CD_READ,
    "CdReadSync": CD_READ_SYNC,
    "toupper": 0x80081080,
    "PackedFiles": 0x8008E484,
    "DiscFileSize": 0x800934DC,
    "CleanupCallbackCount": 0x8008E468,
    "BootRandomSeed": 0x80010004,
    "CleanupCallbacks": 0x8008EC50,
    "RandomSeed": 0x800D05E0,
}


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


@contextmanager
def cd_poll_stubs(machine, replies, symbols=MAIN_SYMBOLS):
    pending = {address: list(values) for address, values in replies.items()}
    calls = []

    def hook(cpu, address, count, data):
        if address not in (
            symbols["CdDiskReady"],
            symbols["CdControl"],
            symbols["CdControlB"],
            symbols["CdSync"],
            symbols["CdRead"],
            symbols["CdReadSync"],
        ):
            return
        if not pending.get(address):
            raise ValueError(f"unexpected CD poll call: {address:#x}")
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        parameters = None
        if address in (symbols["CdControl"], symbols["CdControlB"]) and args[1]:
            parameters = bytes(cpu.mem_read(memory_address(args[1]), 3))
        calls.append((address, args, parameters))
        cpu.reg_write(mips.UC_MIPS_REG_V0, pending[address].pop(0) & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    handle = machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook)
    try:
        yield calls
        if any(pending.values()):
            raise ValueError("poll did not make the expected CD calls")
    finally:
        machine.cpu.hook_del(handle)


def poll_cases(symbols=MAIN_SYMBOLS):
    return [
        (-2, {}, -2, 7),
        (-1, {}, -1, 7),
        (3, {}, 3, 7),
        (0, {symbols["CdDiskReady"]: [0]}, 0, 7),
        (
            0,
            {
                symbols["CdDiskReady"]: [2],
                symbols["CdControlB"]: [0, 0, 1],
                symbols["CdControl"]: [0],
            },
            1,
            7,
        ),
        (1, {symbols["CdSync"]: [0]}, 1, 7),
        (1, {symbols["CdSync"]: [5]}, 0, 7),
        (1, {symbols["CdSync"]: [2], symbols["CdRead"]: [0]}, 0, 7),
        (1, {symbols["CdSync"]: [2], symbols["CdRead"]: [1]}, 2, 7),
        (2, {symbols["CdReadSync"]: [-1]}, 0, 0xFFFFFFFF),
        (2, {symbols["CdReadSync"]: [3]}, 2, 3),
    ]


def check_poll(machines):
    cases = poll_cases()
    for machine in machines:
        for state, replies, next_state, remaining in cases:
            write_short(machine, 0x8008E48C, state)
            write_short(machine, 0x8008E494, 1)
            write(machine, 0x8008E490, PACK)
            write(machine, 0x8008E4A0, 2, 7)
            write(machine, 0x800934D8, 456, 20)
            with cd_poll_stubs(machine, replies) as calls:
                if machine.call(POLL_READ) != 0:
                    raise ValueError("unfinished file read returned a buffer")
            current_state = struct.unpack("<h", machine.cpu.mem_read(0x8E48C, 2))[0]
            if current_state != next_state or read(machine, 0x8008E4A4) != (remaining,):
                raise ValueError("file polling state/progress differs")
            if bytes(machine.cpu.mem_read(0x8E494, 2)) != b"\1\0":
                raise ValueError("unfinished read cleared fixed-buffer ownership")
            for address, args, parameters in calls:
                if address in (CD_READY, CD_SYNC, CD_READ_SYNC) and args[0] != 1:
                    raise ValueError("poll used a blocking SDK status query")
                if address == CD_CONTROL_B and (
                    args[0] != 14 or parameters != b"\x80\0\0"
                ):
                    raise ValueError(
                        "poll did not retry the original speed-mode command"
                    )
                if address == CD_CONTROL and (
                    args[0] != 0x15 or parameters != b"\0\x08\x06"
                ):
                    raise ValueError("poll did not seek to the file's absolute sector")
                if address == CD_READ and args != (2, PACK, 0x80):
                    raise ValueError(
                        "poll did not read the requested sectors/buffer/mode"
                    )
        for fixed in (False, True):
            blocks = initialize(machine, [(32, False), (1024, True), (16, True)])
            pointer = blocks[1] + 8
            payload = bytes(range(20))
            machine.cpu.mem_write(pointer & 0x1FFFFF, payload)
            write_short(machine, 0x8008E48C, 2)
            write_short(machine, 0x8008E494, int(fixed))
            write(machine, 0x8008E490, pointer)
            write(machine, 0x8008E4A0, 2, 2)
            write(machine, 0x800934D8, 456, len(payload))
            with cd_poll_stubs(machine, {CD_READ_SYNC: [0], CD_CONTROL: [1]}) as calls:
                result = machine.call(POLL_READ) & 0xFFFFFFFF
            expected = pointer if fixed else 0x80141008
            if result != expected or read(machine, 0x8008E490) != (expected,):
                raise ValueError(
                    "read completion did not retain/compact the correct buffer"
                )
            if bytes(machine.cpu.mem_read(result & 0x1FFFFF, len(payload))) != payload:
                raise ValueError("read completion changed the payload")
            if bytes(machine.cpu.mem_read(0x8E48C, 2)) != b"\xff\xff":
                raise ValueError("completed read did not return to idle")
            if bytes(machine.cpu.mem_read(0x8E494, 2)) != b"\0\0" or read(
                machine, 0x8008E4A4
            ) != (0,):
                raise ValueError("completion did not clear fixed-buffer flag/progress")
            if calls[-1][1] != (9, 0, 0):
                raise ValueError("completion did not pause the drive")
            expect_layout(
                machine,
                [(32, False), (1024, True), (16, True)]
                if fixed
                else [(5, True), (1051, False), (16, True)],
            )
    return len(cases) + 2


def check_hashes(machines, symbols=MAIN_SYMBOLS):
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
            if machine.call(symbols["HashFileName"], NAME) & 0xFFFFFFFF != name_hash(
                name
            ):
                raise ValueError(f"filename hash differs: {name!r}")
    # Preserve the SDK's byte classification, including high-byte quirks. Do not
    # replace its result with Unicode or ASCII-only uppercasing in game logic.
    for value in range(128, 256):
        for machine in machines:
            machine.cpu.mem_write(NAME & 0x1FFFFF, bytes([value, 0]))
            upper = machine.call(symbols["toupper"], value) & 0xFF
            expected = sum(((upper >> bit) & 1) << (bit * 4) for bit in range(8))
            if machine.call(symbols["HashFileName"], NAME) & 0xFFFFFFFF != expected:
                raise ValueError(f"high-byte hash differs: {value:#x}")
    return len(names) + 128


def check_packs(machines, symbols=MAIN_SYMBOLS):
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
        write(machine, symbols["PackedFiles"], PACK, 0x160)
        for name, expected_pointer, expected_size in cases:
            original = name.encode("ascii") + b"\0"
            machine.cpu.mem_write(NAME & 0x1FFFFF, original)
            write(machine, symbols["DiscFileSize"], 0x12345678)
            result = machine.call(symbols["FindPackedFile"], NAME) & 0xFFFFFFFF
            if result != expected_pointer or read(machine, symbols["DiscFileSize"]) != (
                expected_size,
            ):
                raise ValueError(f"pack lookup differs: {name!r}")
            if bytes(machine.cpu.mem_read(NAME & 0x1FFFFF, len(original))) != original:
                raise ValueError("pack lookup did not restore the path separator")
        write(machine, symbols["PackedFiles"], 0)
        if machine.call(symbols["FindPackedFile"], 0) != 0:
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


def check_cleanup(machines, symbols=MAIN_SYMBOLS):
    for machine in machines:
        write_short(machine, symbols["CleanupCallbackCount"], 0)
        write(machine, symbols["BootRandomSeed"], 0x12345678)
        machine.call(symbols["RegisterCleanupCallback"], 0x80011000)
        if read(machine, symbols["CleanupCallbacks"]) != (0x80011000,) or read(
            machine, symbols["RandomSeed"]
        ) != (0x12345678,):
            raise ValueError("cleanup registration/seed differs")
        write(machine, symbols["BootRandomSeed"], 0x98765432)
        machine.call(symbols["RegisterCleanupCallback"], 0x80011000)
        if read(machine, symbols["RandomSeed"]) != (0x12345678,):
            raise ValueError("duplicate cleanup registration reseeded RNG")
        machine.call(symbols["RegisterCleanupCallback"], 0x80011020)
        if read(machine, symbols["CleanupCallbacks"], 2) != (0x80011000, 0x80011020):
            raise ValueError("cleanup callback insertion order differs")
        if bytes(
            machine.cpu.mem_read(symbols["CleanupCallbackCount"] & 0x1FFFFF, 2)
        ) != b"\2\0" or read(machine, symbols["RandomSeed"]) != (0x98765432,):
            raise ValueError("cleanup count/seed differs")


def check_bundles(machines):
    for machine in machines:
        write(machine, PACK, 3, 0, 16, 0xFFFFFFFC)
        expected = (0x80000003, PACK + 4, PACK + 20, PACK)
        for _ in range(2):
            if machine.call(RELOCATE_BUNDLE, PACK) & 0xFFFFFFFF != PACK:
                raise ValueError("pointer bundle relocation changed its base")
            if read(machine, PACK, 4) != expected:
                raise ValueError("relative pointers or repeated relocation differ")
        write(machine, PACK, 0, 0x12345678)
        machine.call(RELOCATE_BUNDLE, PACK)
        if read(machine, PACK, 2) != (0x80000000, 0x12345678):
            raise ValueError(
                "empty bundle must mark relocation without touching entries"
            )
        for relocated in (False, True):
            addresses = initialize(machine, [(8, True), (32, False)])
            pointer = addresses[0] + 8
            write(machine, pointer, 0x80000000 if relocated else 0)
            if machine.call(FREE_BUNDLE, pointer) != 0:
                raise ValueError("bundle release must return null")
            expect_layout(
                machine, [(42, False)] if relocated else [(8, True), (32, False)]
            )
        initialize(machine, [(16, True), (32, False)])
        pointer = 0x8014100C
        write(machine, pointer, 0x80000000)
        machine.call(FREE_BUNDLE, pointer)
        expect_layout(machine, [(16, True), (32, False)])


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
    polls = check_poll(machines)
    check_cleanup(machines)
    check_bundles(machines)
    print(
        f"Files: {hashes} hashes, pack lookup/path restoration, eight read-setup "
        f"branches, {polls} poll/completion cases, pointer bundles and cleanup/RNG registration "
        "pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    check()
