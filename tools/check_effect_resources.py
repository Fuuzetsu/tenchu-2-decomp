#!/usr/bin/env python3
"""Check effect texture templates and resource initialization with owned TIMs.

Actual allocator, bundle relocation, TIM parser/loader, texture setup, SDK packet
initialization and effect reset execute. File acquisition and GPU uploads/sync
reuse the graphics fixture boundaries. No game assets or play evidence are used.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import (
    MAIN_SYMBOLS as POOL_SYMBOLS,
    patch,
    verify,
    word,
)
from check_geometry import ROOT
from check_graphics import (
    MAIN_SYMBOLS as GRAPHICS_SYMBOLS,
    expected_uploads,
    get,
    gpu,
    make_tim,
    put,
)
from check_memory import expect_layout, initialize
from check_screen_effects import MAIN_SYMBOLS as SCREEN_SYMBOLS, templates
from check_water_effects import peek

INIT, SPRITE, GOURAUD, FLAT, SET_SPRITE = (
    0x8003A44C,
    0x80043154,
    0x8004324C,
    0x800433C4,
    0x8006F3C0,
)
PENDING, PATH = 0x8008E910, 0x800129E4
SOURCE, DESTINATION = 0x801C0008, 0x801C0108
SIZES = {SPRITE: 36, GOURAUD: 52, FLAT: 40}

MAIN_SYMBOLS = {
    **GRAPHICS_SYMBOLS,
    **POOL_SYMBOLS,
    **SCREEN_SYMBOLS,
    "InitEffects": INIT,
    "InitEffectSprite": SPRITE,
    "InitEffectGouraudQuad": GOURAUD,
    "InitEffectFlatQuad": FLAT,
    "SetSprt": SET_SPRITE,
    "EffectImagesPending": PENDING,
    "EffectArchivePath": PATH,
    "HitSparkSprite": 0x800C5268,
    "ExtraHitSparkSprite": 0x800C52B8,
    "WeaponSparkSprite": 0x800C5610,
    "RainSplashSprite": 0x800C51F0,
    "EffectSprite20": 0x800C55C0,
    "SnowSprite": 0x800C5240,
    "SmokeSprite": 0x800C53C0,
    "SmallSmokeSprite": 0x800C5448,
    "EmberSprite": 0x800C5470,
    "FlameSprites": 0x800C5138,
    "ScreenOverlaySprite": 0x800C53E8,
    "ExplosionSprites": 0x800C5038,
    "DustSprite": 0x800C5598,
    "HealingSprite": 0x800C55E8,
    "WaterRippleQuad": 0x800C5218,
    "WaterSplashSprite": 0x800C5570,
    "BubbleSprite": 0x800C5498,
    "LeavesQuad": 0x800C5548,
    "WindDebrisQuad": 0x800C54E8,
    "WeaponTrailQuad": 0x800C5410,
    "ActorShadowQuad": 0x800C5510,
    "BloodDropSprite": 0x800C5290,
    "SurfaceBloodQuad": 0x800C5328,
    "SubmergedBloodSprite": 0x800C5368,
    "WallBloodQuad": 0x800C5110,
    "BloodPoolQuad": 0x800C5010,
    "SmallDigitSprite": 0x800C6B10,
    "BloodMaskClut": 0x8008EB20,
    "BloodMaskX": 0x8008EB18,
    "BloodMaskY": 0x8008EB1A,
}


def template_sizes(symbols):
    return {
        symbols[name]: size
        for name, size in (
            ("InitEffectSprite", 36),
            ("InitEffectGouraudQuad", 52),
            ("InitEffectFlatQuad", 40),
        )
    }


# Archive entry, template initializer, destinations and blend attribute. The
# order is the retail resource sequence; entries 11 and 31 are not loaded here.
def resources(symbols):
    return (
        (
            16,
            symbols["InitEffectSprite"],
            (symbols["HitSparkSprite"], symbols["ExtraHitSparkSprite"]),
            5,
        ),
        (18, symbols["InitEffectSprite"], (symbols["WeaponSparkSprite"],), 0),
        (33, symbols["InitEffectSprite"], (symbols["RainSplashSprite"],), 5),
        (20, symbols["InitEffectSprite"], (symbols["EffectSprite20"],), 5),
        (32, symbols["InitEffectSprite"], (symbols["SnowSprite"],), 5),
        (22, symbols["InitEffectSprite"], (symbols["SmokeSprite"],), 5),
        (23, symbols["InitEffectSprite"], (symbols["SmallSmokeSprite"],), 5),
        (24, symbols["InitEffectSprite"], (symbols["EmberSprite"],), 6),
        (12, symbols["InitEffectSprite"], (symbols["FlameSprites"],), 5),
        (13, symbols["InitEffectSprite"], (symbols["FlameSprites"] + 1 * 36,), 5),
        (14, symbols["InitEffectSprite"], (symbols["FlameSprites"] + 2 * 36,), 5),
        (
            15,
            symbols["InitEffectSprite"],
            (symbols["FlameSprites"] + 3 * 36, symbols["FlameSprites"] + 4 * 36),
            5,
        ),
        (30, symbols["InitEffectSprite"], (symbols["ScreenOverlaySprite"],), 4),
        *(
            (
                index,
                symbols["InitEffectSprite"],
                (symbols["ExplosionSprites"] + (index - 6) * 36,),
                5,
            )
            for index in range(6, 11)
        ),
        (25, symbols["InitEffectSprite"], (symbols["ExplosionSprites"] + 5 * 36,), 6),
        (19, symbols["InitEffectSprite"], (symbols["DustSprite"],), 5),
        (21, symbols["InitEffectSprite"], (symbols["HealingSprite"],), 5),
        (17, symbols["InitEffectFlatQuad"], (symbols["WaterRippleQuad"],), 5),
        (29, symbols["InitEffectSprite"], (symbols["WaterSplashSprite"],), 5),
        (34, symbols["InitEffectSprite"], (symbols["BubbleSprite"],), 5),
        (35, symbols["InitEffectFlatQuad"], (symbols["LeavesQuad"],), 5),
        (26, symbols["InitEffectFlatQuad"], (symbols["WindDebrisQuad"],), 5),
        (0, symbols["InitEffectGouraudQuad"], (symbols["WeaponTrailQuad"],), 5),
        (28, symbols["InitEffectGouraudQuad"], (symbols["ActorShadowQuad"],), 6),
        (1, symbols["InitEffectSprite"], (symbols["BloodDropSprite"],), 0),
        (2, symbols["InitEffectFlatQuad"], (symbols["SurfaceBloodQuad"],), 5),
        (3, symbols["InitEffectFlatQuad"], (symbols["WallBloodQuad"],), 5),
        (4, symbols["InitEffectFlatQuad"], (symbols["BloodPoolQuad"],), 5),
        (5, 0, (), 0),
        (27, symbols["InitEffectSprite"], (symbols["SmallDigitSprite"],), 0),
    )


class ResourceMachine(ThinkingMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, gp=gp)
        self.symbols = symbols
        self.sizes = template_sizes(symbols)
        self.events = []
        self.redirects = {}
        for address, code, entries in sources:
            self.load_source(address, code, entries)
            for original, offset in entries:
                self.redirects[original] = address + offset
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
                )
        self.resource_entries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in (
                "valloc",
                "vfree",
                "ResetEffects",
                "LoadFile",
                "LoadTimImage",
                "InitEffectSprite",
                "InitEffectGouraudQuad",
                "InitEffectFlatQuad",
                "SetSprt",
            )
        }
        for entry in self.resource_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def call(self, address, *arguments, instruction_limit=100000):
        return super().call(
            address,
            *arguments,
            instruction_limit=400000
            if address == self.symbols["InitEffects"]
            else instruction_limit,
        )

    def observe(self, cpu, address, size, data):
        address = self.resource_entries[address]
        symbols = self.symbols
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if address == symbols["ResetEffects"]:
            self.events.append((address, read(self, symbols["EffectStorage"], "<I")[0]))
        elif address == symbols["LoadFile"]:
            self.events.append(
                (
                    address,
                    args[0],
                    read(self, symbols["EffectImagesPending"], "<h")[0],
                    read(self, symbols["EffectStorage"], "<I")[0],
                )
            )
        elif address in self.sizes:
            self.events.append((address, *args))
        else:
            self.events.append((address, args[0]))


def template(before, entry, descriptor, blend, symbols=MAIN_SYMBOLS):
    sizes = template_sizes(symbols)
    mode, x, y, width, height, _, cx, cy, _, _, _ = struct.unpack(
        "<IhhHHIhhHHI", descriptor
    )
    scale = (2 - mode) & 31
    page = ((mode & 3) << 7) | ((y & 256) >> 4) | ((x & 1023) >> 6) | ((y & 512) << 2)
    if entry == symbols["InitEffectSprite"]:
        result = bytearray(before)
        width = (width << scale) & 65535
        struct.pack_into(
            "<I5H2B2H",
            result,
            0,
            ((mode << 24) | (blend << 28)) & 0xFFFFFFFF,
            0,
            0,
            width,
            height,
            page,
            ((x & 63) << scale) & 255,
            y & 255,
            cx & 65535,
            cy & 65535,
        )
        result[20:23] = bytes((128, 128, 128))
        struct.pack_into("<4HI", result, 24, width >> 1, height >> 1, 4096, 4096, 0)
    else:
        result = bytearray(sizes[entry])
        u = (x << 2) & ((1 << ((8 - mode) & 31)) - 1)
        right = u + (width << scale) - 1
        bottom = y + height - 1
        positions = (
            (12, 24, 36, 48)
            if entry == symbols["InitEffectGouraudQuad"]
            else (12, 20, 28, 36)
        )
        for offset, (px, py) in zip(
            positions, ((u, y), (right, y), (u, bottom), (right, bottom)), strict=True
        ):
            result[offset : offset + 2] = bytes((px & 255, py & 255))
        struct.pack_into("<H", result, positions[1] + 2, page | ((blend & 3) << 5))
        struct.pack_into("<H", result, 14, ((cy << 6) | ((cx >> 4) & 63)) & 65535)
        for offset in (
            (4, 16, 28, 40) if entry == symbols["InitEffectGouraudQuad"] else (4,)
        ):
            result[offset : offset + 3] = bytes((128, 128, 128))
    return bytes(result)


def check_templates(machines, symbols=MAIN_SYMBOLS):
    sizes = template_sizes(symbols)
    count = 0
    samples = (
        (0, 0, 0, 0),
        (63, 255, 1, 1),
        (64, 256, 255, 257),
        (-32768, 32767, 65535, 65535),
        (-1, -1, 32768, 256),
    )
    for entry, mode, blend, sample in itertools.product(
        sizes,
        (0, 1, 2, 3, 8, 31, 32, 0xFFFF0001),
        (-2147483648, -1, 0, 5, 6, 0x10000001),
        samples,
    ):
        descriptor = struct.pack(
            "<IhhHHIhhHHI", mode, *sample, 0x801A0010, -1, -32768, 16, 1, 0x801A1000
        )
        before = bytes((i * 53 + 19) & 255 for i in range(sizes[entry]))
        expected = template(before, entry, descriptor, blend, symbols)
        for machine in machines:
            put(machine, SOURCE - 8, b"\x69" * 8 + descriptor + b"\x96" * 8)
            put(machine, DESTINATION - 8, b"\x71" * 8 + before + b"\x17" * 8)
            machine.checked_call(entry, DESTINATION, SOURCE, blend)
            if (
                get(machine, DESTINATION - 8, len(expected) + 16)
                != b"\x71" * 8 + expected + b"\x17" * 8
                or get(machine, SOURCE - 8, 44)
                != b"\x69" * 8 + descriptor + b"\x96" * 8
            ):
                raise ValueError(
                    f"effect template/guards differ: {entry:#x}, {mode}, {blend}, {sample}"
                )
        count += 1
    return count


def archive_bytes(variant):
    archive = bytearray(4 + 36 * 4)
    struct.pack_into("<I", archive, 0, 36)
    offsets, images = [], []
    for i in range(36):
        mode = (i + variant) % 3
        palette = ([0, 1, 0x8000, 0x7FFF] * (64 if mode else 4)) if mode < 2 else None
        image = bytearray(make_tim(mode, palette, height=1 + i % 4))
        pixel_at = 8 + (struct.unpack_from("<I", image, 8)[0] if palette else 0)
        struct.pack_into(
            "<2H", image, pixel_at + 4, (i * 31 + 63) & 1023, (i * 17 + 250) & 511
        )
        if palette:
            struct.pack_into("<2H", image, 12, (i * 16) & 1023, (i * 7 + 480) & 511)
        offsets.append(len(archive))
        images.append(bytes(image))
        struct.pack_into("<I", archive, 4 + i * 4, len(archive) - 4)
        archive += image
        archive += bytes(-len(archive) % 4)
    return archive, offsets, images


def check_initialization(machines, symbols=MAIN_SYMBOLS, after_init=None):
    sizes = template_sizes(symbols)
    count = 0
    for pending, deferred, variant in itertools.product((0, 1, -1), (0, 1), range(3)):
        archive, offsets, images = archive_bytes(variant)
        file_words, free_words = 8192, 16384
        file_at, pool = (
            symbols["MemoryBase"] + 8,
            symbols["MemoryBase"] + (file_words + 2) * 4 + 8,
        )
        expected = {
            base: bytearray((i * 29 + 71) & 255 for i in range(size))
            for base, size in (
                (
                    symbols["EffectList"] - 8,
                    symbols["WeaponSparkSprite"] + 48 - (symbols["EffectList"] - 8),
                ),
                (symbols["SmallDigitSprite"] - 8, 52),
                (symbols["EffectImagesPending"] - 8, 36),
                (symbols["EffectStorage"] - 8, 40),
                (symbols["LoadedImage"] - 8, 44),
                (pool, 64 * 248),
                (symbols["DeferImageSync"] - 8, 18),
            )
        }
        patch(expected, symbols["EffectImagesPending"], struct.pack("<h", pending))
        patch(expected, symbols["DeferImageSync"], struct.pack("<h", deferred))
        for machine in machines:
            initialize(
                machine, [(file_words, True), (free_words, False)], symbols=symbols
            )
            put(machine, file_at, bytes(archive))
            for base, region in expected.items():
                put(machine, base, bytes(region))
            machine.events.clear()
        calls, uploads = [(symbols["valloc"], 64 * 248)], []
        word(expected, symbols["EffectStorage"], pool)
        if pending:
            patch(expected, symbols["EffectImagesPending"], bytes(2))
            calls.append((symbols["LoadFile"], symbols["EffectArchivePath"], 0, pool))
            uploads.append((symbols["LoadFile"], symbols["EffectArchivePath"]))
            descriptor = bytearray(expected[symbols["LoadedImage"] - 8][8:36])
            struct.pack_into("<I", archive, 0, 0x80000024)
            for i, offset in enumerate(offsets):
                struct.pack_into("<I", archive, 4 + i * 4, file_at + offset)
            for index, entry, destinations, blend in resources(symbols):
                pointer = file_at + offsets[index]
                calls.append((symbols["LoadTimImage"], pointer))
                changed, submissions, pixel_at = expected_uploads(
                    images[index], symbols
                )
                archive[offsets[index] : offsets[index] + len(changed)] = changed
                uploads += submissions + (
                    [] if deferred else [(symbols["DrawSync"], 0, bytes(2))]
                )
                mode = struct.unpack_from("<I", changed, 4)[0]
                struct.pack_into("<I", descriptor, 0, mode & 3)
                descriptor[4:12] = changed[pixel_at + 4 : pixel_at + 12]
                struct.pack_into("<I", descriptor, 12, pointer + pixel_at + 12)
                if mode & 8:
                    descriptor[16:24] = changed[12:20]
                    struct.pack_into("<I", descriptor, 24, pointer + 20)
                for destination in destinations:
                    calls.append((entry, destination, symbols["LoadedImage"], blend))
                    before = peek(expected, destination, sizes[entry])
                    patch(
                        expected,
                        destination,
                        template(before, entry, descriptor, blend, symbols),
                    )
                if index == 2:
                    destination = symbols["SubmergedBloodSprite"]
                    calls.append(
                        (
                            symbols["InitEffectSprite"],
                            destination,
                            symbols["LoadedImage"],
                            5,
                        )
                    )
                    patch(
                        expected,
                        destination,
                        template(
                            peek(
                                expected,
                                destination,
                                sizes[symbols["InitEffectSprite"]],
                            ),
                            symbols["InitEffectSprite"],
                            descriptor,
                            5,
                            symbols,
                        ),
                    )
                if index == 33:
                    patch(expected, destinations[0] + 20, bytes((40, 40, 40)))
                if index in (21, 29):
                    patch(expected, destinations[0] + 26, bytes(descriptor[10:12]))
                if index == 5:
                    cx, cy = struct.unpack_from("<2h", descriptor, 16)
                    patch(expected, symbols["BloodMaskX"], bytes(descriptor[16:20]))
                    patch(
                        expected,
                        symbols["BloodMaskClut"],
                        struct.pack("<H", ((cy << 6) | ((cx >> 4) & 63)) & 65535),
                    )
            patch(expected, symbols["LoadedImage"], bytes(descriptor))
            patch(expected, symbols["SmallDigitSprite"] + 8, struct.pack("<2H", 4, 5))
            patch(expected, symbols["SmallDigitSprite"] + 24, struct.pack("<2h", 2, 3))
            calls.append((symbols["vfree"], file_at))
            for destination, x, y, u, v, height in zip(
                templates(symbols),
                (-160, 0, -160, -160, 0, 0),
                (-120, -120, -120, -104, -120, -104),
                (0, 32, 0, 0, 32, 32),
                (0, 0, 240, 0, 240, 0),
                (240, 240, 16, 224, 16, 224),
                strict=True,
            ):
                calls.append((symbols["SetSprt"], destination))
                patch(expected, destination + 3, b"\x04")
                patch(expected, destination + 4, bytes((64, 64, 64, 0x66)))
                patch(expected, destination + 8, struct.pack("<2h2B", x, y, u, v))
                patch(expected, destination + 16, struct.pack("<2h", 160, height))
        calls.append((symbols["ResetEffects"], pool))
        for i in range(64):
            word(expected, pool + i * 248 + 4, -1)
            word(expected, symbols["EffectFreeSlots"] + i * 4, pool + i * 248)
        word(expected, symbols["EffectList"] + 8, 0)
        word(expected, symbols["EffectFreeCursor"], symbols["EffectFreeSlots"])
        word(expected, symbols["WeatherAfterUpdate"], 0)
        patch(expected, symbols["WeatherEnabled"], bytes(2))
        for machine in machines:
            with gpu(machine, file_at, symbols=symbols) as actual_uploads:
                machine.checked_call(symbols["InitEffects"])
            if machine.events != calls or actual_uploads != uploads:
                raise ValueError(
                    f"effect initialization call/upload order differs: {pending, deferred, variant}"
                )
            if get(machine, file_at, len(archive)) != archive:
                raise ValueError("effect archive relocation/palette bytes differ")
            expect_layout(
                machine,
                [(file_words, not pending), (3968, True), (free_words - 3970, False)],
                symbols,
            )
        verify(machines, expected)
        if after_init is not None:
            after_init(machines, expected, symbols)
        # A later mission allocates again with the image flag already cleared.
        # The freed archive can become the next pool; the previous pool is retained.
        next_pool = file_at if pending else pool + 64 * 248 + 8
        expected[next_pool] = bytearray(get(machines[0], next_pool, 64 * 248))
        word(expected, symbols["EffectStorage"], next_pool)
        for i in range(64):
            word(expected, next_pool + i * 248 + 4, -1)
            word(expected, symbols["EffectFreeSlots"] + i * 4, next_pool + i * 248)
        for machine in machines:
            machine.events.clear()
            with gpu(machine, file_at, symbols=symbols) as actual_uploads:
                machine.checked_call(symbols["InitEffects"])
            if (
                machine.events
                != [(symbols["valloc"], 64 * 248), (symbols["ResetEffects"], next_pool)]
                or actual_uploads
            ):
                raise ValueError(
                    "repeated effect initialization reloaded images or changed call order"
                )
            expect_layout(
                machine,
                [
                    (3968, True),
                    (file_words - 3970, False),
                    (3968, True),
                    (free_words - 3970, False),
                ]
                if pending
                else [
                    (file_words, True),
                    (3968, True),
                    (3968, True),
                    (free_words - 7940, False),
                ],
                symbols,
            )
        verify(machines, expected)
        if after_init is not None:
            after_init(machines, expected, symbols)
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before resource checks")
    machines = [ResourceMachine(original), ResourceMachine(rebuilt)]
    templates = check_templates(machines)
    initializations = check_initialization(machines)
    print(
        f"Effect resources: {templates} template/UV cases and {initializations} complete allocation/archive/TIM/reset sequences ({initializations * 2} initializations) pass"
    )


if __name__ == "__main__":
    main()
