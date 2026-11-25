#!/usr/bin/env python3
"""Check YXZ/ZYX source, live packed-table reads and model coordinate lifetimes.

Four lanes execute original, rebuilt, relocated assembly and scalar C companions.
No matrix replies, GTE operations, rendering or ordinary-play evidence are supplied
or claimed by these CPU-only constructor/model cases.
"""

from collections import Counter
import itertools
import json
import random
import struct
import subprocess

import unicorn

from build import PREFIX, compile_assembly, compile_c, run
from check_geometry import ROOT, SOURCE_ARENA, memory_address, short, signed
from check_graphics import get, put
import check_memory as memory
import check_models as models
from check_sdk_rotation import GUARD, TABLE_BYTES, matrix_bytes
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import TrialMachine, same

CODE, TABLE, WORK = SOURCE_ARENA, SOURCE_ARENA + 0x8000, 0x80190000
ORDERS = ("YXZ", "ZYX")
ENTRIES = (
    "RotMatrixYXZ",
    "RotMatrixZYX",
    "InitModelPart",
    "UpdateModelPart",
    "UpdateModelPartZYX",
    "CreateModelInstance",
    "FreeModelInstance",
)


def source_pack(
    target,
    table,
    scalar,
    *,
    extra_entries=(),
    extra_units=(),
    extra_symbols=None,
    rodata_bytes=0,
):
    wanted = set(ENTRIES) | set(extra_entries)
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    selected = [
        unit
        for unit in units
        if wanted.intersection(unit.get("functions", ()))
        or unit["source"] == "src/sdk/gte_rotation_table.c"
    ]
    selected.extend(extra_units)
    work = (
        ROOT
        / ".build/fixtures"
        / target.replace(".", "_")
        / (
            ("euler_c" if scalar else "euler_asm")
            + ("_coordinates" if extra_entries else "")
            + ("_view" if rodata_bytes else "")
        )
    )
    objects, entries = [], set()
    for index, unit in enumerate(selected):
        source, kind = ROOT / unit["source"], unit.get("kind", "c")
        if scalar and kind == "asm":
            source, kind = ROOT / "nonmatching/sdk" / source.with_suffix(".c").name, "c"
        objects.append(
            compile_assembly(source, work / str(index))
            if kind == "asm"
            else compile_c(source, work / str(index), unit.get("gp_externs", ()))
        )
        entries.update(unit.get("functions", ()))
    if entries != wanted:
        raise ValueError("incomplete constructor/model source pack")
    spec = json.loads((ROOT / "config/images.json").read_text())[target]
    script, elf, binary = (work / f"pack.{suffix}" for suffix in ("ld", "elf", "bin"))
    script.write_text(
        f"_gp = {spec['gp']};\n"
        f'INCLUDE "config/{target}.symbols.ld"\n'
        + "".join(
            f"{name} = {address:#x};\n"
            for name, address in (extra_symbols or {}).items()
        )
        + "\n".join(f'INPUT("{obj}")' for obj in objects)
        + f"\nSECTIONS {{ .text {CODE:#x} : SUBALIGN(4) {{ *(.text) }}\n"
        + ".rodata : SUBALIGN(4) { *(.rodata) }\n"
        + f".data {TABLE:#x} : SUBALIGN(4) {{ *(.data) }}\n"
        + ".unexpected : { *(.sdata .sbss .bss COMMON) }\n"
        + ".rel.dyn : { *(.rel.dyn) }\n"
        + "/DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) } }\n"
        + f'ASSERT(SIZEOF(.data) == {TABLE_BYTES}, "wrong packed trig extent")\n'
        + f'ASSERT(SIZEOF(.rodata) == {rodata_bytes}, "wrong source rodata extent")\n'
        + f'ASSERT(ADDR(.rodata) + SIZEOF(.rodata) <= {TABLE}, "source overlaps trig")\n'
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
    if (
        names["SdkRotationTrig"] != TABLE
        or payload[TABLE - CODE :] != table
        or any(not CODE <= names[name] < TABLE - GUARD for name in entries)
    ):
        raise ValueError("relocated constructor code/table differs")
    symbols = bindings(target)
    return [(CODE, payload, [(symbols[name], names[name] - CODE) for name in entries])]


class EulerTrace:
    def __init__(self, machine, sources):
        self.machine = machine
        self.old_table = machine.symbols["SdkRotationTrig"]
        self.table = TABLE if sources else self.old_table
        self.entries = Counter()
        self.independent = bool(sources)
        for base, _, routes in sources:
            for old, offset in routes:
                machine.cpu.hook_add(
                    unicorn.UC_HOOK_CODE,
                    self.observe,
                    old,
                    begin=base + offset,
                    end=base + offset,
                )
        machine.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_memory)
        self.write_handles = []
        for first, last in ((0, 0x1FDFFF), (0x1000000, 0x10FFFFF)):
            self.write_handles.append(
                machine.cpu.hook_add(
                    unicorn.UC_HOOK_MEM_WRITE, self.write_memory, begin=first, end=last
                )
            )
        self.reads, self.writes, self.watching = [], [], False

    def observe(self, cpu, address, size, original):
        self.entries[original] += 1

    def location(self, at):
        table = memory_address(self.table)
        return (
            ("table", at - table)
            if table - GUARD <= at < table + TABLE_BYTES + GUARD
            else ("ram", at)
        )

    def read_memory(self, cpu, access, address, size, value, data):
        at = memory_address(address)
        old = memory_address(self.old_table)
        if self.independent and old <= at < old + TABLE_BYTES:
            raise ValueError("relocated constructor read original packed table")
        table = memory_address(self.table)
        if self.watching and (
            table - GUARD <= at < table + TABLE_BYTES + GUARD
            or self.angles <= at < self.angles + 8
        ):
            # Compare the bytes actually sampled, preserving read order and the
            # count of earlier stores. GCC uses two halfwords for a packed word.
            for index, byte in enumerate(get(self.machine, address, size)):
                self.reads.append((self.location(at + index), byte, len(self.writes)))

    def write_memory(self, cpu, access, address, size, value, data):
        if self.watching:
            self.writes.append((self.location(memory_address(address)), size, value))

    def install(self, contents):
        put(self.machine, self.table - GUARD, bytes(contents))
        if self.independent:
            put(self.machine, self.old_table, b"\xd3" * TABLE_BYTES)

    def model_integration(self):
        # Unicorn's write hook mishandles GsInitCoordinate2's branch-delay store
        # even in the untouched original. Use complete state/guards for models.
        for handle in self.write_handles:
            self.machine.cpu.hook_del(handle)
        self.write_handles.clear()

    def call(self, order, angles, output):
        self.angles = memory_address(angles)
        self.reads, self.writes, self.watching = [], [], True
        try:
            result = self.machine.call("RotMatrix" + order, angles, output)
        finally:
            self.watching = False
        if result & 0xFFFFFFFF != output:
            raise ValueError("constructor did not return the supplied matrix")


