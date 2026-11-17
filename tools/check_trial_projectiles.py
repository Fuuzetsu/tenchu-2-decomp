#!/usr/bin/env python3
"""Check trial aiming, shuriken/kunai launches and complete grapple behavior.

Real item/effect pools, collision ownership, terrain cells, normalization,
trigonometry, square roots and clamps execute. World attachments, projection,
final model/line drawing, impact effects and sound are supplied boundaries.
The grapple controller runs as a separate complete nonmatching C draft; these
owned instruction checks do not establish ordinary play or rendered pixels.
"""

import hashlib
import json

from build import compile_fixture
import check_blade_launch as blades
from check_geometry import ROOT
import check_grapple_control as grapple
import check_grapple_launch as launch
import check_item_aim_trace as aim
from check_trial_engine import bindings, independent_sources


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before projectile checks")
    symbols = bindings()
    symbols.update(RandomSeed=0x800CBE38, SDKWorkBase=0x800CA848)
    handler = (
        symbols["ItemHandlers"] - int(spec["load"], 0) + spec["header_size"] + 6 * 4
    )
    if (
        int.from_bytes(original[handler : handler + 4], "little")
        != symbols["ControlGrapple"]
    ):
        raise ValueError(
            "trial grapple handler table no longer names the reviewed controller"
        )
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (original, sources))
    counts = {}
    machines = [
        aim.AimMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["supplied aim"] = aim.supplied_checks(
        machines, aim.AimMachine(original, symbols=symbols, gp=gp), symbols
    )
    counts["real-cell aim"] = aim.map_checks(machines, symbols)
    print(f"Trial item aiming: {counts}", flush=True)
    math = launch.GrappleMath(original, symbols=symbols, gp=gp)
    machines = [
        launch.GrappleMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["grapple launches"], traps = launch.checks(machines, math, symbols)
    counts["grapple helpers"] = launch.helpers(machines, math, symbols)
    print(
        f"Trial grapple launch: {counts['grapple launches']} cases / {traps} SDK traps; "
        f"{counts['grapple helpers']} helper sequences pass",
        flush=True,
    )
    machines = [
        blades.BladeMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["blade launches"], traps = blades.cases(machines, math, symbols)
    counts["carried blade ownership"] = blades.lifecycle(machines, math, symbols)
    print(
        f"Trial blade launch: {counts['blade launches']} cases / {traps} SDK traps; "
        f"{counts['carried blade ownership']} carried launches pass",
        flush=True,
    )
    draft = compile_fixture(
        ROOT / "nonmatching/game.exe/grapple_control.c",
        grapple.DRAFT,
        ("ActiveGrapple", "GrapplePointCount", "GrappleTicks"),
        target="trial.exe",
    )
    if len(draft) != 1284:
        raise ValueError("independent trial grapple draft extent changed")
    machines = [
        grapple.TravelMachine(
            image,
            symbols=symbols,
            gp=gp,
            sources=code,
            draft=draft if code else None,
        )
        for image, code in images
    ]
    counts["grapple control"], traps = grapple.control_cases(machines, math, symbols)
    counts["rope/trails"] = grapple.rope_cases(machines, math, symbols)
    counts["carried grapples"] = grapple.lifecycle(machines, math, symbols)
    print(
        f"Trial grapple control: {counts['grapple control']} cases / {traps} SDK traps; "
        f"{counts['rope/trails']} rope/trail cases / {counts['carried grapples']} carried steps pass",
        flush=True,
    )
    print(
        f"Trial projectiles: {sum(counts.values())} original/rebuilt/independent "
        f"cases/steps pass (including the grapple controller draft): {counts}"
    )


if __name__ == "__main__":
    main()
