#!/usr/bin/env python3
"""Replay existing main-camera inputs through the original trial dispatcher.

The main recorded outputs are not trial expectations. Original/rebuilt/independent
trial execution instead compares complete guarded state, ordered callbacks, ABI
and immutable terrain. Optional drafts are strict diagnostics: unresolved stack
words are retained and cause failure, rather than being masked or reset.
"""

import argparse
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
import check_camera_terrain as terrain
from check_camera_update import UPDATE_GP
from check_effect_pool import patch, run, word
from check_geometry import ROOT, signed
from check_graphics import put
from check_map_objects import number
from check_sprite_spawns import half
from check_water_effects import peek
from check_trial_camera import ENTRY_NAMES, IntegrationMachine, verified_images
from check_trial_engine import bindings, independent_sources

DRAFTS = {
    "endpoints": (
        "TransformCameraEndpoints",
        "nonmatching/game.exe/camera_endpoints.c",
        ("CameraMode", "CameraActor"),
    ),
    "placement": (
        "SolveCameraPlacement",
        "nonmatching/game.exe/camera_placement.c",
        ("CameraMode", "CameraActor", "CameraSnap"),
    ),
    "first_person": (
        "MakeFirstPersonCameraDifference",
        "nonmatching/game.exe/camera_first_person.c",
        ("CameraActor", "CameraAimPitch", "CameraAimYaw"),
    ),
    "update": (
        "UpdateCamera",
        "nonmatching/trial.exe/camera_update.c",
        UPDATE_GP,
    ),
}
WATCHED = (*ENTRY_NAMES[2:], *(entry for entry, _, _ in DRAFTS.values()))


def draft_sources(sources, symbols, names):
    at = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    result = []
    for name in names:
        entry, path, gp_externs = DRAFTS[name]
        code = compile_fixture(
            ROOT / path,
            at,
            gp_externs,
            target="trial.exe",
            **({"sdata_address": at + 0x2000} if name == "update" else {}),
        )
        result.append((at, code, ((symbols[entry], 0),)))
        at = (at + len(code) + 15) & ~15
    return result


DELTA = (127, -48, 900, -10, 60, 400)


class PolicyMachine(IntegrationMachine):
    def __init__(self, image, **options):
        super().__init__(image, **options)
        self.material = 0x300
        self.heights = (6000,)
        for name in ("SolveCameraPlacement", "SelectStealthCamera"):
            entry = self.routes.get(self.symbols[name], self.symbols[name])
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.policy, begin=entry, end=entry)

    def boundary(self, cpu, address, size, data):
        super().boundary(cpu, address, size, data)
        if self.canonical.get(address, address) == self.symbols["GetTerrainHeight"]:
            put(
                self,
                self.symbols["CurrentTerrain"] + 16,
                struct.pack("<H", self.material),
            )

    def policy(self, cpu, address, size, data):
        original = self.canonical.get(address, address)
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        mode = read(self, self.symbols["CameraMode"], "<i")[0]
        snap = read(self, self.symbols["CameraSnap"], "<h")[0]
        target = read(self, terrain.ACTOR + 92, "<I")[0]
        if original == self.symbols["SolveCameraPlacement"]:
            self.events.append(("placement", *args[:2], mode, snap, target))
            destination = args[2]
        else:
            self.events.append(("selection", signed(args[1]), mode, snap, target))
            destination = args[0]
        put(self, destination, struct.pack("<6i", *DELTA))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def policy_row(
    mode,
    *,
    kind=0x10,
    drawn=0,
    health=1,
    count=0,
    previous=0,
    snap=0,
    target=False,
    action=0,
    held=0,
):
    return dict(
        flags=drawn * 0x40,
        kind=kind,
        health=health,
        action=action,
        frame=count,
        held=held,
        target=target,
        position=(1200, 3500, -2700),
        rotation=(32, 128, -16),
        target_rotation=(0, -700, 0),
        root=(1100, 3400, -2600),
        target_root=(1700, 3400, -1100),
        sequence=94,
        hero=1,
        seed=0x12345678,
        before=dict(
            eye=(-100, 200, -300),
            look=(400, -500, 600),
            roll=71,
            mode=mode,
            previous=previous,
            direction=(33, -44),
            snap=snap,
            underwater=True,
            counter=7,
            orbit=11,
            death_style=1,
            held_yaw=-25,
            held_action=0x607,
            history=((12, 23, 34), (45, 56, 67), (78, 89, 90)),
            smoothing=(
                dict(shift=2, acceleration=14, speed=23, before=(1, 2, 3)),
                dict(shift=4, acceleration=14, speed=31, before=(-1, -2, -3)),
            ),
        ),
    )


