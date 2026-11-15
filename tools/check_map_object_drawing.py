#!/usr/bin/env python3
"""Check static-object culling, dispatch and model transforms against JP code.

Length, coordinate rotation and ambient timing execute. Sprite/flame/model draws
are observed boundaries. Screen replies are supplied except for explicit coupled
cases that run the recovered predicate with the existing RTPS response fixture.
This is CPU state/call-order evidence, not pixels or ordinary play.
"""

from contextlib import nullcontext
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
from check_geometry import MAP_LENGTH, ROOT, short, signed
from check_graphics import get, put
from check_map_culling import ALTERNATE, CAMERA_ACTOR, MATRIX, ROTATION, VIEW
from check_map_models import owned
from check_map_object_presentation import (
    PLAY,
    PREVIOUS,
    PROJECT,
    SCREEN,
    SCRATCH,
    SEQUENCE,
    SOUND,
    VSYNC,
    PresentationMachine,
)
from check_map_objects import COUNT, MODELS, STATIC, number
from check_model_vertices import projected_triangles
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

DRAW, UPDATE, MODEL_DRAW = 0x8004FB80, 0x80017FD0, 0x800183C0
ANIMATION, SPRITE, FLAME = 0x8004F27C, 0x8004F57C, 0x8004F750
MODE, ROTATE = 0x8008E4F0, 0x80070490
OBJECTS, OTHER_OBJECTS, POINTERS, MODEL_DATA, OTHER_POINTERS, HEADERS = (
    0x80140008,
    0x80141008,
    0x80150008,
    0x80151008,
    0x80152008,
    0x80153008,
)
ACTOR, POSITION, DRAFT, ROTATE_PART = 0x80154008, 0x80155008, 0x801C0000, 0x801E0000
GP = ("MapStaticObjectCount", "MapStaticObjects", "MapObjectModels")


