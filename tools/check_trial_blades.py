#!/usr/bin/env python3
"""Check trial blade controller drafts with the real collision and AI module.

The complete exact executable/module source sets and both separate controller
drafts execute independently. Owned cases supply flight/projection replies;
optional existing JP records execute actual scaled motion and terrain resources.
Final graphics, impact and sound remain supplied. This is not ordinary play.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

from build import compile_fixture
import check_blade_control as blades
from check_geometry import ROOT
from check_graphics import put
from check_grapple_launch import GrappleMath
from check_trial_engine import bindings, independent_sources

MODULE = "trial/datamng.bin"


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
            raise ValueError(f"run the exact {target} build before trial blade checks")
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
    sources = independent_sources(symbols)
    start = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    sources += independent_sources(symbols, MODULE, start_address=start)
    exact_units = len(sources)
    for index, (name, source, size) in enumerate(
        (
            ("ControlShuriken", "shuriken_control", 1524),
            ("ControlKunai", "kunai_control", 1176),
        )
    ):
        at = symbols["ItemHandlers"] - 0x80011800 + index * 4
        if struct.unpack_from("<I", images["trial.exe"][0], at)[0] != symbols[name]:
            raise ValueError(f"trial handler {index} no longer names {name}")
        address = 0x810F0000 + index * 0x1000
        code = compile_fixture(
            ROOT / f"nonmatching/game.exe/{source}.c", address, target="trial.exe"
        )
        if len(code) != size:
            raise ValueError(f"trial {source} draft extent changed")
        sources.append((address, code, [(symbols[name], 0)]))
    gp = int(specs["trial.exe"]["gp"], 0)
    machines = [
        blades.FlightMachine(images["trial.exe"][index], symbols=symbols, gp=gp)
        for index in range(2)
    ]
    machines.append(
        blades.FlightMachine(
            images["trial.exe"][0], symbols=symbols, gp=gp, sources=sources
        )
    )
    for index, machine in enumerate(machines):
        put(machine, int(specs[MODULE]["load"], 0), images[MODULE][index % 2])
    math = GrappleMath(images["trial.exe"][0], symbols=symbols, gp=gp)
    count, traps = blades.cases(machines, math, symbols)
    steps = blades.sequences(machines, math, symbols)
    dispatched = blades.sequences(machines, math, symbols, dispatch=True)
    print(
        f"Trial blade drafts: {count} cases ({traps} normalization traps), {steps} carried steps, {dispatched} dispatcher ticks "
        f"pass retail/rebuilt/independent C with {exact_units} exact source units and two separate drafts",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP blade records through trial: {dict(blades.replay(machines, math, args.private, args.volume, symbols))} pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
