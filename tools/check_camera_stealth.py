#!/usr/bin/env python3
"""Check stealth camera selection and replay the existing JP camera records.

Owned endpoint/clip/placement replies isolate selection, RNG and live reads.
Private replay executes actual terrain, geometry and SDK math. Optional placement,
first-person and endpoint drafts remain outside matching coverage.
"""

import argparse
from collections import Counter
from functools import partial
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_camera_clip import CLIP, ENDPOINTS
from check_camera_terrain import (
    ACTOR,
    CODE,
    OTHER_ACTOR,
    OTHER_ROTATION,
    ROTATION,
    CameraMachine,
    MAIN_SYMBOLS as CAMERA_SYMBOLS,
    replay,
)
from check_effect_pool import patch, run, word
from check_geometry import ROOT, signed
from check_graphics import get, put
from check_map_models import owned
from check_map_objects import number
from check_sprite_spawns import half

SELECT, PLACE, FIRST_PERSON = 0x800608F0, 0x8005FF7C, 0x80060314
POSES, RESULT = 0x8008463C, 0x801D1000
MAIN_SYMBOLS = {
    **CAMERA_SYMBOLS,
    "SelectStealthCamera": SELECT,
    "SolveCameraPlacement": PLACE,
    "MakeFirstPersonCameraDifference": FIRST_PERSON,
    "TransformCameraEndpoints": ENDPOINTS,
    "ClipCameraRay": CLIP,
    "StealthCameraPoses": POSES,
}
POINTS = struct.pack("<16i", *(i * 137 - 1000 for i in range(16)))
CLIPPED = struct.pack("<4i", 127, -48, 900, 123)
DIFFERENCE = struct.pack("<6i", 127, -48, 900, -10, 60, 400)


class StealthMachine(CameraMachine):
    def __init__(
        self,
        image,
        code=None,
        drafts=(),
        *,
        symbols=MAIN_SYMBOLS,
        gp=0x8008E464,
        sources=(),
    ):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.bounded, self.fractions = False, ()
        self.original_entries = {
            symbols[name]
            for name in (
                "SelectStealthCamera",
                "SolveCameraPlacement",
                "TransformCameraEndpoints",
                "MakeFirstPersonCameraDifference",
            )
            if name in symbols
        }
        replacements = [(symbols["SelectStealthCamera"], CODE, code)] if code else []
        for original, relocated, source in [*replacements, *drafts]:
            self.load_source(relocated, source)
            self.route(original, relocated)
        for original in self.original_entries | {symbols["ClipCameraRay"]}:
            entry = self.routes.get(original, original)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.selection, begin=entry, end=entry
            )

    def emit(self, event):
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        self.events.append(event)
        for at, contents in self.mutations.get((event[0], index), ()):
            put(self, at, contents)
        return index

    def on_random(self, cpu, address, size, data):
        super().on_random(cpu, address, size, data)
        if self.bounded:
            self.emit(("rand", read(self, self.symbols["RandomSeed"], "<I")[0]))

    def selection(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        address = self.canonical.get(address, address)
        if address in self.original_entries:
            self.entries[address] += 1
        if not self.bounded or address == self.symbols["SelectStealthCamera"]:
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        if address == self.symbols["TransformCameraEndpoints"]:
            self.points = args[2]
            self.emit(("endpoints", args[0], args[1], signed(args[3])))
            put(self, self.points, POINTS)
        elif address == self.symbols["ClipCameraRay"]:
            if args[:3] != (self.points + 32, self.points + 48, self.points + 64):
                raise ValueError("stealth clip arguments no longer refer to its points")
            if get(self, self.points, len(POINTS)) != POINTS:
                raise ValueError("stealth selection changed endpoint storage")
            index = self.emit(("clip",))
            put(self, args[2], CLIPPED)
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.fractions[index] & 0xFFFFFFFF)
        elif address == self.symbols["SolveCameraPlacement"]:
            self.emit(("placement", *args[:3]))
            put(self, args[2], DIFFERENCE)
        else:
            raise ValueError(
                "unexpected camera helper during bounded stealth selection"
            )
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedSelection:
    def __init__(self, state, fractions, mutations, symbols=MAIN_SYMBOLS):
        self.symbols = symbols
        self.state, self.fractions, self.mutations = state, fractions, mutations
        self.events, self.indices = [], Counter()

    def emit(self, event):
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        self.events.append(event)
        for at, contents in self.mutations.get((event[0], index), ()):
            patch(self.state, at, contents)
        return index

    def rand(self):
        seed = number(self.state, self.symbols["RandomSeed"], "<I")
        self.emit(("rand", seed))
        seed = (
            number(self.state, self.symbols["RandomSeed"], "<I") * 0x41C64E6D + 12345
        ) & 0xFFFFFFFF
        word(self.state, self.symbols["RandomSeed"], seed)
        return seed >> 16 & 32767

    def actor_field(self, offset, fmt):
        return number(
            self.state,
            number(self.state, self.symbols["CameraActor"], "<I") + offset,
            fmt,
        )

    def probe(self, pose, preferred):
        self.emit(("endpoints", self.actor_field(48, "<I"), pose, preferred))
        return self.fractions[self.emit(("clip",))] >= 4096

    def select(self, preferred, result):
        pose = None
        if preferred:
            hero = number(self.state, self.symbols["CurrentCharacter"], "<h")
            variant = hero if hero < 3 else 0
            if self.rand() & 1:
                candidate = (
                    self.symbols["StealthCameraPoses"]
                    + (self.actor_field(120, "<H") & 7) * 128
                )
                candidate += variant * 32
                if self.probe(candidate, 1):
                    pose = candidate
        if pose is None:
            start = self.rand() % 7
            for index in range(7):
                candidate = (
                    self.symbols["StealthCameraPoses"]
                    + ((start + index) % 7) * 128
                    + 96
                )
                if self.probe(candidate, 0):
                    pose = candidate
                    break
        if pose is None:
            row = (self.actor_field(120, "<H") & 7) if preferred else 2
            pose = self.symbols["StealthCameraPoses"] + row * 128 + 96
        self.emit(("placement", self.actor_field(48, "<I"), pose, result))
        patch(self.state, result, DIFFERENCE)


