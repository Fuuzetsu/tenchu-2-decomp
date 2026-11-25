#!/usr/bin/env python3
"""Check SDK coordinate C, stored-parent aliases and live matrix composition.

Actual SetRotMatrix/SetTransMatrix/ApplyMatrixLV/MulMatrix2 instructions execute
with a bounded matrix-only COP2 model. Flags, timing, pixels and ordinary play
are outside this checker. The default-compiler initializer is a nonmatching draft.
"""

from collections import Counter
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, SOURCE_ARENA, memory_address, short
from check_graphics import get, put
import check_models as models
import check_sdk_euler as euler
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import TrialMachine, same

IDENTITY, WORK = SOURCE_ARENA + 0xF000, 0x80180000
EXTRA_ENTRIES = ("GsInitCoordinate2", "GsSetLsMatrix", "GsMulCoord2")
CALLEES = ("SetRotMatrix", "SetTransMatrix", "ApplyMatrixLV", "MulMatrix2")


class CoordinateMachine(TrialMachine):
    def __init__(self, image, symbols, gp, sources=()):
        self.old_identity = symbols["GsIDMATRIX"]
        self.identity = IDENTITY if sources else self.old_identity
        local = dict(symbols, SDKIdentityMatrix=self.identity)
        super().__init__(image, local, gp, sources, model_coordinates=True)
        self.independent = bool(sources)
        self.entries = Counter()
        self.events, self.mutate = [], None
        for base, _, routes in sources:
            for original, offset in routes:
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE,
                    self.observe,
                    original,
                    begin=base + offset,
                    end=base + offset,
                )
        for name, size in (
            ("SetRotMatrix", 48),
            ("SetTransMatrix", 32),
            ("ApplyMatrixLV", 352),
            ("MulMatrix2", 268),
        ):
            at = symbols[name]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.matrix_cop2, begin=at, end=at + size - 4
            )
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.callee, name, begin=at, end=at)
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_identity)
        self.identity_reads = []

    def observe(self, cpu, address, size, original):
        self.entries[original] += 1

    def read_identity(self, cpu, access, address, size, value, data):
        at, old = memory_address(address), memory_address(self.old_identity)
        if self.independent and old <= at < old + 32:
            raise ValueError("independent initializer read original identity storage")
        identity = memory_address(self.identity)
        if identity <= at < identity + 32:
            self.identity_reads.append((at - identity, size, get(self, address, size)))

    def callee(self, cpu, address, size, name):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + index) for index in range(3)]
        if self.mutate and self.mutate[0] == name:
            put(self, self.mutate[1], self.mutate[2])
        self.events.append((name, args[0], get(self, args[0], 32)))

    def matrix_cop2(self, cpu, address, size, data):
        instruction = struct.unpack("<I", get(self, address, 4))[0]
        op = instruction >> 26
        rs, rt, rd = ((instruction >> shift) & 31 for shift in (21, 16, 11))
        if op == 0x3A:
            at = cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            put(self, at, struct.pack("<I", self.gte_data[rt] & 0xFFFFFFFF))
        elif op != 0x12:
            return
        elif rs == 6:
            value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            self.gte_control[rd] = short(value) if rd == 4 else value
        elif rs == 4:
            value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            self.gte_data[rd] = short(value) if rd in (9, 10, 11) else value
        elif rs == 0:
            cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.gte_data[rd] & 0xFFFFFFFF)
        elif instruction in (0x4A41E012, 0x4A49E012, 0x4A486012):
            rotation = [
                short(value >> shift)
                for value in self.gte_control[:5]
                for shift in (0, 16)
            ][:9]
            vector = (
                [
                    short(self.gte_data[0]),
                    short(self.gte_data[0] >> 16),
                    short(self.gte_data[1]),
                ]
                if instruction == 0x4A486012
                else [short(self.gte_data[index]) for index in (9, 10, 11)]
            )
            shift = 0 if instruction == 0x4A41E012 else 12
            for row in range(3):
                # Three signed-halfword products fit the GTE's 44-bit MAC.
                value = (
                    sum(
                        rotation[row * 3 + column] * vector[column]
                        for column in range(3)
                    )
                    >> shift
                )
                self.gte_data[25 + row] = value & 0xFFFFFFFF
                self.gte_data[9 + row] = max(-32768, min(32767, value))
        else:
            raise ValueError(f"unmodeled matrix COP2 instruction {instruction:#x}")
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def call(self, address, *args, **kwargs):
        self.events, self.identity_reads = [], []
        return super().call(address, *args, **kwargs)