class DrawingMachine(PresentationMachine):
    def __init__(self, image, draft=None):
        super().__init__(image)
        self.entry, self.probes, self.coupled = DRAW, 0, False
        self.replies = (1,)
        if draft is not None:
            self.entry = DRAFT
            put(self, DRAFT, draft)
        for entry in (
            MAP_LENGTH,
            SCREEN,
            SOUND,
            UPDATE,
            MODEL_DRAW,
            ANIMATION,
            SPRITE,
            FLAME,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in (VSYNC, PLAY, PROJECT):
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        skip = address in (MODEL_DRAW, ANIMATION, SPRITE, FLAME)
        if address == MAP_LENGTH:
            event = ("length", *map(signed, args[:3]))
        elif address == SCREEN:
            event = ("screen", *map(short, args[:3]))
            reply = self.replies[self.probes % len(self.replies)]
            self.probes += 1
            if not self.coupled:
                skip = True
                cpu.reg_write(mips.UC_MIPS_REG_V0, reply & 0xFFFFFFFF)
        elif address == SOUND:
            event = (
                "ambient",
                args[0],
                signed(args[1]),
                args[2],
                read(self, args[2], "<h")[0],
            )
        elif address == UPDATE:
            event = (
                "update",
                args[0],
                get(self, args[0], 88),
                read(self, MODE, "<H")[0],
            )
        elif address == MODEL_DRAW:
            event = (
                "model",
                args[0],
                get(self, args[0], 180),
                read(self, MODE, "<H")[0],
            )
        elif address == ANIMATION:
            event = (
                "animation",
                args[0],
                args[1],
                signed(args[2]),
                read(self, args[0], "<4i"),
            )
        elif address == SPRITE:
            event = ("sprite", args[0], args[1], read(self, args[0], "<4i"))
        else:
            event = (
                "flame",
                args[0],
                signed(args[1]),
                signed(args[2]),
                args[3],
                read(self, args[0], "<4i"),
            )
        self.events.append(event)
        for target, contents in self.mutations.get(event[0], ()):
            put(self, target, contents)
        if skip:
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def drawing_case(
    machines,
    math,
    *,
    objects=((0, (0, 0, 4000), 317, -511),),
    camera=(0, 0, 0),
    target=(0, 0, 10000),
    actor=(0, 0, 0),
    alternate=0,
    distance=16000,
    heights=(100, 699, 700),
    count=None,
    replies=(1,),
    sequence=128,
    seed=1,
    previous=123,
    tick=147,
    change=None,
    coupled=None,
):
    if count is None:
        count = len(objects)
    expected = owned(
        (),
        (
            (OBJECTS - 8, 32 * 24 + 16),
            (OTHER_OBJECTS - 8, 32 * 24 + 16),
            (POINTERS - 8, 32),
            (OTHER_POINTERS - 8, 32),
            (MODEL_DATA - 8, 3 * 256 + 16),
            (HEADERS - 8, 3 * 32 + 16),
            (ACTOR - 8, 376),
            (POSITION - 8, 32),
            (ALTERNATE - 8, 64),
            (VIEW - 8, 48),
            (ROTATION - 8, 48),
            (MODE - 8, 20),
            (CAMERA_ACTOR - 8, 20),
            (SEQUENCE - 8, 20),
            (PREVIOUS - 8, 20),
            (SEED - 8, 20),
        ),
    )
    word(expected, STATIC, OBJECTS)
    word(expected, MODELS, POINTERS)
    half(expected, COUNT + 4, count)
    half(expected, ALTERNATE, alternate)
    half(expected, SEQUENCE, sequence)
    word(expected, PREVIOUS, previous)
    word(expected, SEED, seed)
    patch(expected, VIEW, struct.pack("<6i", *map(signed, (*camera, *target))))
    patch(expected, ROTATION, MATRIX)
    word(expected, CAMERA_ACTOR, ACTOR)
    word(expected, ACTOR + 44, POSITION)
    patch(expected, POSITION, struct.pack("<3i", *map(signed, actor)))
    for i in range(3):
        word(expected, POINTERS + i * 4, MODEL_DATA + i * 256)
        word(expected, OTHER_POINTERS + i * 4, MODEL_DATA + (2 - i) * 256)
        word(expected, MODEL_DATA + i * 256, HEADERS + i * 32)
        word(expected, HEADERS + i * 32, heights[i])
    for i in range(32):
        kind, position, phase, yaw = (
            objects[i] if i < len(objects) else (0x807F, (0, 0, 0), 0, 0)
        )
        for base in (OBJECTS, OTHER_OBJECTS):
            patch(expected, base + i * 24, struct.pack("<3i", *map(signed, position)))
            patch(
                expected,
                base + i * 24 + 16,
                struct.pack("<H3h", kind & 0xFFFF, short(yaw), short(phase), -1234),
            )
    mutations = {}
    if change == "model":
        mutations["update"] = [(MODELS, struct.pack("<I", OTHER_POINTERS))]
    elif change == "kind":
        mutations["update"] = [(OBJECTS + 16, struct.pack("<h", 2))]
    elif change == "camera":
        mutations["length"] = [
            (VIEW, struct.pack("<6i", 333, -444, 555, -666, 777, -888))
        ]
    elif change == "list":
        mutations["flame"] = [
            (STATIC, struct.pack("<I", OTHER_OBJECTS)),
            (OTHER_OBJECTS + 24 + 16, struct.pack("<H", 0x8011)),
        ]
    elif change == "shrink":
        mutations["model"] = [(COUNT + 4, struct.pack("<h", 0))]
    elif change == "grow":
        mutations["ambient"] = [(COUNT + 4, struct.pack("<h", 4))]
    elif change == "projection":
        mutations["screen"] = [
            (MODELS, struct.pack("<I", OTHER_POINTERS)),
            (OBJECTS + 20, struct.pack("<h", -32768)),
        ]
    for machine in machines:
        machine.events.clear()
        machine.random.clear()
        machine.probes = 0
        machine.mutations, machine.replies = mutations, replies
        machine.tick, machine.coupled = tick, coupled is not None
        for address, contents in expected.items():
            put(machine, address, bytes(contents))
    events, random_seeds, screen_points = [], [], []

    def scalar(address, fmt="<h"):
        return number(expected, address, fmt)

    def vector(address):
        return struct.unpack("<4i", peek(expected, address, 16))

    def emit(event):
        events.append(event)
        for address, contents in mutations.get(event[0], ()):
            patch(expected, address, contents)

    def absolute(value):
        return signed(abs(signed(value)))

    def length(values):
        emit(("length", *values))
        return signed(math.call(MAP_LENGTH, *values))

    def ambient(address, kind):
        phase_address = address + 20
        emit(("ambient", address, kind, phase_address, scalar(phase_address)))
        play = False
        if kind == 16 and scalar(SEQUENCE) == 128:
            half(expected, phase_address, (scalar(phase_address) + 1) & 127)
            if scalar(phase_address) == 0:
                seed = scalar(SEED, "<I")
                random_seeds.append(seed)
                seed, roll = next_random(seed)
                word(expected, SEED, seed)
                if roll & 1:
                    half(expected, phase_address, 63)
                else:
                    play = True
        elif kind == 17:
            emit(("vsync", -1))
            half(
                expected,
                phase_address,
                scalar(phase_address) + tick - scalar(PREVIOUS, "<i"),
            )
            word(expected, PREVIOUS, tick)
            half(expected, phase_address, scalar(phase_address) & 127)
            play = scalar(phase_address) >= 24
        if play:
            emit(("sound", address, 0x2E, vector(address)))
            half(expected, phase_address, 1 if kind == 16 else 0)

    view_x = divide(signed(target[0] - camera[0]), 100)
    view_y = signed(target[1] - camera[1])
    view_z = divide(signed(target[2] - camera[2]), 100)
    i, probes = 0, 0
    while i < scalar(COUNT + 4):
        address = scalar(STATIC, "<I") + i * 24
        i += 1
        half(expected, MODE, 1)
        kind = scalar(address + 16)
        position = vector(address)[:3]
        origin = (
            vector(scalar(scalar(CAMERA_ACTOR, "<I") + 44, "<I"))[:3]
            if scalar(ALTERNATE) == 0
            else struct.unpack("<3i", peek(expected, VIEW + 12, 12))
        )
        delta = tuple(signed(a - b) for a, b in zip(position, origin))
        extent = max(map(absolute, delta))
        distance_limit = signed(signed(distance) * 3) >> 2

        def pitch_visible(close_width):
            camera_y = scalar(VIEW + 4, "<i")
            if view_y > 1500:
                return position[1] >= camera_y
            if view_y < -1500 and not (
                absolute(delta[1]) < 2200
                and absolute(delta[0]) < close_width
                and absolute(delta[2]) < close_width
            ):
                return position[1] <= camera_y
            return True

        if kind < 0:
            if extent > distance_limit:
                continue
            effect = kind & 0x7FFF
            if effect in (16, 17):
                ambient(address, effect)
                continue
            if not pitch_visible(500):
                continue
            current_camera = vector(VIEW)[:3]
            delta = tuple(
                divide(signed(a - b), 100) for a, b in zip(position, current_camera)
            )
            facing = (view_x, divide(view_y, 100), view_z)
            product = signed(length(delta) * length(facing)) or 1
            dot = signed(sum(signed(a * b) for a, b in zip(delta, facing)))
            if divide(signed(dot * 10), product) <= 6:
                continue
            if effect in (0, 1, 2, 6):
                flame_kind, scale = {
                    0: (0, 4096),
                    1: (1, 4096),
                    2: (1, 8192),
                    6: (0, 1536),
                }[effect]
                emit(
                    ("flame", address, flame_kind, scale, address + 20, vector(address))
                )
            elif effect in (3, 5):
                emit(("animation", address, address + 20, effect, vector(address)))
            elif effect == 4:
                emit(("sprite", address, address + 20, vector(address)))
        else:

            def model():
                return scalar(scalar(MODELS, "<I") + scalar(address + 16) * 4, "<I")

            height = scalar(scalar(model(), "<I"), "<i")
            if height >= 700:
                half(expected, MODE, scalar(MODE, "<H") | 0x8000)
            elif not pitch_visible(1500):
                continue
            if extent > distance_limit:
                continue
            if extent > 3000:
                current_camera = vector(VIEW)[:3]
                point = tuple(
                    short(value)
                    for value in (
                        position[0] - current_camera[0],
                        position[1] - height - current_camera[1],
                        position[2] - current_camera[2],
                    )
                )
                emit(("screen", *point))
                screen_points.append(point)
                reply = replies[probes % len(replies)]
                probes += 1
                if coupled is not None:
                    emit(("project",))
                    reply = int(
                        abs(short(coupled[0])) <= 320 and abs(short(coupled[1])) <= 256
                    )
                if short(reply) == 0:
                    continue
            for axis in range(3):
                word(
                    expected, model() + 116 + axis * 4, scalar(address + axis * 4, "<i")
                )
            half(expected, model() + 172, scalar(address + 20))
            half(expected, model() + 174, scalar(address + 18))
            half(expected, model() + 176, 0)
            word(expected, model() + 4, 0)
            half(expected, MODE, scalar(MODE, "<H") | 0x8000)
            part = model() + 92
            emit(("update", part, peek(expected, part, 88), scalar(MODE, "<H")))
            put(math, ROTATE_PART, peek(expected, part, 88))
            math.call(ROTATE, ROTATE_PART + 80, ROTATE_PART + 4)
            patch(expected, part + 4, get(math, ROTATE_PART + 4, 32))
            word(expected, part, 0)
            emit(("model", model(), peek(expected, model(), 180), scalar(MODE, "<H")))
    for machine in machines:
        initial = bytes((index * 37 + 23) & 255 for index in range(1024))
        machine.cpu.mem_write(SCRATCH, initial)
        controls = [0x12345678 + index for index in range(32)]
        projection = nullcontext([])
        if coupled is not None:
            projection = projected_triangles(
                machine,
                SCREEN,
                [[coupled]] * probes,
                code_ranges=((SCREEN, SCREEN + 272), (PROJECT, PROJECT + 20)),
                controls=controls,
            )
        with projection as inputs:
            machine.checked_call(machine.entry, distance)
        if machine.events != events:
            for index, (actual, wanted) in enumerate(
                itertools.zip_longest(machine.events, events)
            ):
                if actual != wanted:
                    raise ValueError(
                        f"static-object event {index} differs: {actual} != {wanted}"
                    )
        if machine.random != random_seeds or machine.probes != probes:
            raise ValueError("static-object RNG or screen-call count differs")
        verify([machine], expected)
        if coupled is not None:
            if inputs != [
                struct.pack("<3h", *point) + initial[6:8] for point in screen_points
            ]:
                raise ValueError("static-object screen input narrowing differs")
            if probes:
                scratch = bytearray(initial)
                struct.pack_into("<3h", scratch, 0, *screen_points[-1])
                struct.pack_into("<4h", scratch, 8, *map(short, coupled[:2]), 320, 256)
                expected_controls = [
                    *struct.unpack("<5I", MATRIX[:20]),
                    0,
                    0,
                    0,
                    *[0x12345678 + index for index in range(8, 32)],
                ]
                if (
                    controls != expected_controls
                    or bytes(machine.cpu.mem_read(SCRATCH, 1024)) != scratch
                ):
                    raise ValueError(
                        "coupled static-object projection controls/scratch differ"
                    )


def check_static(machines, math):
    cases = [
        dict(objects=((kind, position, 317, -511),), alternate=alternate)
        for kind, position, alternate in itertools.product(
            (0, 1, 2, *range(0x8000, 0x8008), 0x8010, 0x8011, 0xFFFF),
            (
                (0, 0, 4000),
                (0, 0, -4000),
                (4000, 0, 4000),
                (12000, 0, 0),
                (12001, 0, 0),
            ),
            (0, 1),
        )
    ]
    cases += [
        dict(objects=((kind, (x, y, z), 0, 0),), target=(0, pitch, 10000))
        for kind, pitch, (x, y, z) in itertools.product(
            (0, 2, 0x8000, 0x8010),
            (-1501, -1500, 1500, 1501),
            (
                (499, 1, 499),
                (500, 1, 499),
                (1499, 1, 1499),
                (1500, 1, 1499),
                (0, 2199, 0),
                (0, 2200, 0),
                (0, -1, 4000),
            ),
        )
    ]
    cases += [
        dict(objects=((0, (0, 0, z), phase, yaw),), replies=(reply,))
        for z, phase, yaw, reply in itertools.product(
            (3000, 3001, 12000, 12001),
            (-32768, 0, 32767),
            (-32768, 32767),
            (0, 1, -1, 65536, 65537),
        )
    ]
    cases += [
        dict(
            objects=((0x8000, position, 0, 0),),
            distance=0x7FFFFFFF,
            camera=camera,
            target=target,
        )
        for position, camera, target in (
            ((0, 0, 0), (0, 0, 0), (0, 0, 0)),
            ((7, 0, 7), (0, 0, 0), (0, 0, 99)),
            ((700, 0, 1000), (0, 0, 0), (0, 0, 10000)),
            ((-0x80000000, 0, 0), (0x7FFFFFFF, 0, 0), (0, -0x80000000, 0)),
            (
                (10000, -20000, 30000),
                (-30000, 10000, -20000),
                (0x7FFFFFFF, 0x7FFFFFFF, -0x80000000),
            ),
        )
    ]
    cases += [
        dict(distance=distance)
        for distance in (
            -0x80000000,
            -1,
            0,
            3999,
            4000,
            5333,
            5334,
            0x40000000,
            0x55555555,
            0x7FFFFFFF,
        )
    ]
    cases += [
        dict(heights=(height, 699, 700), target=(0, 2000, 10000))
        for height in (-0x80000000, -1, 0, 699, 700, 0x7FFFFFFF)
    ]
    cases += [dict(count=count) for count in (-32768, -1, 0, 1, 4, 65536, 65537)]
    cases += [
        dict(
            objects=((kind, (0, 0, -4000), phase, 0), (kind, (0, 0, 4000), phase, 0)),
            sequence=sequence,
            seed=seed,
        )
        for kind, phase, sequence, seed in itertools.product(
            (0x8010, 0x8011), (0, 127), (127, 128), (1, 3)
        )
    ]
    cases += [
        dict(
            objects=((kind, (0, 0, 4000), 0, 0), (0, (0, 0, 5000), 317, -511)),
            change=change,
        )
        for kind, change in (
            (0, "model"),
            (0, "kind"),
            (0x8000, "camera"),
            (0x8000, "list"),
            (0, "shrink"),
            (0x8011, "grow"),
            (0, "projection"),
        )
    ]
    cases += [
        dict(
            objects=((0, (0x7FFFFFFF, -0x80000000, 65537), 317, -511),),
            actor=(0x7FFFFFFF, -0x80000000, 61000),
            replies=(1,),
        )
    ]
    for options in cases:
        try:
            drawing_case(machines, math, **options)
        except Exception as error:
            raise ValueError(f"static-object draw case failed: {options}") from error
    coupled = 0
    for result in (
        (320, 256, 0),
        (-320, -256, 65535),
        (321, 0, 1),
        (0, -257, 2),
        (-32768, 0, 3),
    ):
        drawing_case(
            machines,
            math,
            objects=((0, (0, 0, 4000), 317, -511), (1, (100, -200, 5000), 1024, 0)),
            coupled=result,
        )
        coupled += 1
    return len(cases), coupled


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before static-object checks")
    code = compile_fixture(ROOT / "src/game.exe/map_object_static.c", DRAFT, GP)
    machines = [
        DrawingMachine(original),
        DrawingMachine(rebuilt),
        DrawingMachine(rebuilt, code),
    ]
    cases, coupled = check_static(machines, ThinkingMachine(original))
    print(
        f"Static objects: {cases} owned draw cases and {coupled} complete screen handoffs pass retail/rebuilt/independently linked C"
    )


if __name__ == "__main__":
    main()
