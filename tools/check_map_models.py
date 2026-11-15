#!/usr/bin/env python3
"""Check streamed map-model setup/rebasing, storage, release and animations.

Uses the existing model, pool, ABI and texture-packet instruction fixtures. SDK
coordinates, rotations, memset and animation packets execute. Owned state is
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
from check_geometry import ROOT, short
from check_gpu_packets import GET_WORK, SET_WORK, PacketMachine
from check_gpu_packets import setup as packet_setup
from check_graphics import put
from check_models import IDENTITY, IDENTITY_MATRIX, INIT_PART, UPDATE
from check_sprite_spawns import half
from check_texture_effects import ANIMATE, MOVE, TextureMachine, update
from check_water_effects import WaterMachine, construct, prepare

INIT, REBASE, RELEASE, STORAGE, ANIMATIONS = (
    0x80047544,
    0x80047630,
    0x80047E70,
    0x80047F58,
    0x8004814C,
)
CREATE_ANIMATION, ANIMATION_TABLE = 0x8003C110, 0x80083B30
SLOTS_POINTER, SCRATCH_POINTER, CELLS_POINTER, DATA_POINTER, RESIDENT = (
    0x8008EB40,
    0x8008EB4C,
    0x8008EB50,
    0x8008EB5C,
    0x8008E938,
)
PAGES, REGION, REGION_SIZE = 0x800C5678, 0x800DD000, 0x64000
MODEL, HEADER, SLOTS = 0x80150008, 0x80160008, 0x80170008
FRAME_ORDER = (0, 2, 1, 0, 1, 2, 0, 1)
INTERVALS = bytes((3, 1, 2, 4, 3, 1, 2, 1))


class MapModelMachine(WaterMachine):
    def __init__(self, image):
        super().__init__(image)
        self.animation_calls = 0
        self.animation_mutation = None
        for entry in (INIT_PART, UPDATE, CREATE_ANIMATION):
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
            instruction_limit=2500000 if address == STORAGE else 100000,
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
        model = bytearray(180)
        struct.pack_into("<I", model, 0, HEADER)
        for offset in (4, 92):
            model[offset + 4 : offset + 36] = IDENTITY_MATRIX
            struct.pack_into("<h", model, offset + 86, -1)
        struct.pack_into("<I", model, 4 + 76, MODEL + 92)
        struct.pack_into("<I", model, 92 + 72, MODEL + 4)
        struct.pack_into("<3i", model, 92 + 24, *position)
        struct.pack_into("<h", model, 90, position[1])
        if entry == REBASE:
            struct.pack_into("<3i", model, 28, *initial_translation)
        patch(expected, MODEL, bytes(model))
        half(expected, HEADER + 4, flags | 0x8000)
        delta = HEADER - (previous if entry == REBASE else 0)
        word(expected, HEADER + 12, 0xFFFFF123 + delta)
        word(expected, HEADER + 28, 0x7FFFFFED + delta)
        events = [
            ("clear", MODEL, 0, 180),
            ("init_part", 0, MODEL + 4),
            ("update_part", MODEL + 4, (0, 0, 0), (0, 0, 0, 0)),
            ("init_part", MODEL + 4, MODEL + 92),
            ("update_part", MODEL + 92, (0, 0, 0), (0, 0, 0, -1)),
            ("update_part", MODEL + 92, position, (0, 0, 0, -1)),
        ]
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
    animations = check_animations(machines)
    ticks = check_animation_cycle(machines)
    print(
        f"Map models: {models} setup/rebase, {storage} storage-reset, {release} release and {animations} animation construction cases, plus {ticks} animation ticks pass"
    )


if __name__ == "__main__":
    main()
