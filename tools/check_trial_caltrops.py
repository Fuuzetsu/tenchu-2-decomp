#!/usr/bin/env python3
"""Check trial caltrop scattering, settling, contact and pool recycling.

The exact executable/module source sets and the separate scatter draft execute
independently. Owned cases supply motion and posed attachments; optional existing
JP records execute actual motion/terrain. Final drawing/effects/audio are supplied.
These instruction fixtures and reused records are not ordinary-play evidence.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import re
import struct

from build import compile_fixture
import check_caltrops as caltrops
from check_effect_pool import patch, run, word
from check_geometry import ROOT
from check_graphics import put
from check_grapple_launch import GrappleMath
from check_item_pool import POOL
from check_sprite_spawns import half
from check_trial_engine import bindings, independent_sources
from check_trial_surfaces import extend_region

MODULE = "trial/datamng.bin"


def dispatch_sequences(machines, math, symbols):
    ticks = spawns = 0
    for action, contact in itertools.product((0x310, 0x311, 0x806), (False, True)):
        scatter = caltrops.spawn_state(machines, math, action=action, symbols=symbols)
        caltrops.scatter(machines, scatter)
        spawns += 1
        expected = caltrops.ExpectedCaltrop(scatter.state, math, symbols=symbols)
        for address, size in (
            (symbols["ModelCollisionCursor"] - 8, 36),
            (symbols["HeldItemModel"] - 8, 20),
            (symbols["CameraMode"] - 8, 20),
            (symbols["ItemAimTicks"] - 8, 20),
        ):
            extend_region(machines, expected.state, address, size)
        word(expected.state, symbols["HeldItemModel"], 0, machines)
        word(expected.state, symbols["CameraMode"], 0, machines)
        word(expected.state, symbols["ItemAimTicks"], 71, machines)

        def dispatch(result):
            nonlocal ticks
            expected.events.clear()
            expected.indices.clear()
            for machine in machines:
                machine.motion_result, machine.real_motion = result, False
                machine.indices.clear()
            slot = symbols["ItemList"]
            while slot := expected.value(slot + 4):
                expected.control_caltrop(result, slot)
            word(expected.state, symbols["ItemAimTicks"], 0)
            run(
                machines, expected.state, symbols["UpdateItems"], events=expected.events
            )
            ticks += 1

        dispatch(0)
        dispatch(0)
        if contact:
            dispatch(1)
            dispatch(-1)
            dispatch(-1)
            # All four settled records keep drawing despite negative motion replies.
            # One shared body contact removes each record through the real iterator.
            body = symbols["ActorCollisions"] + 63 * 48
            half(expected.state, body + 26, 0x2000, machines)
            patch(
                expected.state, body + 4, struct.pack("<3i", 100, -200, 300), machines
            )
            slot, active = symbols["ItemList"], 0
            while slot := expected.value(slot + 4):
                own = symbols["ActorCollisions"] + expected.read(slot + 102, "<h") * 48
                if (
                    expected.value(slot + 8) != 1
                    or expected.value(slot + 128)
                    or expected.value(own + 36)
                ):
                    raise ValueError(
                        "landed caltrop retained flight or actor ownership"
                    )
                word(expected.state, own + 16, 1, machines)
                patch(expected.state, own + 40, struct.pack("<Q", 1 << 63), machines)
                active += 1
            if active != 4:
                raise ValueError("caltrop scatter lost one of its four live items")
        dispatch(-1)
        if expected.value(symbols["ItemList"] + 4):
            raise ValueError("retired caltrops remain in the live item list")
        dispatch(0)
        dispatch(0)
        # Reallocate the four returned slots and remove them on a missing floor.
        caltrops.scatter(machines, scatter)
        spawns += 1
        dispatch(-1)
        dispatch(0)
        if expected.value(symbols["ItemFreeCursor"]) != symbols["ItemFreeSlots"]:
            raise ValueError("caltrop lifetime leaked an item-pool slot")
        if not POOL <= expected.value(symbols["ItemFreeSlots"]) < POOL + 4 * 148:
            raise ValueError("caltrop lifetime returned an unrelated pool slot")
    return spawns, ticks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private replay requires both --private and --volume")
    specs = json.loads((ROOT / "config/images.json").read_text())
    images = {}
    for target in ("trial.exe", MODULE):
        original = (ROOT / specs[target]["path"]).read_bytes()
        rebuilt = (ROOT / ".build" / target / "image.bin").read_bytes()
        if (
            hashlib.sha256(original).hexdigest() != specs[target]["sha256"]
            or rebuilt != original
        ):
            raise ValueError(
                f"run the exact {target} build before trial caltrop checks"
            )
        images[target] = original, rebuilt
    symbols = bindings()
    for name, value in re.findall(
        r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
        (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
    ):
        value = int(value, 16)
        if symbols.setdefault(name, value) != value:
            raise ValueError(f"conflicting trial/module binding: {name}")
    symbols.update(RandomSeed=0x800CBE38)
    handler = symbols["ItemHandlers"] - 0x80011800 + 2 * 4
    if (
        struct.unpack_from("<I", images["trial.exe"][0], handler)[0]
        != symbols["ControlCaltrops"]
    ):
        raise ValueError("trial handler 2 no longer names ControlCaltrops")
    sources = independent_sources(symbols)
    start = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    sources += independent_sources(symbols, MODULE, start_address=start)
    exact_units = len(sources)
    draft_address = 0x810F0000
    draft = compile_fixture(
        ROOT / "nonmatching/game.exe/caltrop_spawn.c", draft_address, target="trial.exe"
    )
    if len(draft) != 836:
        raise ValueError("trial caltrop scatter draft extent changed")
    sources.append((draft_address, draft, [(symbols["SpawnActorCaltrops"], 0)]))
    gp = int(specs["trial.exe"]["gp"], 0)
    machines = [
        caltrops.CaltropMachine(images["trial.exe"][index], symbols=symbols, gp=gp)
        for index in range(2)
    ]
    machines.append(
        caltrops.CaltropMachine(
            images["trial.exe"][0], symbols=symbols, gp=gp, sources=sources
        )
    )
    for index, machine in enumerate(machines):
        put(machine, int(specs[MODULE]["load"], 0), images[MODULE][index % 2])
    math = GrappleMath(images["trial.exe"][0], symbols=symbols, gp=gp)
    spawns, traps, controllers = caltrops.checks(machines, math, symbols)
    steps = caltrops.sequences(machines, math, symbols)
    constructed, ticks = dispatch_sequences(machines, math, symbols)
    print(
        f"Trial caltrops: {spawns} scatter draft cases ({traps} normalization traps), {controllers} controls, "
        f"{steps} carried steps, {constructed} four-item scatters and {ticks} dispatcher ticks "
        f"pass retail/rebuilt/independent C with {exact_units} exact source units and one separate draft",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP caltrop records through trial: {caltrops.replay(machines, math, args.private, args.volume, symbols)} pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
