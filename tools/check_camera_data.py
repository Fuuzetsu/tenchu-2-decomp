#!/usr/bin/env python3
"""Check camera tables through real dispatch, stealth selection and transforms.

Independently linked C uses relocated tables with the retail locations poisoned.
Terrain pitch, model-root lookup, clip replies, placement and view/color calls
are supplied boundaries. Real SDK matrix/trig code and the existing bounded GTE
model execute. This does not close the complete camera draft's stack-pad gap or
establish rendered camera behavior or ordinary play.
"""

import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_camera_clip import CLIP, ENDPOINTS
from check_camera_stealth import CLIPPED, DIFFERENCE, PLACE, SELECT
from check_camera_terrain import (
    ACTOR,
    CAMERA_STATE,
    HELD_ACTION,
    MAIN_SYMBOLS,
    MODEL,
    OTHER_ACTOR,
    OTHER_MODEL,
    OTHER_ROTATION,
    POSITION,
    REFERENCE,
    ROTATION,
    SEQUENCE,
    UPDATE,
    WORLD_POINT,
    CameraMachine,
)
from check_camera_update import UPDATE_GP
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_map_objects import number
from check_sprite_spawns import half
from check_story_camera import TRIG, rotation_matrix
from check_trial_camera import verified_images
from check_water_effects import peek

CODE, DATA, TABLE = 0x801A0000, 0x801A8000, 0x80084028
RESULT = 0x801D1000
IDLE, READY, STEALTH, ORIGINS, TABLE_BYTES = 1408, 1428, 1556, 2452, 2788
OPERATIONS = {"update": UPDATE, "select": SELECT, "endpoints": ENDPOINTS}


def source_image(payload):
    wrapper = ROOT / ".build/fixtures/camera_table_source.c"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '#include "camera.h"\n#include "actor_control.h"\n'
        "void CameraTableCall(int op, SVECTOR *pose, void *result) {\n"
        "    if (op == 0) UpdateCamera();\n"
        "    else if (op == 1) SelectStealthCamera(result, (int)pose);\n"
        "    else TransformCameraEndpoints(CameraActor->rotation, pose, result, op - 2);\n"
        "}\n"
        '#include "../../src/game.exe/camera_data.c"\n'
        '#include "../../src/game.exe/camera_stealth.c"\n'
        '#include "../../nonmatching/game.exe/camera_endpoints.c"\n'
        '#include "../../nonmatching/game.exe/camera_update.c"\n'
    )
    code = compile_fixture(
        wrapper,
        CODE,
        UPDATE_GP,
        rodata_address=CODE + 0x6000,
        sdata_address=CODE + 0x7000,
        data_address=DATA,
    )
    if code[DATA - CODE :] != payload:
        raise ValueError("independently linked camera tables differ")
    return code


class CameraDataMachine(CameraMachine):
    def __init__(self, image, symbols, payload, code=None):
        super().__init__(image, symbols=symbols)
        self.source = code is not None
        self.table = DATA if self.source else TABLE
        self.pitch, self.fractions, self.placements, self.clips = 0, (), [], []
        self.trig = list(struct.iter_unpack("<2h", get(self, TRIG, 4096 * 4)))
        if code is not None:
            put(self, CODE, code)
        self.tables = {
            TABLE - 8: b"\x69" * 8
            + (b"\x55" * TABLE_BYTES if self.source else payload)
            + b"\x96" * 8,
            DATA - 8: b"\x96" * 8
            + (payload if self.source else b"\x55" * TABLE_BYTES)
            + b"\x69" * 8,
        }
        for address, contents in self.tables.items():
            put(self, address, contents)
        for entry in (PLACE, CLIP):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.camera_boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address == self.symbols["GetActorTerrainPitch"]:
            self.events.append(("pitch", cpu.reg_read(mips.UC_MIPS_REG_A0)))
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.pitch & 0xFFFFFFFF)
        elif address == self.symbols["GetTerrainHeight"]:
            args = tuple(
                signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4)
            )
            self.events.append(("height", *args))
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0x80000000)
        else:
            return super().boundary(cpu, address, size, data)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def camera_boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if address == PLACE:
            event = (
                "placement",
                get(self, args[0], 6),
                get(self, args[1], 32),
                number_from(self, self.symbols["CameraMode"]),
            )
            self.placements.append(event)
            put(self, args[2], DIFFERENCE)
            cpu.reg_write(mips.UC_MIPS_REG_V0, 4096)
        else:
            # XYZ are the defined endpoint outputs. The uninitialized local
            # VECTOR pads are deliberately outside this supplied clip boundary;
            # the separate strict whole-camera replay retains its known failures.
            event = ("clip", get(self, args[0], 12), get(self, args[1], 12))
            index = len(self.clips)
            self.clips.append(event)
            put(self, args[2], CLIPPED)
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.fractions[index] & 0xFFFFFFFF)
        self.events.append(event)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def invoke(self, name, pose=0, preferred=0):
        self.events.clear()
        self.indices.clear()
        self.random.clear()
        self.placements.clear()
        self.clips.clear()
        if self.source:
            args = (
                (0, 0, 0)
                if name == "update"
                else (1, preferred, RESULT)
                if name == "select"
                else (2 + preferred, self.table + pose, RESULT)
            )
            self.checked_call(CODE, *args)
        else:
            args = (
                ()
                if name == "update"
                else (RESULT, preferred)
                if name == "select"
                else (ROTATION, self.table + pose, RESULT, preferred)
            )
            self.checked_call(OPERATIONS[name], *args)
        verify((self,), self.tables)


