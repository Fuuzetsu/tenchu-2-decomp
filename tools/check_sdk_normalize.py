#!/usr/bin/env python3
"""Check complete SDK root/normalization source and real terrain/aim consumers.

Retail, rebuilt, relocated assembly and scalar companions execute with relocated
tables. The existing bounded LZCS/SQR/GPF model supplies COP2 arithmetic; flags,
timing and scalar companions' GTE side effects are outside this check. Two actual
trapping ADDs preserve vector-sum exceptions. No ordinary-play claim is made.
"""

from collections import Counter
import itertools
import json
import math
from pathlib import Path
import random
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_assembly, compile_c, run
from check_geometry import ROOT, SOURCE_ARENA, Machine, memory_address, short, signed
from check_graphics import get, put
from check_sdk_trig import bindings
from check_terrain_height import cell, node
from check_actor_physics import MAP
from check_trial_camera import verified_images
from check_trial_engine import same

CODE, TABLE, WORK = SOURCE_ARENA, SOURCE_ARENA + 0x10000, 0x80180000
TABLE_SIZE, ROOT_OFFSET, INVERSE_OFFSET = 2852, 2064, 2468
GUARD = 32
PUBLIC = (
    "SquareRoot0",
    "InvSquareRoot",
    "VectorNormalS",
    "VectorNormal",
    "VectorNormalSS",
)
RAYS = ("TraceTerrainRay", "TraverseTerrainRay", "TraceItemAim", "TraceGrappleAim")
CONSUMERS = (*RAYS, "GetTerrainHeight", "GetVectorLength", "GetMapVectorLength")
SAVED = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]


