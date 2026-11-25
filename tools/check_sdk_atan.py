#!/usr/bin/env python3
"""Check RATAN's complete C draft/table with direction and patrol consumers.

No angle reply is supplied. The source lane relocates both code and table and
rejects original-table reads. Distance/patrol reuse the bounded GTE leading-zero
model; patrol action changes remain supplied. These are not ordinary-play checks.
"""

from collections import Counter
import hashlib
import itertools
import json
import random
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_c, run
import check_actor_patrol as patrol
from check_actor_thinking import SAVED, ThinkingMachine
from check_geometry import ROOT, SOURCE_ARENA, memory_address, short, signed
from check_graphics import get, put
from check_sdk_trig import bindings
from check_trial_camera import verified_images

CODE, TABLE, BUFFER = SOURCE_ARENA, SOURCE_ARENA + 0x8000, 0x80190010
TABLE_BYTES, GUARD = 2050, 32
ENTRIES = ("ratan2", "GetDirection", "GetHorizontalDistanceAndDirection")
PATROL_ENTRIES = ("GetActorPatrolInput", "ThinkActorPatrol")


def source_pack(target, initial):
    entries = ENTRIES + (PATROL_ENTRIES if target == "game.exe" else ())
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    selected = [{"source": "nonmatching/sdk/gte_atan.c"}] + [
        unit
        for unit in units
        if set(entries).intersection(unit.get("functions", ()))
        or unit["source"] == "src/sdk/gte_atan_table.c"
    ]
    work = ROOT / ".build/fixtures" / target.replace(".", "_") / "sdk_atan"
    objects = [
        compile_c(ROOT / unit["source"], work / str(index), unit.get("gp_externs", ()))
        for index, unit in enumerate(selected)
    ]
    spec = json.loads((ROOT / "config/images.json").read_text())[target]
    script, elf, binary = (work / f"pack.{suffix}" for suffix in ("ld", "elf", "bin"))
    script.write_text(
        f"_gp = {spec['gp']};\n"
        f'INCLUDE "config/{target}.symbols.ld"\n'
        + "\n".join(f'INPUT("{obj}")' for obj in objects)
        + f"\nSECTIONS {{ .text {CODE:#x} : SUBALIGN(4) {{ *(.text) }}\n"
        + f".data {TABLE:#x} : SUBALIGN(4) {{ *(.data) }}\n"
        + ".unexpected : { *(.rodata .sdata .sbss .bss COMMON) }\n"
        + ".rel.dyn : { *(.rel.dyn) }\n"
        + "/DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) } }\n"
        + f'ASSERT(SIZEOF(.data) == {TABLE_BYTES}, "wrong arctangent table extent")\n'
        + 'ASSERT(SIZEOF(.unexpected) == 0, "unowned source section")\n'
        + 'ASSERT(SIZEOF(.rel.dyn) == 0, "unresolved source relocations")\n'
    )
    run([PREFIX + "ld", "-EL", "--orphan-handling=error", "-T", script, "-o", elf])
    run([PREFIX + "objcopy", "-O", "binary", "-j", ".text", "-j", ".data", elf, binary])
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
    if names["SdkAtanTable"] != TABLE or payload[TABLE - CODE :] != initial:
        raise ValueError("independent C arctangent table differs from retail")
    if any(not CODE <= names[name] < TABLE for name in entries):
        raise ValueError("source consumer was not independently linked")
    # The complete draft is first; the next source symbol establishes its end.
    atan_size = min(names[name] for name in entries[1:]) - names["ratan2"]
    return payload, {name: names[name] for name in entries}, atan_size


