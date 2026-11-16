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
from check_actor_physics import MAP, TERRAIN as TERRAIN_STATE, load_map
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_actor_thinking import SEED
from check_blade_control import PARTS
from check_effect_pool import patch, run, verify, word
from check_explosives import CODE, recorded_cues, step as explosive_step
from check_fire_arrows import (
    ExpectedFireArrow,
    FireArrowMachine,
    arrow_state as fire_arrow_state,
    prepare as fire_arrow_state_inputs,
)
from check_fragment_effects import multiply
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_pool import ACTOR, POOL, POSITION, WORLD_RESULT
from check_models import IDENTITY_MATRIX
from check_pickup_control import ACTOR_B
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL, EMBEDDED = 0x8005C304, 0x8005C658, 0x8005CA54
TRANSPOSE, COMPOSE, CLAMP = 0x80070450, 0x80072F90, 0x8002F604
VARIANTS = ((0x8005C27C, 0x505A), (0x8005C2C0, 0x1056))


class ArrowMachine(FireArrowMachine):
    def __init__(self, image, codes=()):
        super().__init__(image, codes)
        for entry in (
            LAUNCH,
            CONTROL,
            EMBEDDED,
            TRANSPOSE,
            COMPOSE,
            CLAMP,
            *(entry for entry, _ in VARIANTS),
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.cop2, begin=0x80073010, end=0x80073278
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
        if entry in (LAUNCH, CONTROL, EMBEDDED, *(entry for entry, _ in VARIANTS)):
            return
        if entry not in (TRANSPOSE, COMPOSE, CLAMP):
            return super().boundary(cpu, address, size, data)
        a, b, c = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if entry == TRANSPOSE:
            event = ("transpose", a, get(self, a, 18))
        elif entry == COMPOSE:
            # TransposeMatrix leaves stack translation uninitialized. The
            # caller overwrites all composed translations before using them.
            event = ("compose", get(self, a, 18), b, get(self, b, 32))
        else:
            event = ("clamp", signed(a), signed(b), signed(c))
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)


class ExpectedArrow(ExpectedFireArrow):
    def launch(self):
        slot = self.allocate()
        fire = self.read(self.source + 12) == -2147483648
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
        own = COLLISIONS + self.collision(slot + 16, 1) * 48
        patch(self.state, own + 28, struct.pack("<3h", 400, 200, 400))
        word(self.state, own + 36, 0)
        half(
            self.state,
            own + 26,
            0x5049 if self.read(self.source + 12) == -2147483648 else 0x5056,
        )
        return slot + 8

    def embed(self, index, along, backward):
        self.sound(50)
        parent = self.read(COLLISIONS + index * 48, "<I")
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
        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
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
            own = COLLISIONS + self.read(POOL + 102, "<h") * 48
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
        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
        if self.read(own + 16):
            self.query(True)
            while (index := self.query()) >= 0:
                flags = self.read(COLLISIONS + index * 48 + 26, "<H")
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
    origin=WORLD_RESULT,
    source=POSITION,
    launch=False,
    parent_rotation=None,
    parent_y=111,
    **settings,
):
    prior = fire_arrow_state_inputs((), math, source=source, launch=launch, **settings)
    state = prior.state
    expected = ExpectedArrow(state, math, settings.get("changes"))
    expected.height, expected.material = prior.height, prior.material
    expected.source, expected.origin = source, origin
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
        half(state, COLLISIONS + 48 + 26, 0x5056)
        word(state, COLLISIONS + 48 + 36, 0)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.terrain_replies = ((expected.height, expected.material),)
        machine.mutations = settings.get("changes") or {}
        machine.real_motion = machine.capture_removal = False
        machine.indices.clear()
    return expected


def step(machines, expected, entry, result=0):
    if entry == EMBEDDED:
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
        launch_entry=LAUNCH,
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
            at = machine.routes.get(entry, entry) + 16
            machine.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                observe_variant_return,
                user_data=machine,
                begin=at,
                end=at,
            )


