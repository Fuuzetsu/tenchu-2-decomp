#!/usr/bin/env python3
"""Check ambient ripple/impact wrappers with real pool, RNG and particle emitters.

Uses the existing bounded SDK normalization oracle. Terrain height/material is
an explicit supplied boundary. Owned state checks do not establish ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_blood_spawns import (
    MAIN_SYMBOLS as BLOOD_SYMBOLS,
    NORMAL_INPUT,
    NORMAL_OUTPUT,
    BloodSpawnMachine,
    impact,
    run,
    setup as setup_blood,
)
from check_effect_pool import patch, word
from check_geometry import ROOT, signed
from check_graphics import put
from check_map_effects import PLAYER, VIEW
from check_sprite_spawns import half, random15
from check_surface_effects import NODE
from check_water_effects import POSITION, peek, ripple

RIPPLE, IMPACT, NORMAL = 0x80047208, 0x80047334, 0x8006FDF0
ACTOR = 0x80170000
RIPPLE_POSITION, IMPACT_POSITION, DIRECTION = 0x801FEFE0, 0x801FEFD8, 0x801FEFE8
MAIN_SYMBOLS = {
    **BLOOD_SYMBOLS,
    "SpawnAmbientWaterRipple": RIPPLE,
    "SpawnAmbientImpact": IMPACT,
    "VectorNormal": NORMAL,
    "PlayerActor": PLAYER,
    "CameraReferenceView": VIEW,
}


def mutation_targets(symbols):
    view = symbols["CameraReferenceView"]
    return ((POSITION, 11), (POSITION + 8, -13), (view + 12, 17), (view + 20, -19))


class AmbientMachine(BloodSpawnMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.height = 0
        self.current_node = NODE
        self.mutate_random = 0
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE,
            self.observe_normal,
            begin=symbols["VectorNormal"],
            end=symbols["VectorNormal"],
        )

    def observe_normal(self, cpu, address, size, data):
        source = cpu.reg_read(mips.UC_MIPS_REG_A0)
        if source != cpu.reg_read(mips.UC_MIPS_REG_A1):
            raise ValueError("ambient normalization is no longer in place")
        self.events.append(("normal32", read(self, source, "<3i")))

    def on_random(self, cpu, address, size, data):
        super().on_random(cpu, address, size, data)
        if self.mutate_random:
            self.mutate_random -= 1
            for target, delta in mutation_targets(self.symbols):
                put(
                    self,
                    target,
                    struct.pack("<i", signed(read(self, target, "<i")[0] + delta)),
                )

    def boundary(self, cpu, address, size, data):
        address = self.blood_entries.get(
            address,
            self.surface_entries.get(address, self.point_entries.get(address, address)),
        )
        if address != self.symbols["GetTerrainHeight"]:
            return super().boundary(cpu, address, size, data)
        args = tuple(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4))
        self.events.append(("height", *args))
        put(
            self,
            self.symbols["TerrainCurrentNode"],
            struct.pack("<I", self.current_node),
        )
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.height & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def integer(expected, address):
    return struct.unpack("<i", peek(expected, address, 4))[0]


def setup(machines, initial, seed, mutations, symbols=MAIN_SYMBOLS):
    expected, active = setup_blood(machines, initial, seed, symbols=symbols)
    for base, size in (
        (ACTOR - 8, 0x178),
        (symbols["PlayerActor"] - 8, 20),
        (symbols["CameraReferenceView"] - 8, 48),
    ):
        expected[base] = bytearray((i * 19 + 61) & 255 for i in range(size))
    word(expected, symbols["PlayerActor"], ACTOR)
    word(expected, ACTOR + 0x2C, POSITION)
    patch(
        expected,
        POSITION,
        struct.pack("<4i", 0x7FFFFFF0, -0x7FFFFFF0, -0x7FFFFFF0, -193),
    )
    patch(
        expected,
        symbols["CameraReferenceView"],
        struct.pack("<6i", -0x7FFFFFF0, 300, 0x7FFFFFF0, 99999, -700, -99999),
    )
    for machine in machines:
        machine.mutate_random = mutations
        for base, data in expected.items():
            put(machine, base, bytes(data))
    return expected, active


def root_random(expected, events, remaining, symbols=MAIN_SYMBOLS):
    value = random15(expected, events, symbols=symbols)
    if remaining[0]:
        remaining[0] -= 1
        for target, delta in mutation_targets(symbols):
            word(expected, target, integer(expected, target) + delta)
    return value


def check_ripples(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for initial, seed, height, material, mutations in itertools.product(
        (0, 62),
        (0, 1, 2, 0xFFFFFFFF),
        (-2147483648, -2147483647, 0, 2147483647),
        (0, 0x200, 0x300, 0x8200, 0xFFFF),
        (0, 2),
    ):
        expected, active = setup(machines, initial, seed, mutations, symbols=symbols)
        events, remaining = [], [mutations]
        position = list(struct.unpack("<4i", peek(expected, POSITION, 16)))
        position[1] = signed(position[1] - 4096)
        if root_random(expected, events, remaining, symbols=symbols) & 3:
            for axis in (0, 2):
                value = root_random(expected, events, remaining, symbols=symbols) & 4095
                delta = signed(
                    integer(expected, symbols["CameraReferenceView"] + 12 + axis * 4)
                    - integer(expected, symbols["CameraReferenceView"] + axis * 4)
                )
                position[axis] = signed(position[axis] - 2048 + signed(delta + value))
        events.append(("height", *position[:3], 0))
        node = 0 if height == -2147483648 else NODE + 16
        half(expected, NODE + 16 + 12, material)
        for machine in machines:
            put(machine, NODE + 16 + 12, struct.pack("<H", material))
            machine.height, machine.current_node = height, node
        word(expected, symbols["TerrainCurrentNode"], node)
        if height != -2147483648 and material & 0xF00 == 0x200:
            position[1] = height
            speed = (
                root_random(expected, events, remaining, symbols=symbols) & 15
            ) + 20
            expected[RIPPLE_POSITION] = bytearray(struct.pack("<4i", *position))
            ripple(expected, active, RIPPLE_POSITION, speed, events, symbols=symbols)
        else:
            expected[RIPPLE_POSITION] = bytearray(struct.pack("<4i", *position))
        run(machines, expected, symbols["SpawnAmbientWaterRipple"], (), events)
        count += 1
    return count


def check_impacts(machines, math_machine, symbols=MAIN_SYMBOLS):
    count = 0
    for initial, seed, mutations in itertools.product(
        (0, 61, 62), (0, 1, 2, 3, 0x7FFFFFFF, 0xFFFFFFFF), (0, 2)
    ):
        expected, active = setup(machines, initial, seed, mutations, symbols=symbols)
        events, remaining = [], [mutations]
        position = list(struct.unpack("<4i", peek(expected, POSITION, 16)))
        for axis in (0, 2):
            position[axis] = signed(
                position[axis]
                + (root_random(expected, events, remaining, symbols=symbols) & 4095)
                - 2048
            )
        position[1] = signed(position[1] - 4096)
        direction = (
            signed(position[0] - integer(expected, POSITION)),
            2048,
            signed(position[2] - integer(expected, POSITION + 8)),
        )
        events.append(("normal32", direction))
        put(math_machine, NORMAL_INPUT, struct.pack("<3i", *direction))
        math_machine.call(symbols["VectorNormal"], NORMAL_INPUT, NORMAL_OUTPUT)
        normal = read(math_machine, NORMAL_OUTPUT, "<3i")
        expected[IMPACT_POSITION] = bytearray(struct.pack("<4i", *position))
        expected[DIRECTION] = bytearray(
            struct.pack("<3i", normal[0] >> 2, normal[1], normal[2] >> 2)
        )
        payload = impact(
            expected,
            active,
            IMPACT_POSITION,
            DIRECTION,
            symbols["SpawnDirectionalBlood"],
            0x3070,
            1,
            events,
            math_machine,
            symbols=symbols,
        )
        half(expected, payload + 0xDE, 120)
        run(machines, expected, symbols["SpawnAmbientImpact"], (), events)
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before ambient checks")
    machines = [AmbientMachine(original), AmbientMachine(rebuilt)]
    ripples = check_ripples(machines)
    impacts = check_impacts(machines, BloodSpawnMachine(original))
    print(
        f"Ambient effects: {ripples} ripple/terrain cases and {impacts} normalized-impact cases pass with actual emitters, pool and RNG"
    )


if __name__ == "__main__":
    main()
