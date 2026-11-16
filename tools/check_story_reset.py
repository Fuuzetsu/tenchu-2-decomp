#!/usr/bin/env python3
"""Check retained event-motion reset, live records and real tangent helpers.

Uses the existing owned-state/ABI fixture. No caller of this retained entry has
been identified; these checks do not establish an active playback reset path.
"""

import hashlib
import itertools
import json
import struct

import unicorn

from build import compile_fixture
from check_backgrounds import value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, signed
from check_graphics import put
from check_map_models import owned
from check_sprite_spawns import half
from check_story_camera import FRAME, MOTION, SCRIPT
from check_story_motion import (
    ACTOR,
    CLIP,
    CODE,
    POSITION,
    ROTATION,
    StoryMotionMachine,
    expected_tangents,
)
from check_water_effects import peek

RESET, BLOCKS, CAMERA_BLOCK, ACTORS = 0x800D29F0, 0x800D7CA8, 0x800D7DB8, 0x800D7E30
FACES, EXPRESSIONS, EFFECTS = 0x800D7E38, 0x800D8184, 0x800D7E1C


class ResetMachine(StoryMotionMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image, module, replacements)
        self.helper_changes = {}
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=RESET, end=RESET)

    def boundary(self, cpu, address, size, data):
        super().boundary(cpu, address, size, data)
        if address in (POSITION, ROTATION):
            for at, changed in self.helper_changes.get(len(self.events) - 1, ()):
                put(self, at, changed)


def block(slot):
    return CLIP + 0x100 + slot * 0x700


def reset_state(actors, parts, flags):
    state = owned((), ((MOTION - 8, 0x6E8), (CLIP - 8, 0x10010), (ACTOR - 8, 0x8010)))
    word(state, SCRIPT, CLIP)
    word(state, CLIP, actors)
    word(state, CLIP + 76, 0x73)
    word(state, CLIP + 80, 0xFFFFFF80)
    word(state, CAMERA_BLOCK, block(0))
    word(state, ACTORS, ACTOR)
    for slot in range(33):
        motion = MOTION if slot == 0 else ACTOR + (slot - 1) * 488
        header = block(slot)
        patch(
            state,
            header + 4,
            struct.pack(
                "<3i", signed(0x7FFFFFFF - slot), -1009 - slot * 7, 2323 + slot * 11
            ),
        )
        word(state, motion + 0x1D8, header + 16)
        half(state, header + 18, flags | 60)
        half(state, header + 20, 1 if slot == 0 else parts)
        if slot:
            word(state, BLOCKS + (slot - 1) * 4, header)
        for joint in range(21):
            track = header + 0x100 + joint * 64
            word(state, header + 28 + joint * 4, track)
            for key, coordinates in enumerate(
                (
                    (32767, -32768, -1),
                    (-32768, 32767, 1),
                    (1071, -2091, 32767),
                    (-3101, 1091, -32768),
                )
            ):
                patch(
                    state,
                    track + key * 8,
                    struct.pack("<3hH", *coordinates, flags | key * 20),
                )
    patch(state, ACTOR + 0x4000, peek(state, ACTOR, 32 * 488))
    return state


