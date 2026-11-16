#!/usr/bin/env python3
"""Check JP event spline arithmetic with the existing owned-state/ABI fixture.

GAME.EXE and the loaded event module both execute at their retail addresses.
The third machine independently links the recovered helper C. These bounded
instruction cases are not evidence of rendered scenes or ordinary play.
"""

import hashlib
import itertools
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_backgrounds import value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, signed
from check_graphics import put
from check_map_models import owned
from check_motion import divide
from check_sprite_spawns import half

LOAD, POSITION, ROTATION = 0x800D0610, 0x800D3F5C, 0x800D4104
CODE, TRACK, CONTROL = 0x800F0000, 0x80110200, 0x80110600


class StoryMotionMachine(ThinkingMachine):
    def __init__(self, image, module, code=None):
        super().__init__(image)
        put(self, LOAD, module)
        self.code = code
        if code:
            put(self, CODE, code)
            for entry in (POSITION, ROTATION):
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
                )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, CODE + address - POSITION)


def expected_tangents(state, entry, control):
    first = value(state, control)

    def time(at):
        return value(state, at + 6, "<H") & 0x1FFF

    previous = first - 8 if time(first) else first
    second = first + 8
    following = (
        second + 8 if time(second) < value(state, control + 10, "<h") else second
    )
    interval = (time(second) - time(first)) * 256
    denominators = time(second) - time(previous), time(following) - time(first)
    scales = tuple(divide(interval, span) if span else 0 for span in denominators)
    sources = (
        ((second, first), (following, second))
        if entry == POSITION
        else ((second, previous), (following, first))
    )
    for axis in range(3):
        for slot, (left, right) in enumerate(sources):
            a, b = (value(state, at + axis * 2, "<h") for at in (left, right))
            component = a + b if entry == POSITION else a - b
            half(
                state,
                control + 4 + slot * 8 + axis * 2,
                signed(scales[slot] * component) >> 8,
            )


def tangent_case(machines, entry, times, duration, flags, coordinates, control=CONTROL):
    state = owned((), ((TRACK - 128, 1408),))
    for i, (time, xyz) in enumerate(zip(times, coordinates)):
        patch(state, TRACK + i * 8, struct.pack("<3hH", *xyz, time | flags[i]))
    word(state, control, TRACK + 8)
    half(state, control + 10, duration)
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
    expected_tangents(state, entry, control)
    for machine in machines:
        machine.checked_call(entry, control)
    try:
        verify(machines, state)
    except ValueError as error:
        raise ValueError(
            f"story tangent case {entry:#x}, {times}, {duration}, {flags}, {control:#x}"
        ) from error


def check_tangents(machines):
    coordinates = (
        (-32768, 32767, -1),
        (32767, -32768, 1),
        (-32768, -32768, -32767),
        (32767, 32767, 32766),
    )
    time_sets = (
        (0, 0, 0, 0),
        (0, 0, 1, 2),
        (0, 1, 2, 3),
        (0, 1, 63, 64),
        (0, 1, 8190, 8191),
        (8191, 8190, 1, 0),
        (5, 1, 5, 1),
        (8190, 0, 8191, 0),
        (1, 8191, 0, 8190),
    )
    checked = 0
    for entry, times, duration, flag in itertools.product(
        (POSITION, ROTATION),
        time_sets,
        (-32768, -1, 0, 1, 3, 8191, 32767),
        range(0, 65536, 8192),
    ):
        tangent_case(machines, entry, times, duration, (flag,) * 4, coordinates)
        checked += 1
    rng = random.Random(POSITION)
    for entry in (POSITION, ROTATION):
        for _ in range(256):
            tangent_case(
                machines,
                entry,
                tuple(rng.randrange(8192) for _ in range(4)),
                rng.randrange(-32768, 32768),
                tuple(rng.randrange(8) << 13 for _ in range(4)),
                tuple(
                    tuple(rng.randrange(-32768, 32768) for _ in range(3))
                    for _ in range(4)
                ),
            )
            checked += 1
        for offset, times in itertools.product(range(-20, 32, 4), time_sets):
            tangent_case(
                machines,
                entry,
                times,
                8191,
                (0, 0x2000, 0xC000, 0xE000),
                coordinates,
                TRACK + offset,
            )
            checked += 1
    return checked


def check():
    specs = json.loads((ROOT / "config/images.json").read_text())
    originals, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        spec = specs[target]
        original = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(original).hexdigest() != spec["sha256"] or result != original:
            raise ValueError(f"run the exact {target} build before story checks")
        originals.append(original)
        rebuilt.append(result)
    code = compile_fixture(ROOT / "src/game/event.bin/story_spline_control.c", CODE)
    machines = [
        StoryMotionMachine(*originals),
        StoryMotionMachine(*rebuilt),
        StoryMotionMachine(*originals, code),
    ]
    print(
        f"Story tangents: {check_tangents(machines)} cases pass retail/rebuilt/independent C; "
        "13-bit times, repeated/reversed keys, signed duration and product overflow, "
        "overlapping controls/keys, complete guarded state and returning ABI"
    )


if __name__ == "__main__":
    check()
