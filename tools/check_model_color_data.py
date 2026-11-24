#!/usr/bin/env python3
"""Check owned model-color storage through initialization, effects and packets.

Both images run retail, rebuilt and independently linked consumers/data. The
source run poisons the original banks and rejects reads there. Model allocation,
coordinates, RGB packing, color effects, bank selection and face packets execute;
camera matrices/projected vertices and bounded face COP2 operations are supplied.
This is CPU/source-data evidence, not rendered pixels or ordinary play.
"""

from collections import Counter
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_geometry import ROOT
from check_graphics import get, put
import check_memory as memory
import check_model_faces as faces
from check_model_pipeline import RenderMachine, guarded, expect_guarded
import check_models as models
from check_trial_camera import verified_images
from check_trial_models import trial_blue

CODE, DATA, FACE_CODE = 0x801A0000, 0x801A8000, 0x801B0000
ORDERING = 0x80180000
SIZE = 2048
INITIAL = struct.pack("<I", 255) + bytes(SIZE - 4)
OPERATIONS = (
    "SetModelColors",
    "SetModelColorEffect",
    "CreateModelInstance",
    "DrawModelInstance",
)
POINTS = [
    (-60, -40, 1600, 0),
    (60, -40, 1600, 0),
    (-60, 40, 1600, 0),
    (60, 40, 1600, 0),
]


def source_image(target):
    wrapper = ROOT / ".build/fixtures/model_color_data_source.c"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '#include "model_draw.h"\n'
        "unsigned int ModelColorSourceCall(int op, int first, unsigned char *rgb) {\n"
        "    if (op == 0) return (unsigned int)SetModelColors(first, rgb);\n"
        "    if (op == 1) { SetModelColorEffect(first); return 0; }\n"
        "    if (op == 2) return (unsigned int)CreateModelInstance((ModelHeader *)first);\n"
        "    return DrawModelInstance((ModelInstance *)first);\n}\n"
        '#include "../../src/game.exe/model_color_data.c"\n'
        '#include "../../nonmatching/game.exe/model_color_table.c"\n'
        f'#include "../../src/{target}/model_color_effect.c"\n'
        '#include "../../src/game.exe/model_create.c"\n'
        '#include "../../src/game.exe/model_draw.c"\n'
    )
    code = compile_fixture(
        wrapper,
        CODE,
        (
            "CurrentModelColors",
            "ModelColorEffect",
            "ModelDrawMode",
            "DrawingPage",
            "ModelOrderingBias",
        ),
        rodata_address=CODE + 0x6000,
        data_address=DATA,
        target=target,
    )
    if code[DATA - CODE :] != INITIAL:
        raise ValueError("independent model-color initializer differs")
    face_code = compile_fixture(
        ROOT / "src/game.exe/model_faces.s", FACE_CODE, target=target, kind="asm"
    )
    if len(face_code) != 5832:
        raise ValueError("independent face renderer extent differs")
    return code, face_code


class ColorMachine(RenderMachine):
    def __init__(self, image, symbols, gp, sources=None):
        self.original = symbols
        self.symbols = dict(symbols)
        self.source = sources is not None
        if self.source:
            self.symbols.update(ModelColorTables=DATA, DrawModelFaces=FACE_CODE)
        super().__init__(
            image, symbols=self.symbols, gp=gp, sqrt_address=symbols["SquareRoot0"]
        )
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.events, self.entries = [], Counter()
        if sources:
            put(self, CODE, sources[0])
            put(self, FACE_CODE, sources[1])
            put(self, symbols["ModelColorTables"], b"\x55" * SIZE)
            self.cpu.hook_add(
                unicorn.UC_HOOK_MEM_READ,
                self.forbidden,
                begin=symbols["ModelColorTables"],
                end=symbols["ModelColorTables"] + SIZE - 1,
            )
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                self.redirect_faces,
                begin=symbols["DrawModelFaces"],
                end=symbols["DrawModelFaces"],
            )
        self.boundaries = {
            symbols[name]: name
            for name in (
                "GsGetLs",
                "GsSetLsMatrix",
                "ProjectModelVertices",
                "ProjectModelVerticesSoftware",
                "ProjectModelVerticesClamped",
            )
        }
        for at in self.boundaries:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)

    def forbidden(self, cpu, access, address, size, value, data):
        raise ValueError(
            f"independent consumer read original color storage at {address:#x}"
        )

    def redirect_faces(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, FACE_CODE)

    def boundary(self, cpu, address, size, data):
        name = self.boundaries[address]
        first, second = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2)]
        if name == "GsGetLs":
            self.events.append((name, first))
            put(self, second, models.IDENTITY_MATRIX)
            cpu.reg_write(mips.UC_MIPS_REG_V0, second)
        elif name == "GsSetLsMatrix":
            self.events.append((name, get(self, first, 32)))
        else:
            self.events.append((name, first))
            output = struct.unpack(
                "<I", get(self, self.symbols["ModelVertexBuffer"], 4)
            )[0]
            put(
                self,
                output,
                b"".join(struct.pack("<2h2H", *point) for point in self.points),
            )
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def call(self, address, *args, **kwargs):
        for operation, name in enumerate(OPERATIONS):
            if address == self.original[name]:
                self.entries[name] += 1
                if self.source:
                    return super().call(CODE, operation, *args, **kwargs)
                break
        return super().call(address, *args, **kwargs)


