#!/usr/bin/env python3
"""Check the event camera with story interpolation and the existing SDK GTE model.

SDK matrix construction, save/restore and transformation execute directly. View
submission is a recorded boundary; these are not rendering or ordinary-play tests.
"""

from collections import Counter
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_backgrounds import value
from check_camera_terrain import REFERENCE, VIEW, CameraMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half
from check_sdk_stack import source_pack
from check_story_motion import (
    CLIP,
    CODE,
    EVALUATE,
    GET_POSITION,
    GET_ROTATION,
    POSITION,
    ROTATION,
    STACK_WORD,
    TEMP,
    TRACK,
    StoryMotionMachine,
    expected_interpolation,
    expected_tangents,
)
from check_water_effects import peek

UPDATE, MOTION, SCRIPT, FRAME, PAUSED = (
    0x800D2C7C,
    0x800D7AB8,
    0x800D7CA0,
    0x800D8188,
    0x800D7D30,
)
MATRIX, PUSH, POP = 0x80070490, 0x80070000, 0x800700A4
SET_ROTATION, SET_TRANSLATION, TRANSFORM = 0x800702C0, 0x800702F0, 0x800703A0
DEPTH, MATRIX_STACK, TRIG = 0x80088CD4, 0x80088CD8, 0x80088FD8
STACK = 0x801FF000 - 112


class StoryCameraMachine(StoryMotionMachine):
    def __init__(self, image, module, replacements=(), sdk_sources=()):
        super().__init__(image, module, replacements)
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.control, self.gte = self.gte_control, self.gte_data
        self.sdk_calls = []
        self.sdk_routes, self.sdk_original, self.sdk_entries = {}, {}, Counter()
        for at, code, entries in sdk_sources:
            # Keep the recorder's existing bounded COP2 bank/model for both
            # lanes. The standalone stack suite separately relocates its data.
            self.load_source(at, code)
            for entry, offset in entries:
                self.sdk_routes[entry] = at + offset
                self.sdk_original[at + offset] = entry
        self.trig = list(struct.iter_unpack("<2h", get(self, TRIG, 4096 * 4)))
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=UPDATE, end=UPDATE)
        for entry in (
            MATRIX,
            PUSH,
            POP,
            SET_ROTATION,
            SET_TRANSLATION,
            TRANSFORM,
            VIEW,
        ):
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.sdk, begin=entry, end=entry)
            if entry in self.sdk_routes:
                at = self.sdk_routes[entry]
                self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.sdk, begin=at, end=at)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.sdk_cop2, begin=0x8006FCC0, end=0x80074550
        )
        for at, code, entries in sdk_sources:
            if entries:
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE,
                    self.sdk_cop2,
                    begin=at,
                    end=at + len(code) - 4,
                )

    sqrt_hook = CameraMachine.sqrt_hook
    put_data = CameraMachine.put_data

    def sdk_cop2(self, cpu, address, size, data):
        if address not in self.sdk_routes:
            CameraMachine.cop2(self, cpu, address, size, data)

    def sdk(self, cpu, address, size, data):
        if address in self.sdk_routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.sdk_routes[address])
            return
        address = self.sdk_original.get(address, address)
        self.sdk_entries[address] += 1
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if address == MATRIX:
            event = (address, args[:2], get(self, args[0], 8))
        elif address == PUSH:
            event = (address, tuple(self.control[:8]), get(self, DEPTH, 4))
        elif address == POP:
            event = (address, args[0])
        elif address in (SET_ROTATION, SET_TRANSLATION):
            event = (address, args[0], get(self, args[0], 32))
        elif address == TRANSFORM:
            event = (address, args, get(self, args[0], 8))
        else:
            event = (address, args[0], get(self, args[0], 32))
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
        self.sdk_calls.append(event)


def rotation_matrix(angles, trig):
    # Scalar RotMatrixYXZ reference from the existing PC math implementation.
    def pair(angle):
        sine, cosine = trig[abs(angle) & 4095]
        return (-sine if angle < 0 else sine), cosine

    sx, cx = pair(angles[0])
    sy, cy = pair(angles[1])
    sz, cz = pair(angles[2])

    def mul(a, b):
        return signed(a * b) >> 12

    sysx, cysx = mul(sy, sx), mul(cy, sx)
    return tuple(
        map(
            short,
            (
                mul(cy, cz) + mul(sysx, sz),
                -mul(cy, sz) + mul(sysx, cz),
                mul(sy, cx),
                mul(sz, cx),
                mul(cz, cx),
                -sx,
                -mul(sy, cz) + mul(cysx, sz),
                mul(sy, sz) + mul(cysx, cz),
                mul(cy, cx),
            ),
        )
    )


