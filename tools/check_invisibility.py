#!/usr/bin/env python3
"""Check concealment activation, projected trails, face flags and full expiry.

Actual item/effect ownership and trail rings execute; world/projection/submission
are explicit boundaries. Private records retain their no-op trail update in a
captured pass, then run the real helper, including invalid early null trails.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_blade_control import TRAIL, TRAIL_UPDATE
from check_effect_pool import patch, run, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_pool import ACTOR, MODEL, POOL, WORLD_RESULT
from check_map_models import owned
from check_poison_darts import CODE, DartMachine, ExpectedDart, prepare as dart_inputs
from check_sprite_spawns import half
from check_water_effects import construct, peek

LAUNCH, CONTROL, MODE = 0x800583F4, 0x800584B0, 0x8008E974
PROJECT, SUBMIT, QUAD = 0x800703D0, 0x80043A68, 0x800C5410
HEADER, FACES, ALT_MODEL, ALT_HEADER, ALT_FACES, POSITION = (
    0x80163008,
    0x80164008,
    0x80165008,
    0x80166008,
    0x80167008,
    0x80168008,
)
GP = ("ConcealmentMode",)


class NullTrailAccess(Exception):
    pass


class InvisibilityMachine(DartMachine):
    def __init__(self, image, codes=()):
        super().__init__(image, codes)
        self.stub_trail = self.stub_projection = False
        self.quad_xy = ((123, -456), (-789, 1023), (2345, -3456), (-32768, 32767))
        for entry in (LAUNCH, CONTROL, PROJECT, SUBMIT):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.null_read, begin=128, end=255)

    def null_read(self, cpu, access, address, size, value, data):
        # Invisibility does not guard its early trail append. Stop at the
        # actual null-trail index read, without inventing a successful return.
        raise NullTrailAccess(address, size)

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (LAUNCH, CONTROL):
            return
        if entry == TRAIL_UPDATE and self.stub_trail:
            # The existing private recorder makes trail update a no-op.
            super().boundary(cpu, address, size, data)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
            return
        if entry not in (PROJECT, SUBMIT):
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if entry == PROJECT:
            event = ("project_quad", *(read(self, pointer, "<3h") for pointer in args))
        else:
            event = ("quad", get(self, args[0], 52), signed(args[1]), short(args[2]))
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if entry == PROJECT:
            outputs = read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<6I")
            if outputs[4:] != (0, 0):
                raise ValueError("invisibility projection changed optional outputs")
            if not self.stub_projection:
                for pointer, xy in zip(outputs[:4], self.quad_xy, strict=True):
                    put(self, pointer, struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.depth & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedInvisibility(ExpectedDart):
    def launch(self):
        self.emit("world", self.read(ACTOR + 96, "<I") + 180, 0)
        patch(self.state, WORLD_RESULT, struct.pack("<4i", *self.attachments[0]))
        if self.read(MODE):
            return 0
        slot = self.allocate()
        half(self.state, slot, 13)
        half(self.state, slot + 2, 13)
        self.register(slot)
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        word(self.state, slot + 128, ACTOR)
        word(self.state, slot + 132, self.read(ACTOR + 96, "<I"))
        self.emit("trail_create")
        events = []
        effect = construct(self.state, self.effects, 0, 0, events)
        for event in events:
            self.emit("effect_" + event[0], *event[1:])
        half(self.state, effect + 12 + 0xC2, 4)
        word(self.state, slot + 144, effect + 12)
        word(self.state, MODE, 1)
        return slot + 8

    def faces(self, enabled):
        model = self.read(self.read(POOL + 128, "<I") + 96, "<I")
        header = self.read(model, "<I")
        face = self.read(header + 12, "<I")
        i = 0
        while i < self.read(self.read(model, "<I") + 10, "<h"):
            at = face + i * 28 + 2
            flags = self.read(at, "<H")
            half(self.state, at, flags | 0x60 if enabled else flags & 0xFF9F)
            i += 1

    def trail(self, point=None, clear=False):
        if not self.read(POOL + 144, "<I") and point is not None:
            self.emit("trail", 0, point)
            raise NullTrailAccess(0xC6, 2)
        return super().trail(point, clear)

    def transform(self):
        position = self.read(self.read(POOL + 128, "<I") + 44, "<I")
        self.emit("transform", peek(self.state, position, 16), 0)

    def control(self):
        expired = not self.read(MODE)
        if not expired:
            age = self.read(POOL + 8)
            word(self.state, POOL + 8, age + 1)
            expired = age > 900
        if expired:
            self.faces(False)
            if self.read(POOL + 144, "<I"):
                self.trail()
            self.remove(POOL)
            word(self.state, MODE, 0)
        age = self.read(POOL + 8)
        if age == 70:
            if self.read(POOL + 144, "<I"):
                self.trail(clear=True)
        elif age < 70:
            self.transform()
            corners = []
            for bone in (11, 5, 14, 8):
                owner = self.read(POOL + 128, "<I")
                index = self.indices["world"]
                self.emit("world", self.read(owner + 96, "<I") + 92 + bone * 88, 0)
                patch(
                    self.state,
                    WORLD_RESULT,
                    struct.pack(
                        "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
                    ),
                )
                point = []
                for axis in range(3):
                    owner = self.read(POOL + 128, "<I")
                    root = self.read(owner + 44, "<I")
                    point.append(
                        short(
                            self.read(WORLD_RESULT + axis * 4)
                            - self.read(root + axis * 4)
                        )
                    )
                corners.append(tuple(point))
            self.transform()
            self.emit("project_quad", corners[1], corners[2], corners[3], corners[0])
            depth = self.depth >> 2
            self.trail(struct.pack("<4hi", *self.quad_xy[3], *self.quad_xy[0], depth))
            quad = bytearray(peek(self.state, QUAD, 52))
            for offset, xy in zip(
                (8, 20, 32, 44), (self.quad_xy[3], *self.quad_xy[:3]), strict=True
            ):
                struct.pack_into("<2h", quad, offset, *xy)
            self.emit("quad", bytes(quad), depth >> 1, 1)
        if self.read(POOL + 8) == 60:
            self.faces(True)
            word(self.state, MODE, 2)


def prepare(
    machines,
    math,
    *,
    launch=False,
    mode=1,
    age=1,
    faces=3,
    texture=0x9B7F,
    attachments=None,
    **settings,
):
    prior = dart_inputs((), math, launch=launch, **settings)
    state = prior.state
    state.update(
        owned(
            (),
            (
                (MODE - 8, 20),
                (HEADER - 8, 64),
                (FACES - 8, 16 * 28 + 16),
                (ALT_MODEL - 8, 128),
                (ALT_HEADER - 8, 64),
                (ALT_FACES - 8, 16 * 28 + 16),
                (POSITION - 8, 32),
                (QUAD - 8, 68),
            ),
        )
    )
    regions = sorted(
        (address, address + len(contents)) for address, contents in state.items()
    )
    if any(a[1] > b[0] for a, b in zip(regions, regions[1:])):
        raise ValueError("invisibility fixture has overlapping owned regions")
    expected = ExpectedInvisibility(state, math, settings.get("changes"))
    expected.effects = prior.effects
    expected.depth = prior.depth
    expected.quad_xy = ((123, -456), (-789, 1023), (2345, -3456), (-32768, 32767))
    expected.attachments = attachments or (
        (111, -222, 333, -444),
        (555, -666, 777, -888),
        (-999, 1111, -2222, 3333),
        (4444, -5555, 6666, -7777),
    )
    for model, header, table in (
        (MODEL, HEADER, FACES),
        (ALT_MODEL, ALT_HEADER, ALT_FACES),
    ):
        word(state, model, header)
        half(state, header + 10, faces)
        word(state, header + 12, table)
        for index in range(16):
            half(state, table + index * 28 + 2, texture ^ index * 0x101)
    word(state, ACTOR + 44, POSITION)
    patch(state, POSITION, struct.pack("<4i", 123456, -234567, 345678, -456789))
    word(state, MODE, mode)
    if not launch:
        half(state, POOL, 13)
        half(state, POOL + 2, 13)
        word(state, POOL + 8, age)
        word(state, POOL + 132, MODEL)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.mutations = settings.get("changes") or {}
        machine.attachments, machine.depth, machine.quad_xy = (
            expected.attachments,
            expected.depth,
            expected.quad_xy,
        )
        machine.stub_trail = machine.stub_projection = False
        machine.indices.clear()
    return expected


def step(machines, expected, entry):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
    try:
        result = expected.launch() if entry == LAUNCH else expected.control()
    except NullTrailAccess as fault:
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(entry, POOL)
            except NullTrailAccess as actual:
                if actual.args != fault.args:
                    raise ValueError(
                        "invisibility changed its null-trail read"
                    ) from actual
            else:
                raise ValueError(
                    "invisibility stopped dereferencing an early null trail"
                )
            if machine.events != expected.events:
                raise ValueError("invisibility null-trail path changed callback order")
        verify(machines, expected.state)
        return 1
    run(
        machines,
        expected.state,
        entry,
        (ACTOR if entry == LAUNCH else POOL,),
        result,
        expected.events,
    )
    return 0


def checks(machines, math):
    counts, nulls = [0, 0], 0
    for mode, effects in itertools.product(
        (0, 1, 2, 3, -1, 0x10000, -2147483648), (0, 61, 62)
    ):
        expected = prepare(machines, math, launch=True, mode=mode, effects=effects)
        step(machines, expected, LAUNCH)
        counts[0] += 1
    for age, mode, trail in itertools.product(
        (
            -2147483648,
            -1,
            0,
            58,
            59,
            60,
            68,
            69,
            70,
            71,
            899,
            900,
            901,
            902,
            2147483647,
        ),
        (0, 1, 0x10000),
        (False, True),
    ):
        expected = prepare(machines, math, age=age, mode=mode, trail=trail)
        nulls += step(machines, expected, CONTROL)
        counts[1] += 1
    for depth, (next_point, count) in itertools.product(
        (-2147483648, -9, -1, 0, 1, 3, 4, 7, 8, 4095, 2147483647),
        ((0, 0), (15, 14), (15, 15)),
    ):
        expected = prepare(
            machines, math, depth=depth, trail_next=next_point, trail_count=count
        )
        step(machines, expected, CONTROL)
        counts[1] += 1
    for faces, texture, (mode, age) in itertools.product(
        (-32768, -1, 0, 1, 16),
        (0, 0xFFFF, 0x60, 0x40, 0xFF9F, 0x9B7F),
        ((1, 59), (0, 900)),
    ):
        expected = prepare(
            machines, math, faces=faces, texture=texture, mode=mode, age=age
        )
        step(machines, expected, CONTROL)
        counts[1] += 1
    for entry, mode, age, key, changes in (
        (LAUNCH, 0, 0, "world", [(MODE, struct.pack("<I", 3))]),
        (LAUNCH, 3, 0, "world", [(MODE, bytes(4))]),
        (
            LAUNCH,
            0,
            0,
            "allocate",
            [(WORLD_RESULT, struct.pack("<4i", 1111, -2222, 3333, -4444))],
        ),
        (LAUNCH, 0, 0, "register", [(ACTOR + 96, struct.pack("<I", ALT_MODEL))]),
        (
            LAUNCH,
            0,
            0,
            "trail_create",
            [(ACTOR + 96, struct.pack("<I", ALT_MODEL)), (MODE, struct.pack("<I", 3))],
        ),
        (CONTROL, 1, 1, ("world", 0), [(ACTOR + 44, struct.pack("<I", WORLD_RESULT))]),
        (CONTROL, 1, 1, ("world", 1), [(ACTOR + 96, struct.pack("<I", ALT_MODEL))]),
        (CONTROL, 1, 1, "project_quad", [(POOL + 8, struct.pack("<i", 60))]),
        (
            CONTROL,
            1,
            1,
            "trail",
            [
                (QUAD + 4, b"\x11\x22\x33\x3c"),
                (POOL + 144, struct.pack("<I", TRAIL + 256)),
            ],
        ),
        (CONTROL, 0, 900, "remove", [(POOL + 8, struct.pack("<i", 60))]),
        (CONTROL, 1, 59, "quad", [(ACTOR + 96, struct.pack("<I", ALT_MODEL))]),
        (CONTROL, 0, 1, ("trail", 0), [(POOL + 8, struct.pack("<i", 60))]),
    ):
        expected = prepare(
            machines,
            math,
            launch=entry == LAUNCH,
            mode=mode,
            age=age,
            changes={key: changes},
        )
        nulls += step(machines, expected, entry)
        counts[int(entry == CONTROL)] += 1
    expected = prepare(
        machines,
        math,
        attachments=(
            (-2147483648, 2147483647, -65536, 1),
            (65535, -65535, 32767, 2),
            (-32768, 0, 32768, 3),
            (0, 1, -1, 4),
        ),
    )
    step(machines, expected, CONTROL)
    counts[1] += 1
    return counts, nulls


def lifecycle(machines, math):
    steps = 0
    expected = prepare(machines, math, launch=True, mode=0, texture=0x8100)
    step(machines, expected, LAUNCH)
    steps += 1
    trail = expected.read(POOL + 144, "<I")
    for age in range(1, 903):
        step(machines, expected, CONTROL)
        steps += 1
        if expected.read(POOL + 8) != age or expected.read(MODE) != (
            1 if age < 60 else 2 if age < 902 else 0
        ):
            raise ValueError("invisibility changed its full activation/expiry schedule")
        if bool(expected.read(POOL + 144, "<I")) != (age < 70):
            raise ValueError("invisibility changed trail-pointer lifetime")
        if (("remove", POOL) in expected.events) != (age == 902):
            raise ValueError("invisibility changed its removal tick")
    if expected.read(trail + 0xC2, "<h") != 0 or expected.read(FACES + 2, "<H") & 0x60:
        raise ValueError("invisibility expiry retained trail emission or face flags")
    for age in (5, 59, 60, 69, 70, 900):
        expected = prepare(machines, math, launch=True, mode=0)
        step(machines, expected, LAUNCH)
        steps += 1
        for _ in range(age):
            step(machines, expected, CONTROL)
            steps += 1
        word(expected.state, MODE, 0, machines)
        step(machines, expected, CONTROL)
        steps += 1
        if ("remove", POOL) not in expected.events:
            raise ValueError("cleared concealment mode retained its item")
        if expected.read(MODE) != (2 if age == 60 else 0):
            raise ValueError(
                "invisibility changed post-removal activation at age sixty"
            )
    expected = prepare(machines, math, launch=True, mode=0)
    for _ in range(33):
        word(expected.state, MODE, 0, machines)
        step(machines, expected, LAUNCH)
        steps += 1
    return steps


def item_state(machine):
    return {
        "owner": 0,
        "age": read(machine, POOL + 8, "<i")[0],
        "trail": bool(read(machine, POOL + 144, "<I")[0]),
    }


def replay(machines, math, directory):
    counts = Counter()
    with (directory / "jp-invisibility-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare(
                machines,
                math,
                launch=True,
                mode=row["initial"],
                attachments=((-300, 2000, 400, 0),),
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, POSITION, bytes(16), machines)
            launched = None
            for stage in ("launch", "captured", "actual"):
                snapshots, calls, outcome = None, None, None
                for machine in machines:
                    machine.stub_trail = machine.stub_projection = stage == "captured"
                    if stage != "launch":
                        for address, contents in launched.items():
                            put(machine, address, contents)
                        put(machine, POOL + 128, struct.pack("<I", ACTOR))
                        put(
                            machine,
                            POOL + 144,
                            struct.pack("<I", TRAIL if row["before"]["trail"] else 0),
                        )
                        put(machine, POOL + 8, struct.pack("<i", row["before"]["age"]))
                        put(machine, MODE, struct.pack("<I", row["mode"]))
                        for index in range(3):
                            put(
                                machine,
                                FACES + index * 28 + 2,
                                struct.pack(
                                    "<H", 0x160 if row["translucent"] else 0x100
                                ),
                            )
                        if item_state(machine) != row["before"]:
                            raise ValueError(
                                f"invisibility record {number} changed pre-control state"
                            )
                    # The old projection stub returns depth without writing
                    # coordinates. Their stale stack values are absent from
                    # the saved state; seed them consistently for this pass.
                    put(machine, 0x801FE000, bytes(0x1000))
                    machine.events.clear()
                    machine.indices.clear()
                    fault = None
                    try:
                        value = machine.checked_call(
                            LAUNCH if stage == "launch" else CONTROL,
                            ACTOR if stage == "launch" else POOL,
                        )
                    except NullTrailAccess as error:
                        if stage != "actual" or error.args != (0xC6, 2):
                            raise ValueError(
                                f"invisibility record {number} encountered an unexpected invalid read"
                            ) from error
                        fault = error.args
                    if stage == "launch":
                        started = value != 0
                        if (
                            started != row["started"]
                            or (item_state(machine) if started else None)
                            != row["launch"]
                            or read(machine, MODE, "<I")[0] != row["beginmode"]
                        ):
                            raise ValueError(
                                f"invisibility record {number} changed activation"
                            )
                    elif stage == "captured":
                        if (
                            item_state(machine) != row["after"]
                            or read(machine, MODE, "<I")[0] != row["after_mode"]
                            or bool(read(machine, FACES + 2, "<H")[0] & 0x60)
                            != row["after_translucent"]
                            or (("remove", POOL) not in machine.events) != row["alive"]
                        ):
                            raise ValueError(
                                f"invisibility record {number} changed captured update"
                            )
                    current = {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    }
                    if snapshots is None:
                        snapshots, calls, outcome = current, list(machine.events), fault
                    elif (
                        snapshots != current
                        or machine.events != calls
                        or fault != outcome
                    ):
                        raise ValueError(
                            f"invisibility record {number} changed guarded state, callbacks or null access"
                        )
                if stage == "launch":
                    launched = snapshots
                elif stage == "actual":
                    counts["null_trail" if outcome else "returned"] += 1
            counts["captured"] += 1
    if not counts:
        raise ValueError("invisibility replay received no records")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before invisibility checks")
    codes = tuple(
        (
            entry,
            CODE + i * 0x1000,
            compile_fixture(
                ROOT / ("src/game.exe/" + stem + ".c"), CODE + i * 0x1000, GP
            ),
        )
        for i, (entry, stem) in enumerate(
            ((LAUNCH, "invisibility_launch"), (CONTROL, "invisibility_control"))
        )
    )
    machines = [
        InvisibilityMachine(original),
        InvisibilityMachine(rebuilt),
        InvisibilityMachine(original, codes),
    ]
    math = GrappleMath(original)
    (launches, controls), nulls = checks(machines, math)
    print(
        f"Invisibility: {launches} launches, {controls} controls ({nulls} explicit null-trail reads) and {lifecycle(machines, math)} lifetime/recycling steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP invisibility records: {dict(replay(machines, math, args.private))} pass captured states and real-helper guarded state/callbacks",
            flush=True,
        )


if __name__ == "__main__":
    main()