def reference(order, angles, matrix, contents, table_offset):
    result, table = bytearray(matrix), bytearray(contents)

    def pair(angle):
        sine, cosine = struct.unpack_from("<hh", table, GUARD + (abs(angle) & 4095) * 4)
        return (-sine if angle < 0 else sine), cosine

    def product(a, b):
        return signed(a * b) >> 12

    def store(index, value):
        struct.pack_into("<h", result, index * 2, short(value))
        if table_offset is not None:
            struct.pack_into(
                "<h", table, GUARD + table_offset + index * 2, short(value)
            )

    sx, cx = pair(angles[0])
    sy, cy = pair(angles[1])
    if order == "YXZ":
        store(5, -sx)
        store(2, product(sy, cx))
        store(8, product(cy, cx))
    else:
        store(6, -sy)
        store(7, product(sx, cy))
        store(8, product(cx, cy))
    sz, cz = pair(angles[2])
    if order == "YXZ":
        sysx, cysx = product(sy, sx), product(cy, sx)
        rest = (
            (3, product(sz, cx)),
            (4, product(cz, cx)),
            (0, product(cy, cz) + product(sysx, sz)),
            (1, -product(cy, sz) + product(sysx, cz)),
            (7, product(sy, sz) + product(cysx, cz)),
            (6, -product(sy, cz) + product(cysx, sz)),
        )
    else:
        sxsy, sycx = product(sx, sy), product(sy, cx)
        rest = (
            (0, product(cy, cz)),
            (3, product(sz, cy)),
            (1, product(sxsy, cz) - product(sz, cx)),
            (4, product(sxsy, sz) + product(cx, cz)),
            (2, product(sycx, cz) + product(sx, sz)),
            (5, product(sycx, sz) - product(sx, cz)),
        )
    for index, value in rest:
        store(index, value)
    return bytes(result), bytes(table)


