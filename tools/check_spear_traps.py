#!/usr/bin/env python3
"""Check spear-trap basis, extension/retraction and complete item lifetimes.

Real item/collision ownership, contact iteration and SDK normalization execute.
Owned motion replies and final drawing/sound are boundaries. Private JP records
also run actual terrain/ballistic motion; they are not ordinary-play evidence.
"""

import argparse
from functools import partial
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, load_map
from check_actor_setup import read
from check_arrows import (
    ArrowMachine,
    ExpectedArrow,
    install_variant_checks,
    variant_cases,
    prepare as arrow_inputs,
    MAIN_SYMBOLS as ARROW_SYMBOLS,
)
from check_blade_control import PARTS
from check_effect_pool import patch, word
from check_explosives import CODE, recorded_cues, step as explosive_step
from check_fire_arrows import arrow_state
from check_geometry import ROOT, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_pool import POOL, POSITION
from check_pickup_control import ACTOR_B
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL = 0x8005CAF0, 0x8005CD40
VARIANT, VARIANT_CODE = 0x8005CAAC, CODE + 0x2000


MAIN_SYMBOLS = {
    **ARROW_SYMBOLS,
    "SpawnSpearTrap": LAUNCH,
    "ControlSpearTrap": CONTROL,
    "SpawnPoisonSpearTrap": VARIANT,
}


class SpearMachine(ArrowMachine):
    def __init__(
        self,
        image,
        code=None,
        variant=None,
        *,
        symbols=MAIN_SYMBOLS,
        gp=0x8008E464,
        sources=(),
    ):
        codes = (
            (
                (symbols["SpawnSpearTrap"], CODE, code),
                (symbols["ControlSpearTrap"], CODE + 592, b""),
            )
            if code
            else ()
        )
        if variant is not None:
            codes += ((symbols["SpawnPoisonSpearTrap"], VARIANT_CODE, variant),)
        super().__init__(image, codes, symbols=symbols, gp=gp, sources=sources)
        for name in ("SpawnSpearTrap", "ControlSpearTrap", "SpawnPoisonSpearTrap"):
            entry = self.redirects.get(symbols[name], symbols[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        if self.canonical.get(address, address) in (
            self.symbols["SpawnSpearTrap"],
            self.symbols["ControlSpearTrap"],
            self.symbols["SpawnPoisonSpearTrap"],
        ):
            return
        return super().boundary(cpu, address, size, data)


class ExpectedSpear(ExpectedArrow):
    def launch(self):
        slot = self.allocate()
        half(self.state, slot, 24)
        half(self.state, slot + 2, 18)
        self.register(slot)
        patch(self.state, slot + 40, peek(self.state, self.origin, 16))
        velocity = self.normal(struct.unpack("<3i", peek(self.state, self.source, 12)))
        patch(self.state, slot + 104, struct.pack("<3i", *velocity))
        word(self.state, slot + 136, 400)
        for axis in range(3):
            at = slot + 104 + axis * 4
            word(self.state, at, signed(self.read(at) * 400) >> 12)
        word(self.state, slot + 116, 0)
        word(self.state, slot + 128, 0)
        velocity = struct.unpack("<3i", peek(self.state, slot + 104, 12))
        backward = self.normal(tuple(signed(-value) for value in velocity))
        self.basis(
            slot, backward, struct.unpack("<3i", peek(self.state, slot + 104, 12))
        )
        half(self.state, slot + 102, -1)
        own = self.symbols["ActorCollisions"] + self.collision(slot + 16, 1) * 48
        patch(self.state, own + 28, struct.pack("<3h", 400, 200, 400))
        word(self.state, own + 36, 0)
        half(self.state, own + 26, 0x5016)
        return slot + 8

    def control(self, result):
        previous = self.read(POOL + 8)
        age = signed(previous + 1)
        word(self.state, POOL + 8, age)
        if previous <= 4 or 35 < age < 40:
            self.emit("motion", peek(self.state, POOL + 8, 140))
        elif age == 35:
            for axis in (0, 2, 1):
                at = POOL + 104 + axis * 4
                word(self.state, at, -self.read(at))
        elif age >= 40:
            self.collision(POOL + 16, 0)
            self.remove(POOL)
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))
        own = self.symbols["ActorCollisions"] + self.read(POOL + 102, "<h") * 48
        if self.read(own + 16):
            self.query(True)
            while (index := self.query()) >= 0:
                if (
                    self.read(self.symbols["ActorCollisions"] + index * 48 + 26, "<H")
                    & 0x2000
                ):
                    self.sound(50)
                    self.collision(POOL + 16, 0)


