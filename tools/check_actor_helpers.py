#!/usr/bin/env python3
"""Check loot/RNG, texture classes, collision lifecycle and equip context.

Optional private replay reuses the PC port's existing JP loot oracle records.
Collision lifecycle checks also run independently linked matching C.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import (
    ActorMachine,
    COLLISION_COUNT,
    COLLISIONS,
    get,
    put,
    read,
    write,
)
from check_geometry import ROOT, short

ACTOR = 0x80110000
MODEL = 0x80120000
PART = MODEL + 0x5C
LOOT = 0x800D812C
ITEMS = 0x8008E7E0
SEED = 0x800D05E0
SET_INVENTORY = 0x8001BCD4
TEXTURE_KIND = 0x8001BE78
SET_COLLISION = 0x8001EB44
SET_PART = 0x8002E8F8
SET_WEAPON = 0x8001F728
SOURCE = 0x801A0000


class CollisionOverflow(Exception):
    pass


class HelperMachine(ActorMachine):
    def __init__(self, image):
        super().__init__(image)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.overflow, begin=0x80014ACC, end=0x80014ACC
        )

    def overflow(self, cpu, address, size, data):
        if cpu.reg_read(mips.UC_MIPS_REG_A0) != 0x800128CC:
            raise ValueError("unexpected fatal error")
        raise CollisionOverflow


def load_campaign_data(machines):
    """Reload the verified original/rebuilt module after synthetic table cases."""
    spec = json.loads((ROOT / "config/images.json").read_text())["game/datamng.bin"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game/datamng.bin/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact game data-module build before table checks")
    for machine, data in zip(machines, (original, rebuilt), strict=True):
        put(machine, int(spec["load"], 0), data)


def loot_inventory(kind, amounts, items, seed):
    inventory = bytearray(21)

    def random15():
        nonlocal seed
        seed = (seed * 1103515245 + 12345) & 0xFFFFFFFF
        return (seed >> 16) & 32767

    if kind & 0xF0 in (0x20, 0x30):
        inventory[15] = random15() % 3
    if amounts is not None:
        for item, amount in zip(items, amounts, strict=True):
            if amount:
                inventory[item] = (
                    (-amount & 255) if amount & 128 else random15() % (amount * 2 + 1)
                )
    return inventory, seed


def check_retail_loot(machines):
    load_campaign_data(machines)
    table = get(machines[0], LOOT, 48 * 8)
    rows = list(struct.iter_unpack("<h6B", table))
    if rows[-1] != (-1, 0, 0, 0, 0, 0, 0) or len({row[0] for row in rows}) != 48:
        raise ValueError("retail loot kinds/sentinel differ")
    definitions = {kind: amounts for kind, *amounts in rows[:-1]}
    items = get(machines[0], ITEMS, 6)
    if items != bytes((4, 5, 6, 10, 2, 8)):
        raise ValueError("retail loot destinations differ")
    for kind in range(256):
        for seed in (0, 1, 0x7FFFFFFF, 0xFFFFFFFF):
            before = bytearray((i * 17 + 23) & 255 for i in range(360))
            before[4] = kind
            expected = bytearray(before)
            inventory, expected_seed = loot_inventory(
                kind, definitions.get(kind), items, seed
            )
            expected[0x150:0x165] = inventory
            for machine in machines:
                put(machine, ACTOR - 8, b"\x69" * 8 + before + b"\x96" * 8)
                write(machine, SEED, "<I", seed)
                machine.call(SET_INVENTORY, ACTOR)
                if (
                    get(machine, ACTOR - 8, 376) != b"\x69" * 8 + expected + b"\x96" * 8
                    or read(machine, SEED, "<I")[0] != expected_seed
                    or get(machine, LOOT, len(table)) != table
                    or get(machine, ITEMS, 6) != items
                ):
                    raise ValueError(
                        f"retail loot inventory/RNG/source differs: {kind, seed}"
                    )
    return 1024


def check_loot(machines):
    cases = []
    rows = ((0, 0, 0, 0, 0, 0), (1, 2, 127, 128, 254, 255), (255, 255, 1, 2, 3, 4))
    for kind in (0, 0x20, 0x3F, 0x40, 255):
        for amounts in (None, *rows):
            for seed in (0, 1, 0x7FFFFFFF, 0xFFFFFFFF):
                cases.append((kind, amounts, seed))
    for case_index, (kind, amounts, seed) in enumerate(cases):
        # Deliberate repeated destinations check overwrite order, including slot 15.
        items = (0, 3, 7, 15, 20, 0) if case_index & 1 else (0, 1, 2, 3, 4, 5)
        inventory, expected_seed = loot_inventory(kind, amounts, items, seed)
        before = bytearray((i * 17 + 23) & 255 for i in range(360))
        before[4] = kind
        expected = bytearray(before)
        expected[0x150:0x165] = inventory
        table = struct.pack("<h6B", 0x345, 1, 2, 3, 4, 5, 6)
        if amounts is not None:
            table += struct.pack("<h6B", kind, *amounts)
        table += struct.pack("<h6B", -1, 1, 2, 3, 4, 5, 6)
        for machine in machines:
            put(machine, ACTOR - 8, b"\x69" * 8 + before + b"\x96" * 8)
            put(machine, LOOT, table)
            put(machine, ITEMS, bytes(items))
            write(machine, SEED, "<I", seed)
            machine.call(SET_INVENTORY, ACTOR)
            if (
                get(machine, ACTOR - 8, 376) != b"\x69" * 8 + expected + b"\x96" * 8
                or read(machine, SEED, "<I")[0] != expected_seed
            ):
                raise ValueError(
                    f"loot inventory/RNG/guards differ: {kind, amounts, seed}"
                )
            if get(machine, LOOT, len(table)) != table or get(
                machine, ITEMS, 6
            ) != bytes(items):
                raise ValueError("loot source table changed")
    return len(cases)


def check_texture_and_equip(machines):
    kinds = list(range(-2, 258)) + [-32768, 32767, 65536, 0x10080, 0x1FFF8]
    for machine in machines:
        for kind in kinds:
            expected = int(short(kind) not in (0, 1, 2, 0x80, 0x81, 0x82, 0xF8, 0xF9))
            if machine.call(TEXTURE_KIND, kind) != expected:
                raise ValueError(f"actor texture classification differs: {kind}")
        for mode in (-32768, -1, 0, 1, 3, 32767, 65536):
            write(machine, 0x8008EAB0, "<I", MODEL)
            machine.equips.clear()
            machine.call(SET_WEAPON, ACTOR, mode)
            if (
                machine.equips != [(ACTOR, short(mode))]
                or read(machine, 0x8008EAB0, "<I")[0] != MODEL
            ):
                raise ValueError("weapon context/short forwarding differs")
    return len(kinds), 7


def check_part_lifecycle(machines):
    operations = ((1, 0), (2, 0), (0, -1), (0, -1), (-1, 1), (65536, -1), (1, 2))
    for machine in machines:
        before = bytearray((i * 13 + 19) & 255 for i in range(88))
        struct.pack_into("<h", before, 86, -1)
        expected_part = bytearray(before)
        expected_slots = bytearray(b"\x5a" * (64 * 48))
        put(machine, PART - 8, b"\x69" * 8 + before + b"\x96" * 8)
        put(machine, COLLISIONS - 8, b"\x69" * 8 + expected_slots + b"\x96" * 8)
        write(machine, COLLISION_COUNT, "<h", 0)
        count, active = 0, -1
        for enabled, expected_id in operations:
            if short(enabled):
                if active < 0:
                    active = count
                    count += 1
                    expected_slots[active * 48 : (active + 1) * 48] = struct.pack(
                        "<I", PART
                    ) + bytes(44)
            elif active >= 0:
                struct.pack_into("<H", expected_slots, active * 48 + 26, 0x400)
                active = -1
            struct.pack_into("<h", expected_part, 86, active)
            if (
                active != expected_id
                or machine.call(SET_PART, PART, enabled) != expected_id
            ):
                raise ValueError("collision slot result differs")
            if (
                get(machine, PART - 8, 104) != b"\x69" * 8 + expected_part + b"\x96" * 8
                or get(machine, COLLISIONS - 8, 64 * 48 + 16)
                != b"\x69" * 8 + expected_slots + b"\x96" * 8
                or read(machine, COLLISION_COUNT, "<h")[0] != count
            ):
                raise ValueError("collision slot lifecycle/guards differ")
        # Capacity is checked before reusing even an already registered part.
        for old_id in (-1, 0):
            write(machine, PART + 86, "<h", old_id)
            write(machine, COLLISION_COUNT, "<h", 64)
            try:
                machine.call(SET_PART, PART, 1)
            except CollisionOverflow:
                pass
            else:
                raise ValueError("collision capacity check was bypassed")
            if (
                read(machine, PART + 86, "<h")[0] != old_id
                or read(machine, COLLISION_COUNT, "<h")[0] != 64
            ):
                raise ValueError("collision overflow changed state before fatal call")
    return len(operations) + 2


def check_body_collision(machines):
    cases = [
        (width, height, health)
        for width, height in (
            (0, 0),
            (451, 1801),
            (32767, -32768),
            (-32767, -32767),
            (-1, 7),
        )
        for health in (-1, 0, 1)
    ]
    for width, height, health in cases:
        for machine in machines:
            actor = bytearray((i * 19 + 23) & 255 for i in range(360))
            struct.pack_into("<h", actor, 8, health)
            struct.pack_into("<2H", actor, 12, width & 65535, height & 65535)
            struct.pack_into("<I", actor, 0x60, MODEL)
            put(machine, ACTOR, bytes(actor))
            put(machine, PART, bytes(86) + b"\xff\xff")
            put(machine, COLLISIONS, b"\x5a" * (64 * 48))
            write(machine, COLLISION_COUNT, "<h", 0)
            expected = bytearray(48)
            struct.pack_into("<I", expected, 0, PART)
            expected_height = int(height / 2)
            if health == 0:
                expected_height = int(expected_height / 4)
            struct.pack_into(
                "<H3h",
                expected,
                26,
                0x2000,
                int(width / 2),
                expected_height,
                int(width / 2),
            )
            struct.pack_into("<I", expected, 36, ACTOR)
            for enabled in (1, 1, 0):
                if not enabled:
                    struct.pack_into("<H", expected, 26, 0x2400)
                machine.call(SET_COLLISION, ACTOR, enabled)
                if (
                    get(machine, COLLISIONS, 64 * 48) != expected + b"\x5a" * (63 * 48)
                    or get(machine, ACTOR, 360) != actor
                    or read(machine, COLLISION_COUNT, "<h")[0] != 1
                    or read(machine, PART + 86, "<h")[0] != (0 if enabled else -1)
                ):
                    raise ValueError(
                        f"actor body collision differs: {width, height, health, enabled}"
                    )
    return len(cases) * 3


def replay_loot(machines, directory):
    spec = json.loads((ROOT / "config/images.json").read_text())["game/datamng.bin"]
    module = (ROOT / spec["path"]).read_bytes()
    if hashlib.sha256(module).hexdigest() != spec["sha256"]:
        raise ValueError("wrong JP data module for loot replay")
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    for machine in machines:
        put(machine, int(spec["load"], 0), module)
        put(machine, ITEMS, original[ITEMS - 0x80011800 : ITEMS - 0x80011800 + 6])
    count = 0
    with (directory / "jp-loot-oracle.jsonl").open() as records:
        for line in records:
            record = json.loads(line)
            before = bytearray(b"\x73" * 360)
            before[4] = record["kind"]
            expected = bytearray(before)
            expected[0x150:0x165] = bytes(record["inventory"]) + b"\0"
            for machine in machines:
                put(machine, ACTOR, bytes(before))
                write(machine, SEED, "<I", record["seed"])
                machine.call(SET_INVENTORY, ACTOR)
                if (
                    get(machine, ACTOR, 360) != expected
                    or read(machine, SEED, "<I")[0] != record["end_seed"]
                ):
                    raise ValueError(f"saved loot oracle differs: record {count}")
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before actor helper checks")
    machines = [HelperMachine(original), HelperMachine(rebuilt)]
    source = HelperMachine(rebuilt)
    put(
        source,
        SOURCE,
        compile_fixture(
            ROOT / "src/game.exe/model_part_collision.c",
            SOURCE,
            ["ActorCollisionCount"],
        ),
    )
    write(source, SET_PART, "<II", 0x08000000 | ((SOURCE >> 2) & 0x3FFFFFF), 0)
    collision_machines = [*machines, source]
    print(
        f"Retail loot: 47 definitions / six destinations pass {check_retail_loot(machines)} actor-kind/RNG cases"
    )
    loot = check_loot(machines)
    textures, equips = check_texture_and_equip(machines)
    slots = check_part_lifecycle(collision_machines)
    bodies = check_body_collision(collision_machines)
    print(
        f"Actor helpers: {loot} loot/RNG, {textures} texture, {equips} equip, {slots} collision lifecycle and {bodies} body cases pass (collision also checked as independent matching C)"
    )
    if args.private:
        print(
            f"Existing JP loot oracle: {replay_loot(machines, args.private)} states pass original/rebuilt instructions"
        )


if __name__ == "__main__":
    main()
