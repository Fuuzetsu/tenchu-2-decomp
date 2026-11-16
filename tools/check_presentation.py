#!/usr/bin/env python3
"""Check frame timing policy and replay existing BizHawk display observations.

Uses the existing instruction, ABI, owned-memory and DMA-chain fixtures. GPU
submission and VSync remain supplied boundaries. This is not a pixel or full-game
ordinary-play check; optional traces reuse the existing retail capture reader.
"""

import argparse
from collections import Counter
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read, write
from check_actor_thinking import ThinkingMachine
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_ordering import COMPACT, DESCRIPTOR, ORG, PACKETS, make_chain

PRESENT, SWITCH = 0x80017280, 0x800174C4
GET_WORK, SET_WORK, WORK = 0x80073FA0, 0x80073F90, 0x800CEFF0
RESET, SYNC, VSYNC = 0x8006C240, 0x8006C5BC, 0x8006AA90
SWAP, SORT_CLEAR, DRAW, CLEAR, CLEAR_TAGS = (
    0x80072E40,
    0x80072B58,
    0x80073970,
    0x800739A0,
    0x8006CAA8,
)
PHASE, LATE, USED, PAGE, CURRENT, BUFFER, TICK = (
    0x8008EA80,
    0x8008EA84,
    0x8008EA90,
    0x8008EA94,
    0x8008EA9C,
    0x8008EAA0,
    0x8008EAA4,
)
COLORS, FLAG, PENDING = 0x8008E4D8, 0x8008E4DE, 0x8008E4A4
TABLES, PAGES, TAGS, CODE = 0x800945E0, 0x800986A8, 0x80130000, 0x801A0000
FIELDS = {
    "phase": (PHASE, "<i"),
    "lateness": (LATE, "<i"),
    "used": (USED, "<i"),
    "page": (PAGE, "<h"),
    "current": (CURRENT, "<I"),
    "buffer": (BUFFER, "<I"),
    "tick": (TICK, "<i"),
    "flag": (FLAG, "<h"),
    "pending": (PENDING, "<i"),
    "work": (WORK, "<I"),
    "colors": (COLORS, "<3B"),
}
BOUNDARIES = {
    GET_WORK: ("get_work", 0),
    SET_WORK: ("set_work", 1),
    RESET: ("reset", 1),
    SYNC: ("sync", 1),
    VSYNC: ("vsync", 1),
    COMPACT: ("compact", 0),
    SWAP: ("swap", 0),
    SORT_CLEAR: ("sort_clear", 4),
    DRAW: ("draw", 1),
    CLEAR: ("clear", 3),
    CLEAR_TAGS: ("clear_tags", 2),
}
COMMON_GP = (
    "DrawingPage",
    "DrawPacketBytes",
    "GameTick",
    "BackgroundRed",
    "BackgroundGreen",
    "BackgroundBlue",
    "CurrentOrderingTable",
    "CurrentDrawPackets",
)


def state(machine):
    return {
        name: read(machine, address, fmt) for name, (address, fmt) in FIELDS.items()
    }


