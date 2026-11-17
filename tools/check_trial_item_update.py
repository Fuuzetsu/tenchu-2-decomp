#!/usr/bin/env python3
"""Check trial item resources, live dispatch, held models and targeting feedback.

Owned archives/models run through real parsing, allocation and reset code. Files,
GPU upload/sync, world points, aim queries and final drawing are supplied. Carried
grapples additionally run the actual dispatcher and controller to removal. The
initializer and grapple controller are separate complete C drafts, outside exact
coverage. These instruction/state fixtures do not establish ordinary play.
"""

import hashlib
import itertools
import json

from build import compile_fixture
from check_geometry import ROOT
import check_grapple_control as grapple
import check_grapple_launch as launch
import check_item_resources as resources
import check_item_update as update
from check_trial_engine import bindings, independent_sources


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before item update checks")
    symbols = bindings()
    symbols.update(
        RandomSeed=0x800CBE38,
        MemoryBase=0x800DB000,
        MemoryCapacity=0x483FE,
        SDKIdentityMatrix=0x800CA770,
        SDKWorkBase=0x800CA848,
    )
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (original, sources))
    draft = compile_fixture(
        ROOT / "nonmatching/trial.exe/item_init.c",
        0x810F0000,
        ("ItemStorage", "ConcealmentMode"),
        target="trial.exe",
    )
    if len(draft) != 1128:
        raise ValueError("trial item initializer draft extent changed")
    machines = [
        resources.ItemResourceMachine(
            image, symbols=symbols, gp=gp, sources=code, draft=draft if code else None
        )
        for image, code in images
    ]
    counts = {"item images": resources.check_images(machines, symbols)}
    counts["resource lifetimes"] = 0
    for variant, relocated, alias in itertools.product(
        range(3), (False, True), (False, True)
    ):
        resources.loading_case(
            machines,
            variant=variant,
            relocated=relocated,
            alias_mutation=alias,
            symbols=symbols,
            campaign=False,
        )
        counts["resource lifetimes"] += 1
    print(
        f"Trial item resources: {counts} pass including the initializer draft",
        flush=True,
    )
    machines = [
        update.UpdateMachine(
            image, symbols=symbols, gp=gp, sources=code, campaign=False
        )
        for image, code in images
    ]
    math = update.UpdateMachine(original, symbols=symbols, gp=gp, campaign=False)
    counts["dispatch/aiming"] = update.checks(machines, math, symbols, campaign=False)
    counts["held lifetimes"] = update.held_checks(
        machines, math, symbols, campaign=False
    )
    print(f"Trial item dispatcher: {counts}", flush=True)
    draft = compile_fixture(
        ROOT / "nonmatching/game.exe/grapple_control.c",
        grapple.DRAFT,
        ("ActiveGrapple", "GrapplePointCount", "GrappleTicks"),
        target="trial.exe",
    )
    machines = [
        grapple.TravelMachine(
            image, symbols=symbols, gp=gp, sources=code, draft=draft if code else None
        )
        for image, code in images
    ]
    counts["dispatched grapple lifetimes"] = grapple.lifecycle(
        machines,
        launch.GrappleMath(original, symbols=symbols, gp=gp),
        symbols,
        dispatch=True,
    )
    print(
        f"Trial item resources/update: {sum(counts.values())} original/rebuilt/independent "
        f"cases/operations pass: {counts}"
    )


if __name__ == "__main__":
    main()
