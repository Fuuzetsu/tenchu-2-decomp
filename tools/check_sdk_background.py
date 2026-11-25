#!/usr/bin/env python3
"""Check complete background packets, scrolling and game allocation lifetimes.

Retail, rebuilt and independent C execute with relocated SDK state and sine
data. Original MulMatrix/ApplyMatrix instructions use the existing bounded COP2
matrix model. Flags, timing, rendered pixels and ordinary play are not covered.
"""

from collections import Counter
import itertools
import json
import random
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_c, run
from check_geometry import ROOT, SOURCE_ARENA, memory_address, short
from check_graphics import get, put
from check_models import IDENTITY_MATRIX
from check_sdk_coordinates import CoordinateMachine, matrix
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import TrialMachine, same

CODE, TABLE, STATE, WORK = (
    SOURCE_ARENA + 0x40000,
    SOURCE_ARENA + 0x70000,
    SOURCE_ARENA + 0x80000,
    0x80180000,
)
SIZE = 0x10000
BG, MAP, CELLS, INDICES = (WORK + x for x in (0x100, 0x200, 0x400, 0x800))
OT, TAGS, PACKET, TILE, MATRIX, IMAGE = (
    WORK + x for x in (0x1000, 0x1100, 0x2000, 0x9000, 0x9100, 0x9200)
)
FIELDS = {
    "SdkWorkBase": (0, 4),
    "GsORGOFSX": (8, 2),
    "GsORGOFSY": (10, 2),
    "GsIDMATRIX": (16, 32),
    "CurrentOrderingTable": (48, 4),
    "LastAllocation": (56, 4),
    "SdkSineTable": (64, 2050),
}
DRAFTS = {
    "GsSortBg": "gs_sort_bg.c",
    "GsBuildBackgroundPacket": "gs_background_packet.c",
    "GsTransformBackgroundTile": "gs_background_transform.c",
    "GsWriteBackgroundTile": "gs_background_tile.c",
}
RECOVERED = (
    "gte_scale_matrix",
    "gte_rotate_z_matrix",
    "rsin",
    "sin_1",
    "rcos",
    "CreateBackground",
    "DrawBackground",
    "FreeBackground",
    "valloc",
    "vrealloc",
    "vfree",
    "vsize",
    "vmemoryGC",
)
CHECKED = (*DRAFTS, *RECOVERED)


def locations(gp):
    result = {name: STATE + offset for name, (offset, _) in FIELDS.items()}
    result.update(
        CurrentOrderingTable=gp + 0x7000,
        LastAllocation=gp + 0x7008,
        SdkSineTable=TABLE,
    )
    return result


