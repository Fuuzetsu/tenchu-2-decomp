#!/usr/bin/env python3
"""Check sprite dispatch, seven motion modes, frame timing and lifetime.

Reuses the existing effect-pool and JP sprite/surface instruction fixtures.
Pool removal, memset, clamp and SDK rotation execute. ProjectModelPoint and
final sprite submission are explicit presentation boundaries, as in the oracle.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_effect_pool import PoolMachine, expect_unlink, patch, run, verify
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_models import IDENTITY_MATRIX, UPDATE
from check_water_effects import MAIN_SYMBOLS as WATER_SYMBOLS, peek, prepare

DRAW, EMBERS, PROJECT, SUBMIT = 0x8003D708, 0x8003E7C8, 0x80018030, 0x80017944
SMOKE, DUST = 0x8003E480, 0x8003E260
HEALING, DISPERSING, SLEEP_GAS = 0x8003F7DC, 0x800467D0, 0x80045800
MODES = {
    "Linear": 0,
    "Embers": EMBERS,
    "Smoke": SMOKE,
    "Dust": DUST,
    "Healing": HEALING,
    "Dispersing": DISPERSING,
    "SleepGas": SLEEP_GAS,
}
CALLBACKS = tuple(entry for entry in MODES.values() if entry)
STAGES = {
    0: "linear",
    EMBERS: "ember",
    SMOKE: "smoke",
    DUST: "dust",
    HEALING: "healing",
    DISPERSING: "dispersing",
    SLEEP_GAS: "sleep_gas",
}
CUSTOM, PARENT, IMAGES = 0x801DF000, 0x801D0000, 0x80160008
IMAGE_COUNT, IMAGE_STRIDE = 35, 64
TRAPS = {
    "linear_scale": 0x8003D91C,
    "linear_frames": 0x8003DA5C,
    "ember_lifetime": 0x8003E868,
    "ember_scale": 0x8003EA34,
    "ember_frames": 0x8003EB24,
    "smoke_lifetime": 0x8003E520,
    "smoke_scale": 0x8003E624,
    "smoke_frames": 0x8003E754,
    "dust_lifetime": 0x8003E2F4,
    "dust_scale": 0x8003E3E0,
    "healing_lifetime": 0x8003F88C,
    "healing_scale": 0x8003F970,
    "healing_frames": 0x8003FA5C,
    "dispersing_lifetime": 0x80046870,
    "dispersing_scale": 0x800469C0,
    "dispersing_frames": 0x80046AF0,
    "sleep_gas_lifetime": 0x800458A4,
    "sleep_gas_scale": 0x8004599C,
}


MOTION_SYMBOLS = {
    "Embers": "DrawEmberSpriteEffect",
    "Smoke": "DrawSmokeSpriteEffect",
    "Dust": "DrawDustSpriteEffect",
    "Healing": "DrawHealingSpriteEffect",
    "Dispersing": "DrawDispersingSpriteEffect",
    "SleepGas": "DrawSleepGasSpriteEffect",
}
MAIN_SYMBOLS = {
    **WATER_SYMBOLS,
    "DrawSpriteEffect": DRAW,
    "UpdateModelPart": UPDATE,
    "ProjectModelPoint": PROJECT,
    "DrawSprite": SUBMIT,
    **{symbol: MODES[name] for name, symbol in MOTION_SYMBOLS.items()},
}


def modes(symbols):
    return {"Linear": 0} | {
        name: symbols[symbol]
        for name, symbol in MOTION_SYMBOLS.items()
        if symbol in symbols
    }


def trap_sites(symbols, empty_motions=()):
    result = {}
    for name, entry in modes(symbols).items():
        if entry in empty_motions:
            continue
        stage = STAGES[MODES[name]]
        original = MODES[name] or DRAW
        target = entry or symbols["DrawSpriteEffect"]
        for key, address in TRAPS.items():
            if key.startswith(stage + "_"):
                result[key] = target + address - original
    return result


class SpriteTrap(Exception):
    pass


def integer(expected, address, fmt):
    return struct.unpack(fmt, peek(expected, address, struct.calcsize(fmt)))[0]


def vector(data, offset=0):
    return dict(zip("xyz", struct.unpack_from("<3i", data, offset), strict=True))


def descriptor_address(image):
    return IMAGES + image * IMAGE_STRIDE


def drawing(sprite, descriptor, depth, position):
    return dict(
        image=(sprite - IMAGES) // IMAGE_STRIDE,
        position=position,
        scale=list(struct.unpack_from("<2h", descriptor, 28)),
        color=list(descriptor[20:23]),
        rotation=struct.unpack_from("<i", descriptor, 32)[0],
        depth=short(depth),
    )


class SpriteMachine(PoolMachine):
    def __init__(
        self,
        image,
        *,
        symbols=MAIN_SYMBOLS,
        gp=0x8008E464,
        sources=(),
        empty_motions=(),
    ):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.record = 0
        self.projection = (16, None)
        self.last_position = None
        self.draws = []
        self.custom_changes = {}
        self.callbacks = set(modes(symbols).values()) - {0}
        self.traps = set(trap_sites(symbols, empty_motions).values())
        self.sprite_entries = {
            self.redirects.get(entry, entry): entry
            for entry in (
                symbols["UpdateModelPart"],
                symbols["ProjectModelPoint"],
                symbols["DrawSprite"],
                *self.callbacks,
                CUSTOM,
            )
        }
        for name, entry in modes(symbols).items():
            original = MODES[name] or DRAW
            target = entry or symbols["DrawSpriteEffect"]
            actual = self.redirects.get(target, target)
            stage = STAGES[MODES[name]]
            for key, address in TRAPS.items():
                if (
                    key.startswith(stage + "_")
                    and target + address - original in self.traps
                ):
                    self.sprite_entries[actual + address - original] = (
                        target + address - original
                    )
        for entry in self.sprite_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def observe(self, cpu, address, size, data):
        if (
            self.pool_entries.get(address) == "memset"
            and cpu.reg_read(mips.UC_MIPS_REG_A2) == 88
        ):
            self.events.append(("clear_model", cpu.reg_read(mips.UC_MIPS_REG_A1), 88))
        else:
            super().observe(cpu, address, size, data)

    def boundary(self, cpu, address, size, data):
        address = self.sprite_entries.get(address, address)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2)]
        payload = self.record + 12
        if address in self.traps:
            self.events.append(("trap", address))
            raise SpriteTrap(address)
        if address in self.callbacks:
            self.events.append(("motion", args[0]))
            return
        if address == CUSTOM:
            self.events.append(("custom", args[0], get(self, args[0], 236)))
            for offset, value in self.custom_changes.items():
                put(self, args[0] + offset, value)
        elif address == self.symbols["UpdateModelPart"]:
            self.events.append(
                ("coordinate", bytes(cpu.mem_read(args[0] & 0x1FFFFFFF, 88)))
            )
            return
        elif address == self.symbols["ProjectModelPoint"]:
            part = bytes(cpu.mem_read(args[0] & 0x1FFFFFFF, 88))
            self.last_position = vector(part, 24)
            self.events.append(
                (
                    "project",
                    part,
                    args[1],
                    get(self, payload, 236),
                    get(self, args[1] - 4, 36),
                )
            )
            depth, xy = self.projection
            if xy is not None:
                put(self, args[1], struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        else:
            descriptor = get(self, args[0], 36)
            self.events.append(
                ("draw", args[0], short(args[1]), descriptor, get(self, payload, 236))
            )
            self.draws.append(drawing(args[0], descriptor, args[1], self.last_position))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def install_images(machines, expected, zero=False):
    for i in range(IMAGE_COUNT):
        base = descriptor_address(i)
        data = (
            bytes(36)
            if zero
            else bytes((j * 13 + i * 19 + 31) & 255 for j in range(36))
        )
        expected[base - 8] = bytearray(b"\x69" * 8 + data + b"\x96" * 8)
        for machine in machines:
            put(machine, base - 8, bytes(expected[base - 8]))


def divide(a, b):
    result = abs(a) // abs(b)
    return -result if (a < 0) != (b < 0) else result


def expected_update(
    expected,
    active,
    record,
    projection,
    changes,
    direct=None,
    *,
    symbols=MAIN_SYMBOLS,
    empty_motions=(),
):
    payload = record + 12
    events, draws = [], []

    def field(offset, fmt="<h"):
        return integer(expected, payload + offset, fmt)

    def half(offset, value):
        patch(expected, payload + offset, struct.pack("<h", short(value)))

    def snapshot():
        return peek(expected, payload, 236)

    def trap(stage):
        address = trap_sites(symbols, empty_motions)[stage]
        events.append(("trap", address))
        return events, draws, address

    motion = direct if direct is not None else field(0xDC, "<I")
    if motion == CUSTOM:
        events.append(("custom", payload, snapshot()))
        for offset, value in changes.items():
            patch(expected, payload + offset, value)
    elif motion in empty_motions:
        events.append(("motion", payload))
    else:
        stages = {entry: STAGES[MODES[name]] for name, entry in modes(symbols).items()}
        if motion not in stages:
            raise ValueError("unsupported sprite motion in fixture")
        stage = stages[motion]
        linear, ember, smoke, dust, healing, dispersing, gas = (
            stage == name
            for name in (
                "linear",
                "ember",
                "smoke",
                "dust",
                "healing",
                "dispersing",
                "sleep_gas",
            )
        )
        if not linear:
            events.append(("motion", payload))
        events.append(("clear_model", 0, 88))
        part = bytearray(88)
        struct.pack_into("<I", part, 72, field(0xD8, "<I"))
        lifetime = field(0xCC)
        if linear:
            if lifetime > 0:
                for i in range(field(0x12)):
                    half(0xBC + i * 2, field(0xBC + i * 2) + 1)
            else:
                lifetime = 32
        for i in range(field(0x12)):
            frame = 0 if dust else field(0x6C + i * 2)
            sprite = field(0x2C + frame * 4, "<I")
            age = previous = field(0xBC + i * 2)
            if not linear:
                age = short(age + 1)
                half(0xBC + i * 2, age)
            if (age if linear else previous) < 0 or age >= lifetime:
                continue
            if lifetime == 0:
                return trap(f"{stage}_lifetime")
            fraction = divide(signed(age << 12), lifetime)
            for axis in range(3):
                if healing:
                    color = (
                        field(0x18) * age
                        if age < (lifetime >> 1)
                        else 32 - field(0x18) * (age - (lifetime >> 1))
                    )
                    if axis:
                        color += field(0x18 + axis * 2)
                    color &= 255
                else:
                    fade = field(0x18 + (axis * 2 if linear else 0)) * age
                    color = field(0x14 + (axis if linear or dispersing else 0), "<B")
                    color += fade >> 1 if smoke or dispersing else fade
                    if gas and axis:
                        color -= 8
                    color = min(255, max(0, color))
                patch(expected, sprite + 20 + axis, bytes((color,)))
            xyz = []
            for axis in range(3):
                offset = field(0x7C + i * 8 + axis * 2)
                if dispersing:
                    offset = (offset * age) >> 2
                elif axis != 1:
                    if ember or smoke or gas:
                        offset = offset * (4 if ember else 0) + ((offset * age) >> 2)
                    elif dust:
                        offset += (offset * age) >> 3
                xyz.append(signed(field(axis * 4, "<i") + offset))
            if ember or smoke:
                half(0x7E + i * 8, field(0x7E + i * 8) + field(0xE) + age)
            struct.pack_into("<3i", part, 24, *xyz)
            events.append(("coordinate", bytes(part)))
            part[4:24] = IDENTITY_MATRIX[:20]
            events.append(
                (
                    "project",
                    bytes(part),
                    sprite + 4,
                    snapshot(),
                    peek(expected, sprite, 36),
                )
            )
            raw_depth, xy = projection
            if xy is not None:
                patch(expected, sprite + 4, struct.pack("<2h", *xy))
            bias = -16 if healing else 0 if dust else field(0xD4, "<i")
            depth = signed(raw_depth + bias)
            if depth <= 0:
                continue

            def interpolate():
                expanding = ember and age < (lifetime >> 3)
                for axis in range(2):
                    start = (
                        field(0x4C + i * 2)
                        if dust
                        else field((0x24 if expanding else 0x20) + axis * 2)
                    )
                    end = (
                        start * 2
                        if dust
                        else field((0x20 if expanding else 0x24) + axis * 2)
                    )
                    size = short(
                        start
                        + (signed((end - start) * fraction) >> (9 if expanding else 12))
                    )
                    patch(expected, sprite + 28 + axis * 2, struct.pack("<h", size))

            if ember:
                interpolate()
            denominator = signed(depth * 4)
            if denominator == 0:
                return trap(f"{stage}_scale")
            scale = divide(4800, denominator)
            if not ember:
                interpolate()
            for axis in range(2):
                size = integer(expected, sprite + 28 + axis * 2, "<h")
                patch(
                    expected,
                    sprite + 28 + axis * 2,
                    struct.pack("<h", short(size * scale)),
                )
            if not (dust or healing or gas):
                rotation = field(0xD0) * field(0xBC + i * 2)
                rotation = signed((rotation - divide(rotation, 360) * 360) << 12)
                patch(expected, sprite + 32, struct.pack("<i", rotation))

            def advance_frame():
                clock = field(0x5C + i * 2)
                half(0x5C + i * 2, clock + 1)
                if clock >= field(0x4C + frame * 2):
                    frames = field(0x28, "<i")
                    if frames == 0:
                        return False
                    half(0x6C + i * 2, frame + 1 - divide(frame + 1, frames) * frames)
                    half(0x5C + i * 2, 0)
                return True

            if (smoke or dispersing) and not advance_frame():
                return trap(f"{stage}_frames")
            descriptor = peek(expected, sprite, 36)
            events.append(("draw", sprite, short(depth), descriptor, snapshot()))
            draws.append(
                drawing(sprite, descriptor, depth, dict(zip("xyz", xyz, strict=True)))
            )
            if (linear or ember or healing) and not advance_frame():
                return trap(f"{stage}_frames")
        if linear or dispersing:
            for axis in range(3):
                position = signed(field(axis * 4, "<i") + field(0xC + axis * 2))
                patch(expected, payload + axis * 4, struct.pack("<i", position))
            if linear:
                half(0xE, field(0xE) + field(0xCE))
    if (
        direct is None
        and field(0xCC) >= 0
        and field(0xBC + (field(0x12) - 1) * 2) >= field(0xCC)
    ):
        events.append(("remove", record))
        expect_unlink(expected, active, record, len(active) - 1, symbols)
    return events, draws, None


def update(
    machines,
    expected,
    active,
    record,
    projection,
    changes=None,
    direct=None,
    *,
    symbols=MAIN_SYMBOLS,
    empty_motions=(),
):
    changes = {} if changes is None else changes
    events, draws, trap = expected_update(
        expected,
        active,
        record,
        projection,
        changes,
        direct,
        symbols=symbols,
        empty_motions=empty_motions,
    )
    entry, argument = (
        (direct, record + 12)
        if direct is not None
        else (symbols["DrawSpriteEffect"], record)
    )
    for machine in machines:
        machine.record = record
        machine.projection = projection
        machine.custom_changes = changes
        machine.draws.clear()
    if trap is None:
        run(machines, expected, entry, (argument,), events=events)
    else:
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(entry, argument)
            except SpriteTrap as error:
                if error.args != (trap,):
                    raise ValueError("wrong sprite division trap") from error
            else:
                raise ValueError("sprite division trap was skipped")
            if machine.events != events:
                raise ValueError("sprite partial-state call order differs before trap")
        verify(machines, expected)
    if any(machine.draws != draws for machine in machines):
        raise ValueError("sprite submission descriptors differ")
    return draws, trap


def owned_state(count, lifetime, age, motion, case):
    state = bytearray((i * 31 + case * 17) & 255 for i in range(236))
    struct.pack_into("<3i", state, 0, -2147483648, 2147483647, -17)
    struct.pack_into("<4h", state, 0xC, 32767, -32768, -1, count)
    state[0x14:0x17] = bytes((0, 255, 127))
    struct.pack_into("<3h", state, 0x18, -32768, 32767, -8)
    struct.pack_into("<4h", state, 0x20, -32768, 32767, 32767, -32768)
    struct.pack_into("<i", state, 0x28, 3)
    for i in range(8):
        struct.pack_into("<I", state, 0x2C + i * 4, descriptor_address(i % 2))
        struct.pack_into(
            "<h", state, 0x4C + i * 2, (-1, 0, 1, 32767, -32768)[(i + case) % 5]
        )
        struct.pack_into(
            "<h", state, 0x5C + i * 2, (-32768, -1, 0, 1, 32767)[(i + case) % 5]
        )
        struct.pack_into("<h", state, 0x6C + i * 2, (i + case) % 3)
        struct.pack_into(
            "<4h",
            state,
            0x7C + i * 8,
            short(i * 10001 - 32768),
            short(32767 - i * 5001),
            short(-i * 7001),
            1234,
        )
        struct.pack_into("<h", state, 0xBC + i * 2, short(age + i % 3 - 1))
    struct.pack_into("<3h", state, 0xCC, lifetime, -32768, -721)
    struct.pack_into(
        "<i", state, 0xD4, (-2147483648, -17, -1, 0, 1, 17, 2147483647)[case % 7]
    )
    struct.pack_into("<II", state, 0xD8, PARENT if case % 2 else 0, motion)
    return bytes(state)


def setup_owned(machines, state, index=1, symbols=MAIN_SYMBOLS):
    expected, active = prepare(machines, 3, (1, -2, 3, -4), 0x12345678, symbols)
    record = active[index]
    patch(expected, record + 12, state, machines)
    install_images(machines, expected)
    return expected, active, record


def check_owned(machines, symbols=MAIN_SYMBOLS, empty_motions=()):
    callbacks = tuple(entry for entry in modes(symbols).values() if entry)
    returning = trapped = 0
    for motion, lifetime, age, count in itertools.product(
        modes(symbols).values(),
        (-32768, -1, 0, 1, 2, 8, 16, 32, 32767),
        (-32768, -2, -1, 0, 1, 15, 31, 32766, 32767),
        (0, 1, 8),
    ):
        case = returning + trapped
        state = owned_state(count, lifetime, age, motion, case)
        expected, active, record = setup_owned(machines, state, case % 3, symbols)
        depth = (-1, 0, 1, 16, 1201, 32767, 65535)[case % 7]
        _, trap = update(
            machines,
            expected,
            active,
            record,
            (depth, (-32768, 32767)),
            symbols=symbols,
            empty_motions=empty_motions,
        )
        returning += trap is None
        trapped += trap is not None

    for stage, site in trap_sites(symbols, empty_motions).items():
        motion = next(
            entry
            for name, entry in modes(symbols).items()
            if stage.startswith(STAGES[MODES[name]] + "_")
        )
        state = bytearray(owned_state(1, 16, 1, motion, 0))
        struct.pack_into("<h", state, 0x5C, 0)
        struct.pack_into("<h", state, 0x4C, 0)
        struct.pack_into(
            "<i", state, 0xD4, 0x3FFFFFFF if stage.endswith("scale") else 0
        )
        if stage.endswith("frames"):
            struct.pack_into("<i", state, 0x28, 0)
        if stage.endswith("lifetime"):
            struct.pack_into("<h", state, 0xBC, 32767)
            struct.pack_into("<h", state, 0xCC, 0)
        expected, active, record = setup_owned(machines, bytes(state), symbols=symbols)
        depth = 0x40000000 if stage == "dust_scale" else 1
        if stage.startswith("healing_"):
            depth = 0x40000010 if stage == "healing_scale" else 17
        _, trap = update(
            machines,
            expected,
            active,
            record,
            (depth, (5, -7)),
            symbols=symbols,
            empty_motions=empty_motions,
        )
        if trap != site:
            raise ValueError(f"wrong explicit sprite trap: {stage}")
        trapped += 1

    changes = (
        {0xBC: struct.pack("<h", 16)},
        {0xCC: struct.pack("<h", -1)},
        {0x12: struct.pack("<h", 0), 0xBA: struct.pack("<h", 16)},
        {0x12: struct.pack("<h", 8), 0xCA: struct.pack("<h", 15)},
    )
    for changed in changes:
        expected, active, record = setup_owned(
            machines, owned_state(1, 16, 0, CUSTOM, 0), symbols=symbols
        )
        update(
            machines,
            expected,
            active,
            record,
            (0, None),
            changed,
            symbols=symbols,
            empty_motions=empty_motions,
        )
        returning += 1
    for motion, count, age in itertools.product(callbacks, (-1, 0, 8), (-1, 16)):
        expected, active, record = setup_owned(
            machines, owned_state(count, 16, age, motion, 3), symbols=symbols
        )
        update(
            machines,
            expected,
            active,
            record,
            (16, None),
            direct=motion,
            symbols=symbols,
            empty_motions=empty_motions,
        )
        returning += 1
    for motion, fade in itertools.product(
        (
            entry
            for name, entry in modes(symbols).items()
            if name not in ("Linear", "Embers")
        ),
        (-3, -1, 1, 3),
    ):
        state = bytearray(owned_state(8, 32, 1, motion, 3))
        state[0x14] = 128
        struct.pack_into("<h", state, 0x18, fade)
        if motion == symbols.get("DrawDustSpriteEffect"):
            struct.pack_into("<8h", state, 0x6C, *([-32768, 32767] * 4))
            struct.pack_into("<i", state, 0x28, 0)
        expected, active, record = setup_owned(machines, bytes(state), symbols=symbols)
        update(
            machines,
            expected,
            active,
            record,
            (16, None),
            symbols=symbols,
            empty_motions=empty_motions,
        )
        returning += 1
    return returning, trapped


def motion_name(motion):
    return next(iter(motion)) if isinstance(motion, dict) else motion


def encode_sprite(row):
    state = bytearray(236)
    struct.pack_into("<3i", state, 0, *(row["position"][axis] for axis in "xyz"))
    struct.pack_into("<3h", state, 0xC, *(row["velocity"][axis] for axis in "xyz"))
    struct.pack_into("<h", state, 0x12, len(row["particles"]))
    state[0x14:0x17] = bytes(row["color"])
    struct.pack_into("<3h", state, 0x18, *(row["color_step"][axis] for axis in "xyz"))
    struct.pack_into("<4h", state, 0x20, *row["size"][0], *row["size"][1])
    struct.pack_into("<i", state, 0x28, len(row["frames"]))
    for i, frame in enumerate(row["frames"]):
        struct.pack_into("<I", state, 0x2C + i * 4, descriptor_address(frame["image"]))
        struct.pack_into("<h", state, 0x4C + i * 2, frame["duration"])
    for i, particle in enumerate(row["particles"]):
        struct.pack_into(
            "<3h", state, 0x7C + i * 8, *(particle["offset"][axis] for axis in "xyz")
        )
        for offset, name in ((0xBC, "age"), (0x6C, "frame"), (0x5C, "clock")):
            struct.pack_into("<h", state, offset + i * 2, particle[name])
    if motion_name(row["motion"]) == "Dust":
        for i, size in enumerate(row["motion"]["Dust"]):
            struct.pack_into("<h", state, 0x4C + i * 2, size)
    # Historical oracle labels are reversed: 0xce is acceleration, 0xd0 spin.
    struct.pack_into("<3h", state, 0xCC, row["lifetime"], row["spin"], row["gravity"])
    struct.pack_into(
        "<iII",
        state,
        0xD4,
        row["depth_offset"],
        0 if row["parent"] is None else PARENT,
        MODES[motion_name(row["motion"])],
    )
    return bytes(state)


def decode_sprite(machine, record, parent, images=None):
    payload = record + 12
    state = get(machine, payload, 236)
    motion = next(
        name
        for name, address in MODES.items()
        if address == read(machine, payload + 0xDC, "<I")[0]
    )
    dust = motion == "Dust"
    if dust:
        motion = {
            "Dust": [
                read(machine, payload + 0x4C + i * 2, "<h")[0]
                for i in range(read(machine, payload + 0x12, "<h")[0])
            ]
        }

    def v(offset):
        return dict(zip("xyz", struct.unpack_from("<3h", state, offset), strict=True))

    def image(index):
        pointer = read(machine, payload + 0x2C + index * 4, "<I")[0]
        return (pointer - IMAGES) // IMAGE_STRIDE if images is None else images[pointer]

    return dict(
        position=vector(state),
        parent=parent,
        velocity=v(0xC),
        color=list(state[0x14:0x17]),
        color_step=v(0x18),
        size=[
            list(struct.unpack_from("<2h", state, offset)) for offset in (0x20, 0x24)
        ],
        frames=[
            dict(
                image=image(i),
                duration=0 if dust else read(machine, payload + 0x4C + i * 2, "<h")[0],
            )
            for i in range(read(machine, payload + 0x28, "<i")[0])
        ],
        particles=[
            dict(
                offset=v(0x7C + i * 8),
                age=read(machine, payload + 0xBC + i * 2, "<h")[0],
                frame=read(machine, payload + 0x6C + i * 2, "<h")[0],
                clock=read(machine, payload + 0x5C + i * 2, "<h")[0],
            )
            for i in range(read(machine, payload + 0x12, "<h")[0])
        ],
        lifetime=read(machine, payload + 0xCC, "<h")[0],
        spin=read(machine, payload + 0xCE, "<h")[0],
        gravity=read(machine, payload + 0xD0, "<h")[0],
        depth_offset=read(machine, payload + 0xD4, "<i")[0],
        motion=motion,
    )


def replay(machines, directory):
    records = descriptors = ticks = draw_records = draw_calls = 0
    for filename in (
        "jp-surface-oracle.jsonl",
        "jp-sprite-oracle.jsonl",
        "jp-sleep-gas-oracle.jsonl",
        "jp-powder-particles-oracle.jsonl",
    ):
        with (directory / filename).open() as rows:
            for line in rows:
                row = json.loads(line)

                def selected(entries):
                    return [
                        entry["Sprites"]
                        for entry in entries
                        if "Sprites" in entry
                        and motion_name(entry["Sprites"]["motion"]) in MODES
                    ]

                before = selected(row["before"])
                if not before:
                    continue
                expected, active = prepare(machines, len(before), (0, 0, 0, 0), 1)
                originals = dict(zip(active, before, strict=True))
                for record, sprites in originals.items():
                    patch(expected, record + 12, encode_sprite(sprites), machines)
                install_images(machines, expected, zero=True)
                draws = []
                for _ in range(row["ticks"]):
                    if not active:
                        break
                    for record in active[:]:
                        submitted, trap = update(
                            machines,
                            expected,
                            active,
                            record,
                            (row.get("depth", 0), None),
                        )
                        if trap is not None:
                            raise ValueError("unexpected sprite trap in saved records")
                        draws.extend(submitted)
                        ticks += 1
                for machine in machines:
                    actual = [
                        decode_sprite(machine, record, originals[record]["parent"])
                        for record in active
                    ]
                    if actual != selected(row["after"]):
                        raise ValueError(
                            f"saved JP sprite states differ: {filename}, record {records}"
                        )
                if "draws" in row and len(before) == sum(
                    "Sprites" in entry for entry in row["before"]
                ):
                    if draws != row["draws"]:
                        raise ValueError(
                            f"saved JP sprite submissions differ: record {records}"
                        )
                    draw_records += 1
                    draw_calls += len(draws)
                records += 1
                descriptors += len(before)
    return records, descriptors, ticks, draw_records, draw_calls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before sprite checks")
    machines = [SpriteMachine(original), SpriteMachine(rebuilt)]
    returning, traps = check_owned(machines)
    print(
        f"Sprite effects: {returning} returning and {traps} explicit division-trap cases pass",
        flush=True,
    )
    if args.private:
        records, descriptors, ticks, draw_records, draws = replay(
            machines, args.private
        )
        print(
            f"Existing JP oracles: {records} sprite-bearing records / {descriptors} descriptors / {ticks} updates; {draw_records} submission records / {draws} draws pass"
        )


if __name__ == "__main__":
    main()
