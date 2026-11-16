#!/usr/bin/env python3
"""Check camera initialization and the complete dispatcher candidate.

Initialization executes the recovered color-table helper with a bounded update
callback. Optional private replay reuses the existing complete camera records;
the dispatcher candidate remains outside matching coverage.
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
from check_actor_setup import read
from check_camera_terrain import (
    ACTOR,
    CAMERA,
    CAMERA_STATE,
    CODE,
    OTHER_ACTOR,
    OTHER_POSITION,
    POSITION,
    REFERENCE,
    UNDERWATER,
    UPDATE,
    CameraMachine,
    CameraReplayMismatch,
    replay,
)
from check_effect_pool import patch, run, word
from check_geometry import ROOT, signed
from check_graphics import get, put
from check_map_models import owned
from check_map_objects import number
from check_sprite_spawns import half
from check_water_effects import peek

INIT, DRAFT = 0x80061A1C, CODE + 0x1000
COLORS, SAVED_COLORS, COLOR_MODE = 0x80081544, 0x800C26A8, 0x8008E4E0
MODE, SNAP = CAMERA_STATE + 16, CAMERA_STATE + 24
GP_EXTERNS = ("CameraMode", "CameraSnap", "CameraActor")
UPDATE_GP = (
    "CameraMode",
    "CameraActor",
    "CameraSnap",
    "CameraLastMode",
    "CameraAimPitch",
    "CameraAimYaw",
    "CameraHoldTicks",
    "CameraOrbitAngle",
    "CameraDeathStyle",
    "CameraHeldYaw",
    "CameraHeldAction",
)


class UpdateMachine(CameraMachine):
    def __init__(self, image, code=None, draft=None):
        super().__init__(image)
        self.bounded_update, self.real_colors = True, True
        self.routes = {}
        entries = {INIT, UPDATE}
        for original, at, source in ((INIT, CODE, code), (UPDATE, DRAFT, draft)):
            if source:
                put(self, at, source)
                self.routes[original] = at
                entries.add(at)
        for entry in entries:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.camera, begin=entry, end=entry)

    def emit(self, event):
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        self.events.append(event)
        for at, contents in self.mutations.get((event[0], index), ()):
            put(self, at, contents)

    def boundary(self, cpu, address, size, data):
        if address == UNDERWATER and self.real_colors:
            mode = signed(cpu.reg_read(mips.UC_MIPS_REG_A0))
            self.emit(("underwater", mode))
            self.underwater = mode != 0
            return
        super().boundary(cpu, address, size, data)

    def camera(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        address = {CODE: INIT, DRAFT: UPDATE}.get(address, address)
        self.entries[address] += 1
        if address == UPDATE and self.bounded_update:
            self.emit(
                (
                    "update",
                    read(self, CAMERA, "<I")[0],
                    read(self, MODE, "<i")[0],
                    read(self, SNAP, "<h")[0],
                    get(self, REFERENCE, 32),
                )
            )
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machines, mode, position, mutations):
    state = owned(
        (),
        (
            (ACTOR - 8, 0x390),
            (POSITION - 8, 0x150),
            (REFERENCE - 8, 48),
            (CAMERA_STATE - 8, 48),
            (COLORS - 8, 2064),
            (SAVED_COLORS - 8, 2064),
            (COLOR_MODE - 8, 20),
        ),
    )
    spans = sorted((at, at + len(data)) for at, data in state.items())
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))
    word(state, CAMERA, OTHER_ACTOR)
    word(state, ACTOR + 44, position)
    word(state, OTHER_ACTOR + 44, position)
    word(state, COLOR_MODE, mode)
    patch(state, SAVED_COLORS, bytes((i * 19 + 71) & 255 for i in range(2048)))
    for machine in machines:
        machine.mutations = mutations
        machine.indices.clear()
        machine.entries.clear()
        machine.real_colors = machine.bounded_update = True
        for at, data in state.items():
            put(machine, at, bytes(data))
    return state


def check_init(machines, actor=ACTOR, mode=1, position=POSITION, mutations=None):
    mutations = mutations or {}
    expected = setup(machines, mode, position, mutations)
    events, indices = [], Counter()

    def emit(event):
        index = indices[event[0]]
        indices[event[0]] += 1
        events.append(event)
        for at, data in mutations.get((event[0], index), ()):
            patch(expected, at, data)

    emit(("underwater", 0))
    if number(expected, COLOR_MODE, "<i"):
        patch(expected, COLORS, peek(expected, SAVED_COLORS, 2048))
        word(expected, COLOR_MODE, 0)
    word(expected, MODE, 0)
    half(expected, SNAP, 1)
    if actor:
        word(expected, CAMERA, actor)
        at = number(expected, actor + 44, "<I")
        patch(expected, REFERENCE + 12, peek(expected, at, 16))
        patch(expected, REFERENCE, peek(expected, REFERENCE + 12, 16))
    word(expected, REFERENCE + 24, 0)
    if actor:
        emit(("update", actor, 0, 1, bytes(peek(expected, REFERENCE, 32))))
    run(machines, expected, INIT, (actor,), events=events)
    for machine in machines:
        if machine.indices != indices or machine.entries != Counter(
            {INIT: 1, UPDATE: bool(actor)}
        ):
            raise ValueError("camera initialization call counts differ")


def checks(machines):
    count = 0
    for actor, mode, position in itertools.product(
        (0, ACTOR, OTHER_ACTOR),
        (-2147483648, -7, 0, 1, 2, 2147483647),
        (
            POSITION,
            OTHER_POSITION,
            REFERENCE,
            REFERENCE + 4,
            REFERENCE + 12,
            REFERENCE + 20,
        ),
    ):
        check_init(machines, actor=actor, mode=mode, position=position)
        count += 1
    for event, actor in itertools.product(("underwater", "update"), (0, ACTOR)):
        check_init(
            machines,
            actor=actor,
            mutations={
                (event, 0): [
                    (ACTOR + 44, struct.pack("<I", OTHER_POSITION)),
                    (
                        OTHER_POSITION,
                        struct.pack("<4i", -2147483648, 2147483647, -9876, -12345),
                    ),
                    (REFERENCE, bytes(range(32))),
                    (CAMERA, struct.pack("<I", OTHER_ACTOR)),
                    (MODE, struct.pack("<i", -7)),
                    (SNAP, struct.pack("<h", -3)),
                ]
            },
        )
        count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    parser.add_argument("--update-draft", action="store_true")
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("camera replay requires both --private and --volume")
    if args.update_draft and not args.private:
        parser.error("the dispatcher candidate requires private integration replay")
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before camera update checks")
    code = compile_fixture(ROOT / "src/game.exe/camera_init.c", CODE, GP_EXTERNS)
    machines = [
        UpdateMachine(original),
        UpdateMachine(rebuilt),
        UpdateMachine(rebuilt, code),
    ]
    print(
        f"Camera initialization: {checks(machines)} null/owner/overlap/color/live-read cases pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        if args.update_draft:
            draft = compile_fixture(
                ROOT / "nonmatching/game.exe/camera_update.c",
                DRAFT,
                UPDATE_GP,
                sdata_address=DRAFT + 0x4000,
            )
            machines.append(UpdateMachine(rebuilt, code, draft))
        for machine in machines:
            machine.bounded_update = machine.real_colors = False
            put(machine, 0x801FE000, bytes((i * 17 + 33) & 255 for i in range(0x1100)))
        try:
            count, calls = replay(
                machines,
                args.private,
                args.volume,
                original,
                diagnose=args.update_draft,
            )
        except CameraReplayMismatch as error:
            report = ROOT / ".build/camera-update-mismatches.json"
            report.write_text(json.dumps(error.failures, indent=2) + "\n")
            print(f"Draft differences saved to {report}", flush=True)
            raise
        if calls[UPDATE] != count:
            raise ValueError("camera replay omitted dispatcher calls")
        print(
            f"Camera update: all {count} JP records pass with guarded state, call order, ABI and actual terrain/SDK math"
        )
        if args.update_draft:
            print(
                "The complete dispatcher candidate passes saved integration; its instruction/stack differences remain outside matching coverage"
            )


if __name__ == "__main__":
    main()
