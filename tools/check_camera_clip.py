#!/usr/bin/env python3
"""Check camera ceiling limits, terrain-ray clipping and saved JP camera updates.

Reuses the existing camera/geometry/owned-state fixture. Supplied terrain replies
expose bounds and callback ordering; private replay uses actual MCD terrain. An
optional endpoint draft remains excluded from matching coverage.
"""

import argparse
from functools import partial
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_camera_terrain import (
    ACTOR,
    CODE,
    MISSING,
    NODE,
    POSITION,
    CameraMachine,
    MAIN_SYMBOLS as CAMERA_SYMBOLS,
    replay,
)
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, Machine, short, signed
from check_graphics import put
from check_map_models import owned
from check_map_objects import number
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

CLIP, ENDPOINTS, DRAFT = 0x8005FA54, 0x8005F538, CODE + 0x8000
NEAR, FAR, RESULT = 0x801D1000, 0x801D1100, 0x801D1200
MAIN_SYMBOLS = {
    **CAMERA_SYMBOLS,
    "ClipCameraRay": CLIP,
    "TransformCameraEndpoints": ENDPOINTS,
}
GP_EXTERNS = ("CameraMode", "CameraActor")
TRAP = 0x8005FF18


class ClipTrap(Exception):
    pass


class ClipMachine(CameraMachine):
    def __init__(
        self,
        image,
        code=None,
        draft=None,
        *,
        symbols=MAIN_SYMBOLS,
        gp=0x8008E464,
        sources=(),
    ):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.levels, self.lengths, self.changes = None, None, {}
        if code:
            self.load_source(CODE, code)
            self.route(symbols["ClipCameraRay"], CODE)
        if draft:
            self.load_source(DRAFT, draft)
            self.route(symbols["TransformCameraEndpoints"], DRAFT)
        self.traps = {
            start + TRAP - CLIP
            for start in (
                symbols["ClipCameraRay"],
                self.routes.get(symbols["ClipCameraRay"], symbols["ClipCameraRay"]),
            )
        }
        entries = {
            self.routes.get(symbols[name], symbols[name])
            for name in ("ClipCameraRay", "TransformCameraEndpoints", "GetVectorLength")
        }
        for entry in entries | self.traps:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.clip, begin=entry, end=entry)

    def emit(self, event):
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        self.events.append(event)
        for at, contents in self.changes.get((event[0], index), ()):
            put(self, at, contents)
        return index

    def boundary(self, cpu, address, size, data):
        symbols = self.symbols
        if (
            self.canonical.get(address, address) != symbols["GetTerrainHeight"]
            or self.levels is None
        ):
            return super().boundary(cpu, address, size, data)
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        index = self.emit(
            (
                "height",
                *map(signed, args[:3]),
                short(args[3]),
                read(self, symbols["TerrainCurrentNode"], "<I")[0],
            )
        )
        height, material, node_y = self.levels[index]
        node = NODE + index * 16
        put(self, node, struct.pack("<h", node_y))
        put(self, (symbols["CurrentTerrain"] + 8), struct.pack("<2I", node, node))
        put(self, (symbols["CurrentTerrain"] + 16), struct.pack("<H", material))
        put(self, (symbols["CurrentTerrain"] + 24), struct.pack("<I", index))
        cpu.reg_write(mips.UC_MIPS_REG_V0, height & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def clip(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        if address in self.traps:
            self.emit(("trap", 6))
            raise ClipTrap()
        address = self.canonical.get(address, address)
        symbols = self.symbols
        if address in (symbols["ClipCameraRay"], symbols["TransformCameraEndpoints"]):
            self.entries[address] += 1
        elif address == symbols["GetVectorLength"]:
            args = tuple(
                signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(3)
            )
            index = self.emit(("length", args))
            if self.lengths is not None:
                cpu.reg_write(mips.UC_MIPS_REG_V0, self.lengths[index] & 0xFFFFFFFF)
                cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedClip:
    def __init__(self, state, math, levels, lengths, changes, symbols=MAIN_SYMBOLS):
        self.symbols = symbols
        self.state, self.math, self.levels, self.lengths, self.changes = (
            state,
            math,
            levels,
            lengths,
            changes,
        )
        self.events, self.indices = [], {}

    def value(self, at, fmt="<i"):
        return number(self.state, at, fmt)

    def vector(self, at):
        return list(struct.unpack("<4i", peek(self.state, at, 16)))

    def emit(self, event):
        index = self.indices.get(event[0], 0)
        self.indices[event[0]] = index + 1
        self.events.append(event)
        for at, contents in self.changes.get((event[0], index), ()):
            patch(self.state, at, contents)
        return index

    def height(self, position):
        index = self.emit(
            (
                "height",
                *position[:3],
                2,
                self.value(self.symbols["TerrainCurrentNode"], "<I"),
            )
        )
        height, material, node_y = self.levels[index]
        node = NODE + index * 16
        half(self.state, node, node_y)
        patch(
            self.state,
            (self.symbols["CurrentTerrain"] + 8),
            struct.pack("<2I", node, node),
        )
        half(self.state, (self.symbols["CurrentTerrain"] + 16), material)
        word(self.state, (self.symbols["CurrentTerrain"] + 24), index)
        return height

    def length(self, vector):
        index = self.emit(("length", tuple(vector)))
        return (
            self.lengths[index]
            if self.lengths is not None
            else self.math.call(self.symbols["GetVectorLength"], *vector)
        )

    def clip(self, near, far, result):
        limit = (
            31
            if self.value(self.symbols["CurrentSequence"], "<h") in (58, 94, 96, 189)
            else 21
        )
        position = self.vector(
            self.value(self.value(self.symbols["CameraActor"], "<I") + 44, "<I")
        )
        floor = self.height((position[0], signed(position[1] - 10), position[2]))
        if floor != MISSING:
            for _ in range(limit):
                height = self.height(
                    (position[0], signed(position[1] - 10), position[2])
                )
                swimming = self.value(self.symbols["CameraMode"]) == 13
                mask = 0x300 if swimming else 0x100
                if (
                    height < floor
                    and self.value((self.symbols["CurrentTerrain"] + 16), "<H") & mask
                ):
                    before = position[1]
                    position[1] = signed(before + 1000)
                    if not swimming:
                        sequence = self.value(self.symbols["CurrentSequence"], "<h")
                        node_y = self.value(
                            self.value((self.symbols["CurrentTerrain"] + 8), "<I"), "<h"
                        )
                        if sequence in (94, 96) and node_y < -2500:
                            position[1] = signed(before + 2500)
                        if sequence == 58 and node_y < -600:
                            position[1] = signed(position[1] + 1500)
                    if self.value(far + 4) < position[1]:
                        word(self.state, far + 4, position[1])
                    break
                position[1] = signed(position[1] - 200)
        step = [
            short(self.value(far + i * 4) - self.value(near + i * 4)) >> 5
            for i in range(3)
        ]
        for i in range(3):
            if i != 1 or self.value(self.symbols["CameraMode"]) != 15:
                word(self.state, near + i * 4, self.value(near + i * 4) - step[i])
        position = self.vector(near)
        for _ in range(34):
            if self.height(position) == MISSING:
                break
            position[:3] = [signed(v + d) for v, d in zip(position[:3], step)]
        else:
            patch(self.state, result, peek(self.state, far, 16))
            return 4096
        patch(self.state, result, struct.pack("<4i", *position))
        length = self.length(step) or 1
        horizontal, vertical = divide(400, length), divide(200, length)
        for i, distance in enumerate((horizontal, vertical, horizontal)):
            word(
                self.state,
                result + i * 4,
                self.value(result + i * 4) - signed(step[i] * distance),
            )
        step = [short(v << 5) for v in step]
        length = self.length(step) or 1
        difference = [
            signed(self.value(near + i * 4) - self.value(result + i * 4))
            for i in range(3)
        ]
        numerator = signed(self.length(difference) << 12)
        if length == -1 and numerator == -2147483648:
            self.emit(("trap", 6))
            raise ClipTrap()
        return divide(numerator, length)


def replies(
    *,
    sequence=0,
    mode=0,
    ceiling=None,
    material=0x100,
    node_y=-601,
    hit=0,
    missing_floor=False,
):
    levels = [(0, 0, 123)] * 67
    levels[0] = (MISSING if missing_floor else 0, 0, 123)
    limit = 31 if sequence in (58, 94, 96, 189) else 21
    ray = 1 if missing_floor else limit + 1
    if not missing_floor and ceiling is not None:
        levels[ceiling + 1] = (-1, material, node_y)
        if ceiling < limit and material & (0x300 if mode == 13 else 0x100):
            ray = ceiling + 2
    if hit is not None:
        levels[ray + hit] = (MISSING, 0x1234, -789)
    return levels


def prepare(
    machines,
    math,
    *,
    levels,
    near=(100, -200, 300, -444),
    far=(1700, -1100, -1900, 555),
    position=(1234, -2000, 5678, 999),
    mode=0,
    sequence=0,
    changes=None,
    lengths=None,
    symbols=MAIN_SYMBOLS,
):
    state = owned(
        (),
        (
            (ACTOR - 8, 392),
            (POSITION - 8, 32),
            (NEAR - 8, 48),
            (FAR - 8, 48),
            (RESULT - 8, 48),
            ((symbols["CameraMode"] - 16) - 8, 48),
            (symbols["CurrentSequence"] - 4, 16),
            (symbols["CurrentTerrain"] - 8, 48),
            (NODE - 8, 16 * 67 + 16),
        ),
    )
    spans = sorted((at, at + len(contents)) for at, contents in state.items())
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        raise ValueError("camera clipping fixture regions overlap")
    for at, values in ((POSITION, position), (NEAR, near), (FAR, far)):
        patch(state, at, struct.pack("<4i", *values))
    word(state, symbols["CameraActor"], ACTOR)
    word(state, ACTOR + 44, POSITION)
    word(state, symbols["CameraMode"], mode)
    half(state, symbols["CurrentSequence"], sequence)
    word(state, symbols["TerrainCurrentNode"], NODE)
    word(state, (symbols["CurrentTerrain"] + 8), NODE)
    expected = ExpectedClip(state, math, levels, lengths, changes or {}, symbols)
    for machine in machines:
        for at, contents in state.items():
            put(machine, at, bytes(contents))
        machine.indices.clear()
        machine.events.clear()
        machine.entries.clear()
        machine.levels, machine.lengths, machine.changes = (
            levels,
            lengths,
            expected.changes,
        )
    return expected


def check_case(machines, expected, args):
    trapped, result = False, None
    try:
        result = expected.clip(*args)
    except ClipTrap:
        trapped = True
    for machine in machines:
        try:
            actual = machine.checked_call(expected.symbols["ClipCameraRay"], *args)
        except ClipTrap:
            if not trapped:
                raise ValueError("unexpected camera clipping division trap") from None
        else:
            if trapped or actual != result:
                raise ValueError(
                    f"camera clipping result differs: {actual}, {result}, {trapped}"
                )
        if machine.events != expected.events:
            raise ValueError(
                f"camera clipping call sequence differs: {machine.events} != {expected.events}"
            )
    verify(machines, expected.state)
    return trapped


def checks(machines, math, symbols=MAIN_SYMBOLS):
    prepare_image = partial(prepare, symbols=symbols)
    count = 0
    for sequence, mode, material, node_y in itertools.product(
        (0, 58, 94, 96, 189, -1, 32767),
        (0, 13, 15),
        (0, 0x100, 0x200, 0x300),
        (-2501, -2500, -601, -600),
    ):
        levels = replies(
            sequence=sequence,
            mode=mode,
            ceiling=0,
            material=material,
            node_y=node_y,
            hit=2,
        )
        expected = prepare_image(
            machines, math, levels=levels, sequence=sequence, mode=mode
        )
        check_case(machines, expected, (NEAR, FAR, RESULT))
        count += 1
    for sequence, ceiling in itertools.product((0, 58), (0, 20, 21, 30, 31)):
        levels = replies(sequence=sequence, ceiling=ceiling, hit=None)
        expected = prepare_image(machines, math, levels=levels, sequence=sequence)
        check_case(machines, expected, (NEAR, FAR, RESULT))
        count += 1
    for hit, delta in itertools.product(
        (None, *range(34)),
        (0, 1, -1, 31, 32, -33, 32767, 32768, 65536, 2147483647, -2147483648),
    ):
        expected = prepare_image(
            machines,
            math,
            levels=replies(missing_floor=True, hit=hit),
            near=(0, 0, 0, -777),
            far=(delta, signed(-delta), delta, 888),
        )
        check_case(machines, expected, (NEAR, FAR, RESULT))
        count += 1
    for mode, hit, destination in itertools.product(
        (0, 13, 15, 0x1000F), (None, 0, 33), (NEAR, FAR, NEAR + 4, FAR + 4)
    ):
        expected = prepare_image(
            machines,
            math,
            levels=replies(missing_floor=True, hit=hit),
            mode=mode,
            near=(2147483647, -2147483648, 123, -999),
        )
        check_case(machines, expected, (NEAR, FAR, destination))
        count += 1
    for boundary, index in (
        ("height", 0),
        ("height", 1),
        ("height", 3),
        ("length", 0),
        ("length", 1),
        ("length", 2),
    ):
        expected = prepare_image(
            machines,
            math,
            levels=replies(missing_floor=True, hit=3),
            changes={
                (boundary, index): [
                    (symbols["CameraMode"], struct.pack("<i", 15)),
                    (POSITION, struct.pack("<4i", -1, -2, -3, -4)),
                    (FAR, struct.pack("<4i", -2000, -3000, 1000, 77)),
                    (RESULT, struct.pack("<4i", 5000, -6000, 7000, 88)),
                ]
            },
        )
        check_case(machines, expected, (NEAR, FAR, RESULT))
        count += 1
    levels = replies(mode=13, ceiling=0, material=0x200, hit=3)
    expected = prepare_image(
        machines,
        math,
        levels=levels,
        changes={
            ("height", 1): [
                (symbols["CameraMode"], struct.pack("<i", 13)),
                (symbols["CurrentSequence"], struct.pack("<h", 94)),
                (ACTOR + 44, struct.pack("<I", FAR)),
            ]
        },
    )
    check_case(machines, expected, (NEAR, FAR, RESULT))
    count += 1
    for lengths in (
        (0, 0, 0),
        (1, 1, 2147483647),
        (-1, -1, 524288),
        (1000, 32767, -2147483648),
    ):
        expected = prepare_image(
            machines, math, levels=replies(missing_floor=True, hit=0), lengths=lengths
        )
        trap = check_case(machines, expected, (NEAR, FAR, RESULT))
        if trap != (lengths == (-1, -1, 524288)):
            raise ValueError(
                "camera clipping arithmetic fixture did not reach the intended boundary"
            )
        count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    parser.add_argument("--endpoint-draft", action="store_true")
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private camera replay requires both --private and --volume")
    if args.endpoint_draft and not args.private:
        parser.error("the endpoint draft requires private camera integration replay")
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before camera clipping checks")
    code = compile_fixture(ROOT / "src/game.exe/camera_clip.c", CODE, GP_EXTERNS)
    machines = [ClipMachine(original), ClipMachine(rebuilt), ClipMachine(rebuilt, code)]
    print(
        f"Camera clipping: {checks(machines, Machine(original))} ceiling/ray/alias/arithmetic cases pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        if args.endpoint_draft:
            draft = compile_fixture(
                ROOT / "nonmatching/game.exe/camera_endpoints.c", DRAFT, GP_EXTERNS
            )
            machines.append(ClipMachine(rebuilt, code, draft))
        for machine in machines:
            machine.levels, machine.lengths, machine.changes = None, None, {}
        count, calls = replay(machines, args.private, args.volume, original)
        if not calls[CLIP]:
            raise ValueError("saved camera records did not exercise clipping")
        if args.endpoint_draft and not calls[ENDPOINTS]:
            raise ValueError("saved camera records did not exercise the endpoint draft")
        print(
            f"Camera clipping: all {count} JP camera records pass; {calls[CLIP]} clip calls execute with real terrain and SDK math, guarded state/ABI and ordered callbacks"
        )
        if args.endpoint_draft:
            print(
                f"Endpoint candidate: {calls[ENDPOINTS]} calls pass saved camera integration; its stack-frame mismatch remains outside matching coverage"
            )


if __name__ == "__main__":
    main()