def check_case(
    traces, order, table, angles, *, overlap=None, table_delta=None, angle_delta=None
):
    work = bytearray(b"\x59" * 128)
    contents = bytearray(b"\xa7" * GUARD + table + b"\x69" * GUARD)
    input_offset, output_offset = 32, 64 if overlap is None else 32 + overlap
    table_offset = None
    if table_delta is not None:
        table_offset = (abs(angles[2]) & 4095) * 4 + table_delta
        contents[GUARD + table_offset : GUARD + table_offset + 32] = matrix_bytes(0)
        if angle_delta is not None:
            input_offset = table_offset + angle_delta
            struct.pack_into("<4h", contents, GUARD + input_offset, *angles, -12345)
        else:
            struct.pack_into("<4h", work, input_offset, *angles, -12345)
        initial = contents[GUARD + table_offset : GUARD + table_offset + 32]
    else:
        work[output_offset : output_offset + 32] = matrix_bytes(0)
        struct.pack_into("<4h", work, input_offset, *angles, -12345)
        initial = work[output_offset : output_offset + 32]
    expected, expected_table = reference(order, angles, initial, contents, table_offset)
    expected_work = bytearray(work)
    if table_offset is None:
        expected_work[output_offset : output_offset + 32] = expected
    states = []
    for trace in traces:
        trace.install(contents)
        put(trace.machine, WORK, bytes(work))
        output = (
            WORK + output_offset if table_offset is None else trace.table + table_offset
        )
        inputs = (
            WORK + input_offset if angle_delta is None else trace.table + input_offset
        )
        trace.call(order, inputs, output)
        allowed = [
            (
                trace.location(memory_address(output + offset)),
                2,
                struct.unpack_from("<H", expected, offset)[0],
            )
            for offset in range(0, 18, 2)
        ]
        if (
            get(trace.machine, WORK, 128) != expected_work
            or get(trace.machine, trace.table - GUARD, len(contents)) != expected_table
            or sorted(trace.writes) != sorted(allowed)
        ):
            raise ValueError(
                f"constructor result/guards/writes differ: {order}, {angles}, {overlap}, {table_delta}, {angle_delta}"
            )
        states.append(trace.reads)
    same(
        states,
        (
            order,
            angles,
            overlap,
            table_delta,
            angle_delta,
            "sampled reads/store counts",
        ),
    )


def scalar_cases(traces, order, table):
    angles = []
    bases = (-32768, -4096, 0, 28672)
    for index, base in enumerate(bases):
        for phase in range(4096):
            angles.append(
                (
                    base + phase,
                    bases[(index + 1) % 4] + (phase * 13 & 4095),
                    bases[(index + 2) % 4] + (phase * 47 & 4095),
                )
            )
    edges = (-32768, -8193, -4096, -2049, -1024, -1, 0, 1, 1024, 2048, 4095, 32767)
    angles.extend(itertools.product(edges, repeat=3))
    rng = random.Random(0x3259585A)
    angles.extend(
        tuple(rng.randrange(-32768, 32768) for _ in range(3)) for _ in range(512)
    )
    for angle in angles:
        check_case(traces, order, table, angle)
    return len(angles)


def alias_cases(traces, order, table):
    angles = (
        (0, 0, 0),
        (1024, -2048, 4095),
        (-32768, 32767, -1),
        (-1, -4096, -32768),
        (31, -97, 2048),
        (-1024, 1, 1024),
    )
    count = 0
    for angle, delta in itertools.product(angles, range(-30, 18, 2)):
        check_case(traces, order, table, angle, overlap=delta)
        count += 1
    for angle, delta, input_delta in itertools.product(
        angles, (-16, -6, -2, 0, 2, 4, 12, 16), (None, 0, 4, 14)
    ):
        check_case(
            traces, order, table, angle, table_delta=delta, angle_delta=input_delta
        )
        count += 1
    return count