def number_from(machine, address, fmt="<i"):
    return struct.unpack(fmt, get(machine, address, struct.calcsize(fmt)))[0]


def setup(
    machines,
    symbols,
    *,
    mode=0,
    action=0,
    hero=0,
    drawn=0,
    target=0,
    kind=0,
    angles=(0, 0, 0),
    seed=0,
    pitch=0,
):
    state = owned(
        (),
        (
            (ACTOR - 8, 0x390),
            (POSITION - 8, 0x150),
            (MODEL - 8, 0x440),
            (WORLD_POINT - 8, 0x120),
            (RESULT - 8, 80),
            (CAMERA_STATE - 8, 56),
            (REFERENCE - 8, 48),
            (HELD_ACTION - 8, 18),
            (SEQUENCE - 8, 20),
            (symbols["CurrentTerrain"] - 8, 48),
            (symbols["RandomSeed"] - 8, 20),
        ),
    )
    patch(state, ACTOR, bytes(0x168))
    patch(state, OTHER_ACTOR, bytes(0x168))
    word(state, ACTOR, drawn << 6)
    patch(state, ACTOR + 4, bytes((kind,)))
    half(state, ACTOR + 8, 100)
    word(state, ACTOR + 44, POSITION)
    word(state, ACTOR + 48, ROTATION)
    word(state, ACTOR + 92, OTHER_ACTOR if target else 0)
    word(state, ACTOR + 96, MODEL)
    word(state, OTHER_ACTOR + 48, OTHER_ROTATION)
    word(state, OTHER_ACTOR + 96, OTHER_MODEL)
    patch(state, ACTOR + 120, struct.pack("<2h", short(action), 2))
    patch(state, POSITION, struct.pack("<4i", 9123, -6754, 3721, 0x12345678))
    patch(state, ROTATION, struct.pack("<4h", *angles, 12345))
    other_angles = tuple(
        map(short, (angles[0] - 101, angles[1] + 733, angles[2] + 217))
    )
    patch(state, OTHER_ROTATION, struct.pack("<4h", *other_angles, -12345))
    patch(state, WORLD_POINT, struct.pack("<4i", 1900, -2300, 2700, 17))
    patch(state, WORLD_POINT + 256, struct.pack("<4i", -8100, 4600, 1300, -19))
    word(state, symbols["CameraActor"], ACTOR)
    word(state, symbols["CameraMode"], mode)
    word(state, symbols["CameraLastMode"], 0)
    word(state, symbols["CameraOrbitAngle"], 19)
    word(state, symbols["CameraHoldTicks"], 8)
    half(state, symbols["CameraSnap"], 0)
    half(state, symbols["CameraDeathStyle"], 0)
    half(state, symbols["CurrentCharacter"], hero)
    half(state, symbols["TerrainMaterial"], 0)
    word(state, symbols["RandomSeed"], seed)
    patch(state, REFERENCE, struct.pack("<8i", 127, -839, 1919, -274, 812, 640, 17, 0))
    for machine in machines:
        machine.pitch = pitch
        for at, contents in state.items():
            put(machine, at, bytes(contents))
    return state


