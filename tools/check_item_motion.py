#!/usr/bin/env python3
"""Check both item-motion variants and shared model submission against JP code.

Terrain/ray hits and water-effect submission are bounded inputs/observations.
The shared drawing helper executes scalar SDK rotation; model submission is
observed. These are complete owned-state checks, not pixels or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_item_pool import ItemMachine, TERRAIN
from check_item_pool import MAIN_SYMBOLS as POOL_SYMBOLS
from check_map_models import owned
from check_map_object_drawing import MODE, MODEL_DRAW
from check_map_objects import number
from check_sprite_spawns import half
from check_water_effects import peek

MOTION, SCALED, DRAW = 0x8005AD28, 0x8005B054, 0x8005B41C
DRAW_YXZ, UPDATE_YXZ, ROTATE_YXZ = 0x8005B53C, 0x80017FD0, 0x80070490
TRAVERSE, RIPPLE, SPLASH, UPDATE, ROTATE = (
    0x8002E1D4,
    0x80044F98,
    0x8004518C,
    0x80018000,
    0x80070720,
)
CURRENT, NODE, HIT = 0x8008E810, 0x80170008, 0x80171008
SLOT, OBJECT = 0x80140008, 0x80140010
TABLE, MODEL_A, MODEL_B, PART = 0x800C6978, 0x80160008, 0x80161008, 0x801E0000
SOURCES = (
    (MOTION, "item_motion", 812),
    (SCALED, "item_scaled_motion", 968),
    (DRAW, "item_draw", 288),
    (DRAW_YXZ, "item_draw_yxz", 288),
)

MAIN_SYMBOLS = {
    **POOL_SYMBOLS,
    "UpdateItemMotion": MOTION,
    "UpdateItemScaledMotion": SCALED,
    "DrawItem": DRAW,
    "DrawItemYXZ": DRAW_YXZ,
    "UpdateModelPart": UPDATE_YXZ,
    "RotMatrixYXZ": ROTATE_YXZ,
    "TraverseTerrainRay": TRAVERSE,
    "SpawnWaterRipple": RIPPLE,
    "SpawnWaterSplash": SPLASH,
    "UpdateModelPartZYX": UPDATE,
    "RotMatrixZYX": ROTATE,
    "TerrainCurrentNode": CURRENT,
    "ItemModels": TABLE,
    "ModelDrawMode": MODE,
    "DrawModelInstance": MODEL_DRAW,
    "GetTerrainHeight": TERRAIN,
}


class MotionMachine(ItemMachine):
    def __init__(
        self,
        image,
        routes=(),
        code=(),
        *,
        symbols=MAIN_SYMBOLS,
        gp=0x8008E464,
        sources=(),
    ):
        super().__init__(image, routes, code, symbols=symbols, gp=gp, sources=sources)
        self.probes, self.replies, self.ray_hit = 0, ((1000, 0),), None
        self.ripple_replacement = None
        for entry in (
            self.symbols["UpdateItemMotion"],
            self.symbols["UpdateItemScaledMotion"],
            self.symbols["DrawItem"],
            self.symbols["DrawItemYXZ"],
            self.symbols["TraverseTerrainRay"],
            self.symbols["SpawnWaterRipple"],
            self.symbols["SpawnWaterSplash"],
            self.symbols["UpdateModelPartZYX"],
            self.symbols["UpdateModelPart"],
            self.symbols["DrawModelInstance"],
        ):
            entry = self.redirects.get(entry, entry)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        canonical = self.canonical.get(address, address)
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        if canonical in (
            self.symbols["UpdateItemMotion"],
            self.symbols["UpdateItemScaledMotion"],
            self.symbols["DrawItem"],
            self.symbols["DrawItemYXZ"],
        ):
            return
        if canonical not in (
            self.symbols["TraverseTerrainRay"],
            self.symbols["SpawnWaterRipple"],
            self.symbols["SpawnWaterSplash"],
            self.symbols["GetTerrainHeight"],
            self.symbols["UpdateModelPartZYX"],
            self.symbols["UpdateModelPart"],
            self.symbols["DrawModelInstance"],
        ):
            return super().boundary(cpu, address, size, data)
        address = canonical
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address == self.symbols["GetTerrainHeight"]:
            event = ("terrain", self.probes, *map(signed, args))
        elif address == self.symbols["TraverseTerrainRay"]:
            event = (
                "ray",
                get(self, args[0], 16),
                get(self, args[1], 6),
                short(args[2]),
            )
        elif address in (
            self.symbols["SpawnWaterRipple"],
            self.symbols["SpawnWaterSplash"],
        ):
            event = (
                "ripple" if address == self.symbols["SpawnWaterRipple"] else "splash",
                get(self, args[0], 16),
                signed(args[1]),
            )
        elif address in (
            self.symbols["UpdateModelPartZYX"],
            self.symbols["UpdateModelPart"],
        ):
            event = (
                "update",
                args[0],
                get(self, args[0], 88),
                struct.unpack("<h", get(self, self.symbols["ModelDrawMode"], 2))[0],
            )
        else:
            event = (
                "model",
                args[0],
                get(self, args[0], 180),
                struct.unpack("<h", get(self, self.symbols["ModelDrawMode"], 2))[0],
            )
        self.events.append(event)
        for target, contents in self.mutations.get(
            (event[0], self.probes)
            if address == self.symbols["GetTerrainHeight"]
            else event[0],
            (),
        ):
            put(self, target, contents)
        if address == self.symbols["GetTerrainHeight"]:
            height, material = self.replies[min(self.probes, len(self.replies) - 1)]
            self.probes += 1
            put(self, self.symbols["TerrainCurrentNode"], struct.pack("<I", NODE))
            put(self, NODE + 12, struct.pack("<H", material & 65535))
            cpu.reg_write(mips.UC_MIPS_REG_V0, height & 0xFFFFFFFF)
        elif address == self.symbols["TraverseTerrainRay"]:
            cpu.reg_write(mips.UC_MIPS_REG_V0, HIT if self.ray_hit is not None else 0)
        elif (
            address == self.symbols["SpawnWaterRipple"]
            and self.ripple_replacement is not None
        ):
            put(self, args[0], struct.pack("<4i", *self.ripple_replacement))
        if address not in (
            self.symbols["UpdateModelPartZYX"],
            self.symbols["UpdateModelPart"],
        ):
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedMotion:
    def __init__(
        self, state, replies, hit, mutations, replacement, symbols=MAIN_SYMBOLS
    ):
        self.symbols = symbols
        self.state, self.replies, self.hit = state, replies, hit
        self.mutations, self.replacement = mutations or {}, replacement
        self.events, self.probes = [], 0

    def value(self, offset):
        return number(self.state, OBJECT + offset, "<i")

    def set(self, offset, value):
        word(self.state, OBJECT + offset, value)

    def emit(self, *event):
        self.events.append(event)
        key = (event[0], self.probes) if event[0] == "terrain" else event[0]
        for target, data in self.mutations.get(key, ()):
            patch(self.state, target, data)

    def terrain(self, y):
        self.emit("terrain", self.probes, self.value(32), y, self.value(40), 2)
        height, material = self.replies[min(self.probes, len(self.replies) - 1)]
        self.probes += 1
        word(self.state, self.symbols["TerrainCurrentNode"], NODE)
        half(self.state, NODE + 12, material)
        return height

    def step(self, scaled):
        landed, water = False, False
        previous = list(struct.unpack("<4i", peek(self.state, OBJECT + 32, 16)))

        def displacement(offset):
            value = self.value(offset)
            return signed(value * self.value(128)) >> 12 if scaled else value

        for position, velocity in ((32, 96), (36, 100), (40, 104)):
            self.set(position, self.value(position) + displacement(velocity))
            if scaled and position == 36:
                self.set(36, self.value(36) + self.value(108))
        height = surface = self.terrain(self.value(36))
        if self.value(128):
            if self.value(128) > 500:
                direction = struct.pack(
                    "<3h", *(short(displacement(offset)) for offset in (96, 100, 104))
                )
                self.emit("ray", struct.pack("<4i", *previous), direction, 0)
                if self.hit is not None:
                    patch(self.state, OBJECT + 32, peek(self.state, HIT, 12))
                    self.set(128, 0)
                    if not scaled:
                        self.set(96, 0)
                        self.set(104, 0)
            if height == -2147483648:
                self.set(32, self.value(32) - displacement(96))
                self.set(40, self.value(40) - displacement(104))
                if scaled:
                    self.set(128, 0)
                    landed = self.value(132) < self.value(36)
                    self.set(36, self.value(36) - self.value(108))
                else:
                    landed = self.value(132) <= self.value(36)
                    if not landed:
                        for offset in (128, 96, 104):
                            self.set(offset, 0)
                    self.set(36, self.value(36) - self.value(100))
            else:
                self.set(132, height)
                node = number(self.state, self.symbols["TerrainCurrentNode"], "<I")
                material = number(self.state, node + 12, "<H") & 0xF00
                if material in (0x200, 0x300):
                    water = True
                if material == 0x200:
                    height = self.terrain(signed(surface + (300 if scaled else 100)))
                    if height != -2147483648:
                        self.set(132, height)
        elif height != -2147483648:
            self.set(132, height)
        if not scaled:
            self.set(100, self.value(100) + self.value(108))
        if landed or self.value(36) >= self.value(132):
            if not scaled:
                self.set(108, 0)
            self.set(36, self.value(132))
            return 1
        if water and not self.value(4) & 1 and self.value(36) >= surface:
            self.set(4, self.value(4) | 1)
            previous[:3] = [
                signed(self.value(32) + displacement(96)),
                self.value(36),
                signed(self.value(40) + displacement(96 if scaled else 104)),
            ]
            self.emit("ripple", struct.pack("<4i", *previous), 30)
            if self.replacement is not None:
                previous = list(self.replacement)
            self.emit("splash", struct.pack("<4i", *previous), 1024)
        if any(signed(abs(self.value(offset))) > 0x1000000 for offset in (32, 36, 40)):
            self.set(108, 0)
            self.set(132, self.value(36))
            return -1
        return 0


def motion_case(
    machines,
    *,
    entry=None,
    position=(100, -300, 500, -777),
    velocity=(123, 17, -89, 32),
    state=1,
    floor=1000,
    flags=0,
    replies=((1000, 0),),
    hit=None,
    mutations=None,
    replacement=None,
    ticks=1,
    symbols=MAIN_SYMBOLS,
):
    entry = symbols["UpdateItemMotion"] if entry is None else entry
    memory = owned(
        (),
        (
            (SLOT - 8, 164),
            (symbols["TerrainCurrentNode"] - 8, 20),
            (NODE - 8, 48),
            (HIT - 8, 32),
        ),
    )
    patch(memory, OBJECT + 32, struct.pack("<4i", *position))
    patch(memory, OBJECT + 96, struct.pack("<4i", *velocity))
    word(memory, OBJECT + 4, flags)
    word(memory, OBJECT + 128, state)
    word(memory, OBJECT + 132, floor)
    word(memory, symbols["TerrainCurrentNode"], NODE)
    half(memory, NODE + 12, 0)
    half(memory, NODE + 28, 0x300)
    if hit is not None:
        patch(memory, HIT, struct.pack("<4i", *hit))
    expected = ExpectedMotion(memory, replies, hit, mutations, replacement, symbols)
    for machine in machines:
        machine.probes, machine.replies, machine.ray_hit = 0, replies, hit
        machine.mutations, machine.ripple_replacement = mutations or {}, replacement
        for address, data in memory.items():
            put(machine, address, bytes(data))
    for _ in range(ticks):
        result = expected.step(entry == symbols["UpdateItemScaledMotion"])
        run(machines, memory, entry, (OBJECT,), result & 0xFFFFFFFF, expected.events)
        expected.events.clear()


def motion_cases(machines, symbols=MAIN_SYMBOLS):
    cases = []
    for entry, state, (height, material), hit in itertools.product(
        (symbols["UpdateItemMotion"], symbols["UpdateItemScaledMotion"]),
        (-2147483648, -1, 0, 1, 500, 501, 4096, 2147483647),
        (
            (-2147483648, 0),
            (-300, 0),
            (1000, 0),
            (0, 0x200),
            (1000, 0x300),
            (1000, 0xF300),
        ),
        (None, (27, -19, 51, -63)),
    ):
        cases.append(
            dict(
                entry=entry,
                state=state,
                replies=((height, material), (2000, 0)),
                hit=hit,
            )
        )
    for entry, height, y, flags in itertools.product(
        (symbols["UpdateItemMotion"], symbols["UpdateItemScaledMotion"]),
        (-2147483648, 0, 20, 21, 1000),
        (-1, 0, 19, 20, 21),
        (0, 1, 0x80000000),
    ):
        cases.append(
            dict(
                entry=entry,
                state=4096,
                position=(10, y, 30, 77),
                velocity=(15, 0, -29, 0),
                replies=((0, 0x200), (height, 0)),
                flags=flags,
            )
        )
    for entry, axis, value in itertools.product(
        (symbols["UpdateItemMotion"], symbols["UpdateItemScaledMotion"]),
        range(3),
        (
            -2147483648,
            -2147483647,
            -0x1000001,
            -0x1000000,
            0x1000000,
            0x1000001,
            2147483647,
        ),
    ):
        xyz = [0, -100, 0, 17]
        xyz[axis] = value
        cases.append(
            dict(
                entry=entry,
                position=tuple(xyz),
                velocity=(0, 0, 0, 0),
                state=0,
                floor=2147483647,
                replies=((-2147483648, 0),),
            )
        )
    for entry, velocity in itertools.product(
        (symbols["UpdateItemMotion"], symbols["UpdateItemScaledMotion"]),
        (
            (-2147483648, 2147483647, 65535, 1),
            (32768, -32769, 65537, -2147483648),
            (-1, -1, -1, -1),
            (2147483647, 2147483647, 2147483647, 2147483647),
        ),
    ):
        cases.append(dict(entry=entry, state=4097, velocity=velocity))
    for entry in (symbols["UpdateItemMotion"], symbols["UpdateItemScaledMotion"]):
        for y in (-1, 0, 1):
            cases.append(
                dict(
                    entry=entry,
                    position=(1, y, 2, 3),
                    velocity=(0, 0, 0, 0),
                    state=4096,
                    floor=0,
                    replies=((-2147483648, 0),),
                )
            )
        cases.extend(
            (
                dict(
                    entry=entry,
                    state=501,
                    mutations={
                        "ray": [
                            (
                                symbols["TerrainCurrentNode"],
                                struct.pack("<I", NODE + 16),
                            )
                        ]
                    },
                ),
                dict(
                    entry=entry,
                    mutations={("terrain", 0): [(OBJECT + 128, struct.pack("<i", 0))]},
                ),
                dict(
                    entry=entry,
                    mutations={
                        ("terrain", 0): [
                            (OBJECT + 96, struct.pack("<4i", -100, 200, -300, 400))
                        ]
                    },
                ),
                dict(
                    entry=entry,
                    state=4096,
                    position=(5, 10, 15, 99),
                    velocity=(13, 0, -27, 0),
                    replies=((0, 0x200), (1000, 0)),
                    replacement=(-7, 9, -11, 13),
                ),
                dict(
                    entry=entry,
                    state=4096,
                    position=(5, 10, 15, 99),
                    velocity=(13, 0, -27, 0),
                    replies=((0, 0x200), (1000, 0)),
                    mutations={"ripple": [(OBJECT + 32, struct.pack("<i", 0x1000001))]},
                ),
                dict(
                    entry=entry,
                    ticks=60,
                    state=4096,
                    position=(0, -1000, 0, 7),
                    velocity=(50, 20, -70, 32),
                ),
                dict(
                    entry=entry,
                    ticks=40,
                    state=4096,
                    position=(0, -10, 0, 7),
                    velocity=(5, 3, -7, 0),
                    replies=((0, 0x200), (1000, 0)),
                ),
            )
        )
    for case in cases:
        try:
            motion_case(machines, symbols=symbols, **case)
        except Exception as error:
            raise ValueError(f"item motion case failed: {case}") from error
    return len(cases)


def drawing_case(
    machines,
    math,
    *,
    entry=None,
    item=1,
    rotation=(317, -511, 93, -1),
    change=None,
    alias=None,
    symbols=MAIN_SYMBOLS,
):
    entry = symbols["DrawItem"] if entry is None else entry
    model = MODEL_A if alias is None else SLOT + alias
    memory = owned(
        (),
        (
            (SLOT - 192, 512),
            (symbols["ItemModels"] - 8, 128),
            (MODEL_A - 8, 196),
            (MODEL_B - 8, 196),
            (symbols["ModelDrawMode"] - 8, 20),
        ),
    )
    half(memory, SLOT, item)
    patch(memory, OBJECT + 112, struct.pack("<4h", *rotation))
    if alias == -16:
        half(memory, SLOT + 28, 2)
    for index in range(-1, 28):
        word(
            memory,
            symbols["ItemModels"] + index * 4,
            model if index == item else MODEL_B,
        )
    for machine in machines:
        machine.mutations = change or {}
        for address, data in memory.items():
            put(machine, address, bytes(data))

    def selected():
        return number(
            memory, symbols["ItemModels"] + number(memory, SLOT, "<h") * 4, "<I"
        )

    patch(memory, selected() + 172, peek(memory, OBJECT + 112, 8))
    destination = selected() + 4
    for offset, size in (*((i, 16) for i in range(0, 80, 16)), (80, 8)):
        patch(memory, destination + offset, peek(memory, OBJECT + 8 + offset, size))
    word(memory, selected() + 4, 0)
    part = selected() + 92
    events = [
        (
            "update",
            part,
            peek(memory, part, 88),
            number(memory, symbols["ModelDrawMode"], "<h"),
        )
    ]
    for address, data in (change or {}).get("update", ()):
        patch(memory, address, data)
    put(math, PART, peek(memory, part, 88))
    math.call(
        symbols["RotMatrixYXZ"]
        if entry == symbols["DrawItemYXZ"]
        else symbols["RotMatrixZYX"],
        PART + 80,
        PART + 4,
    )
    patch(memory, part + 4, get(math, PART + 4, 32))
    word(memory, part, 0)
    model = selected()
    half(memory, symbols["ModelDrawMode"], 1)
    events.append(("model", model, peek(memory, model, 180), 1))
    for address, data in (change or {}).get("model", ()):
        patch(memory, address, data)
    run(machines, memory, entry, (SLOT,), 0, events)


def drawing_cases(machines, math, entry=None, symbols=MAIN_SYMBOLS):
    entry = symbols["DrawItem"] if entry is None else entry
    count = 0
    for item, rotation in itertools.product(
        (-1, 0, 1, 20, 27),
        (
            (0, 0, 0, 0),
            (317, -511, 93, -1),
            (-32768, 32767, -1, 0x1234),
            (4096, -4096, 16384, -32768),
        ),
    ):
        drawing_case(
            machines, math, symbols=symbols, entry=entry, item=item, rotation=rotation
        )
        count += 1
    for change in (
        {"update": [(symbols["ItemModels"] + 4, struct.pack("<I", MODEL_B))]},
        {"update": [(SLOT, struct.pack("<h", 2))]},
        {"update": [(MODEL_A + 172, struct.pack("<4h", 91, 93, 95, 97))]},
        {"model": [(SLOT, struct.pack("<h", 2))]},
    ):
        drawing_case(machines, math, symbols=symbols, entry=entry, change=change)
        count += 1
    for alias in (0, 16, -16, -172):
        drawing_case(
            machines,
            math,
            symbols=symbols,
            entry=entry,
            alias=alias,
            rotation=(2, -511, 93, -1),
        )
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before item-motion checks")
    routes, code = [], []
    for i, (entry, name, _) in enumerate(SOURCES):
        address = 0x801A0000 + i * 0x10000
        code.append(
            (address, compile_fixture(ROOT / f"src/game.exe/{name}.c", address))
        )
        routes.append((entry, address))
    machines = [
        MotionMachine(original),
        MotionMachine(rebuilt),
        MotionMachine(original, routes, code),
    ]
    print(
        f"Items: {motion_cases(machines)} motion and {drawing_cases(machines, ThinkingMachine(original))} model-drawing cases pass retail/rebuilt/independent C"
    )
    print(
        f"YXZ item drawing: {drawing_cases(machines, ThinkingMachine(original), DRAW_YXZ)} rotation/live-selection cases pass retail/rebuilt/independent C",
        flush=True,
    )


if __name__ == "__main__":
    main()