def variant_step(machines, expected, entry, flags):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
        machine.normal_address = None
    args = (expected.origin, expected.source)
    try:
        result = expected.launch()
        expected.emit("variant_return", result)
        own = COLLISIONS + expected.read(result + 94, "<h") * 48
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


def variant_cases(machines, math, prepare_variant, variants):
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
            (WORLD_RESULT, WORLD_RESULT),
            (POOL + 40, WORLD_RESULT),
            (POOL + 104, WORLD_RESULT),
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
                    (COLLISIONS + index * 48 + 26, struct.pack("<H", 0xFFFF)),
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


def checks(machines, math):
    counts, traps = [0, 0, 0], 0
    for distance, direction in itertools.product(
        (-2147483648, -1, 0, 2048, 2049, 5000, 134217728, 2147483647),
        ((0, 0, 0), (0, 4096, 0), (1200, -2400, 3600), (-32768, 0, -32768)),
    ):
        expected = prepare(
            machines, math, launch=True, distance=distance, direction=direction
        )
        traps += step(machines, expected, LAUNCH)
        counts[0] += 1
    for source, origin in (
        (WORLD_RESULT, WORLD_RESULT),
        (POOL + 40, WORLD_RESULT),
        (POOL + 104, WORLD_RESULT),
        (POSITION, POSITION),
        (POSITION, POOL + 40),
        (POSITION, POOL + 104),
    ):
        expected = prepare(machines, math, launch=True, source=source, origin=origin)
        traps += step(machines, expected, LAUNCH)
        counts[0] += 1
    for result, speed, wet, velocity in itertools.product(
        (-1, 0, 1),
        (0, 1, 400),
        (False, True),
        ((0, 0, 0), (0, -400, 0), (123, -57, -234)),
    ):
        expected = prepare(
            machines, math, result=result, speed=speed, wet=wet, velocity=velocity
        )
        traps += step(machines, expected, CONTROL, result)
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
            machines, math, contacts=((index, flags, ACTOR), (3, 0x2000, ACTOR_B))
        )
        traps += step(machines, expected, CONTROL)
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
            parent_rotation=rotation,
            parent_y=parent_y,
            contacts=((2, 0x2000, ACTOR_B),),
        )
        # Different stale stack contents must not escape the overwritten
        # translation result of TransposeMatrix/GsMulCoord2.
        for i, machine in enumerate(machines):
            put(machine, 0x801FE000, bytes([0x31 + i * 29]) * 0x1000)
        traps += step(machines, expected, CONTROL)
        counts[1] += 1
    for age in (-2147483648, -1, 0, 149, 150, 151, 152, 2147483647):
        expected = prepare(machines, math, ticks=age)
        half(expected.state, POOL + 2, 17, machines)
        step(machines, expected, EMBEDDED)
        counts[2] += 1
    for entry, key, changes in (
        (LAUNCH, "register", [(POSITION + 12, struct.pack("<i", -2147483648))]),
        (LAUNCH, "random", [(POSITION + 12, struct.pack("<i", 2049))]),
        (LAUNCH, "sqrt", [(POSITION + 12, struct.pack("<i", 0x7FFFFFFF))]),
        (LAUNCH, "collision", [(POSITION + 12, struct.pack("<i", -2147483648))]),
        (CONTROL, "motion", [(POOL + 136, bytes(4))]),
        (CONTROL, "draw", [(POOL + 44, struct.pack("<i", 1000))]),
        (CONTROL, "sound", [(COLLISIONS + 2 * 48, struct.pack("<I", PARTS + 3 * 88))]),
        (
            CONTROL,
            "transpose",
            [
                (
                    PARTS + 2 * 88 + 36,
                    struct.pack("<9h", 0, 0, 4096, 0, 4096, 0, -4096, 0, 0),
                )
            ],
        ),
        (CONTROL, "compose", [(POOL + 88, struct.pack("<I", PARTS + 3 * 88))]),
        (CONTROL, "clamp", [(POOL + 122, struct.pack("<h", -1))]),
        (EMBEDDED, "remove", [(POOL + 16, struct.pack("<I", 0x7FFFFFFF))]),
    ):
        expected = prepare(
            machines,
            math,
            launch=entry == LAUNCH,
            ticks=151,
            contacts=((2, 0x2000, ACTOR_B),),
            changes={key: changes},
        )
        traps += step(machines, expected, entry)
        counts[(LAUNCH, CONTROL, EMBEDDED).index(entry)] += 1
    return counts, traps