def symbols_for(target):
    symbols = {
        name: int(value, 16)
        for name, value in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / f"config/{target}.symbols.ld").read_text(),
        )
    }
    if target == "game.exe":
        symbols.update(MemoryBase=memory.BASE, SDKIdentityMatrix=models.IDENTITY)
    else:
        symbols.update(MemoryBase=0x800DB000, SDKIdentityMatrix=0x800CA770)
    return symbols


def snapshot(machine):
    s = machine.symbols
    return tuple(
        get(machine, s[name], size)
        for name, size in (
            ("ModelColorTables", SIZE),
            ("SavedModelColorTables", SIZE),
            ("ModelColorEffect", 4),
        )
    )


def check_existing(machines, wrap):
    counts = None
    for machine in machines:
        s = machine.symbols
        counts = (
            models.check_colors([machine], s, trial_blue if wrap else None),
            models.check_color_effect_lifetime([machine], s, wrap_blue=wrap),
            models.check_creation([machine], s),
        )
    return sum(counts)


def check_lifetime(machines, wrap):
    """Carry initialized banks through model loads, replacements and face draws."""
    for machine in machines:
        s = machine.symbols
        machine.entries.clear()
        guarded(machine, s["ModelColorTables"], INITIAL)
        guarded(machine, s["SavedModelColorTables"], b"\xa5" * SIZE)
        put(machine, s["CurrentModelColors"], struct.pack("<I", 0))
        put(machine, s["ModelColorEffect"], bytes(4))
        put(machine, s["SDKIdentityMatrix"], models.IDENTITY_MATRIX)
        memory.initialize(machine, [(2048, False)], symbols=s)
    header = bytearray(32)
    struct.pack_into(
        "<IhhHHI4hII",
        header,
        0,
        0xA0000000,
        0,
        1,
        4,
        2,
        faces.FACES - models.HEADER,
        0,
        -640,
        0,
        -1,
        4,
        faces.VERTICES - models.HEADER,
    )
    geometry = [faces.face_data(), faces.face_data((0, 8, 16, 24))]
    encoded = b"".join(map(faces.encode_face, geometry))
    for machine in machines:
        guarded(machine, models.HEADER, header)
        guarded(machine, faces.FACES, encoded)
        result = (
            machine.call(machine.symbols["CreateModelInstance"], models.HEADER)
            & 0xFFFFFFFF
        )
        assert result == machine.symbols["MemoryBase"] + 8
        machine.model = result
        expect_guarded(
            machine, machine.symbols["ModelColorTables"], models.GRAY_BANK * 2
        )
        expect_guarded(
            machine, machine.symbols["SavedModelColorTables"], models.GRAY_BANK * 2
        )
    current = list(struct.unpack("<512I", models.GRAY_BANK * 2))
    backup, previous, calls, draws = current[:], 0, 1, 0
    # Include repeated nonzero modes, restores, and RGB replacement while a mode
    # is active. The two banks intentionally diverge before effect replication.
    for index, (operation, argument) in enumerate(
        (
            ("rgb", 0),
            ("rgb", 1),
            ("effect", 1),
            ("effect", 1),
            ("effect", 2),
            ("effect", 0),
            ("rgb", 1),
            ("effect", -1),
            ("rgb", 0),
            ("effect", -1),
            ("effect", 3),
            ("effect", 0),
            ("gray", 0),
            ("gray", 1),
            ("effect", 0),
        )
    ):
        if operation == "effect":
            if argument != previous:
                if argument:
                    backup = current[:]
                    colors = [
                        (value & 65535)
                        | (
                            trial_blue(value)
                            if wrap
                            else min((value & 0xFF0000) + 0x200000, 0xF70000)
                        )
                        for value in current[:256]
                    ]
                    current = colors * 2
                else:
                    current = backup[:]
                previous = argument
            name, args = "SetModelColorEffect", (argument,)
        else:
            raw = bytes((i * (17 + index) + 31) & 255 for i in range(768))
            colors = (
                [int.from_bytes(raw[i : i + 3], "little") for i in range(0, 768, 3)]
                if operation == "rgb"
                else [i * 0x10101 for i in range(256)]
            )
            current[argument * 256 : (argument + 1) * 256] = colors
            backup = current[:]
            name, args = (
                "SetModelColors",
                (argument, models.RGB if operation == "rgb" else 0),
            )
            for machine in machines:
                guarded(machine, models.RGB, raw)
        for machine in machines:
            machine.call(machine.symbols[name], *args)
            expect_guarded(
                machine,
                machine.symbols["ModelColorTables"],
                struct.pack("<512I", *current),
            )
            expect_guarded(
                machine,
                machine.symbols["SavedModelColorTables"],
                struct.pack("<512I", *backup),
            )
        assert len({snapshot(machine) for machine in machines}) == 1
        calls += 1
        for mode in range(7):
            before = bytes((i * 29 + 17) & 255 for i in range(faces.PACKET_SIZE))
            ordering = struct.pack(
                "<" + "I" * (faces.OT_WORDS + 8),
                *(
                    (ORDERING + (i - 5) * 4) & 0xFFFFFF
                    for i in range(faces.OT_WORDS + 8)
                ),
            )
            bank = int(mode in (2, 3, 4, 5))
            # Vary depth across both fog/subdivision and direct-color paths.
            points = [
                (x, y, (1600, 6400, 12800)[index % 3], clip) for x, y, _, clip in POINTS
            ]
            expected = faces.Packets(
                before, ordering, 4, current[bank * 256 : (bank + 1) * 256]
            )
            for face in geometry:
                expected.face(face, points, mode, 1000, -1 if mode == 5 else 0)
            events = []
            for machine in machines:
                s = machine.symbols
                machine.points = points
                machine.events.clear()
                machine.commands.clear()
                guarded(machine, faces.PACKETS, before)
                put(machine, ORDERING - 16, ordering)
                guarded(
                    machine,
                    faces.OT,
                    struct.pack("<5I", 11, ORDERING, 0, 0, ORDERING + 8192 - 4),
                )
                for name, value in (
                    ("SdkWorkBase", faces.PACKETS + 4),
                    ("CurrentOrderingTable", faces.OT),
                    ("ModelDepthLimit", 1000),
                ):
                    put(machine, s[name], struct.pack("<I", value))
                put(
                    machine,
                    s["ModelDrawMode"],
                    struct.pack("<H", mode | (0x8000 if not bank else 0)),
                )
                put(machine, s["ModelOrderingBias"], bytes(2))
                machine.call(s["DrawModelInstance"], machine.model)
                expect_guarded(machine, faces.PACKETS, expected.data)
                expect_guarded(machine, faces.FACES, encoded)
                assert get(machine, ORDERING - 16, len(ordering)) == expected.ordering
                assert get(machine, s["SdkWorkBase"], 4) == struct.pack(
                    "<I", faces.PACKETS + expected.cursor
                )
                assert get(machine, s["CurrentModelColors"], 4) == struct.pack(
                    "<I", s["ModelColorTables"] + bank * 1024
                )
                assert get(machine, s["ModelOrderingBias"], 2) == bytes(2)
                assert machine.commands == expected.commands
                events.append(machine.events[:])
                expect_guarded(
                    machine, s["ModelColorTables"], struct.pack("<512I", *current)
                )
                expect_guarded(
                    machine, s["SavedModelColorTables"], struct.pack("<512I", *backup)
                )
            assert all(event == events[0] for event in events[1:])
            draws += 1
    for machine in machines:
        machine.call(machine.symbols["FreeModelInstance"], machine.model)
        memory.expect_layout(machine, [(2048, False)], machine.symbols)
        assert machine.entries == Counter(
            SetModelColors=6,
            SetModelColorEffect=9,
            CreateModelInstance=1,
            DrawModelInstance=105,
        )
        if machine.source:
            assert (
                get(machine, machine.original["ModelColorTables"], SIZE)
                == b"\x55" * SIZE
            )
    return calls + 1, draws


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols = symbols_for(target)
        offset = symbols["ModelColorTables"] - 0x80011800
        if original[offset : offset + SIZE] != INITIAL:
            raise ValueError("retail color startup sentinel/extent differs")
        machines = [
            ColorMachine(image, symbols, int(specs[target]["gp"], 0))
            for image in (original, rebuilt)
        ]
        machines.append(
            ColorMachine(
                rebuilt, symbols, int(specs[target]["gp"], 0), source_image(target)
            )
        )
        wrap = target == "trial.exe"
        cases = check_existing(machines, wrap)
        print(
            f"{target} model-color data: {cases} existing color/creation cases pass relocated storage",
            flush=True,
        )
        calls, draws = check_lifetime(machines, wrap)
        print(
            f"{target} model-color data: {calls} carried lifecycle calls / {draws} actual bank-selection and face-packet draws pass",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
