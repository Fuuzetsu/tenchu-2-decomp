#!/usr/bin/env python3
"""Check map-object screen acceptance and ambient sound timing.

Real matrix/COP2 transport, scalar culling, counters and RNG execute. The shared
projection fixture supplies RTPS output; VSync sampling and sound calls are
observed boundaries. These checks do not validate GTE arithmetic, pixels or play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_idle import next_random
from check_actor_setup import read
from check_actor_thinking import SEED, ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_map_culling import MATRIX, ROTATION
from check_map_models import owned
from check_map_objects import number
from check_model_vertices import projected_triangles
from check_sprite_spawns import half
from check_water_effects import peek

SCREEN, SOUND, PROJECT, VSYNC, PLAY = (
    0x8004F168,
    0x8004FA90,
    0x80070D60,
    0x8006AA90,
    0x8001ECB4,
)
SCRATCH, SEQUENCE, PREVIOUS = 0x1F800000, 0x8008E9BC, 0x8008E96C
POSITION, PHASE, DRAFT_SCREEN, DRAFT_SOUND = (
    0x80150008,
    0x80151008,
    0x801A0000,
    0x801B0000,
)


class PresentationMachine(ThinkingMachine):
    def __init__(self, image, drafts=()):
        super().__init__(image)
        self.cpu.mem_map(SCRATCH, 4096)
        self.events, self.mutations = [], {}
        self.tick, self.screen_mutation = 0, None
        self.screen_entry, self.sound_entry = SCREEN, SOUND
        for entry, code in drafts:
            put(self, entry, code)
        if drafts:
            self.screen_entry, self.sound_entry = DRAFT_SCREEN, DRAFT_SOUND
        for entry in (VSYNC, PLAY, PROJECT):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        first, second = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2)]
        if address == PROJECT:
            if first != SCRATCH:
                raise ValueError("object projection did not use the scratch point")
            self.events.append(("project",))
            if self.screen_mutation is not None:
                cpu.mem_write(SCRATCH + 12, struct.pack("<2h", *self.screen_mutation))
            return
        if address == VSYNC:
            event = ("vsync", signed(first))
        else:
            event = ("sound", first, short(second), read(self, first, "<4i"))
        self.events.append(event)
        for target, contents in self.mutations.get(event[0], ()):
            put(self, target, contents)
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.tick & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


SCREEN_SYMBOLS = {"MapViewRotation": ROTATION, "ProjectVertexGte": PROJECT}


def screen_case(
    machines, position, result, mutation=None, matrix=MATRIX, *, symbols=SCREEN_SYMBOLS
):
    initial = bytes((i * 37 + 23) & 255 for i in range(1024))
    expected_scratch = bytearray(initial)
    struct.pack_into("<3h", expected_scratch, 0, *map(short, position))
    expected_input = bytes(expected_scratch[:8])
    limits = (320, 256) if mutation is None else mutation
    struct.pack_into("<2h", expected_scratch, 12, *limits)
    struct.pack_into("<2h", expected_scratch, 8, *map(short, result[:2]))
    accepted = abs(short(result[0])) <= limits[0] and abs(short(result[1])) <= limits[1]
    expected = owned((), ((symbols["MapViewRotation"] - 8, 48),))
    patch(expected, symbols["MapViewRotation"], matrix)
    initial_controls = [0x12345678 + i for i in range(32)]
    expected_controls = [
        *struct.unpack("<5I", matrix[:20]),
        0,
        0,
        0,
        *initial_controls[8:],
    ]
    for machine in machines:
        for address, contents in expected.items():
            put(machine, address, bytes(contents))
        machine.cpu.mem_write(SCRATCH, initial)
        machine.events.clear()
        machine.screen_mutation = mutation
        controls = initial_controls[:]
        entry = machine.screen_entry
        with projected_triangles(
            machine,
            entry,
            [[result]],
            code_ranges=(
                (entry, entry + 272),
                (symbols["ProjectVertexGte"], symbols["ProjectVertexGte"] + 20),
            ),
            controls=controls,
        ) as inputs:
            actual = machine.checked_call(entry, *position)
        if actual != int(accepted) or inputs != [expected_input]:
            raise ValueError(
                f"object projection input/acceptance differs: {position, result, mutation}"
            )
        if machine.events != [("project",)] or controls != expected_controls:
            raise ValueError("object projection matrix setup or SDK call count differs")
        if bytes(machine.cpu.mem_read(SCRATCH, 1024)) != expected_scratch:
            raise ValueError("object projection scratch fields/pads/guards differ")
        verify([machine], expected)


def check_screen(machines, *, symbols=SCREEN_SYMBOLS):
    cases = list(
        itertools.product(
            (
                (0, 0, 0),
                (-32768, 32767, -1),
                (65536, 65537, 65535),
                (0x7FFFFFFF, -0x80000000, 32768),
            ),
            (
                (0, 0, 0),
                (320, 256, 65535),
                (-320, -256, 1),
                (321, 0, 2),
                (-321, 0, 3),
                (0, 257, 4),
                (0, -257, 5),
                (-32768, 0, 6),
                (0, -32768, 7),
                (32767, 32767, 8),
                (65536, 65536, 9),
            ),
        )
    )
    for position, result in cases:
        screen_case(machines, position, result, symbols=symbols)
    for limits, result in itertools.product(
        ((0, 0), (-1, 256), (320, -1), (32767, 32767)),
        ((0, 0, 0), (320, 256, 123), (-32768, 0, 65535)),
    ):
        screen_case(machines, (12, -34, 56), result, limits, symbols=symbols)
    screen_case(
        machines,
        (1, 2, 3),
        (0, 0, 123),
        matrix=bytes((i * 47 + 31) & 255 for i in range(32)),
        symbols=symbols,
    )
    return len(cases) + 13


def sound_case(
    machines,
    *,
    kind=17,
    sequence=128,
    phase=0,
    previous=123,
    ticks=(147,),
    seed=1,
    change=None,
    alias=False,
    alternating=False,
):
    expected = owned(
        (),
        (
            (POSITION - 8, 32),
            (PHASE - 8, 20),
            (SEQUENCE - 8, 20),
            (PREVIOUS - 8, 20),
            (SEED - 8, 20),
        ),
    )
    phase_address = PREVIOUS if alias else PHASE
    patch(expected, POSITION, struct.pack("<4i", -0x80000000, 12345, 0x7FFFFFFF, -9876))
    word(expected, PREVIOUS, previous)
    word(expected, SEED, seed)
    half(expected, SEQUENCE, sequence)
    half(expected, phase_address, phase)
    if alternating:
        half(expected, PHASE + 4, 20)
    mutations = {}
    if change == "sample":
        mutations["vsync"] = [
            (phase_address, struct.pack("<h", -32768)),
            (PREVIOUS, struct.pack("<I", 0xFFFF1234)),
        ]
    elif change == "sound":
        mutations["sound"] = [
            (phase_address, struct.pack("<h", -12345)),
            (PREVIOUS, struct.pack("<I", 0x7FFFFFFF)),
        ]
    for machine in machines:
        machine.events.clear()
        machine.random.clear()
        machine.mutations = mutations
        for address, contents in expected.items():
            put(machine, address, bytes(contents))
    events, random_seeds = [], []

    def value(address, fmt="<h"):
        return number(expected, address, fmt)

    def emit(event):
        events.append(event)
        for address, contents in mutations.get(event[0], ()):
            patch(expected, address, contents)

    def play():
        emit(
            (
                "sound",
                POSITION,
                0x2E,
                struct.unpack("<4i", peek(expected, POSITION, 16)),
            )
        )

    for index, tick in enumerate(ticks):
        if alternating:
            phase_address = PHASE + (index & 1) * 4
        if signed(kind) == 16 and short(sequence) == 128:
            half(expected, phase_address, (value(phase_address) + 1) & 127)
            if value(phase_address) == 0:
                random_seeds.append(value(SEED, "<I"))
                new_seed, random = next_random(value(SEED, "<I"))
                word(expected, SEED, new_seed)
                if random & 1:
                    half(expected, phase_address, 63)
                if value(phase_address) == 0:
                    play()
                    half(expected, phase_address, 1)
        elif signed(kind) == 17:
            emit(("vsync", -1))
            half(
                expected,
                phase_address,
                value(phase_address) + tick - value(PREVIOUS, "<I"),
            )
            word(expected, PREVIOUS, tick)
            phase_value = value(phase_address) & 127
            half(expected, phase_address, phase_value)
            if phase_value > 23:
                play()
                half(expected, phase_address, 0)
        for machine in machines:
            machine.tick = tick
            machine.checked_call(machine.sound_entry, POSITION, kind, phase_address)
            if machine.events != events or machine.random != random_seeds:
                raise ValueError(
                    f"object sound calls/RNG differ: {kind, sequence, phase, previous, ticks, seed, change, alias}"
                )
            verify([machine], expected)


def check_sound(machines):
    cases = [
        dict(kind=kind, sequence=sequence, phase=phase, seed=seed)
        for kind, sequence, phase, seed in itertools.product(
            (0, 16, 17, 65552, 65553, -1),
            (127, 128, 129, 65664),
            (-32768, -1, 0, 23, 24, 63, 126, 127, 32767),
            (1, 3),
        )
    ]
    cases += [
        dict(previous=previous, ticks=(tick,), phase=phase)
        for previous, tick, phase in itertools.product(
            (0, 65535, 0x7FFFFFFF, 0xFFFFFFFF),
            (0, 23, 24, 127, 128, 65536, -1, -0x80000000),
            (-32768, -1, 0, 127),
        )
    ]
    cases += [
        dict(kind=16, phase=127, seed=seed, ticks=tuple(range(260)))
        for seed in (0, 1, 3, 0xFFFFFFFF)
    ]
    cases += [
        dict(phase=phase, ticks=(123, 146, 147, 170, 171, 298, 299, 65536, 0))
        for phase in (0, 127)
    ]
    cases += [
        dict(kind=kind, phase=127, change=change)
        for kind, change in itertools.product((16, 17), ("sample", "sound"))
    ]
    cases += [
        dict(
            kind=kind,
            previous=0x12345678,
            phase=127,
            ticks=(65535, 65536, 65560),
            alias=True,
        )
        for kind in (16, 17)
    ]
    cases += [
        dict(alternating=True, previous=previous, ticks=ticks)
        for previous, ticks in (
            (123, (130, 140, 147, 170, 171, 194)),
            (65535, (65536, 65537, 65560, 0, -1, 128)),
        )
    ]
    for options in cases:
        try:
            sound_case(machines, **options)
        except Exception as error:
            raise ValueError(f"map-object sound case failed: {options}") from error
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError(
            "run the exact GAME.EXE build before object presentation checks"
        )
    screen = compile_fixture(ROOT / "src/game.exe/map_object_screen.c", DRAFT_SCREEN)
    sound = compile_fixture(
        ROOT / "src/game.exe/map_object_sound.c",
        DRAFT_SOUND,
        ("PreviousMapObjectVSync",),
    )
    machines = [
        PresentationMachine(original),
        PresentationMachine(rebuilt),
        PresentationMachine(rebuilt, ((DRAFT_SCREEN, screen), (DRAFT_SOUND, sound))),
    ]
    screens = check_screen(machines)
    sounds = check_sound(machines)
    print(
        f"Map-object presentation: {screens} screen and {sounds} sound cases pass retail/rebuilt/independently linked C"
    )


if __name__ == "__main__":
    main()