def matrix(index):
    rows = (
        (4096, 0, 0, 0, 4096, 0, 0, 0, 4096),
        (0, 4096, 0, -4096, 0, 0, 0, 0, 4096),
        (-32768, 32767, -32768, 32767, -32768, 32767, -1, 1, -1),
        (0,) * 9,
        (113, -197, 307, -431, 521, -619, 733, -859, 997),
    )
    return struct.pack(
        "<9hH3i", *rows[index % len(rows)], 0xA759, -2147483648, 2147483647, -17
    )


def initialize_cases(machines):
    count = 0
    for pattern, placement, parent_kind in itertools.product(
        range(3), (None, -64, -32, -4, 0, 4, 16, 28, 32), range(6)
    ):
        traces = []
        for machine in machines:
            regions = {
                WORK: bytearray((index * 19 + 37) & 255 for index in range(512)),
                machine.identity - 192: bytearray(
                    (index * 31 + 73) & 255 for index in range(512)
                ),
            }
            identity_start = machine.identity - 192
            regions[identity_start][192:224] = matrix(pattern)
            coordinate = (
                WORK + 64 if placement is None else machine.identity + placement
            )
            parent = (0, 1, WORK + 320, coordinate, coordinate - 4, coordinate + 4)[
                parent_kind
            ]
            for start, contents in regions.items():
                put(machine, start, bytes(contents))
            if machine.independent:
                put(machine, machine.old_identity, b"\xd3" * 32)

            def read(at, size):
                return next(
                    bytes(contents[at - start : at - start + size])
                    for start, contents in regions.items()
                    if start <= at <= start + len(contents) - size
                )

            def write(at, contents):
                start = next(
                    start
                    for start, region in regions.items()
                    if start <= at <= start + len(region) - len(contents)
                )
                regions[start][at - start : at - start + len(contents)] = contents

            expected_reads = []
            for offset, size in ((0, 12), (12, 12), (24, 8)):
                values = read(machine.identity + offset, size)
                expected_reads.extend(
                    (offset + at, 4, values[at : at + 4]) for at in range(0, size, 4)
                )
                write(coordinate + 4 + offset, values)
            write(coordinate + 72, struct.pack("<I", parent))
            write(coordinate, bytes(4))
            if parent >= 2:
                parent = struct.unpack("<I", read(coordinate + 72, 4))[0]
                write(parent + 76, struct.pack("<I", coordinate))
            machine.call("GsInitCoordinate2", parent, coordinate)
            for start, contents in regions.items():
                if get(machine, start, len(contents)) != contents:
                    raise ValueError(
                        f"coordinate copy/parent/retention differs: {pattern}, {placement}, {parent_kind}"
                    )
            # A parent reload can itself be inside identity storage in overlap
            # cases; verify the eight copy samples before any such later read.
            if machine.identity_reads[:8] != expected_reads:
                raise ValueError("coordinate identity-copy sample order differs")
            traces.append(machine.identity_reads[:8])
        # Relocated pointer bytes are input-dependent only in the parent record,
        # which is written after all identity reads; sampled identity bytes agree.
        same(traces, (pattern, placement, parent_kind, "identity samples"))
        count += 1
    return count


