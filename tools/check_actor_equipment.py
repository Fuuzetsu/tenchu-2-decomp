#!/usr/bin/env python3
"""Check weapon slots/contacts and replay the existing private JP weapon oracle.

Voice output and identity world transforms are supplied as in weapon-oracle.py.
The real null-point trail update executes, including its activity-field store.
These are bounded instruction fixtures, not ordinary-play validation.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISION_COUNT, COLLISIONS, read, write
from check_geometry import ROOT, SOURCE_ARENA, Machine, short
from check_graphics import get, put

EQUIP = 0x8001F768
CONTACTS = 0x8001FA14
SWAP = 0x8001FBA8
SET_WEAPON = 0x8001F728
BODY = 0x8001EB44
COMPUTE = 0x8002E9E8
CURRENT = 0x8008EAB0
ATTACK_POINTER = 0x800D74E0
WEAPON_TABLE = 0x80081E5C
VOICE = 0x8001EC68
TRAIL_UPDATE = 0x8003C888
GET_LW = 0x80074550
SET_LS = 0x80072F60
TRANSFORM = 0x800703A0
ACTOR = 0x801B0000
MODEL = 0x801C0000
HEADER = 0x801D0000
TABLE = 0x80180000
ATTACKS = 0x80190000
WEAPONS = 0x80140000
TRAILS = 0x80150000
REGIONS = {
    "actor": (ACTOR, 360),
    "model": (MODEL, 0x5C + 64 * 88),
    "header": (HEADER, 16),
    "slots": (COLLISIONS, 64 * 48),
    "trails": (TRAILS, 1024),
}
MODES = (-32768, -1, 0, 1, 2, 3, 65536, 65537)


class EquipmentMachine(Machine):
    def __init__(self, image):
        super().__init__(image)
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.events = []
        for address in (VOICE, TRAIL_UPDATE, GET_LW, SET_LS, TRANSFORM):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        a0, a1 = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if address == VOICE:
            self.events.append(("voice", a0, short(a1), read(self, a0, "<I")[0]))
        elif address == TRAIL_UPDATE:
            if a1:
                raise ValueError("equipment unexpectedly appended a trail point")
            self.events.append(("trail", a0))
            return
        elif address == GET_LW:
            if a1 != 0x1F800000:
                raise ValueError("collision transform used an unexpected matrix buffer")
            cpu.mem_write(
                a1, struct.pack("<9h2x3i", 4096, 0, 0, 0, 4096, 0, 0, 0, 4096, 0, 0, 0)
            )
        elif address == TRANSFORM:
            write(self, a1, "<3i", *read(self, a0, "<3h"))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine, flags=0, count=64, weapon=TABLE):
    for index, (address, size) in enumerate(REGIONS.values()):
        put(
            machine,
            address - 8,
            b"\x69" * 8 + bytes([0x31 + index]) * size + b"\x96" * 8,
        )
    write(machine, ACTOR, "<I", flags)
    write(machine, ACTOR + 8, "<h2x2H", 30, 450, 1800)
    write(machine, ACTOR + 0x18, "<B", 0)
    write(machine, ACTOR + 0x60, "<I", MODEL)
    write(machine, ACTOR + 0x11C, "<I", weapon)
    write(machine, MODEL, "<I", HEADER)
    write(machine, HEADER + 6, "<h", count)
    for bone in range(64):
        write(machine, MODEL + 0x5C + bone * 88 + 86, "<h", -1)
    for index in range(5):
        write(machine, ACTOR + 0x64 + index * 4, "<I", WEAPONS + index * 256)
    for index in range(4):
        write(machine, ACTOR + 0x140 + index * 4, "<I", TRAILS + index * 256)
    write(machine, CURRENT, "<I", ACTOR)
    write(machine, ATTACK_POINTER, "<I", ATTACKS)
    write(machine, COLLISION_COUNT, "<h", 0)
    machine.events.clear()


def state(machine):
    result = {
        name: bytearray(get(machine, address, size))
        for name, (address, size) in REGIONS.items()
    }
    result["guards"] = tuple(
        get(machine, address - 8, 8) + get(machine, address + size, 8)
        for address, size in REGIONS.values()
    )
    result["count"] = read(machine, COLLISION_COUNT, "<h")[0]
    result["context"] = read(machine, CURRENT, "<I")[0]
    result["events"] = list(machine.events)
    return result


def check_contacts(machines):
    slots = (
        (0, 0xC000),
        (1, 0xC400),
        (7, 0x2000),
        (16, 0x8000),
        (31, 0x4055),
        (32, 0xC000),
        (63, 0xC000),
    )
    checked = 0
    for mask in (0, 1, 0x80000000, 0x80000001, 0xFFFFFFFF):
        for mode in MODES:
            for drawn in (False, True):
                for count in (-1, 0, 64):
                    attack_index = checked & 255
                    definitions = bytearray(b"\x73" * 4096)
                    struct.pack_into("<I", definitions, attack_index * 16 + 12, mask)
                    for machine in machines:
                        initialize(machine, 0x200040 if drawn else 0x200000, count)
                        put(machine, ATTACKS, bytes(definitions))
                        write(machine, ACTOR + 0x18, "<B", attack_index)
                        write(machine, ACTOR + 0x144, "<I", 0)
                        write(machine, COLLISION_COUNT, "<h", len(slots))
                        for index, (bone, flags) in enumerate(slots):
                            write(machine, MODEL + 0x5C + bone * 88 + 86, "<h", index)
                            write(machine, COLLISIONS + index * 48 + 26, "<H", flags)
                        expected = state(machine)
                        if drawn:
                            if short(mode) == 1:
                                for index in (0, 2, 3):
                                    expected["events"].append(
                                        ("trail", TRAILS + index * 256)
                                    )
                                    struct.pack_into(
                                        "<I", expected["actor"], 0x140 + index * 4, 0
                                    )
                                    struct.pack_into(
                                        "<h", expected["trails"], index * 256 + 0xC2, 0
                                    )
                            for index, (bone, flags) in enumerate(slots):
                                # R3000 SLLV uses five shift bits, including bones 32..63.
                                if (
                                    bone < count
                                    and flags & 0x4000
                                    and (short(mode) or mask & (1 << (bone & 31)))
                                ):
                                    struct.pack_into(
                                        "<H",
                                        expected["slots"],
                                        index * 48 + 26,
                                        0xC000 if short(mode) else 0x4000,
                                    )
                        machine.call(CONTACTS, ACTOR, mode)
                        if (
                            state(machine) != expected
                            or get(machine, ATTACKS, 4096) != definitions
                        ):
                            raise ValueError(
                                f"contact/trail state differs: {mask, mode, drawn, count}"
                            )
                    checked += 1
    return checked


def check_swaps(machines):
    checked = 0
    for flags in (0, 0x40, 0x200000, 0x80200040):
        for mode in (*MODES, 65538):
            for first, second in ((0, 3), (1, 4), (2, 2), (65536, 65540)):
                for machine in machines:
                    initialize(machine, flags)
                    expected = state(machine)
                    active = bool(flags & 0x200000)
                    skip = (short(mode) == 1 and not active) or (
                        short(mode) == 2 and active
                    )
                    if not skip:
                        if short(mode) in (1, 2):
                            expected["events"].append(
                                ("voice", ACTOR, int(short(mode) == 1), flags)
                            )
                            struct.pack_into(
                                "<I", expected["actor"], 0, flags ^ 0x200000
                            )
                        struct.pack_into(
                            "<I",
                            expected["actor"],
                            0x64 + short(first) * 4,
                            WEAPONS + short(second) * 256,
                        )
                        struct.pack_into(
                            "<I",
                            expected["actor"],
                            0x64 + short(second) * 4,
                            WEAPONS + short(first) * 256,
                        )
                    machine.call(SWAP, first, second, mode)
                    if state(machine) != expected:
                        raise ValueError(
                            f"weapon swap/voice state differs: {flags, mode, first, second}"
                        )
                checked += 1
    return checked


def check_equipping(machines):
    rows = (
        (1, 150, (32767, -32768, 9)),
        (5, 0, (1, 2, 3)),
        (1, -32768, (-4, 5, -6)),
        (31, -1, (7, -8, 9)),
    )
    old_slots = ((1, 0x4455), (8, 0x2000), (63, 0xC055))
    checked = 0
    for kind in (0x13, 0x113, 0x213, 0x313):
        table = bytearray(b"\x74" * (36 * 5))
        for index, (bone, radius, center) in enumerate(rows):
            struct.pack_into("<h", table, index * 36, kind)
            struct.pack_into("<h", table, index * 36 + 14, bone)
            struct.pack_into("<4h", table, index * 36 + 24, *center, radius)
        struct.pack_into("<h", table, 4 * 36, kind + 1)
        for drawn in (False, True):
            for mode in MODES:
                for count in (-1, 0, 64):
                    for machine in machines:
                        flags = 0x80200040 if drawn else 0x80200000
                        initialize(machine, flags, count)
                        put(machine, TABLE, bytes(table))
                        if checked & 1:
                            write(machine, CURRENT, "<I", HEADER)
                        write(machine, COLLISION_COUNT, "<h", len(old_slots))
                        for index, (bone, collision_flags) in enumerate(old_slots):
                            write(machine, MODEL + 0x5C + bone * 88 + 86, "<h", index)
                            write(
                                machine,
                                COLLISIONS + index * 48,
                                "<I",
                                MODEL + 0x5C + bone * 88,
                            )
                            write(
                                machine,
                                COLLISIONS + index * 48 + 26,
                                "<H",
                                collision_flags,
                            )
                        expected = state(machine)
                        narrowed = short(mode)
                        skip = (narrowed == 0 and drawn) or (
                            narrowed == 1 and not drawn
                        )
                        if not skip:
                            if narrowed in (0, 1):
                                struct.pack_into(
                                    "<I", expected["actor"], 0, flags ^ 0x40
                                )
                                pairs = (
                                    ((0, 3), (1, 4))
                                    if kind & 0xF00 == 0x200
                                    else (((0, 3),) if kind & 0xF00 == 0x100 else ())
                                )
                                for first, second in pairs:
                                    struct.pack_into(
                                        "<I",
                                        expected["actor"],
                                        0x64 + first * 4,
                                        WEAPONS + second * 256,
                                    )
                                    struct.pack_into(
                                        "<I",
                                        expected["actor"],
                                        0x64 + second * 4,
                                        WEAPONS + first * 256,
                                    )
                            if narrowed in (0, 2):
                                expected["count"] = 4
                                expected["slots"][144:192] = bytes(48)
                                struct.pack_into(
                                    "<I", expected["slots"], 144, MODEL + 0x5C + 31 * 88
                                )
                                struct.pack_into(
                                    "<h", expected["model"], 0x5C + 31 * 88 + 86, 3
                                )
                                for index, row in ((0, rows[2]), (3, rows[3])):
                                    _, radius, center = row
                                    struct.pack_into(
                                        "<3hH3h",
                                        expected["slots"],
                                        index * 48 + 20,
                                        *center,
                                        0xC000,
                                        radius,
                                        radius,
                                        radius,
                                    )
                                    struct.pack_into(
                                        "<I", expected["slots"], index * 48 + 36, ACTOR
                                    )
                            else:
                                for index, (bone, collision_flags) in enumerate(
                                    old_slots
                                ):
                                    if bone < count and collision_flags & 0x4000:
                                        struct.pack_into(
                                            "<H",
                                            expected["slots"],
                                            index * 48 + 26,
                                            collision_flags | 0x400,
                                        )
                                        struct.pack_into(
                                            "<h",
                                            expected["model"],
                                            0x5C + bone * 88 + 86,
                                            -1,
                                        )
                        if checked & 1:
                            machine.call(SET_WEAPON, ACTOR, mode)
                        else:
                            machine.call(EQUIP, mode)
                        if (
                            state(machine) != expected
                            or get(machine, TABLE, len(table)) != table
                        ):
                            raise ValueError(
                                f"equip/context/collision state differs: {kind, drawn, mode, count}"
                            )
                    checked += 1
    return checked


def check_definition_groups(machines, rebuilt):
    """Consume every actual weapon group, including a relocated typed C table."""
    fixture = ROOT / ".build/fixtures/weapon_tables_combined.c"
    fixture.parent.mkdir(parents=True, exist_ok=True)
    fixture.write_text(
        '#include "../../src/game.exe/weapon_model_names.c"\n'
        '#include "../../src/game.exe/weapon_data.c"\n'
    )
    source = compile_fixture(
        fixture,
        SOURCE_ARENA,
        data_address=SOURCE_ARENA,
        sdata_address=SOURCE_ARENA + 0x3000,
    )
    independent = EquipmentMachine(rebuilt)
    independent.load_source(SOURCE_ARENA, source)
    # Six nine-byte names occupy the first 72 .data bytes with normal alignment.
    sources = [(machine, WEAPON_TABLE) for machine in machines]
    sources.append((independent, SOURCE_ARENA + 72))
    table = get(machines[0], WEAPON_TABLE, 153 * 36)
    rows = list(struct.iter_unpack("<hhI12hI", table))
    if rows[-1] != (-1, *([0] * 15)) or any(row[1] or row[-1] for row in rows):
        raise ValueError("weapon sentinel/reserved/cache initializers differ")
    groups = []
    for index, row in enumerate(rows[:-1]):
        if not groups or groups[-1][0] != row[0]:
            groups.append((row[0], index))
    if len(groups) != 58 or len({kind for kind, _ in groups}) != 58:
        raise ValueError("weapon kinds do not form 58 distinct contiguous groups")
    groups.append((-1, 152))
    checked, names = 0, set()
    for machine, at in sources:
        actual = get(machine, at, len(table))
        for expected, row in zip(
            rows, struct.iter_unpack("<hhI12hI", actual), strict=True
        ):
            if (*expected[:2], *expected[3:]) != (*row[:2], *row[3:]):
                raise ValueError("relocated weapon scalar fields differ")
            if bool(row[2]) != bool(expected[2]):
                raise ValueError("relocated weapon null name differs")
            if row[2]:
                name = get(machine, row[2], 16).split(b"\0", 1)[0]
                original = get(machines[0], expected[2], 16).split(b"\0", 1)[0]
                if name != original:
                    raise ValueError("relocated weapon resource name differs")
                names.add(name)
        for (kind, first), (_, end) in zip(groups, groups[1:]):
            initialize(machine, count=17, weapon=at + first * 36)
            # A scalar contact map preserves repeated body parts: the last row
            # overwrites its offset/radius but does not allocate another slot.
            contacts = {}
            for row in rows[first:end]:
                if row[14]:
                    contacts[row[6]] = (row[11:14], row[14])
            for mode in (0, 2, 1):
                expected = state(machine)
                if mode in (0, 1):
                    flags = struct.unpack_from("<I", expected["actor"])[0]
                    struct.pack_into("<I", expected["actor"], 0, flags ^ 0x40)
                    pairs = (
                        ((1, 4), (0, 3))
                        if kind & 0xF00 == 0x200
                        else (((0, 3),) if kind & 0xF00 == 0x100 else ())
                    )
                    for a, b in pairs:
                        left, right = (
                            struct.unpack_from("<I", expected["actor"], 100 + i * 4)[0]
                            for i in (a, b)
                        )
                        struct.pack_into("<I", expected["actor"], 100 + a * 4, right)
                        struct.pack_into("<I", expected["actor"], 100 + b * 4, left)
                if mode in (0, 2):
                    expected["count"] = len(contacts)
                    for slot, (part, (center, radius)) in enumerate(contacts.items()):
                        offset = slot * 48
                        expected["slots"][offset : offset + 48] = bytes(48)
                        struct.pack_into(
                            "<I", expected["slots"], offset, MODEL + 92 + part * 88
                        )
                        struct.pack_into(
                            "<3hH3h",
                            expected["slots"],
                            offset + 20,
                            *center,
                            0xC000,
                            radius,
                            radius,
                            radius,
                        )
                        struct.pack_into("<I", expected["slots"], offset + 36, ACTOR)
                        struct.pack_into(
                            "<h", expected["model"], 92 + part * 88 + 86, slot
                        )
                else:
                    for slot, part in enumerate(contacts):
                        struct.pack_into(
                            "<H", expected["slots"], slot * 48 + 26, 0xC400
                        )
                        struct.pack_into(
                            "<h", expected["model"], 92 + part * 88 + 86, -1
                        )
                machine.call(EQUIP, mode)
                if state(machine) != expected or get(machine, at, len(table)) != actual:
                    raise ValueError(
                        f"weapon definition lifetime differs: {kind:#x}, mode {mode}"
                    )
                checked += 1
        if machine is independent and get(machine, SOURCE_ARENA, len(source)) != source:
            raise ValueError("weapon consumers changed relocated names/table bytes")
    if len(names) != 98:
        raise ValueError("weapon model-name identity count differs")
    return checked // len(sources)


def oracle_state(machine):
    slots, contacts = [], 0
    for index in range(read(machine, COLLISION_COUNT, "<h")[0]):
        address = COLLISIONS + index * 48
        bone = (read(machine, address, "<I")[0] - MODEL - 0x5C) // 88
        flags = read(machine, address + 26, "<H")[0]
        slots.append(
            dict(
                model=bone,
                flags=flags,
                owner=read(machine, address + 36, "<I")[0] == ACTOR,
                offset=list(read(machine, address + 20, "<3h")),
                size=list(read(machine, address + 28, "<3h")),
            )
        )
        if flags & 0xC400 == 0x4000:
            contacts |= 1 << (bone & 31)
    return dict(
        flags=read(machine, ACTOR, "<I")[0],
        weapons=[
            (read(machine, ACTOR + 0x64 + i * 4, "<I")[0] - WEAPONS) // 256
            for i in range(5)
        ],
        slots=slots,
        contacts=contacts,
        trails=sum(
            1 << i for i in range(4) if read(machine, ACTOR + 0x140 + i * 4, "<I")[0]
        ),
        voices=[event[2] for event in machine.events if event[0] == "voice"],
        # The prior oracle called this "freed"; it counts update(NULL), not vfree.
        freed=sum(event[0] == "trail" for event in machine.events),
    )


def replay_weapons(machines, directory):
    attacks = (directory / "jp-attacks.bin").read_bytes()
    groups = {}
    for index in range(512):
        address = WEAPON_TABLE + index * 36
        kind = read(machines[0], address, "<h")[0]
        if kind == -1:
            break
        groups.setdefault(kind, address)
    else:
        raise ValueError("unterminated JP weapon table")
    definitions = {
        row["kind"]: int(row["fields"][3], 16) & 65535
        for row in json.loads((directory / "jp-characters.json").read_text())
    }
    checked = 0
    with (directory / "jp-weapon-oracle.jsonl").open() as records:
        for line in records:
            record = json.loads(line)
            for machine in machines:
                initialize(machine, weapon=groups[definitions[record["kind"]]])
                put(machine, COLLISIONS, bytes(3072))
                put(machine, ATTACKS, attacks)
            for event in record["events"]:
                snapshots = []
                for machine in machines:
                    machine.events.clear()
                    operation = event["op"]
                    if operation == "weapon":
                        machine.call(EQUIP, event["mode"])
                    elif operation == "contacts":
                        write(machine, ACTOR + 0x18, "<B", event["attack"])
                        machine.call(CONTACTS, ACTOR, event["mode"])
                    elif operation == "swap":
                        machine.call(SWAP, event["a"], event["b"], event["mode"])
                    elif operation == "body":
                        write(machine, ACTOR + 8, "<h", event["health"])
                        machine.call(BODY, ACTOR, event["enabled"])
                    elif operation == "compute":
                        machine.call(COMPUTE)
                    else:
                        raise ValueError(
                            f"unknown weapon oracle operation: {operation}"
                        )
                    if oracle_state(machine) != event["expected"]:
                        raise ValueError(
                            f"existing weapon oracle differs at {checked}: {record['kind'], operation}"
                        )
                    snapshots.append(state(machine))
                if snapshots[0] != snapshots[1]:
                    raise ValueError(
                        f"full weapon/actor/model state differs at {checked}"
                    )
                checked += 1
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before equipment checks")
    machines = [EquipmentMachine(original), EquipmentMachine(rebuilt)]
    equips, contacts, swaps = (
        check_equipping(machines),
        check_contacts(machines),
        check_swaps(machines),
    )
    print(
        f"Actor equipment: {equips} equip/context, {contacts} contact/trail and {swaps} swap/voice cases pass original/rebuilt instructions"
    )
    definitions = check_definition_groups(machines, rebuilt)
    print(
        f"Weapon definitions: 58 real groups / 98 names / {definitions} equip-refresh-sheathe steps pass original/rebuilt/relocated C data"
    )
    if args.private:
        print(
            f"Existing JP weapon oracle: {replay_weapons(machines, args.private)} operations pass original/rebuilt instructions"
        )


if __name__ == "__main__":
    main()
