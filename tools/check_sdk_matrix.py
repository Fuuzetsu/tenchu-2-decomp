#!/usr/bin/env python3
"""Check recovered matrix SDK bodies, aliases and complete vector/coordinate calls.

Four lanes run retail, rebuilt, relocated assembly and scalar companions. COP2
arithmetic is bounded; scalar buffer results do not imply GTE register equivalence.
No flags, hardware timing, rendered pixels or ordinary play are claimed.
"""

from collections import Counter
import itertools
import json
import random
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_assembly, compile_c, run
from check_geometry import ROOT, SOURCE_ARENA, Machine, memory_address, short, signed
from check_graphics import get, put
from check_sdk_coordinates import matrix
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import SAVED, same
from gte_matrix import BODIES, matrix_cop2

CODE, TABLE, WORK = SOURCE_ARENA, SOURCE_ARENA + 0x8000, 0x80180000
SDK = (
    "MulMatrix",
    "MulMatrix2",
    "ApplyMatrixSV",
    "ApplyMatrixLV",
    "ApplyMatrix",
    "SetRotMatrix",
    "SetTransMatrix",
)
CONSUMERS = ("GsMulCoord2", "GsMulCoord3", "GsSetLsMatrix", "RotateVectorS")
ENTRIES = (*SDK, *CONSUMERS, "RotMatrixYXZ")
TABLE_SIZE = 16384


