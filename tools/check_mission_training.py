#!/usr/bin/env python3
"""Check the complete training controller using the existing owned-state CPU fixture.

Retail RNG and sine execute. Resource acquisition, actor/item helpers, narration,
sprite submission and model transformation/drawing are explicit supplied leaves.
These bounded checks do not establish rendered output or ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_idle import next_random
from check_actor_thinking import RANDOM, SEED, ThinkingMachine
from check_effect_pool import patch, word
from check_geometry import ROOT, SIN, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_mission_scenario import LOAD
from check_sprite_spawns import half
from check_water_effects import peek

RUN, CODE, RODATA = 0x800D202C, 0x800F0000, 0x800F4000
PLAYER, CHARACTER, COUNT, ACTORS = 0x8008E9C4, 0x8008E9BE, 0x8008E7D6, 0x800C2F58
ALERT, XA, CAMERA, DRAW_MODE = 0x8008E82C, 0x8008EA70, 0x8008EBC8, 0x8008E4F0
LESSONS, STARTS, VOICE, COURSE = 0x800D8D68, 0x800D8F18, 0x800D8F20, 0x800D8F22
BOUNDS, CURRENT, TARGET, REPEATS, LAST_CAMERA = (
    0x800D8F24,
    0x800D8F44,
    0x800D8F48,
    0x800D8F4C,
    0x800D8F4E,
)
SPRITE_PTRS, CAPTION_PTR, MODEL_PTR, PULSES = (
    0x800D8F54,
    0x800D8F5C,
    0x800D8F60,
    0x800D8F64,
)
ACTOR = tuple(0x80100040 + i * 0x1000 for i in range(5))
MODEL, HEADER, FACES = 0x80110040, 0x80110840, 0x80111040
SPRITES = (0x80112040, 0x80112140, 0x80112240)
IMAGE, FILES = 0x80113040, (HEADER, 0x80114040, 0x80115040)
BOUNDARIES = {
    0x80014F24: ("file", 1),
    0x800181A4: ("model", 1),
    0x80017600: ("tim", 1),
    0x80017848: ("sprite", 1),
    0x800143E8: ("release", 1),
    0x800140BC: ("allocate", 1),
    0x80016B9C: ("archive", 2),
    0x80016C68: ("narration", 1),
    0x80016A14: ("sound", 2),
    0x8005B65C: ("pickup", 2),
    0x8001F508: ("action", 3),
    0x8001F728: ("weapon", 2),
    0x8001EB44: ("collision", 2),
    0x80017944: ("draw_sprite", 2),
    0x80017FD0: ("transform", 1),
    0x800183C0: ("draw_model", 1),
}


class TrainingMachine(ThinkingMachine):
    def __init__(self, image, module, code=None):
        super().__init__(image)
        put(self, LOAD, module)
        self.source = code is not None
        if code is not None:
            put(self, CODE, code)
        for address in BOUNDARIES:
            put(self, address, bytes.fromhex("0800e00300000000"))
        for address in (RUN, RANDOM, SIN, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )
        self.reset()

    def reset(self, changes=None):
        self.events, self.counts = [], Counter()
        self.changes = changes or {}
        self.random.clear()

    def boundary(self, cpu, address, size, data):
        if address == RUN:
            if self.source:
                cpu.reg_write(mips.UC_MIPS_REG_PC, CODE)
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        result = 0
        if address == RANDOM:
            event = ("random", get(self, SEED, 4))
        elif address == SIN:
            event = ("sin", signed(args[0]))
        else:
            name, count = BOUNDARIES[address]
            event = (name, *args[:count])
            if name == "file":
                event = (name, get(self, args[0], 80).split(b"\0", 1)[0])
                result = FILES[self.counts[name]]
            elif name == "model":
                result = MODEL
            elif name == "tim":
                result = IMAGE
            elif name == "sprite":
                result = SPRITES[self.counts[name]]
            elif name == "allocate":
                result = SPRITES[2]
            elif name == "archive":
                event = (name, get(self, args[0], 64).split(b"\0", 1)[0], args[1])
            elif name == "narration":
                event = (name, short(args[0]))
            elif name == "pickup":
                event = (name, get(self, args[0], 16), short(args[1]))
            elif name == "draw_sprite":
                event = (name, args[0], short(args[1]), get(self, args[0], 36))
            elif name in ("action", "weapon", "collision"):
                event = (
                    name,
                    args[0],
                    *map(short, args[1:count]),
                    get(self, args[0], 0x168),
                )
            elif name == "transform":
                event = (name, args[0], get(self, args[0], 88))
            elif name == "draw_model":
                event = (
                    name,
                    args[0],
                    get(self, DRAW_MODE, 2),
                    get(self, args[0], 180),
                )
        self.events.append(event)
        index = self.counts[event[0]]
        self.counts[event[0]] += 1
        for at, value in self.changes.get((event[0], index), ()):
            put(self, at, value)
        if address in BOUNDARIES:
            for register in (
                *range(mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_T7 + 1),
                mips.UC_MIPS_REG_T8,
                mips.UC_MIPS_REG_T9,
                mips.UC_MIPS_REG_V1,
            ):
                cpu.reg_write(register, 0xBADC0000 + register)
            cpu.reg_write(mips.UC_MIPS_REG_V0, result)


def initial(module, command=-1, native_data=False):
    state = owned(
        (),
        (
            (SEED - 8, 24),
            (DRAW_MODE - 8, 24),
            (COUNT - 8, ALERT - COUNT + 18),
            (CHARACTER - 8, 32),
            (XA - 8, 24),
            (CAMERA - 8, 24),
            (ACTORS - 8, 36),
            *((actor - 8, 0x410) for actor in ACTOR),
            (MODEL - 8, 196),
            (HEADER - 8, 80),
            (FACES - 8, 100),
            *((at - 8, 52) for at in SPRITES),
            (IMAGE - 8, 48),
        ),
    )
    state[LOAD] = bytearray(module[: 0x800D0C60 - LOAD])
    state[0x800D2F68] = bytearray(module[0x800D2F68 - LOAD :])
    for actor in ACTOR:
        patch(state, actor, bytes(0x168))
        word(state, actor + 44, actor + 0x200)
        word(state, actor + 48, actor + 0x220)
        word(state, actor + 0x84, actor + 0x240)
        patch(state, actor + 0x200, struct.pack("<4i", 2000, -4000, 6000, 0x1234))
        patch(state, actor + 0x220, bytes(8))
        half(state, actor + 0x242, 9)
        half(state, actor + 0xE, 1700)
        word(state, actor + 0x110, 1700)
    word(state, PLAYER, ACTOR[0])
    half(state, CHARACTER, 0)
    half(state, COUNT, 4)
    half(state, ALERT, 123)
    half(state, XA, -1)
    word(state, CAMERA, 0)
    half(state, DRAW_MODE, 123)
    word(state, SEED, 37)
    for i, actor in enumerate(ACTOR[1:]):
        word(state, ACTORS + i * 4, actor)
        patch(state, actor + 4, bytes((0x5F, 0)))
        half(state, actor + 10, 73 + i)
        patch(state, actor + 0x3C, struct.pack("<4i", i * 3, i * 7, i * -11, i))
    word(state, MODEL, HEADER)
    half(state, HEADER + 10, 3)
    word(state, HEADER + 12, FACES)
    for i, offsets in enumerate(((0, 8, 16, 24), (32, -1, 0, 16), (-1, -1, -1, -1))):
        patch(state, FACES + i * 28 + 20, struct.pack("<4h", *offsets))
    for i, at in enumerate(SPRITES):
        patch(state, at, bytes(36))
        patch(state, at + 8, struct.pack("<2H", 256, 180 if i == 0 else 70))
        patch(state, at + 14, bytes((i * 17, 233)))
    half(state, SPRITES[2] + 10, 0)
    patch(state, SPRITE_PTRS, struct.pack("<2I", *SPRITES[:2]))
    word(state, CAPTION_PTR, SPRITES[2])
    word(state, MODEL_PTR, MODEL)
    word(state, CURRENT, LESSONS)
    word(state, TARGET, LESSONS + 16)
    half(state, VOICE, 7)
    half(state, COURSE, 0)
    half(state, REPEATS, 0)
    half(state, LAST_CAMERA, 0)
    for i in range(5):
        half(state, PULSES + 4 * i, (-32768, -1, 0, 32767, 12345)[i])
    if not native_data:
        patch(
            state,
            LESSONS,
            struct.pack("<4h4B2h", 2, -4, 6, 0, 0, 1, 7, 2, command, 0x120),
        )
        patch(
            state, LESSONS + 16, struct.pack("<4h4B2h", 3, -4, 7, 0, 18, 1, 8, 2, -1, 0)
        )
        patch(state, BOUNDS, struct.pack("<4h", -100, 100, -100, 100) * 4)
    return state


def run_case(machines, state, updating=1, expected=None, changes=None):
    outputs = []
    for machine in machines:
        machine.reset(changes)
        for at, value in state.items():
            put(machine, at, bytes(value))
        put(machine, 0x801FE000, bytes(4096))
        try:
            machine.checked_call(RUN, updating)
        except unicorn.UcError as error:
            raise ValueError(
                f"training CPU fault at {machine.cpu.reg_read(mips.UC_MIPS_REG_PC):#x}, source={machine.source}"
            ) from error
        after = {at: get(machine, at, len(value)) for at, value in state.items()}
        for at, value in (expected or {}).items():
            actual = get(machine, at, len(value))
            if actual != value:
                raise ValueError(
                    f"training result at {at:#x}: {actual.hex()} != {value.hex()}"
                )
        for at, value in state.items():
            if at not in (LOAD, 0x800D2F68) and (
                after[at][:8] != value[:8] or after[at][-8:] != value[-8:]
            ):
                raise ValueError(f"training guard changed at {at:#x}")
        outputs.append((after, machine.events[:]))
    if not all(output == outputs[0] for output in outputs[1:]):
        for index, (after, events) in enumerate(outputs[1:], 1):
            for at, data in after.items():
                if data != outputs[0][0][at]:
                    offset = next(
                        i
                        for i, pair in enumerate(zip(data, outputs[0][0][at]))
                        if pair[0] != pair[1]
                    )
                    raise ValueError(
                        f"training machine {index} differs at {at + offset:#x}"
                    )
            if events != outputs[0][1]:
                raise ValueError(f"training machine {index} helper events differ")
    return outputs[0]


def h(value):
    return struct.pack("<H", value & 65535)


def w(value):
    return struct.pack("<I", value & 0xFFFFFFFF)


def trunc(numerator, denominator):
    return abs(numerator) // denominator * (-1 if numerator < 0 else 1)


def check():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("game.exe", "game/datamng.bin"):
        spec = specs[target]
        source = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(source).hexdigest() != spec["sha256"] or result != source:
            raise ValueError(f"run exact {target} build before training checks")
        original.append(source)
        rebuilt.append(result)
    code = compile_fixture(
        ROOT / "src/game/datamng.bin/training.c",
        CODE,
        target="game/datamng.bin",
        rodata_address=RODATA,
    )
    machines = [
        TrainingMachine(*original),
        TrainingMachine(*rebuilt),
        TrainingMachine(*original, code),
    ]
    module = original[1]
    count = 0
    for hero, faces, dimension in itertools.product(
        (-1, 0, 1, 2), (-1, 0, 3), (0, 1, 65535)
    ):
        state = initial(module)
        half(state, CHARACTER, hero)
        half(state, HEADER + 10, faces)
        for at in SPRITES[:2]:
            half(state, at + 10, dimension)
        seed = 37
        expected = {
            CURRENT: w(0),
            SPRITES[0] + 10: h(dimension // 18),
            SPRITES[1] + 10: h(dimension // 7),
        }
        for i in range(5):
            seed, value = next_random(seed)
            expected[PULSES + i * 4] = h(value)
        expected[SEED] = w(seed)
        run_case(machines, state, 0x10000, expected)
        count += 1
    print(
        f"Training: {count} initialization/character/dimension/face-count cases pass",
        flush=True,
    )

    count = 0
    for course, stock in itertools.product(range(4), (0, 1, 3, 255)):
        state = initial(module, native_data=True)
        word(state, CURRENT, 0)
        index = struct.unpack("<h", peek(state, STARTS + course * 2, 2))[0]
        xyz = struct.unpack("<3h", peek(state, LESSONS + index * 16, 6))
        patch(
            state, ACTOR[0] + 0x200, struct.pack("<3i", *(axis * 1000 for axis in xyz))
        )
        patch(state, ACTOR[0] + 0x154, bytes((stock,)))
        expected = {CURRENT: w(LESSONS + index * 16), COURSE: h(course), VOICE: h(-1)}
        _, events = run_case(machines, state, 1, expected)
        pickups = [event for event in events if event[0] == "pickup"]
        if len(pickups) != (max(0, 3 - stock) if course == 2 else 0):
            raise ValueError("training shuriken replenishment count differs")
        count += 1
    for x, z in (
        (-101, 6),
        (-100, 6),
        (100, 6),
        (101, 6),
        (2, -101),
        (2, 101),
        (2, 100),
        (2, -100),
    ):
        state = initial(module)
        patch(state, ACTOR[0] + 0x200, struct.pack("<3i", x * 1000, -4000, z * 1000))
        outside = abs(x) > 100 or abs(z) > 100
        run_case(
            machines,
            state,
            -1,
            {CURRENT: w(0 if outside else LESSONS), VOICE: h(-1 if outside else 7)},
        )
        count += 1
    print(
        f"Training: {count} course-entry/replenishment/guard-reset/boundary cases pass",
        flush=True,
    )

    count = 0
    for command, duration, delta, action_delta, repetitions in itertools.product(
        (3, 4), (-32768, -7, 0, 9, 32767), (-1, 0, 1), (-1, 0, 1, 3, 4), (0, 1, 32767)
    ):
        state = initial(module, command)
        frame = trunc(duration * 2, 3) + delta
        half(state, ACTOR[0] + 0x242, duration)
        half(state, ACTOR[0] + 0x78, 0x120 + action_delta)
        half(state, ACTOR[0] + 0x7A, frame)
        half(state, REPEATS, repetitions)
        valid = delta == 0 and (
            action_delta == 0 if command == 3 else 0 <= action_delta <= 3
        )
        repeats = short(repetitions + int(valid))
        run_case(
            machines,
            state,
            expected={
                REPEATS: h(repeats),
                CURRENT: w(LESSONS + (16 if valid and repeats >= 2 else 0)),
            },
        )
        count += 1
    print(f"Training: {count} signed action/timing/repetition cases pass", flush=True)

    count = 0
    for mode, previous, repetitions in itertools.product(
        (-1, 0, 6, 8, 9, 10, 11, 12, 13, 65545), (-1, 0, 9, 10), (0, 1, 32767)
    ):
        state = initial(module, 7)
        word(state, CAMERA, mode)
        half(state, LAST_CAMERA, previous)
        half(state, REPEATS, repetitions)
        valid = (mode in (9, 10) and previous == 0) or (mode, previous) in (
            (11, 9),
            (12, 10),
        )
        repeats = short(repetitions + int(valid))
        run_case(
            machines,
            state,
            expected={
                REPEATS: h(repeats),
                LAST_CAMERA: h(mode),
                CURRENT: w(LESSONS + (16 if repeats >= 2 else 0)),
            },
        )
        count += 1
    for action in (-32768, -1, 0, 0x52F, 0x530, 0x537, 0x538, 32767):
        state = initial(module, 8)
        half(state, ACTOR[0] + 0x78, action)
        run_case(
            machines,
            state,
            expected={CURRENT: w(LESSONS + (0 if 0x530 <= action <= 0x537 else 16))},
        )
        count += 1
    for selected, repetitions in itertools.product((0, 1, 4, 255), (-1, 0, 1)):
        state = initial(module, 9)
        patch(state, ACTOR[0] + 0x1A, bytes((selected,)))
        half(state, REPEATS, repetitions)
        run_case(
            machines,
            state,
            expected={
                CURRENT: w(
                    LESSONS + (16 if repetitions == -1 and selected == 4 else 0)
                ),
                REPEATS: h(-1 if selected == 0 else repetitions),
            },
        )
        count += 1
    for mode, xa, repetitions in itertools.product((0, 6, 9), (-1, 0, 5), (-1, 0, 1)):
        state = initial(module, 10)
        word(state, CAMERA, mode)
        half(state, XA, xa)
        half(state, REPEATS, repetitions)
        repeats = 1 if mode == 6 else repetitions
        run_case(
            machines,
            state,
            expected={
                CURRENT: w(LESSONS + (16 if repeats and xa == -1 else 0)),
                REPEATS: h(repeats),
            },
        )
        count += 1
    print(
        f"Training: {count} camera/wall/selection/narration-gate cases pass", flush=True
    )

    count = 0
    for command, height, dx, dy, dz in itertools.product(
        (1, 2), (1700, -32768), (-3, 0, 2, 3), (0, 1), (0, 3)
    ):
        state = initial(module, command)
        target = LESSONS + (command - 1) * 16
        half(state, target + 6, 3)
        xyz = struct.unpack("<3h", peek(state, target, 6))
        patch(
            state,
            ACTOR[0] + 0x200,
            struct.pack(
                "<3i",
                *((value + delta) * 1000 for value, delta in zip(xyz, (dx, dy, dz))),
            ),
        )
        half(state, ACTOR[0] + 14, height)
        word(state, ACTOR[0] + 0x110, height)
        valid = dy == 0 and abs(dx) < 3 and abs(dz) < 3
        run_case(
            machines,
            state,
            expected={CURRENT: w(LESSONS + (16 if valid else 0)), TARGET: w(target)},
        )
        count += 1
    for defeated in range(5):
        state = initial(module, 5)
        for actor in ACTOR[1 : defeated + 1]:
            patch(state, actor + 5, b"\x0b")
        run_case(
            machines,
            state,
            expected={
                CURRENT: w(LESSONS + (16 if defeated >= 2 else 0)),
                ALERT: h(0 if defeated >= 2 else 123),
            },
        )
        count += 1
    for duration, delta, repetitions, xa in itertools.product(
        (-7, 0, 9, 32767), (-1, 0, 1), (0, 1, 32767), (-1, 0)
    ):
        state = initial(module, 6)
        half(state, ACTOR[0] + 0x242, duration)
        half(state, ACTOR[0] + 0x78, 0x803)
        half(state, ACTOR[0] + 0x7A, trunc(duration, 2) + delta)
        patch(state, ACTOR[0] + 0x1B, b"\x04")
        half(state, REPEATS, repetitions)
        half(state, XA, xa)
        repeats = short(repetitions + (delta == 0))
        _, events = run_case(
            machines,
            state,
            expected={
                REPEATS: h(repeats),
                CURRENT: w(LESSONS + (16 if delta == 0 and repeats >= 2 else 0)),
            },
        )
        wanted = [("narration", 19)] if delta == 0 and repeats < 2 and xa == -1 else []
        if [event for event in events if event[0] == "narration"] != wanted:
            raise ValueError("training shuriken reminder differs")
        count += 1
    print(f"Training: {count} reach/guard-defeat/shuriken cases pass", flush=True)

    count = 0
    for image, lines, height in itertools.product(
        (0, 17, 18, 24, 255), (0, 1, 255), (0, 1, 32768, 65535)
    ):
        state = initial(module)
        half(state, VOICE, -1)
        patch(state, LESSONS + 8, bytes((image, lines)))
        half(state, LESSONS + 6, 3)
        for at in SPRITES[:2]:
            half(state, at + 10, height)
        sprite = bytearray(peek(state, SPRITES[0 if image < 18 else 1], 36))
        sprite[15] = (sprite[15] + height * (image % 18)) & 255
        sprite[10:12] = h(height * lines)
        run_case(
            machines,
            state,
            expected={
                SPRITES[2]: bytes(sprite),
                VOICE: h(7),
                MODEL + 28: struct.pack("<3i", 2000, -6500, 6000),
                DRAW_MODE: h(6),
            },
        )
        count += 1
    print(
        f"Training: {count} caption cropping/pulse/marker submission cases pass",
        flush=True,
    )

    state = initial(module)
    half(state, VOICE, -1)
    half(state, LESSONS + 6, 3)
    changes = (
        {("sound", 0): [(CURRENT, w(LESSONS + 16))]},
        {("narration", 0): [(CURRENT, w(LESSONS + 16))]},
        {("sound", 0): [(PLAYER, w(ACTOR[1]))]},
        {("draw_sprite", 0): [(CURRENT, w(LESSONS + 16))]},
        {("sin", 0): [(PULSES + 4, h(-32768))]},
        {("sin", 4): [(HEADER + 10, h(0))]},
        {("transform", 0): [(MODEL + 28, w(1234))]},
        {("draw_model", 0): [(DRAW_MODE, h(-1))]},
    )
    for mutation in changes:
        run_case(machines, state, changes=mutation)
    print(
        f"Training: {len(changes)} live lesson/player/model/audio helper mutations pass",
        flush=True,
    )


if __name__ == "__main__":
    check()