class PresentationMachine(ThinkingMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.code = code or {}
        for entry, (address, data) in self.code.items():
            put(self, address, data)
        for address in (PRESENT, SWITCH, *BOUNDARIES, PRESENT + 0x138, CODE + 0x138):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        if address in (PRESENT, SWITCH):
            if address in self.code:
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.code[address][0])
            return
        if address in (PRESENT + 0x138, CODE + 0x138):
            self.modes.append(cpu.reg_read(mips.UC_MIPS_REG_S0))
            return
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        index = self.calls[name]
        self.calls[name] += 1
        self.events.append((name, args, state(self)))
        for at, value in self.changes.get((name, index), ()):
            put(self, at, value)
        if address in (GET_WORK, SET_WORK):
            return
        if self.integration and address in (COMPACT, CLEAR):
            return
        result = self.elapsed if address == VSYNC else 0
        if address == CLEAR_TAGS:
            # Supply the low-level table fill; the real GsClearOt descriptor code runs.
            start, count = args
            for index in range(count):
                write(
                    self,
                    start + index * 4,
                    "<I",
                    0xFFFFFF if index == 0 else (start + index * 4 - 4) & 0xFFFFFF,
                )
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(
    machines,
    *,
    page=0,
    used=64,
    elapsed=0,
    phase=0,
    pending=0,
    tick=0,
    integration=False,
    changes=None,
):
    regions = [
        (PENDING - 8, 20),
        (COLORS - 8, 32),
        (PHASE - 8, 64),
        (WORK - 8, 20),
        (TABLES - 8, 56),
    ]
    chain = make_chain([(2047, 2), (2046, 128), (999, 3), (3, 255), (1, 4)])
    if integration:
        regions += [
            (DESCRIPTOR - 8, 36),
            (ORG - 8, len(chain[0]) + 16),
            (PACKETS - 8, len(chain[1]) + 16),
            (TAGS - 8, 0x4000 + 16),
        ]
    owned(machines, regions)
    for machine in machines:
        machine.regions, machine.integration = regions, integration
        machine.changes, machine.elapsed = changes or {}, elapsed
        machine.chain = chain
        for i in range(2):
            write(machine, TABLES + i * 20, "<5I", 11, TAGS + i * 8192, 17, 19, 23)
        write(machine, PHASE, "<2i", phase, 0x1234567)
        write(machine, USED, "<i", -123)
        write(machine, PAGE, "<h", page)
        write(machine, CURRENT, "<I", DESCRIPTOR if integration else TABLES)
        write(machine, BUFFER, "<I", (PAGES + page * 0x14000) & 0xFFFFFFFF)
        write(machine, WORK, "<I", (PAGES + page * 0x14000 + used) & 0xFFFFFFFF)
        write(machine, TICK, "<i", tick)
        write(machine, FLAG, "<h", -3)
        write(machine, COLORS, "<3B", 17, 53, 239)
        write(machine, PENDING, "<i", pending)
        if integration:
            write(machine, DESCRIPTOR, "<5I", 11, ORG, 17, 19, ORG + 2047 * 4)
            put(machine, ORG, bytes(chain[0]))
            put(machine, PACKETS, bytes(chain[1]))


def execute(machines, entry=PRESENT, interval=2):
    snapshots = []
    for machine in machines:
        before = [get(machine, at, size) for at, size in machine.regions]
        machine.events, machine.calls, machine.modes = [], Counter(), []
        result = machine.checked_call(entry, interval)
        after = [get(machine, at, size) for at, size in machine.regions]
        for (at, _), first, last in zip(machine.regions, before, after, strict=True):
            if (first[:8], first[-8:]) != (last[:8], last[-8:]):
                raise ValueError(f"presentation changed owned guards at {at:#x}")
        snapshots.append((result, after, machine.events, machine.modes))
    if any(value != snapshots[0] for value in snapshots[1:]):
        raise ValueError(
            "retail/rebuilt/independent presentation state or calls differ"
        )
    return snapshots[0][0], machines[0].events


def calls(events):
    return [(name, args) for name, args, _ in events]


def policy(entry, interval, elapsed, phase, pending, used):
    if used >= 0x14000 or short(interval) < 0:
        return None, phase, None, 0
    if entry == SWITCH:
        return 1, phase, None, 1
    lateness = signed(elapsed - (short(interval) or 1) * 240)
    mode = 1
    if lateness >= 0:
        mode = 5
        if pending == 0:
            phase = signed(phase + 1)
            phase = -(abs(phase) % 7) if phase < 0 else phase % 7
            mode = 6 if phase == 0 else 0
    return mode, phase, lateness, 3 if mode & 4 else 1


def check_case(machines, entry=PRESENT, interval=2, **parameters):
    setup(machines, **parameters)
    before = state(machines[0])
    used, phase, pending = (
        parameters.get("used", 64),
        before["phase"][0],
        before["pending"][0],
    )
    mode, phase, late, ticks = policy(
        entry, interval, parameters.get("elapsed", 0), phase, pending, used
    )
    result, events = execute(machines, entry, interval)
    expected = [("get_work", ())]
    if used >= 0x14000:
        expected.append(("reset", (1,)))
    else:
        if mode is not None:
            expected.append(("sync", (0,)))
            if entry == PRESENT:
                expected.append(("vsync", (1,)))
            if mode & 1:
                expected += [("compact", ()), ("vsync", (short(interval),))]
            elif mode & 2:
                expected.append(("vsync", (0,)))
        expected += [
            ("swap", ()),
            ("sort_clear", (*before["colors"], before["current"][0])),
            ("draw", before["current"]),
        ]
    page = short(1 - before["page"][0])
    buffer = (PAGES + page * 0x14000) & 0xFFFFFFFF
    table = (TABLES + page * 20) & 0xFFFFFFFF
    expected += [("set_work", (buffer,)), ("clear", (0, 0, table))]
    after = state(machines[0])
    wanted = dict(
        before,
        phase=(phase,),
        lateness=(before["lateness"][0] if late is None else late,),
        used=(used,),
        tick=(signed(before["tick"][0] + ticks),),
        page=(page,),
        buffer=(buffer,),
        current=(table,),
        work=(buffer,),
        flag=(0,) if entry == PRESENT else before["flag"],
    )
    if calls(events) != expected or after != wanted or result != page:
        raise ValueError(
            f"presentation policy differs: {entry:#x}, {interval}, {parameters}"
        )
    if machines[0].modes != ([mode] if entry == PRESENT and mode is not None else []):
        raise ValueError("recorded presentation decision differs")


