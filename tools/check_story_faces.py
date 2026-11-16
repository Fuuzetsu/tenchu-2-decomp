#!/usr/bin/env python3
"""Check story facial cycles, TIM helpers and flames with owned instruction state.

Reuses the existing returning-ABI, RNG and real effect-pool fixtures. GPU upload
is supplied; facial cycles also have a supplied-texture mode for live-state tests.
These bounded cases do not establish rendered scenes or ordinary play.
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
from check_effect_pool import patch, run, verify, word
from check_geometry import ROOT, signed
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half, set_flame
from check_story_commands import (
    ACTORS,
    ACTOR_POINTER,
    ARCHIVES,
    ARCHIVE_TABLE,
    FACE_STATES,
    FACES,
    FRAME,
    SEED,
    UPLOADS,
    initial as command_initial,
)
from check_story_motion import CODE, LOAD, StoryMotionMachine
from check_water_effects import WaterMachine, construct, peek, prepare

DECODE, APPLY, FLAMES, PALETTE = 0x800D56B0, 0x800D5758, 0x800D66BC, 0x800D67E8
UPLOAD, IMAGE, PALETTE_IMAGE = 0x8006C868, 0x800D77E0, 0x800D7800
REGIONS, TEXTURE_MODELS = 0x800D6F30, 0x800D78B0
DATA, OUTPUT = 0x80160040, 0x80162040
MOTION, MODEL, OTHER_MODEL, HEADER, OTHER_HEADER = (
    0x801C0008,
    0x801D0008,
    0x801D4008,
    0x801D8008,
    0x801D8028,
)
SOURCES = (
    (FACES, "story_faces.c"),
    (DECODE, "story_face_image.c"),
    (APPLY, "story_face_texture.c"),
    (PALETTE, "story_palette_image.c"),
    (FLAMES, "story_flames.c"),
)


def number(state, at, fmt="<I"):
    return struct.unpack(fmt, peek(state, at, struct.calcsize(fmt)))[0]


class FaceMachine(StoryMotionMachine):
    def __init__(self, image, module, replacements=(), *, supplied_texture=False):
        super().__init__(image, module, replacements)
        self.supplied_texture = supplied_texture
        for entry in (UPLOAD, *((APPLY,) if supplied_texture else ())):
            put(self, entry, bytes.fromhex("0800e00300000000"))
        for entry in (FACES, DECODE, APPLY, PALETTE, UPLOAD):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.reset()

    def reset(self, changes=None):
        self.events, self.random = [], []
        self.counts, self.changes = Counter(), changes or {}

    def mutate(self, name):
        index = self.counts[name]
        self.counts[name] += 1
        for at, data in self.changes.get((name, index), ()):
            put(self, at, data)

    def on_random(self, cpu, address, size, data):
        super().on_random(cpu, address, size, data)
        self.events.append(("random", self.random[-1]))
        self.mutate("random")

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        supplied = address == UPLOAD or address == APPLY and self.supplied_texture
        if address == APPLY:
            self.events.append(("face", args[0], signed(args[1])))
            if supplied:
                count = struct.unpack("<I", get(self, UPLOADS, 4))[0]
                put(self, UPLOADS, struct.pack("<I", (count + 1) & 0xFFFFFFFF))
                self.mutate("face")
        elif address == UPLOAD:
            self.events.append(("upload", get(self, args[0], 8), args[1]))
            self.mutate("upload")
        if supplied:
            for reg in (
                *range(mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_T7 + 1),
                mips.UC_MIPS_REG_T8,
                mips.UC_MIPS_REG_T9,
                mips.UC_MIPS_REG_V1,
            ):
                cpu.reg_write(reg, 0xBADC0000 + reg)
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
        elif address in self.entries:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.entries[address])


def expected_faces(state, changes, *, real_texture=False):
    events, counts = [], Counter()

    def mutate(name):
        index = counts[name]
        counts[name] += 1
        for at, data in changes.get((name, index), ()):
            patch(state, at, data)

    def random():
        seed = number(state, SEED)
        events.append(("random", seed))
        mutate("random")
        seed, result = next_random(number(state, SEED))
        word(state, SEED, seed)
        return result

    def texture(actor, index):
        archive = number(state, ARCHIVE_TABLE + actor * 4)
        image = number(state, archive + 4 + index * 4)
        motion = number(state, ACTOR_POINTER) + actor * 488
        model = number(state, motion + 480, "<i")
        if real_texture:
            events.extend(expected_apply(state, image, model, lambda: mutate("upload")))
            return
        events.append(("face", image, model))
        word(state, UPLOADS, number(state, UPLOADS) + 1)
        mutate("face")

    for actor in range(32):
        if not number(state, ARCHIVE_TABLE + actor * 4):
            continue
        at = FACE_STATES + actor * 8
        animation = number(state, at + 4)
        first = animation & 255
        if first & 128 and number(state, at) & 15 != 8:
            phase = first & 127
            if phase in (1, 2):
                texture(actor, 8 if phase == 1 else 7)
                first += 1
            elif phase:
                texture(actor, number(state, at) & 15)
                first = 128
            elif (number(state, FRAME, "<i") >> 3) & 15 == actor and random() & 7 == 0:
                if number(state, UPLOADS, "<i") < 8:
                    texture(actor, 7)
                first += 1
        second = animation >> 8 & 255
        if second & 128:
            phase = second & 127
            if phase in (3, 6):
                texture(actor, 24 if phase == 3 else 23)
                second += 1
            elif phase == 8:
                second += -5 if random() & 1 else 1
            elif phase == 9:
                texture(actor, (number(state, at) >> 8 & 255) + 16)
                second = 128
            elif phase:
                second += 1
            elif random() & 1 == 0:
                texture(actor, 23)
                second += 7 if random() & 1 else 1
        word(state, at + 4, first | second << 8)
    return events


def face_case(machines, template, actors, frame, seed, uploads, changes=None):
    state = {at: bytearray(data) for at, data in template.items()}
    patch(state, ARCHIVE_TABLE, bytes(128))
    for slot, first, second, held in actors:
        word(state, ARCHIVE_TABLE + slot * 4, ARCHIVES + slot * 0x500)
        patch(
            state,
            FACE_STATES + slot * 8,
            struct.pack("<2I", held, 0xA96B0000 | first | second << 8),
        )
        word(state, ACTORS + slot * 488 + 480, 17 + slot)
    word(state, FRAME, frame)
    word(state, SEED, seed)
    word(state, UPLOADS, uploads)
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
        machine.reset(changes)
    expected = expected_faces(state, changes or {})
    for machine in machines:
        machine.checked_call(FACES, -0x80000000)
        if machine.events != expected:
            raise ValueError(
                f"facial cycle calls differ for {actors, frame, seed, uploads}: {machine.events} != {expected}"
            )
    verify(machines, state)


def expected_decode(state, data, image, slot):
    flags = number(state, data)
    data += 4
    if flags & 8:
        size = number(state, data, "<i")
        word(state, image + 24, data + 12)
        data += (size >> 2) * 4
    data += 4
    for offset in (0, 2, 4):
        half(state, image + 4 + offset, number(state, data + offset, "<h"))
    height = number(state, data + 6, "<h")
    word(state, image + 12, data + 8)
    half(state, image + 10, height)
    if slot >= 0:
        for offset in (0, 2):
            half(
                state,
                image + 4 + offset,
                number(state, image + 4 + offset, "<h")
                + number(state, REGIONS + slot * 8 + offset, "<h"),
            )


def expected_apply(state, data, model, after_upload=None):
    events = [("face", data, model)]
    word(state, UPLOADS, number(state, UPLOADS) + 1)
    slot = -1
    if model > 10:
        matches = [
            i for i in range(6) if number(state, TEXTURE_MODELS + i * 2, "<h") == model
        ]
        if not matches:
            return events
        slot = matches[-1]
    expected_decode(state, data + 4, IMAGE, slot)
    events.append(("upload", peek(state, IMAGE + 4, 8), number(state, IMAGE + 12)))
    if after_upload:
        after_upload()
    word(state, IMAGE, number(state, IMAGE) & 3)
    return events


def image_state():
    state = owned((), ((0x800D6EE4, 0x1760), (DATA - 8, 0xA10), (OUTPUT - 8, 48)))
    for slot in range(6):
        patch(
            state,
            REGIONS + slot * 8,
            struct.pack("<4h", -32768 + slot * 12000, 32767 - slot * 11000, 256, 128),
        )
    patch(state, TEXTURE_MODELS, struct.pack("<6h", 11, 25, 11, 42, 32767, 25))
    return state


def tim(state, mode, pattern=0):
    word(state, DATA, 0x10)
    word(state, DATA + 4, mode)
    block = DATA + 8
    palette, count = None, 0
    if mode & 8:
        count = 256 if mode & 1 else 16
        palette = block + 12
        word(state, block, 12 + count * 2)
        patch(state, block + 4, struct.pack("<4h", -1, 32767, count, 1))
        colors = [0 if i % 5 == 0 else i + 1 for i in range(count)]
        if pattern == 1:
            colors[-1] |= 0x8000
        elif pattern == 2:
            colors = [0x8000] * count
        elif pattern == 3:
            colors[0] = 0x8001
        elif pattern == 4:
            colors = [0] * count
        patch(state, palette, struct.pack(f"<{count}H", *colors))
        block += 12 + count * 2
    word(state, block, 28)
    patch(state, block + 4, struct.pack("<2h2H", 32760, -32760, 2, 4))
    return block, palette, count


def expected_palette(state, mode, pixel_block, palette, count):
    word(state, PALETTE_IMAGE, mode & 3)
    patch(state, PALETTE_IMAGE + 4, peek(state, pixel_block + 4, 8))
    word(state, PALETTE_IMAGE + 12, pixel_block + 12)
    if palette is not None:
        patch(state, PALETTE_IMAGE + 16, peek(state, DATA + 12, 8))
        word(state, PALETTE_IMAGE + 24, palette)
        colors = list(struct.unpack(f"<{count}H", peek(state, palette, count * 2)))
        if not any(color & 0x7FFF and color & 0x8000 for color in colors):
            patch(
                state,
                palette,
                struct.pack(
                    f"<{count}H", *(color | 0x8000 if color else 0 for color in colors)
                ),
            )


def image_case(machines, state, entry, args, reference, result=None, changes=None):
    for machine in machines:
        machine.reset(changes)
        for at, data in state.items():
            put(machine, at, bytes(data))
    events = reference(state)
    for machine in machines:
        actual = machine.checked_call(entry, *args) & 0xFFFFFFFF
        if (result is not None and actual != result) or machine.events != events:
            raise ValueError(
                f"story image {entry:#x} calls/return differ: {machine.events} != {events}, return {actual:#x}"
            )
    verify(machines, state)


def integrated_faces(machines, template, mode, seed, changes):
    state = {at: bytearray(data) for at, data in template.items()}
    tim(state, mode)
    patch(state, TEXTURE_MODELS, struct.pack("<6h", 11, 25, 11, 42, 32767, 25))
    for slot in range(6):
        patch(state, REGIONS + slot * 8, struct.pack("<4h", slot * 64, 256, 128, 128))
    for actor in range(32):
        word(state, ARCHIVE_TABLE + actor * 4, ARCHIVES + actor * 0x500)
        for index in range(272):
            word(state, ARCHIVES + actor * 0x500 + 4 + index * 4, DATA)
        animation = (0x8080, 0x8981, 0x8382, 0x86FF)[actor % 4]
        word(state, FACE_STATES + actor * 8, 0x0302)
        word(state, FACE_STATES + actor * 8 + 4, animation)
        word(state, ACTORS + actor * 488 + 480, (0, 11, 25, 777)[actor % 4])
    word(state, SEED, seed)
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
    for frame in range(12):
        word(state, FRAME, frame, machines)
        word(state, UPLOADS, 0, machines)
        expected = expected_faces(state, changes, real_texture=True)
        for machine in machines:
            machine.reset(changes)
            machine.checked_call(FACES)
            if machine.events != expected:
                raise ValueError(
                    f"integrated facial upload order differs at frame {frame}"
                )
        verify(machines, state)
    return 12


class FlameMachine(WaterMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image)
        put(self, LOAD, module)
        self.entries = {}
        for entry, at, code in replacements:
            put(self, at, code)
            self.entries[entry] = at
        self.changes, self.register_count = {}, 0
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.enter, begin=FLAMES, end=FLAMES)

    def enter(self, cpu, address, size, data):
        if address in self.entries:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.entries[address])

    def observe(self, cpu, address, size, data):
        super().observe(cpu, address, size, data)
        if self.events[-1][0] == "register":
            for at, changed in self.changes.get(self.register_count, ()):
                put(self, at, changed)
            self.register_count += 1


def flame_case(machines, count, parts, changes=None):
    for machine in machines:
        machine.changes, machine.register_count = {}, 0
    state, active = prepare(machines, count, (1, 2, 3, 4), 7)
    additions = owned(
        (),
        (
            (MOTION - 8, 504),
            (MODEL - 8, 92 + 32 * 88 + 16),
            (OTHER_MODEL - 8, 92 + 32 * 88 + 16),
            (HEADER - 8, 64),
        ),
    )
    state.update(additions)
    word(state, MOTION + 448, MODEL)
    word(state, MODEL, HEADER)
    word(state, OTHER_MODEL, OTHER_HEADER)
    half(state, HEADER + 6, parts)
    half(state, OTHER_HEADER + 6, 4)
    for machine in machines:
        for at, data in additions.items():
            put(machine, at, bytes(data))
        machine.changes, machine.register_count = changes or {}, 0
    events, part = [], 0
    while part < number(state, number(state, number(state, MOTION + 448)) + 6, "<h"):
        payload = construct(state, active, 6, 7, events) + 12
        for at, changed in (changes or {}).get(part, ()):
            patch(state, at, changed)
        word(state, payload + 0xD8, number(state, MOTION + 448) + 92 + part * 88)
        set_flame(state, payload, 1024, 120)
        half(state, payload + 0xBC, 0)
        word(state, payload + 0xD4, -16)
        part += 1
    run(machines, state, FLAMES, (MOTION, -1), events=events)


def check():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        spec = specs[target]
        source = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(source).hexdigest() != spec["sha256"] or result != source:
            raise ValueError(f"run the exact {target} build before facial checks")
        original.append(source)
        rebuilt.append(result)
    replacements = [
        (
            entry,
            CODE + i * 0x1000,
            compile_fixture(
                ROOT / "src/game/event.bin" / file,
                CODE + i * 0x1000,
                target="game/event.bin",
            ),
        )
        for i, (entry, file) in enumerate(SOURCES)
    ]
    faces = [
        FaceMachine(*original, supplied_texture=True),
        FaceMachine(*rebuilt, supplied_texture=True),
        FaceMachine(*original, replacements, supplied_texture=True),
    ]
    template = command_initial()
    patch(template, FACE_STATES, bytes((i * 53 + 17) & 255 for i in range(256)))
    count = 0
    face_case(faces, template, [], 0, 0, -1)
    count += 1
    for first, second in itertools.product((1, 127), repeat=2):
        face_case(faces, template, [(0, first, second, 0x0302)], 0, 0, -1)
        count += 1
    for slot, first, second, held, uploads in itertools.product(
        (0, 7, 15, 16, 31),
        (0, 128, 129, 130, 131, 136, 255),
        (0, 128, 129, 131, 134, 136, 137, 255),
        (0x0302, 0xFF08),
        (-1, 7, 8),
    ):
        face_case(
            faces, template, [(slot, first, second, held)], slot * 8, count % 4, uploads
        )
        count += 1
    for frame, seed in itertools.product(
        (-0x80000000, -1, 0, 7, 8, 127, 128, 0x7FFFFFFF), (0, 1, 0xFFFFFFFF)
    ):
        face_case(
            faces, template, [(i, 128, 128, 0x0100) for i in range(32)], frame, seed, 0
        )
        count += 1
    for changes in (
        {("face", 0): [(FACE_STATES, struct.pack("<2I", 0xFD07, 0xDEADBEEF))]},
        {("face", 0): [(ACTOR_POINTER, struct.pack("<I", ACTORS + 488))]},
        {("face", 0): [(ARCHIVE_TABLE, struct.pack("<I", ARCHIVES + 0x500))]},
        {
            ("face", 0): [
                (ARCHIVE_TABLE + 4, struct.pack("<I", ARCHIVES + 0x500)),
                (FACE_STATES + 12, struct.pack("<I", 0x8080)),
            ]
        },
        {("random", 0): [(UPLOADS, struct.pack("<i", 8))]},
        {("random", 0): [(FRAME, struct.pack("<i", 80))]},
    ):
        for first in (128, 129):
            face_case(faces, template, [(0, first, 137, 0x0302)], 0, 0, 7, changes)
            count += 1
    print(
        f"Story faces: {count} owned cycles pass retail/rebuilt/independent C; real RNG, all slots/phases, upload threshold, cached animation and live archive/model/held state",
        flush=True,
    )
    images = [
        FaceMachine(*original),
        FaceMachine(*rebuilt),
        FaceMachine(*original, replacements),
    ]
    count = 0
    for flags, size, slot, alias in itertools.product(
        (0, 8, 9, 0xFFFFFFFB),
        (-16, -12, 0, 12, 15, 44, 47, 1024),
        (-32768, -1, 0, 5),
        (False, True),
    ):
        state = image_state()
        at = DATA + 0x100
        image = at - 4 if alias else OUTPUT
        word(state, at, flags)
        word(state, at + 4, size)

        def decode(expected):
            expected_decode(expected, at, image, slot)
            return []

        image_case(images, state, DECODE, (at, image, slot), decode)
        count += 1
    for mode, model, uploads, mutate in itertools.product(
        (0, 8, 9),
        (-0x80000000, -1, 0, 10, 11, 25, 42, 32767, 65547),
        (-0x80000000, -1, 7, 0x7FFFFFFF),
        (False, True),
    ):
        state = image_state()
        tim(state, mode)
        word(state, UPLOADS, uploads)
        matches = [
            slot
            for slot in range(6)
            if number(state, TEXTURE_MODELS + slot * 2, "<h") == model
        ]
        accepted = model <= 10 or bool(matches)
        changes = (
            {
                ("upload", 0): [
                    (IMAGE, struct.pack("<I", 0xDEADBEEF)),
                    (IMAGE + 6, struct.pack("<h", -71)),
                ]
            }
            if mutate
            else {}
        )

        def apply(expected):
            def upload():
                for at, data in changes.get(("upload", 0), ()):
                    patch(expected, at, data)

            return expected_apply(expected, DATA, model, upload)

        image_case(
            images,
            state,
            APPLY,
            (DATA, model),
            apply,
            IMAGE if accepted else 0,
            changes,
        )
        count += 1
    for mode, pattern in itertools.product((0, 1, 2, 3, 8, 9, 10, 11), range(5)):
        state = image_state()
        block, palette, colors = tim(state, mode, pattern)

        def palette_image(expected):
            expected_palette(expected, mode, block, palette, colors)
            return []

        image_case(images, state, PALETTE, (DATA,), palette_image, PALETTE_IMAGE)
        count += 1
    print(
        f"Story images: {count} owned cases pass; signed/unaligned palette skips, aliasing, retained descriptor fields, six-slot reverse lookup, count wrap, live upload results and real SDK TIM parsing",
        flush=True,
    )
    integrated = 0
    for mode, seed, mutate in itertools.product((0, 8, 9), (0, 1), (False, True)):
        changes = (
            {
                ("upload", 0): [
                    (IMAGE, struct.pack("<I", 0xABCD123F)),
                    (FACE_STATES + 8, struct.pack("<I", 0xFD04)),
                    (ACTORS + 488 + 480, struct.pack("<i", 25)),
                ]
            }
            if mutate
            else {}
        )
        integrated += integrated_faces(images, template, mode, seed, changes)
    print(
        f"Story facial integration: {integrated} ticks pass through real animation, slot lookup, TIM decoding and upload publication; GPU transfer remains supplied",
        flush=True,
    )
    flames = [
        FlameMachine(*original),
        FlameMachine(*rebuilt),
        FlameMachine(*original, replacements),
    ]
    count = 0
    for residents, parts in itertools.product(
        (0, 60, 62), (-32768, -1, 0, 1, 8, 20, 32)
    ):
        flame_case(flames, residents, parts)
        count += 1
    for changes in (
        {0: [(MOTION + 448, struct.pack("<I", OTHER_MODEL))]},
        {
            0: [(HEADER + 6, struct.pack("<h", 5))],
            2: [(HEADER + 6, struct.pack("<h", 1))],
        },
    ):
        for residents in (0, 62):
            flame_case(flames, residents, 2, changes)
            count += 1
    print(
        f"Story flames: {count} cases pass with the real allocator/registration/eviction/memset; live model/count changes, all joint parents, complete payloads, guards and returning ABI",
        flush=True,
    )


if __name__ == "__main__":
    check()