def prepare(
    machines,
    seed=0,
    hero=0,
    action=0x301,
    fractions=(),
    mutations=None,
    *,
    symbols=MAIN_SYMBOLS,
):
    state = owned(
        (),
        (
            (ACTOR - 8, 0x390),
            (symbols["CameraActor"] - 8, 20),
            (ROTATION - 8, 0x120),
            (symbols["RandomSeed"] - 8, 20),
            (symbols["CurrentCharacter"] - 8, 18),
            (RESULT - 8, 48),
        ),
    )
    spans = sorted((at, at + len(data)) for at, data in state.items())
    assert all(left[1] <= right[0] for left, right in zip(spans, spans[1:]))
    word(state, symbols["CameraActor"], ACTOR)
    word(state, ACTOR + 48, ROTATION)
    word(state, OTHER_ACTOR + 48, OTHER_ROTATION)
    half(state, ACTOR + 120, action)
    half(state, OTHER_ACTOR + 120, 0x305)
    half(state, symbols["CurrentCharacter"], hero)
    word(state, symbols["RandomSeed"], seed)
    for machine in machines:
        machine.bounded, machine.fractions = True, fractions
        machine.mutations = mutations or {}
        machine.indices.clear()
        machine.entries.clear()
        machine.random.clear()
        for at, contents in state.items():
            put(machine, at, bytes(contents))
    return ExpectedSelection(state, fractions, mutations or {}, symbols)


def check_case(machines, preferred, *, symbols=MAIN_SYMBOLS, **options):
    expected = prepare(machines, symbols=symbols, **options)
    expected.select(preferred, RESULT)
    run(
        machines,
        expected.state,
        symbols["SelectStealthCamera"],
        (RESULT, preferred),
        events=expected.events,
    )
    for machine in machines:
        if machine.indices != expected.indices:
            raise ValueError("stealth helper counts differ from the selected search")