def policy_case(machines, original, symbols, row, material, stack_pattern):
    state = terrain.replay_inputs(row, original, symbols)
    # Seed the same actual stack bytes in every build. Retail reverse mode reads
    # the six unwritten words at entry-SP - 0x70; a shorter draft frame must fail.
    stack = bytes((i * 17 + stack_pattern) & 255 for i in range(0x1100))
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
        put(machine, 0x801FE000, stack)
        machine.events.clear()
        machine.entries.clear()
        machine.indices.clear()
        machine.material = material
    view = symbols["CameraReferenceView"]
    mode = row["before"]["mode"]
    snap = row["before"]["snap"]
    target = terrain.OTHER_ACTOR if row["target"] else 0
    events = []
    early = mode == 22 and row["before"]["previous"] != 22
    if mode == 16:
        pose = (
            14 * 2
            if row["kind"] in (0x10, 0x11)
            else 16 * 2 + bool(row["flags"] & 0x40)
        )
        events.append(
            (
                "placement",
                terrain.ROTATION,
                symbols["CameraPoses"] + pose * 32,
                mode,
                snap,
                target,
            )
        )
        delta = DELTA
    elif early:
        events.append(("underwater", 0))
        half(state, symbols["CameraSnap"], 1)
        word(state, terrain.ACTOR + 92, 0)
        events.append(("selection", 0, 15, 1, 0))
        patch(state, view, struct.pack("<6i", *DELTA))
    elif mode == 22:
        delta = (0,) * 6
    elif mode == 21:
        delta = struct.unpack_from("<6i", stack, 0x1000 - 0x70)
    else:
        raise ValueError("owned policy case is outside the three trial variants")
    if not early:
        for axis, value in enumerate(delta):
            word(state, view + axis * 4, number(state, view + axis * 4, "<i") + value)
    events.append(("view", bytes(peek(state, view, 32))))
    word(state, symbols["CameraLastMode"], mode)
    if not early:
        events.append(("height", *struct.unpack("<3i", peek(state, view, 12)), 2, 0))
        patch(
            state,
            symbols["CurrentTerrain"] + 8,
            struct.pack("<2I", terrain.NODE, terrain.NODE),
        )
        half(state, symbols["CurrentTerrain"] + 16, material)
        word(state, symbols["CurrentTerrain"] + 24, 0)
        action = row["action"]
        underwater = int(
            material & 0xF00 == 0x300
            and action & 0xFF00 == 0x500
            and (action == 0x510 or action >= 0x512)
        )
        events.append(("underwater", underwater))
    run(machines, state, symbols["UpdateCamera"], events=events)


