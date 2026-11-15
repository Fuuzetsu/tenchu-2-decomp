#!/usr/bin/env python3
"""Check sloped ripple geometry, lifetime and the existing JP surface records.

Reuses the particle/pool instruction fixture. Transform setup and pool removal
execute; SDK matrix composition, projection and quad submission are observed
boundaries. No GPU output or ordinary-play validation is claimed.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_effect_pool import expect_unlink, patch, run, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_model_draw import ROT_TRANS_PERS
from check_point_effects import (
    PARENT,
    PROJECT,
    PointMachine,
    install_limit,
    transform_events,
)
from check_sprite_effects import divide
from check_water_effects import peek, prepare

RIPPLE_DRAW, RIPPLE_QUAD, SUBMIT = 0x80044828, 0x800C5218, 0x80043B70
TRAPS = {
    ("x", "zero"): 0x80044950,
    ("x", "overflow"): 0x80044968,
    ("z", "zero"): 0x800449A8,
    ("z", "overflow"): 0x800449C0,
}


class SurfaceTrap(Exception):
    pass


class SurfaceMachine(PointMachine):
    def __init__(self, image):
        super().__init__(image)
        self.quad = 0
        self.corners = {}
        self.draws = []
        self.origin = None
        for entry in (ROT_TRANS_PERS, SUBMIT, *TRAPS.values()):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if address in TRAPS.values():
            self.events.append(("trap", address))
            raise SurfaceTrap(address)
        if address == ROT_TRANS_PERS:
            if args[2:] != [0, 0]:
                raise ValueError("ripple center projection outputs differ")
            self.quad = args[1] - 32
            point = read(self, args[0], "<3h")
            self.corners[3] = point
            self.events.append(("center", point))
            xy, depth, _, _ = self.projections[self.project_index]
            self.project_index += 1
            put(self, args[1], struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == PROJECT:
            sp = cpu.reg_read(mips.UC_MIPS_REG_SP)
            extra = read(self, sp + 16, "<4I")
            if (args[3], *extra) != (
                self.quad + 24,
                self.quad + 16,
                self.quad + 8,
                0,
                0,
            ):
                raise ValueError("ripple corner projection destinations differ")
            points = tuple(read(self, source, "<3h") for source in args[:3])
            self.events.append(("corners", points))
            _, _, xy, depth = self.projections[self.project_index - 1]
            for index, point, screen in zip((2, 1, 0), points, xy, strict=True):
                self.corners[index] = point
                put(self, self.quad + 8 + index * 8, struct.pack("<2h", *screen))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        elif address == SUBMIT:
            if args[0] != self.quad or args[2] != 1:
                raise ValueError("ripple quad or blend differs")
            packet = get(self, self.quad, 40)
            self.events.append(("quad", packet, signed(args[1]), args[2]))
            self.draws.append(
                dict(
                    image=struct.unpack_from("<I", packet)[0],
                    position=self.origin,
                    corners=[list(self.corners[i]) for i in range(4)],
                    color=list(packet[4:7]),
                    blend="Add",
                )
            )
        else:
            return super().boundary(cpu, address, size, data)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def expected_update(expected, active, record, projections, limit):
    payload = record + 12
    state = peek(expected, payload, 236)
    age = struct.unpack_from("<h", state, 0x98)[0]
    lifetime = struct.unpack_from("<h", state, 0xA8)[0]
    next_age = short(age + 1)
    patch(expected, payload + 0x98, struct.pack("<h", next_age))
    if next_age >= lifetime:
        expect_unlink(expected, active, record, len(active) - 1)
        return [("remove", record)], None
    if age < 0:
        return [], None

    parent = struct.unpack_from("<I", state, 0x94)[0]
    events = [("clear_transform", 0, 88)]
    events.extend(transform_events(state[:12], bytes(6), parent))
    radius = signed(struct.unpack_from("<i", state, 0x64)[0] * next_age)
    width = struct.unpack_from("<h", state, 0x74)[0]
    depth = struct.unpack_from("<h", state, 0x7C)[0]
    rise_x = struct.unpack_from("<h", state, 0x84)[0]
    rise_z = struct.unpack_from("<h", state, 0x8C)[0]
    quad = bytearray(peek(expected, RIPPLE_QUAD, 40))
    quad[4:7] = bytes([(64 - next_age * 2) & 255]) * 3
    for (sx, sz), (xy, raw_depth, outer_xy, outer_depth) in zip(
        ((-1, -1), (1, -1), (1, 1), (-1, 1)), projections, strict=True
    ):
        heights = []
        for axis, numerator, denominator in (
            ("x", signed(sx * rise_x * radius), width),
            ("z", signed(sz * rise_z * radius), depth),
        ):
            trap = (
                "zero"
                if denominator == 0
                else "overflow"
                if numerator == -0x80000000 and denominator == -1
                else None
            )
            if trap:
                # Owned trap cases deliberately stop in the first quadrant.
                address = TRAPS[axis, trap]
                events.append(("trap", address))
                return events, address
            heights.append(divide(numerator, denominator))
        hx, hz = heights
        corners = (
            (short(sx * radius), short(hx + hz), short(sz * radius)),
            (0, short(hz), short(sz * radius)),
            (short(sx * radius), short(hx), 0),
            (0, 0, 0),
        )
        events.append(("center", corners[3]))
        struct.pack_into("<2h", quad, 32, *xy)
        z = signed(raw_depth) >> 2
        if z == 0 or z > limit or abs(xy[0]) > 192 or abs(xy[1]) > 152:
            continue
        events.append(("corners", tuple(corners[i] for i in (2, 1, 0))))
        for index, screen in zip((2, 1, 0), outer_xy, strict=True):
            struct.pack_into("<2h", quad, 8 + index * 8, *screen)
        ordering_depth = signed(z + (signed(outer_depth) >> 2)) >> 1
        events.append(("quad", bytes(quad), ordering_depth, 1))
    return events, None


def update(machines, expected, active, record, projections, limit):
    origin = dict(zip("xyz", struct.unpack("<3i", peek(expected, record + 12, 12))))
    for machine in machines:
        machine.record = record
        machine.project_index = 0
        machine.projections = projections
        machine.draws.clear()
        machine.origin = origin
    events, trap = expected_update(expected, active, record, projections, limit)
    if trap is None:
        run(machines, expected, RIPPLE_DRAW, (record,), events=events)
    else:
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(RIPPLE_DRAW, record)
            except SurfaceTrap as error:
                if error.args != (trap,) or machine.events != events:
                    raise ValueError("ripple trap stage/events differ") from error
            else:
                raise ValueError("expected ripple division trap")
        verify(machines, expected)
    return trap


def install_quad(machines, expected, private=False):
    quad = bytearray((i * 13 + 79) & 255 for i in range(40))
    if private:
        quad = bytearray(40)
        struct.pack_into("<I", quad, 0, 17)
        quad[4:7] = bytes([128]) * 3
    expected[RIPPLE_QUAD - 8] = bytearray(b"\x69" * 8 + quad + b"\x96" * 8)
    for machine in machines:
        put(machine, RIPPLE_QUAD - 8, bytes(expected[RIPPLE_QUAD - 8]))


def state(age, lifetime, speed, plane, parent=0):
    result = bytearray((i * 37 + 101) & 255 for i in range(236))
    struct.pack_into("<4i", result, 0, -2147483648, 2147483647, -17, 19)
    struct.pack_into("<i", result, 0x64, speed)
    for offset, value in zip((0x74, 0x7C, 0x84, 0x8C), plane, strict=True):
        struct.pack_into("<h", result, offset, value)
    struct.pack_into("<I", result, 0x94, parent)
    struct.pack_into("<h", result, 0x98, age)
    struct.pack_into("<h", result, 0xA8, lifetime)
    return bytes(result)


def setup(machines, data, selected=0, limit=100, private=False):
    expected, active = prepare(machines, 3, (1, -2, 3, -4), 1)
    record = active[selected]
    patch(expected, record + 12, data, machines)
    word(expected, record + 4, 13, machines)
    install_limit(machines, expected, limit)
    install_quad(machines, expected, private)
    return expected, active, record


def check_owned(machines):
    count = traps = 0
    planes = ((1, 1, 0, 0), (317, 521, -701, 997), (-1, -32768, 32767, -32768))
    visible = [((0, 0), 400, ((17, -23), (-31, 47), (61, -73)), 407)] * 4
    for age, lifetime, speed, plane in itertools.product(
        (-32768, -2, -1, 0, 1, 15, 31, 127, 128, 255, 256, 32767),
        (-32768, -1, 0, 32, 32767),
        (0, -1, 20, 32768, 2147483647, -2147483648),
        planes,
    ):
        # Singular signed division is covered separately with a known first trap.
        if plane[0] == -1 and speed == -2147483648:
            continue
        data = state(age, lifetime, speed, plane, PARENT if count % 2 else 0)
        expected, active, record = setup(machines, data, count % 3)
        if update(machines, expected, active, record, visible, 100) is not None:
            raise ValueError("unexpected owned ripple trap")
        count += 1

    edges = (
        (0, 0),
        (192, 152),
        (-192, -152),
        (193, 0),
        (-193, 0),
        (0, 153),
        (0, -153),
        (-32768, 32767),
    )
    depths = (0, 1, 3, 4, -1, -4, 399, 400, 403, 404, -2147483648, 2147483647)
    for xy, z, limit in itertools.product(edges, depths, (-1, 0, 100, 2147483647)):
        projections = [
            (xy, z, visible[0][2], depths[(count + i) % len(depths)])
            if i % 2 == 0
            else visible[0]
            for i in range(4)
        ]
        expected, active, record = setup(
            machines, state(1, 32, -567, planes[1]), limit=limit
        )
        update(machines, expected, active, record, projections, limit)
        count += 1

    for plane, speed, wanted in (
        ((0, 1, 0, 0), 20, ("x", "zero")),
        ((1, 0, 0, 0), 20, ("z", "zero")),
        ((-1, 1, 1, 0), -2147483648, ("x", "overflow")),
        ((1, -1, 0, 1), -2147483648, ("z", "overflow")),
    ):
        expected, active, record = setup(machines, state(0, 32, speed, plane))
        if update(machines, expected, active, record, visible, 100) != TRAPS[wanted]:
            raise ValueError("wrong explicit ripple division trap")
        traps += 1
    return count, traps


def encode(row):
    plane = (*row["plane"]["extent"], *row["plane"]["slope"])
    result = bytearray(
        state(
            row["age"],
            row["lifetime"],
            row["speed"],
            plane,
            PARENT if row["parent"] is not None else 0,
        )
    )
    struct.pack_into("<3i", result, 0, *(row["position"][axis] for axis in "xyz"))
    return bytes(result)


def decode(machine, record, parent):
    payload = record + 12
    return dict(
        position=dict(zip("xyz", read(machine, payload, "<3i"))),
        parent=parent,
        age=read(machine, payload + 0x98, "<h")[0],
        lifetime=read(machine, payload + 0xA8, "<h")[0],
        plane=dict(
            extent=[
                read(machine, payload + offset, "<h")[0] for offset in (0x74, 0x7C)
            ],
            slope=[read(machine, payload + offset, "<h")[0] for offset in (0x84, 0x8C)],
        ),
        speed=read(machine, payload + 0x64, "<i")[0],
    )


def replay(machines, directory):
    drawing_records = state_records = ticks = draws = 0
    visible = [((0, 0), 400, ((0, 0),) * 3, 400)] * 4
    for line in (
        (directory / "jp-surface-drawing-oracle.jsonl").read_text().splitlines()
    ):
        row = json.loads(line)
        if "Ripple" not in row["before"]:
            continue
        expected, active, record = setup(
            machines, encode(row["before"]["Ripple"]), private=True
        )
        update(machines, expected, active, record, visible, 100)
        if any(machine.draws != row["draws"] for machine in machines):
            raise ValueError(
                f"saved JP ripple drawing differs at record {drawing_records}"
            )
        drawing_records += 1
        draws += len(row["draws"])

    def ripples(entries):
        return [entry["Ripple"] for entry in entries if "Ripple" in entry]

    hidden = [((0, 0), 0, ((0, 0),) * 3, 0)] * 4
    for line in (directory / "jp-surface-oracle.jsonl").read_text().splitlines():
        row = json.loads(line)
        before = ripples(row["before"])
        if not before:
            continue
        expected, active = prepare(machines, len(before), (0, 0, 0, 0), 1)
        originals = dict(zip(active, before, strict=True))
        install_limit(machines, expected, 100)
        install_quad(machines, expected)
        for record, ripple in originals.items():
            patch(expected, record + 12, encode(ripple), machines)
            word(expected, record + 4, 13, machines)
        for _ in range(row["ticks"]):
            if not active:
                break
            for record in active[:]:
                update(machines, expected, active, record, hidden, 100)
                ticks += 1
        for machine in machines:
            after = [
                decode(machine, record, originals[record]["parent"])
                for record in active
            ]
            if after != ripples(row["after"]):
                raise ValueError(
                    f"saved JP ripple state differs at record {state_records}"
                )
        state_records += 1
    return drawing_records, draws, state_records, ticks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before surface checks")
    machines = [SurfaceMachine(original), SurfaceMachine(rebuilt)]
    count, traps = check_owned(machines)
    print(
        f"Surface effects: {count} returning ripple cases and {traps} division traps pass",
        flush=True,
    )
    if args.private:
        records, draws, states, ticks = replay(machines, args.private)
        print(
            f"Existing JP oracles: {records} drawing records / {draws} quads and {states} state records / {ticks} ripple updates pass"
        )


if __name__ == "__main__":
    main()