def source_pack(target, initial, scalar):
    specs = json.loads((ROOT / "config/images.json").read_text())
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    work = (
        ROOT
        / ".build/fixtures"
        / target.replace(".", "_")
        / ("normalize_c" if scalar else "normalize_asm")
    )
    objects, entries = [], set(PUBLIC)
    for file in ("gte_square_root", "gte_inverse_root", "gte_normalize"):
        path = ROOT / (f"nonmatching/sdk/{file}.c" if scalar else f"src/sdk/{file}.s")
        objects.append((compile_c if scalar else compile_assembly)(path, work / file))
    if not scalar:
        entries.add("SdkNormalizeComponents")
    for unit in units:
        if set(CONSUMERS).intersection(unit.get("functions", ())):
            if any(section in unit for section in ("rodata", "data", "sdata")):
                raise ValueError(
                    "normalization consumer requires a declared data layout"
                )
            objects.append(
                compile_c(
                    ROOT / unit["source"],
                    work / Path(unit["source"]).stem,
                    unit.get("gp_externs", ()),
                )
            )
            entries.update(unit["functions"])
    tables = [
        compile_c(ROOT / f"src/sdk/{file}.c", work / file)
        for file in (
            "gte_sine_table",
            "gte_square_root_table",
            "gte_inverse_root_table",
        )
    ]
    script, elf, binary = (work / f"pack.{suffix}" for suffix in ("ld", "elf", "bin"))
    script.write_text(
        f"_gp = {specs[target]['gp']};\n"
        f'INCLUDE "config/{target}.symbols.ld"\n'
        + "\n".join(f'INPUT("{obj}")' for obj in objects + tables)
        + f"\nSECTIONS {{ .text {CODE:#x} : SUBALIGN(4) {{ *(.text) }}\n"
        + "\n".join(
            f'.{name} {TABLE + offset:#x} : SUBALIGN(1) {{ "{obj}"(.data) }}'
            for name, offset, obj in zip(
                ("sine", "root", "inverse"), (0, ROOT_OFFSET, INVERSE_OFFSET), tables
            )
        )
        + "\n.unexpected : { *(.data .rodata .sdata .sbss .bss COMMON) }\n"
        + ".rel.dyn : { *(.rel.dyn) }\n"
        + "/DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) } }\n"
        + 'ASSERT(SIZEOF(.text) < 0x10000, "normalization code overlaps data")\n'
        + 'ASSERT(SIZEOF(.sine) == 2050 && SIZEOF(.root) == 384 && SIZEOF(.inverse) == 384, "wrong SDK table extents")\n'
        + 'ASSERT(SIZEOF(.unexpected) == 0 && SIZEOF(.rel.dyn) == 0, "unowned source section")\n'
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
            ".sine",
            "-j",
            ".root",
            "-j",
            ".inverse",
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
    if payload[TABLE - CODE :] != initial or any(
        not CODE <= names[n] < TABLE for n in entries
    ):
        raise ValueError("source code/table relocation differs")
    symbols = bindings(target)
    return payload, {symbols[name]: names[name] for name in entries}


class SumOverflow(Exception):
    pass


class NormalizeMachine(Machine):
    def sqrt_hook(self, cpu, address, size, data):
        # The common instruction hook handles both original and relocated code.
        pass

    def __init__(self, image, target, initial, sources=None, scalar=False):
        self.symbols = bindings(target)
        spec = json.loads((ROOT / "config/images.json").read_text())[target]
        super().__init__(
            image, gp=int(spec["gp"], 0), sqrt_address=self.symbols["SquareRoot0"]
        )
        self.scalar, self.routes = scalar, {}
        self.old_table = self.symbols["SdkSineTable"]
        self.table = TABLE if sources else self.old_table
        self.initial = initial
        self.visits = Counter()
        self.reads, self.events, self.on_sample = [], [], None
        if sources:
            payload, self.routes = sources
            self.load_source(CODE, payload)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.instruction, begin=CODE, end=TABLE - 1
            )
        self.names = {
            self.routes.get(self.symbols[n], self.symbols[n]): n
            for n in (*PUBLIC, *CONSUMERS)
        }
        for entry in self.routes:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        # One continuous original SDK group, including the twelve root alignment bytes.
        start = self.symbols["SquareRoot0"]
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.instruction, begin=start, end=start + 592 - 1
        )
        for name in CONSUMERS:
            at = self.symbols[name]
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.instruction, begin=at, end=at)
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_table)

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def instruction(self, cpu, address, size, data):
        if address in self.routes:
            return
        name = self.names.get(address)
        if name:
            self.visits[name] += 1
            if name == "GetTerrainHeight":
                self.events.append(
                    tuple(
                        signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4)
                    )
                )
        word = struct.unpack("<I", get(self, address, 4))[0]
        op, rs, rt, rd = (
            word >> 26,
            (word >> 21) & 31,
            (word >> 16) & 31,
            (word >> 11) & 31,
        )
        if op == 0 and word & 63 == 32:
            first, second = (
                signed(cpu.reg_read(mips.UC_MIPS_REG_0 + r)) for r in (rs, rt)
            )
            if not -2147483648 <= first + second <= 2147483647:
                raise SumOverflow((first, second))
        if op != 0x12:
            return
        if rs == 4:
            value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            self.gte[rd] = short(value) if rd in (8, 9, 10, 11) else value
            if rd == 30:
                self.gte[31] = leading(value)
        elif rs == 0:
            cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.gte[rd] & 0xFFFFFFFF)
        elif word in (0x4AA00428, 0x4B90003D):
            # Same bounded MAC arithmetic as HeightMachine.normal. IR saturation,
            # flags and RGB FIFO effects are outside this numerical model.
            for i in range(3):
                self.gte[25 + i] = signed(
                    self.gte[9 + i] ** 2
                    if word == 0x4AA00428
                    else self.gte[8] * self.gte[9 + i]
                )
        else:
            raise ValueError(f"unmodeled normalization COP2 {word:#x}")
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def read_table(self, cpu, access, address, size, value, data):
        at, old, table = map(memory_address, (address, self.old_table, self.table))
        if self.routes and old - GUARD <= at < old + TABLE_SIZE + GUARD:
            raise ValueError("independent root/normalizer read original table storage")
        if table - GUARD <= at < table + TABLE_SIZE + GUARD:
            if self.on_sample:
                action, self.on_sample = self.on_sample, None
                action(self)
            self.reads.append((at - table, bytes(get(self, address, size))))

    def reset(self):
        put(self, WORK, b"\x69" * 512)
        put(self, self.table - GUARD, b"\x53" * GUARD + self.initial + b"\x95" * GUARD)
        if self.routes:
            put(self, self.old_table - GUARD, b"\xd7" * (TABLE_SIZE + 2 * GUARD))
        self.gte[:] = [0] * 32
        self.reads, self.events, self.on_sample = [], [], None

    def snapshot(self):
        if self.routes and get(
            self, self.old_table - GUARD, TABLE_SIZE + 2 * GUARD
        ) != b"\xd7" * (TABLE_SIZE + 2 * GUARD):
            raise ValueError("source changed original root/normalization tables")
        return (
            bytes(get(self, WORK, 512)),
            bytes(get(self, self.table - GUARD, TABLE_SIZE + 2 * GUARD)),
            self.reads[:],
            self.events[:],
        )

    def call(self, name, *args):
        self.reads, self.events = [], []
        saved = [0x12340000 + i * 17 for i in range(len(SAVED))]
        for reg, value in zip(SAVED, saved):
            self.cpu.reg_write(reg, value)
        result = super().call(self.symbols[name], *args)
        if (
            self.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
            or self.cpu.reg_read(mips.UC_MIPS_REG_GP) != self.gp
            or [self.cpu.reg_read(r) for r in SAVED] != saved
        ):
            raise ValueError("normalization/consumer returning ABI differs")
        return result


