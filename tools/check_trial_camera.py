#!/usr/bin/env python3
"""Check shared trial camera helpers with the complete independent source pack.

Owned terrain and placement replies expose thresholds, live reads and arithmetic.
Smoothing also executes real geometry/SDK math across carried mode transitions.
Optional main-game JP records regress the shared camera C units together;
they are not trial captures or evidence of ordinary play.
"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct

import unicorn

from build import compile_fixture
import check_camera_clip as clip
import check_camera_smoothing as smoothing
import check_camera_stealth as stealth
import check_camera_terrain as terrain
import check_camera_update as update
from check_effect_pool import patch, word
from check_geometry import ROOT, SOURCE_ARENA, signed
from check_graphics import put
from check_sprite_spawns import half
from check_trial_engine import bindings, independent_sources

CAMERA_SOURCES = {
    f"src/game.exe/camera_{name}.c"
    for name in ("terrain", "smoothing", "clip", "stealth", "init")
}
ENTRY_NAMES = (
    "GetActorTerrainPitch",
    "PushCameraFromWalls",
    "SmoothCameraVector",
    "MakeCameraDifference",
    "ClipCameraRay",
    "SelectStealthCamera",
    "InitCamera",
)


def carried_smoothing(machines, math, symbols):
    """Retain both acceleration histories while feeding each difference back."""
    expected = smoothing.prepare(machines, math, symbols=symbols)
    ticks = 0
    for mode, action, snap in (
        (0, 0, 1),
        (0, 0, 0),
        (2, 0x104, 0),
        (4, 0x211, 0),
        (4, 0x210, 0),
        (1, 0x104, 0),
        (1, 0x105, 0),
        (14, 0, 0),
        (13, 0, 0),
    ):
        word(expected.state, symbols["CameraMode"], mode, machines)
        half(expected.state, symbols["CameraSnap"], snap, machines)
        half(expected.state, terrain.ACTOR + 120, action, machines)
        for tick in range(16):
            target = tuple(
                signed(value + (tick - 8) * (axis * 113 - 240))
                for axis, value in enumerate(expected.values(smoothing.TARGET, "<6i"))
            )
            patch(
                expected.state, smoothing.TARGET, struct.pack("<6i", *target), machines
            )
            expected.events.clear()
            expected.indices.clear()
            for machine in machines:
                machine.events.clear()
                machine.indices.clear()
            smoothing.check_case(
                machines,
                expected,
                symbols["MakeCameraDifference"],
                (smoothing.SOURCE, smoothing.TARGET, smoothing.DESTINATION),
            )
            source = expected.values(smoothing.SOURCE, "<6i")
            delta = expected.values(smoothing.DESTINATION, "<6i")
            patch(
                expected.state,
                smoothing.SOURCE,
                struct.pack("<6i", *(signed(a + b) for a, b in zip(source, delta))),
                machines,
            )
            ticks += 1
    return ticks


class IntegrationMachine(terrain.CameraMachine):
    def __init__(
        self, image, *, symbols, sources=(), gp=0x8008E464, watched=ENTRY_NAMES[2:]
    ):
        super().__init__(image, symbols=symbols, sources=sources, gp=gp)
        for name in watched:
            original = symbols[name]
            entry = self.routes.get(original, original)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe, begin=entry, end=entry
            )

    def observe(self, cpu, address, size, data):
        self.entries[self.canonical.get(address, address)] += 1


def verified_images(target, specs):
    original = (ROOT / specs[target]["path"]).read_bytes()
    rebuilt = (ROOT / ".build" / target / "image.bin").read_bytes()
    if (
        hashlib.sha256(original).hexdigest() != specs[target]["sha256"]
        or rebuilt != original
    ):
        raise ValueError(f"run the exact {target} build before camera checks")
    return original, rebuilt


def main_regression(directory, volume, specs):
    original, rebuilt = verified_images("game.exe", specs)
    symbols = {
        name: int(value, 16)
        for name, value in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / "config/game.exe.symbols.ld").read_text(),
        )
    }
    symbols["RandomSeed"] = terrain.MAIN_SYMBOLS["RandomSeed"]
    sources, at = [], SOURCE_ARENA
    units = json.loads((ROOT / "config/units.json").read_text())["game.exe"]
    for unit in units:
        if unit["source"] not in CAMERA_SOURCES:
            continue
        options = {}
        if "rodata" in unit:
            options["rodata_address"] = (at + unit["size"] + 15) & ~15
        code = compile_fixture(
            ROOT / unit["source"], at, unit.get("gp_externs", ()), **options
        )
        retail = 0x80011800 + int(unit["start"], 0)
        entries = [
            (symbols[name], symbols[name] - retail) for name in unit["functions"]
        ]
        sources.append((at, code, entries))
        at = (at + len(code) + 15) & ~15
    if len(sources) != 5:
        raise ValueError("main camera regression omitted a shared source unit")
    machines = [
        IntegrationMachine(image, symbols=symbols) for image in (original, rebuilt)
    ]
    machines.append(IntegrationMachine(rebuilt, symbols=symbols, sources=sources))
    for machine in machines:
        put(machine, 0x801FE000, bytes((i * 17 + 33) & 255 for i in range(0x1100)))
    count, calls = terrain.replay(machines, directory, volume, original)
    covered = Counter({name: calls[symbols[name]] for name in ENTRY_NAMES[:-1]})
    if not all(covered.values()):
        raise ValueError("main camera records omitted a shared update helper")
    print(
        f"Main shared camera regression: {count} JP records pass; {dict(covered)}",
        flush=True,
    )
    count = terrain.replay_view(machines, directory)
    print(f"Main SDK camera view: {count} existing JP matrix records pass", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main-private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.main_private) != bool(args.volume):
        parser.error("main camera regression requires both --main-private and --volume")
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    symbols = bindings()
    symbols["RandomSeed"] = 0x800CBE38
    gp = int(specs["trial.exe"]["gp"], 0)
    sources = independent_sources(symbols)
    math = terrain.CameraMath(original, symbols=symbols, gp=gp)
    for fixture, cls in (
        (terrain, terrain.CameraMachine),
        (smoothing, smoothing.SmoothingMachine),
        (clip, clip.ClipMachine),
        (stealth, stealth.StealthMachine),
        (update, update.UpdateMachine),
    ):
        machines = [cls(image, symbols=symbols, gp=gp) for image in (original, rebuilt)]
        machines.append(cls(rebuilt, symbols=symbols, gp=gp, sources=sources))
        counts = (
            fixture.checks(machines, math, symbols)
            if fixture in (terrain, smoothing, clip)
            else fixture.checks(machines, symbols)
        )
        print(f"Trial {fixture.__name__}: {counts} owned cases pass", flush=True)
        if fixture is smoothing:
            count = carried_smoothing(machines, math, symbols)
            print(
                f"Trial smoothing: {count} carried mode-transition ticks pass",
                flush=True,
            )
    print(
        f"Trial camera: retail/rebuilt/all {len(sources)} independent executable source units pass",
        flush=True,
    )
    if args.main_private:
        main_regression(args.main_private, args.volume, specs)


if __name__ == "__main__":
    main()
