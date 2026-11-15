#!/usr/bin/env python3
"""Check placed animation/sprite drawing and the shared flame-contact lifecycle.

The existing MIPS/owned-state fixture executes memset, scalar SDK rotation,
collision allocation and contact dispatch. Projection and sprite submission are
bounded presentation inputs; burn/sound callbacks are observed, not rendered.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISIONS, COLLISION_COUNT
from check_collision_iterator import CURSOR, DISTANCE
from check_effect_pool import MEMSET, patch, run, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_map_objects import ACTORS, DRAW, FLAME, POSITIONS, PREVIOUS, ObjectMachine
from check_map_objects import number
from check_models import IDENTITY_MATRIX, UPDATE
from check_sprite_effects import PROJECT, SUBMIT, divide
from check_sprite_spawns import half
from check_water_effects import peek

ANIMATION, SPRITE, FIRE = 0x8004F27C, 0x8004F57C, 0x8004F750
SOURCES = (
    (ANIMATION, "map_object_animation", 768),
    (SPRITE, "map_object_sprite", 468),
    (FIRE, "map_object_flame", 832),
)
TEMPLATES, SECONDARY, SPRITE7, FLAME_SPRITE = (
    0x800C6138,
    0x800C61C8,
    0x800C6238,
    0x800C51C8,
)
POSITION, PHASE = 0x80140008, 0x80141008


class DivisionTrap(Exception):
    pass


class MapSpriteMachine(ObjectMachine):
    def __init__(self, image, drafts=()):
        super().__init__(image)
        self.projection = (16, (137, -211))
        self.sprite_mutations = {}
        self.entries = {}
        for entry, address, code in drafts:
            put(self, address, code)
            self.entries[entry] = address
        for entry in (MEMSET, UPDATE, PROJECT, SUBMIT):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        for entry, _, size in SOURCES:
            address = self.entries.get(entry, entry)
            for offset in range(0, size, 4):
                if get(self, address + offset, 4) == b"\x0d\x00\x07\x00":
                    self.cpu.hook_add(
                        unicorn.UC_HOOK_CODE,
                        self.trap,
                        begin=address + offset,
                        end=address + offset,
                    )

    def trap(self, cpu, address, size, data):
        raise DivisionTrap()

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address == MEMSET:
            if args[2] != 88:
                return
            event, key = ("clear", args[1], args[2]), "clear"
        elif address == UPDATE:
            key = "global" if args[0] == FLAME else "local"
            event = ("coordinate", key, get(self, args[0], 88))
        elif address == PROJECT:
            key = "project"
            event = (key, get(self, args[0], 88), get(self, args[1] - 4, 36))
        elif address == SUBMIT:
            key = "draw"
            event = (key, short(args[1]), get(self, args[0], 36))
        else:
            return super().boundary(cpu, address, size, data)
        self.events.append(event)
        for target, contents in self.sprite_mutations.get(key, ()):
            put(self, target, contents)
        if address == PROJECT:
            depth, xy = self.projection
            if xy is not None:
                put(self, args[1], struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        if address in (PROJECT, SUBMIT):
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initial_state(*, phase, previous, slot, count, height, position):
    expected = owned(
        (),
        (
            (POSITION - 8, 32),
            (PHASE - 8, 24),
            (TEMPLATES - 8, 0x130),
            (FLAME_SPRITE - 8, 52),
            (FLAME - 8, 104),
            (PREVIOUS - 8, 20),
            (COLLISIONS - 8, 64 * 48 + 16),
            (COLLISION_COUNT - 8, 20),
            (CURSOR - 8, 36),
            (ACTORS - 8, 3 * 360 + 16),
            (POSITIONS - 8, 3 * 32 + 16),
        ),
    )
    patch(expected, POSITION, struct.pack("<4i", *position, -98765))
    half(expected, PHASE, phase)
    half(expected, PHASE + 4, 45)
    half(expected, FLAME + 86, slot)
    half(expected, COLLISION_COUNT, count)
    word(expected, PREVIOUS, previous)
    for template in (
        *(TEMPLATES + i * 36 for i in range(4)),
        *(SECONDARY + i * 36 for i in range(3)),
        SPRITE7,
        FLAME_SPRITE,
    ):
        half(expected, template + 10, height)
    return expected


def expected_sprite(expected, entry, kind, scale, projection, mutations, phase=PHASE):
    events = []

    def value(address, fmt="<h"):
        return number(expected, address, fmt)

    def emit(key, event):
        events.append(event)
        for target, contents in mutations.get(key, ()):
            patch(expected, target, contents)

    if entry != FIRE:
        half(expected, phase, (value(phase) + 1) & (63 if entry == ANIMATION else 7))
    if entry == SPRITE:
        scale = (value(phase) << 7) + 1152
    emit("clear", ("clear", 0, 88))
    xyz = list(struct.unpack("<3i", peek(expected, POSITION, 12)))
    if entry == ANIMATION:
        age = value(phase)
        scale = (age << (7 if kind == 3 else 4)) + (1024 if kind == 3 else 3082)
        frame = age >> (3 if kind == 3 else 2)
        frame -= divide(frame, 3) * 3
        template = (TEMPLATES if kind == 3 else SECONDARY) + short(frame) * 36
    else:
        template = SPRITE7 if entry == SPRITE else FLAME_SPRITE
    descriptor = bytearray(peek(expected, template, 36))
    height = struct.unpack_from("<H", descriptor, 10)[0]
    if entry == ANIMATION:
        color = ((240 if kind == 3 else 128) - (age & 255) * 2) & 255
        descriptor[20:23] = bytes([color] * 3)
        xyz[1] = signed(xyz[1] - divide(signed(height * scale), 256))
        if kind == 3:
            xyz[1] = signed(xyz[1] - age * 16)
    elif entry == FIRE:
        if scale < 1024:
            xyz[1] = signed(xyz[1] + 30)
        elif 1024 < scale <= 1280:
            xyz[1] = signed(xyz[1] + 100)
            if not kind & 0x8000:
                xyz[0] = signed(xyz[0] + 50)
        elif scale >= 2048:
            xyz[1] = signed(xyz[1] - divide(signed(height * scale), 256))
    part = bytearray(88)
    struct.pack_into("<3i", part, 24, *xyz)
    emit("local", ("coordinate", "local", bytes(part)))
    part[4:22] = IDENTITY_MATRIX[:18]
    emit("project", ("project", bytes(part), bytes(descriptor)))
    depth, xy = projection
    if xy is not None:
        struct.pack_into("<2h", descriptor, 4, *xy)
    if depth > 0:
        denominator = signed(depth * 4)
        if denominator == 0:
            return events, True
        scales = [
            short(divide(signed(scale * factor), denominator))
            for factor in ((7200, 3600) if entry == SPRITE else (3600, 3600))
        ]
        struct.pack_into(
            "<2h", descriptor, 28, *(32767 if v < 0 else v for v in scales)
        )
        if entry == ANIMATION:
            struct.pack_into("<i", descriptor, 32, value(phase) << 8)
        elif entry == SPRITE:
            attribute = struct.unpack_from("<I", descriptor)[0]
            struct.pack_into("<I", descriptor, 0, (attribute & 0xCFFFFFFF) | 0x10000000)
            descriptor[20:23] = bytes(
                [(192 - ((value(phase) & 255) + 1) * 16) & 255] * 3
            )
        emit("draw", ("draw", short(depth), bytes(descriptor)))
    if entry == FIRE:
        half(expected, phase, (value(phase) + 1) & ~128)
        if not kind & 0x7FFF:
            if value(PREVIOUS, "<i") == value(phase) >> 8:
                half(expected, phase, 0)
            elif value(phase) & 127 > 45 and value(FLAME + 86) == -1:
                patch(expected, FLAME + 24, peek(expected, POSITION, 12))
                patch(expected, FLAME + 80, bytes(6))
                word(expected, FLAME, 0)
                emit("global", ("coordinate", "global", peek(expected, FLAME, 88)))
                patch(expected, FLAME + 4, IDENTITY_MATRIX[:18])
                word(expected, FLAME, 0)
                half(expected, FLAME + 86, -1)
                events.append(("collision", FLAME, 1))
                index = value(COLLISION_COUNT)
                half(expected, COLLISION_COUNT, index + 1)
                half(expected, FLAME + 86, index)
                record = COLLISIONS + index * 48
                patch(expected, record, bytes(48))
                word(expected, record, FLAME)
                patch(
                    expected,
                    record + 28,
                    struct.pack(
                        "<3h", *((500, 300, 500) if scale == 4096 else (150, 100, 150))
                    ),
                )
                half(expected, record + 26, 0x5061)
                half(expected, phase, (value(phase) & 127) | (value(FLAME + 86) << 8))
    return events, False


def sprite_case(
    machines,
    entry,
    *,
    kind=3,
    scale=4096,
    phase=45,
    previous=-1,
    slot=-1,
    count=3,
    height=91,
    depth=16,
    xy=(137, -211),
    position=(-2147483648, 2147483647, -1234567),
    change=None,
    ticks=1,
):
    kind, scale, depth = map(signed, (kind, scale, depth))
    expected = initial_state(
        phase=phase,
        previous=previous,
        slot=slot,
        count=count,
        height=height,
        position=position,
    )
    mutations = {}
    if change in ("clear", "local", "project", "draw", "global"):
        mutations[change] = [
            (POSITION, struct.pack("<3i", 1234, -5678, 9012)),
            (PHASE, struct.pack("<h", -256 if change == "project" else 48)),
            (FLAME + 86, struct.pack("<h", -1 if change != "global" else 17)),
        ]
        if change != "global":
            mutations[change].append((FLAME_SPRITE + 10, struct.pack("<H", 65535)))
    for machine in machines:
        machine.sprite_mutations = mutations
        machine.mutations = {}
        machine.projection = (depth, xy)
        for address, contents in expected.items():
            put(machine, address, bytes(contents))
    for _ in range(ticks):
        events, trap = expected_sprite(
            expected, entry, kind, scale, (depth, xy), mutations
        )
        args = (
            (POSITION, kind, scale, PHASE) if entry == FIRE else (POSITION, PHASE, kind)
        )
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(machine.entries.get(entry, entry), *args)
            except DivisionTrap:
                if not trap:
                    raise ValueError("unexpected placed-sprite division trap") from None
            else:
                if trap:
                    raise ValueError("placed-sprite zero-divisor trap was skipped")
            if machine.events != events:
                raise ValueError(
                    f"placed-sprite calls differ: {machine.events} != {events}"
                )
        verify(machines, expected)
    return expected


def check_sprites(machines):
    cases = [
        (entry, dict(phase=phase, depth=depth, kind=kind))
        for entry, kind in ((ANIMATION, 3), (ANIMATION, 5), (SPRITE, 0))
        for phase, depth in itertools.product(
            (-32768, -257, -1, 0, 7, 15, 23, 31, 45, 62, 63, 127, 255, 32767),
            (-2147483648, -1, 0, 1, 16, 65536, 0x20000000, 0x40000000, 0x7FFFFFFF),
        )
    ]
    cases += [
        (ANIMATION, dict(kind=kind, height=height, phase=63))
        for kind, height in itertools.product(
            (0, -1, 65539, -2147483648), (0, 1, 65535)
        )
    ]
    cases += [
        (entry, dict(kind=kind, change=change))
        for entry, kind in ((ANIMATION, 3), (ANIMATION, 5), (SPRITE, 0))
        for change in ("clear", "local", "project", "draw")
    ]
    cases += [
        (entry, dict(ticks=130, kind=kind, xy=None))
        for entry, kind in ((ANIMATION, 3), (ANIMATION, 5), (SPRITE, 0))
    ]
    for entry, options in cases:
        try:
            sprite_case(machines, entry, **options)
        except Exception as error:
            raise ValueError(f"placed sprite failed: {entry:#x} {options}") from error
    return len(cases)


def check_flames(machines):
    cases = [
        dict(kind=kind, scale=scale)
        for kind, scale in itertools.product(
            (0, 1, 0x8000, 0x8001, 0x10000, -2147483648, -1),
            (
                -2147483648,
                -1,
                0,
                1023,
                1024,
                1025,
                1280,
                1281,
                2047,
                2048,
                4095,
                4096,
                4097,
                8192,
                0x7FFFFFFF,
            ),
        )
    ]
    cases += [
        dict(kind=0, phase=phase, previous=previous, depth=0)
        for phase, previous in itertools.product(
            (
                -32768,
                -257,
                -256,
                -1,
                0,
                44,
                45,
                46,
                126,
                127,
                128,
                255,
                256,
                0x3F2D,
                32767,
            ),
            (-129, -128, -2, -1, 0, 1, 63, 128, 0x10000),
        )
    ]
    cases += [
        dict(kind=0, slot=slot, count=count)
        for slot, count in itertools.product((-32768, -2, -1, 0, 63), (0, 1, 63))
    ]
    cases += [
        dict(kind=0, change=change)
        for change in ("clear", "local", "project", "draw", "global")
    ]
    cases += [
        dict(kind=0, height=height, depth=depth)
        for height, depth in itertools.product(
            (0, 65535), (-1, 1, 65536, 0x20000000, 0x40000000, 0x7FFFFFFF)
        )
    ]
    cases += [dict(kind=kind, phase=-1, ticks=260, depth=0) for kind in (0, 1)]
    for options in cases:
        try:
            sprite_case(machines, FIRE, **options)
        except Exception as error:
            raise ValueError(f"placed flame failed: {options}") from error
    return len(cases)


def check_contact_cycle(machines):
    expected = sprite_case(machines, FIRE, kind=0, phase=45, count=3, depth=0)
    record = COLLISIONS + 3 * 48
    word(expected, record + 16, 3, machines)
    patch(expected, record + 40, struct.pack("<Q", 7), machines)
    for i, kind in enumerate((0, 3, 3)):
        actor, position, contact = (
            ACTORS + i * 360,
            POSITIONS + i * 32,
            COLLISIONS + i * 48,
        )
        word(expected, actor, 0x40 if i == 2 else 0, machines)
        patch(expected, actor + 4, bytes([kind]), machines)
        word(expected, actor + 44, position, machines)
        patch(
            expected, contact + 4, struct.pack("<4i", i * 100, -i, i + 5, 0), machines
        )
        half(expected, contact + 26, 0x2000, machines)
        word(expected, contact + 36, actor, machines)
    events = [("query", 0, 0)]
    word(expected, PREVIOUS, 3)
    for i in range(3):
        events.append(("query", FLAME, -1))
        if i != 1:
            events += [
                ("burn", ACTORS + i * 360, 0x3C000A),
                ("sound", POSITIONS + i * 32, 0x37),
            ]
    events += [
        ("query", FLAME, -1),
        ("collision", FLAME, 0),
        ("static", 1234),
        ("dynamic", 1234),
    ]
    half(expected, CURSOR, 64)
    patch(expected, DISTANCE, struct.pack("<3h", 200, -2, 7))
    half(expected, FLAME + 86, -1)
    half(expected, record + 26, 0x5461)
    run(machines, expected, DRAW, (1234,), events=events)
    for phase in (PHASE, PHASE + 4):
        events, trap = expected_sprite(
            expected, FIRE, 0, 4096, (0, (137, -211)), {}, phase
        )
        if trap:
            raise ValueError("offscreen flame unexpectedly divides")
        for machine in machines:
            machine.events.clear()
            machine.checked_call(
                machine.entries.get(FIRE, FIRE), POSITION, 0, 4096, phase
            )
            if machine.events != events:
                raise ValueError("flame dispatch/reuse sequence differs")
        verify(machines, expected)
    return 1


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before placed-sprite checks")
    drafts = []
    for index, (entry, stem, _) in enumerate(SOURCES):
        address = 0x801A0000 + index * 0x10000
        code = compile_fixture(
            ROOT / f"src/game.exe/{stem}.c",
            address,
            ("PreviousMapFlameCollision",) if entry == FIRE else (),
        )
        drafts.append((entry, address, code))
    machines = [
        MapSpriteMachine(original),
        MapSpriteMachine(rebuilt),
        MapSpriteMachine(original, drafts),
    ]
    sprites, flames, cycles = (
        check_sprites(machines),
        check_flames(machines),
        check_contact_cycle(machines),
    )
    print(
        f"map-object sprites: {sprites} animation/sprite, {flames} flame and {cycles} complete contact cycle cases passed (retail/rebuilt/independent C)"
    )


if __name__ == "__main__":
    main()
