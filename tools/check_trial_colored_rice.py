#!/usr/bin/env python3
"""Check trial colored-rice placement, reservation quirks and real dispatch.

All exact executable/module units link independently. Pool/collision ownership,
notifications, refresh and SDK math run; owned terrain/attachment replies and
final drawing/actions/audio are supplied. Optional existing JP records run real
terrain. These fixtures and reused CPU records are not ordinary-play evidence.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

import check_colored_rice as rice
from check_effect_pool import patch, run, word
from check_geometry import ROOT
from check_graphics import put
from check_grapple_launch import GrappleMath
from check_item_pool import ACTOR, POOL, STRIDE
from check_sprite_spawns import half
from check_trial_engine import bindings, independent_sources
from check_trial_surfaces import extend_region

MODULE = "trial/datamng.bin"


def dispatch_sequence(machines, math, symbols):
    expected = rice.prepare(machines, math, place=True, color=0, symbols=symbols)
    for name in ("HeldItemModel", "ItemAimTicks"):
        extend_region(machines, expected.state, symbols[name] - 8, 20)
        word(expected.state, symbols[name], 0, machines)
    places = ticks = resets = 0

    def place():
        nonlocal places
        rice.step(machines, expected, symbols["PlaceActorColoredRice"])
        places += 1

    def dispatch():
        nonlocal ticks
        expected.events.clear()
        expected.indices.clear()
        for machine in machines:
            machine.height, machine.material = expected.height, expected.material
            machine.indices.clear()
        slot = symbols["ItemList"]
        while slot := expected.value(slot + 4):
            expected.control_rice(slot)
        word(expected.state, symbols["ItemAimTicks"], 0)
        run(machines, expected.state, symbols["UpdateItems"], events=expected.events)
        ticks += 1

    def reset():
        nonlocal resets
        expected.events.clear()
        expected.indices.clear()
        expected.reset()
        run(machines, expected.state, symbols["ResetItems"], events=expected.events)
        resets += 1

    for _ in range(6):
        place()
    if expected.value(symbols["ItemFreeCursor"]) != symbols["ItemFreeSlots"] + 20:
        raise ValueError("full color table no longer prevents a sixth allocation")
    dispatch()
    dispatch()
    own = symbols["ActorCollisions"] + expected.read(POOL + 102, "<h") * 48
    contact = symbols["ActorCollisions"] + 63 * 48
    half(expected.state, contact + 26, 0x2000, machines)
    word(expected.state, contact + 36, ACTOR, machines)
    word(expected.state, own + 16, 1, machines)
    patch(expected.state, own + 40, struct.pack("<Q", 1 << 63), machines)
    word(expected.state, ACTOR, 0x100, machines)
    dispatch()
    if (
        expected.value(symbols["ItemMarkerPositions"])
        or expected.value(symbols["ItemList"] + 4) != POOL
    ):
        raise ValueError(
            "blocked owner no longer releases its color while retaining the item"
        )
    place()
    replacement = POOL + 5 * STRIDE
    if expected.value(symbols["ItemMarkerPositions"]) != replacement + 40:
        raise ValueError("released color was not reserved by the replacement item")
    word(expected.state, ACTOR, 0, machines)
    dispatch()
    if (
        expected.value(symbols["ItemMarkerPositions"])
        or expected.value(replacement + 2, "<h") != 8
    ):
        raise ValueError(
            "collecting the older item no longer clears its replacement's reservation"
        )
    place()
    expected.material = 0x200
    dispatch()
    if expected.value(symbols["ItemList"] + 4) or not all(
        expected.value(symbols["ItemMarkerPositions"] + i * 4) for i in range(5)
    ):
        raise ValueError("water removal no longer retains all five stale reservations")
    place()
    if expected.value(symbols["ItemList"] + 4):
        raise ValueError("stale reservations no longer prevent placement")
    reset()
    expected.material = 0
    place()
    if not expected.value(symbols["ItemMarkerPositions"]):
        raise ValueError("reset did not permit color reuse")
    expected.material = 0x200
    dispatch()
    reset()
    dispatch()
    dispatch()
    return places, ticks, resets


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
                f"run the exact {target} build before trial colored-rice checks"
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
    handler = symbols["ItemHandlers"] - 0x80011800 + 8 * 4
    if (
        struct.unpack_from("<I", images["trial.exe"][0], handler)[0]
        != symbols["ControlColoredRice"]
    ):
        raise ValueError("trial handler 8 no longer names ControlColoredRice")
    sources = independent_sources(symbols)
    start = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    sources += independent_sources(symbols, MODULE, start_address=start)
    gp = int(specs["trial.exe"]["gp"], 0)
    machines = [
        rice.RiceMachine(images["trial.exe"][index], symbols=symbols, gp=gp)
        for index in range(2)
    ]
    machines.append(
        rice.RiceMachine(
            images["trial.exe"][0], symbols=symbols, gp=gp, sources=sources
        )
    )
    for index, machine in enumerate(machines):
        put(machine, int(specs[MODULE]["load"], 0), images[MODULE][index % 2])
    math = GrappleMath(images["trial.exe"][0], symbols=symbols, gp=gp)
    places, controls = rice.checks(machines, math, symbols)
    steps = rice.lifecycle(machines, math, symbols)
    dispatched = dispatch_sequence(machines, math, symbols)
    print(
        f"Trial colored rice: {places} placement cases, {controls} controls, {steps} carried steps; "
        f"{dispatched[0]} placements / {dispatched[1]} dispatcher ticks / {dispatched[2]} resets "
        f"pass retail/rebuilt/independent C with {len(sources)} exact executable/module source units",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP marker records through trial: {rice.replay(machines, math, args.private, args.volume, symbols)} pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
