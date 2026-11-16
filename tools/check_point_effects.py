#!/usr/bin/env python3
"""Check particle integration, lifetime, projection gates and transform setup.

Reuses the existing effect-pool and private sprite/surface instruction fixtures.
Pool removal, memset, clamp and SDK rotation execute. SDK matrix composition,
projection and final packet submission are explicit rendering boundaries.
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
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_model_draw import DEPTH_LIMIT, GET_LS, SET_LS
from check_models import IDENTITY_MATRIX, UPDATE
from check_water_effects import (
    MAIN_SYMBOLS as WATER_SYMBOLS,
    POSITION,
    WaterMachine,
    construct,
    decode_points,
    peek,
    prepare,
)

POINT_DRAW, RECTANGLE_CREATE, RECTANGLE_DRAW = 0x8003CE44, 0x8003D150, 0x8003D344
TRANSFORM, ROTATED_TRANSFORM, ROTATE = 0x8003D588, 0x8003D608, 0x80070490
PROJECT, POINT_TILE, RECTANGLE_TILE = 0x80070340, 0x80043518, 0x8004368C
ROTATION, PARENT, SCRATCH = 0x801D0008, 0x801C0008, 0x801B0000
MATRIX_RESULT = bytes((i * 17 + 41) & 255 for i in range(32))


MAIN_SYMBOLS = {
    **WATER_SYMBOLS,
    "DrawPointEffect": POINT_DRAW,
    "CreateRectangleEffect": RECTANGLE_CREATE,
    "DrawRectangleEffect": RECTANGLE_DRAW,
    "SetEffectTransform": TRANSFORM,
    "SetRotatedEffectTransform": ROTATED_TRANSFORM,
    "RotMatrixYXZ": ROTATE,
    "RotTransPers3": PROJECT,
    "DrawPointTile": POINT_TILE,
    "DrawRectangleTile": RECTANGLE_TILE,
    "ModelDepthLimit": DEPTH_LIMIT,
    "GsGetLs": GET_LS,
    "GsSetLsMatrix": SET_LS,
    "UpdateModelPart": UPDATE,
}


class PointMachine(WaterMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.record = 0
        self.project_index = 0
        self.projections = []
        self.point_entries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in (
                "SetEffectTransform",
                "SetRotatedEffectTransform",
                "UpdateModelPart",
                "GsGetLs",
                "GsSetLsMatrix",
                "RotTransPers3",
                "DrawPointTile",
                "DrawRectangleTile",
            )
        }
        for entry in self.point_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def observe(self, cpu, address, size, data):
        if (
            self.pool_entries.get(address) == "memset"
            and cpu.reg_read(mips.UC_MIPS_REG_A2) == 88
        ):
            self.events.append(
                ("clear_transform", cpu.reg_read(mips.UC_MIPS_REG_A1), 88)
            )
        else:
            super().observe(cpu, address, size, data)

    def boundary(self, cpu, address, size, data):
        address = self.point_entries.get(address, address)
        symbols = self.symbols
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address in (
            symbols["SetEffectTransform"],
            symbols["SetRotatedEffectTransform"],
        ):
            rotation = (
                get(self, args[1], 6)
                if address == symbols["SetRotatedEffectTransform"]
                else bytes(6)
            )
            parent = (
                args[2] if address == symbols["SetRotatedEffectTransform"] else args[1]
            )
            self.events.append(("origin", get(self, args[0], 12), rotation, parent))
            return
        if address == symbols["UpdateModelPart"]:
            self.events.append(("coordinate", get(self, args[0], 88)))
            return
        if address == symbols["GsGetLs"]:
            self.events.append(("matrix", get(self, args[0], 88)))
            put(self, args[1], MATRIX_RESULT)
        elif address == symbols["GsSetLsMatrix"]:
            self.events.append(("publish", get(self, args[0], 32)))
        elif address == symbols["RotTransPers3"]:
            payload = self.record + 12
            index = self.project_index * 3
            if args[:3] != [payload + 0x10 + (index + i) * 8 for i in range(3)]:
                raise ValueError("particle projection source order differs")
            self.events.append(("project", get(self, payload, 236)))
            sp = cpu.reg_read(mips.UC_MIPS_REG_SP)
            outputs = [args[3], *read(self, sp + 16, "<4I")]
            xy, depth = self.projections[self.project_index]
            self.project_index += 1
            for target, position in zip(outputs[:3], xy, strict=True):
                put(self, target, struct.pack("<2h", *position))
            put(self, outputs[3], struct.pack("<I", 0x12345678))
            put(self, outputs[4], struct.pack("<I", 0xFEDCBA98))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        else:
            rectangle = address == symbols["DrawRectangleTile"]
            self.events.append(
                (
                    "tile",
                    rectangle,
                    get(self, args[0] + 4, 3),
                    read(self, args[0] + 8, "<2h"),
                    read(self, args[0] + 12, "<2H") if rectangle else None,
                    signed(args[1]),
                    signed(args[2]),
                    get(self, self.record + 12, 236),
                )
            )
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def coordinate(position, rotation, parent):
    part = bytearray(88)
    part[24:36] = position
    part[80:86] = rotation
    struct.pack_into("<I", part, 72, parent)
    return part


def transform_events(position, rotation, parent, rotated=None):
    part = coordinate(position, rotation, parent)
    if rotated is None:
        rotated = bytearray(part)
        rotated[4:24] = IDENTITY_MATRIX[:20]
    return [
        ("origin", position, rotation, parent),
        ("clear_transform", 0, 88),
        ("coordinate", bytes(part)),
        ("matrix", bytes(rotated)),
        ("publish", MATRIX_RESULT),
    ]


def check_transforms(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for position, parent, angles in itertools.product(
        ((0, 0, 0, 17), (-2147483648, 2147483647, -1, -19)),
        (0, 1, PARENT),
        ((0, 0, 0), (1024, -1024, 2048), (-32768, 32767, -2049), (2137, -3141, 691)),
    ):
        for entry in (
            symbols["SetEffectTransform"],
            symbols["SetRotatedEffectTransform"],
        ):
            expected, _ = prepare(machines, 0, position, 1, symbols)
            expected[ROTATION - 8] = bytearray(
                b"\x69" * 8 + struct.pack("<4h", *angles, -1234) + b"\x96" * 8
            )
            expected[PARENT - 8] = bytearray((i * 13 + 17) & 255 for i in range(104))
            for machine in machines:
                for base in (ROTATION - 8, PARENT - 8):
                    put(machine, base, bytes(expected[base]))
            xyz = struct.pack("<3i", *position[:3])
            rotation = (
                struct.pack("<3h", *angles)
                if entry == symbols["SetRotatedEffectTransform"]
                else bytes(6)
            )
            part = coordinate(xyz, rotation, parent)
            put(machines[0], SCRATCH, bytes(part))
            machines[0].call(symbols["RotMatrixYXZ"], SCRATCH + 80, SCRATCH + 4)
            rotated = get(machines[0], SCRATCH, 88)
            events = transform_events(xyz, rotation, parent, rotated)
            args = (
                (POSITION, ROTATION, parent)
                if entry == symbols["SetRotatedEffectTransform"]
                else (POSITION, parent)
            )
            run(machines, expected, entry, args, events=events)
            count += 1
    return count


def expected_update(
    expected, active, record, rectangle, projections, limit, symbols=MAIN_SYMBOLS
):
    payload = record + 12
    state = bytearray(peek(expected, payload, 236))
    age, lifetime, gravity, blend = struct.unpack_from("<4h", state, 0xDC)
    events = []
    if age >= 0:
        color = bytes(
            min(255, max(0, state[0xD0 + i] + step * age))
            for i, step in enumerate(struct.unpack_from("<3h", state, 0xD4))
        )
        for i in range(48):
            before = struct.unpack_from("<h", state, 0x10 + i * 2)[0]
            velocity = struct.unpack_from("<h", state, 0x70 + i * 2)[0]
            struct.pack_into("<h", state, 0x10 + i * 2, short(before + velocity))
        parent = struct.unpack_from("<I", state, 0xE4)[0]
        events.extend(transform_events(bytes(state[:12]), bytes(6), parent))
        for group, (xy, raw_depth) in enumerate(projections):
            events.append(("project", bytes(state)))

            def accelerate():
                for i in range(group * 3, group * 3 + 3):
                    offset = 0x72 + i * 8
                    velocity = struct.unpack_from("<h", state, offset)[0]
                    struct.pack_into("<h", state, offset, short(velocity + gravity))

            if not rectangle:
                accelerate()
            depth = signed(raw_depth) >> 2
            for x, y in xy:
                if rectangle or (
                    depth != 0 and depth <= limit and abs(x) <= 160 and abs(y) <= 120
                ):
                    events.append(
                        (
                            "tile",
                            rectangle,
                            color,
                            (x, y),
                            struct.unpack_from("<2H", state, 0xE8)
                            if rectangle
                            else None,
                            blend,
                            depth,
                            bytes(state),
                        )
                    )
            if rectangle:
                accelerate()
    struct.pack_into("<h", state, 0xDC, short(age + 1))
    patch(expected, payload, state)
    if age >= lifetime:
        events.append(("remove", record))
        expect_unlink(expected, active, record, len(active) - 1, symbols)
    return events


def update(
    machines,
    expected,
    active,
    record,
    rectangle,
    projections,
    limit,
    symbols=MAIN_SYMBOLS,
):
    for machine in machines:
        machine.record = record
        machine.project_index = 0
        machine.projections = projections
    events = expected_update(
        expected, active, record, rectangle, projections, limit, symbols
    )
    run(
        machines,
        expected,
        symbols["DrawRectangleEffect"] if rectangle else symbols["DrawPointEffect"],
        (record,),
        events=events,
    )


def install_limit(machines, expected, value, symbols=MAIN_SYMBOLS):
    expected[symbols["ModelDepthLimit"] - 8] = bytearray(
        b"\x69" * 8 + struct.pack("<i", value) + b"\x96" * 8
    )
    for machine in machines:
        put(
            machine,
            symbols["ModelDepthLimit"] - 8,
            bytes(expected[symbols["ModelDepthLimit"] - 8]),
        )


def check_updates(machines, symbols=MAIN_SYMBOLS):
    count = 0
    edges = (
        (0, 0),
        (-160, -120),
        (160, 120),
        (-161, 0),
        (161, 0),
        (0, -121),
        (0, 121),
        (-32768, 32767),
    )
    for rectangle, age, lifetime, limit in itertools.product(
        (False, True),
        (-32768, -2, -1, 0, 1, 19, 20, 32767),
        (-32768, -1, 0, 20, 32767),
        (-1, 0, 100),
    ):
        expected, active = prepare(machines, 3, (1, -2, 3, 4), 1, symbols)
        record = active[count % 3]
        payload = record + 12
        state = bytearray((i * 71 + count * 23) & 255 for i in range(236))
        struct.pack_into(
            "<4h",
            state,
            0xDC,
            age,
            lifetime,
            (-32768, -1, 0, 32767)[count % 4],
            (-32768, -1, 0, 7, 32767)[count % 5],
        )
        struct.pack_into("<I", state, 0xE4, PARENT if count % 2 else 0)
        patch(expected, payload, bytes(state), machines)
        word(expected, record + 4, 2 if rectangle else 1, machines)
        install_limit(machines, expected, limit, symbols)
        depths = (0, 1, 3, 4, -1, -4, 400, 403, 404, -2147483648, 2147483647)
        projections = [
            (
                tuple(edges[(count + group * 3 + i) % len(edges)] for i in range(3)),
                depths[(count + group) % len(depths)],
            )
            for group in range(4)
        ]
        update(
            machines, expected, active, record, rectangle, projections, limit, symbols
        )
        count += 1
    return count


def encode_points(row):
    state = bytearray(236)
    struct.pack_into("<3i", state, 0, *(row["position"][axis] for axis in "xyz"))
    for i, particle in enumerate(row["particles"]):
        for offset, name in ((0x10, "position"), (0x70, "velocity")):
            struct.pack_into(
                "<3h", state, offset + i * 8, *(particle[name][axis] for axis in "xyz")
            )
    state[0xD0:0xD3] = bytes(row["color"])
    struct.pack_into("<3h", state, 0xD4, *(row["color_step"][axis] for axis in "xyz"))
    struct.pack_into(
        "<4h",
        state,
        0xDC,
        *(row[name] for name in ("age", "lifetime", "gravity", "blend")),
    )
    struct.pack_into("<I", state, 0xE4, 0 if row["parent"] is None else PARENT)
    if row["size"] is not None:
        struct.pack_into("<2h", state, 0xE8, *row["size"])
    return bytes(state)


def replay_points(machines, directory):
    records = descriptors = ticks = 0
    for filename, sized_only in (
        ("jp-surface-oracle.jsonl", False),
        ("jp-sprite-oracle.jsonl", True),
    ):
        with (directory / filename).open() as rows:
            for line in rows:
                row = json.loads(line)

                def selected(entries):
                    return [
                        entry["Points"]
                        for entry in entries
                        if "Points" in entry
                        and (not sized_only or entry["Points"]["size"] is not None)
                    ]

                before = selected(row["before"])
                if not before:
                    continue
                expected, active = prepare(machines, len(before), (0, 0, 0, 0), 1)
                originals = dict(zip(active, before, strict=True))
                for record, points in originals.items():
                    patch(expected, record + 12, encode_points(points), machines)
                install_limit(machines, expected, 100)
                projections = [(((0, 0),) * 3, 0)] * 4
                for _ in range(row["ticks"]):
                    if not active:
                        break
                    for record in active[:]:
                        update(
                            machines,
                            expected,
                            active,
                            record,
                            originals[record]["size"] is not None,
                            projections,
                            100,
                        )
                        ticks += 1
                for machine in machines:
                    actual = []
                    for record in active:
                        points = decode_points(machine, record)["Points"]
                        original = originals[record]
                        # The guarded payload comparison also checks these encoded pointers.
                        points["parent"] = original["parent"]
                        if original["size"] is not None:
                            points["size"] = list(
                                read(machine, record + 12 + 0xE8, "<2h")
                            )
                        actual.append(points)
                    if actual != selected(row["after"]):
                        raise ValueError(
                            f"saved JP point states differ: {filename}, record {records}"
                        )
                descriptors += len(before)
                records += 1
    return records, descriptors, ticks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before particle checks")
    machines = [PointMachine(original), PointMachine(rebuilt)]
    for initial in (0, 61, 62):
        expected, active = prepare(machines, initial, (1, -2, 3, -4), 1)
        events = []
        record = construct(expected, active, 5, 2, events)
        run(machines, expected, RECTANGLE_CREATE, result=record + 12, events=events)
    print(
        f"Point effects: 3 constructors, {check_transforms(machines)} transforms and {check_updates(machines)} update cases pass",
        flush=True,
    )
    if args.private:
        records, descriptors, ticks = replay_points(machines, args.private)
        print(
            f"Existing JP oracles: {records} point-bearing records / {descriptors} descriptors / {ticks} particle updates pass"
        )


if __name__ == "__main__":
    main()