def leading(value):
    value &= 0xFFFFFFFF
    return 32 - (value if value < 0x80000000 else value ^ 0xFFFFFFFF).bit_length()


def sample(initial, value, inverse=False):
    value = signed(value)
    even = leading(value) & ~1
    normalized = signed(value << (even - 24)) if even >= 24 else value >> (24 - even)
    offset = (INVERSE_OFFSET if inverse else ROOT_OFFSET) + (normalized - 64) * 2
    return struct.unpack_from("<h", initial, offset)[0], ((31 - even) >> 1) & 31, offset


def root_cases(machines, initial):
    rng = random.Random(0x6FCC0)
    values = set(range(-1024, 1025)) | {
        signed(rng.getrandbits(32)) for _ in range(2048)
    }
    for normalized, shift in itertools.product(range(64, 256), range(0, 25, 2)):
        value = normalized << shift
        if value <= 0x7FFFFFFF:
            values.update(
                signed(v) for v in (value - 1, value, value + 1, -value, ~value)
            )
    for value in sorted(values):
        traces = []
        for m in machines:
            m.reset()
            result = m.call("SquareRoot0", value)
            expected = (
                0
                if leading(value) == 32
                else (
                    (sample(initial, value)[0] << sample(initial, value)[1])
                    & 0xFFFFFFFF
                )
                >> 12
            )
            if result != expected:
                raise ValueError(
                    f"square-root arithmetic differs: {value, result, expected}"
                )
            root_reads = m.reads[:]
            expected_reads = (
                []
                if leading(value) == 32
                else [
                    (
                        sample(initial, value)[2],
                        struct.pack("<h", sample(initial, value)[0]),
                    )
                ]
            )
            if root_reads != expected_reads:
                raise ValueError("square-root signed table address/load width differs")
            inverse = m.call("InvSquareRoot", value, WORK + 32, WORK + 36)
            if leading(value) == 32:
                expected_inverse = (-1, b"\x69" * 8)
            else:
                mantissa, exponent, _ = sample(initial, value, True)
                expected_inverse = (1, struct.pack("<2i", mantissa, exponent))
            if (inverse, get(m, WORK + 32, 8)) != expected_inverse:
                raise ValueError(f"inverse-root output differs: {value}")
            traces.append((result, root_reads, inverse, m.snapshot()))
        same(traces, ("roots", value))
        same([m.gte[:] for m in machines[:3]], ("root COP2", value))
    return len(values)


