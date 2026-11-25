#!/usr/bin/env python3
"""Check trail ring state, decay and quad data with the existing JP ribbon oracle.

Effect allocation/list operations and final packet submission are boundaries,
as in the PC oracle. Real trail and clamp instructions execute. This does not
validate projected samples, the effects pool, GPU output or ordinary play.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read, write
from check_actor_thinking import ThinkingMachine
from check_geometry import ROOT, short, signed
from check_graphics import get, put

CREATE = 0x8003C848
PUSH = 0x8003C888
DRAW = 0x8003C90C
ALLOCATE = 0x8003B2BC
REGISTER = 0x8003B354
REMOVE = 0x8003B390
SUBMIT = 0x80043A68
QUAD = 0x800C5410
RECORD = 0x80190000
PAYLOAD = RECORD + 12
SAMPLE = 0x801A0000
GUARDS = b"\x69" * 8, b"\x96" * 8


MAIN_SYMBOLS = {
    "CreateWeaponTrail": CREATE,
    "UpdateWeaponTrail": PUSH,
    "DrawWeaponTrail": DRAW,
    "AllocateEffect": ALLOCATE,
    "RegisterEffect": REGISTER,
    "RemoveEffect": REMOVE,
    "DrawTexturedQuad": SUBMIT,
    "WeaponTrailQuad": QUAD,
}


class TrailMachine(ThinkingMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, gp=gp)
        self.symbols = symbols
        self.events = []
        self.packets = []
        self.removed = False
        self.redirects = {}
        for address, code, entries in sources:
            self.load_source(address, code, entries)
            for original, offset in entries:
                self.redirects[original] = address + offset
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
                )
        self.boundaries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in (
                "AllocateEffect",
                "RegisterEffect",
                "RemoveEffect",
                "DrawTexturedQuad",
            )
        }
        for address in self.boundaries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def boundary(self, cpu, address, size, data):
        address = self.boundaries[address]
        symbols = self.symbols
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address == symbols["AllocateEffect"]:
            self.events.append("allocate")
            put(self, RECORD, bytes(248))
            cpu.reg_write(mips.UC_MIPS_REG_V0, RECORD)
        elif address == symbols["RegisterEffect"]:
            if args[0] != RECORD:
                raise ValueError("wrong trail record registered")
            self.events.append(("register", get(self, RECORD, 248)))
        elif address == symbols["RemoveEffect"]:
            if args[0] != RECORD:
                raise ValueError("wrong trail record removed")
            self.events.append(("remove", len(self.packets)))
            self.removed = True
        else:
            if args[0] != symbols["WeaponTrailQuad"] or short(args[2]) != 1:
                raise ValueError("wrong trail quad or blend mode")
            self.packets.append(
                (get(self, symbols["WeaponTrailQuad"], 52), signed(args[1]))
            )
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine):
    put(machine, RECORD - 8, GUARDS[0] + b"\x73" * 248 + GUARDS[1])
    put(
        machine,
        machine.symbols["WeaponTrailQuad"] - 8,
        GUARDS[0] + b"\x35" * 52 + GUARDS[1],
    )
    machine.events.clear()
    machine.packets.clear()
    machine.removed = False
    result = machine.checked_call(machine.symbols["CreateWeaponTrail"]) & 0xFFFFFFFF
    expected = bytearray(248)
    struct.pack_into("<h", expected, 12 + 0xC2, 4)
    if (
        result != PAYLOAD
        or get(machine, RECORD, 248) != expected
        or machine.events != ["allocate", ("register", bytes(248))]
    ):
        raise ValueError("trail creation/registration order differs")
    machine.events.clear()


def check_buffers(machine, expected, quad):
    if get(machine, RECORD - 8, 264) != GUARDS[0] + expected + GUARDS[1]:
        raise ValueError("trail record/guard bytes differ")
    if (
        get(machine, machine.symbols["WeaponTrailQuad"] - 8, 68)
        != GUARDS[0] + quad + GUARDS[1]
    ):
        raise ValueError("trail quad/guard bytes differ")


def check_sampling(machines):
    sample = struct.pack("<4hi", -32768, 32767, -1, 1, -0x80000000)
    checked = 0
    for count in (-32768, -1, 0, 14, 15, 32767):
        for head, tail in ((0, 0), (0, 15), (15, 0), (15, 15)):
            for stop in (False, True):
                for machine in machines:
                    initialize(machine)
                    before = bytearray((i * 13 + 11) & 255 for i in range(248))
                    struct.pack_into(
                        "<6h", before, 12 + 0xC0, 1234, 4, head, tail, -1, count
                    )
                    put(machine, RECORD, bytes(before))
                    put(machine, SAMPLE, sample)
                    expected = bytearray(before)
                    if stop:
                        struct.pack_into("<h", expected, 12 + 0xC2, 0)
                    else:
                        expected[12 + tail * 12 : 24 + tail * 12] = sample
                        struct.pack_into("<h", expected, 12 + 0xC6, (tail + 1) & 15)
                        if count < 15:
                            struct.pack_into("<h", expected, 12 + 0xCA, count + 1)
                        else:
                            struct.pack_into("<h", expected, 12 + 0xC4, (head + 1) & 15)
                    machine.checked_call(
                        machine.symbols["UpdateWeaponTrail"],
                        PAYLOAD,
                        0 if stop else SAMPLE,
                    )
                    check_buffers(machine, expected, b"\x35" * 52)
                    if (
                        get(machine, SAMPLE, 12) != sample
                        or machine.events
                        or machine.packets
                    ):
                        raise ValueError(
                            "sampling changed input or invoked an effect boundary"
                        )
                checked += 1
    return checked


def check_decay(machines):
    checked = 0
    for age in (-32768, -1, 0, 1, 2, 3, 4, 32767):
        for interval in (-1, 0, 2, 4, 32767):
            for occupied in (False, True):
                for count in (-1, 0, 1):
                    for machine in machines:
                        initialize(machine)
                        finished = -1 if checked % 7 == 0 else 0
                        write(
                            machine,
                            PAYLOAD + 0xC0,
                            "<6h",
                            age,
                            interval,
                            0,
                            int(occupied),
                            finished,
                            count,
                        )
                        expected = bytearray(get(machine, RECORD, 248))
                        if age >= interval:
                            struct.pack_into("<h", expected, 12 + 0xC0, 0)
                            if occupied:
                                struct.pack_into("<h", expected, 12 + 0xC4, 1)
                            elif interval == 0:
                                finished = 1
                                struct.pack_into("<h", expected, 12 + 0xC8, finished)
                            if count > 0:
                                struct.pack_into("<h", expected, 12 + 0xCA, count - 1)
                        else:
                            struct.pack_into("<h", expected, 12 + 0xC0, short(age + 1))
                        machine.checked_call(machine.symbols["DrawWeaponTrail"], RECORD)
                        check_buffers(machine, expected, b"\x35" * 52)
                        if machine.packets or machine.events != (
                            [("remove", 0)] if finished else []
                        ):
                            raise ValueError(
                                f"trail retirement differs: {age, interval, occupied, count}"
                            )
                    checked += 1
    return checked


def check_quads(machines):
    checked = 0
    for decays in (False, True):
        for depth in (-0x80000000, -1, 0x7FFFFFFF):
            first = struct.pack("<4hi", -1, 10, 7, -12, depth)
            second = struct.pack("<4hi", -32768, 32767, 32767, -32768, 321)
            after = struct.pack("<4hi", -32512, 32512, 32511, -32513, 321)
            for machine in machines:
                initialize(machine)
                start = 2 if decays else 1
                write(
                    machine,
                    PAYLOAD + 0xC0,
                    "<6h",
                    4 if decays else 0,
                    4,
                    0,
                    start + 2,
                    -1,
                    3 if decays else 2,
                )
                put(machine, PAYLOAD + start * 12, first + second)
                expected = bytearray(get(machine, RECORD, 248))
                expected[12 + (start + 1) * 12 : 24 + (start + 1) * 12] = after
                struct.pack_into("<h", expected, 12 + 0xC0, 0 if decays else 1)
                if decays:
                    struct.pack_into("<h", expected, 12 + 0xC4, 1)
                    struct.pack_into("<h", expected, 12 + 0xCA, 2)
                quad = bytearray(b"\x35" * 52)
                blue = 48 if decays else 64
                for offset, xy in zip(
                    (8, 20, 32, 44),
                    ((-1, 10), (7, -12), (-32512, 32512), (32511, -32513)),
                ):
                    struct.pack_into("<2h", quad, offset, *xy)
                for offset in (4, 16):
                    struct.pack_into("<3B", quad, offset, blue - 16, blue - 16, blue)
                for offset in (28, 40):
                    struct.pack_into("<3B", quad, offset, blue + 8, blue + 8, blue + 16)
                machine.checked_call(machine.symbols["DrawWeaponTrail"], RECORD)
                check_buffers(machine, expected, quad)
                if machine.packets != [(quad, depth)] or machine.events != [
                    ("remove", 1)
                ]:
                    raise ValueError(
                        "quad data, retained texture fields or draw-before-removal order differs"
                    )
            checked += 1
    return checked


def ribbon_state(machine, source):
    samples = []
    for index in range(16):
        x0, y0, x1, y1, depth = read(machine, PAYLOAD + index * 12, "<4hi")
        samples.append(dict(edges=[[x0, y0], [x1, y1]], depth=depth))
    age, interval, head, tail, _, count = read(machine, PAYLOAD + 0xC0, "<6h")
    return dict(
        source=source,
        samples=samples,
        age=age,
        interval=interval,
        oldest=head,
        next=tail,
        count=count,
    )


def replay_ribbons(machines, directory):
    checked, operations = 0, 0
    with (directory / "jp-ribbon-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            for machine in machines:
                initialize(machine)
                if "Projectile" in row["source"]:
                    write(machine, PAYLOAD + 0xC2, "<h", 2)
                for command in row["commands"]:
                    operation = command["op"]
                    if operation == "sample":
                        sample = command["sample"]
                        write(
                            machine,
                            SAMPLE,
                            "<4hi",
                            *sample["edges"][0],
                            *sample["edges"][1],
                            sample["depth"],
                        )
                        machine.checked_call(
                            machine.symbols["UpdateWeaponTrail"], PAYLOAD, SAMPLE
                        )
                    elif operation == "stop":
                        machine.checked_call(
                            machine.symbols["UpdateWeaponTrail"], PAYLOAD, 0
                        )
                    elif operation == "update":
                        machine.checked_call(machine.symbols["DrawWeaponTrail"], RECORD)
                        if (not machine.removed) != command["alive"]:
                            raise ValueError(
                                f"saved ribbon lifetime differs: {checked}"
                            )
                    else:
                        raise ValueError(f"unknown ribbon operation: {operation}")
                drawings = [
                    dict(
                        corners=[
                            list(struct.unpack_from("<2h", packet, i))
                            for i in (8, 20, 32, 44)
                        ],
                        colors=[list(packet[i : i + 3]) for i in (4, 16, 28, 40)],
                        depth=depth,
                    )
                    for packet, depth in machine.packets
                ]
                if (
                    ribbon_state(machine, row["source"]) != row["after"]
                    or drawings != row["drawings"]
                    or (not machine.removed) != row["alive"]
                ):
                    raise ValueError(f"saved ribbon state/drawings differ: {checked}")
            if (
                get(machines[0], RECORD - 8, 264) != get(machines[1], RECORD - 8, 264)
                or machines[0].packets != machines[1].packets
                or machines[0].events != machines[1].events
            ):
                raise ValueError(f"full ribbon buffers/packets differ: {checked}")
            checked += 1
            operations += len(row["commands"])
    return checked, operations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before trail checks")
    machines = [TrailMachine(original), TrailMachine(rebuilt)]
    samples, decay, quads = (
        check_sampling(machines),
        check_decay(machines),
        check_quads(machines),
    )
    print(
        f"Weapon trails: {samples} sampling, {decay} decay/lifetime and {quads} quad cases pass original/rebuilt instructions"
    )
    if args.private:
        sequences, operations = replay_ribbons(machines, args.private)
        print(
            f"Existing JP ribbon oracle: {sequences} sequences / {operations} operations pass original/rebuilt instructions"
        )


if __name__ == "__main__":
    main()
