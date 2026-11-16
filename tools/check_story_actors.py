#!/usr/bin/env python3
"""Check event actor dispatch with owned boundaries and real motion integration.

Uses the existing story/ABI fixture. Drawing, world-point and terrain queries
are supplied boundaries; the clamp and optional motion bodies execute directly.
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
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half
from check_story_camera import FRAME, MOTION, PAUSED, SCRIPT
from check_story_motion import (
    ACTOR,
    CLIP,
    CODE,
    GET_POSITION,
    GET_ROTATION,
    HOLD,
    HOLD_SPRITE,
    MODEL,
    POSITION,
    ROTATION,
    SPRITE,
    STACK_WORD,
    UPDATE,
    StoryMotionMachine,
    caller_state,
    expected_caller,
)
from check_story_reset import ACTORS
from check_water_effects import peek

DISPATCH, DRAW, DRAW_SPRITE, LINE = 0x800D2E6C, 0x800183C0, 0x80046B94, 0x80047438
WORLD, HEIGHT, SHADOW, CLAMP = 0x8002F05C, 0x8002D960, 0x8003FDDC, 0x8002F604
DRAW_MODE, TICK, FLAMES, WORLD_RESULT = (
    0x8008E4F0,
    0x8008EAA4,
    0x800C5138,
    CLIP + 0x3000,
)
FEET, MISSING = 0x801FF000 - 80 + 16, -0x80000000
MOTION_ENTRIES = (UPDATE, HOLD, SPRITE, HOLD_SPRITE)
POINTS = ((0x7FFFFFF0, -0x7FFFFFF0, -93, 191), (-329, 572, 303, -217))


class StoryActorsMachine(StoryMotionMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image, module, replacements)
        self.calls, self.indices, self.mutations = [], Counter(), {}
        self.real_motion = False
        self.heights = (101, 202)
        for entry in (DISPATCH, DRAW, DRAW_SPRITE, LINE, WORLD, HEIGHT, SHADOW, CLAMP):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.dispatch, begin=entry, end=entry
            )

    def emit(self, event):
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        self.calls.append(event)
        for at, changed in self.mutations.get(len(self.calls) - 1, ()):
            put(self, at, changed)
        return index

    def boundary(self, cpu, address, size, data):
        if address in MOTION_ENTRIES:
            self.emit(
                (
                    address,
                    cpu.reg_read(mips.UC_MIPS_REG_A0),
                    cpu.reg_read(mips.UC_MIPS_REG_A1),
                )
            )
            if not self.real_motion:
                cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
                return
        super().boundary(cpu, address, size, data)

    def dispatch(self, cpu, address, size, data):
        if address == DISPATCH:
            if address in self.entries:
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.entries[address])
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        if address == DRAW:
            event = (address, args[0])
        elif address == DRAW_SPRITE:
            event = (
                address,
                args[0],
                get(self, args[0], 12),
                args[1],
                get(self, args[1], 36),
            )
        elif address == LINE:
            event = (address, *args[:3], get(self, args[0], 12), get(self, args[1], 12))
        elif address == WORLD:
            event = (address, *args[:2])
        elif address == HEIGHT:
            event = (address, *map(signed, args))
        elif address == SHADOW:
            event = (address, args[0], short(args[1]), get(self, args[0], 32))
        else:
            event = (address, *map(signed, args[:3]))
        index = self.emit(event)
        if address == WORLD:
            put(self, WORLD_RESULT, struct.pack("<4i", *POINTS[index % 2]))
            cpu.reg_write(mips.UC_MIPS_REG_V0, WORLD_RESULT)
        elif address == HEIGHT:
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.heights[index % 2] & 0xFFFFFFFF)
        elif address == CLAMP:
            return
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def globals_state():
    return owned(
        (),
        ((MOTION - 8, 0x6E8), (DRAW_MODE - 8, 20), (TICK - 8, 20), (FLAMES - 8, 216)),
    )


def state_for_case(count, sprite, model_id, shade, shadow, visual):
    state = globals_state()
    state.update(
        owned((), ((CLIP - 8, 0x4010), (ACTOR - 8, 0x8010), (MODEL - 8, 0x10010)))
    )
    word(state, SCRIPT, CLIP)
    word(state, CLIP, count)
    word(state, CLIP + 8, 60)
    word(state, ACTORS, ACTOR)
    for actor in range(32):
        motion = ACTOR + actor * 488
        image = MODEL + actor * 1536 if visual is None else visual
        patch(state, motion + 16, struct.pack("<3i", -923 + actor, 1251 - actor, 779))
        word(state, motion + 448, image)
        word(state, motion + 480, model_id)
        half(state, motion + 484, shadow)
        half(state, motion + 486, sprite)
        patch(
            state,
            motion + 452,
            struct.pack("<5I", MODEL + 0xE000, 0, MODEL + 0xE080, 0, MODEL + 0xE100),
        )
        patch(state, MODEL + actor * 1536 + 20, bytes((shade, 93, 219)))
    patch(state, ACTOR + 0x4000, peek(state, ACTOR, 32 * 488))
    word(state, ACTOR + 0x4000 + 16, 9031)
    return state


def expected_dispatch(state, frame, draw, heights, mutations, real_motion, basis):
    calls, indices = [], Counter()
    inner = ([], [], [])

    def emit(event):
        index = indices[event[0]]
        indices[event[0]] += 1
        calls.append(event)
        for at, changed in mutations.get(len(calls) - 1, ()):
            patch(state, at, changed)
        return index

    count = signed(value(state, value(state, SCRIPT)) - 1)
    half(state, DRAW_MODE, 1)
    for actor in range(max(0, count)):
        if actor >= 32:
            raise ValueError("owned dispatcher case exceeded thirty-two actors")

        def motion():
            return value(state, ACTORS) + actor * 488

        def visual():
            return value(state, motion() + 448)

        sprite = value(state, motion() + 486, "<h") != 0
        running = value(state, FRAME, "<i") < value(
            state, value(state, SCRIPT) + 8, "<i"
        ) and not value(state, PAUSED, "<h")
        entry = (
            (SPRITE if running else HOLD_SPRITE)
            if sprite
            else (UPDATE if running else HOLD)
        )
        emit((entry, motion(), frame & 0xFFFFFFFF))
        if real_motion:
            if actor or motion() != ACTOR:
                raise ValueError("real motion integration expects one fixed actor")
            events, interpolations, published = expected_caller(
                state, entry, frame, {}, basis
            )
            inner = (
                events,
                [
                    (call, at - 80 if 0x801FE000 <= at < 0x801FF000 else at, *args)
                    for call, at, *args in interpolations
                ],
                published,
            )
        if not draw:
            continue
        if visual():
            if value(state, motion() + 486, "<h"):
                identity = value(state, motion() + 480, "<i")
                if identity == 286:
                    destination = visual()
                    for offset, size in ((0, 16), (16, 16), (32, 4)):
                        patch(
                            state,
                            destination + offset,
                            peek(state, FLAMES + 144 + offset, size),
                        )
                    half(state, visual() + 28, 32)
                    half(state, visual() + 30, 32)
                elif identity in (287, 288):
                    phase = value(state, TICK, "<H") & 3
                    if identity == 287:
                        shade = (128, 112, 96, 112)[phase]
                    else:
                        shade = (
                            value(state, visual() + 20, "<B") + (16, 0, -16, 0)[phase]
                        )
                        emit((CLAMP, 0, 255, shade))
                        shade = min(255, max(0, shade))
                    for channel in range(3):
                        patch(state, visual() + 20 + channel, bytes((shade,)))
                else:
                    position = motion() + 16
                    emit(
                        (
                            LINE,
                            position,
                            position,
                            0x5F5F7F,
                            peek(state, position, 12),
                            peek(state, position, 12),
                        )
                    )
                if identity in (286, 287, 288):
                    emit(
                        (
                            DRAW_SPRITE,
                            motion() + 16,
                            peek(state, motion() + 16, 12),
                            visual(),
                            peek(state, visual(), 36),
                        )
                    )
            else:
                emit((DRAW, visual()))
        if value(state, motion() + 484, "<h"):
            foot = 11 if value(state, motion() + 480, "<i") in (32, 33, 72, 73) else 14
            feet = []
            for part in (8, foot):
                index = emit((WORLD, visual() + 92 + part * 88, 0))
                patch(state, WORLD_RESULT, struct.pack("<4i", *POINTS[index % 2]))
                feet.append(list(POINTS[index % 2]))
            for position in feet:
                index = emit(
                    (HEIGHT, position[0], signed(position[1] - 500), position[2], 1)
                )
                position[3] = heights[index % 2]
            if all(position[3] != MISSING for position in feet):
                emit(
                    (
                        SHADOW,
                        FEET,
                        value(state, motion() + 484, "<h"),
                        struct.pack("<8i", *feet[0], *feet[1]),
                    )
                )
        for attachment in range(5):
            model = value(state, motion() + 452 + attachment * 4)
            if model:
                emit((DRAW, model))
    if mutations and max(mutations) >= len(calls):
        raise ValueError("dispatcher mutation boundary was not reached")
    return calls, inner


def run_case(
    machines,
    state,
    frame=7,
    draw=1,
    elapsed=0,
    paused=0,
    tick=0,
    heights=(101, 202),
    mutations=None,
    real_motion=False,
):
    mutations = mutations or {}
    word(state, FRAME, elapsed)
    word(state, PAUSED, paused)
    word(state, TICK, tick)
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
        put(machine, 0x801FEE00, struct.pack("<I", STACK_WORD) * 128)
        machine.calls.clear()
        machine.indices.clear()
        machine.events.clear()
        machine.interpolations.clear()
        machine.mutations, machine.real_motion, machine.heights = (
            mutations,
            real_motion,
            heights,
        )
    calls, inner = expected_dispatch(
        state, frame, draw, heights, mutations, real_motion, machines[0].basis
    )
    for machine in machines:
        machine.checked_call(DISPATCH, frame, draw)
        if (
            machine.calls != calls
            or (machine.events, machine.interpolations, machine.published) != inner
        ):
            raise ValueError(
                f"story dispatcher calls differ: {frame}, {draw}, {elapsed}, {paused}, {tick}; {machine.calls} != {calls}; {(machine.events, machine.interpolations, machine.published)} != {inner}"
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
            raise ValueError(f"run the exact {target} build before story actor checks")
        originals.append(original)
        rebuilt.append(result)
    replacements = []
    for entry, source, offset in (
        (DISPATCH, "src/game/event.bin/story_actors.c", 0),
        (UPDATE, "src/game/event.bin/story_actor_motion.c", 0x1000),
        (SPRITE, "src/game/event.bin/story_sprite_motion.c", 0x2000),
        (HOLD_SPRITE, "src/game/event.bin/story_sprite_hold.c", 0x3000),
        (GET_POSITION, "src/game/event.bin/story_position.c", 0x4000),
        (GET_ROTATION, "src/game/event.bin/story_rotation.c", 0x5000),
        (POSITION, "src/game/event.bin/story_spline_control.c", 0x6000),
    ):
        at = CODE + offset
        replacements.append(
            (entry, at, compile_fixture(ROOT / source, at, target="game/event.bin"))
        )
    replacements += [
        (HOLD, CODE + 0x1000 + 384, b""),
        (ROTATION, CODE + 0x6000 + 424, b""),
    ]
    machines = [
        StoryActorsMachine(*originals),
        StoryActorsMachine(*rebuilt),
        StoryActorsMachine(*originals, replacements),
    ]
    count = 0
    for identity, phase, draw, gate in itertools.product(
        (0, 286, 287, 288), range(4), (0, 1), ((0, 0), (60, 0), (0, 1), (0, 0x10000))
    ):
        for shade in (0, 7, 128, 248, 255) if identity == 288 else (128,):
            run_case(
                machines,
                state_for_case(2, -1, identity, shade, 0, None),
                draw=draw,
                elapsed=gate[0],
                paused=gate[1],
                tick=0x80010000 + phase,
            )
            count += 1
    for identity, shadow, heights in itertools.product(
        (32, 33, 72, 73, 74, -1),
        (0, 1, -32768),
        ((101, 202), (MISSING, 202), (101, MISSING), (MISSING, MISSING)),
    ):
        run_case(
            machines, state_for_case(2, 0, identity, 128, shadow, None), heights=heights
        )
        count += 1
    for actors in (-2147483647, -1, 0, 1, 4, 33):
        for draw in (0, 1):
            run_case(machines, state_for_case(actors, 0, 32, 128, 0, None), draw=draw)
            count += 1
    for identity, visual in (
        (287, ACTOR + 0x1AC),
        (288, ACTOR + 0x1AC),
        (286, FLAMES + 148),
        (286, FLAMES + 140),
        (287, 0),
    ):
        run_case(machines, state_for_case(2, 1, identity, 128, 0, visual))
        count += 1
    for mutations in (
        {0: [(CLIP, struct.pack("<I", 1))]},
        {0: [(CLIP, struct.pack("<I", 33))]},
        {0: [(ACTORS, struct.pack("<I", ACTOR + 0x4000))]},
        {0: [(FRAME, struct.pack("<i", 60))]},
        {0: [(PAUSED, struct.pack("<h", -1))]},
        {0: [(DRAW_MODE, struct.pack("<h", 3))]},
        {
            0: [
                (SCRIPT, struct.pack("<I", CLIP + 0x3800)),
                (CLIP + 0x3800, struct.pack("<I", 33)),
                (CLIP + 0x3808, struct.pack("<i", -1)),
            ]
        },
        {
            0: [
                (ACTOR + 486, struct.pack("<h", 1)),
                (ACTOR + 480, struct.pack("<I", 287)),
            ]
        },
        {1: [(ACTORS, struct.pack("<I", ACTOR + 0x4000))]},
        {1: [(ACTOR + 452 + 4, struct.pack("<I", MODEL + 0xE040))]},
        {1: [(ACTOR + 488 + 486, struct.pack("<h", -1))]},
    ):
        run_case(machines, state_for_case(4, 0, 32, 128, 0, None), mutations=mutations)
        count += 1
    for identity, mutations in itertools.product(
        (32, 74),
        (
            {1: [(ACTOR + 484, struct.pack("<h", 0))]},
            {2: [(ACTORS, struct.pack("<I", ACTOR + 0x4000))]},
            {2: [(ACTOR + 448, struct.pack("<I", MODEL + 1536))]},
            {2: [(ACTOR + 480, struct.pack("<I", 74))]},
            {4: [(ACTOR + 484, struct.pack("<h", -23))]},
            {
                4: [
                    (ACTORS, struct.pack("<I", ACTOR + 0x4000)),
                    (ACTOR + 0x4000 + 484, struct.pack("<h", 2999)),
                ]
            },
            {7: [(ACTOR + 452 + 4, struct.pack("<I", MODEL + 0xE040))]},
        ),
    ):
        run_case(
            machines, state_for_case(2, 0, identity, 128, 1, None), mutations=mutations
        )
        count += 1
    integration = 0
    for sprite, draw, paused, frame, flags in itertools.product(
        (0, 1), (0, 1), (0, 1), (0, 7, 20, 60, 61, 0x80010007), (0, 0xE000)
    ):
        state = caller_state(3, flags, MODEL)
        state.update(globals_state())
        word(state, SCRIPT, CLIP + 0x3800)
        word(state, CLIP + 0x3800, 2)
        word(state, CLIP + 0x3808, 60)
        word(state, ACTORS, ACTOR)
        word(state, ACTOR + 480, 288)
        half(state, ACTOR + 484, 0)
        half(state, ACTOR + 486, sprite)
        patch(state, ACTOR + 452, bytes(20))
        run_case(
            machines, state, frame=frame, draw=draw, paused=paused, real_motion=True
        )
        integration += 1
    print(
        f"Story actor dispatcher: {count} owned cases and {integration} real-motion integration cases pass retail/rebuilt/independent C; cached count, live gates/storage, sprite RGB/overlap, both foot layouts, terrain failures, attachment order, guarded memory and ABI; drawing/world/terrain remain supplied boundaries"
    )


if __name__ == "__main__":
    check()