def prepare(machines, math, *, launch=False, symbols=MAIN_SYMBOLS, **settings):
    prior = arrow_inputs((), math, launch=launch, symbols=symbols, **settings)
    state = prior.state
    expected = ExpectedSpear(state, math, settings.get("changes"), symbols)
    expected.height, expected.material = prior.height, prior.material
    expected.origin, expected.source = prior.origin, prior.source
    if not launch:
        half(state, POOL, 24)
        half(state, POOL + 2, 18)
        word(state, POOL + 116, 0)
        half(state, symbols["ActorCollisions"] + 48 + 26, 0x5016)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.terrain_replies = ((expected.height, expected.material),)
        machine.mutations = settings.get("changes") or {}
        machine.real_motion = machine.capture_removal = False
        machine.indices.clear()
        machine.normal_address = None
    return expected


def step(machines, expected, entry, result=0):
    return explosive_step(
        machines,
        expected,
        entry,
        result,
        launch_entry=expected.symbols["SpawnSpearTrap"],
        launch_args=(expected.origin, expected.source),
    )


def checks(machines, math, symbols=MAIN_SYMBOLS):
    prepare_image = partial(prepare, symbols=symbols)
    launches = controls = traps = 0
    for direction, distance in itertools.product(
        (
            (0, 0, 0),
            (0, -4096, 0),
            (0, 4096, 0),
            (1200, -2400, 3600),
            (-32768, 0, -32768),
            (2147483647, -2147483648, 2147483647),
        ),
        (-2147483648, 0, 2147483647),
    ):
        expected = prepare_image(
            machines, math, launch=True, direction=direction, distance=distance
        )
        traps += step(machines, expected, symbols["SpawnSpearTrap"])
        launches += 1
    for source, origin in (
        (symbols["ModelWorldPoint"], symbols["ModelWorldPoint"]),
        (POOL + 40, symbols["ModelWorldPoint"]),
        (POOL + 104, symbols["ModelWorldPoint"]),
        (POSITION, POSITION),
        (POSITION, POOL + 40),
        (POSITION, POOL + 104),
    ):
        expected = prepare_image(
            machines, math, launch=True, source=source, origin=origin
        )
        traps += step(machines, expected, symbols["SpawnSpearTrap"])
        launches += 1
    for age, result, flags in itertools.product(
        (-2147483648, -1, 0, 4, 5, 33, 34, 35, 38, 39, 40, 2147483647),
        (-1, 0, 1),
        (0, 0x1200, 0x2000, 0x4000),
    ):
        expected = prepare_image(
            machines, math, ticks=age, contacts=((2, flags, ACTOR_B),) if flags else ()
        )
        step(machines, expected, symbols["ControlSpearTrap"], result)
        controls += 1
    for velocity in ((-2147483648, 2147483647, -1), (0, 0, 0), (17, -23, 31)):
        expected = prepare_image(machines, math, ticks=34, velocity=velocity)
        step(machines, expected, symbols["ControlSpearTrap"])
        controls += 1
    for entry, age, key, changes in (
        (
            symbols["SpawnSpearTrap"],
            0,
            "allocate",
            [(symbols["ModelWorldPoint"], struct.pack("<4i", -1, 2, -3, 4))],
        ),
        (
            symbols["SpawnSpearTrap"],
            0,
            "register",
            [(POSITION, struct.pack("<4i", 0, -4096, 0, 17))],
        ),
        (
            symbols["SpawnSpearTrap"],
            0,
            ("normal", 1),
            [(POOL + 104, struct.pack("<3i", 0, 400, 0))],
        ),
        (
            symbols["SpawnSpearTrap"],
            0,
            "collision",
            [(POOL + 8, struct.pack("<i", 34))],
        ),
        (symbols["ControlSpearTrap"], 4, "motion", [(POOL + 8, struct.pack("<i", 40))]),
        (
            symbols["ControlSpearTrap"],
            39,
            "remove",
            [(POOL + 16, struct.pack("<I", 0x7FFFFFFF))],
        ),
        (
            symbols["ControlSpearTrap"],
            34,
            "draw",
            [(POOL + 104, struct.pack("<3i", -111, 222, -333))],
        ),
        (symbols["ControlSpearTrap"], 5, "sound", [(POOL + 8, struct.pack("<i", 39))]),
    ):
        expected = prepare_image(
            machines,
            math,
            launch=entry == symbols["SpawnSpearTrap"],
            ticks=age,
            contacts=((2, 0x2000, ACTOR_B), (4, 0x2000, ACTOR_B)),
            changes={key: changes},
        )
        traps += step(machines, expected, entry)
        if entry == symbols["SpawnSpearTrap"]:
            launches += 1
        else:
            controls += 1
    return launches, controls, traps