def policy_checks(machines, original, symbols, *, reverse=True):
    count = 0
    for kind, drawn, health, frame in itertools.product(
        (0x0F, 0x10, 0x11, 0x12, 0x80, 0xFF), (0, 1), (-1, 0, 1), (0, -1)
    ):
        row = policy_row(16, kind=kind, drawn=drawn, health=health, count=frame)
        policy_case(machines, original, symbols, row, 0x300, 33)
        count += 1
    for previous, target, snap, action, material in itertools.product(
        (-1, 0, 15, 22),
        (False, True),
        (-1, 0, 1),
        (0, 0x510, 0x511, 0x512, 0x513, 0x530),
        (0, 0x300),
    ):
        row = policy_row(22, previous=previous, target=target, snap=snap, action=action)
        policy_case(machines, original, symbols, row, material, 33)
        count += 1
    if reverse:
        for action, pattern in itertools.product((0, 0x510, 0x511, 0x512), (33, 77)):
            row = policy_row(21, action=action)
            policy_case(machines, original, symbols, row, 0x300, pattern)
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    parser.add_argument("--draft", choices=DRAFTS, action="append", default=[])
    parser.add_argument(
        "--separate-drafts",
        action="store_true",
        help="compare each selected draft in its own machine",
    )
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("trial integration requires both --private and --volume")
    if args.draft and not args.private and args.draft != ["update"]:
        parser.error("endpoint/placement/first-person drafts require private inputs")
    if len(set(args.draft)) != len(args.draft):
        parser.error("select each draft only once")
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    symbols = bindings()
    symbols["RandomSeed"] = 0x800CBE38
    sources = independent_sources(symbols)
    gp = int(specs["trial.exe"]["gp"], 0)
    options = dict(symbols=symbols, gp=gp, watched=WATCHED)
    policy_machines = [PolicyMachine(image, **options) for image in (original, rebuilt)]
    policy_machines.append(PolicyMachine(rebuilt, sources=sources, **options))
    count = policy_checks(policy_machines, original, symbols)
    print(
        f"Trial camera policy: {count} owned death/freeze/reverse cases pass original/rebuilt/independently linked helpers",
        flush=True,
    )
    # The update draft has a known smaller frame. Its initialized paths can be
    # checked independently; strict --draft update replay still includes every
    # record and reports any unwritten-stack differences without filtering.
    update_source = draft_sources(sources, symbols, ["update"])
    policy_machines.append(
        PolicyMachine(rebuilt, sources=[*sources, *update_source], **options)
    )
    count = policy_checks(policy_machines, original, symbols, reverse=False)
    print(
        f"Trial update draft: {count} initialized death/freeze cases pass; reverse stack reads remain unresolved",
        flush=True,
    )
    if not args.private:
        if args.draft:
            # A standalone strict diagnostic also reaches the unwritten reverse
            # words. The known frame mismatch must remain a failing comparison.
            count = policy_checks(policy_machines, original, symbols)
            print(
                f"Trial update draft: all {count} owned policy cases pass", flush=True
            )
        return
    del policy_machines
    machines = [IntegrationMachine(image, **options) for image in (original, rebuilt)]
    machines.append(IntegrationMachine(rebuilt, sources=sources, **options))
    if args.draft:
        groups = (
            [[name] for name in args.draft] if args.separate_drafts else [args.draft]
        )
        for group in groups:
            candidates = draft_sources(sources, symbols, group)
            machines.append(
                IntegrationMachine(rebuilt, sources=[*sources, *candidates], **options)
            )
    for machine in machines:
        put(machine, 0x801FE000, bytes((i * 17 + 33) & 255 for i in range(0x1100)))
    try:
        count, calls = terrain.replay(
            machines,
            args.private,
            args.volume,
            original,
            diagnose=bool(args.draft),
            symbols=symbols,
            compare_recorded=False,
        )
    except terrain.CameraReplayMismatch as error:
        report = ROOT / ".build/trial-camera-draft-mismatches.json"
        report.write_text(
            json.dumps(
                dict(
                    drafts=args.draft,
                    separate=args.separate_drafts,
                    failures=error.failures,
                ),
                indent=2,
            )
            + "\n"
        )
        print(f"Strict trial camera differences saved to {report}", flush=True)
        raise
    required = (*ENTRY_NAMES[:-1], *(entry for entry, _, _ in DRAFTS.values()))
    if not all(calls[symbols[name]] for name in required):
        raise ValueError("trial replay omitted a shared or candidate camera helper")
    print(
        f"Trial camera: all {count} reused main input records pass with all {len(sources)} exact independent units; "
        f"calls={ {name: calls[symbols[name]] for name in required} }",
        flush=True,
    )
    if args.draft:
        print(
            f"Trial candidates {args.draft} pass strict replay; instruction/stack differences remain nonmatching",
            flush=True,
        )


if __name__ == "__main__":
    main()
