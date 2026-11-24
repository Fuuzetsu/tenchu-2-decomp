#!/usr/bin/env python3
"""Check trial spear traps, status clouds and delayed gun impacts.

Complete exact executable/module source packs link independently. Real item and
collision ownership, SDK math, iteration and AI alert publication execute. Owned
motion/traces, posed attachments and final drawing/effects/audio are boundaries.
Optional existing JP records run actual terrain/motion; these are instruction
fixtures and reused records, not ordinary-play captures or rendered evidence.
"""

import argparse
from functools import partial
import hashlib
import itertools
import json
from pathlib import Path
import re
import struct

import check_arrows as arrows
from check_blade_control import PARTS
from check_effect_pool import patch, run, word
from check_geometry import ROOT, signed
from check_graphics import put
from check_grapple_launch import GrappleMath
import check_guns as guns
from check_item_pool import POOL, STRIDE
from check_pickup_control import ACTOR_B
import check_spear_traps as spears
from check_sprite_spawns import half
import check_status_cloud as clouds
from check_trial_engine import bindings, independent_sources
from check_trial_surfaces import extend_region

MODULE = "trial/datamng.bin"


def dispatcher_state(machines, expected, symbols):
    for name in ("HeldItemModel", "CameraMode", "ItemAimTicks"):
        extend_region(machines, expected.state, symbols[name] - 8, 20)
        word(expected.state, symbols[name], 0, machines)


def body_contact(machines, expected, symbols):
    own = symbols["ActorCollisions"] + expected.read(POOL + 102, "<h") * 48
    contact = symbols["ActorCollisions"] + 2 * 48
    word(expected.state, contact, PARTS + 2 * 88, machines)
    half(expected.state, contact + 26, 0x2000, machines)
    word(expected.state, own + 16, 1, machines)
    patch(expected.state, own + 40, struct.pack("<Q", 1 << 2), machines)


def dispatch(machines, expected, symbols, control, *, result=0):
    expected.events.clear()
    if hasattr(expected, "indices"):
        expected.indices.clear()
    for machine in machines:
        if hasattr(machine, "indices"):
            machine.indices.clear()
        machine.motion_result = result
    slot = symbols["ItemList"]
    while slot := expected.value(slot + 4):
        control(slot)
    word(expected.state, symbols["ItemAimTicks"], 0)
    run(machines, expected.state, symbols["UpdateItems"], events=expected.events)


def spear_dispatch(machines, math, symbols):
    launches = ticks = 0
    for poisoned, contact_age in itertools.product((False, True), (0, 7, 39)):
        expected = spears.prepare(machines, math, launch=True, symbols=symbols)
        dispatcher_state(machines, expected, symbols)
        for _ in range(2):
            if poisoned:
                arrows.variant_step(
                    machines, expected, symbols["SpawnPoisonSpearTrap"], 0x505A
                )
            else:
                spears.step(machines, expected, symbols["SpawnSpearTrap"])
            launches += 1
            initial_velocity = expected.velocity()
            if expected.read(POOL + 8) or expected.read(POOL + 2, "<h") != 18:
                raise ValueError("recycled spear retained its previous age/handler")
            for age in range(1, 41):
                if age == contact_age:
                    body_contact(machines, expected, symbols)
                # The controller deliberately ignores all motion return values.
                result = (-1, 0, 1)[age % 3]
                dispatch(
                    machines,
                    expected,
                    symbols,
                    lambda slot: expected.control(result),
                    result=result,
                )
                ticks += 1
                events = [event[0] for event in expected.events]
                if events.count("motion") != (age <= 5 or 36 <= age <= 39):
                    raise ValueError("dispatcher changed spear movement timing")
                if events.count("draw") != 1:
                    raise ValueError("dispatcher dropped a spear draw")
                if age == 35 and expected.velocity() != tuple(
                    signed(-value) for value in initial_velocity
                ):
                    raise ValueError("dispatcher changed spear reversal")
                if bool(expected.value(symbols["ItemList"] + 4)) != (age < 40):
                    raise ValueError("dispatcher changed spear expiry")
                if age == 40 and (
                    events.count("remove") != 1
                    or events.index("remove") > events.index("draw")
                ):
                    raise ValueError("spear stopped drawing after final removal")
            for _ in range(2):
                dispatch(machines, expected, symbols, lambda slot: expected.control(0))
                ticks += 1
                if expected.events:
                    raise ValueError("expired spear still dispatched")
    return launches, ticks


def cloud_dispatch(machines, symbols):
    launches = ticks = 0
    expected = clouds.prepare(machines, launch=True, symbols=symbols)
    dispatcher_state(machines, expected, symbols)
    for cycle in range(2):
        for name in clouds.ENTRY_NAMES[:3]:
            clouds.step(machines, expected, symbols[name])
            launches += 1
        for age in range(1, 82):
            dispatch(machines, expected, symbols, expected.control)
            ticks += 1
            emitted = [event for event in expected.events if event[0] == "cloud"]
            if [event[-1] for event in emitted] != ([2, 1, 0] if age == 1 else []):
                raise ValueError("dispatcher changed cloud variant emission")
            if bool(expected.value(symbols["ItemList"] + 4)) != (age < 81):
                raise ValueError("dispatcher changed cloud expiry")
            for index in range(3):
                slot = POOL + index * STRIDE
                if expected.read(slot + 8) != age:
                    raise ValueError("multi-cloud dispatch skipped an item")
                collider = symbols["ActorCollisions"] + (cycle * 3 + index) * 48
                if 33 <= age <= 80:
                    extent = min(age, 64) << 6
                    if tuple(
                        expected.read(collider + 28 + j * 2, "<h") for j in range(3)
                    ) != (extent, 4000, extent):
                        raise ValueError("dispatcher changed retained cloud expansion")
        if [event[0] for event in expected.events] != ["collision", "remove"] * 3:
            raise ValueError("cloud list changed removal order")
        for _ in range(2):
            dispatch(machines, expected, symbols, expected.control)
            ticks += 1
            if expected.events:
                raise ValueError("expired cloud still dispatched")
    return launches, ticks