def transformed(state, symbols, payload, pose, preferred, trig, pitch=0):
    """Scalar fixed-point reference, independent of the endpoint C/SDK body."""
    mode = number(state, symbols["CameraMode"], "<i")
    hero = number(state, symbols["CurrentCharacter"], "<h")
    angles = list(struct.unpack("<3h", peek(state, ROTATION, 6)))
    if mode != 15:
        if mode == 0:
            angles[0] = short(angles[0] + pitch)
        origin = list(struct.unpack("<3i", peek(state, POSITION, 12)))
        origin[1] -= 1550 if hero != 2 or mode == 13 else 1850
    else:
        target = number(state, ACTOR + 92, "<I")
        if target:
            angles = list(struct.unpack("<3h", peek(state, OTHER_ROTATION, 6)))
        world = WORLD_POINT + (256 if target else 0)
        origin = list(struct.unpack("<3i", peek(state, world, 12)))
        if target or preferred or number(state, ACTOR + 4, "<B") != 19:
            row = number(state, ACTOR + 120, "<H") & 7
            variant = hero if hero < 3 else 0
            ox, oy, oz = struct.unpack_from(
                "<3i", payload, ORIGINS + row * 48 + variant * 16
            )
            sine, cosine = trig[abs(angles[1]) & 4095]
            if angles[1] < 0:
                sine = -sine
            x = (signed(ox * cosine) >> 12) - (signed(oz * sine) >> 12)
            z = (signed(oz * cosine) >> 12) + (signed(ox * sine) >> 12)
            origin = [
                signed(origin[0] + x),
                signed(origin[1] + oy),
                signed(origin[2] - z),
            ]
    matrix = rotation_matrix(angles, trig)
    points = []
    for offset in range(pose, pose + 32, 8):
        vector = struct.unpack_from("<3h", payload, offset)
        points.append(
            tuple(
                signed(
                    origin[axis]
                    + (sum(matrix[axis * 3 + j] * vector[j] for j in range(3)) >> 12)
                )
                for axis in range(3)
            )
        )
    return points


def execute(machines, state, name, *, pose=0, preferred=0, expected=None):
    snapshots = []
    for machine in machines:
        machine.invoke(name, pose, preferred)
        snapshots.append(
            (
                tuple(
                    get(machine, at, len(contents)) for at, contents in state.items()
                ),
                machine.events[:],
                machine.random[:],
            )
        )
        if expected is not None:
            verify((machine,), expected)
    if any(snapshot != snapshots[0] for snapshot in snapshots[1:]):
        raise ValueError(f"camera {name} state/events differ at pose {pose:#x}")
    return {
        at: bytearray(get(machines[0], at, len(contents)))
        for at, contents in state.items()
    }


def check_endpoints(machines, symbols, payload):
    count = 0
    angles = ((0, 0, 0), (0, 1024, 0), (-127, -1023, 381), (341, 32767, -623))
    for mode, drawn, hero, rotation in itertools.product(
        range(22), range(2), (0, 2, 3), angles
    ):
        state = setup(
            machines,
            symbols,
            mode=mode if mode != 15 else 2,
            hero=hero,
            angles=rotation,
            pitch=-73,
        )
        pose = mode * 64 + drawn * 32
        expected = {at: bytearray(contents) for at, contents in state.items()}
        for index, xyz in enumerate(
            transformed(state, symbols, payload, pose, 1, machines[0].trig, -73)
        ):
            patch(expected, RESULT + index * 16, struct.pack("<3i", *xyz))
        execute(machines, state, "endpoints", pose=pose, preferred=1, expected=expected)
        count += 1
    for row, variant, target, preferred, rotation in itertools.product(
        range(7), range(4), (0, 1), (0, 1), angles
    ):
        state = setup(
            machines,
            symbols,
            mode=15,
            action=0x920 + row,
            hero=variant,
            target=target,
            kind=19,
            angles=rotation,
        )
        pose = STEALTH + row * 128 + variant * 32
        expected = {at: bytearray(contents) for at, contents in state.items()}
        for index, xyz in enumerate(
            transformed(state, symbols, payload, pose, preferred, machines[0].trig)
        ):
            patch(expected, RESULT + index * 16, struct.pack("<3i", *xyz))
        execute(
            machines,
            state,
            "endpoints",
            pose=pose,
            preferred=preferred,
            expected=expected,
        )
        count += 1
    return count


def expected_update(state, symbols, payload, action, drawn):
    table = IDLE if action < 0x100 else READY
    mask = 15 if action < 0x100 else 31
    mode = struct.unpack_from("<i", payload, table + (action & mask) * 4)[0]
    if action < 0x100:
        word(state, symbols["CameraOrbitAngle"], 0)
    word(state, symbols["CameraMode"], mode)
    word(state, symbols["CameraLastMode"], mode)
    half(state, symbols["CameraSnap"], 0)
    half(state, symbols["CameraAimYaw"], 0)
    half(state, symbols["CameraAimPitch"], 0)
    before = struct.unpack("<6i", peek(state, REFERENCE, 24))
    delta = struct.unpack("<6i", DIFFERENCE)
    patch(
        state,
        REFERENCE,
        struct.pack(
            "<6i", *(signed(a + b) for a, b in zip(before, delta, strict=True))
        ),
    )
    return mode * 64 + drawn * 32