def lifecycle(machines, math, symbols=MAIN_SYMBOLS):
    prepare_image = partial(prepare, symbols=symbols)
    count = 0
    for contact_age in (0, 7):
        expected = prepare_image(machines, math, launch=True)
        step(machines, expected, symbols["SpawnSpearTrap"])
        count += 1
        original_velocity = expected.velocity()
        for age in range(1, 41):
            if age == contact_age:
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
                    0x2000,
                    machines,
                )
                word(expected.state, own + 16, 1, machines)
                patch(expected.state, own + 40, struct.pack("<Q", 1 << 2), machines)
            step(machines, expected, symbols["ControlSpearTrap"])
            count += 1
            names = [event[0] for event in expected.events]
            moving = age <= 5 or 36 <= age <= 39
            if names.count("motion") != moving or names.count("draw") != 1:
                raise ValueError("spear changed complete movement/drawing schedule")
            if bool(expected.read(symbols["ItemList"] + 4, "<I")) != (age < 40):
                raise ValueError("spear changed item expiry")
            if age == 35 and expected.velocity() != tuple(
                signed(-v) for v in original_velocity
            ):
                raise ValueError("spear changed its reversal")
        step(machines, expected, symbols["SpawnSpearTrap"])
        count += 1
    expected = prepare_image(machines, math, launch=True)
    for index in range(33):
        patch(
            expected.state,
            POSITION,
            struct.pack(
                "<4i", index * 137 - 2048, 31 - index * 3, 4096 - index * 71, index
            ),
            machines,
        )
        step(machines, expected, symbols["SpawnSpearTrap"])
        count += 1
    return count


def spear_state(machine):
    state = arrow_state(machine)
    return {
        "flight": state["flight"],
        "transform": state["transform"],
        "age": read(machine, POOL + 8, "<i")[0],
    }


def snapshots(machines, state, map_bytes):
    first, calls = None, None
    for machine in machines:
        current = {
            address: get(machine, address, len(contents))
            for address, contents in state.items()
        }
        if first is None:
            first, calls = current, list(machine.events)
        elif current != first or calls != machine.events:
            raise ValueError("spear changed guarded state/callbacks")
        if get(machine, MAP, len(map_bytes)) != map_bytes:
            raise ValueError("spear modified terrain")
    return first


