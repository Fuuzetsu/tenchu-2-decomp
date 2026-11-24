#!/usr/bin/env python3
"""Check handwritten face packets, OT links and subdivision on synthetic models.

Only NCLIP and AVSZ3 are implemented at the COP2 boundary. The latter uses
retail SDK startup's ZSF3=0x155. All packet arithmetic/stores run normally.
No rasterization, DMA timing or ordinary-play result is claimed.
"""

import hashlib
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, Machine, short, signed
from check_graphics import get, put

DRAW = 0x80018E6C
END = 0x8001A534
HEADER = 0x80110000
FACES = 0x80111000
VERTICES = 0x80112000
COLORS = 0x80114000
PACKETS = 0x80120000
OT = 0x80130000
ORG = 0x80140000
WORK_BASE = 0x800CEFF0
CURRENT_OT = 0x8008EA9C
CURRENT_COLORS = 0x8008EAA8
VERTEX_BUFFER = 0x8008E4EC
MODE = 0x8008E4F0
BIAS = 0x8008E4F2
LIMIT = 0x8008EA98
SYMBOLS = {
    "DrawModelFaces": DRAW,
    "SdkWorkBase": WORK_BASE,
    "CurrentOrderingTable": CURRENT_OT,
    "CurrentModelColors": CURRENT_COLORS,
    "ModelVertexBuffer": VERTEX_BUFFER,
    "ModelDrawMode": MODE,
    "ModelOrderingBias": BIAS,
    "ModelDepthLimit": LIMIT,
}
PACKET_SIZE = 4096
OT_WORDS = 4096
PALETTE = [
    0x71000000 | ((i * 17 & 255) << 16) | ((i * 13 & 255) << 8) | (i * 7 & 255)
    for i in range(256)
]


def area(points):
    (x0, y0), (x1, y1), (x2, y2) = points[:3]
    return signed(x0 * (y1 - y2) + x1 * (y2 - y0) + x2 * (y0 - y1))


def triangle_depth(depths):
    return min(65535, max(0, (sum(depths) * 341) >> 12)) >> 2


class FaceMachine(Machine):
    def __init__(self, image, *, symbols=SYMBOLS, **kwargs):
        super().__init__(image, **kwargs)
        self.registers = [0] * 32
        self.commands = []
        entry = symbols["DrawModelFaces"]
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.cop2, begin=entry, end=entry + END - DRAW - 4
        )

    def cop2(self, cpu, address, size, data):
        instruction = struct.unpack("<I", get(self, address, 4))[0]
        opcode = instruction >> 26
        rt, rd, rs = (
            (instruction >> 16) & 31,
            (instruction >> 11) & 31,
            (instruction >> 21) & 31,
        )
        if opcode == 0x32:
            source = (
                cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            ) & 0xFFFFFFFF
            self.registers[rt] = struct.unpack("<I", get(self, source, 4))[0]
        elif opcode == 0x12:
            if rs == 4:
                self.registers[rd] = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            elif rs == 0:
                cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.registers[rd])
            elif instruction == 0x4B400006:
                points = [(short(v), short(v >> 16)) for v in self.registers[12:15]]
                self.registers[24] = area(points) & 0xFFFFFFFF
                self.commands.append(("nclip", points))
            elif instruction == 0x4B58002D:
                depths = [v & 65535 for v in self.registers[17:20]]
                self.registers[7] = min(65535, max(0, (sum(depths) * 341) >> 12))
                self.commands.append(("avsz3", depths))
            else:
                raise ValueError(f"unsupported face COP2 instruction {instruction:#x}")
        else:
            return
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)