def source_pack(target, table, scalar):
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    spec = json.loads((ROOT / "config/images.json").read_text())[target]
    selected = [
        u
        for u in units
        if set(ENTRIES).intersection(u.get("functions", ()))
        or u["source"] == "src/sdk/gte_rotation_table.c"
    ]
    work = ROOT / ".build/fixtures" / target / ("matrix_c" if scalar else "matrix_asm")
    objects, entries = [], set()
    for index, unit in enumerate(selected):
        source, kind = ROOT / unit["source"], unit.get("kind", "c")
        if scalar and set(SDK[:5]).intersection(unit.get("functions", ())):
            source, kind = ROOT / "nonmatching/sdk" / source.with_suffix(".c").name, "c"
        objects.append(
            compile_assembly(source, work / str(index))
            if kind == "asm"
            else compile_c(source, work / str(index), unit.get("gp_externs", ()))
        )
        entries.update(unit.get("functions", ()))
    if entries != set(ENTRIES):
        raise ValueError("incomplete matrix/consumer source pack")
    script, elf, binary = (work / ("pack." + s) for s in ("ld", "elf", "bin"))
    script.write_text(
        f'_gp = {spec["gp"]};\nINCLUDE "config/{target}.symbols.ld"\n'
        + "\n".join(f'INPUT("{obj}")' for obj in objects)
        + f"\nSECTIONS {{ .text {CODE:#x} : SUBALIGN(4) {{ *(.text) }}\n"
        + f".data {TABLE:#x} : SUBALIGN(4) {{ *(.data) }}\n"
        + ".unexpected : { *(.rodata .sdata .sbss .bss COMMON) }\n"
        + ".rel.dyn : { *(.rel.dyn) }\n"
        + "/DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) } }\n"
        + f'ASSERT(SIZEOF(.data) == {TABLE_SIZE}, "wrong rotation table extent")\n'
        + 'ASSERT(SIZEOF(.text) < 0x8000, "matrix source overlaps table")\n'
        + 'ASSERT(SIZEOF(.unexpected) == 0 && SIZEOF(.rel.dyn) == 0, "unowned matrix source section")\n'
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
    if payload[TABLE - CODE :] != table or any(
        not CODE <= names[n] < TABLE for n in ENTRIES
    ):
        raise ValueError("relocated matrix/consumer source or table differs")
    return payload, {name: names[name] for name in ENTRIES}


class MatrixMachine(Machine):
    def __init__(self, image, symbols, gp, table, source=None, scalar=False):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols, self.scalar = symbols, scalar
        self.entries, self.events = Counter(), []
        self.action, self.watching = None, False
        self.table = TABLE if source else symbols["SdkRotationTrig"]
        self.old_table = symbols["SdkRotationTrig"]
        self.source = bool(source)
        self.routes = source[1] if source else {n: symbols[n] for n in ENTRIES}
        if source:
            self.load_source(CODE, source[0])
            put(self, self.old_table, b"\xd3" * TABLE_SIZE)
        put(self, self.table, table)
        self.table_bytes = table
        for name in ENTRIES:
            at = self.routes[name]
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.enter, name, begin=at, end=at)
            if name in SDK and not (scalar and name in SDK[:5]):
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE,
                    self.cop2,
                    begin=at,
                    end=at + BODIES[symbols[name]] - 4,
                )
        # Unicorn's memory-write callback can retain a pending branch when a
        # return delay slot stores to memory (also seen by check_sdk_atan).
        # Observe CPU store instructions before execution instead. Unicorn still
        # executes every store; complete buffers and the returning ABI are checked.
        ranges = (
            [(CODE, source[0][: TABLE - CODE])]
            if source
            else [
                (symbols[name], get(self, symbols[name], BODIES[symbols[name]]))
                for name in SDK
            ]
        )
        for base, code in ranges:
            for offset in range(0, len(code), 4):
                instruction = struct.unpack_from("<I", code, offset)[0]
                if instruction >> 26 in (0x28, 0x29, 0x2B):
                    at = base + offset
                    self.cpu.hook_add(
                        unicorn.UC_HOOK_CODE,
                        self.cpu_store,
                        instruction,
                        begin=at,
                        end=at,
                    )
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_memory)

    def enter(self, cpu, address, size, name):
        self.entries[name] += 1

    def cpu_store(self, cpu, address, size, instruction):
        rs, rt = (instruction >> 21) & 31, (instruction >> 16) & 31
        at = cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
        width = {0x28: 1, 0x29: 2, 0x2B: 4}[instruction >> 26]
        self.write_memory(
            cpu, None, at, width, cpu.reg_read(mips.UC_MIPS_REG_0 + rt), None
        )

    def cop2(self, cpu, address, size, data):
        instruction = struct.unpack("<I", get(self, address, 4))[0]
        rs, rt = (instruction >> 21) & 31, (instruction >> 16) & 31
        if instruction >> 26 == 0x3A:
            at = cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            self.write_memory(cpu, None, at, 4, self.gte_data[rt] & 0xFFFFFFFF, None)
        if instruction >> 26 == 0x12 and rs == 6 and self.action:
            self.action(self, "publish")
        matrix_cop2(self, cpu, address, size, data)

    def write_memory(self, cpu, access, address, size, value, data):
        at = memory_address(address) - memory_address(WORK)
        if self.watching and 0 <= at < 512:
            self.events.append((at, size, value & ((1 << (8 * size)) - 1)))
            if self.action:
                self.action(self, "store")

    def read_memory(self, cpu, access, address, size, value, data):
        at, old = memory_address(address), memory_address(self.old_table)
        if self.source and max(at, old) < min(at + size, old + TABLE_SIZE):
            raise ValueError("relocated vector consumer read original rotation table")

    def reset(self, initial):
        put(self, WORK, bytes(initial))
        self.gte_control[:] = [0x12340000 + index for index in range(32)]
        self.gte_data[:] = [0x23450000 + index for index in range(32)]
        self.events, self.action = [], None

    def call(self, name, *args):
        saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
        for register, value in zip(SAVED, saved):
            self.cpu.reg_write(register, value)
        self.watching = True
        try:
            result = super().call(self.routes[name], *args)
        finally:
            self.watching = False
        if (
            self.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
            or self.cpu.reg_read(mips.UC_MIPS_REG_GP) != self.gp
            or [self.cpu.reg_read(r) for r in SAVED] != saved
        ):
            raise ValueError("matrix/consumer returning ABI differs")
        if get(self, self.table, TABLE_SIZE) != self.table_bytes or (
            self.source
            and get(self, self.old_table, TABLE_SIZE) != b"\xd3" * TABLE_SIZE
        ):
            raise ValueError("matrix/consumer changed original or relocated table")
        return result


def initial_state(first=0, second=1, right=192):
    data = bytearray((i * 31 + 57) & 255 for i in range(512))
    data[96:128] = matrix(first)
    data[right : right + 32] = matrix(second)
    return data


def rows(data, offset):
    return struct.unpack_from("<9h", data, offset)


def product(a, b):
    return [
        max(
            -32768,
            min(32767, sum(a[row * 3 + k] * b[k * 3 + col] for k in range(3)) >> 12),
        )
        for row in range(3)
        for col in range(3)
    ]