def checks(machines, symbols=MAIN_SYMBOLS):
    check_case_for = partial(check_case, symbols=symbols)
    count = 0
    # The sixteen seeds exercise both coin outcomes and every starting row.
    starts, coins = set(), set()
    for seed, preferred, miss in itertools.product(range(16), (0, 1), range(9)):
        value = ((seed * 0x41C64E6D + 12345) & 0xFFFFFFFF) >> 16 & 32767
        starts.add(value % 7)
        coins.add(value & 1)
        check_case_for(
            machines,
            preferred,
            seed=seed,
            fractions=(4095,) * miss + (4096,) * 9,
        )
        count += 1
    if starts != set(range(7)) or coins != {0, 1}:
        raise ValueError("stealth RNG cases omit a starting row or coin outcome")
    for hero, action, preferred, fraction in itertools.product(
        (-1, 0, 1, 2, 3, 32767),
        (-32768, -1, 0, 6, 7, 0x301),
        (-7, 2),
        (-2147483648, -1, 0, 4095, 4096, 4097, 2147483647),
    ):
        check_case_for(
            machines,
            preferred,
            hero=hero,
            action=action,
            fractions=(fraction,) * 9,
        )
        count += 1
    for event in (("rand", 0), ("rand", 1), ("endpoints", 0), ("clip", 0), ("clip", 6)):
        for preferred, seed, fraction in itertools.product(
            (0, 1), (0, 3), (4095, 4096)
        ):
            check_case_for(
                machines,
                preferred,
                seed=seed,
                fractions=(fraction,) * 9,
                mutations={
                    event: [
                        (symbols["CameraActor"], struct.pack("<I", OTHER_ACTOR)),
                        (symbols["CurrentCharacter"], struct.pack("<h", 2)),
                        (ACTOR + 48, struct.pack("<I", OTHER_ROTATION)),
                        (ACTOR + 120, struct.pack("<h", 0x306)),
                    ]
                },
            )
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    parser.add_argument(
        "--draft",
        choices=("endpoints", "placement", "first_person"),
        action="append",
        default=[],
        help="strict candidate diagnostic; unresolved stack words can fail guarded replay",
    )
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("camera replay requires both --private and --volume")
    if args.draft and not args.private:
        parser.error("camera drafts require the private integration replay")
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before stealth camera checks")
    code = compile_fixture(
        ROOT / "src/game.exe/camera_stealth.c", CODE, ("CameraActor",)
    )
    machines = [
        StealthMachine(original),
        StealthMachine(rebuilt),
        StealthMachine(rebuilt, code),
    ]
    print(
        f"Stealth camera: {checks(machines)} selection/RNG/live-read cases pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        if args.draft:
            drafts = []
            for index, (entry, name, gp) in enumerate(
                (
                    (ENDPOINTS, "camera_endpoints", ("CameraMode", "CameraActor")),
                    (
                        PLACE,
                        "camera_placement",
                        ("CameraMode", "CameraActor", "CameraSnap"),
                    ),
                    (
                        FIRST_PERSON,
                        "camera_first_person",
                        ("CameraActor", "CameraAimPitch", "CameraAimYaw"),
                    ),
                )
            ):
                if name.removeprefix("camera_") not in args.draft:
                    continue
                at = CODE + 0x8000 + index * 0x1000
                draft = compile_fixture(ROOT / f"nonmatching/game.exe/{name}.c", at, gp)
                drafts.append((entry, at, draft))
            machines.append(StealthMachine(rebuilt, code, drafts))
        for machine in machines:
            machine.bounded = False
            # Start all builds with the same stack, then retain writes across records.
            put(machine, 0x801FE000, bytes((i * 17 + 33) & 255 for i in range(0x1100)))
        count, calls = replay(machines, args.private, args.volume, original)
        if not all(calls[entry] for entry in (SELECT, PLACE, FIRST_PERSON, ENDPOINTS)):
            raise ValueError(
                "saved camera replay omitted a recovered or candidate helper"
            )
        print(
            f"Stealth camera: all {count} JP camera records pass with real terrain and SDK math; "
            f"selection={calls[SELECT]}, placement={calls[PLACE]}, first-person={calls[FIRST_PERSON]}, endpoints={calls[ENDPOINTS]}"
        )
        if args.draft:
            print(
                f"Camera candidates {args.draft} pass saved integration; their stack layouts remain nonmatching"
            )


if __name__ == "__main__":
    main()