class Packets:
    """Semantic packet construction, retaining untouched bytes and OT contents."""

    def __init__(self, before, ordering, cursor, palette=PALETTE):
        self.data = bytearray(before)
        self.ordering = bytearray(ordering)
        self.cursor = cursor
        self.commands = []
        self.palette = palette

    def word(self, offset, value):
        struct.pack_into("<I", self.data, offset, value & 0xFFFFFFFF)

    def half(self, offset, value):
        struct.pack_into("<H", self.data, offset, value & 65535)

    def xy(self, offset, point):
        struct.pack_into("<2h", self.data, offset, *map(short, point))

    def link(self, offsets, words, bucket):
        at = 16 + bucket * 4
        previous = struct.unpack_from("<I", self.ordering, at)[0] & 0xFFFFFF
        struct.pack_into("<I", self.ordering, at, (PACKETS + offsets[0]) & 0xFFFFFF)
        for index, offset in enumerate(offsets):
            next_link = (
                PACKETS + offsets[index + 1] if index + 1 < len(offsets) else previous
            )
            self.word(offset, ((next_link & 0xFFFFFF) | (words[index] << 24)))

    def textured(self, offset, points, uv, colors, palette, page, code):
        self.half(offset + 14, palette)
        self.half(offset + 26, page)
        for index, (point, texel, color) in enumerate(zip(points, uv, colors)):
            self.word(offset + 4 + index * 12, color)
            self.xy(offset + 8 + index * 12, point)
            self.data[offset + 12 + index * 12 : offset + 14 + index * 12] = bytes(
                texel
            )
        self.data[offset + 7] = code

    def subdivide(self, points, uv, colors, shades, palette, page, bucket):
        count = len(points)
        edges = (
            ((0, 1), (1, 2), (0, 2)) if count == 3 else ((0, 1), (1, 3), (2, 3), (0, 2))
        )
        center = (
            tuple(sum(p[axis] for p in points) >> 2 for axis in range(2))
            if count == 4
            else None
        )
        expanded_points, expanded_uv, expanded_colors = (
            list(points),
            list(uv),
            list(colors),
        )
        for a, b in edges:
            midpoint = tuple(
                (points[a][axis] + points[b][axis]) >> 1 for axis in range(2)
            )
            if center is not None:
                midpoint = tuple(
                    value + (value > origin) - (value < origin)
                    for value, origin in zip(midpoint, center)
                )
            expanded_points.append(midpoint)
            expanded_uv.append(
                tuple((uv[a][axis] + uv[b][axis]) >> 1 for axis in range(2))
            )
            expanded_colors.append(self.palette[(shades[a] + shades[b]) >> 1])
        if count == 3:
            topology = ((0, 3, 5), (3, 1, 4), (5, 4, 2), (3, 4, 5))
        else:
            expanded_points.append(center)
            expanded_uv.append(
                tuple(sum(p[axis] for p in uv) >> 2 for axis in range(2))
            )
            expanded_colors.append(self.palette[sum(shades) >> 2])
            topology = ((0, 4, 7, 8), (4, 1, 8, 5), (7, 8, 2, 6), (8, 5, 6, 3))
        stride = 40 if count == 3 else 52
        offsets = [self.cursor + i * stride for i in range(4)]
        for offset, indices in zip(offsets, topology):
            self.textured(
                offset,
                [expanded_points[i] for i in indices],
                [expanded_uv[i] for i in indices],
                [expanded_colors[i] for i in indices],
                palette,
                page,
                0x34 if count == 3 else 0x3C,
            )
        self.link(offsets, [9 if count == 3 else 12] * 4, bucket)
        self.cursor += stride * 4

    def face(self, face, vertices, mode, limit, bias):
        count = 3 if face["offsets"][3] < 0 else 4
        corners = [vertices[offset // 8] for offset in face["offsets"][:count]]
        common = 65535
        for vertex in corners:
            common &= vertex[3]
        if common:
            return
        points = [vertex[:2] for vertex in corners]
        self.commands.append(("nclip", points[:3]))
        if area(points) <= 0:
            return
        depths = [vertex[2] for vertex in corners]
        mode &= 15
        if mode > 6:
            raise ValueError("nonempty unsupported mode has no renderer handler")
        if mode in (0, 1, 4, 5, 6):
            depth = triangle_depth(depths) if count == 3 else sum(depths) >> 6
            if count == 3:
                self.commands.append(("avsz3", depths))
        else:
            depth = max(depths) >> 4
        shades, uv = face["shades"][:count], face["uv"][:count]
        palette, page = face["palette"], face["page"]
        colors = [self.palette[index] for index in shades]
        start = self.cursor
        stride = 40 if count == 3 else 52
        code = 0x34 if count == 3 else 0x3C
        if mode == 6:
            order = (0, 1, 2, 0) if count == 3 else (0, 1, 3, 2)
            for index, vertex in enumerate(order):
                self.word(start + 4 + index * 8, colors[vertex])
                self.xy(start + 8 + index * 8, points[vertex])
            self.data[start + 7] = 0x5C
            self.word(start + 36, 0x55555555)
            if count == 3:
                self.link([start], [9], depth + bias)
                self.cursor += 40
            else:
                for index, vertex in enumerate((0, 2)):
                    self.word(start + 44 + index * 8, colors[vertex])
                    self.xy(start + 48 + index * 8, points[vertex])
                self.data[start + 47] = 0x50
                self.link([start, start + 40], [9, 4], depth + bias)
                self.cursor += 60
            return
        two_pass = mode == 2 and not page & 0x8000
        fog_base = signed(limit - 256)
        special_fog = mode in (2, 3) and not (
            depth > 400 and signed(depth - fog_base) <= 0
        )
        faded = (mode == 1 and signed(depth - fog_base) > 0) or special_fog
        if faded:
            deltas = [max(0, signed((z >> 4) - fog_base)) for z in depths]
            colors = [
                self.palette[max(0, shade - delta)]
                for shade, delta in zip(shades, deltas)
            ]
            if special_fog:
                for index, delta in enumerate(deltas):
                    self.word(
                        start + stride + 4 + index * 8,
                        self.palette[max(0, 255 - delta)],
                    )
        if mode == 0 or (mode in (4, 5) and count == 3):
            code |= 2 if page & 0x60 else 0
        elif mode in (4, 5):
            depth = 2046
        if special_fog and depth < 400:
            self.subdivide(points, uv, colors, shades, palette, page, depth + bias)
            return
        if special_fog and two_pass:
            code |= 2
        self.textured(start, points, uv, colors, palette, page, code)
        if special_fog and two_pass:
            fog_at = start + stride
            for index, point in enumerate(points):
                self.xy(fog_at + 8 + index * 8, point)
            self.data[fog_at + 7] = 0x32 if count == 3 else 0x3A
            command_at = fog_at + 36
            self.word(command_at + 4, 0xE1000640)
            self.link(
                [command_at, fog_at, start],
                [1, 6 if count == 3 else 8, 9 if count == 3 else 12],
                depth + bias,
            )
            self.cursor = command_at + 8
        else:
            self.link([start], [9 if count == 3 else 12], depth + bias)
            self.cursor += stride


def face_data(offsets=(0, 8, 16, -1), page=0x61, shades=(7, 113, 255, 41)):
    return dict(
        offsets=offsets,
        page=page,
        palette=0x52AB,
        shades=shades,
        uv=((11, 233), (244, 7), (53, 199), (200, 128)),
    )


def encode_face(face):
    return struct.pack(
        "<2H8B8B4h",
        face["palette"],
        face["page"],
        *sum(face["uv"], ()),
        *sum(((value, 0xA5 + i) for i, value in enumerate(face["shades"])), ()),
        *face["offsets"],
    )


def check(machines, symbols=SYMBOLS):
    cases = []
    for count in (3, 4):
        offsets = (0, 8, 16, -1 if count == 3 else 24)
        for mode in range(7):
            for level in (399, 400, 401, 744, 745, 999, 1000):
                vertices = [
                    (-51, -39, level * 16, 0),
                    (52, -37, level * 16 - 7, 0),
                    (-49, 40, level * 16 + 3, 0),
                    (50, 42, level * 16, 0),
                ]
                cases.append((mode, 1000, -1, [face_data(offsets)], vertices, None))
            for page in (0, 0x20, 0x40, 0x60, 0x8000, 0x8060):
                vertices = [
                    (-51, -39, 15000, 0),
                    (52, -37, 16000, 0),
                    (-49, 40, 17000, 0),
                    (50, 42, 15999, 0),
                ]
                cases.append(
                    (mode | 0xC000, 1000, 1, [face_data(offsets, page)], vertices, None)
                )
    for flags in ((4, 4, 4, 4), (2, 4, 8, 16), (0xFFFF, 0, 0, 0), (4, 4, 4, 0)):
        for offsets in ((0, 8, 16, -32768), (0, 8, 16, 24)):
            vertices = [
                (x, y, 6400, flag)
                for (x, y), flag in zip(
                    ((-50, -40), (50, -40), (-50, 40), (50, 40)), flags
                )
            ]
            cases.append((2, 1000, 0, [face_data(offsets)], vertices, None))
    for points in (
        ((0, 0), (1, 1), (2, 2), (3, 3)),
        ((0, 0), (0, 10), (10, 0), (10, 10)),
        ((-32768, -32768), (32767, -32768), (-32768, 32767), (32767, 32767)),
    ):
        for mode in range(7):
            cases.append(
                (
                    mode,
                    1000,
                    0,
                    [face_data()],
                    [(x, y, 16000, 0) for x, y in points],
                    None,
                )
            )
    vertices = [
        (-50, -40, 6000, 0),
        (50, -40, 6000, 0),
        (-50, 40, 6000, 0),
        (50, 40, 6000, 0),
    ]
    for mode in range(16):
        for count in (-32768, -1, 0):
            cases.append((mode, 1000, 0, [face_data()], vertices, count))
    rng = random.Random(0x18E6C)
    for mode in range(7):
        for _ in range(8):
            vertices = [
                (-53, -41, rng.randrange(1, 32768), 0),
                (54, -39, rng.randrange(1, 32768), 0),
                (-51, 42, rng.randrange(1, 32768), 0),
                (52, 44, rng.randrange(1, 32768), 0),
            ]
            faces = [
                face_data(
                    (0, 8, 16, rng.choice((-1, 24))),
                    rng.choice((0x61, 0x8061)),
                    tuple(rng.randrange(256) for _ in range(4)),
                )
                for _ in range(5)
            ]
            cases.append(
                (
                    mode,
                    rng.choice((0, 256, 500, 1000, 4095)),
                    rng.choice((-1, 0, 1)),
                    faces,
                    vertices,
                    None,
                )
            )
    for case_index, (mode, limit, bias, faces, vertices, count) in enumerate(cases):
        encoded = b"".join(map(encode_face, faces))
        header = struct.pack(
            "<I4hI",
            0xA0000000,
            -32768,
            1,
            len(vertices),
            len(faces) if count is None else count,
            FACES,
        )
        points = b"".join(struct.pack("<2h2H", *vertex) for vertex in vertices)
        palette = struct.pack("<256I", *PALETTE)
        descriptor = struct.pack("<5I", 11, ORG, 0, 0, ORG + 8192 - 4)
        before = bytes((i * 29 + 17) & 255 for i in range(PACKET_SIZE))
        ordering = struct.pack(
            "<" + "I" * (OT_WORDS + 8),
            *((ORG + (i - 5) * 4) & 0xFFFFFF for i in range(OT_WORDS + 8)),
        )
        cursor = 4 * (case_index % 3)
        expected = Packets(before, ordering, cursor)
        if count is None:
            for face in faces:
                expected.face(face, vertices, mode, limit, bias)
        inputs = (
            (HEADER, header),
            (FACES, encoded),
            (VERTICES, points),
            (COLORS, palette),
            (OT, descriptor),
        )
        for machine in machines:
            for address, data in inputs:
                put(machine, address - 8, b"\x69" * 8 + data + b"\x96" * 8)
            put(machine, PACKETS - 8, b"\x69" * 8 + before + b"\x96" * 8)
            put(machine, ORG - 16, ordering)
            for address, value in (
                (symbols["SdkWorkBase"], PACKETS + cursor),
                (symbols["CurrentOrderingTable"], OT),
                (symbols["CurrentModelColors"], COLORS),
                (symbols["ModelVertexBuffer"], VERTICES),
                (symbols["ModelDepthLimit"], limit),
            ):
                put(machine, address, struct.pack("<I", value & 0xFFFFFFFF))
            put(machine, symbols["ModelDrawMode"], struct.pack("<H", mode))
            put(machine, symbols["ModelOrderingBias"], struct.pack("<h", bias))
            saved = [0x31570000 + i * 37 for i in range(8)]
            for i, value in enumerate(saved):
                machine.cpu.reg_write(mips.UC_MIPS_REG_S0 + i, value)
            machine.cpu.reg_write(mips.UC_MIPS_REG_FP, 0x71717171)
            machine.commands.clear()
            machine.call(symbols["DrawModelFaces"], HEADER)
            actual = get(machine, PACKETS, PACKET_SIZE)
            if actual != expected.data:
                offset = next(
                    i for i, (a, b) in enumerate(zip(actual, expected.data)) if a != b
                )
                raise ValueError(
                    f"face packet mismatch at byte {offset:#x}, case {case_index}: {mode, limit, bias, count}, {faces}, {vertices}; actual {actual[offset : offset + 8].hex()}, expected {expected.data[offset : offset + 8].hex()}"
                )
            if (
                get(machine, symbols["SdkWorkBase"], 4)
                != struct.pack("<I", PACKETS + expected.cursor)
                or get(machine, ORG - 16, len(ordering)) != expected.ordering
                or machine.commands != expected.commands
                or get(machine, PACKETS - 8, 8) != b"\x69" * 8
                or get(machine, PACKETS + PACKET_SIZE, 8) != b"\x96" * 8
            ):
                raise ValueError(
                    f"face cursor/OT/command/guard mismatch: case {case_index}"
                )
            for address, data in inputs:
                if (
                    get(machine, address - 8, len(data) + 16)
                    != b"\x69" * 8 + data + b"\x96" * 8
                ):
                    raise ValueError(f"face input/guard changed: {address:#x}")
            if (
                [machine.cpu.reg_read(mips.UC_MIPS_REG_S0 + i) for i in range(8)]
                != saved
                or machine.cpu.reg_read(mips.UC_MIPS_REG_FP) != 0x71717171
                or machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
            ):
                raise ValueError("face renderer did not restore saved state")
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before face checks")
    count = check([FaceMachine(original), FaceMachine(rebuilt)])
    print(
        f"Model faces: {count} complete packet/ordering/subdivision cases pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    main()