def normalization_cases(machines, initial):
    edges = (-32768, -32767, -1, 0, 1, 181, 4096, 23170, 32767)
    vectors = list(itertools.product(edges, repeat=3))
    rng = random.Random(0x6FE50)
    vectors += [
        tuple(signed(rng.getrandbits(32)) for _ in range(3)) for _ in range(512)
    ]
    count = traps = 0
    for name, vector in itertools.product(PUBLIC[2:], vectors):
        traces = []
        small = name == "VectorNormalSS"
        output_format = "<3i" if name == "VectorNormal" else "<3h"
        components = tuple(short(v) for v in vector)
        square = sum(v * v for v in components)
        overflow = square > 0x7FFFFFFF
        for m in machines:
            m.reset()
            put(
                m,
                WORK + 64,
                struct.pack(
                    "<3h" if small else "<3i", *(components if small else vector)
                ),
            )
            before = bytearray(get(m, WORK, 512))
            trapped, operands = False, None
            try:
                result = m.call(name, WORK + 64, WORK + 128)
            except SumOverflow as error:
                trapped, result = True, None
                operands = error.args[0]
            if trapped != overflow:
                raise ValueError(f"normalization overflow differs: {name, vector}")
            if overflow:
                squares = tuple(v * v for v in components)
                expected_operands = (
                    squares[:2]
                    if sum(squares[:2]) > 0x7FFFFFFF
                    else (sum(squares[:2]), squares[2])
                )
                if operands != expected_operands:
                    raise ValueError(
                        "normalization sum trapped at a different ordered ADD"
                    )
            if not overflow:
                factor, exponent, _ = sample(initial, square, True)
                expected = tuple((v * factor) >> exponent for v in components)
                struct.pack_into(
                    output_format,
                    before,
                    128,
                    *(map(short, expected) if output_format == "<3h" else expected),
                )
                if result != square:
                    raise ValueError(
                        "normalizer did not return pre-normalization squared length"
                    )
            if get(m, WORK, 512) != before:
                raise ValueError(f"normalizer stores/guards differ: {name, vector}")
            traces.append((trapped, operands, result, m.snapshot()))
        same(traces, (name, vector))
        same([m.gte[:] for m in machines[:3]], ("normalization COP2", name, vector))
        count += 1
        traps += overflow
    return count, traps


def aliases(machines):
    count = 0
    for name, placement, vector in itertools.product(
        PUBLIC[2:],
        (-8, -4, 0, 2, 4, 8, 12, 64),
        ((0, 0, 0), (181, -4096, 32767), (1, -1, 1)),
    ):
        if name == "VectorNormal" and placement % 4:
            continue
        traces = []
        for m in machines:
            m.reset()
            put(
                m,
                WORK + 64,
                struct.pack("<3h" if name == "VectorNormalSS" else "<3i", *vector),
            )
            result = m.call(name, WORK + 64, WORK + 64 + placement)
            traces.append((result, m.snapshot()))
        same(traces, ("vector alias", name, placement, vector))
        count += 1
    for value, first, second in itertools.product(
        (0, -1, 1, 255, -255, 0x7FFFFFFF), (-128, -4, 0, 4, 376), (None, -128, 0, 4)
    ):
        traces = []
        for m in machines:
            m.reset()
            table = m.table + INVERSE_OFFSET
            result = m.call(
                "InvSquareRoot",
                value,
                table + first,
                WORK + 64 if second is None else table + second,
            )
            traces.append((result, m.snapshot()))
        same(traces, ("inverse alias", value, first, second))
        count += 1
    for name, placement in itertools.product(PUBLIC[2:], (-132, -128, -4, 0, 4, 376)):
        traces = []
        for m in machines:
            m.reset()
            put(
                m,
                WORK + 64,
                struct.pack(
                    "<3h" if name == "VectorNormalSS" else "<3i", 4096, -181, 23170
                ),
            )
            result = m.call(name, WORK + 64, m.table + INVERSE_OFFSET + placement)
            traces.append((result, m.snapshot()))
        same(traces, ("vector/table alias", name, placement))
        count += 1
    return count


def live_cases(machines):
    count = 0
    for name, value in itertools.product(PUBLIC, (0, 181, -4096)):
        traces = []
        for m in machines:
            m.reset()
            put(
                m,
                WORK + 64,
                struct.pack(
                    "<3h" if name == "VectorNormalSS" else "<3i", value, 17, -31
                ),
            )

            def mutate(current):
                put(current, WORK + 64, b"\x71" * 12)

            m.on_sample = mutate
            args = (
                (value,)
                if name == "SquareRoot0"
                else (value, WORK + 128, WORK + 132)
                if name == "InvSquareRoot"
                else (WORK + 64, WORK + 128)
            )
            result = m.call(name, *args)
            if m.on_sample and not (name in PUBLIC[:2] and value == 0):
                raise ValueError("live table-read mutation was not reached")
            traces.append((result, m.snapshot()))
        same(traces, ("live sample", name, value))
        count += 1
    return count


def consumer_state(machine):
    s = machine.symbols
    return (
        machine.snapshot(),
        bytes(get(machine, MAP, 1024)),
        bytes(get(machine, s["CurrentTerrain"], 28)),
        tuple(
            bytes(get(machine, s[n], 16))
            for n in (
                "TerrainRayPosition",
                "TerrainTraversalPosition",
                "ItemAimTracePosition",
                "GrappleAimTracePosition",
            )
        ),
    )


