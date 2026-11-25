#!/usr/bin/env python3
"""Check camera pitch/wall queries and replay the existing complete JP camera records.

Owned replies isolate query gates and arithmetic. Private replay executes the
camera dispatcher, terrain and SDK math, using the recorder's bounded GTE model
and world/underwater/view boundaries. This is not ordinary-play or rendering evidence.
"""

import argparse
from functools import partial
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import read
from check_actor_thinking import SEED, ThinkingMachine
from check_collision_iterator import physical
from check_effect_pool import patch, run, word
from check_geometry import (
    ATAN,
    COS,
    COSINE,
    LENGTH,
    ROOT,
    SIN,
    SQRT,
    Machine,
    short,
    signed,
)
from check_graphics import get, put
from check_map_models import owned
from check_map_objects import number
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_terrain_height import TRAVERSAL
from check_terrain_probe import HEIGHT, MISSING
from check_water_effects import peek
from disc import File, name_hash, volume_files

PITCH, PUSH, UPDATE, CODE = 0x8005E858, 0x8005E988, 0x80060AD0, 0x801A0000
ACTOR, POSITION, ROTATION, MODEL = 0x801C0000, 0x801C1000, 0x801C1020, 0x801C2000
OTHER_ACTOR, OTHER_POSITION, OTHER_ROTATION, OTHER_MODEL = (
    ACTOR + 0x200,
    POSITION + 0x100,
    ROTATION + 0x100,
    MODEL + 0x200,
)
POINT, HIT, NODE, WORLD_POINT = 0x801E1000, 0x800C3018, 0x801E2000, 0x801D0000
WORLD, UNDERWATER, VIEW = 0x8002F05C, 0x80017D34, 0x80073FB0
CURRENT, CAMERA, CAMERA_STATE, HISTORY, SMOOTHING = (
    TERRAIN + 12,
    0x8008EBD4,
    0x8008EBB8,
    0x800C6A50,
    0x80084B0C,
)
REFERENCE, SEQUENCE, HELD_ACTION = 0x80094608, 0x8008E9BC, 0x8008E9A4
PUSHES = (
    (0, 0),
    (0, 1),
    (1, 0),
    (1, 1),
    (0, -1),
    (0, 0),
    (1, -1),
    (1, 0),
    (-1, 0),
    (-1, 1),
    (0, 0),
    (0, 1),
    (-1, -1),
    (-1, 0),
    (0, -1),
    (0, 0),
)
DIRECTIONS = (
    (0, 0, -200),
    (-200, 0, 0),
    (0, 0, 200),
    (200, 0, 0),
    (-200, 0, -200),
    (-200, 0, 200),
    (200, 0, -200),
    (200, 0, 200),
)


MAIN_SYMBOLS = {
    "GetActorTerrainPitch": PITCH,
    "PushCameraFromWalls": PUSH,
    "UpdateCamera": UPDATE,
    "GetTerrainHeight": HEIGHT,
    "TraverseTerrainRay": TRAVERSAL,
    "rsin": SIN,
    "rcos": COS,
    "ratan2": ATAN,
    "GetModelWorldPoint": WORLD,
    "SetModelColorEffect": UNDERWATER,
    "GsSetRefView2": VIEW,
    "GsGetLw": 0x80074550,
    "SquareRoot0": SQRT,
    "CurrentTerrain": TERRAIN,
    "TerrainCurrentNode": CURRENT,
    "TerrainTraversalPosition": HIT,
    "CameraActor": CAMERA,
    "CameraMode": CAMERA_STATE + 16,
    "CameraSnap": CAMERA_STATE + 24,
    "CameraLookSmoothing": SMOOTHING,
    "CameraEyeSmoothing": SMOOTHING + 16,
    "CameraReferenceView": REFERENCE,
    "CurrentSequence": SEQUENCE,
    "CurrentCharacter": SEQUENCE + 2,
    "CameraHeldAction": HELD_ACTION,
    "CameraEyeXHistory": HISTORY,
    "RandomSeed": SEED,
    "rand": 0x8007FA40,
    "GetVectorLength": LENGTH,
    "VectorCosineS": COSINE,
}


