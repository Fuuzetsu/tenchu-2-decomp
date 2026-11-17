#!/usr/bin/env python3
"""Check blood-drop dispatch, motion, contact and existing JP surface records.

Reuses the surface/particle/pool instruction machines and terrain map loader.
Owned cases supply terrain/projection responses; private state replay executes
retail terrain queries. SDK projection/composition, draws and sound remain
observed boundaries. This does not validate GPU output or ordinary play.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import read
from check_effect_pool import (
    CURSOR,
    LIST,
    SLOTS,
    expect_unlink,
    patch,
    reset,
    run,
    seed_list,
    verify,
    word,
)
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_model_draw import ROT_TRANS_PERS
from check_models import IDENTITY_MATRIX
from check_point_effects import (
    PARENT,
    PROJECT,
    coordinate,
    install_limit,
    transform_events,
)
from check_sprite_effects import PROJECT as BILLBOARD, SUBMIT as SPRITE, divide
from check_surface_effects import (
    MAIN_SYMBOLS as SURFACE_SYMBOLS,
    CURRENT_NODE,
    HEIGHT,
    MASK_CLUT,
    NODE,
    SUBMIT,
    SurfaceMachine,
    install_quad,
)
from check_water_effects import construct, peek
from disc import File, name_hash, volume_files

CREATE, DRAW = 0x80040110, 0x80040150
AIR, SUBMERGED, WALL, GROUND, WATER = (
    0x8004028C,
    0x800406C4,
    0x8004090C,
    0x80040C38,
    0x800410A0,
)
CALLBACKS = (AIR, WALL, GROUND, WATER, SUBMERGED)
DROP_IMAGE, SUBMERGED_IMAGE, WALL_IMAGE, SURFACE_IMAGE = (
    0x800C5290,
    0x800C5368,
    0x800C5110,
    0x800C5328,
)
MASK_XY, SOUND, ARENA = 0x8008EB18, 0x8001ECB4, 0x80190000
MISSING = -2147483648
TRAPS = {
    (AIR, "scale", "zero"): 0x800403B4,
    (SUBMERGED, "scale", "zero"): 0x800407E4,
    (GROUND, "x", "zero"): 0x80040D7C,
    (GROUND, "x", "overflow"): 0x80040D94,
    (GROUND, "z", "zero"): 0x80040E24,
    (GROUND, "z", "overflow"): 0x80040E3C,
    (WATER, "x", "zero"): 0x800411A4,
    (WATER, "x", "overflow"): 0x800411BC,
    (WATER, "z", "zero"): 0x8004124C,
    (WATER, "z", "overflow"): 0x80041264,
}


MAIN_SYMBOLS = {
    **SURFACE_SYMBOLS,
    "CreateBloodEffect": CREATE,
    "DrawBloodEffect": DRAW,
    "DrawAirborneBlood": AIR,
    "DrawSubmergedBlood": SUBMERGED,
    "DrawWallBlood": WALL,
    "DrawGroundBlood": GROUND,
    "DrawWaterBlood": WATER,
    "BloodDropSprite": DROP_IMAGE,
    "SubmergedBloodSprite": SUBMERGED_IMAGE,
    "WallBloodQuad": WALL_IMAGE,
    "SurfaceBloodQuad": SURFACE_IMAGE,
    "BloodMaskX": MASK_XY,
    "PlayActorSound": SOUND,
    "TerrainCurrentNode": CURRENT_NODE,
    "GetTerrainHeight": HEIGHT,
    "BloodMaskClut": MASK_CLUT,
    "DrawFlatTexturedQuad": SUBMIT,
    "RotTransPers": ROT_TRANS_PERS,
    "RotTransPers3": PROJECT,
    "ProjectModelPoint": BILLBOARD,
    "DrawSprite": SPRITE,
    "EffectFreeCursor": CURSOR,
    "EffectList": LIST,
    "EffectFreeSlots": SLOTS,
}

MODE_NAMES = {
    AIR: "DrawAirborneBlood",
    WALL: "DrawWallBlood",
    GROUND: "DrawGroundBlood",
    WATER: "DrawWaterBlood",
    SUBMERGED: "DrawSubmergedBlood",
}


def blood_callbacks(symbols):
    return tuple(symbols[name] for name in MODE_NAMES.values())


def blood_traps(symbols):
    return {
        (symbols[MODE_NAMES[entry]], axis, kind): symbols[MODE_NAMES[entry]]
        + at
        - entry
        for (entry, axis, kind), at in TRAPS.items()
    }


class BloodStop(Exception):
    pass


class BloodMachine(SurfaceMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.cpu.mem_map(0x1F800000, 0x1000)
        # The surface captures reject any access through a null terrain node.
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.null_read, begin=12, end=15)
        self.responses = []
        self.response_index = 0
        self.blood_mode = self.symbols["DrawAirborneBlood"]
        self.blood_index = 0
        self.projection = (400, (0, 0))
        self.sprite_address = 0
        self.sounds = []
        self.blood_entries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in (
                *MODE_NAMES.values(),
                "ProjectModelPoint",
                "DrawSprite",
                "PlayActorSound",
            )
        }
        for (entry, _, _), trap in blood_traps(symbols).items():
            self.blood_entries[self.redirects.get(entry, entry) + trap - entry] = trap
        for entry in self.blood_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def null_read(self, cpu, access, address, size, value, data):
        self.events.append(("null_node", address))
        raise BloodStop("null_node", address)

    def boundary(self, cpu, address, size, data):
        address = self.blood_entries.get(
            address,
            self.surface_entries.get(address, self.point_entries.get(address, address)),
        )
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address in blood_traps(self.symbols).values():
            self.events.append(("trap", address))
            raise BloodStop("trap", address)
        if address in blood_callbacks(self.symbols):
            self.blood_mode, self.blood_index = address, signed(args[1])
            self.events.append(("blood", address, signed(args[1])))
            return
        if address == self.symbols["ProjectModelPoint"]:
            self.sprite_address = args[1] - 4
            part = get(self, args[0], 88)
            self.events.append(("billboard", part))
            depth, xy = self.projection
            if xy is not None:
                put(self, args[1], struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == self.symbols["DrawSprite"]:
            if args[0] != self.sprite_address:
                raise ValueError("blood sprite address differs")
            self.events.append(("sprite", get(self, args[0], 36), short(args[1])))
        elif address == self.symbols["GetTerrainHeight"]:
            self.events.append(("height", *map(signed, args)))
            if self.responses is None:
                return
            result, node, changes = self.responses[self.response_index]
            self.response_index += 1
            put(self, self.symbols["TerrainCurrentNode"], struct.pack("<I", node))
            for target, value in changes.items():
                put(self, target, value)
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        elif address == self.symbols["PlayActorSound"]:
            position = read(self, args[0], "<3i")
            self.events.append(("sound", position, short(args[1])))
            self.sounds.append(dict(zip("xyz", position)))
        elif address == self.symbols["RotTransPers"]:
            self.quad = args[1] - 32
            if not args[2] or not args[3]:
                raise ValueError("blood projection omitted its SDK output words")
            point = read(self, args[0], "<3h")
            self.corners[3] = point
            self.events.append(("project_one", point))
            xy, depth, _, _ = self.projections[0]
            put(self, args[1], struct.pack("<2h", *xy))
            for target, value in zip(args[2:], (0x12345678, 0xFEDCBA98), strict=True):
                put(self, target, struct.pack("<I", value))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == self.symbols["RotTransPers3"]:
            extra = read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<4I")
            if (args[3], *extra[:2]) != tuple(self.quad + 8 + i * 8 for i in range(3)):
                raise ValueError("blood quad projection order differs")
            if not all(extra[2:]):
                raise ValueError("blood three-point projection omitted outputs")
            points = tuple(read(self, source, "<3h") for source in args[:3])
            self.events.append(("corners", points))
            _, _, xy, depth = self.projections[0]
            for i, point, screen in zip(range(3), points, xy, strict=True):
                self.corners[i] = point
                put(self, self.quad + 8 + i * 8, struct.pack("<2h", *screen))
            for target, value in zip(extra[2:], (0x87654321, 0x98BADCFE), strict=True):
                put(self, target, struct.pack("<I", value))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == self.symbols["DrawFlatTexturedQuad"]:
            self.origin = dict(
                zip("xyz", read(self, self.record + 12 + self.blood_index * 16, "<3i"))
            )
            return super().boundary(cpu, address, size, data)
        else:
            return super().boundary(cpu, address, size, data)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class BloodOracle:
    def __init__(
        self,
        expected,
        active,
        record,
        projection,
        projections,
        limit,
        responses,
        symbols=MAIN_SYMBOLS,
    ):
        self.symbols = symbols
        self.expected, self.active, self.record = expected, active, record
        self.payload = record + 12
        self.projection, self.projections, self.limit = projection, projections, limit
        self.responses = iter(responses)
        self.events = []

    def field(self, offset, fmt="<h"):
        return struct.unpack(
            fmt, peek(self.expected, self.payload + offset, struct.calcsize(fmt))
        )[0]

    def half(self, offset, value):
        patch(self.expected, self.payload + offset, struct.pack("<h", short(value)))

    def word(self, offset, value):
        word(self.expected, self.payload + offset, value)

    def stop(self, kind, value):
        self.events.append((kind, value))
        raise BloodStop(kind, value)

    def divide(self, numerator, denominator, mode, axis):
        numerator = signed(numerator)
        if denominator == 0:
            self.stop("trap", blood_traps(self.symbols)[mode, axis, "zero"])
        if numerator == MISSING and denominator == -1:
            self.stop("trap", blood_traps(self.symbols)[mode, axis, "overflow"])
        return divide(numerator, denominator)

    def position(self, i):
        return tuple(self.field(i * 16 + axis * 4, "<i") for axis in range(3))

    def height(self, x, y, z):
        self.events.append(("height", signed(x), signed(y), signed(z), 2))
        result, node, changes = next(self.responses)
        word(self.expected, self.symbols["TerrainCurrentNode"], node)
        for target, value in changes.items():
            patch(self.expected, target, value)
        return result

    def node(self):
        return struct.unpack(
            "<I", peek(self.expected, self.symbols["TerrainCurrentNode"], 4)
        )[0]

    def node_half(self, pointer, offset):
        if not pointer:
            self.stop("null_node", offset)
        return struct.unpack("<h", peek(self.expected, pointer + offset, 2))[0]

    def callback(self, mode, i):
        self.events.append(("blood", mode, i))
        if mode in (
            self.symbols["DrawAirborneBlood"],
            self.symbols["DrawSubmergedBlood"],
        ):
            self.billboard(mode, i)
        else:
            self.surface(mode, i)

    def billboard(self, mode, i):
        sprite = bytearray(
            peek(
                self.expected,
                self.symbols["BloodDropSprite"]
                if mode == self.symbols["DrawAirborneBlood"]
                else self.symbols["SubmergedBloodSprite"],
                36,
            )
        )
        self.events.append(("clear_transform", 0, 88))
        parent = self.field(0x94, "<I")
        for axis in range(3):
            velocity = self.field(0x40 + i * 8 + axis * 2)
            delta = (
                velocity
                if mode == self.symbols["DrawAirborneBlood"]
                else 0
                if axis == 1
                else velocity >> 1
            )
            if mode == self.symbols["DrawAirborneBlood"] or axis != 1:
                self.word(
                    i * 16 + axis * 4, self.field(i * 16 + axis * 4, "<i") + delta
                )
        position = self.position(i)
        part = coordinate(struct.pack("<3i", *position), bytes(6), parent)
        self.events.append(("coordinate", bytes(part)))
        part[4:24] = IDENTITY_MATRIX[:20]
        self.events.append(("billboard", bytes(part)))
        depth, xy = self.projection
        if xy is not None:
            struct.pack_into("<2h", sprite, 4, *xy)
        if depth > 0:
            scale = short(
                self.divide(
                    self.field(0x64 + i * 4, "<i") * 9600,
                    signed(depth * 4),
                    mode,
                    "scale",
                )
            )
            struct.pack_into("<2h", sprite, 28, scale, scale)
            fade = (self.field(0xA8) - self.field(0x98 + i * 2)) * 2
            if mode == self.symbols["DrawAirborneBlood"]:
                self.events.append(("sprite", bytes(sprite), short(depth)))
            elif fade < 128:
                sprite[20:23] = bytes([fade & 255]) * 3
                self.events.append(("sprite", bytes(sprite), short(depth)))
                attribute = struct.unpack_from("<I", sprite)[0]
                struct.pack_into("<I", sprite, 0, (attribute & 0xCFFFFFFF) | 0x20000000)
                sprite[16:20] = peek(self.expected, self.symbols["BloodMaskX"], 4)
                self.events.append(("sprite", bytes(sprite), short(depth)))
        if mode == self.symbols["DrawSubmergedBlood"]:
            self.word(0x64 + i * 4, self.field(0x64 + i * 4, "<i") + 30)
            return
        self.half(0x42 + i * 8, self.field(0x42 + i * 8) + self.field(0xAA))
        self.land(i, position)

    def land(self, i, impact):
        height = self.height(*self.position(i))
        sound = False
        if height == MISSING:
            x, y, z = self.position(i)
            self.height(x - self.field(0x40 + i * 8), y, z - self.field(0x44 + i * 8))
            patch(self.expected, self.payload + 0x60 + i, bytes([1]))
            node = self.node()
            x = self.field(i * 16, "<i")
            outside = (
                self.node_half(node, 8) * 10 < x or x < self.node_half(node, 4) * 10
            )
            self.half(0x74 + i * 2, 0 if outside else 1)
            self.half(0x7C + i * 2, 1 if outside else 0)
            sound = True
        else:
            self.word(i * 16 + 12, height)
            x, y, z = self.position(i)
            if signed(y + self.field(0x42 + i * 8)) >= height:
                self.word(i * 16 + 4, height)
                material = self.node_half(self.node(), 12) & 0xF00
                contact = 3 if material in (0x200, 0x300) else 2
                patch(self.expected, self.payload + 0x60 + i, bytes([contact]))
                if contact == 3:
                    self.half(0x98 + i * 2, self.field(0xA8) - 63)
                else:
                    sound = True
            elif (
                self.node_half(self.node(), 12) & 0xF00 == 0x300
                and self.height(x, y - 500, z) != MISSING
            ):
                contact = 4 if self.node_half(self.node(), 12) & 0xF00 == 0x300 else 3
                patch(self.expected, self.payload + 0x60 + i, bytes([contact]))
                self.half(0x98 + i * 2, self.field(0xA8) - 63)
        if sound and i == 0:
            self.events.append(("sound", impact, 29))
        if self.field(0x60 + i, "<B") in (2, 3):
            node = self.node()
            self.half(0x74 + i * 2, self.node_half(node, 8) - self.node_half(node, 4))
            self.half(0x7C + i * 2, self.node_half(node, 10) - self.node_half(node, 6))
            slope = self.node_half(node, 12) & 0xC000
            if slope == 0x8000:
                self.half(0x84 + i * 2, self.node_half(node, 2))
                self.half(0x8C + i * 2, 0)
            elif slope == 0xC000:
                self.half(0x84 + i * 2, 0)
                self.half(0x8C + i * 2, self.node_half(node, 2))

    def surface(self, mode, i):
        if mode == self.symbols["DrawWallBlood"]:
            self.half(0xA0 + i * 2, self.field(0xA0 + i * 2) + 1)
        position = struct.pack("<3i", *self.position(i))
        self.events.extend(transform_events(position, bytes(6), self.field(0x94, "<I")))
        radius = self.field(0x64 + i * 4, "<i")
        if mode == self.symbols["DrawWallBlood"]:
            radius = short(radius)
            slide = self.field(0xA0 + i * 2)
            limit = signed(
                self.field(i * 16 + 12, "<i") - self.field(i * 16 + 4, "<i") + 100
            )
            top = short(min(short(slide * 4 - radius), limit))
            bottom = short(min(short(slide * 16 + radius), limit))
            x, z = (radius, 0) if self.field(0x74 + i * 2) else (0, radius)
            corners = (
                (short(-x), top, short(-z)),
                (x, top, z),
                (short(-x), bottom, short(-z)),
                (x, bottom, z),
            )
        else:
            width, depth, rx, rz = (
                self.field(offset + i * 2) for offset in (0x74, 0x7C, 0x84, 0x8C)
            )
            negative_x = self.divide(-rx * radius, width, mode, "x")
            positive_x = self.divide(rx * radius, width, mode, "x")
            negative_z = self.divide(-rz * radius, depth, mode, "z")
            positive_z = self.divide(rz * radius, depth, mode, "z")
            corners = tuple(
                (short(x), short(y), short(z))
                for x, y, z in (
                    (-radius, negative_x + negative_z, -radius),
                    (radius, positive_x + negative_z, -radius),
                    (-radius, negative_x + positive_z, radius),
                    (radius, positive_x + positive_z, radius),
                )
            )
            if mode == self.symbols["DrawWaterBlood"]:
                self.word(0x64 + i * 4, radius + 10)
        quad = bytearray(
            peek(
                self.expected,
                self.symbols["WallBloodQuad"]
                if mode == self.symbols["DrawWallBlood"]
                else self.symbols["SurfaceBloodQuad"],
                40,
            )
        )
        xy, raw_depth, outer_xy, outer_depth = self.projections[0]
        self.events.append(("project_one", corners[3]))
        struct.pack_into("<2h", quad, 32, *xy)
        depth = signed(raw_depth) >> 2
        if depth == 0 or depth > self.limit or abs(xy[0]) > 192 or abs(xy[1]) > 152:
            return
        self.events.append(("corners", corners[:3]))
        for index, point in enumerate(outer_xy):
            struct.pack_into("<2h", quad, 8 + index * 8, *point)
        depth = signed(depth + (signed(outer_depth) >> 2)) >> 1
        fade = (self.field(0xA8) - self.field(0x98 + i * 2)) * 2
        if fade >= 128:
            if mode != self.symbols["DrawWaterBlood"]:
                self.events.append(("quad", bytes(quad), depth, 0))
        else:
            quad[4:7] = bytes([fade & 255]) * 3
            self.events.append(("quad", bytes(quad), depth, 1))
            page = struct.unpack_from("<H", quad, 22)[0]
            struct.pack_into("<H", quad, 22, (page & 0xFF9F) | 0x40)
            quad[14:16] = peek(self.expected, self.symbols["BloodMaskClut"], 2)
            self.events.append(("quad", bytes(quad), depth, 1))

    def dispatch(self):
        alive = 0
        for i in range(4):
            age = self.field(0x98 + i * 2)
            self.half(0x98 + i * 2, age + 1)
            if age < self.field(0xA8):
                alive += 1
                if self.field(0x98 + i * 2) >= 0:
                    contact = self.field(0x60 + i, "<B")
                    self.callback(
                        blood_callbacks(self.symbols)[contact]
                        if contact < 5
                        else self.symbols["DrawAirborneBlood"],
                        i,
                    )
        if not alive:
            expect_unlink(
                self.expected,
                self.active,
                self.record,
                len(self.active) - 1,
                self.symbols,
            )
            self.events.append(("remove", self.record))


VISIBLE = [((0, 0), 400, ((17, -23), (-31, 47), (61, -73)), 407)]


def setup(machines, data, count=3, selected=1, private=False, symbols=MAIN_SYMBOLS):
    expected = reset(machines, ARENA, symbols=symbols)
    active = seed_list(
        machines, expected, ARENA, [i % 5 for i in range(count)], symbols=symbols
    )
    word(
        expected,
        symbols["EffectFreeCursor"],
        symbols["EffectFreeSlots"] + count * 4,
        machines,
    )
    record = active[selected] if count else None
    if data is not None:
        patch(expected, record + 12, data, machines)
        word(expected, record + 4, 9, machines)
    install_limit(machines, expected, 100, symbols=symbols)
    install_quad(machines, expected, private, symbols=symbols)
    for address, length, image in (
        (symbols["BloodDropSprite"], 36, 1),
        (symbols["SubmergedBloodSprite"], 36, 2),
        (symbols["WallBloodQuad"], 40, 3),
        (symbols["SurfaceBloodQuad"], 40, 2),
    ):
        template = bytearray((i * 31 + image * 17) & 255 for i in range(length))
        if private:
            template = bytearray(length)
            struct.pack_into("<I", template, 0, image)
            color = 20 if length == 36 else 4
            template[color : color + 3] = bytes([128]) * 3
        expected[address - 8] = bytearray(b"\x69" * 8 + template + b"\x96" * 8)
        for machine in machines:
            put(machine, address - 8, bytes(expected[address - 8]))
    patch(expected, symbols["BloodMaskX"], struct.pack("<2h", 512, 493), machines)
    expected[symbols["TerrainCurrentNode"] - 8] = bytearray(
        b"\x69" * 8 + struct.pack("<I", NODE) + b"\x96" * 8
    )
    expected[NODE - 8] = bytearray(b"\x69" * 8 + bytes(32) + b"\x96" * 8)
    for machine in machines:
        for base in (symbols["TerrainCurrentNode"] - 8, NODE - 8):
            put(machine, base, bytes(expected[base]))
    return expected, active, record


def owned_state(
    age=0, lifetime=180, contact=0, radius=371, plane=(317, 521, -701, 997)
):
    data = bytearray((i * 71 + 37) & 255 for i in range(236))
    struct.pack_into("<I", data, 0x94, 0)
    struct.pack_into("<2h", data, 0xA8, lifetime, 17)
    for i in range(4):
        struct.pack_into("<4i", data, i * 16, 1234 + i, -5678 - i, 9012 + i, -4000)
        struct.pack_into(
            "<4h", data, 0x40 + i * 8, -32768 + i, 32767 - i, -3 - i, 12345
        )
        data[0x60 + i] = contact
        struct.pack_into("<i", data, 0x64 + i * 4, radius)
        for offset, value in zip((0x74, 0x7C, 0x84, 0x8C), plane, strict=True):
            struct.pack_into("<h", data, offset + i * 2, value)
        struct.pack_into("<h", data, 0x98 + i * 2, age)
        struct.pack_into("<h", data, 0xA0 + i * 2, 32765 + i if i < 3 else -32768)
    return bytes(data)


def response(height, material=0, second_material=None, current=NODE):
    changes = {
        NODE: struct.pack("<6h2H", 17, -321, -5000, -7000, 5000, 7000, material, 65535)
    }
    if second_material is not None:
        changes[NODE + 16] = struct.pack(
            "<6h2H", -29, 456, -32768, 32767, 32767, -32768, second_material, 65535
        )
    return height, current, changes


def update(
    machines,
    expected,
    active,
    record,
    entry=None,
    index=0,
    responses=(),
    projection=(400, (11, -13)),
    projections=VISIBLE,
    limit=100,
    symbols=MAIN_SYMBOLS,
):
    entry = symbols["DrawBloodEffect"] if entry is None else entry
    oracle = BloodOracle(
        expected,
        active,
        record,
        projection,
        projections,
        limit,
        responses,
        symbols=symbols,
    )
    stop = None
    try:
        if entry == symbols["DrawBloodEffect"]:
            oracle.dispatch()
        else:
            oracle.callback(entry, index)
    except BloodStop as error:
        stop = error.args
    args = (record,) if entry == symbols["DrawBloodEffect"] else (record + 12, index)
    for machine in machines:
        machine.record = record
        machine.responses = responses
        machine.response_index = 0
        machine.projection = projection
        machine.projections = projections
        machine.events.clear()
        machine.draws.clear()
        machine.sounds.clear()
        try:
            machine.checked_call(entry, *args)
        except BloodStop as error:
            if error.args != stop:
                raise ValueError(
                    f"blood stopping point differs: {error.args} != {stop}"
                ) from error
        else:
            if stop is not None:
                raise ValueError("blood routine did not reach its expected trap")
        if machine.events != oracle.events:
            mismatch = next(
                (
                    i
                    for i, pair in enumerate(zip(machine.events, oracle.events))
                    if pair[0] != pair[1]
                ),
                min(len(machine.events), len(oracle.events)),
            )
            raise ValueError(
                f"blood events differ at {mismatch}: {machine.events[mismatch : mismatch + 2]} != {oracle.events[mismatch : mismatch + 2]}; entry {entry:#x}, index {index}"
            )
    verify(machines, expected)
    return stop


def check_owned(machines, symbols=MAIN_SYMBOLS):
    count = traps = 0
    for initial in (0, 61, 62):
        expected, active, _ = setup(
            machines, None, initial, selected=0, symbols=symbols
        )
        events = []
        record = construct(expected, active, 8, 9, events, symbols=symbols)
        run(
            machines,
            expected,
            symbols["CreateBloodEffect"],
            result=record + 12,
            events=events,
        )
        count += 1
    for mode, index, age, radius in itertools.product(
        (
            symbols["DrawWallBlood"],
            symbols["DrawGroundBlood"],
            symbols["DrawWaterBlood"],
            symbols["DrawSubmergedBlood"],
        ),
        range(4),
        (-32768, -1, 0, 116, 117, 179, 180, 32767),
        (-2147483648, -32768, 0, 371, 32767, 2147483647),
    ):
        data = owned_state(age=age, radius=radius)
        expected, active, record = setup(machines, data, symbols=symbols)
        update(machines, expected, active, record, mode, index, symbols=symbols)
        count += 1
    for mode, xy, z in itertools.product(
        (
            symbols["DrawWallBlood"],
            symbols["DrawGroundBlood"],
            symbols["DrawWaterBlood"],
            symbols["DrawSubmergedBlood"],
        ),
        ((192, 152), (-192, -152), (193, 0), (-193, 0), (0, 153), (0, -153)),
        (0, 1, 3, 4, -1, -4, 400, 403, 404, 2147483647),
    ):
        expected, active, record = setup(
            machines, owned_state(age=179), symbols=symbols
        )
        update(
            machines,
            expected,
            active,
            record,
            mode,
            count % 4,
            projection=(z, xy),
            projections=[(xy, z, VISIBLE[0][2], -1)],
            symbols=symbols,
        )
        count += 1
    for index, material, height in itertools.product(
        range(4),
        (0, 0x200, 0x300, 0x400, 0x8000, 0x8200, 0xC000, 0xC300),
        (MISSING, -2147483647, -6000, 0, 2147483647),
    ):
        expected, active, record = setup(machines, owned_state(), symbols=symbols)
        replies = [
            response(height, material),
            response(-1907, material, second_material=0xC200),
        ]
        update(
            machines,
            expected,
            active,
            record,
            symbols["DrawAirborneBlood"],
            index,
            replies,
            symbols=symbols,
        )
        count += 1
    # Dry/wet second probes, changed nodes and the unguarded missing-node path.
    for first, second, node in itertools.product(
        (MISSING, 100000), (MISSING, 0), (0, NODE, NODE + 16)
    ):
        expected, active, record = setup(machines, owned_state(), symbols=symbols)
        replies = [response(first, 0x300, second_material=0x8200), (second, node, {})]
        stop = update(
            machines,
            expected,
            active,
            record,
            symbols["DrawAirborneBlood"],
            0,
            replies,
            symbols=symbols,
        )
        traps += stop is not None
        count += stop is None
    for contact, age, lifetime in itertools.product(
        (0, 1, 2, 3, 4, 5, 255),
        (-32768, -2, -1, 0, 179, 180, 32767),
        (-32768, -1, 0, 180, 32767),
    ):
        expected, active, record = setup(
            machines,
            owned_state(age, lifetime, contact),
            selected=count % 3,
            symbols=symbols,
        )
        update(
            machines,
            expected,
            active,
            record,
            responses=[response(100000)] * 8,
            symbols=symbols,
        )
        count += 1
    for mode in (symbols["DrawGroundBlood"], symbols["DrawWaterBlood"]):
        for plane, radius, wanted in (
            ((0, 1, 0, 0), 317, ("x", "zero")),
            ((1, 0, 0, 0), 317, ("z", "zero")),
            ((-1, 1, 1, 0), MISSING, ("x", "overflow")),
            ((1, -1, 0, 1), MISSING, ("z", "overflow")),
        ):
            expected, active, record = setup(
                machines, owned_state(radius=radius, plane=plane), symbols=symbols
            )
            if update(machines, expected, active, record, mode, symbols=symbols) != (
                "trap",
                blood_traps(symbols)[mode, *wanted],
            ):
                raise ValueError("wrong blood plane division trap")
            traps += 1
    for mode in (symbols["DrawAirborneBlood"], symbols["DrawSubmergedBlood"]):
        expected, active, record = setup(machines, owned_state(), symbols=symbols)
        if update(
            machines,
            expected,
            active,
            record,
            mode,
            projection=(0x40000000, (0, 0)),
            symbols=symbols,
        ) != ("trap", blood_traps(symbols)[mode, "scale", "zero"]):
            raise ValueError("wrong blood scale division trap")
        traps += 1
    return count, traps


CONTACTS = ("Air", "Wall", "Ground", "Water", "Submerged")


def encode(row):
    data = bytearray(236)
    struct.pack_into("<I", data, 0x94, 0 if row["parent"] is None else PARENT)
    struct.pack_into("<2h", data, 0xA8, row["lifetime"], row["gravity"])
    for i, drop in enumerate(row["drops"]):
        struct.pack_into(
            "<4i",
            data,
            i * 16,
            *(drop["position"][axis] for axis in "xyz"),
            drop["floor"],
        )
        struct.pack_into(
            "<3h", data, 0x40 + i * 8, *(drop["velocity"][axis] for axis in "xyz")
        )
        data[0x60 + i] = CONTACTS.index(drop["contact"])
        struct.pack_into("<i", data, 0x64 + i * 4, drop["radius"])
        for offset, value in zip(
            (0x74, 0x7C, 0x84, 0x8C),
            (*drop["plane"]["extent"], *drop["plane"]["slope"]),
            strict=True,
        ):
            struct.pack_into("<h", data, offset + i * 2, value)
        struct.pack_into("<h", data, 0x98 + i * 2, drop["age"])
        struct.pack_into("<h", data, 0xA0 + i * 2, drop["slide"])
    return bytes(data)


def decode(machine, record, parent):
    payload = record + 12
    if read(machine, payload + 0x94, "<I")[0] != (0 if parent is None else PARENT):
        raise ValueError("blood parent changed")
    drops = []
    for i in range(4):
        plane = [
            read(machine, payload + offset + i * 2, "<h")[0]
            for offset in (0x74, 0x7C, 0x84, 0x8C)
        ]
        drops.append(
            dict(
                position=dict(zip("xyz", read(machine, payload + i * 16, "<3i"))),
                floor=read(machine, payload + i * 16 + 12, "<i")[0],
                velocity=dict(zip("xyz", read(machine, payload + 0x40 + i * 8, "<3h"))),
                contact=CONTACTS[read(machine, payload + 0x60 + i, "<B")[0]],
                radius=read(machine, payload + 0x64 + i * 4, "<i")[0],
                plane=dict(extent=plane[:2], slope=plane[2:]),
                age=read(machine, payload + 0x98 + i * 2, "<h")[0],
                slide=read(machine, payload + 0xA0 + i * 2, "<h")[0],
            )
        )
    lifetime, gravity = read(machine, payload + 0xA8, "<2h")
    return dict(parent=parent, drops=drops, lifetime=lifetime, gravity=gravity)


def replay(machines, directory, volume):
    drawing_records = state_records = ticks = draws = sounds = 0
    visible = [((0, 0), 400, ((0, 0),) * 3, 400)]
    hidden = [((0, 0), 0, ((0, 0),) * 3, 0)]
    for line in (
        (directory / "jp-surface-drawing-oracle.jsonl").read_text().splitlines()
    ):
        row = json.loads(line)
        if "Blood" not in row["before"]:
            continue
        expected, active, record = setup(
            machines, encode(row["before"]["Blood"]), private=True
        )
        update(machines, expected, active, record, projections=visible)
        if any(machine.draws != row["draws"] for machine in machines):
            raise ValueError(
                f"saved JP blood drawing differs at record {drawing_records}"
            )
        drawing_records += 1
        draws += len(row["draws"])
    print(
        f"Existing JP blood drawing oracle: {drawing_records} records / {draws} quads pass",
        flush=True,
    )

    files = volume_files(File(volume))

    def selected(entries):
        return [entry["Blood"] for entry in entries if "Blood" in entry]

    for line_number, line in enumerate(
        (directory / "jp-surface-oracle.jsonl").read_text().splitlines(), 1
    ):
        row = json.loads(line)
        before = selected(row["before"])
        if not before:
            continue
        expected, active, _ = setup(machines, None, len(before), 0, private=True)
        originals = dict(zip(active, before, strict=True))
        for record, blood in originals.items():
            patch(expected, record + 12, encode(blood), machines)
            word(expected, record + 4, 9, machines)
        load_map(machines, files, row["map"])
        size = files[
            (
                name_hash(r"o:\cdimage\game\stage\map" + str(row["map"])),
                name_hash("map.mcd"),
            )
        ].size
        expected[MAP] = bytearray(get(machines[0], MAP, size))
        del expected[CURRENT_NODE - 8]
        expected[TERRAIN - 8] = bytearray(
            b"\x69" * 8 + struct.pack("<7I", MAP, 0, 0, 0, 0, 0, 0) + b"\x96" * 8
        )
        for machine in machines:
            put(machine, TERRAIN - 8, bytes(expected[TERRAIN - 8]))
            machine.responses = None
            machine.projection = (0, None)
            machine.projections = hidden
            machine.sounds.clear()
        for tick in range(row["ticks"]):
            if not active:
                break
            for record in active[:]:
                payload = record + 12
                ages = struct.unpack("<4h", peek(expected, payload + 0x98, 8))
                lifetime = struct.unpack("<h", peek(expected, payload + 0xA8, 2))[0]
                if all(age >= lifetime for age in ages):
                    expect_unlink(expected, active, record, len(active) - 1)
                for machine in machines:
                    machine.record = record
                    machine.events.clear()
                    machine.draws.clear()
                    try:
                        machine.checked_call(DRAW, record)
                    except BloodStop as error:
                        raise ValueError(
                            f"saved JP blood stopped at line {line_number}, tick {tick}: {error.args}"
                        ) from error
                if machines[0].events != machines[1].events:
                    raise ValueError("retail/rebuilt blood replay call traces differ")
                # Real terrain executes here. Compare the two instruction runs;
                # saved states/sounds below are the independent replay evidence.
                # Only documented mutable payload fields and terrain cursors may
                # change; list/free-stack state and all guards remain predicted.
                for offset, length in (
                    (0, 64),
                    (0x60, 52),
                    (0x98, 16),
                    *((0x42 + i * 8, 2) for i in range(4)),
                ):
                    patch(
                        expected,
                        payload + offset,
                        get(machines[0], payload + offset, length),
                    )
                patch(expected, TERRAIN, get(machines[0], TERRAIN, 28))
                verify(machines, expected)
                ticks += 1
        for machine in machines:
            after = [
                decode(machine, record, originals[record]["parent"])
                for record in active
            ]
            if after != selected(row["after"]) or machine.sounds != row["sounds"]:
                raise ValueError(
                    f"saved JP blood state/sounds differ at line {line_number}: {after} != {selected(row['after'])}; sounds {machine.sounds} != {row['sounds']}"
                )
            head = read(machine, LIST + 8, "<I")[0]
            if head != (active[0] if active else 0):
                raise ValueError("blood replay list head differs")
        state_records += 1
        sounds += len(row["sounds"])
    print(
        f"Existing JP blood state oracle: {state_records} records / {ticks} updates / {sounds} sounds pass",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before blood checks")
    machines = [BloodMachine(original), BloodMachine(rebuilt)]
    count, traps = check_owned(machines)
    print(
        f"Blood effects: {count} returning owned cases and {traps} stopping-point cases pass",
        flush=True,
    )
    if args.private:
        if args.volume is None:
            parser.error("--private needs the user's extracted --volume")
        replay(machines, args.private, args.volume)


if __name__ == "__main__":
    main()