def source_pack(target, symbols, spec, sine):
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    selected = [
        u
        for u in units
        if set(RECOVERED).intersection(u.get("functions", ()))
        or u["source"] == "src/sdk/gte_sine_table.c"
    ]
    selected += [
        {"source": "nonmatching/sdk/" + path, "functions": [name]}
        for name, path in DRAFTS.items()
    ]
    # Keep the sole data object last so later empty sections do not add tail
    # alignment to the independently checked 2050-byte table allocation.
    selected.sort(key=lambda unit: unit["source"] == "src/sdk/gte_sine_table.c")
    work = ROOT / ".build/fixtures" / ("sdk_background_" + target)
    objects, entries = [], set()
    for index, unit in enumerate(selected):
        objects.append(
            compile_c(
                ROOT / unit["source"], work / str(index), unit.get("gp_externs", ())
            )
        )
        entries.update(unit["functions"])
    script, elf, binary = (work / ("pack." + suffix) for suffix in ("ld", "elf", "bin"))
    script.write_text(
        f"_gp = {spec['gp']};\n"
        f'INCLUDE "config/{target}.symbols.ld"\n'
        + "".join(
            f"{name} = {at:#x};\n"
            for name, at in locations(int(spec["gp"], 0)).items()
            if name != "SdkSineTable"
        )
        + "\n".join(f'INPUT("{obj}")' for obj in objects)
        + f"\nSECTIONS {{ .text {CODE:#x} : SUBALIGN(4) {{ *(.text) }}\n"
        + f".data {TABLE:#x} : SUBALIGN(4) {{ *(.data) }}\n"
        + ".unexpected : { *(.rodata .sdata .sbss .bss COMMON) }\n"
        + ".rel.dyn : { *(.rel.dyn) }\n"
        + "/DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) } }\n"
        + 'ASSERT(SIZEOF(.data) == 2050, "wrong background sine table")\n'
        + 'ASSERT(SIZEOF(.unexpected) == 0, "unowned background source section")\n'
        + 'ASSERT(SIZEOF(.rel.dyn) == 0, "unresolved background relocation")\n'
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
    if (
        entries != set(CHECKED)
        or names["SdkSineTable"] != TABLE
        or payload[TABLE - CODE :] != sine
        or any(not CODE <= names[name] < TABLE for name in entries)
    ):
        raise ValueError("incomplete background source pack or changed sine data")
    return [(CODE, payload, [(symbols[name], names[name] - CODE) for name in entries])]


class BackgroundMachine(TrialMachine):
    def __init__(self, image, symbols, gp, heap, sine, sources=()):
        super().__init__(image, symbols, gp, sources)
        self.fields = locations(gp) if sources else {n: symbols[n] for n in FIELDS}
        self.poison = (
            [(symbols[n], b"\xd3" * size) for n, (_, size) in FIELDS.items()]
            if sources
            else []
        )
        self.heap, self.sine = heap, sine
        self.active, self.action = False, None
        self.events, self.visits = [], Counter()
        for name in CHECKED:
            at = self.redirects.get(symbols[name], symbols[name])
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.enter, name, begin=at, end=at)
        for name, extent in (("ApplyMatrix", 80), ("MulMatrix", 268)):
            at = symbols[name]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.cop2_matrix, begin=at, end=at + extent - 4
            )
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, name, begin=at, end=at
            )
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_memory)

    def enter(self, cpu, address, size, name):
        self.visits[name] += 1

    def read_memory(self, cpu, access, address, size, value, data):
        at = memory_address(address)
        if self.active and any(
            max(at, memory_address(old)) < min(at + size, memory_address(old) + len(p))
            for old, p in self.poison
        ):
            raise ValueError(f"background source read original state at {address:#x}")

    def cop2_matrix(self, cpu, address, size, data):
        instruction = struct.unpack("<I", get(self, address, 4))[0]
        if instruction >> 26 == 0x32:
            rs, rt = (instruction >> 21) & 31, (instruction >> 16) & 31
            at = cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            self.gte_data[rt] = struct.unpack("<I", get(self, at, 4))[0]
            cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)
        else:
            CoordinateMachine.matrix_cop2(self, cpu, address, size, data)

    def boundary(self, cpu, address, size, name):
        a, b = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        self.events.append(
            (name, get(self, a, 18), get(self, b, 6 if name == "ApplyMatrix" else 18))
        )
        if self.action:
            self.action(self, name, a, b)

    def reset(self, background=None, *, offset=0, packet=PACKET):
        put(self, WORK, b"\x69" * SIZE)
        put(self, self.heap, b"\x59" * 0x10000)
        put(self, 0x801FE000, b"\x5b" * 4096)
        for at, poison in self.poison:
            put(self, at, poison)
        put(self, BG, background or background_bytes())
        put(self, OT, struct.pack("<5I", 5, TAGS, offset & 0xFFFFFFFF, 17, 19))
        for name, payload in (
            ("SdkWorkBase", struct.pack("<I", packet)),
            ("GsORGOFSX", struct.pack("<h", -117)),
            ("GsORGOFSY", struct.pack("<h", 79)),
            ("GsIDMATRIX", IDENTITY_MATRIX),
            ("CurrentOrderingTable", struct.pack("<I", OT)),
            ("LastAllocation", bytes(4)),
            ("SdkSineTable", self.sine),
        ):
            put(self, self.fields[name], payload)
        self.gte_control[:] = [0] * 32
        self.gte_data[:] = [0] * 32
        self.events, self.action = [], None

    def snapshot(self):
        for at, poison in self.poison:
            if get(self, at, len(poison)) != poison:
                raise ValueError("background source wrote original SDK storage")
        return (
            get(self, WORK, SIZE),
            get(self, self.heap, 0x10000),
            tuple(get(self, self.fields[n], size) for n, (_, size) in FIELDS.items()),
            tuple(self.events),
            tuple(self.gte_control[:5]),
            tuple(self.gte_data[9:12] + self.gte_data[25:28]),
        )

    def call(self, *args, **kwargs):
        self.active = True
        try:
            return super().call(*args, **kwargs)
        finally:
            self.active = False