class AtanTrace:
    def __init__(self, machine, symbols, source=None, *, watch_writes=True):
        self.machine, self.symbols = machine, symbols
        self.original_table = symbols["SdkAtanTable"]
        self.table = TABLE if source else self.original_table
        self.routes, self.entries = {}, Counter()
        atan_entry, atan_size = symbols["ratan2"], 372
        if source:
            payload, names, atan_size = source
            machine.load_source(CODE, payload)
            self.routes = {symbols[name]: at for name, at in names.items()}
            self.original_entries = {
                at: original for original, at in self.routes.items()
            }
            for entry, relocated in self.routes.items():
                machine.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
                )
                machine.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.observe, begin=relocated, end=relocated
                )
            atan_entry = names["ratan2"]
        machine.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_table)
        # As in check_sdk_trig, avoid Unicorn's delay-slot stack-store hook bug.
        # Patrol also stores its wait counter in a branch delay slot. Its existing
        # complete-state comparisons replace the write observer for that suite.
        if watch_writes:
            for first, last in ((0, 0x1FDFFF), (0x1000000, 0x10FFFFF)):
                machine.cpu.hook_add(
                    unicorn.UC_HOOK_MEM_WRITE, self.write_memory, begin=first, end=last
                )
        for offset in range(0, atan_size, 4):
            at = atan_entry + offset
            word = struct.unpack("<I", get(machine, at, 4))[0]
            if word & 0xFC00003F == 13:
                machine.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.on_break, begin=at, end=at
                )
        self.reset()

    def reset(self):
        self.reads, self.writes, self.trap = [], [], None

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def observe(self, cpu, address, size, data):
        self.entries[self.original_entries[address]] += 1

    def read_table(self, cpu, access, address, size, value, data):
        at = memory_address(address)
        old, current = memory_address(self.original_table), memory_address(self.table)
        if self.routes and old - GUARD <= at < old + TABLE_BYTES + GUARD:
            raise ValueError("source arctangent read its original table")
        if current - GUARD <= at < current + TABLE_BYTES + GUARD:
            if size != 2 or (at - current) % 2:
                raise ValueError("arctangent table load was not a halfword")
            self.reads.append(
                (
                    (at - current) // 2,
                    struct.unpack("<h", get(self.machine, address, 2))[0],
                )
            )

    def write_memory(self, cpu, access, address, size, value, data):
        self.writes.append((memory_address(address), size, value))

    def on_break(self, cpu, address, size, data):
        self.trap = struct.unpack("<I", get(self.machine, address, 4))[0]

    def install(self, values):
        self.contents = (
            b"\xa7" * GUARD + struct.pack("<1025h", *values) + b"\x69" * GUARD
        )
        put(self.machine, self.table - GUARD, self.contents)
        if self.routes:
            put(self.machine, self.original_table - GUARD, b"\xd3" * len(self.contents))

    def call(self, name, *args):
        self.reset()
        try:
            result = self.machine.checked_call(self.symbols[name], *args)
        except unicorn.UcError as error:
            if error.errno != unicorn.UC_ERR_EXCEPTION or self.trap != 0x0007000D:
                raise
            result = None
            saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
            if (
                self.machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
                or self.machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != self.machine.gp
                or [self.machine.cpu.reg_read(register) for register in SAVED] != saved
            ):
                raise ValueError("leaf arctangent trap changed the preserved ABI")
        return result

    def retained(self):
        if get(self.machine, self.table - GUARD, len(self.contents)) != self.contents:
            raise ValueError("arctangent modified its table or guards")


def expected_atan(y, x, values):
    y, x = signed(y), signed(x)
    ay, ax = signed(abs(y)), signed(abs(x))
    if not (ay or ax):
        return 0, []
    numerator, denominator = (ay, ax) if ay < ax else (ax, ay)
    if numerator & 0x7FE00000:
        denominator >>= 10
    else:
        numerator = signed(numerator << 10)
    if not denominator:
        return None, []
    index = abs(numerator) // abs(denominator)
    if (numerator < 0) != (denominator < 0):
        index = -index
    if not 0 <= index <= 1024:
        raise ValueError("unexpected ratio extent")
    angle = values[index]
    if ay >= ax:
        angle = 1024 - angle
    if x < 0:
        angle = 2048 - angle
    if y < 0:
        angle = -angle
    return angle, [(index, values[index])]


def scalar_cases(traces, values):
    cases = []
    for ratio, scale, sy, sx in itertools.product(
        range(1025), (1, 1 << 20), (-1, 1), (-1, 1)
    ):
        y, x = ratio * scale * sy, 1024 * scale * sx
        cases.extend(((y, x), (x, y)))
    edges = (
        -0x80000000,
        -0x7FFFFFFF,
        -0x200000,
        -0x1FFFFF,
        -32768,
        -1024,
        -1,
        0,
        1,
        1023,
        1024,
        32767,
        0x1FFFFF,
        0x200000,
        0x200001,
        0x3FFFFF,
        0x7FFFFFFF,
    )
    cases.extend(itertools.product(edges, repeat=2))
    rng = random.Random(0x80070B50)
    cases.extend((rng.getrandbits(32), rng.getrandbits(32)) for _ in range(1024))
    traps = 0
    for y, x in cases:
        expected, reads = expected_atan(y, x, values)
        traps += expected is None
        for trace in traces:
            actual = trace.call("ratan2", y, x)
            if actual != expected or trace.reads != reads or trace.writes:
                raise ValueError(
                    f"arctangent value/reads/writes differ: {(y, x)}, {actual} != {expected}"
                )
            trace.retained()
    return len(cases), traps


def direction_value(angle, rotation):
    difference = signed(angle + 2048 - signed(rotation))
    narrowed = short(difference)
    return short(
        difference - 4096
        if narrowed > 2048
        else difference + 4096
        if narrowed <= -2048
        else difference
    )


def direction_cases(traces, values):
    count = 0
    for y, x, rotation in itertools.product(
        (-0x80000000, -0x200001, -32768, -1, 0, 1, 1024, 0x7FFFFFFF),
        (-0x80000000, -0x200000, -32768, -1, 0, 1, 1024, 0x7FFFFFFF),
        (-0x80000000, -65537, -32768, -2048, 0, 2048, 32767, 65536, 0x7FFFFFFF),
    ):
        angle, reads = expected_atan(y, x, values)
        if angle is None:
            continue  # The leaf's two exceptional pairs are covered separately.
        expected = direction_value(angle, rotation)
        for trace in traces:
            if (
                trace.call("GetDirection", y, x, rotation) != expected
                or trace.reads != reads
                or trace.writes
            ):
                raise ValueError("direction folding or full-word rotation differs")
            trace.retained()
        count += 1
    return count


