#!/usr/bin/env python3
"""Check SDK X rotation, packed trig data and complete fragment consumers.

Retail/rebuilt instructions, relocated SDK assembly and a scalar C companion
execute. Fragment tests reuse the existing bounded GTE model and supplied camera
composition/projection; no ordinary-play or rendered-output claim is made.
"""

from collections import Counter
import itertools
import json
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_assembly, compile_c, run
from check_actor_thinking import ThinkingMachine
import check_fragment_effects as fragments
from check_geometry import ROOT, SOURCE_ARENA, memory_address, short, signed
from check_graphics import get, put
from check_sdk_trig import bindings
from check_trial_camera import verified_images

CODE, INITIALIZER, TABLE = SOURCE_ARENA, SOURCE_ARENA + 0x7000, SOURCE_ARENA + 0x8000
BUFFER, TABLE_BYTES, GUARD = 0x80190010, 16384, 64
ENTRIES = ("RotMatrixX", "DrawModelFragments", "DrawFragmentEffect")


def source_pack(target, original, scalar):
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    selected = [
        unit
        for unit in units
        if set(ENTRIES).intersection(unit.get("functions", ()))
        or unit["source"] == "src/sdk/gte_rotation_table.c"
    ]
    work = (
        ROOT
        / ".build/fixtures"
        / target.replace(".", "_")
        / ("rotation_c" if scalar else "rotation_asm")
    )
    objects, initial = [], b""
    entries = set()
    for index, unit in enumerate(selected):
        source = ROOT / unit["source"]
        kind = unit.get("kind", "c")
        if scalar and "RotMatrixX" in unit.get("functions", ()):
            source, kind = ROOT / "nonmatching/sdk/gte_rotate_x.c", "c"
        objects.append(
            compile_assembly(source, work / str(index))
            if kind == "asm"
            else compile_c(source, work / str(index), unit.get("gp_externs", ()))
        )
        entries.update(unit.get("functions", ()))
        if "rodata" in unit:
            at, size = int(unit["rodata"]["start"], 0), unit["rodata"]["size"]
            initial += original[at : at + size]
    if len(initial) != 32:
        raise ValueError("wrong fragment identity initializer extent")
    spec = json.loads((ROOT / "config/images.json").read_text())[target]
    script, elf, binary = (work / f"pack.{suffix}" for suffix in ("ld", "elf", "bin"))
    script.write_text(
        f"_gp = {spec['gp']};\n"
        f'INCLUDE "config/{target}.symbols.ld"\n'
        + "\n".join(f'INPUT("{obj}")' for obj in objects)
        + f"\nSECTIONS {{ .text {CODE:#x} : SUBALIGN(4) {{ *(.text) }}\n"
        + f".rodata {INITIALIZER:#x} : SUBALIGN(4) {{ *(.rodata) }}\n"
        + f".data {TABLE:#x} : SUBALIGN(4) {{ *(.data) }}\n"
        + ".unexpected : { *(.sdata .sbss .bss COMMON) }\n"
        + ".rel.dyn : { *(.rel.dyn) }\n"
        + "/DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) } }\n"
        + 'ASSERT(SIZEOF(.rodata) == 32, "wrong identity initializer extent")\n'
        + f'ASSERT(SIZEOF(.data) == {TABLE_BYTES}, "wrong packed trig extent")\n'
        + 'ASSERT(SIZEOF(.unexpected) == 0, "unowned source section")\n'
        + 'ASSERT(SIZEOF(.rel.dyn) == 0, "unresolved source relocations")\n'
    )
    run([PREFIX + "ld", "-EL", "--orphan-handling=error", "-T", script, "-o", elf])
    run(
        [
            PREFIX + "objcopy",
            "-O",
            "binary",
            "-j",
            ".text",
            "-j",
            ".rodata",
            "-j",
            ".data",
            elf,
            binary,
        ]
    )
    names = {
        name: int(at, 16) & 0xFFFFFFFF
        for at, _, name in (
            line.split()
            for line in subprocess.check_output(
                [PREFIX + "nm", "--defined-only", elf], text=True
            ).splitlines()
        )
    }
    payload = binary.read_bytes()
    symbols = bindings(target)
    offset = symbols["SdkRotationTrig"] - int(spec["load"], 0) + 2048
    if (
        names["SdkRotationTrig"] != TABLE
        or payload[TABLE - CODE :] != original[offset : offset + TABLE_BYTES]
        or payload[INITIALIZER - CODE : INITIALIZER - CODE + 32] != initial
        or any(not CODE <= names[name] < INITIALIZER for name in entries)
    ):
        raise ValueError("relocated sources/initializer/packed table differ")
    routes = [(symbols[name], names[name] - CODE) for name in entries]
    return [(CODE, payload, routes)]


