#!/usr/bin/env python3
"""Check streamed map-model caching/compaction, setup, storage and animations.

Uses the existing model, pool, ABI and texture-packet instruction fixtures. SDK
coordinates, rotations, memory copies and animation packets execute. Owned state is
checked directly; no disc streaming, GPU pixels or ordinary play is claimed.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_effect_pool import MEMSET, patch, run, word
from check_geometry import ROOT, short, signed
from check_gpu_packets import GET_WORK, SET_WORK, PacketMachine
from check_gpu_packets import setup as packet_setup
from check_graphics import put
from check_models import IDENTITY, IDENTITY_MATRIX, INIT_PART, UPDATE
from check_sprite_spawns import half
from check_texture_effects import ANIMATE, MOVE, TextureMachine, update
from check_water_effects import WaterMachine, construct, peek, prepare

INIT, REBASE, RELEASE, STORAGE, ANIMATIONS = (
    0x80047544,
    0x80047630,
    0x80047E70,
    0x80047F58,
    0x8004814C,
)
CACHE, COPY, MOVE_MEMORY = 0x80047750, 0x8007F960, 0x8007F9A0
ORIGIN_X, ORIGIN_Y, ORIGIN_Z = 0x8008EB6E, 0x8008EB76, 0x8008EB72
CREATE_ANIMATION, ANIMATION_TABLE = 0x8003C110, 0x80083B30
SLOTS_POINTER, SCRATCH_POINTER, CELLS_POINTER, DATA_POINTER, RESIDENT = (
    0x8008EB40,
    0x8008EB4C,
    0x8008EB50,
    0x8008EB5C,
    0x8008E938,
)
PAGES, REGION, REGION_SIZE = 0x800C5678, 0x800DD000, 0x64000
DATA, SCRATCH = REGION + 0x5C00, REGION + 0x5CC00
MODEL, HEADER, SLOTS = 0x80150008, 0x80160008, 0x80170008
FRAME_ORDER = (0, 2, 1, 0, 1, 2, 0, 1)
INTERVALS = bytes((3, 1, 2, 4, 3, 1, 2, 1))


class MapModelMachine(WaterMachine):
    def __init__(self, image):
        super().__init__(image)
        self.animation_calls = 0
        self.animation_mutation = None
        for entry in (INIT_PART, UPDATE, CREATE_ANIMATION, COPY, MOVE_MEMORY):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe_map, begin=entry, end=entry
            )
        for entry in (GET_WORK, SET_WORK):
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.packet, begin=entry, end=entry)
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.texture, begin=MOVE, end=MOVE)

    packet = PacketMachine.observe
    texture = TextureMachine.observe_texture

    def call(self, address, *arguments):
        return super().call(
            address,
            *arguments,
            instruction_limit=20000000
            if address == CACHE
            else 2500000
            if address == STORAGE
            else 100000,
        )

    def observe(self, cpu, address, size, data):
        if address == MEMSET and cpu.reg_read(mips.UC_MIPS_REG_A2) != 248:
            self.events.append(
                ("clear", *(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)))
            )
        else:
            super().observe(cpu, address, size, data)

    def observe_map(self, cpu, address, size, data):
        if address == INIT_PART:
            self.events.append(
                (
                    "init_part",
                    cpu.reg_read(mips.UC_MIPS_REG_A0),
                    cpu.reg_read(mips.UC_MIPS_REG_A1),
                )
            )
        elif address == UPDATE:
            part = cpu.reg_read(mips.UC_MIPS_REG_A0)
            self.events.append(
                (
                    "update_part",
                    part,
                    read(self, part + 24, "<3i"),
                    read(self, part + 80, "<4h"),
                )
            )
        elif address in (COPY, MOVE_MEMORY):
            self.events.append(
                (
                    "copy" if address == COPY else "move",
                    cpu.reg_read(mips.UC_MIPS_REG_A0),
                    cpu.reg_read(mips.UC_MIPS_REG_A1),
                    signed(cpu.reg_read(mips.UC_MIPS_REG_A2)),
                )
            )
        else:
            self.events.append(("create_animation",))
            self.animation_calls += 1
            if self.animation_calls == 2 and self.animation_mutation:
                target, values = self.animation_mutation
                put(self, target, struct.pack("<4h", *values))


def owned(machines, regions):
    expected = {
        base: bytearray((i * 37 + 23) & 255 for i in range(size))
        for base, size in regions
    }
    for machine in machines:
        for base, data in expected.items():
            put(machine, base, bytes(data))
    return expected


def expect_model(expected, model_address, header, previous=None):
    position = struct.unpack("<3h", peek(expected, header + 16, 6))
    translation = peek(expected, model_address + 28, 12)
    flags = struct.unpack("<H", peek(expected, header + 4, 2))[0]
    delta = header - (previous if previous is not None else 0)
    for offset in (12, 28):
        pointer = struct.unpack("<I", peek(expected, header + offset, 4))[0]
        word(expected, header + offset, pointer + delta)
    half(expected, header + 4, flags | 0x8000)
    model = bytearray(180)
    struct.pack_into("<I", model, 0, header)
    for offset in (4, 92):
        model[offset + 4 : offset + 36] = IDENTITY_MATRIX
        struct.pack_into("<h", model, offset + 86, -1)
    struct.pack_into("<I", model, 4 + 76, model_address + 92)
    struct.pack_into("<I", model, 92 + 72, model_address + 4)
    struct.pack_into("<3i", model, 92 + 24, *position)
    struct.pack_into("<h", model, 90, position[1])
    if previous is not None:
        model[28:40] = translation
    patch(expected, model_address, bytes(model))
    return [
        ("clear", model_address, 0, 180),
        ("init_part", 0, model_address + 4),
        ("update_part", model_address + 4, (0, 0, 0), (0, 0, 0, 0)),
        ("init_part", model_address + 4, model_address + 92),
        ("update_part", model_address + 92, (0, 0, 0), (0, 0, 0, -1)),
        ("update_part", model_address + 92, position, (0, 0, 0, -1)),
    ]


def check_models(machines):
    checked = 0
    for entry, flags, position, previous in itertools.product(
        (INIT, REBASE),
        (0, 1, 0x7FFF, 0x8000, 0xFFFF),
        ((0, 0, 0), (-32768, 32767, -1), (177, -213, 319)),
        (0, HEADER, 0x7FFFFFF0, 0xFFFFFFF0),
    ):
        expected = owned(
            machines, ((MODEL - 8, 204), (HEADER - 8, 80), (IDENTITY - 8, 48))
        )
        initial_translation = (2147483647, -2147483648, 1234567)
        patch(expected, MODEL + 28, struct.pack("<3i", *initial_translation), machines)
        patch(expected, HEADER + 4, struct.pack("<H", flags), machines)
        patch(expected, HEADER + 16, struct.pack("<3h", *position), machines)
        word(expected, HEADER + 12, 0xFFFFF123, machines)
        word(expected, HEADER + 28, 0x7FFFFFED, machines)
        patch(expected, IDENTITY, IDENTITY_MATRIX, machines)
        events = expect_model(
            expected, MODEL, HEADER, previous if entry == REBASE else None
        )
        run(machines, expected, entry, (MODEL, HEADER, previous), events=events)
        checked += 1
    return checked


def check_storage(machines):
    for attempt in range(2):
        expected = owned(
            machines,
            (
                (REGION - 8, REGION_SIZE + 16),
                (SLOTS_POINTER - 8, 48),
                (RESIDENT - 8, 18),
                (PAGES - 8, 1360 * 2 + 16),
            ),
        )
        if attempt:
            word(expected, SLOTS_POINTER, SLOTS, machines)
            half(expected, RESIDENT, 4)
            for machine in machines:
                put(machine, RESIDENT, struct.pack("<h", 4))
        patch(expected, REGION, bytes(REGION_SIZE))
        word(expected, SLOTS_POINTER, REGION)
        word(expected, DATA_POINTER, REGION + 0x5C00)
        word(expected, CELLS_POINTER, REGION + 0x5AC00)
        word(expected, SCRATCH_POINTER, REGION + 0x5CC00)
        half(expected, RESIDENT, -1)
        run(machines, expected, STORAGE, events=[("clear", REGION, 0, REGION_SIZE)])
    return 2


def check_release(machines):
    checked = 0
    for index, start, count in itertools.product(
        (-32768, -1, 0, 1, 127, 128, 32767, 65536, 65537),
        (-2, -1, 0, 1359),
        (-2, 0, 1, 3),
    ):
        expected = owned(
            machines,
            (
                (SLOTS - 8, 128 * 184 + 16),
                (HEADER - 8, 48),
                (PAGES - 16, 1360 * 2 + 48),
                (SLOTS_POINTER - 8, 20),
            ),
        )
        word(expected, SLOTS_POINTER, SLOTS, machines)
        slot = SLOTS + (short(index) if 0 <= short(index) < 128 else 0) * 184
        word(expected, slot, HEADER, machines)
        patch(expected, slot + 180, struct.pack("<2h", start, count), machines)
        if 0 <= short(index) < 128 and start != -1:
            for page in range(start, start + count):
                half(expected, PAGES + page * 2, -1)
            patch(expected, slot + 180, struct.pack("<2h", -1, 0))
            word(expected, HEADER, 0)
        run(machines, expected, RELEASE, (index,), 0x4000)
        checked += 1
    return checked


def cache_state(machines, blocks, origin, resident):
    expected = owned(
        (),
        (
            (REGION - 8, REGION_SIZE + 16),
            (SLOTS_POINTER - 8, 80),
            (RESIDENT - 8, 18),
            (PAGES - 8, 1360 * 2 + 16),
            (IDENTITY - 8, 48),
        ),
    )
    word(expected, SLOTS_POINTER, REGION)
    word(expected, DATA_POINTER, DATA)
    word(expected, SCRATCH_POINTER, SCRATCH)
    half(expected, RESIDENT, resident)
    for address, value in zip((ORIGIN_X, ORIGIN_Y, ORIGIN_Z), origin):
        half(expected, address, value)
    patch(expected, IDENTITY, IDENTITY_MATRIX)
    patch(expected, PAGES, b"\xff" * (1360 * 2))
    for slot in range(128):
        half(expected, REGION + slot * 184 + 180, -1)
    for slot, start, count in blocks:
        model, header = REGION + slot * 184, DATA + start * 256
        for page in range(start, start + count):
            half(expected, PAGES + page * 2, slot)
        word(expected, model, header)
        patch(expected, model + 180, struct.pack("<2h", start, count))
        patch(
            expected,
            model + 28,
            struct.pack("<3i", 2147483647 - slot, -2147483648 + slot, 350000),
        )
        word(expected, header, 0xABC00000 + slot)
        half(expected, header + 4, 0x8123)
        half(expected, header + 6, 1)
        patch(expected, header + 16, struct.pack("<3h", -123, slot, 277))
        word(expected, header + 12, header + 80)
        word(expected, header + 28, header + 48)
    word(expected, SCRATCH, 0x98765432)
    half(expected, SCRATCH + 4, 7)
    half(expected, SCRATCH + 6, 1)
    patch(expected, SCRATCH + 16, struct.pack("<3h", -32768, 32767, -111))
    word(expected, SCRATCH + 12, 80)
    word(expected, SCRATCH + 28, 48)
    for machine in machines:
        for address, region in expected.items():
            put(machine, address, bytes(region))
    return expected


def expect_move(expected, slot, destination):
    model = REGION + slot * 184
    source, count = struct.unpack("<2h", peek(expected, model + 180, 4))
    old, new = DATA + source * 256, DATA + destination * 256
    events = [("move", new, old, count * 256)]
    patch(expected, new, peek(expected, old, count * 256))
    events += expect_model(expected, model, new, old)
    for page in range(source, source + count):
        half(expected, PAGES + page * 2, -1)
    for page in range(destination, destination + count):
        half(expected, PAGES + page * 2, slot)
    half(expected, model + 180, destination)
    return events


def expect_cache(expected, slot, page, size, position):
    model, header = REGION + slot * 184, DATA + page * 256
    count = short((signed(size) >> 8) + 1)
    events = [("copy", header, SCRATCH, signed(size))]
    # The actual SDK copy ignores a signed nonpositive byte count.
    if signed(size) > 0:
        patch(expected, header, peek(expected, SCRATCH, size))
    for occupied in range(page, page + count):
        half(expected, PAGES + occupied * 2, slot)
    events += expect_model(expected, model, header)
    x, y, z = (short(value) for value in position)
    origin_x, origin_y, origin_z = (
        struct.unpack("<h", peek(expected, address, 2))[0]
        for address in (ORIGIN_X, ORIGIN_Y, ORIGIN_Z)
    )
    resident = struct.unpack("<h", peek(expected, RESIDENT, 2))[0]
    translation = (
        (origin_x + x * 16 + 8) * 1000,
        (origin_y - y * (6 if resident == 4 else 16) - (3 if resident == 4 else 8))
        * 1000,
        (origin_z + z * 16 + 8) * 1000,
    )
    patch(expected, model + 28, struct.pack("<3i", *(signed(v) for v in translation)))
    patch(expected, model + 180, struct.pack("<2h", page, count))
    word(expected, header, 0)
    return events


def check_cache(machines):
    checked = 0
    positions = ((0, 0, 0), (-32768, 32767, -1), (65537, -65537, 131074))
    for size, position, resident in itertools.product(
        (
            -2147483648,
            -65536,
            -257,
            -256,
            -1,
            0,
            1,
            16,
            31,
            32,
            255,
            256,
            257,
            511,
            512,
            4096,
        ),
        positions,
        (-1, 4),
    ):
        expected = cache_state(
            machines, ((0, 0, 3), (2, 3, 1)), (-32768, 32767, -117), resident
        )
        events = expect_cache(expected, 1, 4, size, position)
        run(machines, expected, CACHE, (size, *position), 1, events)
        checked += 1

    # Plans are specified independently of the allocator's two search loops.
    layouts = (
        # One page at the end, then a request too large for that same gap.
        (((0, 0, 1359),), 255, (), 1359, 1),
        (((0, 0, 1359),), 256, (), None, 0x6000),
        # The full page cache has a free model slot, but no storage.
        (((0, 0, 1360),), 512, (), None, 0x6000),
        # The first scan overshoots a usable gap. Compaction makes it reachable.
        (((0, 0, 1), (1, 2, 1), (2, 6, 1354)), 512, ((1, 1),), 2, 3),
        # Overlapping move, followed by an allocation before another block.
        (((0, 0, 1350), (1, 1351, 2), (2, 1355, 5)), 512, ((1, 1350),), 1352, 3),
        # Three moves merge small holes; the final block stays in place.
        (
            ((0, 0, 1348), (1, 1349, 2), (2, 1352, 2), (3, 1355, 2), (4, 1359, 1)),
            768,
            ((1, 1348), (2, 1350), (3, 1352)),
            1354,
            5,
        ),
        # Compaction leaves a sufficient trailing gap, but returns failure.
        (((0, 0, 1356), (1, 1357, 2)), 256, ((1, 1356),), None, 0x6000),
    )
    for blocks, size, moves, page, result in layouts:
        expected = cache_state(machines, blocks, (17, -33, 91), 4)
        events = []
        for slot, destination in moves:
            events += expect_move(expected, slot, destination)
        if page is not None:
            events += expect_cache(expected, result, page, size, positions[1])
        run(machines, expected, CACHE, (size, *positions[1]), result, events)
        checked += 1
        if moves and page is None:
            # Retrying the failed call consumes the gap left by its own move.
            events = expect_cache(expected, 2, 1358, size, positions[1])
            run(machines, expected, CACHE, (size, *positions[1]), 2, events)
            checked += 1
            # The matching release restores the two pages; the slot is reusable.
            half(expected, PAGES + 1358 * 2, -1)
            half(expected, PAGES + 1359 * 2, -1)
            patch(expected, REGION + 2 * 184 + 180, struct.pack("<2h", -1, 0))
            run(machines, expected, RELEASE, (2,), 0x4000)
            events = expect_cache(expected, 2, 1358, size, positions[2])
            run(machines, expected, CACHE, (size, *positions[2]), 2, events)
            checked += 2

    for size in (0, -1, 2147483647):
        expected = cache_state(
            machines, tuple((slot, slot, 1) for slot in range(128)), (0, 0, 0), 0
        )
        run(machines, expected, CACHE, (size, 0, 0, 0), 0x5000)
        checked += 1
    return checked


def animation(expected, record, values=None):
    payload = record + 12
    if values is None:
        xs = (408, 408, 400, 408, 400, 408, 408, 400)
        ys, rectangle = (0, 32, 32, 0, 32, 32, 0, 32), (8, 32, 400, 0)
    else:
        xs, ys = (944,) * 8, tuple(values[1 + i] for i in FRAME_ORDER)
        rectangle = (16, 1, 944, values[0])
    patch(expected, payload, struct.pack("<20h", *xs, *ys, *rectangle))
    patch(expected, payload + 40, INTERVALS + b"\x08")


def check_animations(machines):
    checked = 0
    for index, initial, target, mutation in itertools.product(
        (-1, 0, 23, 65537), (0, 61, 62), (-32768, -1, 17, 32767), (False, True)
    ):
        expected, active = prepare(machines, initial, (0, 0, 0, 0), 1)
        table = ANIMATION_TABLE + short(index) * 8
        original = (target, 113, -17, 32767)
        changed = (-33, -32768, 0, 91)
        expected[table - 8] = bytearray(
            b"\x69" * 8 + struct.pack("<4h", *original) + b"\x96" * 8
        )
        for machine in machines:
            put(machine, table - 8, bytes(expected[table - 8]))
            machine.animation_calls = 0
            machine.animation_mutation = (table, changed) if mutation else None
        events = []
        if target != -1:
            events.append(("create_animation",))
            first = construct(expected, active, 1, 4, events)
            animation(expected, first)
            # Intervals are assigned only after the second allocation.
            patch(expected, first + 52, bytes(8))
            events.append(("create_animation",))
            if mutation:
                patch(expected, table, struct.pack("<4h", *changed))
            second = construct(expected, active, 1, 4, events)
            animation(expected, second, changed if mutation else original)
            patch(expected, first + 52, INTERVALS)
        run(machines, expected, ANIMATIONS, (index,), events=events)
        checked += 1
    return checked


def check_animation_cycle(machines):
    expected, active = prepare(machines, 0, (0, 0, 0, 0), 1)
    expected[ANIMATION_TABLE] = bytearray(struct.pack("<4h", 113, 115, 117, 119))
    for machine in machines:
        put(machine, ANIMATION_TABLE, bytes(expected[ANIMATION_TABLE]))
        machine.animation_calls = 0
        machine.animation_mutation = None
    events = [("create_animation",)]
    first = construct(expected, active, 1, 4, events)
    animation(expected, first)
    patch(expected, first + 52, bytes(8))
    events.append(("create_animation",))
    second = construct(expected, active, 1, 4, events)
    animation(expected, second, (113, 115, 117, 119))
    patch(expected, first + 52, INTERVALS)
    run(machines, expected, ANIMATIONS, (0,), events=events)
    expected.update(packet_setup(machines))
    for _ in range(50):
        for record in (first, second):
            events, trap = update(expected, ANIMATE, record)
            if trap:
                raise ValueError("map texture animation unexpectedly traps")
            run(machines, expected, ANIMATE, (record,), events=events)
    for machine in machines:
        if read(machine, first + 62, "<2B") != read(machine, second + 62, "<2B"):
            raise ValueError("map texture and palette animation phases diverged")
    return 100


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before map model checks")
    machines = [MapModelMachine(original), MapModelMachine(rebuilt)]
    models = check_models(machines)
    storage = check_storage(machines)
    release = check_release(machines)
    cache = check_cache(machines)
    animations = check_animations(machines)
    ticks = check_animation_cycle(machines)
    print(
        f"Map models: {models} setup/rebase, {storage} storage-reset, {release} release, {cache} cache allocation/compaction/retry and {animations} animation construction cases, plus {ticks} animation ticks pass"
    )


if __name__ == "__main__":
    main()
