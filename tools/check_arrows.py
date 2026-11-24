#!/usr/bin/env python3
"""Check ordinary arrows, cached-bone embedding and complete embedded lifetimes.

Real item/collision ownership, SDK math and coordinate composition execute with
the existing bounded GTE model. Owned motion and presentation are boundaries;
private ranged records also run actual terrain and ballistic motion. Captured
collision-disable behavior is checked separately from the real helper.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_idle import next_random
from check_actor_physics import MAP, load_map
from check_actor_setup import read
from check_blade_control import PARTS, ExpectedFlight, prepare as flight_state
from check_caltrops import CaltropMachine
from check_caltrops import MAIN_SYMBOLS as FLIGHT_SYMBOLS
from check_effect_pool import patch, run, verify, word
from check_explosives import CODE, recorded_cues, step as explosive_step
from check_fire_arrows import (
    ExpectedFireArrow,
    arrow_state as fire_arrow_state,
)
from check_fragment_effects import multiply
from check_geometry import ROOT, SQRT, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_pool import ACTOR, POOL, POSITION
from check_models import IDENTITY_MATRIX
from check_pickup_control import ACTOR_B
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_trial_surfaces import extend_region
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL, EMBEDDED = 0x8005C304, 0x8005C658, 0x8005CA54
TRANSPOSE, COMPOSE, CLAMP = 0x80070450, 0x80072F90, 0x8002F604
VARIANTS = ((0x8005C27C, 0x505A), (0x8005C2C0, 0x1056))
MAIN_SYMBOLS = {
    **FLIGHT_SYMBOLS,
    "SpawnArrow": LAUNCH,
    "ControlArrow": CONTROL,
    "ControlEmbeddedArrow": EMBEDDED,
    "SpawnPoisonArrow": VARIANTS[0][0],
    "SpawnNonWeaponArrow": VARIANTS[1][0],
    "TransposeMatrix": TRANSPOSE,
    "GsMulCoord2": COMPOSE,
    "ClampInt": CLAMP,
    "SquareRoot0": SQRT,
}


class ArrowMachine(CaltropMachine):
    def __init__(
        self, image, codes=(), *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()
    ):
        super().__init__(image, codes, symbols=symbols, gp=gp, sources=sources)
        self.capture_removal = False
        for name in (
            "SpawnArrow",
            "ControlArrow",
            "ControlEmbeddedArrow",
            "TransposeMatrix",
            "GsMulCoord2",
            "ClampInt",
            "SquareRoot0",
            "SpawnPoisonArrow",
            "SpawnNonWeaponArrow",
        ):
            entry = self.redirects.get(symbols[name], symbols[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE,
            self.cop2,
            begin=symbols["GsMulCoord2"] + 0x80,
            end=symbols["GsMulCoord2"] + 0x2E8,
        )

    def cop2(self, cpu, address, size, data):
        instruction = read(self, address, "<I")[0]
        if instruction not in (0x4A41E012, 0x4A49E012):
            return super().cop2(cpu, address, size, data)
        # SDK long-vector rotation splits components at bit 15, then uses
        # MVMVA with IR inputs, no translation and sf=0 followed by sf=1.
        matrix = [
            short(value >> shift) for value in self.gte_control[:5] for shift in (0, 16)
        ][:9]
        vector = [short(self.gte_data[i]) for i in (9, 10, 11)]
        shift = 12 if instruction & 0x80000 else 0
        for axis in range(3):
            value = signed(
                sum(matrix[axis * 3 + j] * vector[j] for j in range(3)) >> shift
            )
            self.gte_data[25 + axis] = value
            self.gte_data[9 + axis] = max(-32768, min(32767, value))
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        symbols = self.symbols
        if entry in (
            symbols["SpawnArrow"],
            symbols["ControlArrow"],
            symbols["ControlEmbeddedArrow"],
            symbols["SpawnPoisonArrow"],
            symbols["SpawnNonWeaponArrow"],
        ):
            return
        if (
            entry == symbols["SetModelPartCollision"]
            and self.capture_removal
            and cpu.reg_read(mips.UC_MIPS_REG_A1) == 0
        ):
            part = cpu.reg_read(mips.UC_MIPS_REG_A0)
            index = read(self, part + 86, "<h")[0]
            self.events.append(("collision", part, 0))
            self.indices["collision"] += 1
            own = symbols["ActorCollisions"] + index * 48
            put(
                self, own + 26, struct.pack("<H", read(self, own + 26, "<H")[0] | 0x400)
            )
            # The existing CPU recorder keeps the disabled collision index.
            # Use its boundary only for the captured comparison, then run the real helper.
            cpu.reg_write(mips.UC_MIPS_REG_V0, index)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
            return
        if entry not in (
            symbols["TransposeMatrix"],
            symbols["GsMulCoord2"],
            symbols["ClampInt"],
            symbols["SquareRoot0"],
        ):
            return super().boundary(cpu, address, size, data)
        a, b, c = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if entry == symbols["TransposeMatrix"]:
            event = ("transpose", a, get(self, a, 18))
        elif entry == symbols["GsMulCoord2"]:
            # TransposeMatrix leaves stack translation uninitialized. The
            # caller overwrites all composed translations before using them.
            event = ("compose", get(self, a, 18), b, get(self, b, 32))
        elif entry == symbols["SquareRoot0"]:
            event = ("sqrt", signed(a))
        else:
            event = ("clamp", signed(a), signed(b), signed(c))
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)


class ExpectedArrow(ExpectedFlight):
    basis = ExpectedFireArrow.basis

    def random(self):
        self.emit("random", self.read(self.symbols["RandomSeed"], "<I"))
        seed, value = next_random(self.read(self.symbols["RandomSeed"], "<I"))
        word(self.state, self.symbols["RandomSeed"], seed)
        return value

    def sqrt(self, value):
        value = signed(value)
        self.emit("sqrt", value)
        return self.math.call(self.symbols["SquareRoot0"], value)

    def launch(self):
        slot = self.allocate()
        fire = self.fire_variant and self.read(self.source + 12) == -2147483648
        half(self.state, slot, 9 if fire else 22)
        half(self.state, slot + 2, 7 if fire else 16)
        self.register(slot)
        patch(self.state, slot + 40, peek(self.state, self.origin, 16))
        velocity = self.normal(struct.unpack("<3i", peek(self.state, self.source, 12)))
        patch(self.state, slot + 104, struct.pack("<3i", *velocity))
        word(self.state, slot + 136, 400)
        word(self.state, slot + 128, 0)
        word(self.state, slot + 116, 4)
        for axis in range(3):
            at = slot + 104 + axis * 4
            word(self.state, at, signed(self.read(at) * 400) >> 12)
        distance = self.read(self.source + 12)
        if distance < 0:
            word(self.state, slot + 108, self.read(slot + 108) - 100)
        elif distance > 2048:
            random = self.random()
            word(
                self.state,
                self.source + 12,
                self.read(self.source + 12) - (random & 8191),
            )
            speed = self.sqrt(
                signed(self.read(slot + 104) ** 2 + self.read(slot + 112) ** 2)
            )
            if speed:
                drop = signed((self.read(self.source + 12) - 2000) << 4) >> 3
                word(
                    self.state, slot + 108, self.read(slot + 108) - divide(drop, speed)
                )
        velocity = struct.unpack("<3i", peek(self.state, slot + 104, 12))
        backward = self.normal(tuple(signed(-value) for value in velocity))
        self.basis(
            slot, backward, struct.unpack("<3i", peek(self.state, slot + 104, 12))
        )
        half(self.state, slot + 102, -1)
        own = self.symbols["ActorCollisions"] + self.collision(slot + 16, 1) * 48
        patch(self.state, own + 28, struct.pack("<3h", 400, 200, 400))
        word(self.state, own + 36, 0)
        half(
            self.state,
            own + 26,
            0x5049
            if self.fire_variant and self.read(self.source + 12) == -2147483648
            else 0x5056,
        )
        return slot + 8

    def embed(self, index, along, backward):
        self.sound(50)
        parent = self.read(self.symbols["ActorCollisions"] + index * 48, "<I")
        word(self.state, POOL + 88, parent)
        self.emit("transpose", parent + 36, peek(self.state, parent + 36, 18))
        matrix = struct.unpack("<9h", peek(self.state, parent + 36, 18))
        inverse = struct.pack(
            "<9h", *(matrix[j * 3 + i] for i in range(3) for j in range(3))
        )
        y = self.read(POOL + 44)
        for column, vector in ((0, along), (2, backward)):
            for row, value in enumerate(vector):
                half(self.state, POOL + 20 + (row * 3 + column) * 2, -value)
        self.emit("compose", inverse, POOL + 20, peek(self.state, POOL + 20, 32))
        patch(
            self.state,
            POOL + 20,
            multiply(inverse + bytes(14), peek(self.state, POOL + 20, 32))[:20],
        )
        word(self.state, POOL + 40, 0)
        relative = signed(y - self.read(self.read(POOL + 88, "<I") + 60))
        self.emit("clamp", -512, 512, relative)
        height = (
            -512
            if signed(relative + 512) <= 0
            else 512
            if signed(512 - relative) <= 0
            else relative
        )
        word(self.state, POOL + 44, height)
        word(self.state, POOL + 48, -200)
        own = self.symbols["ActorCollisions"] + self.read(POOL + 102, "<h") * 48
        half(self.state, own + 26, self.read(own + 26, "<H") & 0xBFFF)
        self.collision(POOL + 16, 0)
        half(self.state, POOL + 2, 17)
        half(self.state, POOL + 122, 2048)
        word(self.state, POOL + 8, 0)

    def control(self, result):
        self.emit("motion", peek(self.state, POOL + 8, 140))
        if result < 0:
            self.collision(POOL + 16, 0)
            self.remove(POOL)
            return
        if result or not self.read(POOL + 136):
            self.sound(48)
            own = self.symbols["ActorCollisions"] + self.read(POOL + 102, "<h") * 48
            half(self.state, own + 26, self.read(own + 26, "<H") & 0xBFBF)
            self.collision(POOL + 16, 0)
            half(self.state, POOL + 2, 17)
            word(self.state, POOL + 8, 0)
            word(self.state, POOL + 16, 0)
            self.emit("draw", peek(self.state, POOL, 148))
            return
        backward = [signed(-x) for x in self.normal(self.velocity())]
        up = (
            (0, 0, signed(-backward[1]))
            if backward[0] == backward[2] == 0
            else (0, -4096, 0)
        )
        along = self.normal(self.cross(up, backward))
        up = self.normal(self.cross(backward, along))
        for column, vector in enumerate((along, up, backward)):
            for row, value in enumerate(vector):
                half(self.state, POOL + 20 + (row * 3 + column) * 2, value)
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))
        own = self.symbols["ActorCollisions"] + self.read(POOL + 102, "<h") * 48
        if self.read(own + 16):
            self.query(True)
            while (index := self.query()) >= 0:
                flags = self.read(
                    self.symbols["ActorCollisions"] + index * 48 + 26, "<H"
                )
                if flags & 0x2000:
                    self.embed(index, along, backward)
                elif flags & 0x4000:
                    if (
                        flags & 0x40 and self.read(POOL + 102, "<h") < index
                    ) or not flags & 0x1000:
                        along = self.xyz()
                        self.emit("impact", along, self.velocity())
                        self.sound(31)
                    self.collision(POOL + 16, 0)
                    self.remove(POOL)
                elif not flags & 0x200:
                    word(self.state, POOL + 136, 0)

    def embedded(self):
        age = self.read(POOL + 8)
        word(self.state, POOL + 8, age + 1)
        if age > 150:
            self.remove(POOL)
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))


def prepare(
    machines,
    math,
    *,
    origin=None,
    source=POSITION,
    launch=False,
    parent_rotation=None,
    parent_y=111,
    direction=(1200, -2400, 3600),
    distance=5000,
    seed=0,
    ticks=0,
    speed=300,
    wet=False,
    result=0,
    velocity=(123, -57, -234),
    contacts=(),
    position=(111, -222, 333),
    height=1000,
    material=0,
    changes=None,
    symbols=MAIN_SYMBOLS,
    fire_variant=True,
):
    origin = symbols["ModelWorldPoint"] if origin is None else origin
    prior = flight_state(
        (),
        math,
        speed=speed,
        gravity=4,
        result=result,
        contacts=contacts,
        velocity=velocity,
        position=position,
        symbols=symbols,
    )
    state = prior.state
    extend_region((), state, symbols["ModelWorldPoint"] - 8, 32)
    expected = ExpectedArrow(state, math, changes, symbols)
    expected.height, expected.material = height, material
    expected.source, expected.origin, expected.fire_variant = (
        source,
        origin,
        fire_variant,
    )
    word(state, symbols["RandomSeed"], seed)
    if launch:
        expected.reset()
        half(state, symbols["ActorCollisionCount"], 0)
        patch(state, source, struct.pack("<4i", *direction, distance))
    else:
        word(state, POOL + 8, ticks)
        word(state, POOL + 12, int(wet))
        patch(
            state,
            symbols["ActorCollisions"] + 48 + 28,
            struct.pack("<3h", 400, 200, 400),
        )
    expected.events.clear()
    expected.indices.clear()
    patch(state, origin, struct.pack("<4i", 111, -222, 333, -444))
    for index in range(64):
        part = PARTS + index * 88
        patch(state, part + 36, IDENTITY_MATRIX)
        if parent_rotation:
            patch(state, part + 36, struct.pack("<9h", *parent_rotation))
        patch(state, part + 56, struct.pack("<3i", 1234, parent_y, -5678))
    if not launch:
        half(state, POOL, 22)
        half(state, POOL + 2, 16)
        word(state, POOL + 88, 0)
        word(state, POOL + 128, 0)
        half(state, symbols["ActorCollisions"] + 48 + 26, 0x5056)
        word(state, symbols["ActorCollisions"] + 48 + 36, 0)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.terrain_replies = ((expected.height, expected.material),)
        machine.mutations = changes or {}
        machine.real_motion = machine.capture_removal = False
        machine.motion_result = result
        machine.normal_address = None
        machine.indices.clear()
    return expected


def step(machines, expected, entry, result=0):
    symbols = expected.symbols
    if entry == symbols["ControlEmbeddedArrow"]:
        expected.events.clear()
        expected.indices.clear()
        expected.embedded()
        for machine in machines:
            machine.indices.clear()
        run(machines, expected.state, entry, (POOL,), None, expected.events)
        return False
    return explosive_step(
        machines,
        expected,
        entry,
        result,
        launch_entry=symbols["SpawnArrow"],
        launch_args=(expected.origin, expected.source),
    )


def observe_variant_return(cpu, address, size, machine):
    event = ("variant_return", cpu.reg_read(mips.UC_MIPS_REG_V0))
    index = machine.indices[event[0]]
    machine.events.append(event)
    machine.indices[event[0]] += 1
    for target, contents in machine.mutations.get((event[0], index), ()):
        put(machine, target, contents)


def install_variant_checks(machines, variants):
    for machine in machines:
        for entry, _ in variants:
            at = machine.redirects.get(entry, machine.routes.get(entry, entry)) + 16
            machine.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                observe_variant_return,
                user_data=machine,
                begin=at,
                end=at,
            )


def variant_step(machines, expected, entry, flags):
    symbols = expected.symbols
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
        machine.normal_address = None
    args = (expected.origin, expected.source)
    try:
        result = expected.launch()
        expected.emit("variant_return", result)
        own = symbols["ActorCollisions"] + expected.read(result + 94, "<h") * 48
        half(expected.state, own + 26, flags)
    except unicorn.UcError as fault:
        if fault.errno != unicorn.UC_ERR_EXCEPTION:
            raise
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(entry, *args)
            except unicorn.UcError as actual:
                if (
                    actual.errno != fault.errno
                    or machine.normal_address != expected.math.normal_address
                ):
                    raise ValueError(
                        "projectile variant changed its SDK trap"
                    ) from actual
            else:
                raise ValueError("projectile variant stopped trapping")
            if machine.events != expected.events:
                raise ValueError("projectile variant changed pre-trap calls")
        verify(machines, expected.state)
        return True
    run(machines, expected.state, entry, args, result, expected.events)
    return False


def variant_cases(machines, math, prepare_variant, variants, symbols=MAIN_SYMBOLS):
    cases = [
        dict(direction=direction, distance=distance)
        for direction, distance in itertools.product(
            (
                (0, 0, 0),
                (0, 4096, 0),
                (1200, -2400, 3600),
                (2147483647, -2147483648, 2147483647),
            ),
            (-2147483648, -1, 0, 2049, 2147483647),
        )
    ]
    cases += [
        dict(source=source, origin=origin)
        for source, origin in (
            (symbols["ModelWorldPoint"], symbols["ModelWorldPoint"]),
            (POOL + 40, symbols["ModelWorldPoint"]),
            (POOL + 104, symbols["ModelWorldPoint"]),
            (POSITION, POSITION),
            (POSITION, POOL + 40),
            (POSITION, POOL + 104),
        )
    ]
    cases += [
        dict(
            changes={
                ("variant_return", 0): [
                    (POOL + 102, struct.pack("<h", index)),
                    (
                        symbols["ActorCollisions"] + index * 48 + 26,
                        struct.pack("<H", 0xFFFF),
                    ),
                ]
            }
        )
        for index in (-1, 0, 1, 63)
    ]
    traps = 0
    for entry, flags in variants:
        for case in cases:
            expected = prepare_variant(machines, math, launch=True, **case)
            traps += variant_step(machines, expected, entry, flags)
    return len(cases) * len(variants), traps


def checks(machines, math, symbols=MAIN_SYMBOLS, *, fire_variant=True):
    counts, traps = [0, 0, 0], 0
    for distance, direction in itertools.product(
        (-2147483648, -1, 0, 2048, 2049, 5000, 134217728, 2147483647),
        ((0, 0, 0), (0, 4096, 0), (1200, -2400, 3600), (-32768, 0, -32768)),
    ):
        expected = prepare(
            machines,
            math,
            symbols=symbols,
            fire_variant=fire_variant,
            launch=True,
            distance=distance,
            direction=direction,
        )
        traps += step(machines, expected, symbols["SpawnArrow"])
        counts[0] += 1
    for source, origin in (
        (symbols["ModelWorldPoint"], symbols["ModelWorldPoint"]),
        (POOL + 40, symbols["ModelWorldPoint"]),
        (POOL + 104, symbols["ModelWorldPoint"]),
        (POSITION, POSITION),
        (POSITION, POOL + 40),
        (POSITION, POOL + 104),
    ):
        expected = prepare(
            machines,
            math,
            symbols=symbols,
            fire_variant=fire_variant,
            launch=True,
            source=source,
            origin=origin,
        )
        traps += step(machines, expected, symbols["SpawnArrow"])
        counts[0] += 1
    for result, speed, wet, velocity in itertools.product(
        (-1, 0, 1),
        (0, 1, 400),
        (False, True),
        ((0, 0, 0), (0, -400, 0), (123, -57, -234)),
    ):
        expected = prepare(
            machines,
            math,
            symbols=symbols,
            fire_variant=fire_variant,
            result=result,
            speed=speed,
            wet=wet,
            velocity=velocity,
        )
        traps += step(machines, expected, symbols["ControlArrow"], result)
        counts[1] += 1
    for flags, index in itertools.product(
        (
            0,
            0x40,
            0x100,
            0x200,
            0x1000,
            0x1200,
            0x2000,
            0x4000,
            0x4040,
            0x5000,
            0x5040,
            0xFFFF,
        ),
        (0, 2),
    ):
        expected = prepare(
            machines,
            math,
            symbols=symbols,
            fire_variant=fire_variant,
            contacts=((index, flags, ACTOR), (3, 0x2000, ACTOR_B)),
        )
        traps += step(machines, expected, symbols["ControlArrow"])
        counts[1] += 1
    for rotation, parent_y in itertools.product(
        (
            (4096, 0, 0, 0, 4096, 0, 0, 0, 4096),
            (0, 0, 4096, 0, 4096, 0, -4096, 0, 0),
            (32767, -32768, 1, -32768, 32767, -1, 11, -13, 32767),
        ),
        (-2147483648, -735, -734, -733, -222, 289, 290, 291, 2147483647),
    ):
        expected = prepare(
            machines,
            math,
            symbols=symbols,
            fire_variant=fire_variant,
            parent_rotation=rotation,
            parent_y=parent_y,
            contacts=((2, 0x2000, ACTOR_B),),
        )
        # Different stale stack contents must not escape the overwritten
        # translation result of TransposeMatrix/GsMulCoord2.
        for i, machine in enumerate(machines):
            put(machine, 0x801FE000, bytes([0x31 + i * 29]) * 0x1000)
        traps += step(machines, expected, symbols["ControlArrow"])
        counts[1] += 1
    for age in (-2147483648, -1, 0, 149, 150, 151, 152, 2147483647):
        expected = prepare(
            machines, math, symbols=symbols, fire_variant=fire_variant, ticks=age
        )
        half(expected.state, POOL + 2, 17, machines)
        step(machines, expected, symbols["ControlEmbeddedArrow"])
        counts[2] += 1
    for entry, key, changes in (
        (
            symbols["SpawnArrow"],
            "register",
            [(POSITION + 12, struct.pack("<i", -2147483648))],
        ),
        (symbols["SpawnArrow"], "random", [(POSITION + 12, struct.pack("<i", 2049))]),
        (
            symbols["SpawnArrow"],
            "sqrt",
            [(POSITION + 12, struct.pack("<i", 0x7FFFFFFF))],
        ),
        (
            symbols["SpawnArrow"],
            "collision",
            [(POSITION + 12, struct.pack("<i", -2147483648))],
        ),
        (symbols["ControlArrow"], "motion", [(POOL + 136, bytes(4))]),
        (symbols["ControlArrow"], "draw", [(POOL + 44, struct.pack("<i", 1000))]),
        (
            symbols["ControlArrow"],
            "sound",
            [(symbols["ActorCollisions"] + 2 * 48, struct.pack("<I", PARTS + 3 * 88))],
        ),
        (
            symbols["ControlArrow"],
            "transpose",
            [
                (
                    PARTS + 2 * 88 + 36,
                    struct.pack("<9h", 0, 0, 4096, 0, 4096, 0, -4096, 0, 0),
                )
            ],
        ),
        (
            symbols["ControlArrow"],
            "compose",
            [(POOL + 88, struct.pack("<I", PARTS + 3 * 88))],
        ),
        (symbols["ControlArrow"], "clamp", [(POOL + 122, struct.pack("<h", -1))]),
        (
            symbols["ControlEmbeddedArrow"],
            "remove",
            [(POOL + 16, struct.pack("<I", 0x7FFFFFFF))],
        ),
    ):
        expected = prepare(
            machines,
            math,
            symbols=symbols,
            fire_variant=fire_variant,
            launch=entry == symbols["SpawnArrow"],
            ticks=151,
            contacts=((2, 0x2000, ACTOR_B),),
            changes={key: changes},
        )
        traps += step(machines, expected, entry)
        counts[
            (
                symbols["SpawnArrow"],
                symbols["ControlArrow"],
                symbols["ControlEmbeddedArrow"],
            ).index(entry)
        ] += 1
    return counts, traps


def lifecycle(machines, math, symbols=MAIN_SYMBOLS, *, fire_variant=True):
    count = 0
    for ending in ("ground", "body", "stopped"):
        expected = prepare(
            machines,
            math,
            symbols=symbols,
            fire_variant=fire_variant,
            launch=True,
            distance=5000,
        )
        step(machines, expected, symbols["SpawnArrow"])
        count += 1
        for _ in range(12):
            step(machines, expected, symbols["ControlArrow"])
            count += 1
        if ending == "ground":
            step(machines, expected, symbols["ControlArrow"], 1)
        else:
            own = symbols["ActorCollisions"] + expected.read(POOL + 102, "<h") * 48
            word(
                expected.state,
                symbols["ActorCollisions"] + 2 * 48,
                PARTS + 2 * 88,
                machines,
            )
            half(
                expected.state,
                symbols["ActorCollisions"] + 2 * 48 + 26,
                0x2000 if ending == "body" else 0x1000,
                machines,
            )
            word(expected.state, own + 16, 1, machines)
            patch(expected.state, own + 40, struct.pack("<Q", 1 << 2), machines)
            step(machines, expected, symbols["ControlArrow"])
            if ending == "stopped":
                step(machines, expected, symbols["ControlArrow"])
                count += 1
        count += 1
        if expected.read(POOL + 2, "<h") != 17:
            raise ValueError("arrow failed to enter embedded phase")
        for _ in range(152):
            step(machines, expected, symbols["ControlEmbeddedArrow"])
            count += 1
        if [event[0] for event in expected.events] != ["remove", "draw"]:
            raise ValueError("embedded arrow changed final removal/draw ordering")
    expected = prepare(
        machines, math, symbols=symbols, fire_variant=fire_variant, launch=True
    )
    for _ in range(33):
        step(machines, expected, symbols["SpawnArrow"])
        count += 1
    return count


def arrow_state(machine):
    state = fire_arrow_state(machine)
    state["owner"] = 0 if read(machine, POOL + 128, "<I")[0] else None
    if read(machine, POOL + 2, "<h")[0] == 17:
        parent = read(machine, POOL + 88, "<I")[0]
        if parent and (
            parent < PARTS or parent >= PARTS + 64 * 88 or (parent - PARTS) % 88
        ):
            raise ValueError("arrow parent is outside owned bones")
        state["phase"] = {
            "Embedded": {
                "age": read(machine, POOL + 8, "<i")[0],
                "parent": (parent - PARTS) // 88 + 1 if parent else None,
            }
        }
    return state


def replay(
    machines, math, directory, volume, symbols=MAIN_SYMBOLS, *, fire_variant=True
):
    files = volume_files(File(volume))
    map_id, map_bytes, counts = None, None, Counter()
    with (directory / "jp-ranged-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            if row["kind"] != "Arrow":
                continue
            expected = prepare(
                machines,
                math,
                symbols=symbols,
                fire_variant=fire_variant,
                launch=True,
                direction=row["direction"],
                distance=row["distance"],
                seed=row["seed"],
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, symbols["ActorCollisions"] + 48, bytes(48), machines)
            patch(
                state,
                symbols["ModelWorldPoint"],
                struct.pack("<4i", *row["origin"], 0),
                machines,
            )
            word(state, symbols["CurrentTerrain"], MAP, machines)
            patch(state, symbols["CurrentTerrain"] + 4, bytes(28), machines)
            half(state, symbols["ActorCollisionCount"], 1, machines)
            if map_id != row["map"]:
                map_id = row["map"]
                resource = files[
                    (
                        name_hash(r"o:\cdimage\game\stage\map" + str(map_id)),
                        name_hash("map.mcd"),
                    )
                ]
                if MAP + resource.size >= POOL - 8:
                    raise ValueError("arrow map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            launched = None
            for stage in ("launch", "captured", "actual"):
                launching = stage == "launch"
                snapshots, calls = None, None
                for machine in machines:
                    machine.real_motion = True
                    machine.capture_removal = stage == "captured"
                    entry = symbols["SpawnArrow"]
                    if not launching:
                        for address, contents in launched.items():
                            put(machine, address, contents)
                        before = row["before"]
                        phase, flight = before["phase"], before["flight"]
                        embedded = isinstance(phase, dict) and "Embedded" in phase
                        entry = (
                            symbols["ControlEmbeddedArrow"]
                            if embedded
                            else symbols["ControlArrow"]
                        )
                        put(
                            machine, POOL + 2, struct.pack("<h", 17 if embedded else 16)
                        )
                        put(
                            machine,
                            POOL + 8,
                            struct.pack(
                                "<i", phase["Embedded"]["age"] if embedded else 0
                            ),
                        )
                        put(
                            machine,
                            POOL + 12,
                            struct.pack("<I", int(flight["submerged"])),
                        )
                        put(machine, POOL + 116, struct.pack("<i", flight["gravity"]))
                        put(
                            machine,
                            POOL + 136,
                            struct.pack("<2i", flight["speed"], flight["floor"]),
                        )
                        own = symbols["ActorCollisions"] + 48
                        if embedded:
                            put(
                                machine,
                                own + 26,
                                struct.pack(
                                    "<H",
                                    (read(machine, own + 26, "<H")[0] & 0xBFBF) | 0x400,
                                ),
                            )
                        other = row["other_index"]
                        contact, part = (
                            symbols["ActorCollisions"] + other * 48,
                            PARTS + other * 88,
                        )
                        put(machine, contact, struct.pack("<I", part))
                        put(
                            machine, contact + 26, struct.pack("<H", row["other_flags"])
                        )
                        put(machine, contact + 36, struct.pack("<I", ACTOR_B))
                        for offset in (24, 56):
                            put(
                                machine,
                                part + offset,
                                struct.pack("<3i", *row["other_position"]),
                            )
                        put(
                            machine,
                            part + 36,
                            struct.pack(
                                "<9h",
                                *(
                                    x
                                    for vector in row["other_rotation"]
                                    for x in vector
                                ),
                            ),
                        )
                        word_mask = 1 << other if row["other_flags"] else 0
                        put(machine, own + 16, struct.pack("<I", int(bool(word_mask))))
                        put(machine, own + 40, struct.pack("<Q", word_mask))
                        machine.events.clear()
                        if arrow_state(machine) != before:
                            raise ValueError(
                                f"arrow record {number} changed pre-control state"
                            )
                    machine.events.clear()
                    machine.indices.clear()
                    machine.checked_call(
                        entry,
                        *(
                            (symbols["ModelWorldPoint"], POSITION)
                            if launching
                            else (POOL,)
                        ),
                    )
                    actual, cues = arrow_state(machine), recorded_cues(machine.events)
                    if stage != "actual" and (
                        actual != row["launch" if launching else "after"]
                        or cues != row["launch_cues" if launching else "cues"]
                    ):
                        raise ValueError(
                            f"saved JP arrow record {number} differs: {actual=}, {cues=}"
                        )
                    if (
                        launching
                        and read(machine, symbols["RandomSeed"], "<I")[0]
                        != row["launch_seed"]
                    ):
                        raise ValueError(f"arrow record {number} changed launch RNG")
                    if stage == "captured":
                        collision = (
                            ("remove", POOL) not in machine.events,
                            read(machine, symbols["ActorCollisions"] + 48 + 26, "<H")[
                                0
                            ],
                            list(
                                read(
                                    machine, symbols["ActorCollisions"] + 48 + 28, "<3h"
                                )
                            ),
                            0
                            if read(
                                machine, symbols["ActorCollisions"] + 48 + 36, "<I"
                            )[0]
                            else None,
                        )
                        if collision != (
                            row["alive"],
                            row["flags"],
                            row["size"],
                            row["owner"],
                        ):
                            raise ValueError(
                                f"arrow record {number} changed collision/removal"
                            )
                    current = {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    }
                    if snapshots is None:
                        snapshots, calls = current, list(machine.events)
                    elif snapshots != current or machine.events != calls:
                        raise ValueError(
                            f"arrow record {number} changes guarded state/callbacks"
                        )
                    if get(machine, MAP, len(map_bytes)) != map_bytes:
                        raise ValueError("arrow replay modified terrain")
                if launching:
                    launched = snapshots
            counts[row["kind"]] += 1
    if not counts:
        raise ValueError("arrow replay received no records")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private replay requires both --private and --volume")
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before arrow checks")
    codes = tuple(
        (
            entry,
            CODE + i * 0x1000,
            compile_fixture(ROOT / ("src/game.exe/" + stem + ".c"), CODE + i * 0x1000),
        )
        for i, (entry, stem) in enumerate(
            (
                (LAUNCH, "arrow_launch"),
                (CONTROL, "arrow_control"),
                (EMBEDDED, "arrow_embedded"),
                (VARIANTS[0][0], "arrow_variants"),
            )
        )
    )
    codes += ((VARIANTS[1][0], CODE + 0x3000 + 68, b""),)
    machines = [
        ArrowMachine(original),
        ArrowMachine(rebuilt),
        ArrowMachine(original, codes),
    ]
    math = GrappleMath(original)
    install_variant_checks(machines, VARIANTS)
    (launches, controls, embedded), traps = checks(machines, math)
    print(
        f"Arrows: {launches} launches, {controls} controls, {embedded} embedded updates ({traps} SDK traps) and {lifecycle(machines, math)} lifetime/recycling steps pass retail/rebuilt/independent C",
        flush=True,
    )
    cases, variant_traps = variant_cases(machines, math, prepare, VARIANTS)
    print(
        f"Arrow variants: {cases} complete launch/alias/flag-replacement cases "
        f"({variant_traps} SDK traps) pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP arrow records: {dict(replay(machines, math, args.private, args.volume))} pass launch/update, RNG, cues and full owned state",
            flush=True,
        )


if __name__ == "__main__":
    main()
