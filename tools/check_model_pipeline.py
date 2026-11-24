#!/usr/bin/env python3
"""Check shared handwritten projection, packets and spline source in either image.

Runs retail, rebuilt and independently relocated source. Carried projection/face
calls share actual output buffers, packet cursors and ordering chains, in RAM and
scratchpad. H/RTPT, NCLIP/AVSZ3 and spline MVMVA retain the existing bounded
fixtures; GPU rasterization, timing and ordinary play are not established.
"""

import argparse
import hashlib
import json
import re
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_geometry import ROOT, SOURCE_ARENA
from check_graphics import get, put
import check_model_faces as faces
import check_model_vertices as vertices
from check_motion import MotionMachine, check_evaluator

ENTRIES = (
    "ProjectModelVertices",
    "ProjectModelVerticesSoftware",
    "ProjectModelVerticesClamped",
    "DrawModelFaces",
    "EvaluateSpline",
)
PART, MATRIX, INPUT = 0x80116000, 0x80117000, 0x80118000
SAVED = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]


class CheckedCalls:
    def call(self, address, *args, **kwargs):
        saved = [self.cpu.reg_read(register) for register in SAVED]
        result = super().call(address, *args, **kwargs)
        if (
            [self.cpu.reg_read(register) for register in SAVED] != saved
            or self.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
            or self.cpu.reg_read(mips.UC_MIPS_REG_GP) != self.gp
        ):
            raise ValueError(f"rendering/spline returning ABI differs at {address:#x}")
        return result


class RenderMachine(CheckedCalls, faces.FaceMachine):
    pass


class SplineMachine(CheckedCalls, MotionMachine):
    pass


def independent_source(target, symbols):
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    sources, relocated, address = [], dict(symbols), SOURCE_ARENA
    for name in ENTRIES:
        unit = next(unit for unit in units if unit.get("functions") == [name])
        if unit.get("kind") != "asm":
            raise ValueError(f"handwritten source classification changed: {name}")
        code = compile_fixture(
            ROOT / unit["source"], address, target=target, kind="asm"
        )
        if len(code) != unit["size"]:
            raise ValueError(f"independent handwritten extent changed: {name}")
        sources.append((address, code))
        relocated[name] = address
        address = (address + len(code) + 15) & ~15
    return sources, relocated


def guarded(machine, address, data):
    put(machine, address - 8, b"\x69" * 8 + data + b"\x96" * 8)


def expect_guarded(machine, address, data):
    if get(machine, address - 8, len(data) + 16) != b"\x69" * 8 + data + b"\x96" * 8:
        raise ValueError(f"projected-face input/output guard differs at {address:#x}")