def publication_cases(machines):
    count = 0
    for pattern, change in itertools.product(range(5), (False, True)):
        initial = b"\x71" * 32 + matrix(pattern) + b"\x8e" * 32
        for machine in machines:
            put(machine, WORK, initial)
            machine.gte_control[:] = [0x11110000 + index for index in range(32)]
            changed = struct.pack("<3i", -7, -2147483648, 2147483647)
            machine.mutate = ("SetTransMatrix", WORK + 52, changed) if change else None
            machine.call("GsSetLsMatrix", WORK + 32)
            expected = bytearray(initial)
            if change:
                expected[52:64] = changed
            rotation = list(struct.unpack_from("<4Ih", initial, 32))
            translation = list(struct.unpack_from("<3I", expected, 52))
            if (
                get(machine, WORK, len(initial)) != expected
                or machine.gte_control[:8] != rotation + translation
                or machine.gte_control[8:]
                != [0x11110000 + index for index in range(8, 32)]
                or [event[0] for event in machine.events]
                != ["SetRotMatrix", "SetTransMatrix"]
            ):
                raise ValueError("matrix publication/live translation differs")
            machine.mutate = None
        count += 1
    return count


def composition_cases(machines, *, function="GsMulCoord2"):
    multiply = "MulMatrix" if function == "GsMulCoord3" else "MulMatrix2"
    count = 0
    for first, second, delta, change in itertools.product(
        range(5), range(5), (None, -28, -16, -4, 0, 4, 16, 28, 32), (False, True)
    ):
        parent = WORK + 96
        local = WORK + 192 if delta is None else parent + delta
        initial = bytearray(b"\x59" * 320)
        initial[96:128] = matrix(first)
        initial[local - WORK : local - WORK + 32] = matrix(second)
        states = []
        for machine in machines:
            put(machine, WORK, bytes(initial))
            machine.gte_control[:] = [0] * 32
            machine.gte_data[:] = [0] * 32
            machine.mutate = (
                (
                    multiply,
                    parent + 20,
                    struct.pack("<3i", 0x7FFFFFFF, -1, -2147483648),
                )
                if change
                else None
            )
            machine.call(function, parent, local)
            if [event[0] for event in machine.events] != [
                "ApplyMatrixLV",
                multiply,
            ]:
                raise ValueError("matrix composition call order differs")
            after = get(machine, WORK, len(initial))
            output = parent if function == "GsMulCoord3" else local
            allowed = set(range(output - WORK, output - WORK + 32))
            if change:
                allowed.update(range(116, 128))
            if any(
                before != after[index]
                for index, before in enumerate(initial)
                if index not in allowed
            ):
                raise ValueError("matrix composition changed its guards/parent")
            states.append(
                (after, machine.events, machine.gte_control[:], machine.gte_data[:])
            )
            machine.mutate = None
        same(states, (first, second, delta, change, "matrix composition"))
        count += 1
    return count


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols = dict(models.MAIN_SYMBOLS) | bindings(target)
        if target == "trial.exe":
            symbols.update(
                MemoryBase=0x800DB000,
                MemoryCapacity=0x483FE,
                SDKIdentityMatrix=0x800CA770,
            )
        spec = specs[target]
        offset = symbols["SdkRotationTrig"] - int(spec["load"], 0) + spec["header_size"]
        table = original[offset : offset + euler.TABLE_BYTES]
        sources = euler.source_pack(
            target,
            table,
            False,
            extra_entries=EXTRA_ENTRIES,
            extra_units=(
                {
                    "source": "nonmatching/sdk/gs_coordinate.c",
                    "functions": ["GsInitCoordinate2"],
                },
            ),
            extra_symbols={"GsIDMATRIX": IDENTITY},
        )
        machines = [
            CoordinateMachine(image, symbols, int(spec["gp"], 0), source)
            for image, source in ((original, ()), (rebuilt, ()), (original, sources))
        ]
        initialization = initialize_cases(machines)
        publication = publication_cases(machines)
        composition = composition_cases(machines)
        for machine in machines:
            put(machine, machine.identity, models.IDENTITY_MATRIX)
            models.check_coordinates([machine], machine.symbols)
            models.check_creation([machine], machine.symbols)
        lifetime = euler.model_lifetime(machines, symbols, initialize_identity=False)
        for machine in machines[2:]:
            if any(
                not machine.entries[symbols[name]]
                for name in (*euler.ENTRIES, *EXTRA_ENTRIES)
            ):
                raise ValueError("independent coordinate/model source was not executed")
        print(
            f"{target}: {initialization} initializer aliases / {publication} publications / {composition} compositions, 18 coordinate / 16 creation-release cases and {lifetime} model updates pass original, rebuilt and independent source; bounded matrix COP2",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