def gun_dispatch(machines, math, symbols):
    launches = ticks = 0
    for target, hit, contact in itertools.product(
        (0, ACTOR_B), (False, True), (False, True)
    ):
        expected = guns.prepare(
            machines,
            math,
            launch=True,
            target=target,
            reply=symbols["ItemAimTracePosition"] if hit else 0,
            symbols=symbols,
        )
        dispatcher_state(machines, expected, symbols)
        for _ in range(2):
            guns.step(machines, expected, symbols["FireActorGun"])
            launches += 1
            for age in range(1, 4):
                if age == 3 and contact:
                    body_contact(machines, expected, symbols)
                dispatch(machines, expected, symbols, lambda slot: expected.control(0))
                ticks += 1
                if age < 3 and expected.events:
                    raise ValueError("dispatcher shortened gun contact delay")
            names = [event[0] for event in expected.events]
            if names[-2:] != ["collision", "remove"] or ("alert" in names) == contact:
                raise ValueError("gun expiry changed collision or alert publication")
            if expected.value(symbols["ItemList"] + 4):
                raise ValueError("expired gun remained live")
            for _ in range(2):
                dispatch(machines, expected, symbols, lambda slot: expected.control(0))
                ticks += 1
                if expected.events:
                    raise ValueError("expired gun still dispatched")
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
            raise ValueError(f"run the exact {target} build before trial trap checks")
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
    for index, name in (
        (18, "ControlSpearTrap"),
        (20, "ControlStatusCloud"),
        (22, "ControlGun"),
    ):
        at = symbols["ItemHandlers"] - 0x80011800 + index * 4
        if struct.unpack_from("<I", images["trial.exe"][0], at)[0] != symbols[name]:
            raise ValueError(f"trial handler {index} no longer names {name}")
    sources = independent_sources(symbols)
    start = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    sources += independent_sources(symbols, MODULE, start_address=start)
    gp = int(specs["trial.exe"]["gp"], 0)
    math = GrappleMath(images["trial.exe"][0], symbols=symbols, gp=gp)
    for kind, cls in (
        ("spear", spears.SpearMachine),
        ("cloud", clouds.CloudMachine),
        ("gun", guns.GunMachine),
    ):
        machines = [
            cls(images["trial.exe"][i], symbols=symbols, gp=gp) for i in range(2)
        ]
        machines.append(
            cls(images["trial.exe"][0], symbols=symbols, gp=gp, sources=sources)
        )
        for i, machine in enumerate(machines):
            put(machine, int(specs[MODULE]["load"], 0), images[MODULE][i % 2])
        if kind == "spear":
            variants = ((symbols["SpawnPoisonSpearTrap"], 0x505A),)
            arrows.install_variant_checks(machines, variants)
            launch, control, traps = spears.checks(machines, math, symbols)
            steps = spears.lifecycle(machines, math, symbols)
            variant_count, variant_traps = arrows.variant_cases(
                machines,
                math,
                partial(spears.prepare, symbols=symbols),
                variants,
                symbols,
            )
            carried, ticks = spear_dispatch(machines, math, symbols)
            print(
                f"Trial spears: {launch} launches / {control} controls ({traps} SDK traps), {steps} lifetime steps, {variant_count} variants ({variant_traps} traps), {carried} carried launches / {ticks} dispatcher ticks pass",
                flush=True,
            )
            if args.private:
                count, steps, changes = spears.replay(
                    machines, math, args.private, args.volume, symbols
                )
                print(
                    f"Existing JP spears through trial: {count} records / {steps} terrain lifetime steps pass; {changes} documented capture-boundary cue differences",
                    flush=True,
                )
        elif kind == "cloud":
            launch, control = clouds.checks(machines, symbols)
            steps = clouds.lifecycle(machines, symbols)
            carried, ticks = cloud_dispatch(machines, symbols)
            print(
                f"Trial clouds: {launch} launches / {control} controls, {steps} lifetime steps, {carried} carried launches / {ticks} dispatcher ticks pass",
                flush=True,
            )
            if args.private:
                count, steps = clouds.replay(machines, args.private, symbols)
                print(
                    f"Existing JP clouds through trial: {count} lifetimes / {steps} updates pass",
                    flush=True,
                )
        else:
            (launch, control), traps = guns.checks(machines, math, symbols)
            steps = guns.lifecycle(machines, math, symbols)
            carried, ticks = gun_dispatch(machines, math, symbols)
            print(
                f"Trial guns: {launch} launches / {control} controls ({traps} SDK traps), {steps} lifetime steps, {carried} carried launches / {ticks} dispatcher ticks pass",
                flush=True,
            )
            if args.private:
                count, phases = guns.replay(
                    machines, math, args.private, args.volume, symbols
                )
                print(
                    f"Existing JP guns through trial: {count} records pass; (target, zero distance): {dict(phases)}",
                    flush=True,
                )
    print(
        f"All trial trap/gun checks pass retail/rebuilt/independent C with {len(sources)} exact executable/module source units",
        flush=True,
    )


if __name__ == "__main__":
    main()