class CameraMath(Machine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.aliases = {
            MAIN_SYMBOLS[name]: symbols[name]
            for name in ("rsin", "rcos", "ratan2", "GetVectorLength", "VectorCosineS")
        }

    def call(self, entry, *args, **options):
        return super().call(self.aliases.get(entry, entry), *args, **options)


class CameraMachine(ThinkingMachine):
    def __init__(
        self, image, code=None, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()
    ):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols = symbols
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.control, self.gte = [0] * 32, [0] * 32
        self.routes, self.canonical = {}, {}
        self.events, self.mutations, self.indices, self.entries = (
            [],
            {},
            Counter(),
            Counter(),
        )
        self.heights, self.hits, self.underwater = None, None, False
        self.real_view = False
        for at, data, entries in sources:
            self.load_source(at, data, entries)
            for entry, offset in entries:
                self.route(entry, at + offset)
        if code:
            self.load_source(CODE, code)
            self.route(symbols["GetActorTerrainPitch"], CODE)
            self.route(symbols["PushCameraFromWalls"], CODE + 304)
        for name in (
            "GetActorTerrainPitch",
            "PushCameraFromWalls",
            "GetTerrainHeight",
            "TraverseTerrainRay",
            "rsin",
            "rcos",
            "ratan2",
            "GetModelWorldPoint",
            "SetModelColorEffect",
            "GsSetRefView2",
        ):
            entry = self.routes.get(symbols[name], symbols[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE,
            self.cop2,
            begin=symbols["SquareRoot0"],
            end=symbols["GsGetLw"],
        )
        if symbols["rand"] != MAIN_SYMBOLS["rand"]:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                self.on_random,
                begin=symbols["rand"],
                end=symbols["rand"],
            )

    def route(self, original, relocated):
        self.routes[original] = relocated
        self.canonical[relocated] = original
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
        )

    def source_math_hook(self, cpu, address, size, data):
        # This older recorder owns a separate control/data pair and a broader
        # bounded COP2 model. Relocated matrices must use that same live bank.
        if data[0] == "matrix":
            self.cop2(cpu, address, size, None)
        else:
            super().source_math_hook(cpu, address, size, data)

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def on_random(self, cpu, address, size, data):
        self.random.append(read(self, self.symbols["RandomSeed"], "<I")[0])

    def call(self, entry, *args):
        return Machine.call(self, entry, *args, instruction_limit=2000000)

    def sqrt_hook(self, cpu, address, size, data):
        # The recorder's wider SDK hook below owns these same transfers.
        pass

    def put_data(self, register, value):
        self.gte[register] = value & 0xFFFFFFFF
        if register in (8, 9, 10, 11):
            self.gte[register] = short(value)
        if register == 30:
            self.gte[31] = (
                32 - (value if value < 0x80000000 else value ^ 0xFFFFFFFF).bit_length()
            )

    def cop2(self, cpu, address, size, data):
        instruction = read(self, address, "<I")[0]
        opcode = instruction >> 26
        rs, rt, rd = ((instruction >> shift) & 31 for shift in (21, 16, 11))
        if opcode in (0x32, 0x3A):
            at = (
                cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            ) & 0xFFFFFFFF
            if opcode == 0x32:
                self.put_data(rt, struct.unpack("<I", cpu.mem_read(physical(at), 4))[0])
            else:
                cpu.mem_write(
                    physical(at), struct.pack("<I", self.gte[rt] & 0xFFFFFFFF)
                )
        elif opcode == 0x12:
            if rs == 4:
                self.put_data(rd, cpu.reg_read(mips.UC_MIPS_REG_0 + rt))
            elif rs == 6:
                self.control[rd] = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            elif rs in (0, 2):
                value = self.gte[rd] if rs == 0 else self.control[rd]
                cpu.reg_write(mips.UC_MIPS_REG_0 + rt, value & 0xFFFFFFFF)
            elif rs >= 16:
                command, shift = instruction & 63, 12 if instruction & (1 << 19) else 0
                if command == 0x12:
                    matrix, vector, translation = (
                        (instruction >> bit) & 3 for bit in (17, 15, 13)
                    )
                    if matrix != 0:
                        raise ValueError(
                            "camera oracle only supplies the rotation matrix"
                        )
                    coefficients = [
                        short(self.control[j // 2] >> (16 * (j % 2))) for j in range(9)
                    ]
                    values = (
                        [short(self.gte[9 + i]) for i in range(3)]
                        if vector == 3
                        else [
                            short(self.gte[vector * 2]),
                            short(self.gte[vector * 2] >> 16),
                            short(self.gte[vector * 2 + 1]),
                        ]
                    )
                    origin = (
                        [0] * 3
                        if translation == 3
                        else [
                            signed(self.control[5 + translation * 8 + i])
                            for i in range(3)
                        ]
                    )
                    totals = [
                        (origin[i] << 12)
                        + sum(coefficients[i * 3 + j] * values[j] for j in range(3))
                        for i in range(3)
                    ]
                    totals = [
                        signed(
                            (((v + (1 << 43)) & ((1 << 44) - 1)) - (1 << 43)) >> shift
                        )
                        for v in totals
                    ]
                elif command == 0x28:
                    totals = [
                        signed(short(self.gte[9 + i]) ** 2 >> shift) for i in range(3)
                    ]
                elif command == 0x3D:
                    totals = [
                        signed(short(self.gte[8]) * short(self.gte[9 + i]) >> shift)
                        for i in range(3)
                    ]
                else:
                    raise ValueError(f"unsupported camera GTE command {instruction:#x}")
                for i, value in enumerate(totals):
                    self.gte[25 + i] = value
                    self.gte[9 + i] = max(
                        0 if instruction & 1024 else -32768, min(32767, value)
                    )
            else:
                raise ValueError(f"unsupported camera GTE transfer {instruction:#x}")
        else:
            return
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            self.redirect(cpu, address, size, data)
            return
        address = self.canonical.get(address, address)
        symbols = self.symbols
        if address in (symbols["GetActorTerrainPitch"], symbols["PushCameraFromWalls"]):
            self.entries[address] += 1
            return
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address == symbols["GetTerrainHeight"]:
            event = (
                "height",
                *map(signed, args[:3]),
                short(args[3]),
                read(self, symbols["TerrainCurrentNode"], "<I")[0],
            )
        elif address == symbols["TraverseTerrainRay"]:
            event = (
                "ray",
                get(self, args[0], 16),
                read(self, args[1], "<3h"),
                short(args[2]),
                read(self, symbols["TerrainCurrentNode"], "<I")[0],
            )
        elif address in (symbols["rsin"], symbols["rcos"], symbols["ratan2"]):
            event = (
                {
                    symbols["rsin"]: "sin",
                    symbols["rcos"]: "cos",
                    symbols["ratan2"]: "atan",
                }[address],
                signed(args[0]),
            )
            if address == symbols["ratan2"]:
                event += (signed(args[1]),)
        elif address == symbols["GetModelWorldPoint"]:
            event = ("world", args[0], args[1])
        elif address == symbols["SetModelColorEffect"]:
            event = ("underwater", signed(args[0]))
        else:
            event = ("view", get(self, args[0], 32))
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for at, contents in self.mutations.get((event[0], index), ()):
            put(self, at, contents)
        scripted = (
            self.heights
            if address == symbols["GetTerrainHeight"]
            else self.hits
            if address == symbols["TraverseTerrainRay"]
            else None
        )
        if scripted is not None:
            reply = scripted[index]
            node = NODE + index * 16
            put(self, symbols["CurrentTerrain"] + 8, struct.pack("<2I", node, node))
            put(self, symbols["CurrentTerrain"] + 16, struct.pack("<H", 0x1234 + index))
            put(self, symbols["CurrentTerrain"] + 24, struct.pack("<I", index))
            if address == symbols["GetTerrainHeight"]:
                result = reply
            elif reply is None:
                result = 0
            elif isinstance(reply, int):
                result = reply
            else:
                put(
                    self,
                    symbols["TerrainTraversalPosition"],
                    struct.pack("<4i", *reply),
                )
                result = symbols["TerrainTraversalPosition"]
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        elif address == symbols["GetModelWorldPoint"]:
            cpu.reg_write(
                mips.UC_MIPS_REG_V0,
                WORLD_POINT if args[0] == MODEL + 92 else WORLD_POINT + 256,
            )
        elif address == symbols["SetModelColorEffect"]:
            self.underwater = args[0] != 0
        elif address != symbols["GsSetRefView2"] or self.real_view:
            return
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedQueries:
    def __init__(self, state, math, heights, hits, mutations, symbols=MAIN_SYMBOLS):
        self.symbols = symbols
        self.state, self.math, self.heights, self.hits, self.mutations = (
            state,
            math,
            heights,
            hits,
            mutations,
        )
        self.events, self.indices = [], Counter()

    def value(self, at, fmt="<i"):
        return number(self.state, at, fmt)

    def emit(self, *event):
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for at, contents in self.mutations.get((event[0], index), ()):
            patch(self.state, at, contents)
        return index

    def response(self, index):
        node = NODE + index * 16
        patch(
            self.state,
            self.symbols["CurrentTerrain"] + 8,
            struct.pack("<2I", node, node),
        )
        half(self.state, self.symbols["CurrentTerrain"] + 16, 0x1234 + index)
        word(self.state, self.symbols["CurrentTerrain"] + 24, index)

    def pitch(self):
        offsets = []
        for entry in (self.symbols["rsin"], self.symbols["rcos"]):
            angle = self.value(self.value(ACTOR + 48, "<I") + 2, "<h")
            self.emit("sin" if entry == self.symbols["rsin"] else "cos", angle)
            offsets.append(divide(-self.math.call(entry, angle), 16))
        levels = []
        for index in range(2):
            at = self.value(ACTOR + 44, "<I")
            xyz = list(struct.unpack("<3i", peek(self.state, at, 12)))
            if index:
                xyz[0] = signed(xyz[0] + offsets[0])
                xyz[2] = signed(xyz[2] + offsets[1])
            word(self.state, self.symbols["TerrainCurrentNode"], 0)
            self.emit("height", *xyz, 3, 0)
            self.response(index)
            if self.heights[index] == MISSING:
                return 0
            levels.append(self.heights[index])
        delta = signed(levels[1] - levels[0])
        if delta < -699:
            return 0
        self.emit("atan", delta, 256)
        return max(-341, min(341, self.math.call(self.symbols["ratan2"], delta, 256)))

    def push(self, margin):
        origin = peek(self.state, POINT, 16)
        mask, limit = 0, 1000 if margin > 500 else 600
        for index, direction in enumerate(DIRECTIONS):
            if index == 4 and mask % 5:
                break
            word(self.state, self.symbols["TerrainCurrentNode"], 0)
            self.emit("ray", origin, direction, 12, 0)
            self.response(index)
            reply = self.hits[index]
            if reply is None:
                continue
            if isinstance(reply, int):
                hit = struct.unpack("<4i", peek(self.state, reply, 16))
            else:
                hit = reply
                patch(
                    self.state,
                    self.symbols["TerrainTraversalPosition"],
                    struct.pack("<4i", *hit),
                )
            x, _, z, _ = struct.unpack("<4i", peek(self.state, POINT, 16))
            conditions = (
                z <= signed(hit[2] + margin + 200),
                x <= signed(hit[0] + margin + 200),
                signed(hit[2] - margin - 200) <= z,
                signed(hit[0] - margin - 200) <= x,
                z <= signed(hit[2] + limit) or x <= signed(hit[0] + limit),
                x <= signed(hit[0] + limit) or signed(hit[2] - limit) <= z,
                z <= signed(hit[2] + limit) or signed(hit[0] - limit) <= x,
                signed(hit[2] - limit) <= z or signed(hit[0] - limit) <= x,
            )
            if conditions[index]:
                mask |= (1, 2, 4, 8, 3, 6, 9, 12)[index]
        for offset, coefficient in zip((0, 8), PUSHES[mask]):
            word(
                self.state,
                POINT + offset,
                self.value(POINT + offset) + margin * coefficient,
            )


def prepare(
    machines,
    math,
    *,
    heights=(1000, 1100),
    hits=(None,) * 8,
    position=(100, -200, 300, -444),
    yaw=317,
    mutations=None,
    symbols=MAIN_SYMBOLS,
):
    state = owned(
        (),
        (
            (ACTOR - 8, 392),
            (POSITION - 8, 64),
            (OTHER_POSITION - 8, 64),
            (POINT - 8, 32),
            (NODE - 8, 144),
            (symbols["CurrentTerrain"] - 8, 48),
            (symbols["TerrainTraversalPosition"] - 8, 32),
        ),
    )
    word(state, ACTOR + 44, POSITION)
    word(state, ACTOR + 48, ROTATION)
    patch(state, POSITION, struct.pack("<4i", *position))
    patch(
        state, OTHER_POSITION, struct.pack("<4i", -2147483648, -100, 2147483647, -999)
    )
    patch(state, POINT, struct.pack("<4i", *position))
    half(state, ROTATION + 2, yaw)
    half(state, OTHER_ROTATION + 2, -32768)
    spans = sorted((at, at + len(contents)) for at, contents in state.items())
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        raise ValueError("camera query fixture regions overlap")
    expected = ExpectedQueries(state, math, heights, hits, mutations or {}, symbols)
    for machine in machines:
        for at, contents in state.items():
            put(machine, at, bytes(contents))
        machine.heights, machine.hits = heights, hits
        machine.mutations = expected.mutations
        machine.indices.clear()
    return expected


def checks(machines, math, symbols=MAIN_SYMBOLS):
    prepare_image = partial(prepare, symbols=symbols)
    pitches = [
        dict(heights=(first, second))
        for first, second in itertools.product(
            (MISSING, -2147483647, -1000, 0, 2147483647),
            (
                MISSING,
                -2147483647,
                -1700,
                -1699,
                -700,
                -699,
                -148,
                -147,
                0,
                147,
                148,
                2147483647,
            ),
        )
    ]
    pitches += [
        dict(yaw=yaw, position=(2147483647, 0, -2147483648, -444))
        for yaw in (-32768, -1025, -1, 0, 1, 1024, 1025, 32767)
    ]
    for boundary in ("sin", "cos", "height", "atan"):
        pitches.append(
            dict(
                mutations={
                    (boundary, 0): [
                        (ACTOR + 44, struct.pack("<I", OTHER_POSITION)),
                        (ACTOR + 48, struct.pack("<I", OTHER_ROTATION)),
                    ]
                }
            )
        )
    for settings in pitches:
        expected = prepare_image(machines, math, **settings)
        result = expected.pitch()
        run(
            machines,
            expected.state,
            symbols["GetActorTerrainPitch"],
            (ACTOR,),
            result & 0xFFFFFFFF,
            expected.events,
        )
    walls = []
    for mask, margin in itertools.product(
        range(16), (-2147483648, -201, -200, -1, 0, 500, 501, 1000, 2147483647)
    ):
        hits = (
            tuple((100, -200, 300, -444) if mask & (1 << i) else None for i in range(4))
            + (None,) * 4
        )
        walls.append(dict(hits=hits, margin=margin))
    for mask, corners in itertools.product((0, 5, 10, 15), range(16)):
        hits = tuple(
            (100, -200, 300, -444) if mask & (1 << i) else None for i in range(4)
        )
        hits += tuple(
            (100, -200, 300, -555) if corners & (1 << i) else None for i in range(4)
        )
        walls.append(dict(hits=hits, margin=500))
    for index, margin, difference in itertools.product(
        range(8), (500, 501), (-1, 0, 1)
    ):
        limit = margin + 200 if index < 4 else 1000 if margin > 500 else 600
        dx, _, dz = DIRECTIONS[index]
        hit = (
            100 + (limit + difference) * (dx // 200),
            -200,
            300 + (limit + difference) * (dz // 200),
            -444,
        )
        hits = [None] * 8
        hits[index] = hit
        walls.append(dict(hits=hits, margin=margin))
    for position in (
        (2147483647, -777, -2147483648, -123),
        (-2147483648, 777, 2147483647, 123),
    ):
        walls.append(
            dict(
                position=position,
                hits=((2147483647, 1, -2147483648, 2),) * 8,
                margin=1000,
            )
        )
    walls += [dict(hits=(POINT,) * 8, margin=501)]
    for index in range(8):
        walls.append(
            dict(
                hits=(None,) * 7 + (POINT,),
                margin=500,
                mutations={
                    ("ray", index): [
                        (POINT, struct.pack("<4i", -1000, 2000, 3000, -5678))
                    ]
                },
            )
        )
    for settings in walls:
        margin = settings["margin"]
        expected = prepare_image(
            machines, math, **{k: v for k, v in settings.items() if k != "margin"}
        )
        expected.push(margin)
        try:
            run(
                machines,
                expected.state,
                symbols["PushCameraFromWalls"],
                (POINT, margin),
                events=expected.events,
            )
        except Exception as error:
            raise ValueError(f"wall push failed: {settings}") from error
    return len(pitches), len(walls)


def camera_state(machine, symbols=MAIN_SYMBOLS):
    camera = symbols["CameraMode"]
    return dict(
        eye=list(read(machine, symbols["CameraReferenceView"], "<3i")),
        look=list(read(machine, symbols["CameraReferenceView"] + 12, "<3i")),
        roll=read(machine, symbols["CameraReferenceView"] + 24, "<i")[0],
        mode=read(machine, camera, "<h")[0],
        previous=read(machine, camera - 8, "<h")[0],
        direction=list(read(machine, camera + 4, "<2h")),
        snap=read(machine, symbols["CameraSnap"], "<h")[0] != 0,
        underwater=machine.underwater,
        counter=read(machine, camera - 12, "<i")[0],
        orbit=read(machine, camera - 16, "<i")[0],
        death_style=read(machine, camera - 4, "<h")[0],
        held_yaw=read(machine, camera - 2, "<h")[0],
        held_action=read(machine, symbols["CameraHeldAction"], "<h")[0],
        history=[
            list(read(machine, symbols["CameraEyeXHistory"] + i * 16, "<3i"))
            for i in range(3)
        ],
        smoothing=[
            dict(
                zip(
                    ("shift", "acceleration", "speed", "before"),
                    (*read(machine, at, "<3h"), list(read(machine, at + 6, "<3h"))),
                    strict=True,
                )
            )
            for at in (
                symbols["CameraLookSmoothing"],
                symbols["CameraEyeSmoothing"],
            )
        ],
    )


def replay_inputs(row, original, symbols=MAIN_SYMBOLS):
    state = owned(
        (),
        (
            (ACTOR - 8, 0x390),
            (POSITION - 8, 0x150),
            (MODEL - 8, 0x310),
            (WORLD_POINT - 8, 0x120),
            (symbols["CurrentTerrain"] - 8, 48),
            (symbols["TerrainTraversalPosition"] - 24, 64),
            ((symbols["CameraMode"] - 16) - 8, 48),
            (symbols["CameraReferenceView"] - 8, 48),
            (symbols["CameraEyeXHistory"] - 8, 64),
            (symbols["CurrentSequence"] - 4, 16),
            (symbols["CameraHeldAction"] - 4, 12),
            (symbols["RandomSeed"] - 8, 20),
            (symbols["CameraLookSmoothing"] - 8, 48),
        ),
    )
    spans = sorted((at, at + len(contents)) for at, contents in state.items())
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        raise ValueError("camera replay fixture regions overlap")
    for at, data in state.items():
        offset = at - 0x80011800
        if 2048 <= offset <= len(original) - len(data):
            data[:] = original[offset : offset + len(data)]
    for actor, pos, rot, model in (
        (ACTOR, POSITION, ROTATION, MODEL),
        (OTHER_ACTOR, OTHER_POSITION, OTHER_ROTATION, OTHER_MODEL),
    ):
        patch(state, actor, bytes(376))
        patch(state, pos, bytes(16))
        patch(state, rot, bytes(8))
        patch(state, model, bytes(256))
        word(state, actor + 44, pos)
        word(state, actor + 48, rot)
        word(state, actor + 96, model)
    word(state, symbols["CameraActor"], ACTOR)
    word(state, ACTOR, row["flags"])
    patch(state, ACTOR + 4, bytes([row["kind"]]))
    half(state, ACTOR + 8, row["health"])
    half(state, ACTOR + 120, row["action"])
    half(state, ACTOR + 122, row["frame"])
    half(state, ACTOR + 240, row["held"])
    word(state, ACTOR + 92, OTHER_ACTOR if row["target"] else 0)
    patch(state, POSITION, struct.pack("<4i", *row["position"], 0))
    patch(state, ROTATION, struct.pack("<3h", *row["rotation"]))
    patch(state, OTHER_ROTATION, struct.pack("<3h", *row["target_rotation"]))
    for at, key in ((WORLD_POINT, "root"), (WORLD_POINT + 256, "target_root")):
        patch(state, at, struct.pack("<4i", *row[key], 0))
    half(state, symbols["CurrentSequence"], row["sequence"])
    half(state, symbols["CurrentSequence"] + 2, row["hero"])
    word(state, symbols["RandomSeed"], row["seed"])
    patch(state, symbols["CurrentTerrain"], struct.pack("<7I", MAP, 0, 0, 0, 0, 0, 0))
    before = row["before"]
    patch(
        state,
        symbols["CameraReferenceView"],
        struct.pack("<7iI", *before["eye"], *before["look"], before["roll"], 0),
    )
    patch(
        state,
        (symbols["CameraMode"] - 16),
        struct.pack(
            "<2i4hi2hh2xI",
            before["orbit"],
            before["counter"],
            before["previous"],
            0,
            before["death_style"],
            before["held_yaw"],
            before["mode"],
            *before["direction"],
            int(before["snap"]),
            ACTOR,
        ),
    )
    half(state, symbols["CameraHeldAction"], before["held_action"])
    for i, values in enumerate(before["history"]):
        patch(
            state, symbols["CameraEyeXHistory"] + i * 16, struct.pack("<4i", *values, 0)
        )
    for i, values in enumerate(before["smoothing"]):
        at = symbols["CameraLookSmoothing"] + i * 16
        patch(state, at, original[at - 0x80011800 : at - 0x80011800 + 16])
        patch(
            state,
            at,
            struct.pack(
                "<6h",
                values["shift"],
                values["acceleration"],
                values["speed"],
                *values["before"],
            ),
        )
    return state


class CameraReplayMismatch(ValueError):
    def __init__(self, count, failures):
        self.count, self.failures = count, failures
        records = len({failure["record"] for failure in failures})
        super().__init__(
            f"camera replay differs in {records} of {count} records; "
            f"{len(failures)} machine comparisons failed"
        )


def replay(
    machines,
    directory,
    volume,
    original,
    diagnose=False,
    *,
    symbols=MAIN_SYMBOLS,
    compare_recorded=True,
):
    if compare_recorded and symbols["UpdateCamera"] != MAIN_SYMBOLS["UpdateCamera"]:
        raise ValueError("saved camera outputs belong to the main executable")
    files = volume_files(File(volume))
    previous, count, exercised = None, 0, Counter()
    failures = []
    for line in (directory / "jp-camera-oracle.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["map"] != previous:
            previous = row["map"]
            ids = load_map(machines, files, previous)
            resource = files[
                (
                    name_hash(r"o:\cdimage\game\stage\map" + str(previous)),
                    name_hash("map.mcd"),
                )
            ]
            if MAP + resource.size >= CODE:
                raise ValueError("camera terrain overlaps linked source")
            map_bytes = get(machines[0], MAP, resource.size)
        state = replay_inputs(row, original, symbols)
        snapshots = []
        record_failures = []
        for index, machine in enumerate(machines):
            failure = {"record": count, "map": previous, "machine": index}
            for at, contents in state.items():
                put(machine, at, bytes(contents))
            machine.heights = machine.hits = None
            machine.mutations = {}
            machine.events.clear()
            machine.indices.clear()
            machine.entries.clear()
            machine.control[:], machine.gte[:] = [0] * 32, [0] * 32
            machine.underwater = row["before"]["underwater"]
            machine.checked_call(symbols["UpdateCamera"])
            actual = camera_state(machine, symbols)
            actual.update(
                seed=read(machine, symbols["RandomSeed"], "<I")[0],
                current=ids[read(machine, symbols["TerrainCurrentNode"], "<I")[0]],
                last=ids[read(machine, symbols["CurrentTerrain"] + 8, "<I")[0]],
                material=read(machine, symbols["CurrentTerrain"] + 16, "<H")[0],
                index=read(machine, symbols["CurrentTerrain"] + 24, "<H")[0],
            )
            if compare_recorded and actual != row["expected"]:
                difference = {
                    key: (actual[key], value)
                    for key, value in row["expected"].items()
                    if actual[key] != value
                }
                if not diagnose:
                    raise ValueError(
                        f"camera record {count}, map {previous} differs: {difference}"
                    )
                failure["saved"] = difference
            snapshots.append(
                (
                    {
                        at: get(machine, at, len(contents))
                        for at, contents in state.items()
                    },
                    machine.events[:],
                    dict(machine.entries),
                )
            )
            if get(machine, MAP, len(map_bytes)) != map_bytes:
                raise ValueError("camera changed immutable MCD terrain")
            record_failures.append(failure)
        for index, snapshot in enumerate(snapshots[1:], 1):
            if snapshot == snapshots[0]:
                continue
            if not diagnose:
                raise ValueError(
                    f"camera guarded state/callbacks differ at record {count}"
                )
            failure = record_failures[index]
            memory = []
            for at, before in snapshots[0][0].items():
                after = snapshot[0][at]
                if before != after:
                    memory.extend(
                        {
                            "address": f"{at + offset:08x}",
                            "retail": before[offset : offset + 4].hex(),
                            "candidate": after[offset : offset + 4].hex(),
                        }
                        for offset in range(0, len(before), 4)
                        if before[offset : offset + 4] != after[offset : offset + 4]
                    )
            if memory:
                failure["memory"] = memory
            if snapshot[1] != snapshots[0][1]:
                changed = [
                    event
                    for event, (before, after) in enumerate(
                        itertools.zip_longest(snapshots[0][1], snapshot[1])
                    )
                    if before != after
                ]
                first = changed[0]
                failure["callbacks"] = {
                    "indices": changed,
                    "counts": [len(snapshots[0][1]), len(snapshot[1])],
                    "first_retail": repr(snapshots[0][1][first : first + 1]),
                    "first_candidate": repr(snapshot[1][first : first + 1]),
                }
            if snapshot[2] != snapshots[0][2]:
                failure["entries"] = [snapshots[0][2], snapshot[2]]
        failures.extend(failure for failure in record_failures if len(failure) > 3)
        exercised.update(machines[0].entries)
        count += 1
    if count != 5520 or not all(
        exercised[entry]
        for entry in (symbols["GetActorTerrainPitch"], symbols["PushCameraFromWalls"])
    ):
        raise ValueError(
            "camera replay did not cover all saved records and both recovered helpers"
        )
    if failures:
        raise CameraReplayMismatch(count, failures)
    return count, exercised


def replay_view(machines, directory):
    """Check the adapted GTE hook with the recorder's separate SDK view outputs."""
    matrix = 0x800CEEF8
    identity = struct.pack("<9h2x3i", 4096, 0, 0, 0, 4096, 0, 0, 0, 4096, 0, 0, 0)
    count = 0
    for line in (directory / "jp-camera-view-oracle.jsonl").read_text().splitlines():
        row = json.loads(line)
        state = owned((), ((REFERENCE - 8, 48), (matrix - 40, 144)))
        patch(
            state,
            REFERENCE,
            struct.pack("<7iI", *row["eye"], *row["look"], row["roll"], 0),
        )
        for at in (matrix + 32, matrix + 64):
            patch(state, at, identity)
        snapshots = []
        for machine in machines:
            for at, contents in state.items():
                put(machine, at, bytes(contents))
            machine.events.clear()
            machine.mutations = {}
            machine.control[:], machine.gte[:] = [0] * 32, [0] * 32
            machine.real_view = True
            machine.checked_call(VIEW, REFERENCE)
            actual = read(machine, matrix, "<9h2x3i")
            wanted = tuple(value for axis in row["rotation"] for value in axis) + tuple(
                row["translation"]
            )
            if actual != wanted:
                raise ValueError(
                    f"saved SDK view {count} differs: {actual} != {wanted}"
                )
            snapshots.append(
                tuple(get(machine, at, len(contents)) for at, contents in state.items())
            )
            if get(machine, REFERENCE - 8, 48) != state[REFERENCE - 8]:
                raise ValueError("SDK view changed its input or guards")
            for at in (matrix - 40, matrix + 96):
                if get(machine, at, 8) != peek(state, at, 8):
                    raise ValueError("SDK view exceeded its matrix storage")
            machine.real_view = False
        if any(snapshot != snapshots[0] for snapshot in snapshots[1:]):
            raise ValueError("SDK view memory differs across builds")
        count += 1
    if count != 2000:
        raise ValueError(f"incomplete SDK view evidence: {count}")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private camera replay requires both --private and --volume")
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before camera checks")
    code = compile_fixture(
        ROOT / "src/game.exe/camera_terrain.c", CODE, rodata_address=CODE + 0x8000
    )
    machines = [
        CameraMachine(original),
        CameraMachine(rebuilt),
        CameraMachine(rebuilt, code),
    ]
    counts = checks(machines, Machine(original))
    print(
        f"Camera terrain: {counts[0]} pitch and {counts[1]} wall-push cases pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        count, calls = replay(machines, args.private, args.volume, original)
        print(
            f"Camera terrain: all {count} JP full camera records pass; {calls[PITCH]} pitch and {calls[PUSH]} wall-push calls execute with real terrain, SDK math and checked guarded state/ABI"
        )
        count = replay_view(machines, args.private)
        print(f"Camera GTE adapter: all {count} existing JP SDK view matrices pass")


if __name__ == "__main__":
    main()
