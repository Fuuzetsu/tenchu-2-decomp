#!/usr/bin/env python3
"""Check ripple/blood-pool geometry, lifetime and existing JP surface records.

Reuses the particle/pool instruction fixture. Transform setup and pool removal
execute; SDK matrix composition, projection and quad submission are observed
boundaries. No GPU output or ordinary-play validation is claimed.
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
from check_effect_pool import LIST, expect_unlink, patch, run, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_model_draw import ROT_TRANS_PERS
from check_point_effects import (
    MAIN_SYMBOLS as POINT_SYMBOLS,
    PARENT,
    PROJECT,
    PointMachine,
    install_limit,
    transform_events,
)
from check_sprite_effects import divide
from check_water_effects import POSITION, construct, peek, prepare

RIPPLE_DRAW, RIPPLE_QUAD, SUBMIT = 0x80044828, 0x800C5218, 0x80043B70
POOL_CREATE, POOL_DRAW, POOL_SPAWN = 0x800414B0, 0x800414F0, 0x80041988
POOL_QUAD, MASK_CLUT = 0x800C5010, 0x8008EB20
HEIGHT, CURRENT_NODE, NODE = 0x8002D960, 0x8008E810, 0x801D1008
TRAPS = {
    ("x", "zero"): 0x80044950,
    ("x", "overflow"): 0x80044968,
    ("z", "zero"): 0x800449A8,
    ("z", "overflow"): 0x800449C0,
}


MAIN_SYMBOLS = {
    **POINT_SYMBOLS,
    "DrawWaterRipple": RIPPLE_DRAW,
    "WaterRippleQuad": RIPPLE_QUAD,
    "DrawFlatTexturedQuad": SUBMIT,
    "CreateBloodPool": POOL_CREATE,
    "DrawBloodPool": POOL_DRAW,
    "SpawnBloodPool": POOL_SPAWN,
    "BloodPoolQuad": POOL_QUAD,
    "BloodMaskClut": MASK_CLUT,
    "GetTerrainHeight": HEIGHT,
    "TerrainCurrentNode": CURRENT_NODE,
    "EffectList": LIST,
    "RotTransPers": ROT_TRANS_PERS,
    "RotTransPers3": PROJECT,
}


def surface_traps(symbols):
    return {
        key: symbols["DrawWaterRipple"] + at - RIPPLE_DRAW for key, at in TRAPS.items()
    }


class SurfaceTrap(Exception):
    pass


class SurfaceMachine(PointMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.quad = 0
        self.corners = {}
        self.draws = []
        self.origin = None
        self.terrain_height = 0
        self.terrain_changes = {}
        self.surface_entries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in ("RotTransPers", "DrawFlatTexturedQuad", "GetTerrainHeight")
        }
        entry = symbols["DrawWaterRipple"]
        for trap in surface_traps(symbols).values():
            self.surface_entries[self.redirects.get(entry, entry) + trap - entry] = trap
        for entry in self.surface_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        address = self.surface_entries.get(
            address, self.point_entries.get(address, address)
        )
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address in surface_traps(self.symbols).values():
            self.events.append(("trap", address))
            raise SurfaceTrap(address)
        if address == self.symbols["RotTransPers"]:
            if args[2:] != [0, 0]:
                raise ValueError("surface single-point projection outputs differ")
            self.quad = args[1] - 32
            point = read(self, args[0], "<3h")
            self.corners[3] = point
            self.events.append(("project_one", point))
            xy, depth, _, _ = self.projections[self.project_index]
            self.project_index += 1
            put(self, args[1], struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == self.symbols["RotTransPers3"]:
            sp = cpu.reg_read(mips.UC_MIPS_REG_SP)
            extra = read(self, sp + 16, "<4I")
            if (args[3], *extra) != (
                self.quad + 24,
                self.quad + 16,
                self.quad + 8,
                0,
                0,
            ):
                raise ValueError("surface corner projection destinations differ")
            points = tuple(read(self, source, "<3h") for source in args[:3])
            self.events.append(("corners", points))
            _, _, xy, depth = self.projections[self.project_index - 1]
            for index, point, screen in zip((2, 1, 0), points, xy, strict=True):
                self.corners[index] = point
                put(self, self.quad + 8 + index * 8, struct.pack("<2h", *screen))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == self.symbols["DrawFlatTexturedQuad"]:
            if args[0] != self.quad or args[2] not in (0, 1):
                raise ValueError("surface quad or blend differs")
            packet = get(self, self.quad, 40)
            self.events.append(("quad", packet, signed(args[1]), args[2]))
            self.draws.append(
                dict(
                    image=struct.unpack_from("<I", packet)[0],
                    position=self.origin,
                    corners=[list(self.corners[i]) for i in range(4)],
                    color=list(packet[4:7]),
                    blend="Opaque"
                    if args[2] == 0
                    else "SubtractMask"
                    if struct.unpack_from("<H", packet, 14)[0]
                    == read(self, self.symbols["BloodMaskClut"], "<H")[0]
                    else "Add",
                )
            )
        elif address == self.symbols["GetTerrainHeight"]:
            self.events.append(("height", *map(signed, args)))
            for target, value in self.terrain_changes.items():
                put(self, target, value)
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.terrain_height & 0xFFFFFFFF)
        else:
            return super().boundary(cpu, address, size, data)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def expected_update(expected, active, record, projections, limit, symbols=MAIN_SYMBOLS):
    payload = record + 12
    state = peek(expected, payload, 236)
    age = struct.unpack_from("<h", state, 0x98)[0]
    lifetime = struct.unpack_from("<h", state, 0xA8)[0]
    next_age = short(age + 1)
    patch(expected, payload + 0x98, struct.pack("<h", next_age))
    if next_age >= lifetime:
        expect_unlink(expected, active, record, len(active) - 1, symbols=symbols)
        return [("remove", record)], None
    if age < 0:
        return [], None

    parent = struct.unpack_from("<I", state, 0x94)[0]
    events = [("clear_transform", 0, 88)]
    events.extend(transform_events(state[:12], bytes(6), parent))
    radius = signed(struct.unpack_from("<i", state, 0x64)[0] * next_age)
    width = struct.unpack_from("<h", state, 0x74)[0]
    depth = struct.unpack_from("<h", state, 0x7C)[0]
    rise_x = struct.unpack_from("<h", state, 0x84)[0]
    rise_z = struct.unpack_from("<h", state, 0x8C)[0]
    quad = bytearray(peek(expected, symbols["WaterRippleQuad"], 40))
    quad[4:7] = bytes([(64 - next_age * 2) & 255]) * 3
    for (sx, sz), (xy, raw_depth, outer_xy, outer_depth) in zip(
        ((-1, -1), (1, -1), (1, 1), (-1, 1)), projections, strict=True
    ):
        heights = []
        for axis, numerator, denominator in (
            ("x", signed(sx * rise_x * radius), width),
            ("z", signed(sz * rise_z * radius), depth),
        ):
            trap = (
                "zero"
                if denominator == 0
                else "overflow"
                if numerator == -0x80000000 and denominator == -1
                else None
            )
            if trap:
                # Owned trap cases deliberately stop in the first quadrant.
                address = surface_traps(symbols)[axis, trap]
                events.append(("trap", address))
                return events, address
            heights.append(divide(numerator, denominator))
        hx, hz = heights
        corners = (
            (short(sx * radius), short(hx + hz), short(sz * radius)),
            (0, short(hz), short(sz * radius)),
            (short(sx * radius), short(hx), 0),
            (0, 0, 0),
        )
        events.append(("project_one", corners[3]))
        struct.pack_into("<2h", quad, 32, *xy)
        z = signed(raw_depth) >> 2
        if z == 0 or z > limit or abs(xy[0]) > 192 or abs(xy[1]) > 152:
            continue
        events.append(("corners", tuple(corners[i] for i in (2, 1, 0))))
        for index, screen in zip((2, 1, 0), outer_xy, strict=True):
            struct.pack_into("<2h", quad, 8 + index * 8, *screen)
        ordering_depth = signed(z + (signed(outer_depth) >> 2)) >> 1
        events.append(("quad", bytes(quad), ordering_depth, 1))
    return events, None


def expected_pool_update(
    expected, active, record, projections, limit, symbols=MAIN_SYMBOLS
):
    payload = record + 12
    data = peek(expected, payload, 236)
    age = struct.unpack_from("<h", data, 0x98)[0]
    lifetime = struct.unpack_from("<h", data, 0xA8)[0]
    next_age = short(age + 1)
    patch(expected, payload + 0x98, struct.pack("<h", next_age))
    if age >= lifetime:
        expect_unlink(expected, active, record, len(active) - 1, symbols=symbols)
        return [("remove", record)], None
    parent = struct.unpack_from("<I", data, 0x94)[0]
    events = transform_events(data[:12], bytes(6), parent)
    radius = (next_age + 20) * 10 if next_age < 40 else 600
    width, depth, rise_x, rise_z = (
        struct.unpack_from("<h", data, offset)[0] for offset in (0x74, 0x7C, 0x84, 0x8C)
    )
    corners = []
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        x, z = sx * radius, sz * radius
        y = (
            divide(signed(x * rise_x), width) + divide(signed(z * rise_z), depth)
            if width and depth
            else 0
        )
        corners.append((short(x), short(y), short(z)))
    quad = bytearray(peek(expected, symbols["BloodPoolQuad"], 40))
    xy, raw_depth, outer_xy, outer_depth = projections[0]
    events.append(("project_one", corners[3]))
    struct.pack_into("<2h", quad, 32, *xy)
    z = signed(raw_depth) >> 2
    if z == 0 or z > limit or abs(xy[0]) > 192 or abs(xy[1]) > 152:
        return events, None
    events.append(("corners", tuple(corners[i] for i in (2, 1, 0))))
    for index, screen in zip((2, 1, 0), outer_xy, strict=True):
        struct.pack_into("<2h", quad, 8 + index * 8, *screen)
    ordering_depth = signed(z + (signed(outer_depth) >> 2)) >> 1
    fade = (lifetime - next_age) * 2
    if fade >= 128:
        events.append(("quad", bytes(quad), ordering_depth, 0))
    else:
        quad[4:7] = bytes([fade & 255]) * 3
        events.append(("quad", bytes(quad), ordering_depth, 1))
        page = struct.unpack_from("<H", quad, 22)[0]
        struct.pack_into("<H", quad, 22, (page & 0xFF9F) | 0x40)
        quad[14:16] = peek(expected, symbols["BloodMaskClut"], 2)
        events.append(("quad", bytes(quad), ordering_depth, 1))
    return events, None


def update(
    machines,
    expected,
    active,
    record,
    projections,
    limit,
    pool=False,
    symbols=MAIN_SYMBOLS,
):
    origin = dict(zip("xyz", struct.unpack("<3i", peek(expected, record + 12, 12))))
    for machine in machines:
        machine.record = record
        machine.project_index = 0
        machine.projections = projections
        machine.draws.clear()
        machine.origin = origin
    oracle = expected_pool_update if pool else expected_update
    events, trap = oracle(expected, active, record, projections, limit, symbols=symbols)
    if trap is None:
        run(
            machines,
            expected,
            symbols["DrawBloodPool"] if pool else symbols["DrawWaterRipple"],
            (record,),
            events=events,
        )
    else:
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(symbols["DrawWaterRipple"], record)
            except SurfaceTrap as error:
                if error.args != (trap,) or machine.events != events:
                    raise ValueError("ripple trap stage/events differ") from error
            else:
                raise ValueError("expected ripple division trap")
        verify(machines, expected)
    return trap


def install_quad(machines, expected, private=False, symbols=MAIN_SYMBOLS):
    quad = bytearray((i * 13 + 79) & 255 for i in range(40))
    if private:
        quad = bytearray(40)
        struct.pack_into("<I", quad, 0, 17)
        quad[4:7] = bytes([128]) * 3
    expected[symbols["WaterRippleQuad"] - 8] = bytearray(
        b"\x69" * 8 + quad + b"\x96" * 8
    )
    for machine in machines:
        put(
            machine,
            symbols["WaterRippleQuad"] - 8,
            bytes(expected[symbols["WaterRippleQuad"] - 8]),
        )
    # The first template follows the free-slot table, including its old end guard.
    if private:
        struct.pack_into("<I", quad, 0, 4)
    region = expected[symbols["EffectList"] - 8]
    region[symbols["BloodPoolQuad"] - (symbols["EffectList"] - 8) :] = (
        quad + b"\x96" * 8
    )
    for machine in machines:
        put(machine, symbols["EffectList"] - 8, bytes(region))
    patch(expected, symbols["BloodMaskClut"], struct.pack("<H", 0xBEEF), machines)


def state(age, lifetime, speed, plane, parent=0):
    result = bytearray((i * 37 + 101) & 255 for i in range(236))
    struct.pack_into("<4i", result, 0, -2147483648, 2147483647, -17, 19)
    struct.pack_into("<i", result, 0x64, speed)
    for offset, value in zip((0x74, 0x7C, 0x84, 0x8C), plane, strict=True):
        struct.pack_into("<h", result, offset, value)
    struct.pack_into("<I", result, 0x94, parent)
    struct.pack_into("<h", result, 0x98, age)
    struct.pack_into("<h", result, 0xA8, lifetime)
    return bytes(result)


def setup(
    machines,
    data,
    selected=0,
    limit=100,
    private=False,
    pool=False,
    symbols=MAIN_SYMBOLS,
):
    expected, active = prepare(machines, 3, (1, -2, 3, -4), 1, symbols=symbols)
    record = active[selected]
    patch(expected, record + 12, data, machines)
    word(expected, record + 4, 10 if pool else 13, machines)
    install_limit(machines, expected, limit, symbols=symbols)
    install_quad(machines, expected, private, symbols=symbols)
    return expected, active, record


def check_owned(machines, symbols=MAIN_SYMBOLS):
    count = traps = 0
    planes = ((1, 1, 0, 0), (317, 521, -701, 997), (-1, -32768, 32767, -32768))
    visible = [((0, 0), 400, ((17, -23), (-31, 47), (61, -73)), 407)] * 4
    for age, lifetime, speed, plane in itertools.product(
        (-32768, -2, -1, 0, 1, 15, 31, 127, 128, 255, 256, 32767),
        (-32768, -1, 0, 32, 32767),
        (0, -1, 20, 32768, 2147483647, -2147483648),
        planes,
    ):
        # Singular signed division is covered separately with a known first trap.
        if plane[0] == -1 and speed == -2147483648:
            continue
        data = state(age, lifetime, speed, plane, PARENT if count % 2 else 0)
        expected, active, record = setup(machines, data, count % 3, symbols=symbols)
        if (
            update(machines, expected, active, record, visible, 100, symbols=symbols)
            is not None
        ):
            raise ValueError("unexpected owned ripple trap")
        count += 1

    edges = (
        (0, 0),
        (192, 152),
        (-192, -152),
        (193, 0),
        (-193, 0),
        (0, 153),
        (0, -153),
        (-32768, 32767),
    )
    depths = (0, 1, 3, 4, -1, -4, 399, 400, 403, 404, -2147483648, 2147483647)
    for xy, z, limit in itertools.product(edges, depths, (-1, 0, 100, 2147483647)):
        projections = [
            (xy, z, visible[0][2], depths[(count + i) % len(depths)])
            if i % 2 == 0
            else visible[0]
            for i in range(4)
        ]
        expected, active, record = setup(
            machines, state(1, 32, -567, planes[1]), limit=limit, symbols=symbols
        )
        update(machines, expected, active, record, projections, limit, symbols=symbols)
        count += 1

    for plane, speed, wanted in (
        ((0, 1, 0, 0), 20, ("x", "zero")),
        ((1, 0, 0, 0), 20, ("z", "zero")),
        ((-1, 1, 1, 0), -2147483648, ("x", "overflow")),
        ((1, -1, 0, 1), -2147483648, ("z", "overflow")),
    ):
        expected, active, record = setup(
            machines, state(0, 32, speed, plane), symbols=symbols
        )
        if (
            update(machines, expected, active, record, visible, 100, symbols=symbols)
            != surface_traps(symbols)[wanted]
        ):
            raise ValueError("wrong explicit ripple division trap")
        traps += 1
    return count, traps


def check_pool_updates(machines, symbols=MAIN_SYMBOLS):
    count = 0
    planes = (
        (1, 1, 0, 0),
        (317, 521, -701, 997),
        (-1, -32768, 32767, -32768),
        (0, 0, -32768, 32767),
        (0, 17, 123, -456),
        (17, 0, -123, 456),
    )
    visible = [((0, 0), 400, ((17, -23), (-31, 47), (61, -73)), 407)]
    for age, lifetime, plane in itertools.product(
        (
            -32768,
            -16405,
            -22,
            -21,
            -20,
            -2,
            -1,
            0,
            1,
            38,
            39,
            40,
            234,
            235,
            236,
            298,
            299,
            300,
            301,
            32767,
        ),
        (-32768, -1, 0, 40, 300, 32767),
        planes,
    ):
        data = state(age, lifetime, 0x12345678, plane, PARENT if count % 2 else 0)
        expected, active, record = setup(
            machines, data, count % 3, pool=True, symbols=symbols
        )
        update(
            machines, expected, active, record, visible, 100, pool=True, symbols=symbols
        )
        count += 1
    edges = (
        (0, 0),
        (192, 152),
        (-192, -152),
        (193, 0),
        (-193, 0),
        (0, 153),
        (0, -153),
        (-32768, 32767),
    )
    depths = (0, 1, 3, 4, -1, -4, 399, 400, 403, 404, -2147483648, 2147483647)
    for xy, z, limit, age in itertools.product(edges, depths, (-1, 0, 100), (1, 236)):
        projections = [(xy, z, visible[0][2], depths[count % len(depths)])]
        expected, active, record = setup(
            machines,
            state(age, 300, 0, planes[1]),
            limit=limit,
            pool=True,
            symbols=symbols,
        )
        update(
            machines,
            expected,
            active,
            record,
            projections,
            limit,
            pool=True,
            symbols=symbols,
        )
        count += 1
    return count


def expected_pool_spawn(
    expected, active, source, height, changes, events, symbols=MAIN_SYMBOLS
):
    record = construct(expected, active, 9, 10, events, symbols=symbols)
    payload = record + 12
    word(expected, payload + 0x94, 0)
    patch(expected, payload, peek(expected, source, 16))
    patch(expected, payload + 0x98, bytes(2))
    patch(expected, payload + 0xA8, struct.pack("<h", 300))
    events.append(("height", *struct.unpack("<3i", peek(expected, source, 12)), 1))
    for target, value in changes.items():
        patch(expected, target, value)

    def field(address, fmt="<h"):
        return struct.unpack(fmt, peek(expected, address, struct.calcsize(fmt)))[0]

    def half(offset, value):
        patch(expected, payload + offset, struct.pack("<h", short(value)))

    if height == -2147483648:
        word(expected, payload + 4, field(source + 4, "<i"))
        for offset, value in ((0x84, 0), (0x8C, 0), (0x74, 1), (0x7C, 1)):
            half(offset, value)
    else:
        node = field(symbols["TerrainCurrentNode"], "<I")
        word(expected, payload + 4, height)
        half(0x74, field(node + 8) - field(node + 4))
        half(0x7C, field(node + 10) - field(node + 6))
        slope = field(node + 12) & 0xC000
        if slope == 0x8000:
            half(0x84, field(node + 2))
            half(0x8C, 0)
        elif slope == 0xC000:
            half(0x84, 0)
            half(0x8C, field(node + 2))
        node = field(symbols["TerrainCurrentNode"], "<I")
        if field(node + 12) & 0xF00 in (0x200, 0x300):
            half(0x98, field(payload + 0xA8) - 128)
    return record


def check_pool_construction(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for initial in (0, 61, 62):
        expected, active = prepare(
            machines, initial, (1, -2, 3, -4), 1, symbols=symbols
        )
        events = []
        record = construct(expected, active, 9, 10, events, symbols=symbols)
        run(
            machines,
            expected,
            symbols["CreateBloodPool"],
            result=record + 12,
            events=events,
        )
        count += 1

    cases = [
        (initial, height, slope | material, "none")
        for initial, height, slope, material in itertools.product(
            (0, 61, 62),
            (-2147483648, -2147483647, 0, 2147483647),
            (0, 0x4000, 0x8000, 0xC000),
            (0, 0x200, 0x300, 0x400),
        )
    ]
    cases += [
        (62, height, 0x8200, alias)
        for height, alias in itertools.product(
            (-2147483648, 3719), ("position", "parent", "node", "query")
        )
    ]
    cases += [(62, height, 0x4000, "query") for height in (-2147483648, 3719)]
    for initial, height, material, alias in cases:
        expected, active = prepare(
            machines,
            initial,
            (2147483647, -2147483648, -1907, 0x12345678),
            1,
            symbols=symbols,
        )
        expected[NODE - 8] = bytearray(
            b"\x69" * 8
            + struct.pack(
                "<6h2H", -1234, -32768, -32768, 32767, 32767, -32768, material, 0x5678
            )
            + b"\x96" * 8
        )
        expected[symbols["TerrainCurrentNode"] - 8] = bytearray(
            b"\x69" * 8 + struct.pack("<I", NODE) + b"\x96" * 8
        )
        for machine in machines:
            for base in (NODE - 8, symbols["TerrainCurrentNode"] - 8):
                put(machine, base, bytes(expected[base]))
        source = POSITION
        target = active[4] + 12 if initial == 62 else None
        changes = {}
        if alias == "position":
            source = target
        elif alias == "parent":
            source = target + 0x94
        elif alias == "node":
            word(expected, symbols["TerrainCurrentNode"], target + 0x70, machines)
            changes = {
                target + 0x70: struct.pack(
                    "<6h2H", -1, 111, -123, 0, 32767, -15872, 0x8000, 0
                )
            }
        elif alias == "query":
            changes = {
                POSITION + 4: struct.pack("<i", 0x76543210),
                target + 0xA8: struct.pack("<h", -32768),
                target + 0x84: struct.pack("<h", 1234),
            }
        for machine in machines:
            machine.terrain_height = height
            machine.terrain_changes = changes
        events = []
        record = expected_pool_spawn(
            expected, active, source, height, changes, events, symbols=symbols
        )
        run(
            machines,
            expected,
            symbols["SpawnBloodPool"],
            (source,),
            result=record + 12,
            events=events,
        )
        count += 1
    return count


def encode(row):
    plane = (*row["plane"]["extent"], *row["plane"]["slope"])
    result = bytearray(
        state(
            row["age"],
            row["lifetime"],
            row.get("speed", 0),
            plane,
            PARENT if row["parent"] is not None else 0,
        )
    )
    struct.pack_into("<3i", result, 0, *(row["position"][axis] for axis in "xyz"))
    return bytes(result)


def decode(machine, record, parent, pool=False):
    payload = record + 12
    result = dict(
        position=dict(zip("xyz", read(machine, payload, "<3i"))),
        parent=parent,
        age=read(machine, payload + 0x98, "<h")[0],
        lifetime=read(machine, payload + 0xA8, "<h")[0],
        plane=dict(
            extent=[
                read(machine, payload + offset, "<h")[0] for offset in (0x74, 0x7C)
            ],
            slope=[read(machine, payload + offset, "<h")[0] for offset in (0x84, 0x8C)],
        ),
        speed=read(machine, payload + 0x64, "<i")[0],
    )
    if pool:
        del result["speed"]
    return result


def replay(machines, directory, pool=False):
    drawing_records = state_records = ticks = draws = 0
    kind = "Pool" if pool else "Ripple"
    visible = [((0, 0), 400, ((0, 0),) * 3, 400)] * 4
    for line in (
        (directory / "jp-surface-drawing-oracle.jsonl").read_text().splitlines()
    ):
        row = json.loads(line)
        if kind not in row["before"]:
            continue
        expected, active, record = setup(
            machines, encode(row["before"][kind]), private=True, pool=pool
        )
        update(machines, expected, active, record, visible, 100, pool=pool)
        if any(machine.draws != row["draws"] for machine in machines):
            raise ValueError(
                f"saved JP {kind} drawing differs at record {drawing_records}"
            )
        drawing_records += 1
        draws += len(row["draws"])

    def selected(entries):
        return [entry[kind] for entry in entries if kind in entry]

    hidden = [((0, 0), 0, ((0, 0),) * 3, 0)] * 4
    for line in (directory / "jp-surface-oracle.jsonl").read_text().splitlines():
        row = json.loads(line)
        before = selected(row["before"])
        if not before:
            continue
        expected, active = prepare(machines, len(before), (0, 0, 0, 0), 1)
        originals = dict(zip(active, before, strict=True))
        install_limit(machines, expected, 100)
        install_quad(machines, expected)
        for record, ripple in originals.items():
            patch(expected, record + 12, encode(ripple), machines)
            word(expected, record + 4, 10 if pool else 13, machines)
        for _ in range(row["ticks"]):
            if not active:
                break
            for record in active[:]:
                update(machines, expected, active, record, hidden, 100, pool=pool)
                ticks += 1
        for machine in machines:
            after = [
                decode(machine, record, originals[record]["parent"], pool)
                for record in active
            ]
            if after != selected(row["after"]):
                raise ValueError(
                    f"saved JP {kind} state differs at record {state_records}"
                )
        state_records += 1
    return drawing_records, draws, state_records, ticks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before surface checks")
    machines = [SurfaceMachine(original), SurfaceMachine(rebuilt)]
    count, traps = check_owned(machines)
    print(
        f"Surface effects: {count} returning ripple cases and {traps} division traps pass",
        flush=True,
    )
    print(
        f"Blood pools: {check_pool_construction(machines)} construction and {check_pool_updates(machines)} update cases pass",
        flush=True,
    )
    if args.private:
        for pool in (False, True):
            records, draws, states, ticks = replay(machines, args.private, pool)
            print(
                f"Existing JP {'pool' if pool else 'ripple'} oracles: {records} drawing records / {draws} quads and {states} state records / {ticks} updates pass",
                flush=True,
            )


if __name__ == "__main__":
    main()
