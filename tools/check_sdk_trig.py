#!/usr/bin/env python3
"""Check the complete PsyQ sine/cosine objects and their game movement consumers.

Retail, rebuilt and independently linked C execute without supplied math callees.
The source lane moves the quarter table and rejects original-address reads.
These CPU arithmetic checks do not establish physics, rendering or ordinary play.
"""

import itertools
import json
import re
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_c, run
from check_actor_thinking import ThinkingMachine
from check_geometry import ROOT, SOURCE_ARENA, memory_address, short, signed
from check_graphics import get, put
from check_trial_camera import verified_images

CODE, TABLE, OUTPUT = SOURCE_ARENA, SOURCE_ARENA + 0x8000, 0x80190010
TABLE_BYTES, GUARD = 2050, 32
ENTRIES = ("rsin", "sin_1", "rcos", "GetMoveSpeed", "GetMoveVector")


def bindings(target):
    return {
        name: int(at, 16)
        for name, at in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / f"config/{target}.symbols.ld").read_text(),
        )
    }


def source_pack(target, initial):
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    selected = [
        u
        for u in units
        if set(ENTRIES).intersection(u.get("functions", ()))
        or u["source"] == "src/sdk/gte_sine_table.c"
    ]
    work = ROOT / ".build/fixtures" / target.replace(".", "_") / "sdk_trig"
    objects = [
        compile_c(ROOT / u["source"], work / str(i), u.get("gp_externs", ()))
        for i, u in enumerate(selected)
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
        + f'ASSERT(SIZEOF(.data) == {TABLE_BYTES}, "wrong quarter-table extent")\n'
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
    if names["SdkSineTable"] != TABLE or payload[TABLE - CODE :] != initial:
        raise ValueError("independent C quarter table differs from retail")
    if any(not CODE <= names[name] < TABLE for name in ENTRIES):
        raise ValueError("source consumer was not independently linked")
    return payload, names


class TrigMachine(ThinkingMachine):
    def __init__(self, image, symbols, gp, source=None):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols, self.routes = symbols, {}
        self.original_table = symbols["SdkSineTable"]
        self.table = TABLE if source else self.original_table
        if source:
            payload, names = source
            self.load_source(CODE, payload)
            self.routes = {symbols[name]: names[name] for name in ENTRIES}
            for original in self.routes:
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
                )
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_table)
        # This Unicorn build faults after observing the delay-slot stack store.
        # Check returning ABI separately and observe non-stack RAM.
        for first, last in ((0, 0x1FDFFF), (0x1000000, 0x10FFFFF)):
            self.cpu.hook_add(
                unicorn.UC_HOOK_MEM_WRITE,
                self.write_memory,
                begin=first,
                end=last,
            )
        self.reads, self.writes = [], []

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def read_table(self, cpu, access, address, size, value, data):
        at = memory_address(address)
        old, current = memory_address(self.original_table), memory_address(self.table)
        if self.routes and old - GUARD <= at < old + TABLE_BYTES + GUARD:
            raise ValueError("source math read the original quarter table")
        if current - GUARD <= at < current + TABLE_BYTES + GUARD:
            if size != 2 or (at - current) % 2:
                raise ValueError("quarter table was not read as signed halfwords")
            self.reads.append((at - current) // 2)

    def write_memory(self, cpu, access, address, size, value, data):
        at = memory_address(address)
        if not 0x1FE000 <= at < 0x1FF000:
            self.writes.append((at, size))

    def call_entry(self, name, *args):
        self.reads.clear()
        self.writes.clear()
        try:
            return self.checked_call(self.symbols[name], *args)
        except unicorn.UcError as error:
            pc = self.cpu.reg_read(mips.UC_MIPS_REG_PC)
            raise ValueError(
                f"{name}{args} failed at {pc:#x}; source={bool(self.routes)}"
            ) from error

    def install(self, values):
        self.contents = (
            b"\xa7" * GUARD + struct.pack("<1025h", *values) + b"\x69" * GUARD
        )
        put(self, self.table - GUARD, self.contents)
        if self.routes:
            put(self, self.original_table - GUARD, b"\xd3" * len(self.contents))


def lookup(name, angle):
    angle = signed(angle)
    sign = -1 if name == "rsin" and angle < 0 else 1
    phase = angle if name == "sin_1" else abs(angle) & 4095
    if name == "rcos":
        if phase <= 1024:
            return 1024 - phase, 1
        if phase <= 2048:
            return phase - 1024, -1
        if phase <= 3072:
            return 3072 - phase, -1
        return phase - 3072, 1
    if phase <= 1024:
        return phase, sign
    if phase <= 2048:
        return 2048 - phase, sign
    if phase <= 3072:
        return phase - 2048, -sign
    return 4096 - phase, -sign


def expected_value(contents, name, angle):
    index, sign = lookup(name, angle)
    return struct.unpack_from("<h", contents, GUARD + index * 2)[0] * sign, index


def scalar_cases(machines, values):
    for machine in machines:
        machine.install(values)
    count = 0
    # Every phase at six signed/full-width bases, including both INT limits.
    cases = (
        (name, base + phase)
        for base, phase, name in itertools.product(
            (0, 0x10000, 0x12345000, 0x7FFFF000, 0x80000000, 0xFFFFF000),
            range(4096),
            ("rsin", "rcos"),
        )
    )
    helpers = (("sin_1", phase) for phase in range(-8, 4105))
    for name, angle in itertools.chain(cases, helpers):
        expected, index = expected_value(machines[0].contents, name, angle)
        for machine in machines:
            result = machine.call_entry(name, angle)
            if result != expected or machine.reads != [index] or machine.writes:
                raise ValueError(
                    f"{name}({angle:#x}): value/index/retained state differs"
                )
        count += 1
    for machine in machines:
        if (
            get(machine, machine.table - GUARD, len(machine.contents))
            != machine.contents
        ):
            raise ValueError("scalar trig changed the quarter table or guards")
    return count


def movement_cases(machines, values):
    count = 0
    cases = itertools.product(
        ("GetMoveSpeed", "GetMoveVector"),
        (-65537, -32768, -1, 0, 317, 32767, 65535),
        (-32768, -1, 0, 32767),
        (-65537, -4096, -1024, -1, 0, 1024, 4095, 32767, 65535),
        (None, -8, 0, 512 * 2, 1024 * 2),
    )
    for name, forward, side, angle, alias in cases:
        for machine in machines:
            machine.install(values)
            sine, first = expected_value(machine.contents, "rsin", short(angle))
            cosine, second = expected_value(machine.contents, "rcos", short(angle))
            sine, cosine = -sine, -cosine
            if name == "GetMoveSpeed":
                sine, cosine = short(sine), short(cosine)
            x = signed(sine * short(forward) - cosine * short(side))
            z = signed(cosine * short(forward) + sine * short(side))
            if alias is None:
                output, base = OUTPUT, OUTPUT - GUARD
                before = bytes((i * 31 + 7) & 255 for i in range(16 + GUARD * 2))
                put(machine, base, before)
            else:
                base, output = machine.table - GUARD, machine.table + alias
                before = machine.contents
            expected = bytearray(before)
            offset = output - base
            if name == "GetMoveSpeed":
                struct.pack_into("<h", expected, offset, short(x >> 12))
                struct.pack_into("<h", expected, offset + 4, short(z >> 12))
            else:
                struct.pack_into("<3i", expected, offset, x, 0, z)
            machine.call_entry(name, output, forward, side, angle)
            if machine.reads != [first, second]:
                raise ValueError(
                    "movement did not sample both trig values before writing"
                )
            if get(machine, base, len(expected)) != expected:
                raise ValueError(
                    "movement arithmetic, narrowing or retained fields differ"
                )
            if any(
                not memory_address(output) <= at < memory_address(output) + 12
                for at, _ in machine.writes
            ):
                raise ValueError("movement wrote outside its output")
            if (
                alias is None
                and get(machine, machine.table - GUARD, len(machine.contents))
                != machine.contents
            ):
                raise ValueError("movement changed a separate quarter table")
        count += 1
    return count


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols, gp = bindings(target), int(specs[target]["gp"], 0)
        offset = symbols["SdkSineTable"] - int(specs[target]["load"], 0) + 2048
        initial = original[offset : offset + TABLE_BYTES]
        source = source_pack(target, initial)
        machines = [
            TrigMachine(original, symbols, gp),
            TrigMachine(rebuilt, symbols, gp),
            TrigMachine(original, symbols, gp, source),
        ]
        authored = [short(i * 977 + 12345) for i in range(1025)]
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
            scalar = scalar_cases(machines, values)
            movement = movement_cases(machines, values)
            print(
                f"{target} {label} trig: {scalar} scalar / {movement} movement+alias cases pass",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