class RotationTrace:
    def __init__(self, machine, symbols, target, sources=(), *, watch_writes=True):
        self.machine, self.symbols = machine, symbols
        self.table = TABLE if sources else symbols["SdkRotationTrig"]
        self.routes, self.entries = {}, Counter()
        for base, payload, routes in sources:
            machine.load_source(base, payload, routes)
            for old, offset in routes:
                self.routes[old] = base + offset
        for old, new in self.routes.items():
            # FragmentMachine has already installed these redirects before
            # choosing the actual entries for its existing boundary observers.
            if not getattr(machine, "redirects", {}).get(old):
                machine.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=old, end=old
                )
            machine.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=new, end=new)
        self.original_entries = {new: old for old, new in self.routes.items()}
        self.old_initializer = 0x80012A2C if target == "game.exe" else 0x8001283C
        machine.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_memory)
        if watch_writes:
            for first, last in ((0, 0x1FDFFF), (0x1000000, 0x10FFFFF)):
                machine.cpu.hook_add(
                    unicorn.UC_HOOK_MEM_WRITE, self.write_memory, begin=first, end=last
                )
        self.reset()

    def reset(self):
        self.reads, self.writes = [], []

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def observe(self, cpu, address, size, data):
        self.entries[self.original_entries[address]] += 1

    def read_memory(self, cpu, access, address, size, value, data):
        at, table = memory_address(address), memory_address(self.table)
        old, initializer = (
            memory_address(self.symbols["SdkRotationTrig"]),
            memory_address(self.old_initializer),
        )
        if self.routes and (
            old <= at < old + TABLE_BYTES or initializer <= at < initializer + 32
        ):
            raise ValueError(
                "relocated rotation/fragment source read original constants"
            )
        if table - GUARD <= at < table + TABLE_BYTES + GUARD:
            self.reads.append(
                (
                    at - table,
                    size,
                    int.from_bytes(get(self.machine, address, size), "little"),
                )
            )

    def sampled_reads(self):
        # GCC splits the scalar companion's packed load into signed halfwords.
        # Both are read before matrix stores. Retain every later operand read,
        # including matrix coefficients that alias the table or its guards.
        if len(self.reads) >= 2:
            first, second = self.reads[:2]
            if first[1] == second[1] == 2 and second[0] == first[0] + 2:
                return [(first[0], 4, first[2] | (second[2] << 16))] + self.reads[2:]
        return self.reads

    def write_memory(self, cpu, access, address, size, value, data):
        self.writes.append((memory_address(address), size, value))

    def install(self, table):
        self.contents = b"\xa7" * GUARD + table + b"\x69" * GUARD
        put(self.machine, self.table - GUARD, self.contents)
        if self.routes:
            put(
                self.machine,
                self.symbols["SdkRotationTrig"],
                b"\xd3" * TABLE_BYTES,
            )
            put(self.machine, self.old_initializer, b"\xd3" * 32)

    def rotate(self, angle, matrix):
        self.reset()
        result = self.machine.checked_call(self.symbols["RotMatrixX"], angle, matrix)
        if result & 0xFFFFFFFF != matrix:
            raise ValueError("rotation did not return the supplied matrix")


def expected_matrix(matrix, angle, pair):
    sine, cosine = short(pair), signed(pair) >> 16
    if signed(angle) < 0:
        sine = -sine
    old = struct.unpack_from("<9h", matrix)
    result = bytearray(matrix)
    for column in range(3):
        y, z = old[3 + column], old[6 + column]
        struct.pack_into(
            "<h", result, 6 + column * 2, short(signed(cosine * y - sine * z) >> 12)
        )
        struct.pack_into(
            "<h", result, 12 + column * 2, short(signed(sine * y + cosine * z) >> 12)
        )
    return bytes(result)


def matrix_bytes(index):
    patterns = (
        (4096, 0, 0, 0, 4096, 0, 0, 0, 4096),
        (32767, -32768, -1, -32768, 32767, -1, -32768, -32768, 32767),
        (0,) * 9,
        (17, -31, 53, -79, 97, -113, 157, -191, 233),
        (-1, 1, -1, 32767, -32768, 32767, 32767, 32767, -32768),
    )
    return struct.pack(
        "<9hH3i", *patterns[index % len(patterns)], 0xA759, -0x80000000, 0x7FFFFFFF, -17
    )


def scalar_cases(traces, table):
    for trace in traces:
        trace.install(table)
    count = 0
    for base, phase in itertools.product(
        (-0x80000000, -4096, 0, 4096, 0x7FFFF000), range(4096)
    ):
        angle = base + phase
        lookup = abs(signed(angle)) & 4095
        pair = struct.unpack_from("<I", table, lookup * 4)[0]
        before = b"\x27" * 16 + matrix_bytes(phase) + b"\x81" * 16
        expected = (
            before[:16] + expected_matrix(before[16:48], angle, pair) + before[48:]
        )
        for trace in traces:
            put(trace.machine, BUFFER - 16, before)
            trace.rotate(angle, BUFFER)
            allowed = [
                (
                    memory_address(BUFFER + offset),
                    2,
                    struct.unpack_from("<H", expected, 16 + offset)[0],
                )
                for offset in range(6, 18, 2)
            ]
            if (
                get(trace.machine, BUFFER - 16, 64) != expected
                or trace.sampled_reads() != [(lookup * 4, 4, pair)]
                or sorted(trace.writes) != sorted(allowed)
            ):
                raise ValueError(f"rotation coefficient/phase/writes differ: {angle}")
        count += 1
    for trace in traces:
        if (
            get(trace.machine, trace.table - GUARD, len(trace.contents))
            != trace.contents
        ):
            raise ValueError("rotation changed a separate table or its guards")
    return count