def apply(a, vector, name):
    if name == "ApplyMatrixLV":
        high = [short((abs(v) >> 15) * (-1 if v < 0 else 1)) for v in vector]
        low = [(abs(v) & 32767) * (-1 if v < 0 else 1) for v in vector]
        return [
            signed(
                (sum(a[row * 3 + k] * high[k] for k in range(3)) << 3)
                + (sum(a[row * 3 + k] * low[k] for k in range(3)) >> 12)
            )
            for row in range(3)
        ]
    result = [
        sum(a[row * 3 + k] * vector[k] for k in range(3)) >> 12 for row in range(3)
    ]
    return (
        [max(-32768, min(32767, v)) for v in result]
        if name == "ApplyMatrixSV"
        else result
    )


def check_states(machines, label):
    same([get(m, WORK, 512) for m in machines], label)
    same([(m.gte_control[:], m.gte_data[:]) for m in machines[:3]], (label, "COP2"))


def multiplication_cases(machines):
    count = 0
    for first, second, delta, name in itertools.product(
        range(5), range(5), (-28, -16, -4, 0, 4, 16, 28, 32, 96), SDK[:2]
    ):
        right = 96 + delta
        initial = initial_state(first, second, right)
        result = product(rows(initial, 96), rows(initial, right))
        output = 96 if name == "MulMatrix" else right
        expected = bytearray(initial)
        struct.pack_into("<10h", expected, output, *result, -1 if result[-1] < 0 else 0)
        for machine in machines:
            machine.reset(initial)
            returned = machine.call(name, WORK + 96, WORK + right)
            if returned != signed(WORK + output) or get(machine, WORK, 512) != expected:
                raise ValueError(
                    f"matrix product/saturation/padding differs: {first, second, delta, name}"
                )
            if [at - output for at, _, _ in machine.events] != [0, 12, 4, 8, 16]:
                raise ValueError("matrix packed store order differs")
        check_states(machines, (first, second, delta, name))
        count += 1
    return count


def application_cases(machines):
    rng = random.Random(0x73010)
    edges = (
        -2147483648,
        -2147483647,
        -1073741825,
        -1073741824,
        -32769,
        -32768,
        -32767,
        -1,
        0,
        1,
        32767,
        32768,
        32769,
        1073741823,
        1073741824,
        2147483647,
    )
    vectors = list(itertools.product(edges, repeat=3))
    vectors += [
        tuple(signed(rng.getrandbits(32)) for _ in range(3)) for _ in range(256)
    ]
    count = 0
    for name in SDK[2:5]:
        for index, vector in enumerate(vectors):
            initial = initial_state(index % 5)
            if name != "ApplyMatrixLV":
                vector = tuple(short(v) for v in vector)
            struct.pack_into(
                "<3i" if name == "ApplyMatrixLV" else "<3h", initial, 192, *vector
            )
            expected = bytearray(initial)
            struct.pack_into(
                "<3h" if name == "ApplyMatrixSV" else "<3i",
                expected,
                320,
                *apply(rows(initial, 96), vector, name),
            )
            for lane, machine in enumerate(machines):
                machine.reset(initial)
                if (
                    machine.call(name, WORK + 96, WORK + 192, WORK + 320)
                    != signed(WORK + 320)
                    or get(machine, WORK, 512) != expected
                ):
                    raise ValueError(
                        f"matrix vector arithmetic differs: {name, index, vector}; "
                        f"lane {lane}, expected {expected[320:332].hex()}, "
                        f"got {get(machine, WORK + 320, 12).hex()}"
                    )
                width = 2 if name == "ApplyMatrixSV" else 4
                if [(at - 320, size) for at, size, _ in machine.events] != [
                    (index * width, width) for index in range(3)
                ]:
                    raise ValueError("matrix vector output store order differs")
            check_states(machines, (name, index))
            count += 1
    return count


def overlap_cases(machines):
    count = 0
    for pattern, source, output, name in itertools.product(
        range(5),
        (92, 96, 100, 108, 112, 116, 128, 192),
        (80, 92, 96, 100, 108, 112, 116, 124, 128, 188, 192, 196, 204),
        SDK[2:5],
    ):
        initial = initial_state(pattern)
        vector = struct.unpack_from(
            "<3i" if name == "ApplyMatrixLV" else "<3h", initial, source
        )
        expected = bytearray(initial)
        struct.pack_into(
            "<3h" if name == "ApplyMatrixSV" else "<3i",
            expected,
            output,
            *apply(rows(initial, 96), vector, name),
        )
        for machine in machines:
            machine.reset(initial)
            machine.call(name, WORK + 96, WORK + source, WORK + output)
            if get(machine, WORK, 512) != expected:
                raise ValueError(
                    f"matrix input/output alias differs: {pattern, source, output, name}"
                )
        check_states(machines, (pattern, source, output, name))
        count += 1
    return count


