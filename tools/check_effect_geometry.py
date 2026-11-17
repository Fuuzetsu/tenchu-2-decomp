#!/usr/bin/env python3
"""Check line trails, projected quads and actor-shadow geometry.

Uses the existing pool, transform and bounded SDK normalization fixtures.
Projection values and final submissions are explicit boundaries; no GPU or
ordinary-play validation is claimed.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_effect_pool import expect_unlink, patch, run, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_model_draw import ROT_TRANS_PERS
from check_point_effects import PointMachine, install_limit, transform_events
from check_point_effects import MAIN_SYMBOLS as POINT_SYMBOLS
from check_quad_effects import field
from check_sprite_spawns import half
from check_terrain_height import NORMAL, HeightMachine
from check_water_effects import construct, peek, prepare

LINE_CREATE, LINE_DRAW, LINE_PUSH = 0x8003FAC0, 0x8003FAFC, 0x8003FC50
QUAD_CREATE, QUAD_DRAW, ACTOR_SHADOW, SHADOW = (
    0x8003FCA8,
    0x8003FCEC,
    0x8003FDB8,
    0x8003FDDC,
)
LINE_SUBMIT, QUAD_SUBMIT, SHADOW_QUAD = 0x80043808, 0x80043A68, 0x800C5510
WORLD_LINE, WORLD_LINE_CODE = 0x80047438, 0x80180000
SOURCE, POINTS, ACTOR, MATH_INPUT, MATH_OUTPUT = (
    0x801A0008,
    0x801A0108,
    0x801C0008,
    0x801B0008,
    0x801B0028,
)

MAIN_SYMBOLS = {
    **POINT_SYMBOLS,
    "CreateLineTrail": LINE_CREATE,
    "DrawLineTrail": LINE_DRAW,
    "UpdateLineTrail": LINE_PUSH,
    "CreateProjectedQuadEffect": QUAD_CREATE,
    "DrawProjectedQuadEffect": QUAD_DRAW,
    "DrawActorShadow": ACTOR_SHADOW,
    "DrawFootShadow": SHADOW,
    "DrawGouraudLine": LINE_SUBMIT,
    "DrawTexturedQuad": QUAD_SUBMIT,
    "ActorShadowQuad": SHADOW_QUAD,
    "DrawWorldLine": WORLD_LINE,
    "RotTransPers": ROT_TRANS_PERS,
    "VectorNormalSS": NORMAL,
}


class GeometryMachine(PointMachine):
    normal = HeightMachine.normal

    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        normal = symbols["VectorNormalSS"]
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=normal, end=normal + 0xF0
        )
        self.geometry_entries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in (
                "VectorNormalSS",
                "RotTransPers",
                "DrawGouraudLine",
                "DrawTexturedQuad",
            )
        }
        for entry in self.geometry_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.shadow = False
        self.mutation = None

    def observe(self, cpu, address, size, data):
        if (
            self.pool_entries.get(address) == "memset"
            and cpu.reg_read(mips.UC_MIPS_REG_A2) == 8
        ):
            self.events.append(("clear_origin", cpu.reg_read(mips.UC_MIPS_REG_A1), 8))
        else:
            super().observe(cpu, address, size, data)

    def boundary(self, cpu, address, size, data):
        address = self.geometry_entries.get(
            address, self.point_entries.get(address, address)
        )
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address == self.symbols["VectorNormalSS"]:
            self.events.append(("normal", read(self, args[0], "<3h")))
            return
        if address == self.symbols["DrawGouraudLine"]:
            self.events.append(
                (
                    "line",
                    get(self, args[0] + 4, 3),
                    read(self, args[0] + 8, "<2h"),
                    get(self, args[0] + 12, 3),
                    read(self, args[0] + 16, "<2h"),
                    signed(args[1]),
                    signed(args[2]),
                )
            )
        elif address == self.symbols["DrawTexturedQuad"]:
            self.events.append(
                ("quad", get(self, args[0], 52), signed(args[1]), signed(args[2]))
            )
        elif address == self.symbols["RotTransPers"]:
            self.events.append(("project", read(self, args[0], "<3h")))
            xy, depth = self.projections[self.project_index]
            self.project_index += 1
            if not args[2] or not args[3]:
                raise ValueError("effect projection lost its perspective/flag outputs")
            put(self, args[1], struct.pack("<2h", *xy))
            put(self, args[2], struct.pack("<I", 0x12345678))
            put(self, args[3], struct.pack("<I", 0xFEDCBA98))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == self.symbols["RotTransPers3"] and self.shadow:
            self.events.append(
                ("triple", tuple(read(self, target, "<3h") for target in args[:3]))
            )
            extra = read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<4I")
            for target, xy in zip((args[3], *extra[:2]), self.triple_xy, strict=True):
                put(self, target, struct.pack("<2h", *xy))
            if not extra[2] or not extra[3]:
                raise ValueError(
                    "shadow triple projection lost optional output pointers"
                )
            put(self, extra[2], struct.pack("<I", 0x76543210))
            put(self, extra[3], struct.pack("<I", 0x89ABCDEF))
            if self.mutation:
                put(self, self.symbols["ActorShadowQuad"] + 4, self.mutation)
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.triple_depth & 0xFFFFFFFF)
        else:
            return super().boundary(cpu, address, size, data)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machines, count=0, symbols=MAIN_SYMBOLS):
    expected, active = prepare(machines, count, (0, 0, 0, 0), 1, symbols=symbols)
    for base, size in (
        (SOURCE - 8, 64),
        (POINTS - 8, 80),
        (ACTOR - 8, 0x180),
        (symbols["ActorShadowQuad"] - 8, 68),
    ):
        expected[base] = bytearray((i * 47 + 19) & 255 for i in range(size))
        for machine in machines:
            put(machine, base, bytes(expected[base]))
    for machine in machines:
        machine.project_index = 0
        machine.shadow = False
        machine.mutation = None
    return expected, active


class WorldLineMachine(GeometryMachine):
    def __init__(
        self, image, code=None, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()
    ):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.source = code is not None
        if code is not None:
            put(self, WORLD_LINE_CODE, code)
        if code is not None:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                self.boundary,
                begin=symbols["DrawWorldLine"],
                end=symbols["DrawWorldLine"],
            )

    def boundary(self, cpu, address, size, data):
        address = self.geometry_entries.get(
            address, self.point_entries.get(address, address)
        )
        if address == self.symbols["DrawWorldLine"]:
            if self.source:
                cpu.reg_write(mips.UC_MIPS_REG_PC, WORLD_LINE_CODE)
            return
        if address not in (
            self.symbols["RotTransPers3"],
            self.symbols["DrawGouraudLine"],
        ):
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address == self.symbols["RotTransPers3"]:
            self.events.append(
                ("triple", tuple(read(self, target, "<3h") for target in args[:3]))
            )
            extra = read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<4I")
            if args[0] != args[2] or extra[2:] != (0, 0):
                raise ValueError(
                    "world line changed repeated origin or optional outputs"
                )
            for target, xy in zip((args[3], *extra[:2]), self.triple_xy, strict=True):
                put(self, target, struct.pack("<2h", *xy))
            if self.changed_limit is not None:
                put(
                    self,
                    self.symbols["ModelDepthLimit"],
                    struct.pack("<i", self.changed_limit),
                )
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.triple_depth & 0xFFFFFFFF)
        else:
            self.events.append(
                (
                    "world_line",
                    get(self, args[0] + 4, 4),
                    read(self, args[0] + 8, "<2h"),
                    get(self, args[0] + 12, 4),
                    read(self, args[0] + 16, "<2h"),
                    signed(args[1]),
                    signed(args[2]),
                )
            )
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def check_world_lines(machines, symbols=MAIN_SYMBOLS):
    cases = []
    for depth, limit, xy in itertools.product(
        (-2147483648, -5, -4, -1, 0, 1, 3, 4, 4095, 4096, 4099, 4100, 2147483647),
        (-1, 0, 1024),
        (
            (0, 0),
            (-192, -152),
            (192, 152),
            (-193, 0),
            (193, 0),
            (0, -153),
            (0, 153),
            (-32768, 32767),
        ),
    ):
        cases.append((depth, limit, xy, 16, None))
    for offset, changed in itertools.product((0, 4, 16), (-1, 0, 1023, 1024, 1025)):
        cases.append((4096, 1024, (192, 152), offset, changed))
    colors = (0, 0xFFFFFFFF, 0x00AA5F7F, 0xAB123456)
    for i, (raw, limit, xy, offset, changed) in enumerate(cases):
        state, _ = setup(machines, symbols=symbols)
        patch(
            state,
            SOURCE,
            struct.pack(
                "<8i",
                -2147483648,
                2147483647,
                -65536,
                32768,
                2147483647,
                -2147483648,
                65535,
                -1,
            ),
            machines,
        )
        color = struct.pack("<I", colors[i % len(colors)])
        start = struct.unpack("<3i", peek(state, SOURCE, 12))
        end = struct.unpack("<3i", peek(state, SOURCE + offset, 12))
        delta = tuple(short(b - a) for a, b in zip(start, end, strict=True))
        events = transform_events(peek(state, SOURCE, 12), bytes(6), 0)
        events.append(("triple", ((0, 0, 0), delta, (0, 0, 0))))
        triple = ((32767, -32768), xy, (-321, 654))
        install_limit(machines, state, limit, symbols=symbols)
        if changed is not None:
            word(state, symbols["ModelDepthLimit"], changed)
        depth = raw >> 2
        if (
            depth != 0
            and depth <= (limit if changed is None else changed)
            and abs(xy[0]) <= 192
            and abs(xy[1]) <= 152
        ):
            events.append(("world_line", color, triple[0], color, xy, 5, depth))
        for machine in machines:
            machine.triple_xy, machine.triple_depth = triple, raw
            machine.changed_limit = changed
        run(
            machines,
            state,
            symbols["DrawWorldLine"],
            (SOURCE, SOURCE + offset, colors[i % len(colors)]),
            events=events,
        )
    return len(cases)


def check_construction(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for entry, priority, handler in (
        (symbols["CreateLineTrail"], 3, 3),
        (symbols["CreateProjectedQuadEffect"], 7, 8),
    ):
        for initial in (0, 61, 62):
            expected, active = setup(machines, initial, symbols=symbols)
            events = []
            record = construct(
                expected, active, priority, handler, events, symbols=symbols
            )
            run(machines, expected, entry, result=record + 12, events=events)
            count += 1
    return count


def line_events(expected, active, record, symbols=MAIN_SYMBOLS):
    data = record + 12
    colors = list(peek(expected, data + 0xC0, 3))
    steps = struct.unpack("<3h", peek(expected, data + 0xC4, 6))
    blend, finished, amount = struct.unpack("<3h", peek(expected, data + 0xCC, 6))
    events = []
    for i in range(max(0, amount - 1)):
        following = [
            max(0, min(255, value + step))
            for value, step in zip(colors, steps, strict=True)
        ]
        events.append(
            (
                "line",
                bytes(colors),
                struct.unpack("<2h", peek(expected, data + i * 4, 4)),
                bytes(following),
                struct.unpack("<2h", peek(expected, data + (i + 1) * 4, 4)),
                blend,
                1,
            )
        )
        colors = following
    if finished:
        expect_unlink(expected, active, record, len(active) - 1, symbols=symbols)
        events.append(("remove", record))
    return events


def check_lines(machines, symbols=MAIN_SYMBOLS):
    samples = draws = 0
    for amount, source_kind in itertools.product(
        (-1, 0, 1, 46, 47, 48, 52), ("external", "unaligned", "overlap", "stop")
    ):
        expected, active = setup(machines, 1, symbols=symbols)
        data = active[0] + 12
        half(expected, data + 0xD0, amount)
        for machine in machines:
            put(machine, data + 0xD0, struct.pack("<h", amount))
        source = {
            "external": SOURCE,
            "unaligned": SOURCE + 1,
            "overlap": data + 4,
            "stop": 0,
        }[source_kind]
        if source:
            patch(expected, data + amount * 4, peek(expected, source, 4))
            current = field(expected, data + 0xD0)
            if current < 47:
                half(expected, data + 0xD0, current + 1)
        else:
            half(expected, data + 0xCE, 1)
        run(
            machines,
            expected,
            symbols["UpdateLineTrail"],
            (data, source),
            result=field(expected, data + 0xD0) & 0xFFFFFFFF,
        )
        samples += 1
    for amount, finished, steps in itertools.product(
        (-32768, -1, 0, 1, 2, 47, 48, 49),
        (0, 1, -1),
        ((0, 0, 0), (-32768, 32767, -1), (17, -19, 257)),
    ):
        expected, active = setup(machines, 3, symbols=symbols)
        record = active[1]
        data = record + 12
        patch(expected, data + 0xC0, bytes((5, 128, 250, 0x71)), machines)
        patch(expected, data + 0xC4, struct.pack("<3h", *steps), machines)
        patch(expected, data + 0xCC, struct.pack("<3h", -3, finished, amount), machines)
        events = line_events(expected, active, record, symbols)
        run(machines, expected, symbols["DrawLineTrail"], (record,), events=events)
        draws += 1
    return samples, draws


def projected_events(expected, record, projections):
    data = record + 12
    parent = field(expected, data + 0x88, "<I")
    blend = field(expected, data + 0x8C)
    depths = [depth for _, depth in projections]
    events = [("clear_origin", 0, 8)]
    for i, (xy, _) in enumerate(projections):
        events += transform_events(
            peek(expected, field(expected, data + i * 4, "<I"), 12), bytes(6), parent
        )
        events.append(("project", (0, 0, 0)))
        patch(expected, data + 0x54 + 8 + i * 12, struct.pack("<2h", *xy))
    events.append(
        ("quad", peek(expected, data + 0x54, 52), signed(sum(depths)) >> 4, blend)
    )
    return events


def check_projected(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for parent, blend, depths in itertools.product(
        (0, 0x801D0100),
        (-32768, 0, 1, 32767),
        ((4, 8, 12, 16), (0, -1, -4, -2147483648), (2147483647,) * 4),
    ):
        expected, active = setup(machines, 1, symbols=symbols)
        record = active[0]
        data = record + 12
        patch(
            expected,
            data,
            struct.pack("<4I", *(POINTS + i * 16 for i in range(4))),
            machines,
        )
        word(expected, data + 0x88, parent, machines)
        patch(expected, data + 0x8C, struct.pack("<h", blend), machines)
        projections = [
            ((short(i * 8192 - 32768), short(32767 - i * 53)), depth)
            for i, depth in enumerate(depths)
        ]
        events = projected_events(expected, record, projections)
        for machine in machines:
            machine.projections = projections
        run(
            machines,
            expected,
            symbols["DrawProjectedQuadEffect"],
            (record,),
            events=events,
        )
        count += 1
    return count


def shadow_geometry(feet, width, math_machine, symbols=MAIN_SYMBOLS):
    first, second = feet
    heights = [max(foot[1], foot[3]) for foot in feet]
    position = (
        signed(first[0] + second[0]) >> 1,
        signed(sum(heights)) >> 1,
        signed(first[2] + second[2]) >> 1,
    )
    along = tuple(
        short(signed(delta * 3) >> 2)
        for delta in (
            signed(second[0] - first[0]),
            signed(heights[1] - heights[0]),
            signed(second[2] - first[2]),
        )
    )
    if abs(along[1]) > 1024:
        return None
    put(math_machine, MATH_INPUT, struct.pack("<4h", *along, 0))
    squared = math_machine.call(symbols["VectorNormalSS"], MATH_INPUT, MATH_OUTPUT)
    normal = read(math_machine, MATH_OUTPUT, "<3h")
    scaled = tuple(short((component * width) >> 12) for component in normal)
    original = along
    if squared < width * width:
        along = scaled
    across = (short(-scaled[2] >> 1), 0, scaled[0] >> 1)

    def negative(vector):
        return tuple(short(-component) for component in vector)

    return position, original, (negative(along), negative(across), across, along)


def check_shadows(machines, math_machine, symbols=MAIN_SYMBOLS):
    cases = 0
    feet_cases = [
        ((0, 0, 0, -2147483648), (x, y, z, floor))
        for x, y, z, floor in (
            (0, 0, 0, -1),
            (128, 0, 256, -1),
            (10, -100, -20, 50),
            (512, 1365, -512, 0),
            (512, 1366, -512, 0),
            (512, 1367, -512, 0),
            (50000, -1367, -50000, -2000),
            (2147483647, -2147483648, -2147483648, -1),
        )
    ]
    feet_cases.append(
        (
            (2147483647, 2147483647, -2147483648, 0),
            (2147483647, 2147483647, 2147483647, 0),
        )
    )
    samples = (
        ((0, 0), 0),
        ((-192, -152), 4),
        ((192, 152), 400),
        ((193, 0), 4),
        ((0, -153), 4),
        ((0, 0), -1),
    )
    for feet, width, projection, limit in itertools.product(
        feet_cases, (-32768, -1, 0, 1, 512, 32767), samples, (-1, 100)
    ):
        expected, _ = setup(machines, symbols=symbols)
        patch(expected, ACTOR + 0x120, struct.pack("<8i", *feet[0], *feet[1]), machines)
        patch(expected, ACTOR + 12, struct.pack("<h", width), machines)
        install_limit(machines, expected, limit, symbols=symbols)
        geometry = shadow_geometry(feet, width, math_machine, symbols=symbols)
        triple = ((-32768, 32767), (12, -34), (-512, 511))
        raw_triple = -2147483648 if cases % 2 else 2147483647
        mutation = b"\x12\x34\x56" if cases % 3 == 0 else None
        events = []
        if geometry:
            position, original, corners = geometry
            events.append(("normal", original))
            events += transform_events(struct.pack("<3i", *position), bytes(6), 0)
            events.append(("project", corners[3]))
            xy, raw = projection
            depth = signed(raw) >> 2
            if (
                depth != 0
                and depth <= limit
                and abs(xy[0]) <= 192
                and abs(xy[1]) <= 152
            ):
                events.append(("triple", (corners[1], corners[2], corners[0])))
                if mutation:
                    patch(expected, symbols["ActorShadowQuad"] + 4, mutation)
                quad = bytearray(peek(expected, symbols["ActorShadowQuad"], 52))
                for i, point in enumerate((triple[2], triple[0], triple[1], xy)):
                    struct.pack_into("<2h", quad, 8 + i * 12, *point)
                events.append(
                    ("quad", bytes(quad), signed(depth + (raw_triple >> 2)) >> 1, 1)
                )
        for machine in machines:
            machine.shadow = True
            machine.projections = [projection]
            machine.triple_xy = triple
            machine.triple_depth = raw_triple
            machine.mutation = mutation
        entry, args = (
            (symbols["DrawActorShadow"], (ACTOR,))
            if cases % 2
            else (symbols["DrawFootShadow"], (ACTOR + 0x120, width))
        )
        run(machines, expected, entry, args, events=events)
        cases += 1
    return cases


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before geometry checks")
    machines = [GeometryMachine(original), GeometryMachine(rebuilt)]
    constructors = check_construction(machines)
    samples, lines = check_lines(machines)
    quads = check_projected(machines)
    shadows = check_shadows(machines, GeometryMachine(original))
    print(
        f"Effect geometry: {constructors} constructors, {samples} line samples, {lines} line draws, {quads} projected quads and {shadows} shadow cases pass"
    )
    code = compile_fixture(ROOT / "src/game.exe/world_line.c", WORLD_LINE_CODE)
    world_lines = [
        WorldLineMachine(original),
        WorldLineMachine(rebuilt),
        WorldLineMachine(original, code),
    ]
    print(
        f"World lines: {check_world_lines(world_lines)} narrowed/overlapping segment, "
        "projection/culling/color and live-limit cases pass retail/rebuilt/independent C; "
        "transform executes, projection and submission supplied",
        flush=True,
    )


if __name__ == "__main__":
    main()