def expected_reset(state, changes):
    events = []

    def helper(entry, control, option):
        events.append((entry, control, option))
        for at, changed in changes.get(len(events) - 1, ()):
            patch(state, at, changed)
        expected_tangents(state, entry, control)

    word(state, FRAME, -90)
    script = value(state, SCRIPT)
    word(state, EXPRESSIONS, script + value(state, script + 76))
    word(state, EFFECTS, script + value(state, script + 80))
    for index in range(32):
        word(state, FACES + index * 8, 0)
        word(state, FACES + index * 8 + 4, 128)
    camera = value(state, CAMERA_BLOCK)
    for axis in range(3):
        word(state, MOTION + 16 + axis * 4, value(state, camera + 4 + axis * 4))
    for axis in (2, 1, 0):
        word(state, MOTION + axis * 4, 0)
    animation = value(state, MOTION + 0x1D8)
    for index in range(2):
        word(state, MOTION + 28 + index * 20, value(state, animation + 12 + index * 4))
    for index in range(2):
        half(state, MOTION + 38 + index * 20, value(state, animation + 2, "<H") & 8191)
    helper(POSITION, MOTION + 28, 0)
    helper(ROTATION, MOTION + 48, 0)
    actor = 0
    while actor < signed(value(state, value(state, SCRIPT)) - 1):
        if actor >= 32:
            raise ValueError("reset fixture exceeded its thirty-two actors")
        motion = value(state, ACTORS) + actor * 488
        for axis in range(3):
            header = value(state, BLOCKS + actor * 4)
            word(state, motion + 16 + axis * 4, value(state, header + 4 + axis * 4))
        for axis in (2, 1, 0):
            word(state, motion + axis * 4, 0)
        animation = value(state, motion + 0x1D8)
        word(state, motion + 28, value(state, animation + 12))
        half(state, motion + 38, value(state, animation + 2, "<H") & 8191)
        helper(POSITION, motion + 28, 1)
        joint = 0
        while joint < value(
            state, value(state, value(state, ACTORS) + actor * 488 + 0x1D8) + 4, "<h"
        ):
            if joint >= 20:
                raise ValueError("reset fixture exceeded its twenty joint controls")
            motion = value(state, ACTORS) + actor * 488
            control = motion + 48 + joint * 20
            animation = value(state, motion + 0x1D8)
            word(state, control, value(state, animation + 16 + joint * 4))
            animation = value(state, motion + 0x1D8)
            half(state, control + 10, value(state, animation + 2, "<H") & 8191)
            helper(ROTATION, control, 1)
            joint += 1
        actor += 1
    return events


def reset_case(machines, actors, parts, flags=0, changes=None):
    changes = changes or {}
    state = reset_state(actors, parts, flags)
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
        machine.events.clear()
        machine.helper_changes = changes
    events = expected_reset(state, changes)
    for machine in machines:
        machine.checked_call(RESET)
        if machine.events != events:
            raise ValueError(
                f"story reset helper calls differ: {actors}, {parts}, {flags:#x}; {machine.events} != {events}"
            )
    verify(machines, state)


def check():
    specs = json.loads((ROOT / "config/images.json").read_text())
    originals, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        spec = specs[target]
        original = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(original).hexdigest() != spec["sha256"] or result != original:
            raise ValueError(f"run the exact {target} build before story reset checks")
        originals.append(original)
        rebuilt.append(result)
    replacements = []
    for entry, source, at in (
        (RESET, "story_reset.c", CODE),
        (POSITION, "story_spline_control.c", CODE + 0x1000),
    ):
        replacements.append(
            (
                entry,
                at,
                compile_fixture(
                    ROOT / "src/game/event.bin" / source, at, target="game/event.bin"
                ),
            )
        )
    replacements.append((ROTATION, CODE + 0x1000 + 424, b""))
    machines = [
        ResetMachine(*originals),
        ResetMachine(*rebuilt),
        ResetMachine(*originals, replacements),
    ]
    count = 0
    for actors, parts, flags in itertools.product(
        (-2147483647, -1, 0, 1, 2, 4), (-32768, -1, 0, 1, 3, 20), range(0, 65536, 8192)
    ):
        reset_case(machines, actors, parts, flags)
        count += 1
    for flags in (0, 0xE000):
        reset_case(machines, 33, 20, flags)
        count += 1
    for actors, parts, changes in (
        (4, 3, {0: [(CLIP, struct.pack("<I", 1))]}),
        (1, 3, {1: [(CLIP, struct.pack("<I", 4))]}),
        (4, 3, {2: [(ACTORS, struct.pack("<I", ACTOR + 0x4000))]}),
        (2, 3, {3: [(block(1) + 20, struct.pack("<h", -1))]}),
        (2, 1, {3: [(block(1) + 20, struct.pack("<h", 3))]}),
        (2, 3, {3: [(ACTOR + 0x1D8, struct.pack("<I", block(2) + 16))]}),
        (2, 3, {3: [(block(1) + 18, struct.pack("<H", 0xE005))]}),
        (2, 3, {3: [(CLIP, struct.pack("<I", 4))]}),
        (4, 3, {3: [(ACTORS, struct.pack("<I", ACTOR + 0x4000))]}),
        (4, 3, {3: [(BLOCKS + 4, struct.pack("<I", block(3)))]}),
    ):
        reset_case(machines, actors, parts, changes=changes)
        count += 1
    print(
        f"Story reset: {count} cases pass retail/rebuilt/independent C; signed counts, all 32 actors/20 joints, packed flags, relative cursors, untouched pad/fields, live actor/header/control pointers, real tangents, guarded memory and ABI; retained entry has no identified caller"
    )


if __name__ == "__main__":
    check()