def check_pipeline(machine, symbols):
    """Carry each projector's output through both face shapes and seven modes."""
    owned_faces = [faces.face_data(), faces.face_data((0, 8, 16, 24))]
    encoded = b"".join(map(faces.encode_face, owned_faces))
    header = struct.pack("<I4hI", 0xA0000000, -1, 1, 4, 2, faces.FACES)
    palette = struct.pack("<256I", *faces.PALETTE)
    descriptor = struct.pack("<5I", 11, faces.ORG, 0, 0, faces.ORG + 8192 - 4)
    points = [(-3, -2, 0, 0), (3, -2, 0, 1), (-3, 2, 0, 2), (3, 2, 0, 3)]
    points += [(0, 0, 0, 4 + i) for i in range(5)]
    inputs = b"".join(struct.pack("<4h", *point) for point in points)
    part = struct.pack("<4hII", 0, 0, 0, -1, 4, INPUT)
    immutable = (
        (faces.HEADER, header),
        (faces.FACES, encoded),
        (faces.COLORS, palette),
        (faces.OT, descriptor),
        (PART, part),
        (INPUT, inputs),
    )
    count = 0
    for output in (0x80119008, 0x1F800008):
        for mode in range(7):
            before = bytes((i * 29 + 17) & 255 for i in range(faces.PACKET_SIZE))
            ordering = struct.pack(
                "<" + "I" * (faces.OT_WORDS + 8),
                *(
                    (faces.ORG + (i - 5) * 4) & 0xFFFFFF
                    for i in range(faces.OT_WORDS + 8)
                ),
            )
            expected = faces.Packets(before, ordering, 4)
            for address, data in immutable:
                guarded(machine, address, data)
            guarded(machine, faces.PACKETS, before)
            put(machine, faces.ORG - 16, ordering)
            for name, value in (
                ("ModelVertexBuffer", output),
                ("ModelDepthLimit", 1000),
                ("CurrentOrderingTable", faces.OT),
                ("CurrentModelColors", faces.COLORS),
                ("SdkWorkBase", faces.PACKETS + expected.cursor),
            ):
                put(machine, symbols[name], struct.pack("<I", value))
            bias = -1 if mode == 5 else 0
            put(machine, symbols["ModelDrawMode"], struct.pack("<H", mode))
            put(machine, symbols["ModelOrderingBias"], struct.pack("<h", bias))
            machine.commands.clear()
            for level in (0, 399, 400, 744, 745, 999, 1000):
                if mode == 5:
                    entry = symbols["ProjectModelVerticesSoftware"]
                    translation = (0, 0, level * 16)
                    matrix = struct.pack("<9h2x3i", *vertices.IDENTITY, *translation)
                    guarded(machine, MATRIX, matrix)
                    projected = b"".join(
                        vertices.project(
                            point, vertices.IDENTITY, translation, 256, 1000
                        )[0]
                        for point in points[:5]
                    )
                    guarded(machine, output, b"\xa5" * len(projected))
                    with vertices.projection_distance(
                        machine, 256, entry=entry
                    ) as reads:
                        machine.call(entry, PART, MATRIX)
                    assert reads == ([256] * 5 if level else [])
                    expect_guarded(machine, MATRIX, matrix)
                else:
                    clamped = mode in (2, 3)
                    name = (
                        "ProjectModelVerticesClamped"
                        if clamped
                        else "ProjectModelVertices"
                    )
                    entry = symbols[name]
                    transformed = [
                        (x, y, level * 16)
                        for x, y in (
                            (-51, -39),
                            (52, -37),
                            (-49, 40),
                            (50, 42),
                            (0, 0),
                            (1, 1),
                        )
                    ]
                    responses = [transformed[:3], transformed[3:], [(0, 0, 0)] * 3]
                    projected = b"".join(
                        vertices.batch_record(*point, mode, 1000, clamped)
                        for point in transformed
                    )
                    guarded(machine, output, b"\xa5" * len(projected))
                    extent = 824 if clamped else 560
                    with vertices.projected_triangles(
                        machine,
                        entry,
                        responses,
                        code_ranges=((entry, entry + extent - 4),),
                    ) as loaded:
                        machine.call(entry, PART)
                    assert loaded == [
                        inputs[i : i + 24] for i in range(0, len(inputs), 24)
                    ]
                expect_guarded(machine, output, projected)
                records = list(struct.iter_unpack("<2h2H", projected))
                for face in owned_faces:
                    expected.face(face, records, mode, 1000, bias)
                machine.call(symbols["DrawModelFaces"], faces.HEADER)
                expect_guarded(machine, output, projected)
                expect_guarded(machine, faces.PACKETS, expected.data)
                assert get(machine, faces.ORG - 16, len(ordering)) == expected.ordering
                assert get(machine, symbols["SdkWorkBase"], 4) == struct.pack(
                    "<I", faces.PACKETS + expected.cursor
                )
                assert machine.commands == expected.commands
                for address, data in immutable:
                    expect_guarded(machine, address, data)
                count += 1
    return count


def check(target):
    spec = json.loads((ROOT / "config/images.json").read_text())[target]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build" / target / "image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError(f"run the exact {target} build before rendering checks")
    symbols = {
        name: int(address, 16)
        for name, address in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / "config" / f"{target}.symbols.ld").read_text(),
        )
    }
    sources, relocated = independent_source(target, symbols)
    for label, image, addresses, code in (
        ("retail", original, symbols, ()),
        ("rebuilt", rebuilt, symbols, ()),
        ("relocated source", original, relocated, sources),
    ):
        options = dict(gp=int(spec["gp"], 0), sqrt_address=symbols["SquareRoot0"])
        machine = RenderMachine(image, symbols=addresses, **options)
        machine.cpu.mem_map(0x1F800000, 0x1000)
        spline = SplineMachine(
            image,
            evaluate=addresses["EvaluateSpline"],
            publish=symbols["UpdateModelPart"],
            basis=symbols["SplineBasis"],
            **options,
        )
        for register, value in zip(
            SAVED, (0x31570000 + i * 37 for i in range(len(SAVED))), strict=True
        ):
            machine.cpu.reg_write(register, value)
            spline.cpu.reg_write(register, value)
        for address, payload in code:
            machine.load_source(address, payload)
            spline.load_source(address, payload)
        if code:
            # A misplaced entry or unrelocated face-table jump must not silently
            # fall back to the retail implementation in this source-only path.
            for name, (_, payload) in zip(ENTRIES, code, strict=True):
                poison = struct.pack("<I", 0x0000000D) * (len(payload) // 4)
                put(machine, symbols[name], poison)
                put(spline, symbols[name], poison)
        counts = {
            "software": vertices.check_software([machine], addresses),
            "batch/clamped": vertices.check_batches([machine], addresses),
            "packets": faces.check([machine], addresses),
            "carried projection/faces": check_pipeline(machine, addresses),
            "spline": check_evaluator([spline], entry=addresses["EvaluateSpline"]),
        }
        vertices.check_depth_trap([machine], addresses)
        print(
            f"{target} {label}: {sum(counts.values())} cases and depth trap pass; {counts}; returning ABI",
            flush=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--target", choices=("game.exe", "trial.exe"), default="trial.exe"
    )
    check(parser.parse_args().target)