def prepare_terrain(machines, material=0, division=65535, slope=0):
    s = machines[0].symbols
    cell(
        machines,
        [node(y=10, dy=slope, material=material, division=division)],
        terrain_address=s["CurrentTerrain"],
        default_probe=s["TerrainDefaultProbe"],
    )
    for m in machines:
        for name in (
            "TerrainRayPosition",
            "TerrainTraversalPosition",
            "ItemAimTracePosition",
            "GrappleAimTracePosition",
        ):
            put(m, s[name], b"\x37" * 16)


def ray_call(m, name, direction, count, y=-1):
    put(m, WORK + 64, struct.pack("<4i", -37, y, 53, -197))
    put(m, WORK + 96, struct.pack("<4h", *direction, 12345))
    put(m, WORK + 128, struct.pack("<4i", 11, 3000, -13, 597))
    args = (
        (WORK + 64, WORK + 128, WORK + 96, count)
        if name == "TraceGrappleAim"
        else (WORK + 64, WORK + 96, count)
    )
    result = m.call(name, *args)
    return result, consumer_state(m)


def consumer_cases(machines):
    count = 0
    for name, direction, interval, material in itertools.product(
        RAYS,
        ((0, 0, 0), (128, 0, 0), (-127, 17, 127), (32767, 0, 1)),
        (-1, 0, 1, 3),
        (0, 0x100, 0x300, 0x8000),
    ):
        for m in machines:
            m.reset()
        prepare_terrain(machines, material, slope=11 if material == 0x8000 else 0)
        same(
            [ray_call(m, name, direction, interval) for m in machines],
            ("complete terrain consumer", name, direction, interval, material),
        )
        count += 1
    edges = (-2147483648, -32769, -32768, -1, 0, 1, 32767, 32768, 2147483647)
    for name, vector in itertools.product(
        ("GetVectorLength", "GetMapVectorLength"), itertools.product(edges, repeat=3)
    ):
        traces = []
        for m in machines:
            m.reset()
            result = m.call(name, *vector)
            traces.append((result, m.snapshot()))
        same(traces, (name, vector))
        count += 1
    return count


def carried(machines):
    for m in machines:
        m.reset()
    prepare_terrain(machines)
    for frame in range(96):
        if frame == 48:
            for m in machines:
                put(m, MAP + 0x10C, struct.pack("<H", 0x300))
        name = RAYS[frame % 4]
        direction = ((4096, -37, 181), (-4096, 17, 307), (181, 0, -4096))[frame % 3]
        same(
            [
                ray_call(m, name, direction, (-1, 0, 1)[frame % 3], -frame - 1)
                for m in machines
            ],
            ("carried aiming", frame),
        )
    return 96


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        s = bindings(target)
        start = (
            s["SdkSineTable"]
            - int(specs[target]["load"], 0)
            + specs[target]["header_size"]
        )
        initial = original[start : start + TABLE_SIZE]
        for offset, formula in (
            (ROOT_OFFSET, lambda n: math.isqrt(n << 18)),
            (INVERSE_OFFSET, lambda n: math.isqrt((1 << 30) // n)),
        ):
            if struct.unpack_from("<192h", initial, offset) != tuple(
                formula(n) for n in range(64, 256)
            ):
                raise ValueError("SDK root table integer construction differs")
        machines = [
            NormalizeMachine(original, target, initial),
            NormalizeMachine(rebuilt, target, initial),
            NormalizeMachine(
                original, target, initial, source_pack(target, initial, False)
            ),
            NormalizeMachine(
                original, target, initial, source_pack(target, initial, True), True
            ),
        ]
        for label, check in (
            ("root/inverse pairs", lambda ms: root_cases(ms, initial)),
            (
                "normalization cases / traps",
                lambda ms: normalization_cases(ms, initial),
            ),
            ("overlap cases", aliases),
            ("live sample cases", live_cases),
            ("complete game consumer cases", consumer_cases),
            ("carried aiming calls", carried),
        ):
            print(f"{target}: {check(machines)} {label} pass", flush=True)
        if not all(machines[3].visits[n] for n in (*PUBLIC, *CONSUMERS)) or any(
            m.visits != machines[0].visits for m in machines[1:]
        ):
            raise ValueError(
                "complete SDK and game source entries were not exercised equally"
            )


if __name__ == "__main__":
    main()