def camera_state(flags, duration, elapsed, paused, depth):
    state = owned(
        (),
        (
            (0, 16),
            (CLIP - 8, 0x4010),
            (MOTION - 8, 0x300),
            (FRAME - 8, 20),
            (REFERENCE - 8, 48),
            (MATRIX_STACK - 16, 672),
        ),
    )
    word(state, SCRIPT, CLIP)
    word(state, CLIP + 8, 60)
    word(state, FRAME, elapsed)
    word(state, PAUSED, paused)
    word(state, DEPTH, depth)
    patch(state, MOTION, struct.pack("<3iI", -17, 223, -999, 0x12345678))
    patch(state, MOTION + 16, struct.pack("<3i", 0x7FFFFFF0, -0x7FFFFFF0, 12345))
    patch(state, REFERENCE, struct.pack("<8I", 101, 202, 303, 404, 505, 606, 707, 0))
    for index in range(2):
        track, control = TRACK + index * 64, MOTION + 28 + index * 20
        for key, xyz in enumerate(
            (
                (32767, -32768, 131),
                (-32768, 32767, -145),
                (17001, -9001, 32767),
                (-31001, 4101, -32768),
            )
        ):
            patch(state, track + key * 8, struct.pack("<3hH", *xyz, key * 20 | flags))
        word(state, control, track + 8)
        half(state, control + 10, duration)
        expected_tangents(state, POSITION if index == 0 else ROTATION, control)
    return state


def expected_camera(state, frame, basis, trig, controls):
    events, interpolations, calls = [], [], []
    state[TEMP] = bytearray(struct.pack("<I", STACK_WORD) * 8)

    def sample(entry, output, control, option, local):
        interpolations.append(
            (entry, STACK + local, control, short(frame) & 0xFFFFFFFF, option)
        )
        result, more = expected_interpolation(
            state, entry, output, control, frame, option, basis
        )
        events.extend(more)
        for event in more:
            if event[0] != EVALUATE:
                continue
            key = struct.unpack("<8h", event[3])
            tangent = struct.unpack("<3h", peek(state, control + 4, 6))
            coefficients = tuple(
                value
                for axis in range(3)
                for value in (key[axis], key[axis + 4], tangent[axis])
            )
            controls[:5] = struct.unpack("<5I", struct.pack("<10h", *coefficients, 0))
        return result

    if value(state, FRAME, "<i") < value(
        state, value(state, SCRIPT) + 8, "<i"
    ) and not value(state, PAUSED, "<h"):
        result = sample(GET_POSITION, TEMP, MOTION + 28, 0, 24)
        if result >= 0:
            for axis in range(3):
                position = (
                    value(state, MOTION + 16 + axis * 4)
                    + value(state, TEMP + axis * 4)
                    - value(state, MOTION + axis * 4)
                )
                word(state, MOTION + 16 + axis * 4, position)
                word(state, REFERENCE + axis * 4, position)
            if result == 0:
                patch(state, MOTION, peek(state, TEMP, 16))
            else:
                for axis in (2, 1, 0):
                    word(state, MOTION + axis * 4, 0)
        result = sample(GET_ROTATION, TEMP + 16, MOTION + 48, 1, 16)
        if result >= 0:
            rotation = peek(state, TEMP + 16, 8)
            matrix = rotation_matrix(struct.unpack("<4h", rotation)[:3], trig)
            encoded = struct.pack("<9hH3i", *matrix, STACK_WORD >> 16, 0, 0, 0)
            depth = value(state, DEPTH)
            calls += [
                (MATRIX, (STACK + 16, STACK + 40), rotation),
                (PUSH, tuple(controls[:8]), struct.pack("<I", depth)),
                (SET_ROTATION, STACK + 40, encoded),
                (SET_TRANSLATION, STACK + 40, encoded),
                (
                    TRANSFORM,
                    (STACK + 16, STACK + 72, 0),
                    struct.pack("<3hH", 0, 0, 4096, STACK_WORD >> 16),
                ),
                (POP, 1),
            ]
            patch(state, MATRIX_STACK + depth, struct.pack("<8I", *controls[:8]))
            word(state, 0, controls[31])
            for axis in range(3):
                word(
                    state,
                    REFERENCE + 12 + axis * 4,
                    value(state, REFERENCE + axis * 4) + matrix[axis * 3 + 2],
                )
    calls.append((VIEW, REFERENCE, peek(state, REFERENCE, 32)))
    del state[TEMP]
    return events, interpolations, calls