def lifecycle(machines, math):
    count = 0
    for ending in ("ground", "body", "stopped"):
        expected = prepare(machines, math, launch=True, distance=5000)
        step(machines, expected, LAUNCH)
        count += 1
        for _ in range(12):
            step(machines, expected, CONTROL)
            count += 1
        if ending == "ground":
            step(machines, expected, CONTROL, 1)
        else:
            own = COLLISIONS + expected.read(POOL + 102, "<h") * 48
            word(expected.state, COLLISIONS + 2 * 48, PARTS + 2 * 88, machines)
            half(
                expected.state,
                COLLISIONS + 2 * 48 + 26,
                0x2000 if ending == "body" else 0x1000,
                machines,
            )
            word(expected.state, own + 16, 1, machines)
            patch(expected.state, own + 40, struct.pack("<Q", 1 << 2), machines)
            step(machines, expected, CONTROL)
            if ending == "stopped":
                step(machines, expected, CONTROL)
                count += 1
        count += 1
        if expected.read(POOL + 2, "<h") != 17:
            raise ValueError("arrow failed to enter embedded phase")
        for _ in range(152):
            step(machines, expected, EMBEDDED)
            count += 1
        if [event[0] for event in expected.events] != ["remove", "draw"]:
            raise ValueError("embedded arrow changed final removal/draw ordering")
    expected = prepare(machines, math, launch=True)
    for _ in range(33):
        step(machines, expected, LAUNCH)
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


def replay(machines, math, directory, volume):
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
                launch=True,
                direction=row["direction"],
                distance=row["distance"],
                seed=row["seed"],
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, COLLISIONS + 48, bytes(48), machines)
            patch(state, WORLD_RESULT, struct.pack("<4i", *row["origin"], 0), machines)
            word(state, TERRAIN_STATE, MAP, machines)
            patch(state, TERRAIN_STATE + 4, bytes(28), machines)
            half(state, COLLISION_COUNT, 1, machines)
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
                    entry = LAUNCH
                    if not launching:
                        for address, contents in launched.items():
                            put(machine, address, contents)
                        before = row["before"]
                        phase, flight = before["phase"], before["flight"]
                        embedded = isinstance(phase, dict) and "Embedded" in phase
                        entry = EMBEDDED if embedded else CONTROL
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
                        own = COLLISIONS + 48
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
                        contact, part = COLLISIONS + other * 48, PARTS + other * 88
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
                        entry, *((WORLD_RESULT, POSITION) if launching else (POOL,))
                    )
                    actual, cues = arrow_state(machine), recorded_cues(machine.events)
                    if stage != "actual" and (
                        actual != row["launch" if launching else "after"]
                        or cues != row["launch_cues" if launching else "cues"]
                    ):
                        raise ValueError(
                            f"saved JP arrow record {number} differs: {actual=}, {cues=}"
                        )
                    if launching and read(machine, SEED, "<I")[0] != row["launch_seed"]:
                        raise ValueError(f"arrow record {number} changed launch RNG")
                    if stage == "captured":
                        collision = (
                            ("remove", POOL) not in machine.events,
                            read(machine, COLLISIONS + 48 + 26, "<H")[0],
                            list(read(machine, COLLISIONS + 48 + 28, "<3h")),
                            0 if read(machine, COLLISIONS + 48 + 36, "<I")[0] else None,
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