def check_modes(machines, symbols, payload):
    count = 0
    for action, drawn in itertools.product(range(0x200), range(2)):
        state = setup(machines, symbols, action=action, drawn=drawn)
        if action & 1:
            word(state, symbols["CameraLastMode"], 15, machines)
        pose = expected_update(state, symbols, payload, action, drawn)
        execute(machines, state, "update", expected=state)
        for machine in machines:
            if (
                len(machine.placements) != 1
                or machine.placements[0][2] != payload[pose : pose + 32]
            ):
                raise ValueError(
                    f"camera mode selected the wrong pose for {action:#x}/{drawn}"
                )
        count += 1
    # Keep the reference view, last mode and counters live between input changes.
    ticks = 0
    for drawn in range(2):
        state = setup(machines, symbols, drawn=drawn)
        for _ in range(3):
            for action in (*range(16), *range(0x100, 0x120)):
                half(state, ACTOR + 120, action, machines)
                pose = expected_update(state, symbols, payload, action, drawn)
                execute(machines, state, "update", expected=state)
                if any(
                    machine.placements[0][2] != payload[pose : pose + 32]
                    for machine in machines
                ):
                    raise ValueError("carried camera mode selected the wrong pose")
                ticks += 1
    return count, ticks


def check_selections(machines, symbols, payload):
    count = 0
    cases = [
        (seed, preferred, miss, seed % 3, seed % 7, seed & 1, 0)
        for seed, preferred, miss in itertools.product(range(16), (0, 1), range(9))
    ]
    cases += [
        (3, preferred, miss, hero, row, target, 19)
        for preferred, miss, hero, row, target in itertools.product(
            (-7, 2), (0, 8), (-1, 0, 1, 2, 3), range(7), (0, 1)
        )
    ]
    for seed, preferred, miss, hero, row, target, kind in cases:
        state = setup(
            machines,
            symbols,
            mode=15,
            action=0x920 + row,
            hero=hero,
            target=target,
            kind=kind,
            seed=seed,
            angles=(-103, 811, 257),
        )
        fractions = (4095,) * miss + (4096,) * 9
        probes = []
        next_seed = seed
        selected = None

        def random_value():
            nonlocal next_seed
            next_seed = (next_seed * 0x41C64E6D + 12345) & 0xFFFFFFFF
            return next_seed >> 16 & 32767

        def probe(pose, preferred):
            probes.append((pose, preferred))
            return fractions[len(probes) - 1] >= 4096

        if preferred and random_value() & 1:
            pose = STEALTH + row * 128 + (hero if hero < 3 else 0) * 32
            if probe(pose, 1):
                selected = pose
        if selected is None:
            start = random_value() % 7
            for index in range(7):
                pose = STEALTH + ((start + index) % 7) * 128 + 96
                if probe(pose, 0):
                    selected = pose
                    break
        if selected is None:
            selected = STEALTH + (row if preferred else 2) * 128 + 96
        clips = []
        for pose, probe_preferred in probes:
            points = transformed(
                state, symbols, payload, pose, probe_preferred, machines[0].trig
            )
            clips.append(("clip", *(struct.pack("<3i", *xyz) for xyz in points[2:])))
        expected = {at: bytearray(contents) for at, contents in state.items()}
        patch(expected, RESULT, DIFFERENCE)
        word(expected, symbols["RandomSeed"], next_seed)
        for machine in machines:
            machine.fractions = fractions
        execute(machines, state, "select", preferred=preferred, expected=expected)
        for machine in machines:
            if (
                machine.clips != clips
                or len(machine.placements) != 1
                or machine.placements[0][2] != payload[selected : selected + 32]
            ):
                raise ValueError(
                    f"stealth table selection/transform differs: {seed, preferred, miss, hero, row, target, kind}"
                )
        count += 1
    return count


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("game.exe", specs)
    symbols = {
        **MAIN_SYMBOLS,
        **{
            name: int(value, 16)
            for name, value in re.findall(
                r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
                (ROOT / "config/game.exe.symbols.ld").read_text(),
            )
        },
    }
    start = TABLE - 0x80011800
    payload = original[start : start + TABLE_BYTES]
    code = source_image(payload)
    machines = [
        CameraDataMachine(original, symbols, payload),
        CameraDataMachine(rebuilt, symbols, payload),
        CameraDataMachine(rebuilt, symbols, payload, code),
    ]
    endpoints = check_endpoints(machines, symbols, payload)
    print(
        f"Camera tables: {endpoints} complete endpoint/matrix/output-pad cases pass",
        flush=True,
    )
    modes, ticks = check_modes(machines, symbols, payload)
    print(
        f"Camera tables: {modes} dispatch cases and {ticks} carried updates pass",
        flush=True,
    )
    selections = check_selections(machines, symbols, payload)
    print(
        f"Camera tables: {selections} stealth search/RNG/actual-transform cases pass",
        flush=True,
    )
    print(
        "Retail/rebuilt/independent C agree with poisoned original tables, full state/guards and ABI; supplied boundaries remain explicit"
    )


if __name__ == "__main__":
    main()