def background_bytes(
    attribute=0x08000000, *, w=37, h=19, sx=4096, sy=4096, angle=0, scroll=(0, 0)
):
    return struct.pack(
        "<I6h4BI4hi",
        attribute,
        -13,
        29,
        w,
        h,
        *scroll,
        127,
        83,
        191,
        0x59,
        MAP,
        17,
        11,
        sx,
        sy,
        angle,
    )


def tile_bytes(flag=0, *, w=37, h=19, u=0, v=255, transformed=0):
    return struct.pack(
        "<4B2H2B6hHi",
        0x2F,
        117,
        83,
        191,
        0x8A5,
        0x579B,
        u,
        v,
        -32768,
        32767,
        w,
        h,
        -17,
        11,
        flag,
        transformed,
    )


def prepare_map(machine, columns=3, rows=2, cw=16, ch=16, missing=0):
    put(
        machine,
        MAP,
        struct.pack("<2B3H2I", cw, ch, columns, rows, 0x5959, CELLS, INDICES),
    )
    for index in range(columns * rows):
        put(
            machine,
            INDICES + index * 2,
            struct.pack("<H", 0xFFFF if missing & (1 << (index % 8)) else index),
        )
        put(
            machine,
            CELLS + index * 8,
            struct.pack(
                "<2B3H",
                (index * 47) & 255,
                (index * 83) & 255,
                index * 13,
                index % 4,
                0xF821 + index,
            ),
        )


def scale_cases(machines):
    choices = (-32768, -4096, -1, 0, 1, 4095, 4096, 4097, 32767, 0x12341000)
    for number, scales in enumerate(itertools.product(choices, repeat=3)):
        initial = matrix(number)
        values = struct.unpack("<9h", initial[:18])
        expected = (
            struct.pack(
                "<9h",
                *(
                    short((value * short(scales[i % 3])) >> 12)
                    for i, value in enumerate(values)
                ),
            )
            + initial[18:]
        )
        traces = []
        for machine in machines:
            machine.reset()
            put(machine, MATRIX, initial)
            result = machine.call("gte_scale_matrix", MATRIX, *scales)
            if (
                result != int(any(short(v) != 4096 for v in scales))
                or get(machine, MATRIX, 32) != expected
            ):
                raise ValueError(f"matrix column scaling differs: {scales}")
            traces.append(machine.snapshot())
        same(traces, f"background scale {scales}")
    return number + 1


