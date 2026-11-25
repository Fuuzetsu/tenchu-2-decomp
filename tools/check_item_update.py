#!/usr/bin/env python3
"""Check item dispatch, held models, aim feedback and exploration-grid updates.

SDK normalization, component squaring, rotations, movement and overlay setup
execute. Mission spawning, item handlers, world points, aim queries and drawing
are explicit boundaries. This is bounded CPU evidence, not ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, word
from check_geometry import ROOT, SQRT, short, signed
from check_graphics import get, put
from check_item_motion import MODE, MODEL_DRAW, UPDATE
from check_item_pool import IDENTITY, LIST, MOVE, STRIDE, WORLD
from check_map_objects import number
from check_models import IDENTITY_MATRIX
from check_sprite_spawns import half
from check_terrain_height import NORMAL, HeightMachine
from check_water_effects import peek
from check_trial_surfaces import extend_region

DISPATCH, CODE, UNLOCK = 0x800529F4, 0x801A0000, 0x80051DAC
TRACE, GRAPPLE, SQUARE, OVERLAY, SPRITE_DRAW = (
    0x80052628,
    0x8005BED0,
    0x80070CD0,
    0x8004311C,
    0x80017944,
)
HELD, BITS_POINTER, PLAYER, MAP_ID = 0x8008E980, 0x8008E988, 0x8008E9C4, 0x8008E9C2
TICKS, PENDING, CAMERA, VIEW = 0x8008EBB0, 0x8008EBB4, 0x8008EBC8, 0x80094608
LAYERS, SCALES, HANDLERS = 0x80083E9C, 0x80083D74, 0x80083EFC
AIM, AIM_POSITION, SPRITE = 0x800C6440, 0x800C6968, 0x800C53E8
ACTOR, OTHER, POSITION, ROTATION = 0x80140008, 0x80141008, 0x80142008, 0x80143008
SLOTS, HELD_MODEL, ALT_MODEL, PLAYER_MODEL = (
    0x80150008,
    0x80160008,
    0x80161008,
    0x80162008,
)
LAYER_DATA, BITS, ALT_BITS = 0x80170008, 0x80171008, 0x80171108
RAY_HIT, GRAPPLE_HIT, ORIGIN = 0x80172008, 0x80172108, 0x80173008
CALLBACK, SCRATCH = 0x80180000, 0x801E0000
PAD = 0x5A5A5A5A
GP = ("ItemResetPending", "HeldItemModel", "ItemAimTicks", "MapExplorationBits")
SHOW, HIDE, HELD_CODE, MODELS = 0x8005353C, 0x80053560, 0x801B0000, 0x800C6978


MAIN_SYMBOLS = {
    "UpdateItems": DISPATCH,
    "PlaceMissionItemUnlocks": UNLOCK,
    "TraceItemAim": TRACE,
    "TraceGrappleAim": GRAPPLE,
    "Square0": SQUARE,
    "DrawScreenOverlay": OVERLAY,
    "DrawSprite": SPRITE_DRAW,
    "HeldItemModel": HELD,
    "MapExplorationBits": BITS_POINTER,
    "PlayerActor": PLAYER,
    "CurrentMap": MAP_ID,
    "ItemAimTicks": TICKS,
    "ItemResetPending": PENDING,
    "CameraMode": CAMERA,
    "CameraReferenceView": VIEW,
    "MapExplorationLayers": LAYERS,
    "MapExplorationScales": SCALES,
    "ItemHandlers": HANDLERS,
    "ItemAim": AIM,
    "ItemAimPosition": AIM_POSITION,
    "ScreenOverlaySprite": SPRITE,
    "ShowHeldActorItem": SHOW,
    "HideHeldActorItem": HIDE,
    "ItemModels": MODELS,
    "IdentityMatrix": IDENTITY,
    "ItemList": LIST,
    "GetMoveVector": MOVE,
    "GetModelWorldPoint": WORLD,
    "UpdateModelPartZYX": UPDATE,
    "DrawModelInstance": MODEL_DRAW,
    "ModelDrawMode": MODE,
    "SquareRoot0": SQRT,
    "VectorNormalSS": NORMAL,
}


class UpdateMachine(ThinkingMachine):
    normal = HeightMachine.normal

    def __init__(
        self,
        image,
        code=None,
        held_code=None,
        *,
        symbols=MAIN_SYMBOLS,
        gp=0x8008E464,
        sources=(),
        campaign=True,
    ):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols, self.campaign = symbols, campaign
        self.events, self.mutations = [], {}
        self.trace_hit, self.grapple_hit = RAY_HIT, GRAPPLE_HIT
        self.redirects = {}
        if code is not None:
            put(self, CODE, code)
            self.redirects[symbols["UpdateItems"]] = CODE
        if held_code is not None:
            put(self, HELD_CODE, held_code)
            self.redirects.update(
                {
                    symbols["ShowHeldActorItem"]: HELD_CODE,
                    symbols["HideHeldActorItem"]: HELD_CODE + 36,
                }
            )
        for address, contents, entries in sources:
            self.load_source(address, contents, entries)
            self.redirects.update(
                (entry, address + offset) for entry, offset in entries
            )
        for entry in self.redirects:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        normal = symbols["VectorNormalSS"]
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=normal, end=normal + 0xF0
        )
        square = symbols["Square0"]
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.square, begin=square, end=square + 32
        )
        self.canonical = {}
        names = [
            "UpdateModelPartZYX",
            "DrawModelInstance",
            "TraceItemAim",
            "TraceGrappleAim",
            "GetModelWorldPoint",
            "DrawScreenOverlay",
            "DrawSprite",
        ]
        if campaign:
            names += ["PlaceMissionItemUnlocks", "GetMoveVector"]
        for name in names:
            entry = self.redirects.get(symbols[name], symbols[name])
            self.canonical[entry] = MAIN_SYMBOLS[name]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        for entry in (CALLBACK + i * 4 for i in range(33)):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def emit(self, event):
        self.events.append(event)
        key = (event[0], event[1]) if event[0] == "handler" else event[0]
        for target, contents in self.mutations.get(key, ()):
            put(self, target, contents)

    def square(self, cpu, address, size, data):
        if address == self.symbols["Square0"]:
            source = cpu.reg_read(mips.UC_MIPS_REG_A0)
            self.emit(
                (
                    "square",
                    read(self, source, "<3i"),
                    read(self, self.symbols["ItemAimPosition"], "<4i"),
                )
            )
        instruction = read(self, address, "<I")[0]
        op, base, register = (
            instruction >> 26,
            (instruction >> 21) & 31,
            (instruction >> 16) & 31,
        )
        if op in (0x32, 0x3A):
            target = cpu.reg_read(mips.UC_MIPS_REG_0 + base) + short(instruction)
            if op == 0x32:
                self.gte[register] = short(read(self, target, "<i")[0])
            else:
                put(self, target, struct.pack("<I", self.gte[register] & 0xFFFFFFFF))
        elif instruction == 0x4AA00428:
            for index in range(3):
                self.gte[25 + index] = self.gte[9 + index] ** 2
        else:
            return
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def boundary(self, cpu, address, size, data):
        address = self.canonical.get(address, address)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address == UNLOCK:
            event = ("unlock",)
        elif address == UPDATE:
            event = (
                "update",
                args[0],
                get(self, args[0], 88),
                read(self, self.symbols["ModelDrawMode"], "<h")[0],
            )
        elif address == MODEL_DRAW:
            event = (
                "model",
                args[0],
                get(self, args[0], 180),
                read(self, self.symbols["ModelDrawMode"], "<h")[0],
            )
        elif CALLBACK <= address <= CALLBACK + 128:
            event = (
                "handler",
                (address - CALLBACK) // 4,
                args[0],
                get(self, args[0], STRIDE),
            )
        elif address == TRACE:
            event = (
                "trace",
                read(self, args[0], "<4i"),
                read(self, args[1], "<4h"),
                short(args[2]),
            )
        elif address == GRAPPLE:
            event = (
                "grapple",
                read(self, args[0], "<4i"),
                read(self, args[1], "<4i"),
                read(self, args[2], "<4h"),
                short(args[3]),
            )
        elif address == WORLD:
            event = ("world", *args[:2])
        elif address == OVERLAY:
            event = ("overlay", short(args[0]), args[1])
        elif address == SPRITE_DRAW:
            event = ("sprite", args[0], args[1], get(self, args[0], 36))
        else:
            event = ("move", *map(short, args[1:]))
        self.emit(event)
        if address in (UPDATE, OVERLAY, MOVE):
            return
        result = (
            self.trace_hit
            if address == TRACE
            else self.grapple_hit
            if address == GRAPPLE
            else ORIGIN
            if address == WORLD
            else 0
        )
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def division10(value):
    return -(abs(value) // 10) if value < 0 else value // 10


class ExpectedUpdate:
    def __init__(
        self,
        state,
        math,
        changes,
        trace_hit,
        grapple_hit,
        symbols=MAIN_SYMBOLS,
        campaign=True,
        layer_limit=4,
    ):
        self.symbols, self.campaign = symbols, campaign
        self.layer_limit = layer_limit
        self.state, self.math, self.changes = state, math, changes
        self.trace_hit, self.grapple_hit = trace_hit, grapple_hit
        self.events, self.roots = [], []

    def read(self, address, fmt="<i"):
        return number(self.state, address, fmt)

    def vector(self, address):
        return struct.unpack("<4i", peek(self.state, address, 16))

    def xyz(self, address, values):
        patch(self.state, address, struct.pack("<3i", *map(signed, values)))

    def emit(self, *event):
        self.events.append(event)
        key = (event[0], event[1]) if event[0] == "handler" else event[0]
        for address, contents in self.changes.get(key, ()):
            patch(self.state, address, contents)

    def root(self, value):
        self.roots.append(value & 0xFFFFFFFF)
        return self.math.call(self.symbols["SquareRoot0"], value)

    def squares(self):
        self.emit(
            "square",
            self.vector(self.symbols["ItemAim"])[:3],
            self.vector(self.symbols["ItemAimPosition"]),
        )
        return [short(v) ** 2 for v in self.vector(self.symbols["ItemAim"])[:3]]

    def start(self):
        if self.campaign and self.read(self.symbols["ItemResetPending"], "<h"):
            self.emit("unlock")
            half(self.state, self.symbols["ItemResetPending"], 0)
        held = self.read(self.symbols["HeldItemModel"], "<I")
        if held:
            patch(
                self.state,
                held + 8,
                peek(self.state, self.symbols["IdentityMatrix"], 32),
            )
            word(self.state, held + 4, 0)
            player = self.read(self.symbols["PlayerActor"], "<I")
            word(self.state, held + 76, self.read(player + 96, "<I") + 0x424)
            part = held + 92
            self.emit(
                "update",
                part,
                bytes(peek(self.state, part, 88)),
                self.read(self.symbols["ModelDrawMode"], "<h"),
            )
            put(self.math, SCRATCH, bytes(peek(self.state, part, 88)))
            self.math.call(self.symbols["UpdateModelPartZYX"], SCRATCH)
            patch(self.state, part, get(self.math, SCRATCH, 88))
            half(self.state, self.symbols["ModelDrawMode"], 1)
            held = self.read(self.symbols["HeldItemModel"], "<I")
            self.emit("model", held, bytes(peek(self.state, held, 180)), 1)
        slot = self.read(self.symbols["ItemList"] + 4, "<I")
        iterations = 0
        while slot:
            handler = self.read(slot + 2, "<h")
            callback = self.read(self.symbols["ItemHandlers"] + handler * 4, "<I")
            self.emit(
                "handler",
                (callback - CALLBACK) // 4,
                slot,
                bytes(peek(self.state, slot, STRIDE)),
            )
            slot = self.read(slot + 4, "<I")
            iterations += 1
            if iterations > 32:
                raise ValueError("fixture made an unbounded item list")

    def aiming(self):
        camera = self.read(self.symbols["CameraMode"])
        if camera != 20:
            if camera == 6:
                word(self.state, self.symbols["ItemAim"] + 12, -1)
                self.xyz(
                    self.symbols["ItemAim"],
                    (
                        self.read(self.symbols["CameraReferenceView"] + 12 + i * 4)
                        - self.read(self.symbols["CameraReferenceView"] + i * 4)
                        for i in range(3)
                    ),
                )
            else:
                word(self.state, self.symbols["ItemAimTicks"], 0)
            return
        word(
            self.state,
            self.symbols["ItemAimTicks"],
            self.read(self.symbols["ItemAimTicks"]) + 1,
        )
        direction = tuple(
            short(
                self.read(self.symbols["CameraReferenceView"] + 12 + i * 4)
                - self.read(self.symbols["CameraReferenceView"] + i * 4)
            )
            for i in range(3)
        )
        put(self.math, SCRATCH, struct.pack("<4h", *direction, 0x5A5A))
        self.math.call(self.symbols["VectorNormalSS"], SCRATCH, SCRATCH)
        direction = read(self.math, SCRATCH, "<4h")
        position = tuple(
            self.read(self.symbols["CameraReferenceView"] + i * 4) for i in range(3)
        ) + (PAD,)
        self.emit("trace", position, direction, -1)
        player = self.read(self.symbols["PlayerActor"], "<I")
        self.emit("world", self.read(player + 96, "<I") + 92, 0)
        attachment = self.vector(ORIGIN)
        hit = (
            self.vector(self.trace_hit)
            if self.trace_hit
            else tuple(
                signed(
                    self.read(self.symbols["CameraReferenceView"] + i * 4)
                    + direction[i] * 4
                )
                for i in range(3)
            )
            + (PAD,)
        )
        difference = [signed(hit[i] - self.vector(ORIGIN)[i]) for i in range(3)]
        dot = signed(sum(signed(difference[i] * direction[i]) for i in range(3)))
        if dot > 0:
            patch(self.state, self.symbols["ItemAimPosition"], struct.pack("<4i", *hit))
            self.xyz(
                self.symbols["ItemAimPosition"],
                (hit[i] + (direction[i] >> 3) for i in range(3)),
            )
            self.xyz(self.symbols["ItemAim"], difference)
            squares = self.squares()
            horizontal = signed(squares[0] + squares[2])
            word(self.state, self.symbols["ItemAim"] + 12, self.root(horizontal))
            distance = self.root(signed(horizontal + squares[1]))
            word(self.state, self.symbols["ItemAimPosition"] + 12, distance)
            scale = (
                2048
                if distance > 12288
                else 4096 - ((distance - 4096) >> 2)
                if distance > 4096
                else 4096
            )
        else:
            self.xyz(self.symbols["ItemAim"], direction[:3])
            squares = self.squares()
            word(
                self.state,
                self.symbols["ItemAimPosition"] + 12,
                self.root(signed(sum(squares))),
            )
            self.xyz(
                self.symbols["ItemAimPosition"],
                (self.vector(ORIGIN)[i] + direction[i] * 4 for i in range(3)),
            )
            scale = 2048
            word(self.state, self.symbols["ItemAim"] + 12, -1)
        selected = self.read(self.read(self.symbols["PlayerActor"], "<I") + 26, "<B")
        color = 0xFFFFFF
        if not selected:
            self.emit("grapple", position, attachment, direction, -1)
            hit = self.vector(self.grapple_hit) if self.grapple_hit else None
            if hit:
                delta = [signed(hit[i] - self.vector(ORIGIN)[i]) for i in range(3)]
                if signed(sum(signed(delta[i] * direction[i]) for i in range(3))) <= 0:
                    hit = None
            if hit:
                patch(
                    self.state,
                    self.symbols["ItemAimPosition"],
                    struct.pack("<4i", *hit),
                )
                self.xyz(
                    self.symbols["ItemAim"],
                    (hit[i] - self.vector(ORIGIN)[i] for i in range(3)),
                )
                squares = self.squares()
                horizontal = signed(squares[0] + squares[2])
                word(self.state, self.symbols["ItemAim"] + 12, self.root(horizontal))
                word(
                    self.state,
                    self.symbols["ItemAimPosition"] + 12,
                    self.root(signed(horizontal + squares[1])),
                )
            else:
                color = 0x404040
                word(self.state, self.symbols["ItemAim"] + 12, -1)
        if color == 0xFFFFFF:
            word(
                self.state,
                self.symbols["ScreenOverlaySprite"] + 32,
                self.read(self.symbols["ScreenOverlaySprite"] + 32) + 0x4000,
            )
        self.emit("overlay", short(scale), color)
        word(self.state, self.symbols["ScreenOverlaySprite"] + 20, color)
        half(self.state, self.symbols["ScreenOverlaySprite"] + 28, scale)
        half(self.state, self.symbols["ScreenOverlaySprite"] + 30, scale)
        self.emit(
            "sprite",
            self.symbols["ScreenOverlaySprite"],
            1,
            bytes(peek(self.state, self.symbols["ScreenOverlaySprite"], 36)),
        )

    def exploration(self):
        if not self.campaign:
            return
        player = self.read(self.symbols["PlayerActor"], "<I")
        position = self.vector(self.read(player + 44, "<I"))
        map_id = self.read(self.symbols["CurrentMap"], "<h")
        layers = self.read(self.symbols["MapExplorationLayers"] + map_id * 4, "<I")
        layer = 0
        while division10(position[1]) <= self.read(layers + layer * 8 + 2, "<h"):
            layer += 1
            if layer >= self.layer_limit:
                raise ValueError("fixture omitted an exploration height sentinel")
        packed = self.read(layers + layer * 8 + 6, "<H")
        base_x, base_z = packed & 255, packed >> 8

        def grid(x, z):
            current = self.read(self.symbols["CurrentMap"], "<h")
            data = (
                self.read(self.symbols["MapExplorationLayers"] + current * 4, "<I")
                + layer * 8
            )
            scale = self.read(self.symbols["MapExplorationScales"] + current * 2, "<h")
            dx = signed(signed(division10(x) - self.read(data, "<h")) * scale) >> 16
            dz = signed(signed(division10(z) - self.read(data + 4, "<h")) * scale) >> 16
            return max(0, min(19, signed(base_x + dx) >> 3)), max(
                0, min(14, signed(base_z - dz) >> 3)
            )

        def mark(x, z):
            target = (
                self.read(self.symbols["MapExplorationBits"], "<I") + z * 3 + x // 8
            )
            patch(self.state, target, bytes([self.read(target, "<B") | 1 << (x & 7)]))

        x, z = grid(position[0], position[2])
        mark(x, z)
        yaw = self.read(self.read(player + 48, "<I") + 2, "<h")
        self.emit("move", 4, 0, yaw)
        put(self.math, SCRATCH, struct.pack("<4i", 0, 0, 0, PAD))
        self.math.call(self.symbols["GetMoveVector"], SCRATCH, 4, 0, yaw)
        movement = read(self.math, SCRATCH, "<3i")
        player = self.read(self.symbols["PlayerActor"], "<I")
        position = self.vector(self.read(player + 44, "<I"))
        nx, nz = grid(
            signed(position[0] + movement[0]), signed(position[2] + movement[2])
        )
        for row in range(min(z, nz), max(z, nz) + 1):
            for column in range(min(x, nx), max(x, nx) + 1):
                mark(column, row)


def setup(
    machines,
    *,
    camera=20,
    selected=1,
    held=True,
    pending=0,
    ticks=17,
    position=(0, 10, 0),
    yaw=0,
    view=(0, 0, 0, 4096, 0, 0),
    ray=(8192, 0, 0, 37),
    grapple=(7000, -2000, 0, 41),
    origin=(0, 0, 0, 43),
    handlers=(0, 1, 2),
    map_id=0,
    scale=16384,
    changes=(),
    symbols=MAIN_SYMBOLS,
    campaign=True,
):
    regions = (
        (ACTOR - 8, 376),
        (OTHER - 8, 376),
        (POSITION - 8, 48),
        (ROTATION - 8, 24),
        (SLOTS - 8, STRIDE * 4 + 16),
        (HELD_MODEL - 8, 196),
        (ALT_MODEL - 8, 196),
        (PLAYER_MODEL - 8, 1280),
        (LAYER_DATA - 8, 80),
        (BITS - 8, 64),
        (ALT_BITS - 8, 64),
        (RAY_HIT - 8, 32),
        (GRAPPLE_HIT - 8, 32),
        (ORIGIN - 8, 32),
        (symbols["HeldItemModel"] - 8, 32),
        (symbols["PlayerActor"] - 8, 24),
        (symbols["ItemHandlers"] - 12, 152),
        (symbols["ItemAimTicks"] - 8, 40),
        (symbols["CameraReferenceView"] - 8, 48),
        (symbols["IdentityMatrix"] - 8, 48),
        (symbols["ItemList"] - 8, 32),
        (symbols["ItemAim"] - 8, 32),
        (symbols["ItemAimPosition"] - 8, 160),
        (symbols["ScreenOverlaySprite"] - 8, 52),
        (symbols["ModelDrawMode"] - 8, 20),
    )
    if campaign:
        regions += (
            (symbols["CurrentMap"] - 2, 16),
            (symbols["MapExplorationScales"] - 8, 0x220),
            (symbols["MapExplorationBits"] - 8, 20),
        )
    state = {}
    for base, size in regions:
        extend_region((), state, base, size)
    word(state, symbols["HeldItemModel"], HELD_MODEL if held else 0)
    word(state, symbols["PlayerActor"], ACTOR)
    if campaign:
        half(state, symbols["CurrentMap"], map_id)
    half(state, symbols["ModelDrawMode"], -9)
    half(state, symbols["ItemResetPending"], pending)
    word(state, symbols["ItemAimTicks"], ticks)
    word(state, symbols["CameraMode"], camera)
    if campaign:
        word(state, symbols["MapExplorationBits"], BITS)
    patch(state, symbols["CameraReferenceView"], struct.pack("<6i", *view))
    patch(state, symbols["IdentityMatrix"], IDENTITY_MATRIX)
    patch(state, POSITION, struct.pack("<4i", *position, -47))
    patch(state, ROTATION, struct.pack("<4h", 0, yaw, 0, -49))
    patch(state, ORIGIN, struct.pack("<4i", *origin))
    for actor in (ACTOR, OTHER):
        patch(state, actor + 26, bytes([selected]))
        word(state, actor + 44, POSITION)
        word(state, actor + 48, ROTATION)
        word(state, actor + 96, PLAYER_MODEL)
    if ray is not None:
        patch(state, RAY_HIT, struct.pack("<4i", *ray))
    if grapple is not None:
        patch(state, GRAPPLE_HIT, struct.pack("<4i", *grapple))
    for model in (HELD_MODEL, ALT_MODEL):
        patch(state, model + 172, struct.pack("<4h", 317, -511, 93, -1))
    if campaign:
        for index in range(-1, 24):
            half(state, symbols["MapExplorationScales"] + index * 2, scale)
            word(state, symbols["MapExplorationLayers"] + index * 4, LAYER_DATA)
    for index, (x, y, z, packed) in enumerate(
        (
            (0, 1000, 0, 0x3840),
            (-100, 0, -200, 0x5060),
            (400, -32768, -700, 0x70A0),
            (0, -32768, 0, 0),
        )
    ):
        patch(state, LAYER_DATA + index * 8, struct.pack("<3hH", x, y, z, packed))
    for index in range(32):
        word(state, symbols["ItemHandlers"] + index * 4, CALLBACK + (index + 1) * 4)
    if -1 in handlers:
        word(state, symbols["ItemHandlers"] - 4, CALLBACK)
    word(state, symbols["ItemList"] + 4, SLOTS if handlers else 0)
    for index, handler in enumerate(handlers):
        half(state, SLOTS + index * STRIDE + 2, handler)
        word(
            state,
            SLOTS + index * STRIDE + 4,
            SLOTS + (index + 1) * STRIDE if index + 1 < len(handlers) else 0,
        )
    for machine in machines:
        machine.trace_hit = RAY_HIT if ray is not None else 0
        machine.grapple_hit = GRAPPLE_HIT if grapple is not None else 0
        machine.mutations = dict(changes)
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        put(machine, 0x801FEE00, bytes([0x5A] * 512))
    return state


def case(machines, math, *, symbols=MAIN_SYMBOLS, campaign=True, **settings):
    state = setup(machines, symbols=symbols, campaign=campaign, **settings)
    expected = ExpectedUpdate(
        state,
        math,
        dict(settings.get("changes", ())),
        RAY_HIT if settings.get("ray", (1,)) is not None else 0,
        GRAPPLE_HIT if settings.get("grapple", (1,)) is not None else 0,
        symbols,
        campaign,
    )
    expected.start()
    expected.aiming()
    expected.exploration()
    run(machines, state, symbols["UpdateItems"], events=expected.events)
    for machine in machines:
        if machine.sqrt_inputs != expected.roots:
            raise ValueError("item update changed distance square-root inputs")


def checks(machines, math, symbols=MAIN_SYMBOLS, campaign=True):
    cases = []
    for camera, pending, held, selected in itertools.product(
        (0, 6, 20, 65556, -1), (0, 1, -1), (False, True), (0, 1)
    ):
        cases.append(dict(camera=camera, pending=pending, held=held, selected=selected))
    for distance, selected, grapple in itertools.product(
        (-1, 0, 1, 4096, 4097, 12288, 12289, 32767, 32768, 65536),
        (0, 20, 255),
        (None, (7000, -2000, 0, 41), (-1, 0, 0, 41)),
    ):
        cases.append(
            dict(ray=(distance, 0, 0, -53), selected=selected, grapple=grapple)
        )
    for ray, origin, view in itertools.product(
        (None, (0, 0, 0, 1), (2147483647, -2147483648, 10, 17)),
        ((0, 0, 0, 19), (1000, 2000, -3000, 23)),
        ((0, 0, 0, 4096, 0, 0), (100, 200, 300, -700, 800, -900), (0, 0, 0, 0, 0, 0)),
    ):
        cases.append(dict(ray=ray, origin=origin, view=view))
    if campaign:
        for position, yaw, scale, map_id in itertools.product(
            (
                (0, -1, 0),
                (0, 0, 0),
                (0, 10, 0),
                (-9, 10000, 9),
                (-327670, -327670, 327670),
                (2147483647, 2147483647, -2147483648),
            ),
            (-32768, -1024, 0, 1024, 32767),
            (-32768, 0, 16384, 32767),
            (-1, 0, 23),
        ):
            cases.append(
                dict(
                    camera=0,
                    held=False,
                    handlers=(),
                    position=position,
                    yaw=yaw,
                    scale=scale,
                    map_id=map_id,
                )
            )
    cases.extend(
        (
            dict(ticks=2147483647),
            dict(ticks=-2147483648),
            dict(handlers=(-1, 31)),
            dict(
                pending=1,
                changes={
                    "unlock": [
                        (symbols["ItemResetPending"], struct.pack("<h", 3)),
                        (symbols["HeldItemModel"], struct.pack("<I", ALT_MODEL)),
                    ]
                },
            ),
            dict(
                changes={
                    "update": [(symbols["HeldItemModel"], struct.pack("<I", ALT_MODEL))]
                }
            ),
            dict(
                changes={
                    "model": [
                        (symbols["ItemList"] + 4, struct.pack("<I", SLOTS + STRIDE))
                    ]
                }
            ),
            dict(
                changes={
                    ("handler", 1): [(SLOTS + 4, struct.pack("<I", SLOTS + 2 * STRIDE))]
                }
            ),
            dict(
                changes={
                    ("handler", 1): [
                        (symbols["ItemHandlers"] + 4, struct.pack("<I", CALLBACK + 40))
                    ]
                }
            ),
            dict(
                changes={
                    ("handler", 3): [(symbols["CameraMode"], struct.pack("<i", 6))]
                }
            ),
            dict(
                ray=None,
                changes={
                    "trace": [
                        (
                            symbols["CameraReferenceView"],
                            struct.pack("<3i", 1000, -500, -100),
                        )
                    ]
                },
            ),
            dict(
                changes={
                    "world": [
                        (RAY_HIT, struct.pack("<4i", 10, 20, 30, 40)),
                        (ORIGIN, struct.pack("<4i", 1, 2, 3, 4)),
                    ]
                }
            ),
            dict(
                selected=0,
                changes={"grapple": [(ORIGIN, struct.pack("<4i", 100, 200, 300, 4))]},
            ),
            dict(
                changes={
                    "overlay": [(POSITION, struct.pack("<4i", 1234, -1234, -4567, 9))]
                }
            ),
        )
    )
    if campaign:
        cases.extend(
            (
                dict(
                    changes={
                        "move": [
                            (POSITION, struct.pack("<4i", 30000, -1234, -30000, 9)),
                            (
                                symbols["MapExplorationBits"],
                                struct.pack("<I", ALT_BITS),
                            ),
                            (
                                symbols["MapExplorationScales"],
                                struct.pack("<h", -32768),
                            ),
                        ]
                    }
                ),
            )
        )
    for settings in cases:
        try:
            case(machines, math, symbols=symbols, campaign=campaign, **settings)
        except Exception as error:
            raise ValueError(f"item update failed: {settings}") from error
    return len(cases)


def held_checks(machines, math, symbols=MAIN_SYMBOLS, campaign=True):
    cases = 0
    for item, model in itertools.product(
        (-1, 0, 1, 20, 23, 28), (0, HELD_MODEL, ALT_MODEL)
    ):
        state = setup(
            machines, camera=0, handlers=(), symbols=symbols, campaign=campaign
        )
        word(state, symbols["ItemModels"] + item * 4, model, machines)
        word(state, symbols["HeldItemModel"], model)
        run(machines, state, symbols["ShowHeldActorItem"], (item,))
        expected = ExpectedUpdate(state, math, {}, 0, 0, symbols, campaign)
        expected.start()
        expected.aiming()
        expected.exploration()
        run(machines, state, symbols["UpdateItems"], events=expected.events)
        word(state, symbols["HeldItemModel"], 0)
        run(machines, state, symbols["HideHeldActorItem"])
        run(machines, state, symbols["HideHeldActorItem"])
        cases += 1
    return cases


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before item update checks")
    code = compile_fixture(ROOT / "src/game.exe/item_update.c", CODE, GP)
    held = compile_fixture(
        ROOT / "src/game.exe/item_held.c", HELD_CODE, ("HeldItemModel",)
    )
    machines = [
        UpdateMachine(original),
        UpdateMachine(rebuilt),
        UpdateMachine(original, code, held),
    ]
    print(
        f"Item update: {checks(machines, HeightMachine(original))} owned cases pass retail/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Held items: {held_checks(machines, HeightMachine(original))} show/update/hide sequences pass retail/rebuilt/independent C",
        flush=True,
    )


if __name__ == "__main__":
    main()