def distance_cases(traces, values):
    count = 0
    pairs = (
        (0, 0),
        (3, 4),
        (-3, -4),
        (32766, 32766),
        (32767, 0),
        (-32768, 1),
        (-0x80000000, 1000),
        (0x7FFFFFFF, -0x80000000),
    )
    for (dx, dz), rotation, origin, output in itertools.product(
        pairs,
        (-32768, -2048, 0, 2048, 0x18000, 0x7FFFFFFF),
        (0, 0x7FFFFFFF),
        (8, 16, 40, 48, 72, "first", "last", "guard"),
    ):
        angle, reads = expected_atan(dx, dz, values)
        direction = direction_value(angle, short(rotation))
        square = (dx * dx + dz * dz) & 0xFFFFFFFF
        saturated = signed(abs(dx)) >= 32767 or signed(abs(dz)) >= 32767
        distance = (
            32767
            if saturated
            else traces[0].machine.checked_call(
                traces[0].symbols["SquareRoot0"], square
            )
        )
        before = bytearray((i * 29 + 71) & 255 for i in range(96))
        struct.pack_into("<4i", before, 8, origin, -123456, signed(-origin), 17)
        struct.pack_into(
            "<4i", before, 40, signed(origin + dx), 654321, signed(-origin + dz), -19
        )
        for trace in traces:
            trace.install(values)
            put(trace.machine, BUFFER, bytes(before))
            table = bytearray(trace.contents)
            expected = before.copy()
            if isinstance(output, str):
                offset = {"first": 0, "last": TABLE_BYTES - 2, "guard": -2}[output]
                destination = trace.table + offset
                struct.pack_into("<h", table, GUARD + offset, direction)
            else:
                destination = BUFFER + output
                struct.pack_into("<h", expected, output, direction)
            result = trace.call(
                "GetHorizontalDistanceAndDirection",
                BUFFER + 8,
                BUFFER + 40,
                rotation,
                destination,
            )
            if (
                result != distance
                or trace.reads != reads
                or trace.writes != [(memory_address(destination), 2, direction & 65535)]
                or get(trace.machine, BUFFER, 96) != expected
                or get(trace.machine, trace.table - GUARD, len(table)) != table
                or trace.machine.sqrt_inputs != ([] if saturated else [square])
            ):
                raise ValueError(
                    "distance/direction alias, saturation or sampled inputs differ"
                )
        count += 1
    return count


def patrol_cases(original, rebuilt, symbols, source, values):
    machines = [patrol.IdleMachine(image) for image in (original, rebuilt, original)]
    traces = [
        AtanTrace(machine, symbols, source if index == 2 else None, watch_writes=False)
        for index, machine in enumerate(machines)
    ]
    for trace in traces:
        trace.install(values)
    edges = patrol.check_edges(machines)
    wrappers = patrol.check_wrapper(machines)
    for trace in traces:
        trace.retained()
    if not traces[2].reads or any(
        not traces[2].entries[symbols[name]]
        for name in ("ratan2", "GetDirection", *PATROL_ENTRIES)
    ):
        raise ValueError("independent patrol did not execute the recovered angle path")
    return edges, wrappers


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols, gp = bindings(target), int(specs[target]["gp"], 0)
        offset = symbols["SdkAtanTable"] - int(specs[target]["load"], 0) + 2048
        initial = original[offset : offset + TABLE_BYTES]
        if (
            hashlib.sha256(initial).hexdigest()
            != "b95a5540f30e1f0f40975157595d078bb07d3242d2c856a1c679e533e2f26233"
        ):
            raise ValueError("wrong original ratio table")
        source = source_pack(target, initial)
        traces = [
            AtanTrace(
                ThinkingMachine(image, gp=gp, sqrt_address=symbols["SquareRoot0"]),
                symbols,
                source if index == 2 else None,
            )
            for index, image in enumerate((original, rebuilt, original))
        ]
        authored = [short(index * 977 + 12345) for index in range(1025)]
        for index, value in (
            (0, -32768),
            (1, 32767),
            (512, -1),
            (1023, 0),
            (1024, 32767),
        ):
            authored[index] = value
        for label, values in (
            ("retail", struct.unpack("<1025h", initial)),
            ("authored signed", authored),
        ):
            for trace in traces:
                trace.install(values)
            scalar, traps = scalar_cases(traces, values)
            directions = direction_cases(traces, values)
            distances = distance_cases(traces, values)
            print(
                f"{target} {label}: {scalar} atan ({traps} traps), {directions} direction, {distances} distance/alias cases pass",
                flush=True,
            )
        if target == "game.exe":
            edges, wrappers = patrol_cases(
                original, rebuilt, symbols, source, struct.unpack("<1025h", initial)
            )
            print(
                f"GAME patrol with independent angle/source/table: {edges} route cases / {wrappers} wrapper cases pass",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
