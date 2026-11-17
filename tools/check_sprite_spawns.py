#!/usr/bin/env python3
"""Check combat, flame, smoke, trail and healing effect construction.

Reuses the real effect-pool fixture and saved JP sprite construction records.
Allocation, eviction, registration and memset execute without boundary stubs.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_idle import next_random
from check_actor_setup import read
from check_actor_thinking import SEED
from check_effect_pool import STRIDE, WEATHER, patch, run, word
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_particle_bursts import CONTROLS, TABLES, initialize, initialize_directed
from check_sprite_effects import (
    DISPERSING,
    DUST,
    HEALING,
    SLEEP_GAS,
    SMOKE,
    decode_sprite,
    integer,
)
from check_water_effects import (
    MAIN_SYMBOLS as WATER_SYMBOLS,
    POOL,
    POSITION,
    SPLASH_SPRITE,
    WaterMachine,
    construct,
    decode_points,
    peek,
    prepare,
)

SPARKS, BURN, FLAME = 0x8003EB88, 0x8003F580, 0x8003F714
TRAIL, HEAL, HEAL_PARTS = 0x8003DB48, 0x8003F2C4, 0x8008E928
EXPLOSION, FUSE, SOUND = 0x8003EC74, 0x80041F58, 0x8001ECB4
POWDER, FLAME_FAN, WORLD_POINT = 0x8004547C, 0x8003F138, 0x8002F05C
POWDER_COLORS, POWDER_PAD = 0x80012A18, 0x801FEFC4
SMOKE_SPAWN, DISPERSING_SPAWN, GAS_SPAWN, MOVE_VECTOR = (
    0x8003DDEC,
    0x80046630,
    0x80045694,
    0x8002F374,
)
ACTOR, MODEL, HEADER = 0x801C0008, 0x801D0008, 0x801D8008
VELOCITY = 0x801E0048
ROTATION, WORLD_RESULT = 0x801C8008, 0x801E0088
FLAMES, HIT_IMAGE, WEAPON_IMAGE, BURN_PARTS = (
    0x800C5138,
    0x800C5268,
    0x800C5610,
    0x80012A08,
)
DUST_IMAGE, SMOKE_IMAGE, SMALL_SMOKE_IMAGE, PUFF_IMAGE = (
    0x800C5598,
    0x800C53C0,
    0x800C5448,
    0x800C50EC,
)
BUBBLE_IMAGE, HEAL_IMAGE = 0x800C5498, 0x800C55E8
EXPLOSION_IMAGES, EMBER_IMAGE = 0x800C5038, 0x800C5470
IMAGES = (
    {FLAMES + i * 36: 12 + i for i in range(4)}
    | {EXPLOSION_IMAGES + i * 36: 6 + i for i in range(5)}
    | {
        HIT_IMAGE: 16,
        WEAPON_IMAGE: 18,
        DUST_IMAGE: 19,
        SMOKE_IMAGE: 22,
        SMALL_SMOKE_IMAGE: 23,
        PUFF_IMAGE: 25,
        SPLASH_SPRITE: 29,
        BUBBLE_IMAGE: 34,
        HEAL_IMAGE: 21,
        EMBER_IMAGE: 24,
    }
)


MAIN_SYMBOLS = {
    **WATER_SYMBOLS,
    "SpawnMovementTrail": TRAIL,
    "SpawnHitSparks": SPARKS,
    "SpawnExplosion": EXPLOSION,
    "ExplosionSprites": EXPLOSION_IMAGES,
    "EmberSprite": EMBER_IMAGE,
    "HitSparkSprite": HIT_IMAGE,
    "WeaponSparkSprite": WEAPON_IMAGE,
    "SpawnSmoke": SMOKE_SPAWN,
    "SpawnFlame": FLAME,
    "SpawnDispersingSmoke": DISPERSING_SPAWN,
    "DrawDustSpriteEffect": DUST,
    "DrawSmokeSpriteEffect": SMOKE,
    "DrawDispersingSpriteEffect": DISPERSING,
    "FlameSprites": FLAMES,
    "DustSprite": DUST_IMAGE,
    "SmokeSprite": SMOKE_IMAGE,
    "SmallSmokeSprite": SMALL_SMOKE_IMAGE,
    "SmokePuffSprite": PUFF_IMAGE,
    "BubbleSprite": BUBBLE_IMAGE,
    "rsin": SIN,
    "rcos": COS,
}


class SpriteSpawnMachine(WaterMachine):
    def __init__(self, image):
        super().__init__(image)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.move_vector, begin=MOVE_VECTOR, end=MOVE_VECTOR
        )
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.sound, begin=SOUND, end=SOUND)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.world_point, begin=WORLD_POINT, end=WORLD_POINT
        )
        self.world_result = WORLD_RESULT

    def move_vector(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A1 + i) for i in range(3)]
        self.events.append(("vector", *map(short, args)))

    def sound(self, cpu, address, size, data):
        position = cpu.reg_read(mips.UC_MIPS_REG_A0)
        self.events.append(
            (
                "sound",
                position,
                read(self, position, "<3i"),
                short(cpu.reg_read(mips.UC_MIPS_REG_A1)),
            )
        )
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def world_point(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        self.events.append(("world_point", *args, self.world_result))
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.world_result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machines, count, position, bones=16, seed=1):
    expected, active = prepare(machines, count, position, seed)
    del expected[SPLASH_SPRITE - 8]
    for address, size in (
        (ACTOR, 0x168),
        (MODEL, 92 + 16 * 88),
        (HEADER, 16),
        (min(IMAGES), max(IMAGES) + 36 - min(IMAGES)),
        (VELOCITY, 16),
        (ROTATION, 8),
        (WORLD_RESULT, 16),
    ):
        data = bytes((i * 37 + 19) & 255 for i in range(size))
        expected[address - 8] = bytearray(b"\x63" * 8 + data + b"\x36" * 8)
    expected[BURN_PARTS - 8] = bytearray(get(machines[0], BURN_PARTS - 8, 52))
    expected[HEAL_PARTS - 4] = bytearray(get(machines[0], HEAL_PARTS - 4, 14))
    expected[TABLES - 8] = bytearray(get(machines[0], TABLES - 8, 256))
    word(expected, ACTOR + 0x60, MODEL)
    word(expected, ACTOR + 0x30, ROTATION)
    word(expected, MODEL, HEADER)
    patch(expected, HEADER + 6, struct.pack("<h", bones))
    for machine in machines:
        machine.world_result = WORLD_RESULT
        for address, data in expected.items():
            put(machine, address, bytes(data))
    return expected, active


def half(expected, address, value, machines=()):
    patch(expected, address, struct.pack("<h", short(value)), machines)


def sparks(expected, active, source, impact, events, symbols=MAIN_SYMBOLS):
    record = construct(expected, active, 6, 7, events, symbols)
    payload = record + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    patch(expected, payload + 0xC, bytes(6))
    half(expected, payload + 0xCE, 0)
    if impact in (0, 1):
        start, end = (2048, 512) if impact == 0 else (1536, 256)
        patch(expected, payload + 0x20, struct.pack("<4h", start, start, end, end))
        word(
            expected,
            payload + 0x2C,
            symbols["HitSparkSprite"] if impact == 0 else symbols["WeaponSparkSprite"],
        )
    word(expected, payload + 0x28, 1)
    half(expected, payload + 0x12, 1)
    half(expected, payload + 0xCC, 4)
    patch(expected, payload + 0x14, bytes((128, 128, 128)))
    patch(expected, payload + 0x18, bytes(6))
    half(expected, payload + 0xD0, 0)


def set_flame(expected, payload, size, lifetime, symbols=MAIN_SYMBOLS):
    patch(expected, payload + 0xC, bytes(6))
    half(expected, payload + 0xCE, 0)
    patch(expected, payload + 0x20, struct.pack("<4h", *([short(size)] * 4)))
    patch(
        expected,
        payload + 0x2C,
        struct.pack("<4I", *(symbols["FlameSprites"] + i * 36 for i in range(4))),
    )
    word(expected, payload + 0x28, 4)
    half(expected, payload + 0x12, 1)
    half(expected, payload + 0xCC, lifetime)
    patch(expected, payload + 0x14, bytes((128, 128, 128)))
    half(expected, payload + 0xD0, 0)


def flame(expected, active, source, size, lifetime, events, symbols=MAIN_SYMBOLS):
    payload = construct(expected, active, 6, 7, events, symbols) + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    set_flame(expected, payload, size, lifetime, symbols)
    half(expected, payload + 0xBC, 0)


def burn(expected, active, parameters, events):
    parts = peek(expected, BURN_PARTS, 14)
    interval, duration = parameters & 65535, short(parameters >> 16)
    for i, part in enumerate(parts):
        model = integer(expected, ACTOR + 0x60, "<I")
        header = integer(expected, model, "<I")
        if part >= integer(expected, header + 6, "<h"):
            continue
        payload = construct(expected, active, 6, 7, events) + 12
        model = integer(expected, ACTOR + 0x60, "<I")
        word(expected, payload + 0xD8, model + 92 + part * 88)
        set_flame(expected, payload, 1024, duration)
        half(expected, payload + 0xBC, (i >> 1) * interval)
        word(expected, payload + 0xD4, -16)


def random15(expected, events, symbols=MAIN_SYMBOLS):
    seed = integer(expected, symbols["RandomSeed"], "<I")
    events.append(("random", seed))
    seed, value = next_random(seed)
    word(expected, symbols["RandomSeed"], seed)
    return value


def powder_stack(expected, machines, value):
    expected[POWDER_PAD] = bytearray(struct.pack("<I", value))
    for machine in machines:
        put(machine, POWDER_PAD, bytes(expected[POWDER_PAD]))


def powder(expected, active, source, yaw, events, math_machine):
    colors = peek(expected, POWDER_COLORS, 20)
    payload = construct(expected, active, 6, 7, events) + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    patch(expected, payload + 0x20, struct.pack("<4h", 256, 256, 1536, 512))
    word(expected, payload + 0x2C, SMOKE_IMAGE)
    word(expected, payload + 0x28, 1)
    half(expected, payload + 0x12, 1)
    half(expected, payload + 0xCC, 32)
    patch(expected, payload + 0x14, bytes((32, 16, 0)))
    patch(expected, payload + 0x18, struct.pack("<3h", -1, -1, 0))
    half(expected, payload + 0xBC, -2)
    events.append(("vector", 1, 0, short(yaw)))
    x = short(signed(-math_machine.call(SIN, short(yaw))) >> 6)
    z = short(signed(-math_machine.call(COS, short(yaw))) >> 6)
    patch(expected, payload + 0x7C, struct.pack("<3h", x, 0, z))
    for i in range(5):
        angle = short(signed(yaw + i * 96) - 192)
        events.append(("vector", 1, 0, angle))
        x = short(signed(-math_machine.call(SIN, angle)) >> 5)
        z = short(signed(-math_machine.call(COS, angle)) >> 5)
        # The source position is sampled before this allocation. Its fourth
        # word is untouched local VECTOR padding, not the input VECTOR's pad.
        position = peek(expected, source, 12) + peek(expected, POWDER_PAD, 4)
        payload = construct(expected, active, 4, 1, events) + 12
        word(expected, payload + 0xE4, 0)
        local_source, direction = 0x801B0040, 0x801B0060
        local = expected | {
            local_source: bytearray(position),
            direction: bytearray(struct.pack("<4h", x, 0, z, 0)),
        }
        initialize_directed(local, payload, local_source, direction, 8)
        half(expected, payload + 0xDC, -i * 2)
        half(expected, payload + 0xDE, 12)
        patch(expected, payload + 0xD0, colors[i * 4 : i * 4 + 4])
        half(expected, payload + 0xE2, 5)
        half(expected, payload + 0xE0, 1)


def flame_fan(expected, active, source, events, math_machine):
    payload = construct(expected, active, 6, 7, events) + 12
    word(expected, payload + 0xD8, 0)
    model = integer(expected, ACTOR + 0x60, "<I")
    events.append(("world_point", model + 92 + 11 * 88, 0, source))
    patch(expected, payload, peek(expected, source, 12))
    set_flame(expected, payload, 1024, 8)
    patch(expected, payload + 0x24, struct.pack("<2h", 2048, 2048))
    half(expected, payload + 0x12, 8)
    for i in range(8):
        half(expected, payload + 0xBC + i * 2, -i)
        rotation = integer(expected, ACTOR + 0x30, "<I")
        yaw = integer(expected, rotation + 2, "<h")
        angle = short(yaw + i * 40960 // 360 - 284)
        events.append(("move", payload + 0x7C + i * 8, 1500, 0, angle))
        x = short((short(-math_machine.call(SIN, angle)) * 1500) >> 12)
        z = short((short(-math_machine.call(COS, angle)) * 1500) >> 12)
        patch(expected, payload + 0x7C + i * 8, struct.pack("<3h", x, 0, z))


def explosion(
    expected, active, source, kind, events, math_machine, symbols=MAIN_SYMBOLS
):
    mask, center = (2047, 1024) if kind == 0 else (1023, 512)
    for group in range(4 if kind == 0 else 1):
        payload = construct(expected, active, 6, 7, events, symbols=symbols) + 12
        word(expected, payload + 0xD8, 0)
        patch(expected, payload, peek(expected, source, 12))
        patch(expected, payload + 0x20, struct.pack("<4h", 3072, 3072, 1024, 1024))
        patch(
            expected,
            payload + 0x2C,
            struct.pack(
                "<5I", *(symbols["ExplosionSprites"] + i * 36 for i in range(5))
            ),
        )
        patch(expected, payload + 0x4C, struct.pack("<5h", 2, 2, 2, 3, 4))
        word(expected, payload + 0x28, 5)
        half(expected, payload + 0x12, 6)
        half(expected, payload + 0xCC, 12)
        patch(expected, payload + 0x14, bytes((128, 128, 128)))
        for i in range(6):
            half(expected, payload + 0xBC + i * 2, -((i >> 1) + group * 4))
            y = -(random15(expected, events, symbols=symbols) & mask)
            x = (random15(expected, events, symbols=symbols) & mask) - center
            z = (random15(expected, events, symbols=symbols) & mask) - center
            patch(expected, payload + 0x7C + i * 8, struct.pack("<3h", x, y, z))
    payload = construct(expected, active, 6, 7, events, symbols=symbols) + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    half(expected, payload + 0xE, -60)
    patch(expected, payload + 0x20, struct.pack("<4h", 1024, 1024, 3072, 3072))
    word(expected, payload + 0x2C, symbols["SmokePuffSprite"])
    word(expected, payload + 0x28, 1)
    count = 8 if kind == 0 else 4
    half(expected, payload + 0x12, count)
    half(expected, payload + 0xCC, 32)
    patch(expected, payload + 0x14, bytes((128, 128, 128)))
    patch(expected, payload + 0x18, struct.pack("<3h", -4, -4, -4))
    for i in range(count):
        half(expected, payload + 0xBC + i * 2, -4 - i * 2)
        y = -(random15(expected, events, symbols=symbols) & 1023)
        x = (random15(expected, events, symbols=symbols) & mask) - center
        z = (random15(expected, events, symbols=symbols) & mask) - center
        patch(expected, payload + 0x7C + i * 8, struct.pack("<3h", x, y, z))
    if kind == 0:
        payload = construct(expected, active, 6, 7, events, symbols=symbols) + 12
        word(expected, payload + 0xD8, 0)
        patch(expected, payload, peek(expected, source, 12))
        half(expected, payload + 0xE, -20)
        patch(expected, payload + 0x20, struct.pack("<4h", 6144, 6144, 128, 128))
        word(expected, payload + 0x2C, symbols["EmberSprite"])
        word(expected, payload + 0x28, 1)
        half(expected, payload + 0x12, 8)
        half(expected, payload + 0xCC, 16)
        patch(expected, payload + 0x14, bytes((128, 128, 128)))
        patch(expected, payload + 0x18, struct.pack("<3h", -8, -8, -8))
        word(expected, payload + 4, integer(expected, payload + 4, "<i") - 60)
        for i in range(8):
            half(expected, payload + 0xBC + i * 2, -4)
            angle = i * 512
            events.append(("move", payload + 0x7C + i * 8, 511, 0, angle))
            x = short((short(-math_machine.call(symbols["rsin"], angle)) * 511) >> 12)
            z = short((short(-math_machine.call(symbols["rcos"], angle)) * 511) >> 12)
            patch(expected, payload + 0x7C + i * 8, struct.pack("<3h", x, 0, z))
        word(expected, payload + 0xDC, symbols["DrawEmberSpriteEffect"])
    if kind != 2:
        events.append(
            ("sound", source, struct.unpack("<3i", peek(expected, source, 12)), 51)
        )


def fuse(expected, active, source, events):
    heights = [-40 - random15(expected, events) % 20 for _ in range(4)]
    payload = construct(expected, active, 4, 1, events) + 12
    word(expected, payload + 0xE4, 0)
    controls = b"".join(
        struct.pack("<4h", 10 if i % 2 == 0 else -10, height, 10 if i < 2 else -10, 0)
        for i, height in enumerate(heights)
    )
    initialize(
        expected | {CONTROLS: bytearray(controls)}, payload, source, CONTROLS, 2, 0
    )
    half(expected, payload + 0xDE, 24)
    patch(expected, payload + 0xD0, bytes((128, 128, 96)))
    half(expected, payload + 0xE2, 1)


def trail(expected, active, source, velocity, kind, events, symbols=MAIN_SYMBOLS):
    if kind == 0 and integer(expected, symbols["WeatherEnabled"], "<h"):
        return
    payload = construct(expected, active, 6, 7, events, symbols) + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    bubbles = kind not in (0, 1)
    if bubbles:
        half(expected, payload + 0xE, -64)
    else:
        half(expected, payload + 0xC, -integer(expected, velocity, "<h") >> 1)
        half(expected, payload + 0xE, 0)
        half(expected, payload + 0x10, -integer(expected, velocity + 4, "<h") >> 1)
    image = (
        symbols["BubbleSprite"]
        if bubbles
        else symbols["DustSprite"]
        if kind == 0
        else symbols["WaterSplashSprite"]
    )
    word(expected, payload + 0x2C, image)
    size = (64, 64, 256, 256) if bubbles else (256, 256, 1024, 1024)
    patch(expected, payload + 0x20, struct.pack("<4h", *size))
    count = 4 if bubbles else 8
    for i in range(count):
        mask, center = (255, 128) if bubbles else (511, 256)
        x = (random15(expected, events, symbols) & mask) - center
        z = (random15(expected, events, symbols) & mask) - center
        y = -(3 - i) * 128 if bubbles else 0
        patch(expected, payload + 0x7C + i * 8, struct.pack("<3h", x, y, z))
        half(expected, payload + 0xBC + i * 2, -i * (2 if bubbles else 1))
    half(expected, payload + 0x12, count)
    word(expected, payload + 0x28, 1)
    half(expected, payload + 0xCC, 16)
    patch(expected, payload + 0x14, bytes((128, 128, 128)))
    patch(expected, payload + 0x18, struct.pack("<3h", -8, -8, -8))


def heal(expected, active, mode, events):
    parts = peek(expected, HEAL_PARTS, 6)
    for part in parts:
        model = integer(expected, ACTOR + 0x60, "<I")
        header = integer(expected, model, "<I")
        if part >= integer(expected, header + 6, "<h"):
            continue
        payload = construct(expected, active, 6, 7, events) + 12
        model = integer(expected, ACTOR + 0x60, "<I")
        word(expected, payload + 0xD8, model + 92 + part * 88)
        patch(expected, payload + 0x20, struct.pack("<4h", 2048, 512, 2048, 4096))
        word(expected, payload + 0x2C, HEAL_IMAGE)
        word(expected, payload + 0x28, 1)
        half(expected, payload + 0x12, 2)
        half(expected, payload + 0xCC, 32)
        half(expected, payload + 0xBE, -16)
        word(expected, payload + 0xDC, HEALING)
        step = (2, 0, 16) if mode == 0 else (2, 16, 0) if mode == 1 else (16, 2, 0)
        patch(expected, payload + 0x18, struct.pack("<3h", *step))
    payload = construct(expected, active, 5, 2, events) + 12
    model = integer(expected, ACTOR + 0x60, "<I")
    word(expected, payload + 0xE4, model + 92)
    for i in range(12):
        x = (random15(expected, events) & 127) + 256
        if random15(expected, events) & 1:
            x = -x
        y = random15(expected, events) & 511
        z = (random15(expected, events) & 127) + 256
        if random15(expected, events) & 1:
            z = -z
        patch(expected, payload + 0x10 + i * 8, struct.pack("<3h", x, y, z))
        patch(expected, payload + 0x70 + i * 8, struct.pack("<3h", 0, -20, 0))
    patch(expected, payload + 0xE8, struct.pack("<2h", 2, 2))
    half(expected, payload + 0xDE, 32)
    color = (
        (96, 96, 128) if mode == 0 else (96, 128, 96) if mode == 1 else (128, 96, 96)
    )
    patch(expected, payload + 0xD0, bytes(color))
    half(expected, payload + 0xE2, 1)


def smoke(expected, active, source, kind, events, math_machine, symbols=MAIN_SYMBOLS):
    if kind not in range(5) or (
        kind == 0 and integer(expected, symbols["WeatherEnabled"], "<h")
    ):
        return
    payload = construct(expected, active, 6, 7, events, symbols) + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    patch(
        expected,
        payload + 0xC,
        struct.pack("<3h", 0, (0, -40, -100, -60, -60)[kind], 0),
    )
    if kind:
        end = (0, 6144, 2048, 1024, 1536)[kind]
        patch(expected, payload + 0x20, struct.pack("<4h", 512, 512, end, end))
    word(
        expected,
        payload + 0x2C,
        (
            symbols["DustSprite"],
            symbols["SmokeSprite"],
            symbols["SmallSmokeSprite"],
            symbols["SmokePuffSprite"],
            symbols["SmokePuffSprite"],
        )[kind],
    )
    word(expected, payload + 0x28, 1)
    half(expected, payload + 0x12, 8 if kind < 3 else 1)
    half(expected, payload + 0xCC, (16, 128, 12, 8, 32)[kind])
    patch(expected, payload + 0x14, bytes([64 if kind in (1, 2) else 128] * 3))
    patch(
        expected,
        payload + 0x18,
        struct.pack("<3h", *([(-8, -1, -4, -16, -4)[kind]] * 3)),
    )
    half(expected, payload + 0xD0, 2 if kind == 1 else 0)
    if kind < 3:
        for i in range(8):
            half(expected, payload + 0xBC + i * 2, -i * (0, 8, 4)[kind])
            if kind == 1:
                angle = short(random15(expected, events, symbols))
                events.append(("move", payload + 0x7C + i * 8, 127, 0, angle))
                x = short(
                    (short(-math_machine.call(symbols["rsin"], angle)) * 127) >> 12
                )
                z = short(
                    (short(-math_machine.call(symbols["rcos"], angle)) * 127) >> 12
                )
            else:
                mask, center = (511, 256) if kind == 0 else (63, 32)
                x = (random15(expected, events, symbols) & mask) - center
                z = (random15(expected, events, symbols) & mask) - center
                if kind == 0:
                    half(
                        expected,
                        payload + 0x4C + i * 2,
                        (random15(expected, events, symbols) & 255) + 128,
                    )
            patch(expected, payload + 0x7C + i * 8, struct.pack("<3h", x, 0, z))
        word(
            expected,
            payload + 0xDC,
            symbols["DrawDustSpriteEffect"]
            if kind == 0
            else symbols["DrawSmokeSpriteEffect"],
        )


def dispersing(expected, active, source, velocity, kind, events, symbols=MAIN_SYMBOLS):
    payload = construct(expected, active, 6, 7, events, symbols) + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    for axis in range(3):
        half(
            expected,
            payload + 0xC + axis * 2,
            integer(expected, velocity + axis * 4, "<i"),
        )
    patch(expected, payload + 0x20, struct.pack("<4h", 512, 512, 4608, 4608))
    word(
        expected,
        payload + 0x2C,
        symbols["SmokePuffSprite"] if kind == 3 else symbols["SmokeSprite"],
    )
    half(expected, payload + 0x12, 1 if kind == 3 else 8)
    word(expected, payload + 0x28, 1)
    half(expected, payload + 0xCC, 64)
    color = (64, 48, 48) if kind == 0 else (48, 64, 48) if kind == 1 else (64, 64, 64)
    patch(expected, payload + 0x14, bytes(color))
    patch(expected, payload + 0x18, struct.pack("<3h", -1, -1, -1))
    for i in range(8):
        half(expected, payload + 0xBC + i * 2, -i * 4)
        for axis in range(3):
            half(
                expected,
                payload + 0x7C + i * 8 + axis * 2,
                (random15(expected, events, symbols) & 255) - 127,
            )
    word(expected, payload + 0xDC, symbols["DrawDispersingSpriteEffect"])


def sleep_gas(expected, active, source, phase, events, math_machine):
    payload = construct(expected, active, 6, 7, events) + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    patch(expected, payload + 0x20, struct.pack("<4h", 512, 512, 4608, 4608))
    word(expected, payload + 0x2C, SMOKE_IMAGE)
    word(expected, payload + 0x28, 1)
    half(expected, payload + 0x12, 8)
    half(expected, payload + 0xCC, 64)
    patch(expected, payload + 0x14, bytes((64, 64, 64)))
    patch(expected, payload + 0x18, struct.pack("<3h", -1, -1, -1))
    word(expected, payload + 4, integer(expected, payload + 4, "<i") - 128)
    for i in range(8):
        angle = short(signed(phase + i) * 576)
        half(expected, payload + 0xBC + i * 2, -i * 2)
        events.append(("vector", 1, 0, angle))
        x = short(signed(-math_machine.call(SIN, angle)) >> 4)
        z = short(signed(-math_machine.call(COS, angle)) >> 4)
        patch(expected, payload + 0x7C + i * 8, struct.pack("<3h", x, 0, z))
    word(expected, payload + 0xDC, SLEEP_GAS)


def check_owned(machines):
    positions = (
        (0, 0, 0, 17),
        (-1, -32768, -5, -19),
        (2147483647, -2147483648, -17, 0x12345678),
    )
    impacts = (-2147483648, -1, 0, 1, 2, 65536, 2147483647)
    spark_cases = flame_cases = burn_cases = alias_cases = 0
    for initial, position, impact in itertools.product((0, 61, 62), positions, impacts):
        expected, active = setup(machines, initial, position)
        events = []
        sparks(expected, active, POSITION, impact, events)
        run(machines, expected, SPARKS, (POSITION, impact), events=events)
        spark_cases += 1
    sizes = (-2147483648, -32769, -32768, -1, 0, 1, 1024, 65536, 2147483647)
    lifetimes = (-2147483648, -32769, -1, 0, 1, 32767, 2147483647)
    for initial, size, lifetime in itertools.product((0, 61, 62), sizes, lifetimes):
        expected, active = setup(machines, initial, positions[flame_cases % 3])
        events = []
        flame(expected, active, POSITION, size, lifetime, events)
        run(machines, expected, FLAME, (POSITION, size, lifetime), events=events)
        flame_cases += 1
    parameters = (0, 1, 0xFFFF, 0x00010001, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF)
    for initial, bones, packed in itertools.product(
        (0, 48, 60, 61, 62), (-32768, -1, 0, 1, 4, 8, 14, 15, 32767), parameters
    ):
        expected, active = setup(machines, initial, positions[0], bones)
        events = []
        burn(expected, active, packed, events)
        run(machines, expected, BURN, (ACTOR, packed), events=events)
        burn_cases += 1

    for entry, value in itertools.product((SPARKS, FLAME), (-1, 0, 1, 65536)):
        for initial, source in (
            (0, POOL),
            (0, POOL + 12),
            (61, POOL + 60 * STRIDE),
            (62, POOL + 4 * STRIDE + 12),
        ):
            expected, active = setup(machines, initial, positions[2])
            events = []
            if entry == SPARKS:
                sparks(expected, active, source, value, events)
                args = (source, value)
            else:
                flame(expected, active, source, value, -32769, events)
                args = (source, value, -32769)
            run(machines, expected, entry, args, events=events)
            alias_cases += 1
    for initial in (0, 61):
        expected, active = setup(machines, initial, positions[0])
        header = POOL + initial * STRIDE + 6
        word(expected, MODEL, header, machines)
        half(expected, header + 6, 16, machines)
        events = []
        burn(expected, active, 0x1234FFFF, events)
        run(machines, expected, BURN, (ACTOR, 0x1234FFFF), events=events)
        if len(active) != initial + 1:
            raise ValueError("burn did not reread the model count after allocation")
        alias_cases += 1
    for victim, packed in itertools.product((0, 61), parameters):
        expected, active = setup(machines, 62, positions[0])
        for i, record in enumerate(active):
            word(expected, record, 4 if i == victim else i % 4, machines)
        events = []
        burn(expected, active, packed, events)
        run(machines, expected, BURN, (ACTOR, packed), events=events)
        burn_cases += 1
    return spark_cases, flame_cases, burn_cases, alias_cases


def decode(machine, record):
    handler = read(machine, record + 4, "<i")[0]
    if handler not in (1, 2, 7):
        raise ValueError("unexpected saved constructor handler")
    offset = 0xD8 if handler == 7 else 0xE4
    parent = read(machine, record + 12 + offset, "<I")[0]
    parent = None if parent == 0 else (parent - MODEL - 92) // 88 + 1
    if handler == 7:
        return {"Sprites": decode_sprite(machine, record, parent, IMAGES)}
    result = decode_points(machine, record)
    result["Points"]["parent"] = parent
    if handler == 2:
        result["Points"]["size"] = list(read(machine, record + 12 + 0xE8, "<2h"))
    return result


def check_trail_healing(machines):
    trails = heals = aliases = 0
    positions = (
        (0, 0, 0, 17),
        (-1, -32768, -5, -19),
        (2147483647, -2147483648, -17, 0x12345678),
    )
    velocities = ((1, -2, 3, 17), (-32768, 32767, -1, -19), (32767, -32768, -32768, 31))
    kinds = (-2147483648, -1, 0, 1, 2, 65536, 2147483647)
    for initial, seed, kind, weather, velocity in itertools.product(
        (0, 61, 62), (0, 1, 0xFFFFFFFF), kinds, (-1, 0, 1), velocities
    ):
        expected, active = setup(machines, initial, positions[trails % 3], seed=seed)
        half(expected, WEATHER, weather, machines)
        patch(expected, VELOCITY, struct.pack("<4h", *velocity), machines)
        events = []
        trail(expected, active, POSITION, VELOCITY, kind, events)
        run(machines, expected, TRAIL, (POSITION, VELOCITY, kind), events=events)
        draws = 0 if kind == 0 and weather else 16 if kind in (0, 1) else 8
        if any(len(machine.random) != draws for machine in machines):
            raise ValueError("movement trail RNG count differs")
        trails += 1
    for kind, weather, source in (
        (0, 1, 0),
        (-1, 0, POSITION),
        (2, 0, POSITION),
        (65536, 1, POSITION),
    ):
        expected, active = setup(machines, 0, positions[0])
        half(expected, WEATHER, weather, machines)
        events = []
        trail(expected, active, source, 0, kind, events)
        run(machines, expected, TRAIL, (source, 0, kind), events=events)
        trails += 1
    modes = (-2147483648, -1, 0, 1, 2, 65536, 65537, 2147483647)
    for initial, seed, bones, mode in itertools.product(
        (0, 56, 61, 62),
        (0, 0xFFFFFFFF),
        (-32768, -1, 0, 3, 4, 8, 10, 13, 14, 32767),
        modes,
    ):
        expected, active = setup(machines, initial, positions[0], bones, seed)
        events = []
        heal(expected, active, mode, events)
        run(machines, expected, HEAL, (ACTOR, mode), events=events)
        if any(len(machine.random) != 60 for machine in machines):
            raise ValueError("healing did not emit all twelve rectangle particles")
        heals += 1
    for kind in (0, 1, 2):
        for initial, source in (
            (0, POOL),
            (0, POOL + 12),
            (61, POOL + 60 * STRIDE),
            (62, POOL + 4 * STRIDE + 12),
        ):
            expected, active = setup(machines, initial, positions[2])
            events = []
            trail(expected, active, source, source + 8, kind, events)
            run(machines, expected, TRAIL, (source, source + 8, kind), events=events)
            aliases += 1
    for initial in (0, 60):
        expected, active = setup(machines, initial, positions[0])
        header = POOL + initial * STRIDE + 6
        word(expected, MODEL, header, machines)
        half(expected, header + 6, 16, machines)
        events = []
        heal(expected, active, 0, events)
        run(machines, expected, HEAL, (ACTOR, 0), events=events)
        if len(active) != initial + 2:
            raise ValueError("healing did not reread the model count after allocation")
        aliases += 1
    for victim, mode in itertools.product((0, 61), modes):
        expected, active = setup(machines, 62, positions[0])
        for i, record in enumerate(active):
            word(expected, record, 4 if i == victim else i % 4, machines)
        events = []
        heal(expected, active, mode, events)
        run(machines, expected, HEAL, (ACTOR, mode), events=events)
        heals += 1
    return trails, heals, aliases


def check_smoke_spawns(machines):
    smokes = dispersions = gases = aliases = 0
    positions = (
        (0, 0, 0, 17),
        (-1, -32768, -5, -19),
        (2147483647, -2147483648, -17, 0x12345678),
    )
    for initial, seed, kind, weather in itertools.product(
        (0, 61, 62), (0, 1, 0xFFFFFFFF), (-1, 0, 1, 2, 3, 4, 5, 65536), (-1, 0, 1)
    ):
        expected, active = setup(machines, initial, positions[smokes % 3], seed=seed)
        half(expected, WEATHER, weather, machines)
        events = []
        smoke(expected, active, POSITION, kind, events, machines[0])
        run(machines, expected, SMOKE_SPAWN, (POSITION, kind), events=events)
        randoms = (
            (24, 8, 16, 0, 0)[kind]
            if kind in range(5) and not (kind == 0 and weather)
            else 0
        )
        if any(len(machine.random) != randoms for machine in machines):
            raise ValueError("smoke constructor RNG count differs")
        smokes += 1
    for kind, weather in ((-1, 0), (5, 0), (0, 1)):
        expected, active = setup(machines, 0, positions[0])
        half(expected, WEATHER, weather, machines)
        events = []
        smoke(expected, active, 0, kind, events, machines[0])
        run(machines, expected, SMOKE_SPAWN, (0, kind), events=events)
        smokes += 1
    velocities = (
        (1, -2, 3, 17),
        (2147483647, -2147483648, -32769, -1),
        (65536, -65537, 32768, 29),
    )
    for initial, seed, kind, velocity in itertools.product(
        (0, 61, 62), (0, 1, 0xFFFFFFFF), (-1, 0, 1, 2, 3, 4, 2147483647), velocities
    ):
        expected, active = setup(
            machines, initial, positions[dispersions % 3], seed=seed
        )
        patch(expected, VELOCITY, struct.pack("<4i", *velocity), machines)
        events = []
        dispersing(expected, active, POSITION, VELOCITY, kind, events)
        run(
            machines,
            expected,
            DISPERSING_SPAWN,
            (POSITION, VELOCITY, kind),
            events=events,
        )
        if any(len(machine.random) != 24 for machine in machines):
            raise ValueError("dispersing constructor skipped hidden particle RNG draws")
        dispersions += 1
    phases = (
        -2147483648,
        -32769,
        -32768,
        -1024,
        -1,
        0,
        1,
        1023,
        1024,
        32767,
        2147483647,
    )
    for initial, position, phase in itertools.product((0, 61, 62), positions, phases):
        expected, active = setup(machines, initial, position)
        events = []
        sleep_gas(expected, active, POSITION, phase, events, machines[0])
        run(machines, expected, GAS_SPAWN, (POSITION, phase), events=events)
        gases += 1
    for entry, value in itertools.product(
        (SMOKE_SPAWN, DISPERSING_SPAWN, GAS_SPAWN), (0, 1, 2, 3, 4)
    ):
        for initial, source in (
            (0, POOL),
            (0, POOL + 12),
            (61, POOL + 60 * STRIDE),
            (62, POOL + 4 * STRIDE + 12),
        ):
            expected, active = setup(machines, initial, positions[2], seed=0xFFFFFFFF)
            events = []
            if entry == SMOKE_SPAWN:
                smoke(expected, active, source, value, events, machines[0])
                args = (source, value)
            elif entry == GAS_SPAWN:
                sleep_gas(expected, active, source, value, events, machines[0])
                args = (source, value)
            else:
                dispersing(expected, active, source, source + 8, value, events)
                args = (source, source + 8, value)
            run(machines, expected, entry, args, events=events)
            aliases += 1
    return smokes, dispersions, gases, aliases


def check_explosion_fuse(machines):
    explosions = fuses = aliases = 0
    positions = (
        (0, 0, 0, 17),
        (-1, -32768, -5, -19),
        (2147483647, -2147483648, -17, 0x12345678),
    )
    kinds = (-2147483648, -1, 0, 1, 2, 3, 65536, 65538, 2147483647)
    for initial, seed, kind, position in itertools.product(
        (0, 56, 61, 62), (0, 1, 0xFFFFFFFF), kinds, positions
    ):
        expected, active = setup(machines, initial, position, seed=seed)
        events = []
        explosion(expected, active, POSITION, kind, events, machines[0])
        run(machines, expected, EXPLOSION, (POSITION, kind), events=events)
        if any(
            len(machine.random) != (96 if kind == 0 else 30) for machine in machines
        ):
            raise ValueError("explosion RNG count differs")
        explosions += 1
    for initial, seed, position in itertools.product(
        (0, 61, 62), (0, 1, 19, 0xFFFFFFFF), positions
    ):
        expected, active = setup(machines, initial, position, seed=seed)
        events = []
        fuse(expected, active, POSITION, events)
        run(machines, expected, FUSE, (POSITION,), events=events)
        if any(len(machine.random) != 4 for machine in machines):
            raise ValueError("fuse spark RNG count differs")
        fuses += 1
    for entry, kind in ((EXPLOSION, 0), (EXPLOSION, 1), (EXPLOSION, 2), (FUSE, 0)):
        for initial, source in (
            (0, POOL),
            (0, POOL + 12),
            (61, POOL + 60 * STRIDE),
            (62, POOL + 4 * STRIDE + 12),
            (0, SEED - 4),
            (62, SEED - 4),
        ):
            expected, active = setup(machines, initial, positions[2])
            events = []
            if entry == EXPLOSION:
                explosion(expected, active, source, kind, events, machines[0])
                args = (source, kind)
            else:
                fuse(expected, active, source, events)
                args = (source,)
            run(machines, expected, entry, args, events=events)
            aliases += 1
    for victim, kind in itertools.product((0, 61), (0, 1, 2)):
        expected, active = setup(machines, 62, positions[0])
        for i, record in enumerate(active):
            word(expected, record, 4 if i == victim else i % 4, machines)
        events = []
        explosion(expected, active, POSITION, kind, events, machines[0])
        run(machines, expected, EXPLOSION, (POSITION, kind), events=events)
        explosions += 1
    return explosions, fuses, aliases


def check_powder_fan(machines):
    powders = fans = aliases = 0
    positions = (
        (0, 0, 0, 17),
        (-1, -32768, -5, -19),
        (2147483647, -2147483648, -17, 0x12345678),
    )
    angles = (-2147483648, -65537, -32768, -4096, -1, 0, 1, 32767, 65536, 2147483647)
    for initial, yaw, position, padding in itertools.product(
        (0, 56, 61, 62), angles, positions, (0, 0x89ABCDEF)
    ):
        expected, active = setup(machines, initial, position)
        powder_stack(expected, machines, padding)
        events = []
        powder(expected, active, POSITION, yaw, events, machines[0])
        run(machines, expected, POWDER, (POSITION, yaw), events=events)
        if any(machine.random for machine in machines):
            raise ValueError("powder consumed RNG")
        powders += 1
    for initial, yaw, position, bones in itertools.product(
        (0, 61, 62), angles[2:8], positions, (-1, 0, 16)
    ):
        expected, active = setup(machines, initial, position, bones)
        half(expected, ROTATION + 2, yaw, machines)
        patch(expected, WORLD_RESULT, struct.pack("<4i", *position), machines)
        events = []
        flame_fan(expected, active, WORLD_RESULT, events, machines[0])
        run(machines, expected, FLAME_FAN, (ACTOR,), events=events)
        fans += 1
    for initial, source in (
        (0, POOL),
        (0, POOL + 12),
        (61, POOL + 61 * STRIDE + 12),
        (62, POOL + 4 * STRIDE + 12),
    ):
        expected, active = setup(machines, initial, positions[2])
        powder_stack(expected, machines, 0x5A5A5A5A)
        events = []
        powder(expected, active, source, 2147483647, events, machines[0])
        run(machines, expected, POWDER, (source, 2147483647), events=events)
        aliases += 1
    for initial, offset in itertools.product((0, 61, 62), (0x7C, 0xC2)):
        expected, active = setup(machines, initial, positions[2])
        record = POOL + (initial if initial < 62 else 4) * STRIDE
        source = record + 12
        word(expected, ACTOR + 0x30, source + offset - 2, machines)
        for machine in machines:
            machine.world_result = source
        events = []
        flame_fan(expected, active, source, events, machines[0])
        run(machines, expected, FLAME_FAN, (ACTOR,), events=events)
        aliases += 1
    for victim in (0, 61):
        expected, active = setup(machines, 62, positions[0])
        for i, record in enumerate(active):
            word(expected, record, 4 if i == victim else i % 4, machines)
        powder_stack(expected, machines, 0x5A5A5A5A)
        events = []
        powder(expected, active, POSITION, -32768, events, machines[0])
        run(machines, expected, POWDER, (POSITION, -32768), events=events)
        powders += 1
    return powders, fans, aliases


def replay(machines, directory):
    records = calls = descriptors = 0
    for filename in (
        "jp-sprite-oracle.jsonl",
        "jp-sleep-gas-oracle.jsonl",
        "jp-powder-particles-oracle.jsonl",
    ):
        with (directory / filename).open() as rows:
            for line in rows:
                row = json.loads(line)
                if not row["commands"] or any(
                    c["name"]
                    not in (
                        "flash",
                        "burn",
                        "smoke",
                        "dispersing",
                        "sleep_gas",
                        "trail",
                        "heal",
                        "explosion",
                        "fuse",
                        "powder",
                    )
                    for c in row["commands"]
                ):
                    continue
                expected, active = setup(
                    machines, 0, (0, 0, 0, 0), row["bones"], row["seed"]
                )
                half(expected, WEATHER, int(row["hidden"]), machines)
                for command in row["commands"]:
                    events = []
                    if "position" in command:
                        patch(
                            expected,
                            POSITION,
                            struct.pack("<4i", *command["position"], 0),
                            machines,
                        )
                    if command["name"] == "flash":
                        sparks(expected, active, POSITION, command["kind"], events)
                        entry, args = SPARKS, (POSITION, command["kind"])
                    elif command["name"] == "explosion":
                        explosion(
                            expected,
                            active,
                            POSITION,
                            command["kind"],
                            events,
                            machines[0],
                        )
                        entry, args = EXPLOSION, (POSITION, command["kind"])
                    elif command["name"] == "fuse":
                        fuse(expected, active, POSITION, events)
                        entry, args = FUSE, (POSITION,)
                    elif command["name"] == "powder":
                        powder_stack(expected, machines, 0x5A5A5A5A)
                        powder(
                            expected,
                            active,
                            POSITION,
                            command["yaw"],
                            events,
                            machines[0],
                        )
                        entry, args = POWDER, (POSITION, command["yaw"])
                    elif command["name"] == "trail":
                        patch(
                            expected,
                            VELOCITY,
                            struct.pack("<4h", *command["velocity"], 0),
                            machines,
                        )
                        trail(
                            expected,
                            active,
                            POSITION,
                            VELOCITY,
                            command["kind"],
                            events,
                        )
                        entry, args = TRAIL, (POSITION, VELOCITY, command["kind"])
                    elif command["name"] == "heal":
                        heal(expected, active, command["kind"], events)
                        entry, args = HEAL, (ACTOR, command["kind"])
                    elif command["name"] == "smoke":
                        smoke(
                            expected,
                            active,
                            POSITION,
                            command["kind"],
                            events,
                            machines[0],
                        )
                        entry, args = SMOKE_SPAWN, (POSITION, command["kind"])
                    elif command["name"] == "dispersing":
                        patch(
                            expected,
                            VELOCITY,
                            struct.pack("<4i", *command["velocity"], 0),
                            machines,
                        )
                        dispersing(
                            expected,
                            active,
                            POSITION,
                            VELOCITY,
                            command["kind"],
                            events,
                        )
                        entry, args = (
                            DISPERSING_SPAWN,
                            (POSITION, VELOCITY, command["kind"]),
                        )
                    elif command["name"] == "sleep_gas":
                        sleep_gas(
                            expected,
                            active,
                            POSITION,
                            command["phase"],
                            events,
                            machines[0],
                        )
                        entry, args = GAS_SPAWN, (POSITION, command["phase"])
                    else:
                        packed = (command["duration"] << 16) | command["interval"]
                        burn(expected, active, packed, events)
                        entry, args = BURN, (ACTOR, packed)
                    run(machines, expected, entry, args, events=events)
                    if entry == POWDER:
                        del expected[POWDER_PAD]
                    calls += 1
                for machine in machines:
                    if [decode(machine, record) for record in active] != row[
                        "before"
                    ] or read(machine, SEED, "<I")[0] != row["seed_after"]:
                        raise ValueError(
                            f"saved JP sprite construction differs: {filename}, record {records}"
                        )
                records += 1
                descriptors += len(active)
    return records, calls, descriptors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError(
            "run the exact GAME.EXE build before sprite construction checks"
        )
    machines = [SpriteSpawnMachine(original), SpriteSpawnMachine(rebuilt)]
    sparks, flames, burns, aliases = check_owned(machines)
    print(
        f"Sprite construction: {sparks} hit-spark, {flames} stationary-flame, {burns} actor-burn and {aliases} alias cases pass",
        flush=True,
    )
    smokes, dispersions, gases, aliases = check_smoke_spawns(machines)
    print(
        f"Smoke construction: {smokes} dust/smoke/puff, {dispersions} dispersing, {gases} gas and {aliases} alias cases pass",
        flush=True,
    )
    trails, heals, aliases = check_trail_healing(machines)
    print(
        f"Movement/healing construction: {trails} trail, {heals} healing and {aliases} alias cases pass",
        flush=True,
    )
    explosions, fuses, aliases = check_explosion_fuse(machines)
    print(
        f"Explosion/fuse construction: {explosions} explosion, {fuses} fuse and {aliases} alias cases pass",
        flush=True,
    )
    powders, fans, aliases = check_powder_fan(machines)
    print(
        f"Powder/fan construction: {powders} powder, {fans} flame-fan and {aliases} alias cases pass",
        flush=True,
    )
    if args.private:
        records, calls, descriptors = replay(machines, args.private)
        print(
            f"Existing JP sprite oracles: {records} construction records / {calls} calls / {descriptors} descriptors pass"
        )


if __name__ == "__main__":
    main()