def packet_model(tile, coefficients, transformed):
    code, r, g, b, tpage, clut, u, v, x, y, w, h, mx, my, flag, _ = struct.unpack(
        "<4B2H2B6hHi", tile
    )
    us = (
        (u + w - 1, u if transformed else u - 1)
        if flag & 2
        else (u, u + w - int(transformed))
    )
    vs = (
        (v + h - 1, v if transformed else v - 1)
        if flag & 1
        else (v, v + h - int(transformed))
    )
    result = bytearray(b"\x69" * 36)
    result[:4] = bytes((r, g, b, code))
    struct.pack_into("<H", result, 10, clut)
    struct.pack_into("<H", result, 18, tpage)
    values = struct.unpack("<9h", coefficients[:18])
    for i, (dx, dy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        point = (short(mx + w * dx), short(my + h * dy), 0)
        xy = (
            tuple(
                sum(values[row * 3 + col] * point[col] for col in range(3)) >> 12
                for row in range(2)
            )
            if transformed
            else (mx + w * dx, my + h * dy)
        )
        uv = (us[dx], vs[dy])
        if not transformed:
            uv = tuple(max(0, min(255, value)) for value in uv)
        struct.pack_into(
            "<2h2B",
            result,
            4 + i * 8,
            short(x + xy[0] - 117),
            short(y + xy[1] + 79),
            *(value & 255 for value in uv),
        )
    return bytes(result)


def tile_cases(machines):
    count = 0
    for transformed, flag, shape, pattern in itertools.product(
        (0, 1),
        (0, 1, 2, 3, 0xFFFF),
        (
            (0, 0, 0, 0),
            (1, 1, 255, 255),
            (37, 19, 240, 250),
            (256, 256, 0, 0),
            (-1, -17, 128, 128),
            (-32768, 32767, 255, 0),
        ),
        range(5),
    ):
        w, h, u, v = shape
        tile = tile_bytes(flag, w=w, h=h, u=u, v=v, transformed=transformed)
        coefficients = matrix(pattern)
        traces = []
        for machine in machines:
            machine.reset()
            put(machine, TILE, tile)
            put(machine, MATRIX, coefficients)
            machine.call("GsBuildBackgroundPacket", PACKET + 4, TILE, MATRIX)
            if get(machine, PACKET + 4, 36) != packet_model(
                tile, coefficients, transformed
            ):
                raise ValueError(
                    f"background packet model differs: {transformed, flag, shape, pattern}"
                )
            traces.append(machine.snapshot())
        same(traces, f"background tile {count}")
        count += 1
    return count


def overlap_cases(machines):
    count = 0
    for transformed, flag, destination, delta in itertools.product(
        (0, 1), range(4), (TILE, MATRIX), range(-40, 41, 4)
    ):
        traces = []
        for machine in machines:
            machine.reset()
            put(machine, TILE, tile_bytes(flag, transformed=transformed))
            put(machine, MATRIX, matrix(4))
            machine.call("GsBuildBackgroundPacket", destination + delta, TILE, MATRIX)
            traces.append(machine.snapshot())
        same(traces, f"background overlap {transformed, flag, destination, delta}")
        count += 1
    return count


def renderer_overlap_cases(machines):
    count = 0
    # A zero-sized rectangle still emits its first tile. This allows the
    # complete renderer to overlap descriptors/cells without making a later
    # unchecked map pointer invalid. Keep the full surrounding storage.
    placements = [
        address + delta
        for address in (BG, MAP, CELLS, INDICES, TAGS + 28)
        for delta in range(-40, 41, 4)
    ]
    placements.append(OT - 40)
    for transformed, packet in itertools.product((0, 1), placements):
        traces = []
        for machine in machines:
            machine.reset(
                background_bytes(0 if transformed else 0x08000000, w=0, h=0, angle=360),
                packet=packet,
            )
            prepare_map(machine, 1, 1)
            machine.call("GsSortBg", BG, OT, 7, instruction_limit=1000000)
            traces.append(machine.snapshot())
        same(traces, f"complete background overlap {transformed, packet}")
        count += 1
    return count


def background_cases(machines):
    rng, count = random.Random(0x70DB0), 0
    cases = []
    for attr, shape, scroll in itertools.product(
        (0, 0x08000000, 0x80000000, 0x40400040),
        ((37, 19), (16, 16), (0, 0), (-1, -1), (1, 1)),
        ((0, 0), (-32768, 32767), (-1, -1), (31, 31)),
    ):
        cases.append(
            (
                background_bytes(attr, w=shape[0], h=shape[1], scroll=scroll),
                3,
                2,
                16,
                16,
                count % 4,
                -9 if count % 3 == 0 else 7,
            )
        )
        count += 1
    for _ in range(120):
        cases.append(
            (
                background_bytes(
                    rng.choice((0, 0x08000000, 0x40000040)),
                    w=rng.randint(0, 65),
                    h=rng.randint(0, 49),
                    sx=rng.choice((-32768, -4096, 0, 4096, 32767)),
                    sy=rng.choice((-4096, 0, 4096)),
                    angle=rng.choice((-2147483648, -1474560, -1, 0, 360, 2147483647)),
                    scroll=(rng.randint(-32768, 32767), rng.randint(-32768, 32767)),
                ),
                rng.randint(1, 4),
                rng.randint(1, 3),
                rng.choice((0, 8, 16, 255)),
                rng.choice((0, 8, 16, 255)),
                rng.choice((0, 1, 0x55, 0xFF)),
                rng.choice((-8, 0, 1)),
            )
        )
    cases += [(background_bytes(), c, r, 16, 16, 0, 0) for c, r in ((0, 2), (2, 0))]
    for number, (background, columns, rows, cw, ch, missing, offset) in enumerate(
        cases
    ):
        traces = []
        for machine in machines:
            machine.reset(background, offset=offset)
            prepare_map(machine, columns, rows, cw, ch, missing)
            machine.call("GsSortBg", BG, OT, 0x12340007, instruction_limit=1000000)
            traces.append(machine.snapshot())
        same(traces, f"complete background {number}")
    return len(cases)


def live_cases(machines):
    count = 0
    for boundary, destination in itertools.product(
        ("MulMatrix", "ApplyMatrix"),
        ("background", "cells", "map", "origin", "work", "table", "matrix"),
    ):
        traces = []
        for machine in machines:
            machine.reset(background_bytes(0, angle=360 * 137), offset=0)
            prepare_map(machine)

            def mutate(m, name, a, b):
                if name != boundary:
                    return
                at, payload = {
                    "background": (
                        BG + 24,
                        struct.pack("<4hi", -31, 41, 2048, -4096, 720),
                    ),
                    "cells": (CELLS, struct.pack("<2B3H", 255, 250, 0x1234, 3, 0xFFFF)),
                    "map": (MAP + 12, struct.pack("<I", INDICES + 2)),
                    "origin": (
                        m.fields["GsORGOFSX"],
                        struct.pack("<2h", 32767, -32768),
                    ),
                    "work": (m.fields["SdkWorkBase"], struct.pack("<I", PACKET + 4000)),
                    "table": (OT + 4, struct.pack("<2I", TAGS + 16, 0xFFFFFFF0)),
                    "matrix": (a, matrix(4)[:18]),
                }[destination]
                put(m, at, payload)
                m.action = None

            # The alternate index pointer still has a valid final element.
            put(machine, INDICES + 12, bytes(2))
            machine.action = mutate
            machine.call("DrawBackground", BG, 7, instruction_limit=1000000)
            if machine.action:
                raise ValueError("live background mutation was not reached")
            traces.append(machine.snapshot())
        same(traces, f"live background {boundary, destination}")
        count += 1
    return count


def consumers(machines):
    frames = 0
    for mode in range(3):
        pointers = []
        for machine in machines:
            machine.reset()
            # Complete CreateBackground consumes an authored decoded TIM record.
            put(
                machine,
                IMAGE,
                struct.pack(
                    "<I4HI4HI",
                    mode,
                    768,
                    256,
                    16 << mode,
                    32,
                    0x80170000,
                    0,
                    511,
                    16,
                    1,
                    0x80171000,
                ),
            )
            pointers.append(machine.call("CreateBackground", IMAGE))
        if len(set(pointers)) != 1:
            raise ValueError("background allocation pointers differ")
        same([m.snapshot() for m in machines], f"background create {mode}")
        for frame in range(48):
            traces = []
            for machine, bg in zip(machines, pointers):
                put(machine, PACKET, b"\x69" * 0x6000)
                put(machine, TAGS, b"\x69" * 128)
                put(machine, machine.fields["SdkWorkBase"], struct.pack("<I", PACKET))
                put(
                    machine,
                    bg + 12,
                    struct.pack(
                        "<2h", short(frame * 13 - 200), short(frame * -7 + 100)
                    ),
                )
                if frame == 24:
                    put(machine, bg, struct.pack("<I", mode << 24))
                    put(machine, bg + 28, struct.pack("<2hi", 2048, -4096, 360 * 37))
                machine.events.clear()
                machine.call("DrawBackground", bg, 7, instruction_limit=1000000)
                traces.append(machine.snapshot())
            same(traces, f"carried background {mode, frame}")
            frames += 1
        for machine, bg in zip(machines, pointers):
            machine.call("FreeBackground", bg)
        same([m.snapshot() for m in machines], f"background release {mode}")
    return frames


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target, heap in (("game.exe", 0x80141000), ("trial.exe", 0x800DB000)):
        original, rebuilt = verified_images(target, specs)
        symbols, gp = bindings(target), int(specs[target]["gp"], 0)
        offset = symbols["SdkSineTable"] - int(specs[target]["load"], 0) + 2048
        sine = original[offset : offset + 2050]
        sources = source_pack(target, symbols, specs[target], sine)
        machines = [
            BackgroundMachine(original, symbols, gp, heap, sine),
            BackgroundMachine(rebuilt, symbols, gp, heap, sine),
            BackgroundMachine(original, symbols, gp, heap, sine, sources),
        ]
        for label, check in (
            ("scale", scale_cases),
            ("tile", tile_cases),
            ("overlap", overlap_cases),
            ("renderer overlap", renderer_overlap_cases),
            ("background", background_cases),
            ("live", live_cases),
            ("carried game frames", consumers),
        ):
            count = check(machines)
            print(
                f"{target}: {count} complete background {label} cases pass", flush=True
            )
        required = set(CHECKED) - {"vrealloc", "vsize", "vmemoryGC"}
        if not all(machines[-1].visits[n] for n in required) or any(
            m.visits != machines[0].visits for m in machines[1:]
        ):
            raise ValueError("background source entries were not exercised equally")


if __name__ == "__main__":
    main()
