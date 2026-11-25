#!/usr/bin/env python3
"""Check complete TIM parsing, live overlap and actual image consumers.

Original, rebuilt and independently linked source execute. Authored buffers
include malformed lengths and partial publication before invalid reads. Consumer
checks supply GPU/device/file boundaries; they do not establish ordinary play.
"""

from collections import Counter
import itertools
import json
import struct

import unicorn

from build import compile_fixture
from check_geometry import ROOT, SOURCE_ARENA, memory_address
import check_graphics as graphics
from check_graphics import get, put
import check_item_resources as items
import check_models as models
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import TrialMachine

CODE, WORK, SIZE = SOURCE_ARENA + 0x50000, 0x80180000, 4096
INPUT, OUTPUT = WORK + 1024, WORK + 3072
ENTRIES = (
    "GsGetTimInfo",
    "LoadTimImage",
    "LoadTimBundle",
    "PrepareItemImage",
    "CreateSprite",
    "DrawSprite",
    "FreeSprite",
    "ShowLoadingScreen",
)


def source_pack(target, symbols, spec):
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    base = int(spec["load"], 0) - spec["header_size"]
    sources, found = [], set()
    for unit in units:
        if not set(ENTRIES).intersection(unit.get("functions", ())):
            continue
        address = CODE + len(sources) * 0x1000
        code = compile_fixture(
            ROOT / unit["source"], address, unit.get("gp_externs", ()), target=target
        )
        if len(code) != unit["size"]:
            raise ValueError("complete TIM consumer source extent changed")
        retail = base + int(unit["start"], 0)
        sources.append(
            (
                address,
                code,
                [(symbols[name], symbols[name] - retail) for name in unit["functions"]],
            )
        )
        found.update(unit["functions"])
    if found != set(ENTRIES):
        raise ValueError("incomplete TIM source/consumer pack")
    return sources


class TimMachine(TrialMachine):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.events, self.visits = [], Counter()
        for name in ENTRIES:
            old = self.symbols[name]
            at = self.redirects.get(old, old)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe, name, begin=at, end=at
            )

    def observe(self, cpu, address, size, name):
        self.visits[name] += 1

    def checked_call(self, *args, **kwargs):
        # TrialMachine.call checks callee-saved registers, SP and GP itself.
        return self.call(*args, **kwargs)


def expected_parse(initial, output):
    data = bytearray(initial)

    def index(at, size):
        at &= 0xFFFFFFFF
        # CPU RAM aliases differ from the host helper's permissive byte accessor:
        # KSEG2 addresses must still fault instead of wrapping into fixture RAM.
        if at >= 0xC0000000:
            raise IndexError("authored TIM pointer enters unmapped KSEG2")
        offset = memory_address(at) - memory_address(WORK)
        if not 0 <= offset <= SIZE - size:
            raise IndexError("authored TIM read leaves mapped fixture storage")
        return offset

    def read(at, fmt):
        return struct.unpack_from(fmt, data, index(at, struct.calcsize(fmt)))[0]

    def write(at, fmt, value):
        struct.pack_into(
            fmt,
            data,
            index(at, struct.calcsize(fmt)),
            value & (65535 if fmt == "<H" else 0xFFFFFFFF),
        )

    def half(source, destination):
        write(destination, "<H", read(source, "<H"))

    failed = False
    try:
        mode = read(INPUT, "<I")
        write(output, "<I", mode)
        if mode & 8:
            pixel = (INPUT + 4 + (read(INPUT + 4, "<I") & ~3)) & 0xFFFFFFFF
            half(INPUT + 8, output + 16)
            half(INPUT + 10, output + 18)
            half(INPUT + 12, output + 20)
            height = read(INPUT + 14, "<H")
            # Publication precedes the last store, whose input is already read.
            write(output + 24, "<I", INPUT + 16)
            write(output + 22, "<H", height)
            pixel = (pixel + 4) & 0xFFFFFFFF
        else:
            pixel = INPUT + 8
        half(pixel, output + 4)
        half(pixel + 2, output + 6)
        half(pixel + 4, output + 8)
        height = read(pixel + 6, "<H")
        write(output + 12, "<I", pixel + 8)
        write(output + 10, "<H", height)
    except IndexError:
        failed = True
    return data, failed


def parser_cases(machines):
    modes = (*range(16), 0x80000000, 0x80000008, 0x4000000B, 0xFFFFFFFF)
    lengths = (0, 1, 2, 3, 4, 7, 8, 11, 12, 15, 44, 47, 0xFFFFFFFC, 0xFFFFFF00)
    placements = (None, -32, -16, -12, -8, -4, 0, 4, 8, 12, 16, 20, 24, 28, 32, 44, 48)
    cases, faults = 0, 0
    initial = bytes((index * 29 + 71) & 255 for index in range(SIZE))
    for mode, length, delta in itertools.product(modes, lengths, placements):
        before = bytearray(initial)
        struct.pack_into(
            "<2I4H", before, INPUT - WORK, mode, length, 0x8001, 0xFFFF, 0xFFFE, 0x8000
        )
        output = OUTPUT if delta is None else INPUT + delta
        expected, failed = expected_parse(before, output)
        failures = []
        for machine in machines:
            put(machine, WORK, bytes(before))
            error = None
            try:
                machine.call("GsGetTimInfo", INPUT, output)
            except unicorn.UcError as caught:
                error = caught.errno
            if (error is not None) != failed:
                raise ValueError(
                    f"TIM malformed-pointer outcome differs: {mode, length, delta, error}"
                )
            if get(machine, WORK, SIZE) != expected:
                raise ValueError(
                    f"TIM overlap, live field or retained bytes differ: {mode, length, delta}"
                )
            failures.append(error)
        if any(error != failures[0] for error in failures[1:]):
            raise ValueError("TIM fault kinds differ across execution lanes")
        faults += failed
        cases += 1
    return cases, faults


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        spec = specs[target]
        symbols = (
            dict(models.MAIN_SYMBOLS)
            | graphics.MAIN_SYMBOLS
            | items.MAIN_SYMBOLS
            | bindings(target)
        )
        if target == "trial.exe":
            symbols.update(MemoryBase=0x800DB000, MemoryCapacity=0x483FE)
        sources = source_pack(target, symbols, spec)
        images = ((original, ()), (rebuilt, ()), (original, sources))
        all_machines = []

        def factory(row):
            image, code = row
            machine = TimMachine(image, symbols, int(spec["gp"], 0), code)
            all_machines.append(machine)
            return machine

        machines = [factory(row) for row in images]
        cases, faults = parser_cases(machines)
        print(
            f"{target}: {cases} complete TIM parser cases pass, including {faults} "
            "matching partial-publication faults",
            flush=True,
        )
        for name, check in (
            ("image/palette", graphics.check_images),
            ("sprites", graphics.check_sprites),
            ("bundles", graphics.check_bundles),
            ("loading screen", graphics.check_loading),
        ):
            count = check(images, symbols, factory)
            print(f"{target}: {count} {name} consumer cases pass", flush=True)
        count = items.check_images([factory(row) for row in images], symbols)
        print(f"{target}: {count} item image consumer cases pass", flush=True)
        visits = Counter()
        for machine in all_machines:
            if machine.redirects:
                visits.update(machine.visits)
        if any(not visits[name] for name in ENTRIES):
            raise ValueError(
                "independently linked TIM source/consumer was not executed"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