def live_cases(machines):
    count = 0
    for pattern, name in itertools.product(range(5), SDK[:5]):
        initial = initial_state(pattern, pattern + 1)
        baseline = []
        for machine in machines:
            machine.reset(initial)
            args = (WORK + 96, WORK + 192) + (() if name in SDK[:2] else (WORK + 320,))
            machine.call(name, *args)
            baseline.append(get(machine, WORK, 512))
            machine.reset(initial)
            changed = 192 if name == "MulMatrix" else 96

            def mutate(current, event):
                if event == "store":
                    put(current, WORK + changed, b"\x83" * 32)
                    current.action = None

            machine.action = mutate
            machine.call(name, *args)
            expected = bytearray(baseline[-1])
            expected[changed : changed + 32] = b"\x83" * 32
            if machine.action is not None or get(machine, WORK, 512) != expected:
                raise ValueError("matrix late input mutation changed captured results")
        check_states(machines, (pattern, name, "live"))
        count += 1
    return count


def publication_cases(machines):
    count = 0
    for pattern, name, live in itertools.product(
        range(5), (*SDK[-2:], "GsSetLsMatrix"), (False, True)
    ):
        initial = initial_state(pattern)
        for machine in machines:
            machine.reset(initial)
            controls = machine.gte_control[:]
            if name != "SetTransMatrix":
                controls[:5] = list(struct.unpack_from("<4Ih", initial, 96))
            if name != "SetRotMatrix":
                controls[5:8] = list(struct.unpack_from("<3I", initial, 116))

            def mutate(current, event):
                if event == "publish":
                    put(current, WORK + 96, b"\x83" * 32)
                    current.action = None

            if live:
                machine.action = mutate
                if name == "GsSetLsMatrix":
                    controls[5:8] = [0x83838383] * 3
            machine.call(name, WORK + 96)
            expected = bytearray(initial)
            if live:
                expected[96:128] = b"\x83" * 32
            if machine.gte_control != controls or get(machine, WORK, 512) != expected:
                raise ValueError("matrix publication/snapshot order differs")
        check_states(machines, (pattern, name, live))
        count += 1
    return count


def consumer_cases(machines):
    count = 0
    for first, second, delta, name in itertools.product(
        range(5), range(5), (-28, -16, -4, 0, 4, 16, 28, 32, 96), CONSUMERS[:2]
    ):
        initial = initial_state(first, second, 96 + delta)
        for machine in machines:
            machine.reset(initial)
            machine.call(name, WORK + 96, WORK + 96 + delta)
        check_states(machines, (first, second, delta, name))
        count += 1
    for machine in machines:
        machine.reset(initial_state())
    for frame in range(256):
        angles = (short(frame * 719), short(frame * -1103), short(frame * 313))
        for machine in machines:
            machine.call("RotateVectorS", WORK + 320, *angles)
        check_states(machines, (frame, "carried vector"))
    return count, 256


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols, spec = bindings(target), specs[target]
        offset = symbols["SdkRotationTrig"] - int(spec["load"], 0) + 2048
        table = original[offset : offset + TABLE_SIZE]
        asm, scalar = (
            source_pack(target, table, False),
            source_pack(target, table, True),
        )
        machines = [
            MatrixMachine(image, symbols, int(spec["gp"], 0), table, source, companion)
            for image, source, companion in (
                (original, None, False),
                (rebuilt, None, False),
                (original, asm, False),
                (original, scalar, True),
            )
        ]
        for label, check in (
            ("products", multiplication_cases),
            ("applications", application_cases),
            ("aliases", overlap_cases),
            ("live captures", live_cases),
            ("publications", publication_cases),
            ("consumers/carried vectors", consumer_cases),
        ):
            print(
                f"{target}: {check(machines)} matrix {label} pass four lanes",
                flush=True,
            )
        if not all(machines[0].entries[n] for n in ENTRIES) or any(
            m.entries != machines[0].entries for m in machines[1:]
        ):
            raise ValueError("matrix/consumer entries were not exercised equally")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