def camera_case(machines, frames, flags=0, duration=60, elapsed=0, paused=0, depth=0):
    state = camera_state(flags, duration, elapsed, paused, depth)
    controls = [(0x12345678 + index * 0x1010101) & 0xFFFFFFFF for index in range(32)]
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
        machine.control[:] = controls
        machine.gte[:] = [0] * 32
    for frame in frames:
        expected = expected_camera(
            state, frame, machines[0].basis, machines[0].trig, controls
        )
        for machine in machines:
            put(machine, 0x801FEE00, struct.pack("<I", STACK_WORD) * 128)
            machine.events.clear()
            machine.interpolations.clear()
            machine.sdk_calls.clear()
            machine.checked_call(UPDATE, frame)
            actual = machine.events, machine.interpolations, machine.sdk_calls
            if actual != expected or machine.control != controls:
                raise ValueError(
                    f"story camera calls/GTE differ: {frame}, {flags:#x}, {duration}, {elapsed}, {paused}, {depth}; {actual} != {expected}; {machine.control} != {controls}"
                )
        verify(machines, state)
        if not machines[0].gte == machines[1].gte == machines[2].gte:
            raise ValueError("story camera GTE data differs")
    return len(frames)


def check():
    specs = json.loads((ROOT / "config/images.json").read_text())
    originals, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        spec = specs[target]
        original = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(original).hexdigest() != spec["sha256"] or result != original:
            raise ValueError(f"run the exact {target} build before story camera checks")
        originals.append(original)
        rebuilt.append(result)
    replacements = []
    for entry, source, offset in (
        (UPDATE, "src/game/event.bin/story_camera.c", 0),
        (POSITION, "src/game/event.bin/story_spline_control.c", 0x1000),
        (GET_POSITION, "src/game/event.bin/story_position.c", 0x2000),
        (GET_ROTATION, "src/game/event.bin/story_rotation.c", 0x3000),
    ):
        at = CODE + offset
        replacements.append(
            (entry, at, compile_fixture(ROOT / source, at, target="game/event.bin"))
        )
    replacements.append((ROTATION, CODE + 0x1000 + 424, b""))
    machines = [
        StoryCameraMachine(*originals),
        StoryCameraMachine(*rebuilt),
        StoryCameraMachine(
            *originals,
            replacements,
            source_pack("game.exe", originals[0], relocate_data=False)[0],
        ),
    ]
    count = 0
    for flags, duration, depth in itertools.product(
        range(0, 65536, 8192), (0, 19, 59, 60), (0, 32, 608)
    ):
        count += camera_case(
            machines,
            (0, 7, 20, 41, 60, 61, 7, 0x80010007),
            flags,
            duration,
            depth=depth,
        )
    for elapsed, paused in itertools.product(
        (-0x80000000, -90, -1, 0, 59, 60, 61, 0x7FFFFFFF),
        (0, 1, -1, -32768, 32767, 0x10000),
    ):
        count += camera_case(machines, (7,), elapsed=elapsed, paused=paused)
    if not all(
        machines[0].sdk_entries[entry]
        for entry in (MATRIX, PUSH, POP, SET_ROTATION, SET_TRANSLATION, TRANSFORM)
    ) or any(m.sdk_entries != machines[0].sdk_entries for m in machines[1:]):
        raise ValueError("story camera SDK source was not exercised equally")
    print(
        f"Story camera: {count} carried/owned steps pass retail/rebuilt/independent event C and six SDK bodies; running gates, short frame, root overrun retention, rotation clamp, bounded GTE, matrix stack/low-memory writes, full guarded state and ABI; view submission is a boundary"
    )


if __name__ == "__main__":
    check()
