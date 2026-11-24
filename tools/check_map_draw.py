#!/usr/bin/env python3
"""Check world drawing orchestration against retail and the complete C draft.

RNG, scalar trigonometry, length and background rotation execute. Model drawing,
view setup, visibility, streaming and object updates are supplied boundaries.
Owned state, scratch-stack handoff and call order are checked, not GPU pixels or
ordinary play. Cleanup runs the actual model/free wrappers and allocator.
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
from check_geometry import ATAN, ROOT, SIN, SQRT, short, signed
from check_graphics import get, put
from check_map_culling import ALTERNATE, CULL, DEPTH, VIEW
from check_map_loading import GP_NAMES, PRESENT, rotate_background
from check_map_models import RESIDENT, SLOTS_POINTER, owned
from check_map_resources import SEQUENCE, SETTINGS
from check_map_visibility import HEADERS, SLOTS
from check_memory import BASE as HEAP
from check_memory import LAST_ALLOCATION, RELEASE, expect_layout, initialize
from check_models import BACKUP, COLORS, CURRENT, FREE, UPDATE
from check_sprite_spawns import half
from check_water_effects import peek

DRAW, CLEANUP, DRAFT = 0x8004C764, 0x8004CE34, 0x801B0000
DRAW_MODEL, SET_VIEW = 0x800183C0, 0x80073FB0
STREAM, OBJECTS, CONTACTS, ACTIONS, AUDIO, FREE_OBJECTS = (
    0x8004BE14,
    0x80051410,
    0x8004E124,
    0x8005D78C,
    0x8004BCC0,
    0x8005151C,
)
MODE, TICK, RGB, COLOR_EFFECT, ALL_LOADED = (
    0x8008E4F0,
    0x8008EAA4,
    0x8008E4D8,
    0x8008E4E0,
    0x8008EB56,
)
BACKGROUNDS = (0x80180008, 0x80180108, 0x80180208)
BACKGROUND_POINTERS = (0x8008EB7C, 0x8008EB80, 0x8008EB44)
SCRATCH = 0x1F800000
SKIP_PALETTE = (0, 2, 9, 14, 16, 18)
BLACK_SEQUENCES = (16, 17, 186, 117)
DEFAULT_VIEW = (123, -456, 789, 3210, -8123, 9000, -34, 0)
DEFAULT_COLORS = (12, 34, 56, 78, 90, 123)


class DrawMachine(ThinkingMachine):
    def __init__(self, image, draft=None):
        super().__init__(image)
        self.cpu.mem_map(SCRATCH, 4096)
        self.events, self.replies, self.mutations = [], {}, {}
        if draft is not None:
            put(self, DRAFT, draft)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.redirect, begin=DRAW, end=DRAW)
        for entry in (
            DRAW_MODEL,
            SET_VIEW,
            UPDATE,
            CULL,
            STREAM,
            OBJECTS,
            CONTACTS,
            ACTIONS,
            AUDIO,
            FREE_OBJECTS,
            FREE,
            RELEASE,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, DRAFT)

    def boundary(self, cpu, address, size, data):
        argument = cpu.reg_read(mips.UC_MIPS_REG_A0)
        stack = cpu.reg_read(mips.UC_MIPS_REG_SP)
        skip, reply = True, 0
        if address == SET_VIEW:
            event = ("view", read(self, argument, "<7iI"))
        elif address == DRAW_MODEL:
            event = (
                "draw",
                argument,
                read(self, MODE, "<H")[0],
                read(self, DEPTH, "<i")[0],
            )
            put(self, CURRENT, struct.pack("<I", COLORS + 1024))
            reply = self.replies.get(argument, 1)
        elif address == UPDATE:
            event = (
                "update_part",
                argument,
                read(self, argument + 24, "<3i"),
                read(self, argument + 80, "<4h"),
            )
            skip = False
        elif address == CULL:
            event = ("cull", read(self, MODE, "<H")[0])
            if stack != SCRATCH + 0x3E4:
                raise ValueError(
                    "map visibility did not receive the retail scratch stack"
                )
        elif address == STREAM:
            event = ("stream", short(argument))
        elif address == OBJECTS:
            event = ("objects", signed(argument))
        elif address in (CONTACTS, ACTIONS, AUDIO, FREE_OBJECTS):
            event = (
                {
                    CONTACTS: "contacts",
                    ACTIONS: "actions",
                    AUDIO: "audio",
                    FREE_OBJECTS: "free_objects",
                }[address],
            )
        else:
            event = ("free_model" if address == FREE else "free_heap", argument)
            skip = False
        if address not in (CULL, RELEASE) and SCRATCH <= stack < SCRATCH + 1024:
            raise ValueError("map drawing failed to restore its RAM stack")
        self.events.append(event)
        for target, contents in self.mutations.get(event[:2], ()):
            put(self, target, contents)
        if skip:
            cpu.reg_write(mips.UC_MIPS_REG_V0, reply & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def value(expected, address, fmt):
    return struct.unpack(fmt, peek(expected, address, struct.calcsize(fmt)))[0]


def length(math, vector):
    rescale = any(signed(abs(v)) > 32767 for v in vector)
    square = sum((v >> 8 if rescale else v) ** 2 for v in vector) & 0xFFFFFFFF
    return signed(math.call(SQRT, square) << (8 if rescale else 0))


def draw_case(
    machines,
    math,
    *,
    resident=1,
    flags=15,
    alternate=0,
    sequence=0,
    tick=0,
    seed=1,
    view=DEFAULT_VIEW,
    colors=DEFAULT_COLORS,
    effect=0,
    low=40,
    high=200,
    pattern=0,
    present=None,
    all_loaded=0,
    rotation=0,
    replies=None,
    mutations=None,
    settings=None,
):
    resident, alternate, sequence = map(short, (resident, alternate, sequence))
    replies, mutations = replies or {}, mutations or {}
    expected = owned(
        (),
        (
            (SETTINGS - 28, 26 * 20 + 16),
            (RESIDENT - 8, 20),
            (0x8008EB30, 0x60),
            (DEPTH - 8, 0x30),
            (RGB - 8, 48),
            (SEQUENCE - 8, 20),
            (VIEW - 8, 48),
            (SEED - 8, 20),
            (BACKUP - 8, 2064),
            (COLORS - 8, 2064),
            (SLOTS - 8, 128 * 184 + 16),
            (HEADERS - 8, 128 * 64 + 16),
            *((model - 8, 196) for model in BACKGROUNDS),
        ),
    )
    if settings is None:
        for index in range(-1, 25):
            patch(
                expected,
                SETTINGS + index * 20,
                struct.pack(
                    "<iI6h", 12345 + index * 100, flags, *(short(c) for c in colors)
                ),
            )
    else:
        patch(expected, SETTINGS, settings)
    half(expected, RESIDENT, resident)
    half(expected, ALTERNATE, alternate)
    half(expected, SEQUENCE, sequence)
    half(expected, MODE, 0x6123)
    half(expected, ALL_LOADED, all_loaded)
    word(expected, COLOR_EFFECT, effect)
    word(expected, TICK, tick)
    word(expected, DEPTH, 1750)
    word(expected, CURRENT, COLORS)
    word(expected, SEED, seed)
    word(expected, SLOTS_POINTER, SLOTS)
    patch(expected, VIEW, struct.pack("<7iI", *view))
    patch(expected, BACKUP + 200 * 4, bytes([low & 255]))
    patch(expected, BACKUP + 255 * 4, bytes([high & 255]))
    active = 0
    for index in range(128):
        model, header = SLOTS + index * 184, HEADERS + index * 64
        page = (-1, 0, 1, -2, 32767)[(index + pattern) % 5]
        visible = (0, 1, 0xFFFFFFFF)[(index + pattern) % 3]
        word(expected, model, header)
        half(expected, model + 180, page)
        word(expected, header, visible)
        active += page != -1
    half(expected, PRESENT, active if present is None else present)
    for pointer, model in zip(BACKGROUND_POINTERS, BACKGROUNDS):
        word(expected, pointer, model)
        word(expected, model + 4, 0x7FFF1234)
        word(expected, model + 92, 0)
        half(expected, model + 92 + 22, 0)
        patch(expected, model + 92 + 80, struct.pack("<4h", 0, short(rotation), 0, -1))
    scratch = bytearray([0xAD] * 1024)
    for machine in machines:
        machine.events.clear()
        machine.random.clear()
        machine.replies, machine.mutations = replies, mutations
        machine.cpu.mem_write(SCRATCH, bytes(scratch))
        for base, region in expected.items():
            put(machine, base, bytes(region))

    events = []

    def emit(event):
        events.append(event)
        for target, contents in mutations.get(event[:2], ()):
            patch(expected, target, contents)

    def setting(offset, fmt):
        return value(
            expected, SETTINGS + value(expected, RESIDENT, "<h") * 20 + offset, fmt
        )

    def draw(model):
        word(expected, CURRENT, COLORS + 1024)
        emit(("draw", model, value(expected, MODE, "<H"), value(expected, DEPTH, "<i")))
        return signed(replies.get(model, 1))

    if setting(4, "<I") & 2:
        current_view = struct.unpack("<7iI", peek(expected, VIEW, 32))
        emit(
            (
                "view",
                (
                    0,
                    0,
                    0,
                    *(signed(current_view[i + 3] - current_view[i]) for i in range(3)),
                    current_view[6],
                    0,
                ),
            )
        )
        depth = value(expected, DEPTH, "<i")
        half(expected, MODE, 4)
        word(expected, DEPTH, 2047)
        draw(value(expected, BACKGROUND_POINTERS[1], "<I"))
        if setting(4, "<I") & 8 and not value(expected, TICK, "<I") & 1:
            model = value(expected, BACKGROUND_POINTERS[0], "<I")
            angle = short(value(expected, model + 174, "<h") + 1)
            emit(rotate_background(expected, model, angle, math))
        draw(value(expected, BACKGROUND_POINTERS[0], "<I"))
        word(expected, DEPTH, depth)
    emit(("view", struct.unpack("<7iI", peek(expected, VIEW, 32))))
    if setting(4, "<I") & 4:
        half(expected, MODE, 5)
        draw(value(expected, BACKGROUND_POINTERS[2], "<I"))
    special = value(expected, ALTERNATE, "<h") and (
        value(expected, RESIDENT, "<h") in (5, 6)
        or value(expected, SEQUENCE, "<h") == 126
    )
    half(expected, MODE, 0x8003 if special or not setting(4, "<I") & 2 else 0x8002)
    emit(("cull", value(expected, MODE, "<H")))
    if not value(expected, ALTERNATE, "<h"):
        emit(("stream", 0))
    loaded = 0
    for index in range(128):
        slots = value(expected, SLOTS_POINTER, "<I")
        model = slots + index * 184
        if value(expected, model + 180, "<h") == -1:
            continue
        loaded += 1
        if value(expected, value(expected, model, "<I"), "<I") and draw(model) == -1:
            slots = value(expected, SLOTS_POINTER, "<I")
            word(expected, value(expected, slots + index * 184, "<I"), 0)
    if short(loaded) == value(expected, PRESENT, "<h") and setting(4, "<I") & 1:
        half(expected, ALL_LOADED, 1)
    random_expected = []
    if value(expected, RESIDENT, "<h") not in SKIP_PALETTE:
        low = value(expected, BACKUP + 200 * 4, "<B")
        difference = value(expected, BACKUP + 255 * 4, "<B") - low
        initial_seed = value(expected, SEED, "<I")
        next_seed, random = next_random(initial_seed)
        random_expected.append(initial_seed)
        word(expected, SEED, next_seed)
        difference = signed(difference * ((random & 31) + 32)) >> 6
        for index in range(248, 256):
            amount = signed(
                low
                + (
                    signed(difference * (math.call(SIN, index * 128 - 28544) + 4096))
                    >> 12
                )
            )
            blue = min(signed(amount * 0xC000), 0xFF0000) & 0xFF0000
            green = min(signed(amount * 224), 0xFF00) & 0xFF00
            word(
                expected,
                value(expected, CURRENT, "<I") + index * 4,
                blue | green | min(amount, 255),
            )
    emit(("objects", setting(0, "<i")))
    if not value(expected, ALTERNATE, "<h"):
        emit(("contacts",))
        emit(("actions",))
        emit(("audio",))
    current_view = struct.unpack("<7iI", peek(expected, VIEW, 32))
    vector = [signed(current_view[i + 3] - current_view[i]) for i in range(3)]
    vertical = length(math, (0, vector[1], 0))
    horizontal = length(math, (vector[0], 0, vector[2]))
    if current_view[4] > current_view[1]:
        vertical = signed(-vertical)
    pitch = math.call(ATAN, vertical, horizontal)
    if value(expected, SEQUENCE, "<h") in BLACK_SEQUENCES:
        background = (0, 0, 0)
    else:
        background = struct.unpack(
            "<3h",
            peek(
                expected,
                SETTINGS
                + value(expected, RESIDENT, "<h") * 20
                + (14 if pitch < 224 else 8),
                6,
            ),
        )
        if value(expected, COLOR_EFFECT, "<i") and background[2] + 32 >= 247:
            background = (*background[:2], 247)
    patch(expected, RGB, bytes(v & 255 for v in background))
    struct.pack_into("<I", scratch, 0x3FC, 0x801FEFB0)
    for machine in machines:
        machine.checked_call(DRAW)
        if machine.events != events or machine.random != random_expected:
            raise ValueError(
                f"map draw call/RNG order differs: {machine.events!r} != {events!r}"
            )
        if machine.cpu.mem_read(SCRATCH, 1024) != scratch:
            raise ValueError("map renderer changed scratch outside the saved stack")
    verify(machines, expected)


def check_draw(machines, math):
    cases = []
    for resident, alternate in itertools.product(range(-1, 25), (0, 1)):
        cases.append(
            dict(
                resident=resident,
                alternate=alternate,
                flags=resident & 15,
                pattern=resident % 5,
            )
        )
    for flags, tick, rotation in itertools.product(range(16), (0, 1), (-32768, 32767)):
        cases.append(dict(flags=flags, tick=tick, rotation=rotation))
    for resident, sequence, alternate in itertools.product(
        (4, 5, 6, 7), (125, 126, 127), (0, -1)
    ):
        cases.append(dict(resident=resident, sequence=sequence, alternate=alternate))
    for sequence, effect, dy in itertools.product(
        (15, 16, 17, 18, 116, 117, 118, 185, 186, 187), (0, 1), (-50000, 0, 50000)
    ):
        cases.append(
            dict(sequence=sequence, effect=effect, view=(0, 0, 0, 10000, dy, 0, 0, 0))
        )
    for blue, effect, dy in itertools.product(
        (-32768, -1, 0, 214, 215, 216, 247, 255, 256, 32767), (-1, 0, 1), (-3500, -3600)
    ):
        cases.append(
            dict(
                colors=(-1, 256, blue, 32767, -32768, blue),
                effect=effect,
                view=(0, 0, 0, 10000, dy, 0, 0, 0),
            )
        )
    for low, high, seed in itertools.product(
        (0, 64, 255), (0, 128, 255), (0, 1, 0xFFFFFFFF)
    ):
        cases.append(dict(low=low, high=high, seed=seed))
    for reply, present, initial in itertools.product(
        (-1, -2, 0, 1, 65535), (None, 0, 128), (0, 1, -1)
    ):
        cases.append(
            dict(
                replies={SLOTS + i * 184: reply for i in range(128)},
                present=present,
                all_loaded=initial,
            )
        )
    changes = (
        (0, ("draw", BACKGROUNDS[1]), ((TICK, "<i", 1), (DEPTH, "<i", -999))),
        (0, ("draw", BACKGROUNDS[0]), ((DEPTH, "<i", 999),)),
        (
            0,
            ("draw", BACKGROUNDS[1]),
            ((BACKGROUND_POINTERS[0], "<I", BACKGROUNDS[2]),),
        ),
        (0, ("cull", 0x8002), ((ALTERNATE, "<h", 1),)),
        (1, ("cull", 0x8002), ((ALTERNATE, "<h", 0),)),
        (0, ("stream", 0), ((SLOTS + 180, "<h", 0), (HEADERS, "<I", 1))),
        (0, ("stream", 0), ((SLOTS + 184 + 180, "<h", -1), (ALL_LOADED, "<h", 1))),
        (0, ("draw", SLOTS + 184), ((RESIDENT, "<h", 2),)),
        (0, ("draw", SLOTS + 184), ((SLOTS + 184, "<I", HEADERS),)),
        (0, ("draw", SLOTS + 184), ((MODE, "<H", 0x4321), (DEPTH, "<i", -3))),
        (0, ("objects", 12445), ((ALTERNATE, "<h", 1),)),
        (1, ("objects", 12445), ((ALTERNATE, "<h", 0),)),
        (0, ("contacts",), ((ALTERNATE, "<h", 1), (COLOR_EFFECT, "<i", 1))),
        (0, ("actions",), ((SEQUENCE, "<h", 117),)),
        (0, ("audio",), ((SEQUENCE, "<h", 18), (VIEW + 16, "<i", 34567))),
    )
    for alternate, event, mutations in changes:
        cases.append(
            dict(
                alternate=alternate,
                replies={SLOTS + 184: -1},
                mutations={
                    event: [
                        (address, struct.pack(fmt, value))
                        for address, fmt, value in mutations
                    ]
                },
            )
        )
    for camera, target in (
        ((0, 0, 0), (0, 0, 0)),
        ((2147483647, -2147483648, 0), (-2147483648, 2147483647, -32768)),
        ((1000000000, -1000000000, 1000000000), (-1000000000, 1000000000, -1000000000)),
        ((0, 0, 0), (10000, -3570, 0)),
        ((0, 0, 0), (10000, -3580, 0)),
    ):
        cases.append(dict(view=(*camera, *target, -2147483648, 0x80170000)))
    for options in cases:
        try:
            draw_case(machines, math, **options)
        except Exception as error:
            raise ValueError(f"map draw case failed: {options}") from error
    return len(cases)


def check_cleanup(machines):
    count = 0
    for order in ((0, 1, 2), (2, 1, 0), (0, 0, 2), (None, 1, None)):
        states = []
        for machine in machines:
            blocks = [
                address + 8
                for address in initialize(machine, [(45, True)] * 3 + [(512, False)])
            ][:3]
            pointers = [0 if index is None else blocks[index] for index in order]
            for target, pointer in zip(BACKGROUND_POINTERS, pointers):
                put(machine, target, struct.pack("<I", pointer))
            machine.events.clear()
            machine.mutations = {}
            machine.checked_call(CLEANUP)
            expected = [
                (name, pointer)
                for pointer in pointers
                for name in ("free_model", "free_heap")
            ] + [("free_objects",)]
            if machine.events != expected:
                raise ValueError("map cleanup changed model/object release order")
            if tuple(
                read(machine, target, "<I")[0] for target in BACKGROUND_POINTERS
            ) != tuple(pointers):
                raise ValueError("map cleanup unexpectedly cleared model pointers")
            layout = (
                [(653, False)]
                if order in ((0, 1, 2), (2, 1, 0))
                else [(45, False), (45, True), (559, False)]
                if order == (0, 0, 2)
                else [(45, True), (45, False), (45, True), (512, False)]
            )
            expect_layout(machine, layout)
            if read(machine, LAST_ALLOCATION, "<I")[0] != HEAP + 8:
                raise ValueError("map cleanup changed the allocator search pointer")
            states.append(get(machine, HEAP, 4096))
        if any(state != states[0] for state in states[1:]):
            raise ValueError("map cleanup allocator state differs")
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before renderer checks")
    draft = compile_fixture(ROOT / "nonmatching/game.exe/map_draw.c", DRAFT, GP_NAMES)
    machines = [
        DrawMachine(original),
        DrawMachine(rebuilt),
        DrawMachine(original, draft),
    ]
    count = check_draw(machines, ThinkingMachine(original))
    cleanup = check_cleanup(machines)
    print(
        f"Map renderer: {count} complete draw/update cases and {cleanup} real cleanup cases pass retail/rebuilt/draft"
    )


if __name__ == "__main__":
    main()