def check_policy(machines):
    count = 0
    for entry, page, used, interval in itertools.product(
        (PRESENT, SWITCH),
        (-32768, -1, 0, 1, 2, 32767),
        (-2147483648, -1, 0, 81919, 81920, 81921, 2147483647),
        (-32768, -1, 0, 2, 32767),
    ):
        check_case(machines, entry, interval, page=page, used=used, tick=2147483647)
        count += 1
    for interval, elapsed, phase, pending in itertools.product(
        (0, 1, 2, 32767, 65538),
        (-2147483648, -1, 0, 239, 240, 479, 480, 481, 2147483647),
        (-2147483648, -7, -1, 0, 5, 6, 2147483647),
        (-1, 0, 3),
    ):
        check_case(
            machines,
            PRESENT,
            interval,
            elapsed=elapsed,
            phase=phase,
            pending=pending,
            page=count & 1,
            tick=2147483646 if count & 1 else -2147483648,
        )
        count += 1
    return count


def change(at, fmt, *values):
    return at, struct.pack(fmt, *values)


def check_callbacks(machines):
    cases = [
        (
            "get_work",
            [change(PAGE, "<h", 1), change(WORK, "<I", PAGES + 0x14000 + 123)],
        ),
        ("sync", [change(PENDING, "<i", 7), change(TICK, "<i", 2147483647)]),
        ("vsync", [change(PENDING, "<i", 7), change(PHASE, "<i", 5)]),
        ("compact", [change(TICK, "<i", 99), change(PAGE, "<h", 1)]),
        (
            "swap",
            [change(COLORS, "<3B", 255, 1, 0), change(CURRENT, "<I", TABLES + 20)],
        ),
        ("sort_clear", [change(CURRENT, "<I", TABLES + 20)]),
        ("draw", [change(PAGE, "<h", 1)]),
        ("set_work", [change(PAGE, "<h", 1)]),
        ("clear", [change(PAGE, "<h", -1)]),
        ("reset", [change(PAGE, "<h", -1), change(TICK, "<i", 99)]),
    ]
    for entry, (name, edits) in itertools.product((PRESENT, SWITCH), cases):
        setup(
            machines,
            elapsed=480 if name in ("sync", "vsync") else 0,
            used=0x14000 if name == "reset" else 64,
            changes={(name, 0): edits},
        )
        result, events = execute(machines, entry)
        observed = calls(events)
        if name == "get_work" and read(machines[0], USED, "<i") != (123,):
            raise ValueError("work query cached page or packet consumption")
        if name == "sort_clear" and ("draw", (TABLES + 20,)) not in observed:
            raise ValueError("drawing cached the old ordering table")
        if name == "set_work" and ("clear", (0, 0, TABLES + 20)) not in observed:
            raise ValueError("table selection cached the pre-callback page")
        if name == "clear" and result != -1:
            raise ValueError("return value cached the pre-clear page")
    return len(cases) * 2


