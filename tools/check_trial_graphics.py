#!/usr/bin/env python3
"""Check trial graphics ownership, presentation policy and shared source.

Reuses the existing TIM, background, initialization, frame and DMA-chain cases.
Actual allocation, TIM/texture-page SDK code, work pointers, table descriptors
and compaction execute. GPU submission, table fill, VSync, font setup and file
contents remain supplied boundaries; no rendered pixels or ordinary play follow.
"""

import hashlib
import json

import check_backgrounds as backgrounds
from check_geometry import ROOT
import check_graphics as graphics
import check_graphics_init as initialization
import check_ordering as ordering
import check_presentation as presentation
from check_trial_engine import TrialMachine, bindings, independent_sources


def check():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before graphics checks")
    symbols = bindings()
    symbols.update(
        MemoryBase=0x800DB000,
        MemoryCapacity=0x483FE,
        BackgroundHeap=0x800DB100,
        BackgroundBuffer=0x800DB108,
        BackgroundMap=0x800DB134,
        SDKVideoMode=0x8007C8E4,
        SDKWorkBase=0x800CA848,
        ClearOTagR=0x8005EE08,
        FixtureOrderingTags=presentation.TAGS,
    )
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (rebuilt, sources))

    def factory(row):
        image, code = row
        return TrialMachine(image, symbols, gp, code)

    counts = {}
    for label, cases in (
        ("TIM/palette", graphics.check_images),
        ("sprites", graphics.check_sprites),
        ("TIM bundles", graphics.check_bundles),
        ("loading screen", graphics.check_loading),
    ):
        counts[label] = cases(images, symbols, factory)
        print(
            f"Trial {label}: {counts[label]} retail/rebuilt/independent cases pass",
            flush=True,
        )

    resources = [
        backgrounds.BackgroundMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["backgrounds"] = backgrounds.check(resources, symbols)
    frames = [
        initialization.InitMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    for label, cases in (
        ("presentation policy", presentation.check_policy),
        ("presentation callbacks", presentation.check_callbacks),
        ("graphics initialization", initialization.check_defaults),
        ("initialization callbacks", initialization.check_callbacks),
        ("initialized frames", initialization.check_frames),
    ):
        counts[label] = cases(frames)
        print(
            f"Trial {label}: {counts[label]} retail/rebuilt/independent cases pass",
            flush=True,
        )
    integrated, carried = presentation.check_integration(frames)
    counts["table integration"], counts["carried frames"] = integrated, carried
    counts["ordering chains"] = ordering.check(
        [factory(row) for row in images], symbols
    )
    print(
        f"Trial graphics: {sum(counts.values())} owned cases pass; {counts}", flush=True
    )


if __name__ == "__main__":
    check()
