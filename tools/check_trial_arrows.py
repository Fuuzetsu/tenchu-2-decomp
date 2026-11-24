#!/usr/bin/env python3
"""Check trial arrows, variant constructors, bone embedding and real dispatch.

All exact executable/module units link independently. Pool/collision ownership,
SDK math and bounded GTE composition run. Owned flight outcomes and final
drawing/impact/audio are supplied. Optional JP records run actual terrain/motion,
checking the recorder's collision boundary and the real helper separately.
These instruction fixtures are not ordinary-play or rendered-pixel evidence.
"""

import argparse
from functools import partial
import hashlib
import json
from pathlib import Path
import re
import struct

import check_arrows as arrows
from check_blade_control import PARTS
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
    launches = ticks = 0
    for ending in ("ground", "body", "stopped"):
        expected = arrows.prepare(
            machines,
            math,
            symbols=symbols,
            fire_variant=False,
            launch=True,
            distance=5000,
        )
        arrows.step(machines, expected, symbols["SpawnArrow"])
        launches += 1
        for name in ("HeldItemModel", "CameraMode", "ItemAimTicks"):
            extend_region(machines, expected.state, symbols[name] - 8, 20)
            word(expected.state, symbols[name], 0, machines)

        def dispatch(result=0):
            nonlocal ticks
            expected.events.clear()
            expected.indices.clear()
            for machine in machines:
                machine.motion_result = result
                machine.indices.clear()
            if expected.value(symbols["ItemList"] + 4):
                handler = expected.read(POOL + 2, "<h")
                if handler == 16:
                    expected.control(result)
                elif handler == 17:
                    expected.embedded()
                else:
                    raise ValueError(f"unexpected carried arrow handler: {handler}")
            word(expected.state, symbols["ItemAimTicks"], 0)
            run(
                machines, expected.state, symbols["UpdateItems"], events=expected.events
            )
            ticks += 1

        for _ in range(12):
            dispatch()
        if ending == "ground":
            dispatch(1)
        else:
            contact = symbols["ActorCollisions"] + 2 * 48
            own = symbols["ActorCollisions"] + expected.read(POOL + 102, "<h") * 48
            word(expected.state, contact, PARTS + 2 * 88, machines)
            half(
                expected.state,
                contact + 26,
                0x2000 if ending == "body" else 0x1000,
                machines,
            )
            word(expected.state, own + 16, 1, machines)
            patch(expected.state, own + 40, struct.pack("<Q", 1 << 2), machines)
            dispatch()
            if ending == "stopped":
                dispatch()
        if expected.read(POOL + 2, "<h") != 17:
            raise ValueError("actual dispatcher did not hand off to embedded arrow")
        for _ in range(152):
            dispatch()
        if [event[0] for event in expected.events] != ["remove", "draw"]:
            raise ValueError(
                "embedded arrow changed final dispatcher removal/draw order"
            )
        if expected.value(symbols["ItemList"] + 4):
            raise ValueError("expired arrow remained in the live list")
        dispatch()
        dispatch()
    return launches, ticks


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
            raise ValueError(f"run the exact {target} build before trial arrow checks")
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
    for index, name in ((16, "ControlArrow"), (17, "ControlEmbeddedArrow")):
        at = symbols["ItemHandlers"] - 0x80011800 + index * 4
        if struct.unpack_from("<I", images["trial.exe"][0], at)[0] != symbols[name]:
            raise ValueError(f"trial handler {index} no longer names {name}")
    sources = independent_sources(symbols)
    start = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    sources += independent_sources(symbols, MODULE, start_address=start)
    gp = int(specs["trial.exe"]["gp"], 0)
    machines = [
        arrows.ArrowMachine(images["trial.exe"][index], symbols=symbols, gp=gp)
        for index in range(2)
    ]
    machines.append(
        arrows.ArrowMachine(
            images["trial.exe"][0], symbols=symbols, gp=gp, sources=sources
        )
    )
    for index, machine in enumerate(machines):
        put(machine, int(specs[MODULE]["load"], 0), images[MODULE][index % 2])
    math = GrappleMath(images["trial.exe"][0], symbols=symbols, gp=gp)
    variants = (
        (symbols["SpawnPoisonArrow"], 0x505A),
        (symbols["SpawnNonWeaponArrow"], 0x1056),
    )
    arrows.install_variant_checks(machines, variants)
    counts, traps = arrows.checks(machines, math, symbols, fire_variant=False)
    steps = arrows.lifecycle(machines, math, symbols, fire_variant=False)
    variant_count, variant_traps = arrows.variant_cases(
        machines,
        math,
        partial(arrows.prepare, symbols=symbols, fire_variant=False),
        variants,
        symbols,
    )
    launched, ticks = dispatch_sequences(machines, math, symbols)
    print(
        f"Trial arrows: {counts[0]} launches, {counts[1]} controls, {counts[2]} embedded updates ({traps} SDK traps), "
        f"{steps} lifetime/recycling steps, {variant_count} variants ({variant_traps} traps), "
        f"{launched} carried launches / {ticks} dispatcher ticks pass retail/rebuilt/independent C "
        f"with {len(sources)} exact executable/module source units",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP arrow records through trial: {dict(arrows.replay(machines, math, args.private, args.volume, symbols, fire_variant=False))} pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
