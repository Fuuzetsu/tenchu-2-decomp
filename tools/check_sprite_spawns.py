#!/usr/bin/env python3
"""Check hit sparks, stationary flames and burning-actor sprite construction.

Reuses the real effect-pool fixture and saved JP sprite construction records.
Allocation, eviction, registration and memset execute without boundary stubs.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

from check_actor_setup import read
from check_actor_thinking import SEED
from check_effect_pool import STRIDE, WEATHER, patch, run, word
from check_geometry import ROOT, short
from check_graphics import get, put
from check_sprite_effects import decode_sprite, integer
from check_water_effects import POOL, POSITION, WaterMachine, construct, peek, prepare

SPARKS, BURN, FLAME = 0x8003EB88, 0x8003F580, 0x8003F714
ACTOR, MODEL, HEADER = 0x801C0008, 0x801D0008, 0x801D8008
FLAMES, HIT_IMAGE, WEAPON_IMAGE, BURN_PARTS = (
    0x800C5138,
    0x800C5268,
    0x800C5610,
    0x80012A08,
)
IMAGES = {FLAMES + i * 36: 12 + i for i in range(4)} | {HIT_IMAGE: 16, WEAPON_IMAGE: 18}


def setup(machines, count, position, bones=16, seed=1):
    expected, active = prepare(machines, count, position, seed)
    for address, size in (
        (ACTOR, 0x168),
        (MODEL, 92 + 16 * 88),
        (HEADER, 16),
        (FLAMES, 144),
        (HIT_IMAGE, 36),
        (WEAPON_IMAGE, 36),
    ):
        data = bytes((i * 37 + 19) & 255 for i in range(size))
        expected[address - 8] = bytearray(b"\x63" * 8 + data + b"\x36" * 8)
    expected[BURN_PARTS - 8] = bytearray(get(machines[0], BURN_PARTS - 8, 32))
    word(expected, ACTOR + 0x60, MODEL)
    word(expected, MODEL, HEADER)
    patch(expected, HEADER + 6, struct.pack("<h", bones))
    for machine in machines:
        for address, data in expected.items():
            put(machine, address, bytes(data))
    return expected, active


def half(expected, address, value, machines=()):
    patch(expected, address, struct.pack("<h", short(value)), machines)


def sparks(expected, active, source, impact, events):
    record = construct(expected, active, 6, 7, events)
    payload = record + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    patch(expected, payload + 0xC, bytes(6))
    half(expected, payload + 0xCE, 0)
    if impact in (0, 1):
        start, end = (2048, 512) if impact == 0 else (1536, 256)
        patch(expected, payload + 0x20, struct.pack("<4h", start, start, end, end))
        word(expected, payload + 0x2C, HIT_IMAGE if impact == 0 else WEAPON_IMAGE)
    word(expected, payload + 0x28, 1)
    half(expected, payload + 0x12, 1)
    half(expected, payload + 0xCC, 4)
    patch(expected, payload + 0x14, bytes((128, 128, 128)))
    patch(expected, payload + 0x18, bytes(6))
    half(expected, payload + 0xD0, 0)


def set_flame(expected, payload, size, lifetime):
    patch(expected, payload + 0xC, bytes(6))
    half(expected, payload + 0xCE, 0)
    patch(expected, payload + 0x20, struct.pack("<4h", *([short(size)] * 4)))
    patch(
        expected,
        payload + 0x2C,
        struct.pack("<4I", *(FLAMES + i * 36 for i in range(4))),
    )
    word(expected, payload + 0x28, 4)
    half(expected, payload + 0x12, 1)
    half(expected, payload + 0xCC, lifetime)
    patch(expected, payload + 0x14, bytes((128, 128, 128)))
    half(expected, payload + 0xD0, 0)


def flame(expected, active, source, size, lifetime, events):
    payload = construct(expected, active, 6, 7, events) + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    set_flame(expected, payload, size, lifetime)
    half(expected, payload + 0xBC, 0)


def burn(expected, active, parameters, events):
    parts = peek(expected, BURN_PARTS, 14)
    interval, duration = parameters & 65535, short(parameters >> 16)
    for i, part in enumerate(parts):
        model = integer(expected, ACTOR + 0x60, "<I")
        header = integer(expected, model, "<I")
        if part >= integer(expected, header + 6, "<h"):
            continue
        payload = construct(expected, active, 6, 7, events) + 12
        model = integer(expected, ACTOR + 0x60, "<I")
        word(expected, payload + 0xD8, model + 92 + part * 88)
        set_flame(expected, payload, 1024, duration)
        half(expected, payload + 0xBC, (i >> 1) * interval)
        word(expected, payload + 0xD4, -16)


def check_owned(machines):
    positions = (
        (0, 0, 0, 17),
        (-1, -32768, -5, -19),
        (2147483647, -2147483648, -17, 0x12345678),
    )
    impacts = (-2147483648, -1, 0, 1, 2, 65536, 2147483647)
    spark_cases = flame_cases = burn_cases = alias_cases = 0
    for initial, position, impact in itertools.product((0, 61, 62), positions, impacts):
        expected, active = setup(machines, initial, position)
        events = []
        sparks(expected, active, POSITION, impact, events)
        run(machines, expected, SPARKS, (POSITION, impact), events=events)
        spark_cases += 1
    sizes = (-2147483648, -32769, -32768, -1, 0, 1, 1024, 65536, 2147483647)
    lifetimes = (-2147483648, -32769, -1, 0, 1, 32767, 2147483647)
    for initial, size, lifetime in itertools.product((0, 61, 62), sizes, lifetimes):
        expected, active = setup(machines, initial, positions[flame_cases % 3])
        events = []
        flame(expected, active, POSITION, size, lifetime, events)
        run(machines, expected, FLAME, (POSITION, size, lifetime), events=events)
        flame_cases += 1
    parameters = (0, 1, 0xFFFF, 0x00010001, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF)
    for initial, bones, packed in itertools.product(
        (0, 48, 60, 61, 62), (-32768, -1, 0, 1, 4, 8, 14, 15, 32767), parameters
    ):
        expected, active = setup(machines, initial, positions[0], bones)
        events = []
        burn(expected, active, packed, events)
        run(machines, expected, BURN, (ACTOR, packed), events=events)
        burn_cases += 1

    for entry, value in itertools.product((SPARKS, FLAME), (-1, 0, 1, 65536)):
        for initial, source in (
            (0, POOL),
            (0, POOL + 12),
            (61, POOL + 60 * STRIDE),
            (62, POOL + 4 * STRIDE + 12),
        ):
            expected, active = setup(machines, initial, positions[2])
            events = []
            if entry == SPARKS:
                sparks(expected, active, source, value, events)
                args = (source, value)
            else:
                flame(expected, active, source, value, -32769, events)
                args = (source, value, -32769)
            run(machines, expected, entry, args, events=events)
            alias_cases += 1
    for initial in (0, 61):
        expected, active = setup(machines, initial, positions[0])
        header = POOL + initial * STRIDE + 6
        word(expected, MODEL, header, machines)
        half(expected, header + 6, 16, machines)
        events = []
        burn(expected, active, 0x1234FFFF, events)
        run(machines, expected, BURN, (ACTOR, 0x1234FFFF), events=events)
        if len(active) != initial + 1:
            raise ValueError("burn did not reread the model count after allocation")
        alias_cases += 1
    for victim, packed in itertools.product((0, 61), parameters):
        expected, active = setup(machines, 62, positions[0])
        for i, record in enumerate(active):
            word(expected, record, 4 if i == victim else i % 4, machines)
        events = []
        burn(expected, active, packed, events)
        run(machines, expected, BURN, (ACTOR, packed), events=events)
        burn_cases += 1
    return spark_cases, flame_cases, burn_cases, alias_cases


def decode(machine, record):
    parent = read(machine, record + 12 + 0xD8, "<I")[0]
    parent = None if parent == 0 else (parent - MODEL - 92) // 88 + 1
    return {"Sprites": decode_sprite(machine, record, parent, IMAGES)}


def replay(machines, directory):
    records = calls = descriptors = 0
    for filename in (
        "jp-sprite-oracle.jsonl",
        "jp-sleep-gas-oracle.jsonl",
        "jp-powder-particles-oracle.jsonl",
    ):
        with (directory / filename).open() as rows:
            for line in rows:
                row = json.loads(line)
                if not row["commands"] or any(
                    c["name"] not in ("flash", "burn") for c in row["commands"]
                ):
                    continue
                expected, active = setup(
                    machines, 0, (0, 0, 0, 0), row["bones"], row["seed"]
                )
                half(expected, WEATHER, int(row["hidden"]), machines)
                for command in row["commands"]:
                    events = []
                    if command["name"] == "flash":
                        patch(
                            expected,
                            POSITION,
                            struct.pack("<4i", *command["position"], 0),
                            machines,
                        )
                        sparks(expected, active, POSITION, command["kind"], events)
                        entry, args = SPARKS, (POSITION, command["kind"])
                    else:
                        packed = (command["duration"] << 16) | command["interval"]
                        burn(expected, active, packed, events)
                        entry, args = BURN, (ACTOR, packed)
                    run(machines, expected, entry, args, events=events)
                    calls += 1
                for machine in machines:
                    if [decode(machine, record) for record in active] != row[
                        "before"
                    ] or read(machine, SEED, "<I")[0] != row["seed_after"]:
                        raise ValueError(
                            f"saved JP sprite construction differs: {filename}, record {records}"
                        )
                records += 1
                descriptors += len(active)
    return records, calls, descriptors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError(
            "run the exact GAME.EXE build before sprite construction checks"
        )
    machines = [WaterMachine(original), WaterMachine(rebuilt)]
    sparks, flames, burns, aliases = check_owned(machines)
    print(
        f"Sprite construction: {sparks} hit-spark, {flames} stationary-flame, {burns} actor-burn and {aliases} alias cases pass",
        flush=True,
    )
    if args.private:
        records, calls, descriptors = replay(machines, args.private)
        print(
            f"Existing JP sprite oracles: {records} construction records / {calls} calls / {descriptors} descriptors pass"
        )


if __name__ == "__main__":
    main()
