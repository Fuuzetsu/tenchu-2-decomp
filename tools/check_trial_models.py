#!/usr/bin/env python3
"""Check trial allocation, model construction, color state and drawing dispatch.

Uses the existing owned allocator/model/projection rows. Allocator, coordinate
initialization, SDK rotations and sprites execute; matrix/projection and polygon
submission are supplied as in the main draw fixture. This is not render/play proof.
"""

import hashlib
import json
import struct

from build import compile_fixture
from check_geometry import ROOT
from check_graphics import get, put, sprite_bytes, sprite_cases
import check_memory as memory
import check_model_draw as drawing
import check_models as models
from check_trial_engine import TrialMachine, bindings, independent_sources, same

DESCRIPTOR = 0x80120000
COLOR_DRAFT = 0x801A0000
EFFECT_DRAFT = 0x801A1000


def trial_blue(value):
    return ((value + 0x200000) & 0xFF0000) or 0xFF0000


def check_sprites(machines, symbols):
    for mode in range(3):
        for x, y, width, height in sprite_cases():
            for machine in machines:
                memory.initialize(machine, [(1000, False)], symbols=symbols)
                put(machine, symbols["MemoryBase"] + 8, b"\xa5" * 36)
                descriptor = struct.pack(
                    "<IhhHHIhhHHI", mode, x, y, width, height, 0, -1, 511, 16, 1, 0
                )
                put(machine, DESCRIPTOR, descriptor)
                sprite = machine.call("CreateSprite", DESCRIPTOR) & 0xFFFFFFFF
                expected = sprite_bytes(mode, x, y, width, height, -1, 511, 0xA5)
                assert sprite == symbols["MemoryBase"] + 8
                assert get(machine, sprite, 36) == expected
                assert get(machine, DESCRIPTOR, len(descriptor)) == descriptor
                memory.write(machine, symbols["CurrentOrderingTable"], drawing.OT)
                with drawing.drawing(machine, symbols=symbols) as calls:
                    machine.call("DrawSprite", sprite, 0x12345678)
                assert calls == [("sprite", expected, drawing.OT, 0x5678)]
                machine.call("FreeSprite", sprite)
                memory.expect_layout(machine, [(1000, False)], symbols)
    return len(sprite_cases()) * 3


def check_color_wrap(machines, symbols):
    colors = b"".join(struct.pack("<I", 0xA0001234 | (i << 16)) for i in range(256))
    original = colors + b"\x5a" * 1024
    modes = (1, 1, 2, 0, -1, 0)
    for machine in machines:
        put(machine, symbols["ModelColorTables"], original)
        put(machine, symbols["SavedModelColorTables"], b"\x96" * 2048)
        memory.write(machine, symbols["ModelColorEffect"], 0)
    current, backup, previous = original, b"\x96" * 2048, 0
    for mode in modes:
        if mode != previous:
            if mode:
                backup = current
                current = (
                    b"".join(
                        struct.pack("<I", (value & 0xFFFF) | trial_blue(value))
                        for (value,) in struct.iter_unpack("<I", current[:1024])
                    )
                    * 2
                )
            else:
                current = backup
            previous = mode
        for machine in machines:
            machine.call("SetModelColorEffect", mode)
            assert get(machine, symbols["ModelColorTables"], 2048) == current
            assert get(machine, symbols["SavedModelColorTables"], 2048) == backup
            assert memory.read(machine, symbols["ModelColorEffect"]) == (
                mode & 0xFFFFFFFF,
            )
    return len(modes)


def check_carried_models(machines, symbols):
    header = bytearray(64)
    struct.pack_into("<IhhHHI", header, 0, 0x99000000, 0, 3, 6, 12, 64)
    for i in range(3):
        struct.pack_into(
            "<4hII", header, 16 + i * 16, i * 17, -640, i * -31, i - 1, 0, 64
        )
    for machine in machines:
        memory.initialize(machine, [(4096, False)], symbols=symbols)
        put(machine, models.HEADER - 8, b"\x69" * 8 + header + b"\x96" * 8)
        put(machine, symbols["SDKIdentityMatrix"], models.IDENTITY_MATRIX)
        models.set_colors(machine, 0xFF, symbols)
        memory.write(machine, symbols["ModelDepthLimit"], 400)
        memory.write(machine, symbols["SDKWorkBase"], symbols["DrawPackets"])
        put(machine, symbols["DrawingPage"], b"\0\0")
    count = 0
    for cycle in range(8):
        results = []
        for machine in machines:
            first = machine.call("CreateModelInstance", models.HEADER) & 0xFFFFFFFF
            second = machine.call("CreateModelInstance", models.HEADER) & 0xFFFFFFFF
            assert first == symbols["MemoryBase"] + 8 and second == first + 364
            records = []
            for model, mode in ((first, (0, 5, 0x8006, 7)[cycle % 4]), (second, 0)):
                memory.write(machine, symbols["ModelDrawMode"], mode)
                with drawing.drawing(machine, symbols=symbols) as calls:
                    result = machine.call("DrawModelInstance", model)
                assert result == (
                    0 if mode == 5 else 1 if mode & 0x8000 or mode == 7 else 400
                )
                records.append((result, calls, get(machine, model, 356)))
            for model in (second, first) if cycle & 1 else (first, second):
                machine.call("FreeModelInstance", model)
            memory.expect_layout(machine, [(4096, False)], symbols)
            results.append(
                (
                    records,
                    get(machine, models.HEADER - 8, 80),
                    memory.chain(machine, symbols),
                )
            )
        same(results, ("carried models", cycle))
        count += 6
    return count


def check():
    original = (ROOT / "discs/jp/trial.exe").read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("run the exact TRIAL.EXE build before model checks")
    symbols = bindings()
    symbols.update(
        MemoryBase=0x800DB000,
        MemoryCapacity=0x483FE,
        SDKIdentityMatrix=0x800CA770,
        SDKWorkBase=0x800CA848,
    )
    sources = independent_sources(symbols)
    for path, name, address, extern, expected in (
        (
            "nonmatching/game.exe/model_color_table.c",
            "SetModelColors",
            COLOR_DRAFT,
            "CurrentModelColors",
            292,
        ),
        (
            "nonmatching/trial.exe/model_color_effect.c",
            "SetModelColorEffect",
            EFFECT_DRAFT,
            "ModelColorEffect",
            264,
        ),
    ):
        code = compile_fixture(ROOT / path, address, [extern], target="trial.exe")
        assert len(code) == expected
        sources.append((address, code, [(symbols[name], 0)]))
    machines = [
        TrialMachine(image, symbols, int(spec["gp"], 0), code, model_coordinates=True)
        for image, code in ((original, None), (rebuilt, None), (original, sources))
    ]
    counts = {
        "allocator": memory.check_cases(machines, symbols),
        "color": models.check_colors(machines, symbols, trial_blue),
        "color wrap": check_color_wrap(machines, symbols),
        "coordinates": models.check_coordinates(machines, symbols),
        "creation/release": models.check_creation(machines, symbols),
        "sprite construction": check_sprites(machines, symbols),
        "projection": drawing.check_points(machines, symbols),
        "projected sprites": drawing.check_sprites(machines, symbols),
        "draw dispatch": drawing.check_models(machines, symbols),
        "carried models": check_carried_models(machines, symbols),
    }
    print(
        f"Trial models: {sum(counts.values())} owned cases pass retail/rebuilt/independent C and color drafts; {counts}; returning ABI"
    )


if __name__ == "__main__":
    check()