def alias_cases(traces, table):
    count = 0
    for angle, delta in itertools.product(
        (0, 1, 1023, 1024, 2048, 3072, 4095, -1, -2048, -0x80000000, 0x7FFFFFFF),
        (-16, -6, 0, 2, 4, 16),
    ):
        lookup = abs(signed(angle)) & 4095
        for trace in traces:
            trace.install(table)
            at = lookup * 4 + delta
            matrix = matrix_bytes(count)
            expected = bytearray(trace.contents)
            expected[GUARD + at : GUARD + at + 32] = matrix
            put(trace.machine, trace.table - GUARD, bytes(expected))
            pair = struct.unpack_from("<I", expected, GUARD + lookup * 4)[0]
            result = expected_matrix(matrix, angle, pair)
            expected[GUARD + at : GUARD + at + 32] = result
            trace.rotate(angle, trace.table + at)
            reads = [(lookup * 4, 4, pair)] + [
                (at + offset, 2, struct.unpack_from("<H", matrix, offset)[0])
                for offset in (6, 12, 8, 14, 10, 16)
            ]
            allowed = [
                (
                    memory_address(trace.table + at + offset),
                    2,
                    struct.unpack_from("<H", result, offset)[0],
                )
                for offset in range(6, 18, 2)
            ]
            if (
                get(trace.machine, trace.table - GUARD, len(expected)) != expected
                or trace.sampled_reads() != reads
                or sorted(trace.writes) != sorted(allowed)
            ):
                raise ValueError("rotation table/output overlap differs")
        count += 1
    return count


def fragment_cases(target, original, rebuilt, symbols, gp, sources, table):
    context = (
        dict(fragments.MAIN_SYMBOLS) | symbols
        if target == "game.exe"
        else dict(symbols)
    )
    if target == "trial.exe":
        context.update(
            RandomSeed=0x800CBE38,
            MemoryBase=0x800DB000,
            MemoryCapacity=0x483FE,
            SDKWorkBase=0x800CA848,
        )
    lanes = (
        (original, ()),
        (rebuilt, ()),
        (original, sources[0]),
        (original, sources[1]),
    )
    machines = [
        fragments.FragmentMachine(image, symbols=context, gp=gp, sources=source)
        for image, source in lanes
    ]
    traces = [
        RotationTrace(machine, symbols, target, source, watch_writes=False)
        for machine, (_, source) in zip(machines, lanes)
    ]
    for trace in traces:
        trace.install(table)
    math = fragments.FragmentMachine(original, symbols=context, gp=gp)
    drawing = fragments.check_drawing(machines, math, context)
    lifetime = fragments.check_lifetime(machines, math, context)
    for trace in traces:
        if (
            get(trace.machine, trace.table - GUARD, len(trace.contents))
            != trace.contents
        ):
            raise ValueError("fragment integration changed the packed table")
    for trace in traces[2:]:
        if any(not trace.entries[symbols[name]] for name in ENTRIES):
            raise ValueError("independent fragment/rotation entry was not executed")
    return drawing, lifetime


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols, gp = bindings(target), int(specs[target]["gp"], 0)
        offset = symbols["SdkRotationTrig"] - int(specs[target]["load"], 0) + 2048
        table = original[offset : offset + TABLE_BYTES]
        sources = [source_pack(target, original, scalar) for scalar in (False, True)]
        lanes = (
            (original, ()),
            (rebuilt, ()),
            (original, sources[0]),
            (original, sources[1]),
        )
        traces = [
            RotationTrace(
                ThinkingMachine(image, gp=gp, sqrt_address=symbols["SquareRoot0"]),
                symbols,
                target,
                source,
            )
            for image, source in lanes
        ]
        authored = b"".join(
            struct.pack("<hh", short(index * 977 + 12345), short(index * 53 - 32768))
            for index in range(4096)
        )
        for label, data in (("retail", table), ("authored signed", authored)):
            scalar, aliases = scalar_cases(traces, data), alias_cases(traces, data)
            print(
                f"{target} {label}: {scalar} rotations / {aliases} table aliases pass original, rebuilt, independent assembly and scalar C",
                flush=True,
            )
        drawing, lifetime = fragment_cases(
            target, original, rebuilt, symbols, gp, sources, table
        )
        print(
            f"{target}: {drawing} fragment drawing cases / {lifetime} carried lifetime ticks pass all four source lanes",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