def model_lifetime(machines, symbols, *, initialize_identity=True, frame_observer=None):
    header = bytearray(64)
    struct.pack_into("<IhhHHI", header, 0, 0x99000000, 0, 3, 0, 0, 64)
    for index in range(3):
        struct.pack_into(
            "<4hII",
            header,
            16 + index * 16,
            index * 17,
            -640,
            index * -31,
            index - 1,
            0,
            64,
        )
    for machine in machines:
        put(
            machine, symbols["MemoryBase"] - 8, b"\x71" * 8 + bytes(16392) + b"\x8e" * 8
        )
        memory.initialize(machine, [(4096, False)], symbols=symbols)
        put(machine, models.HEADER - 8, b"\x69" * 8 + header + b"\x96" * 8)
        if initialize_identity:
            put(machine, symbols["SDKIdentityMatrix"], models.IDENTITY_MATRIX)
        models.set_colors(machine, symbols=symbols)
    calls = 0
    for cycle in range(4):
        addresses = [
            machine.call("CreateModelInstance", models.HEADER) & 0xFFFFFFFF
            for machine in machines
        ]
        model = same(addresses, ("model allocation", cycle))
        for frame in range(64):
            for part in range(4):
                angles = tuple(
                    short(frame * step + part * 1024 - cycle * 32768)
                    for step in (713, -1047, 197)
                )
                at = model + 4 + 88 * part
                for machine in machines:
                    put(machine, at + 80, struct.pack("<3h", *angles))
                    machine.call(
                        "UpdateModelPartZYX"
                        if (part + frame) & 1
                        else "UpdateModelPart",
                        at,
                    )
                calls += 1
            if frame_observer:
                frame_observer(machines, model, cycle, frame)
            same(
                [get(machine, model, 356) for machine in machines],
                ("carried model", cycle, frame),
            )
        for machine in machines:
            machine.call("FreeModelInstance", model)
            memory.expect_layout(machine, [(4096, False)], symbols)
            if (
                get(machine, models.HEADER - 8, 8) != b"\x69" * 8
                or get(machine, models.HEADER + 64, 8) != b"\x96" * 8
                or get(machine, symbols["MemoryBase"] - 8, 8) != b"\x71" * 8
                or get(machine, symbols["MemoryBase"] + 16392, 8) != b"\x8e" * 8
            ):
                raise ValueError("carried model/header guards changed")
        same(
            [
                (
                    get(machine, models.HEADER - 8, 80),
                    get(machine, symbols["MemoryBase"] - 8, 16408),
                    memory.chain(machine, symbols),
                )
                for machine in machines
            ],
            ("model cleanup", cycle),
        )
    return calls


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
        table = original[offset : offset + TABLE_BYTES]
        sources = [source_pack(target, table, scalar) for scalar in (False, True)]
        lanes = (
            (original, ()),
            (rebuilt, ()),
            (original, sources[0]),
            (original, sources[1]),
        )
        machines = [
            TrialMachine(
                image, symbols, int(spec["gp"], 0), source, model_coordinates=True
            )
            for image, source in lanes
        ]
        traces = [
            EulerTrace(machine, source) for machine, (_, source) in zip(machines, lanes)
        ]
        authored = b"".join(
            struct.pack("<hh", short(index * 977 + 12345), short(index * 53 - 32768))
            for index in range(4096)
        )
        for label, data in (("retail", table), ("authored signed", authored)):
            for order in ORDERS:
                scalar, aliases = (
                    scalar_cases(traces, order, data),
                    alias_cases(traces, order, data),
                )
                print(
                    f"{target} {order} {label}: {scalar} constructors / {aliases} overlaps pass original, rebuilt, independent assembly and scalar C",
                    flush=True,
                )
        for trace in traces:
            trace.install(b"\xa7" * GUARD + table + b"\x69" * GUARD)
            trace.model_integration()
        coordinates = models.check_coordinates(machines, symbols)
        creation = models.check_creation(machines, symbols)
        lifetime = model_lifetime(machines, symbols)
        for trace in traces:
            if get(trace.machine, trace.table, TABLE_BYTES) != table:
                raise ValueError("model integration changed the packed table")
        for trace in traces[2:]:
            if any(not trace.entries[symbols[name]] for name in ENTRIES):
                raise ValueError(
                    "independent constructor/model source was not executed"
                )
        print(
            f"{target}: {coordinates} coordinate / {creation} creation-release cases and {lifetime} updates over 256 carried model frames pass all four lanes",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
