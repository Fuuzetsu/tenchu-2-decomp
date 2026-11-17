#!/usr/bin/env python3
"""Check quad allocation, wind particles and drawing/lifetime dispatch.

Reuses the effect-pool/transform/RNG fixtures. Projection and final submission
are explicit boundaries. Optional saved paper states exercise the recovered
dispatcher and paper motion. The complete constructor/seed replay lives in
check_paper_effects.py; these checks are not GPU/ordinary-play evidence.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_effect_pool import expect_unlink, patch, run, word
from check_geometry import ROOT, signed
from check_graphics import get, put
from check_model_draw import ROT_TRANS_PERS
from check_point_effects import (
    MAIN_SYMBOLS as POINT_SYMBOLS,
    SCRATCH,
    PointMachine,
    coordinate,
    install_limit,
    transform_events,
)
from check_sprite_spawns import half, random15
from check_water_effects import POSITION, construct, peek, prepare

CREATE, DRAW, LEAVES, DEBRIS, WIND = (
    0x80043D70,
    0x80043DC0,
    0x80046CFC,
    0x80046F34,
    0x8004711C,
)
LEAVES_QUAD, DEBRIS_QUAD, SUBMIT = 0x800C5548, 0x800C54E8, 0x80043B70
WIND_VECTOR, TEMPLATE, MUTATE = 0x801E0048, 0x801E0088, 0x80180000
MOTIONS = {
    0x800443E8: "Outward",
    0x800444C0: "Rising",
    0x800445F8: "Burst",
    0x80044740: "Scatter",
}

MAIN_SYMBOLS = {
    **POINT_SYMBOLS,
    "CreateQuadEffect": CREATE,
    "DrawQuadEffect": DRAW,
    "SpawnLeaves": LEAVES,
    "SpawnWindDebris": DEBRIS,
    "UpdateWindQuads": WIND,
    "LeavesQuad": LEAVES_QUAD,
    "WindDebrisQuad": DEBRIS_QUAD,
    "DrawFlatTexturedQuad": SUBMIT,
    "RotTransPers": ROT_TRANS_PERS,
}


class QuadMachine(PointMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.quad = 0
        self.mutations = {}
        self.zero_projection = False
        self.quad_entries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in ("RotTransPers", "DrawFlatTexturedQuad", "UpdateWindQuads")
            if name in symbols
        }
        self.quad_entries[MUTATE] = MUTATE
        for entry in self.quad_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        address = self.quad_entries.get(
            address, self.point_entries.get(address, address)
        )
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address == self.symbols.get("UpdateWindQuads"):
            self.events.append(("wind", args[0]))
            return
        if address == MUTATE:
            self.events.append(("mutation", args[0]))
            for target, payload in self.mutations.items():
                put(self, target, payload)
        elif address == self.symbols["RotTransPers"]:
            if args[2:] != [0, 0]:
                raise ValueError("quad projection optional outputs changed")
            self.quad = args[1] - 32
            self.events.append(("fourth", read(self, args[0], "<3h")))
            xy, depth = (
                ((0, 0), 0)
                if self.zero_projection
                else self.projections[self.project_index][:2]
            )
            self.project_index += 1
            put(self, args[1], struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == self.symbols["RotTransPers3"]:
            extra = read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<4I")
            if (args[3], *extra) != (
                self.quad + 8,
                self.quad + 16,
                self.quad + 24,
                0,
                0,
            ):
                raise ValueError("quad corner projection order changed")
            points = tuple(read(self, source, "<3h") for source in args[:3])
            self.events.append(("corners", points))
            _, _, xy, depth = self.projections[self.project_index - 1]
            for i, point in enumerate(xy):
                put(self, self.quad + 8 + i * 8, struct.pack("<2h", *point))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == self.symbols["DrawFlatTexturedQuad"]:
            if args[0] != self.quad:
                raise ValueError("quad submission source changed")
            self.events.append(
                ("quad", get(self, self.quad, 40), signed(args[1]), signed(args[2]))
            )
        else:
            return super().boundary(cpu, address, size, data)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def field(expected, address, fmt="<h"):
    return struct.unpack(fmt, peek(expected, address, struct.calcsize(fmt)))[0]


def setup(machines, count=0, seed=1, symbols=MAIN_SYMBOLS):
    expected, active = prepare(
        machines, count, (-2147483648, 2147483647, -1234, 71), seed, symbols=symbols
    )
    expected[WIND_VECTOR - 8] = bytearray(
        b"\x69" * 8
        + struct.pack("<4i", -2147483648, 2147483647, -65537, -193)
        + b"\x96" * 8
    )
    expected[TEMPLATE - 8] = bytearray((i * 47 + 13) & 255 for i in range(56))
    for machine in machines:
        for base in (WIND_VECTOR - 8, TEMPLATE - 8):
            put(machine, base, bytes(expected[base]))
        machine.project_index = 0
        machine.mutations = {}
        machine.zero_projection = False
    return expected, active


def construct_quad(expected, active, events, symbols=MAIN_SYMBOLS):
    record = construct(expected, active, 11, 12, events, symbols=symbols)
    half(expected, record + 12 + 0xDA, 1)
    events[-1] = ("register", record, peek(expected, record, 248))
    return record


def spawn(
    expected,
    active,
    entry,
    source,
    wind,
    count,
    concentrated,
    events,
    symbols=MAIN_SYMBOLS,
):
    horizontal = 4095 if entry == symbols["SpawnLeaves"] and concentrated else 16383
    vertical = 4095 if entry == symbols["SpawnLeaves"] and concentrated else 8191
    for _ in range(max(0, count)):
        data = construct_quad(expected, active, events, symbols=symbols) + 12
        patch(expected, data, peek(expected, source, 16))
        half(expected, data + 0xDA, 8)
        word(
            expected,
            data + 0xD0,
            symbols["LeavesQuad"]
            if entry == symbols["SpawnLeaves"]
            else symbols["WindDebrisQuad"],
        )
        half(expected, data + 0xD8, 1)
        for i, corner in enumerate(
            ((-80, -80, 0), (80, -80, 0), (-80, 80, 0), (80, 80, 0))
        ):
            patch(expected, data + 0xB0 + i * 8, struct.pack("<3h", *corner))
        for i in range(8):
            half(
                expected,
                data + 0x10 + i * 8,
                (random15(expected, events, symbols=symbols) & horizontal)
                - ((horizontal + 1) >> 1),
            )
            half(
                expected,
                data + 0x12 + i * 8,
                -(random15(expected, events, symbols=symbols) & vertical),
            )
            half(
                expected,
                data + 0x14 + i * 8,
                (random15(expected, events, symbols=symbols) & horizontal)
                - ((horizontal + 1) >> 1),
            )
            half(
                expected,
                data + 0x52 + i * 6,
                random15(expected, events, symbols=symbols) & 4095,
            )
            for axis, mask, bias in ((0, 127, -64), (2, 127, -64), (1, 63, 0)):
                value = random15(expected, events, symbols=symbols) & mask
                velocity = (field(expected, wind + axis * 4, "<i") >> 3) + value + bias
                half(expected, data + 0x80 + i * 6 + axis * 2, velocity)
            half(
                expected,
                data + 0x50 + i * 6,
                random15(expected, events, symbols=symbols) & 4095,
            )
            half(
                expected,
                data + 0x54 + i * 6,
                random15(expected, events, symbols=symbols) & 4095,
            )
        word(expected, data + 0xDC, -4 * count)
        word(expected, data + 0xE0, 120)
        word(expected, data + 0xE4, symbols["UpdateWindQuads"])


def check_construction(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for initial in (0, 61, 62):
        expected, active = setup(machines, initial, symbols=symbols)
        events = []
        record = construct_quad(expected, active, events, symbols=symbols)
        run(
            machines,
            expected,
            symbols["CreateQuadEffect"],
            result=record + 12,
            events=events,
        )
        count += 1
    if "SpawnLeaves" not in symbols or "SpawnWindDebris" not in symbols:
        return count
    for entry, initial, amount, concentrated, seed in itertools.product(
        (symbols["SpawnLeaves"], symbols["SpawnWindDebris"]),
        (0, 61, 62),
        (-2147483648, -1, 0, 1, 2, 4),
        (0, 1, -1),
        (0, 0xFFFFFFFF),
    ):
        expected, active = setup(machines, initial, seed, symbols=symbols)
        events = []
        spawn(
            expected,
            active,
            entry,
            POSITION,
            WIND_VECTOR,
            amount,
            concentrated,
            events,
            symbols=symbols,
        )
        args = (POSITION, WIND_VECTOR, amount) + (
            (concentrated,) if entry == symbols["SpawnLeaves"] else ()
        )
        run(machines, expected, entry, args, events=events)
        count += 1
    return count


def wind_update(expected, data):
    if field(expected, data + 0xDC, "<i") < 0:
        return
    for i in range(max(0, field(expected, data + 0xDA))):
        rotation, offset, velocity = (
            data + 0x50 + i * 6,
            data + 0x10 + i * 8,
            data + 0x80 + i * 6,
        )
        half(
            expected,
            rotation,
            field(expected, rotation) + abs(field(expected, velocity)) * 4,
        )
        half(expected, rotation + 4, field(expected, rotation + 4) + 113)
        for axis in (0, 2, 1):
            half(
                expected,
                offset + axis * 2,
                field(expected, offset + axis * 2)
                + (field(expected, velocity + axis * 2) >> 2),
            )
        for axis in (0, 2):
            at = velocity + axis * 2
            half(expected, at, field(expected, at) + (field(expected, at) >> 7))


def seed_quad(machines, expected, record, count, age, lifetime, motion):
    data = record + 12
    state = bytearray((i * 59 + 17) & 255 for i in range(236))
    struct.pack_into("<4i", state, 0, -2147483648, 2147483647, -1, -193)
    for i in range(8):
        struct.pack_into(
            "<3h",
            state,
            0x80 + i * 6,
            (-32768, -129, -128, -127, -1, 0, 1, 32767)[i],
            32767 - i,
            -32768 + i,
        )
    struct.pack_into(
        "<IIhhiiI", state, 0xD0, TEMPLATE, 0, -17, count, age, lifetime, motion
    )
    patch(expected, data, bytes(state), machines)
    return data


def check_motion(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for particles, age in itertools.product(
        (-32768, -1, 0, 1, 8, 9), (-2147483648, -1, 0, 119, 2147483647)
    ):
        expected, active = setup(machines, 1, symbols=symbols)
        data = seed_quad(
            machines,
            expected,
            active[0],
            particles,
            age,
            120,
            symbols["UpdateWindQuads"],
        )
        wind_update(expected, data)
        run(
            machines,
            expected,
            symbols["UpdateWindQuads"],
            (data,),
            events=[("wind", data)],
        )
        count += 1
    return count


def draw(
    expected,
    active,
    record,
    projections,
    limit,
    mutations,
    math_machine,
    symbols=MAIN_SYMBOLS,
):
    data, events = record + 12, []
    quad = bytearray(peek(expected, field(expected, data + 0xD0, "<I"), 40))
    motion = field(expected, data + 0xE4, "<I")
    if motion == symbols.get("UpdateWindQuads"):
        events.append(("wind", data))
        wind_update(expected, data)
    elif motion == MUTATE:
        events.append(("mutation", data))
        for target, payload in mutations.items():
            patch(expected, target, payload)
    age = field(expected, data + 0xDC, "<i")
    age_next = signed(age + 1)
    word(expected, data + 0xDC, age_next)
    lifetime = field(expected, data + 0xE0, "<i")
    if age >= 0 and age_next < lifetime:
        for i in range(max(0, field(expected, data + 0xDA))):
            position = struct.pack(
                "<3i",
                *(
                    signed(
                        field(expected, data + axis * 4, "<i")
                        + field(expected, data + 0x10 + i * 8 + axis * 2)
                    )
                    for axis in range(3)
                ),
            )
            rotation = peek(expected, data + 0x50 + i * 6, 6)
            parent = field(expected, data + 0xD4, "<I")
            part = coordinate(position, rotation, parent)
            put(math_machine, SCRATCH, bytes(part))
            math_machine.call(symbols["RotMatrixYXZ"], SCRATCH + 80, SCRATCH + 4)
            events += transform_events(
                position, rotation, parent, get(math_machine, SCRATCH, 88)
            )
            corners = [
                struct.unpack("<3h", peek(expected, data + 0xB0 + j * 8, 6))
                for j in range(4)
            ]
            events.append(("fourth", corners[3]))
            xy, raw, three_xy, three_raw = projections[i]
            struct.pack_into("<2h", quad, 32, *xy)
            depth = signed(raw) >> 2
            if (
                depth != 0
                and depth <= limit
                and abs(xy[0]) <= 192
                and abs(xy[1]) <= 152
            ):
                events.append(("corners", tuple(corners[:3])))
                for j, screen in enumerate(three_xy):
                    struct.pack_into("<2h", quad, 8 + j * 8, *screen)
                depth = signed(depth + (signed(three_raw) >> 2)) >> 1
                events.append(
                    ("quad", bytes(quad), depth, field(expected, data + 0xD8))
                )
    if age_next >= lifetime:
        expect_unlink(expected, active, record, len(active) - 1, symbols=symbols)
        events.append(("remove", record))
    return events


def check_drawing(machines, math_machine, symbols=MAIN_SYMBOLS):
    count = 0
    samples = [
        ((0, 0), 0),
        ((-192, -152), 4),
        ((192, 152), 400),
        ((193, 0), 4),
        ((0, -153), 4),
        ((0, 0), -1),
        ((0, 0), -2147483648),
        ((0, 0), 404),
    ]
    projections = [
        (
            xy,
            depth,
            ((-32768, 32767), (-1, 0), (100, -100)),
            -2147483648 if i % 2 else 2147483647,
        )
        for i, (xy, depth) in enumerate(samples)
    ]
    for particles, age, lifetime, motion, limit in itertools.product(
        (-1, 0, 1, 8),
        (-2147483648, -1, 0, 118, 119, 2147483647),
        (-1, 0, 120, 2147483647),
        (0, MUTATE)
        + ((symbols["UpdateWindQuads"],) if "UpdateWindQuads" in symbols else ()),
        (-1, 0, 100),
    ):
        expected, active = setup(machines, 3, symbols=symbols)
        record = active[count % 3]
        data = seed_quad(machines, expected, record, particles, age, lifetime, motion)
        install_limit(machines, expected, limit, symbols=symbols)
        mutations = (
            {TEMPLATE + 4: b"\x12\x34\x56", data + 0xD8: struct.pack("<h", 1)}
            if motion == MUTATE
            else {}
        )
        for machine in machines:
            machine.projections = projections
            machine.mutations = mutations
        events = draw(
            expected,
            active,
            record,
            projections,
            limit,
            mutations,
            math_machine,
            symbols=symbols,
        )
        run(machines, expected, symbols["DrawQuadEffect"], (record,), events=events)
        count += 1
    return count


def decoded(machine, active):
    def vector(at, fmt):
        return dict(zip(("x", "y", "z"), read(machine, at, fmt)))

    result = []
    for record in active:
        data = record + 12
        result.append(
            dict(
                position=vector(data, "<3i"),
                particles=[
                    dict(
                        offset=vector(data + 0x10 + i * 8, "<3h"),
                        radius=read(machine, data + 0x16 + i * 8, "<h")[0],
                        rotation=vector(data + 0x50 + i * 6, "<3h"),
                        velocity=vector(data + 0x80 + i * 6, "<3h"),
                    )
                    for i in range(8)
                ],
                age=read(machine, data + 0xDC, "<i")[0],
                lifetime=read(machine, data + 0xE0, "<i")[0],
                motion=MOTIONS[read(machine, data + 0xE4, "<I")[0]],
            )
        )
    return result


def replay_private(machines, directory):
    reverse = {name: address for address, name in MOTIONS.items()}
    cases = calls = 0
    for line in (directory / "jp-paper-oracle.jsonl").read_text().splitlines():
        row = json.loads(line)
        expected, active = setup(machines, len(row["initial"]))
        for record, particle in zip(active, row["initial"], strict=True):
            data = record + 12
            state = bytearray(236)
            struct.pack_into("<3i", state, 0, *particle["position"].values())
            for i, p in enumerate(particle["particles"]):
                struct.pack_into(
                    "<4h", state, 0x10 + i * 8, *p["offset"].values(), p["radius"]
                )
                struct.pack_into("<3h", state, 0x50 + i * 6, *p["rotation"].values())
                struct.pack_into("<3h", state, 0x80 + i * 6, *p["velocity"].values())
            struct.pack_into(
                "<IIhhiiI",
                state,
                0xD0,
                TEMPLATE,
                0,
                1,
                8,
                particle["age"],
                particle["lifetime"],
                reverse[particle["motion"]],
            )
            patch(expected, data, bytes(state), machines)
        for machine in machines:
            machine.zero_projection = True
            current = list(active)
            for _ in range(row["ticks"]):
                for record in list(current):
                    machine.events.clear()
                    machine.checked_call(DRAW, record)
                    if ("remove", record) in machine.events:
                        current.remove(record)
                    calls += 1
            if decoded(machine, current) != row["after"]:
                raise ValueError(
                    f"saved paper dispatcher state differs at case {cases}"
                )
        cases += 1
    return cases, calls // len(machines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before quad checks")
    machines = [QuadMachine(original), QuadMachine(rebuilt)]
    constructors = check_construction(machines)
    motions = check_motion(machines)
    drawings = check_drawing(machines, QuadMachine(original))
    print(
        f"Quad effects: {constructors} construction/exhaustion cases, {motions} wind updates and {drawings} lifetime/culling/template cases pass",
        flush=True,
    )
    if args.private:
        cases, calls = replay_private(machines, args.private)
        print(
            f"Existing JP paper states: {cases} cases / {calls} dispatcher calls pass from saved initial states",
            flush=True,
        )


if __name__ == "__main__":
    main()