def replay(machines, math, directory, volume, symbols=MAIN_SYMBOLS):
    prepare_image = partial(prepare, symbols=symbols)
    files = volume_files(File(volume))
    map_id, map_bytes, count, lifetime_steps, boundary_changes = None, None, 0, 0, 0
    with (directory / "jp-trap-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare_image(
                machines, math, launch=True, direction=row["direction"], distance=0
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
                    raise ValueError("spear map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            for machine in machines:
                machine.real_motion = True
                machine.events.clear()
                machine.indices.clear()
                result = (
                    machine.checked_call(
                        symbols["SpawnSpearTrap"], symbols["ModelWorldPoint"], POSITION
                    )
                    & 0xFFFFFFFF
                )
                if result != POOL + 8 or spear_state(machine) != row["launch"]:
                    raise ValueError(f"spear record {number} changed launch")
                if (
                    read(machine, symbols["ActorCollisions"] + 48 + 26, "<H")[0]
                    != row["initial_flags"]
                    or list(read(machine, symbols["ActorCollisions"] + 48 + 28, "<3h"))
                    != row["initial_size"]
                    or read(machine, symbols["ActorCollisions"] + 48 + 36, "<I")[0]
                ):
                    raise ValueError(f"spear record {number} changed initial collision")
            launched = snapshots(machines, state, map_bytes)
            captured_cues = None
            for captured in (True, False):
                for machine in machines:
                    for address, contents in launched.items():
                        put(machine, address, contents)
                    machine.capture_removal = captured
                    put(machine, POOL + 8, struct.pack("<i", row["before"]["age"]))
                    put(
                        machine,
                        POOL + 140,
                        struct.pack("<i", row["before"]["flight"]["floor"]),
                    )
                    put(machine, symbols["ActorCollisions"], struct.pack("<I", PARTS))
                    put(
                        machine,
                        symbols["ActorCollisions"] + 26,
                        struct.pack("<H", row["other_flags"]),
                    )
                    put(
                        machine,
                        symbols["ActorCollisions"] + 36,
                        struct.pack("<I", ACTOR_B),
                    )
                    put(machine, PARTS + 24, struct.pack("<3i", *row["origin"]))
                    own = symbols["ActorCollisions"] + 48
                    put(
                        machine,
                        own + 16,
                        struct.pack("<I", int(bool(row["other_flags"]))),
                    )
                    put(
                        machine,
                        own + 40,
                        struct.pack("<Q", int(bool(row["other_flags"]))),
                    )
                    if spear_state(machine) != row["before"]:
                        raise ValueError(f"spear record {number} changed input")
                    machine.events.clear()
                    machine.indices.clear()
                    machine.checked_call(symbols["ControlSpearTrap"], POOL)
                    cues = recorded_cues(machine.events)
                    if spear_state(machine) != row["after"]:
                        raise ValueError(f"spear record {number} changed update")
                    if captured and cues != row["cues"]:
                        raise ValueError(
                            f"spear record {number} changed captured cues: {cues} != {row['cues']}"
                        )
                    if (("remove", POOL) not in machine.events) != row["alive"] or (
                        not bool(read(machine, own + 26, "<H")[0] & 0x400)
                    ) != row["collider"]:
                        raise ValueError(
                            f"spear record {number} changed collision/removal"
                        )
                snapshots(machines, state, map_bytes)
                if captured:
                    captured_cues = cues
                elif cues != captured_cues:
                    if (
                        row["before"]["age"] not in (39, 40)
                        or not row["other_flags"] & 0x2000
                        or cues
                        or captured_cues != [["sound", row["origin"], 50]]
                    ):
                        raise ValueError(
                            "unexplained spear capture-boundary difference"
                        )
                    boundary_changes += 1
            if number % 100 == 0:
                for machine in machines:
                    for address, contents in launched.items():
                        put(machine, address, contents)
                    machine.capture_removal = False
                for age in range(1, 41):
                    for machine in machines:
                        machine.events.clear()
                        machine.indices.clear()
                        machine.checked_call(symbols["ControlSpearTrap"], POOL)
                        names = [event[0] for event in machine.events]
                        if (
                            names.count("motion") != (age <= 5 or 36 <= age <= 39)
                            or names.count("draw") != 1
                        ):
                            raise ValueError(
                                "terrain spear lifetime changed motion/draw schedule"
                            )
                        if bool(read(machine, symbols["ItemList"] + 4, "<I")[0]) != (
                            age < 40
                        ):
                            raise ValueError("terrain spear lifetime changed expiry")
                    snapshots(machines, state, map_bytes)
                    lifetime_steps += 1
            count += 1
    return count, lifetime_steps, boundary_changes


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
        raise ValueError("run exact GAME.EXE build before spear checks")
    code = compile_fixture(ROOT / "src/game.exe/spear_trap.c", CODE)
    variant = compile_fixture(ROOT / "src/game.exe/spear_variant.c", VARIANT_CODE)
    machines = [
        SpearMachine(original),
        SpearMachine(rebuilt),
        SpearMachine(original, code, variant),
    ]
    math = GrappleMath(original)
    install_variant_checks(machines, ((VARIANT, 0x505A),))
    launches, controls, traps = checks(machines, math)
    print(
        f"Spear traps: {launches} launches, {controls} controls ({traps} SDK traps) and {lifecycle(machines, math)} lifetime/recycling steps pass retail/rebuilt/independent C",
        flush=True,
    )
    cases, variant_traps = variant_cases(machines, math, prepare, ((VARIANT, 0x505A),))
    print(
        f"Poison spear variant: {cases} complete launch/alias/flag-replacement cases "
        f"({variant_traps} SDK traps) pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        count, steps, changes = replay(machines, math, args.private, args.volume)
        print(
            f"Existing JP spear records: all {count} pass real terrain, captured state and actual ownership; {steps} additional terrain lifetime steps; {changes} capture-boundary cue differences recorded",
            flush=True,
        )


if __name__ == "__main__":
    main()