def check_integration(machines):
    count = 0
    for entry, interval, elapsed, phase, pending, used in (
        (PRESENT, 2, 0, 0, 0, 64),
        (PRESENT, 2, 480, 0, 0, 64),
        (PRESENT, 2, 480, 6, 0, 64),
        (PRESENT, 2, 480, 0, 3, 64),
        (PRESENT, -1, 0, 0, 0, 64),
        (PRESENT, 2, 0, 0, 0, 0x14000),
        (SWITCH, 2, 0, 0, 0, 64),
        (SWITCH, -1, 0, 0, 0, 64),
        (SWITCH, 2, 0, 0, 0, 0x14000),
    ):
        for page in (0, 1):
            setup(
                machines,
                page=page,
                elapsed=elapsed,
                phase=phase,
                pending=pending,
                used=used,
                integration=True,
            )
            _, events = execute(machines, entry, interval)
            compact = any(name == "compact" for name, _, _ in events)
            table, packets = machines[0].chain[2:] if compact else machines[0].chain[:2]
            next_page = 1 - page
            if (
                get(machines[0], ORG, len(table)) != table
                or get(machines[0], PACKETS, len(packets)) != packets
            ):
                raise ValueError(
                    "real ordering-table compaction changed chain ownership"
                )
            if read(machines[0], TABLES + next_page * 20, "<5I") != (
                11,
                TAGS + next_page * 8192,
                0,
                0,
                TAGS + next_page * 8192 + 8188,
            ):
                raise ValueError("real GsClearOt descriptor setup differs")
            count += 1
    setup(machines, elapsed=480)
    clocks, phases = [], []
    for step in range(21):
        for machine in machines:
            write(machine, WORK, "<I", read(machine, BUFFER, "<I")[0] + 64)
        execute(machines)
        clocks.append(read(machines[0], TICK, "<i")[0])
        phases.append(read(machines[0], PHASE, "<i")[0])
    if clocks != [step + 2 * (step // 7) for step in range(1, 22)] or phases != [
        step % 7 for step in range(1, 22)
    ]:
        raise ValueError("persistent seven-step presentation cadence differs")
    return count, 21


def replay(machines, path, reader_path):
    spec = importlib.util.spec_from_file_location("tenchu_retail_trace", reader_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pending = None
    counts = Counter()
    addresses = tuple(
        (name, address & 0x1FFFFF, fmt) for name, (address, fmt) in FIELDS.items()
    )
    for row, ram in module.records(path, "tenchu2-jp"):
        if row["pc"] == PRESENT and row["caller"] == 0x8006570C:
            if pending is not None or ram is None:
                raise ValueError("incomplete or overlapping recorded presentation")
            before = {
                name: struct.unpack_from(fmt, ram, address)
                for name, address, fmt in addresses
            }
            pending = (row, before)
            mode = None
        elif row["pc"] == PRESENT + 0x138 and pending:
            mode = row["skip"]
        elif row["pc"] == 0x8006571C and pending:
            first, before = pending
            if ram is None:
                raise ValueError("missing post-presentation capture")
            after = {
                name: struct.unpack_from(fmt, ram, address)
                for name, address, fmt in addresses
            }
            # The capture stores lateness, not the raw VSync result. Undo only
            # its known interval subtraction to supply that hardware boundary.
            elapsed = signed(after["lateness"][0] + (short(first["a0"]) or 1) * 240)
            setup(machines, elapsed=elapsed)
            for machine in machines:
                for name, values in before.items():
                    address, fmt = FIELDS[name]
                    write(machine, address, fmt, *values)
            execute(machines, PRESENT, first["a0"])
            for machine in machines:
                if state(machine) != after or machine.modes != (
                    [] if mode is None else [mode]
                ):
                    raise ValueError(
                        f"captured display state/decision differs at field {first['field']}"
                    )
            counts[mode] += 1
            pending = None
    if pending is not None or not counts:
        raise ValueError(
            "trace ends during presentation or contains no matching records"
        )
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path)
    parser.add_argument(
        "--capture-reader",
        type=Path,
        default=ROOT.parent
        / "tenchu-shinobi-gaisen-pc/tools/retail-capture/inspect_trace.py",
    )
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("run the exact GAME.EXE build before presentation checks")
    code = {
        PRESENT: (
            CODE,
            compile_fixture(
                ROOT / "src/game.exe/present_frame.c",
                CODE,
                (
                    *COMMON_GP,
                    "PresentationUnknownFlag",
                    "FrameLateness",
                    "LateFramePhase",
                ),
            ),
        ),
        SWITCH: (
            CODE + 0x10000,
            compile_fixture(
                ROOT / "src/game.exe/drawing_buffer.c", CODE + 0x10000, COMMON_GP
            ),
        ),
    }
    machines = [
        PresentationMachine(original),
        PresentationMachine(rebuilt),
        PresentationMachine(original, code),
    ]
    print(
        f"Presentation policy: {check_policy(machines)} overflow/timing/arithmetic cases pass original/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Presentation live-state: {check_callbacks(machines)} callback cases pass",
        flush=True,
    )
    integration, cadence = check_integration(machines)
    print(
        f"Presentation integration: {integration} real compaction/SDK descriptor cases and {cadence} persistent late-frame steps pass",
        flush=True,
    )
    if args.trace:
        counts = replay(machines, args.trace, args.capture_reader)
        print(
            f"Existing BizHawk presentation records: {sum(counts.values())} pass, decision counts {dict(counts)}",
            flush=True,
        )


if __name__ == "__main__":
    main()
