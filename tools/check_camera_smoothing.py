#!/usr/bin/env python3
"""Check camera smoothing arithmetic, mode policy and existing JP camera records.

Reuses the owned-state/ABI fixture and complete camera recorder adapter. Isolated
math replies expose call ordering and division boundaries; separate cases execute
the real geometry and SDK math. This is not ordinary-play or rendering evidence.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_camera_terrain import (
    ACTOR,
    CAMERA,
    CAMERA_STATE,
    CODE,
    SMOOTHING,
    CameraMachine,
    replay,
)
from check_effect_pool import patch, verify, word
from check_geometry import COSINE, LENGTH, ROOT, Machine, short, signed
from check_graphics import put
from check_map_models import owned
from check_map_objects import number
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

SMOOTH, DIFFERENCE = 0x8005F094, 0x8005F294
SOURCE, TARGET, DESTINATION, INFO = (0x801D1000 + i * 256 for i in range(4))
MODE, SNAP = CAMERA_STATE + 16, CAMERA_STATE + 24
LOOK, EYE = SMOOTHING, SMOOTHING + 16
GP_EXTERNS = ("CameraSnap", "CameraMode", "CameraActor")
TRAPS = {
    0x8005F18C: (0, 7),
    0x8005F1A4: (0, 6),
    0x8005F1D8: (1, 7),
    0x8005F1F0: (1, 6),
    0x8005F224: (2, 7),
    0x8005F23C: (2, 6),
}


class ArithmeticTrap(Exception):
    pass


class SmoothingMachine(CameraMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.replies, self.changes, self.delta_changes = None, {}, {}
        self.routes = {SMOOTH: CODE, DIFFERENCE: CODE + 512} if code else {}
        if code:
            put(self, CODE, code)
        entries = {SMOOTH, DIFFERENCE, LENGTH, COSINE, *TRAPS}
        if code:
            entries.update(CODE + at - SMOOTH for at in (SMOOTH, DIFFERENCE, *TRAPS))
        for entry in entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.smoothing, begin=entry, end=entry
            )

    def emit(self, event):
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        self.events.append(event)
        for at, contents in self.changes.get((event[0], index), ()):
            put(self, at, contents)
        return index

    def smoothing(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        if CODE <= address < CODE + 1188:
            address += SMOOTH - CODE
        if address in TRAPS:
            self.emit(("trap", *TRAPS[address]))
            raise ArithmeticTrap(*TRAPS[address])
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        if address == SMOOTH:
            self.entries[address] += 1
            self.emit(
                (
                    "smooth",
                    args,
                    read(self, args[0], "<3i"),
                    read(self, args[1], "<3i"),
                    read(self, args[3], "<6h"),
                )
            )
        elif address == DIFFERENCE:
            self.entries[address] += 1
            self.emit(
                (
                    "difference",
                    args[:3],
                    read(self, MODE, "<i")[0],
                    read(self, SNAP, "<h")[0],
                )
            )
        elif self.replies is not None:
            if address == LENGTH:
                name = "length"
                index = self.emit((name, tuple(map(signed, args[:3]))))
            else:
                name = "cosine"
                index = self.emit(
                    (name, read(self, args[0], "<3h"), read(self, args[1], "<3h"))
                )
                if index in self.delta_changes:
                    put(self, args[0], struct.pack("<3h", *self.delta_changes[index]))
            values = self.replies[name]
            value = values[index] if isinstance(values, tuple) else values
            cpu.reg_write(mips.UC_MIPS_REG_V0, value & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedSmoothing:
    def __init__(self, state, math, replies, changes, delta_changes):
        self.state, self.math, self.replies = state, math, replies
        self.changes, self.delta_changes = changes, delta_changes
        self.events, self.indices = [], Counter()

    def values(self, at, fmt):
        return struct.unpack(fmt, peek(self.state, at, struct.calcsize(fmt)))

    def value(self, at, fmt="<i"):
        return number(self.state, at, fmt)

    def emit(self, event):
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        self.events.append(event)
        for at, contents in self.changes.get((event[0], index), ()):
            patch(self.state, at, contents)
        return index

    def reply(self, name, *arguments):
        index = self.emit((name, *arguments))
        values = self.replies[name]
        return index, values[index] if isinstance(values, tuple) else values

    def smooth(self, source, target, destination, info):
        self.emit(
            (
                "smooth",
                (source, target, destination, info),
                self.values(source, "<3i"),
                self.values(target, "<3i"),
                self.values(info, "<6h"),
            )
        )
        delta = tuple(
            signed(self.value(target + i * 4) - self.value(source + i * 4))
            for i in range(3)
        )
        length = (
            self.reply("length", delta)[1]
            if self.replies is not None
            else self.math.call(LENGTH, *delta)
        )
        if length == 0:
            for i in range(3):
                word(self.state, destination + i * 4, 0)
            return
        delta = tuple(map(short, delta))
        limit = length >> (self.value(info, "<h") & 31)
        previous = self.values(info + 6, "<3h")
        if self.replies is not None:
            index, cosine = self.reply("cosine", delta, previous)
            delta = self.delta_changes.get(index, delta)
        else:
            cosine = self.math.cosine(delta, previous)
        product = signed(self.value(info + 4, "<h") * signed(cosine + 4096))
        speed = min(limit, signed(divide(product, 8192) + self.value(info + 2, "<h")))
        half(self.state, info + 4, speed)
        for i, value in enumerate(delta):
            product = signed(value * speed)
            if length == -1 and product == -2147483648:
                self.emit(("trap", i, 6))
                raise ArithmeticTrap(i, 6)
            word(self.state, destination + i * 4, divide(product, length))
        for i, value in enumerate(delta):
            half(self.state, info + 6 + i * 2, value)

    def difference(self, source, target, destination):
        self.emit(
            (
                "difference",
                (source, target, destination),
                self.value(MODE),
                self.value(SNAP, "<h"),
            )
        )
        if self.value(SNAP, "<h") == 1:
            for offset in range(0, 24, 4):
                word(
                    self.state,
                    destination + offset,
                    self.value(target + offset) - self.value(source + offset),
                )
            return
        mode = self.value(MODE)
        action = (
            self.value(self.value(CAMERA, "<I") + 120, "<h") if mode in (1, 4) else None
        )
        look, eye = (
            (source + 12, target + 12, destination + 12, LOOK),
            (source, target, destination, EYE),
        )
        if mode == 1 and action == 0x104:
            half(self.state, LOOK, 1)
            half(self.state, EYE, 2)
            half(self.state, LOOK + 2, 24)
            half(self.state, EYE + 2, 24)
            self.smooth(*look)
            self.smooth(*eye)
            half(self.state, LOOK + 2, 14)
            half(self.state, EYE + 2, 14)
            half(self.state, LOOK, 2)
            half(self.state, EYE, 4)
        else:
            self.smooth(*look)
            temporary = 3 if mode == 2 else 1 if mode == 4 and action == 0x211 else None
            if temporary is not None:
                half(self.state, EYE, temporary)
            if mode == 14:
                word(
                    self.state,
                    destination + 16,
                    signed(self.value(target + 16) - self.value(source + 16)) >> 1,
                )
            self.smooth(*eye)
            if temporary is not None:
                half(self.state, EYE, 4)


def prepare(
    machines,
    math,
    *,
    source=(100, -200, 300, -400, 500, -600),
    target=(1100, -333, 1300, 1400, -1501, 1600),
    info=(2, 14, 200, 30, 40, 50),
    eye=(4, 14, 100, -10, 20, -30),
    mode=0,
    action=0,
    snap=0,
    replies=None,
    changes=None,
    delta_changes=None,
):
    state = owned(
        (),
        (
            (SOURCE - 8, 80),
            (TARGET - 8, 80),
            (DESTINATION - 8, 80),
            (INFO - 8, 48),
            (SMOOTHING - 8, 48),
            (CAMERA_STATE - 8, 48),
            (ACTOR - 8, 392),
        ),
    )
    spans = sorted((at, at + len(contents)) for at, contents in state.items())
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        raise ValueError("camera smoothing fixture regions overlap")
    patch(state, SOURCE, struct.pack("<6i", *source))
    patch(state, TARGET, struct.pack("<6i", *target))
    for at, values in ((INFO, info), (LOOK, info), (EYE, eye)):
        patch(state, at, struct.pack("<6h", *values))
    word(state, MODE, mode)
    half(state, SNAP, snap)
    word(state, CAMERA, ACTOR)
    half(state, ACTOR + 120, action)
    expected = ExpectedSmoothing(
        state, math, replies, changes or {}, delta_changes or {}
    )
    for machine in machines:
        for at, contents in state.items():
            put(machine, at, bytes(contents))
        machine.indices.clear()
        machine.events.clear()
        machine.entries.clear()
        machine.replies, machine.changes, machine.delta_changes = (
            replies,
            expected.changes,
            expected.delta_changes,
        )
    return expected


def check_case(machines, expected, entry, args):
    trap = None
    try:
        (expected.smooth if entry == SMOOTH else expected.difference)(*args)
    except ArithmeticTrap as error:
        trap = error.args
    for machine in machines:
        try:
            machine.checked_call(entry, *args)
        except ArithmeticTrap as error:
            if trap != error.args:
                raise ValueError(
                    f"unexpected smoothing trap: {error.args}, wanted {trap}"
                ) from error
        else:
            if trap is not None:
                raise ValueError("camera smoothing suppressed its division trap")
        if machine.events != expected.events:
            raise ValueError(
                f"smoothing callbacks differ: {machine.events} != {expected.events}"
            )
    verify(machines, expected.state)
    return trap is not None


def checks(machines, math):
    vectors = [
        (0, 0, 0),
        (1, -1, 1),
        (32767, -32768, 32769),
        (65536, -65536, 131072),
        (-2147483648, 2147483647, -32769),
    ]
    cases = [
        dict(
            source=(0,) * 6, target=(*vector, 0, 0, 0), info=(shift, 14, speed, 0, 0, 0)
        )
        for vector, shift, speed in itertools.product(
            vectors,
            (-32768, -33, -1, 0, 1, 4, 31, 32, 33, 32767),
            (-32768, -1, 0, 1, 32767),
        )
    ]
    rng = random.Random(0x5F094)
    cases += [
        dict(
            source=tuple(rng.randrange(-2147483648, 2147483648) for _ in range(6)),
            target=tuple(rng.randrange(-2147483648, 2147483648) for _ in range(6)),
            info=tuple(rng.randrange(-32768, 32768) for _ in range(6)),
        )
        for _ in range(160)
    ]
    counts = [0, 0, 0]
    for settings in cases:
        expected = prepare(machines, math, **settings)
        check_case(machines, expected, SMOOTH, (SOURCE, TARGET, DESTINATION, INFO))
        counts[0] += 1
    scripted = [
        dict(
            replies={"length": length, "cosine": cosine},
            info=(shift, acceleration, speed, 10, 20, 30),
        )
        for length, cosine, shift, acceleration, speed in itertools.product(
            (0, 1, -1, 1000, 2147483647),
            (-2147483648, -4097, -4096, -1, 0, 4096, 2147483647),
            (0, 4),
            (-32768, 32767),
            (-32768, 32767),
        )
    ]
    for boundary in ("length", "cosine"):
        scripted.append(
            dict(
                replies={"length": 1000, "cosine": 4096},
                changes={
                    (boundary, 0): [
                        (SOURCE, struct.pack("<3i", -1, -2, -3)),
                        (TARGET, struct.pack("<3i", 111, 222, 333)),
                        (INFO, struct.pack("<6h", 31, -12, 32767, -1, -2, -3)),
                    ]
                },
            )
        )
    scripted.append(
        dict(
            replies={"length": 1000, "cosine": 4096},
            delta_changes={0: (-32768, 32767, -1)},
        )
    )
    for settings in scripted:
        expected = prepare(machines, math, **settings)
        check_case(machines, expected, SMOOTH, (SOURCE, TARGET, DESTINATION, INFO))
        counts[1] += 1
    for destination in (SOURCE, SOURCE + 4, TARGET, TARGET + 4, INFO, INFO + 4):
        expected = prepare(machines, math)
        check_case(machines, expected, SMOOTH, (SOURCE, TARGET, destination, INFO))
        counts[0] += 1
    for axis in range(3):
        expected = prepare(
            machines,
            math,
            source=(0,) * 6,
            target=tuple(-32768 if i == axis else 1 for i in range(6)),
            info=(0, -32768, -32768, 0, 0, 0),
            replies={"length": -1, "cosine": 4096},
        )
        if not check_case(
            machines, expected, SMOOTH, (SOURCE, TARGET, DESTINATION, INFO)
        ):
            raise ValueError("overflow fixture did not reach the selected component")
        counts[2] += 1
    modes = (-1, 0, 1, 2, 4, 14, 20, 0x10002)
    count = 0
    for mode, action, snap in itertools.product(
        modes, (0, 0x104, 0x211), (-32768, -1, 0, 1, 2, 32767)
    ):
        expected = prepare(machines, math, mode=mode, action=action, snap=snap)
        check_case(machines, expected, DIFFERENCE, (SOURCE, TARGET, DESTINATION))
        count += 1
    for mode, action, snap, destination in itertools.product(
        (0, 1, 2, 4, 14),
        (0x104, 0x211),
        (0, 1),
        (SOURCE, TARGET, SOURCE + 4, TARGET + 4),
    ):
        expected = prepare(
            machines,
            math,
            mode=mode,
            action=action,
            snap=snap,
            source=(2147483647, -2147483648, 123, -456, 789, -1011),
            target=(-2147483648, 2147483647, -12, 34, -56, 78),
        )
        check_case(machines, expected, DIFFERENCE, (SOURCE, TARGET, destination))
        count += 1
    for mode, action in ((1, 0x104), (2, 0), (4, 0x211), (14, 0)):
        for index in (0, 1):
            expected = prepare(
                machines,
                math,
                mode=mode,
                action=action,
                replies={"length": (1000, 2000), "cosine": (-4096, 4096)},
                changes={
                    ("cosine", index): [
                        (MODE, struct.pack("<i", 22)),
                        (SNAP, struct.pack("<h", 1)),
                        (EYE, struct.pack("<2h", 7, 99)),
                        (TARGET + 16, struct.pack("<i", -1000)),
                    ]
                },
            )
            check_case(machines, expected, DIFFERENCE, (SOURCE, TARGET, DESTINATION))
            count += 1
    return counts, count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private camera replay requires both --private and --volume")
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before smoothing checks")
    code = compile_fixture(ROOT / "src/game.exe/camera_smoothing.c", CODE, GP_EXTERNS)
    machines = [
        SmoothingMachine(original),
        SmoothingMachine(rebuilt),
        SmoothingMachine(rebuilt, code),
    ]
    counts, modes = checks(machines, Machine(original))
    print(
        f"Camera smoothing: {counts[0]} actual-math vectors, {counts[1]} supplied-math boundaries, {counts[2]} overflow traps and {modes} mode/alias cases pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        for machine in machines:
            machine.replies, machine.changes, machine.delta_changes = None, {}, {}
        count, calls = replay(machines, args.private, args.volume, original)
        if not all(calls[entry] for entry in (SMOOTH, DIFFERENCE)):
            raise ValueError(
                "saved camera replay did not exercise both smoothing helpers"
            )
        print(
            f"Camera smoothing: all {count} JP camera records pass; {calls[DIFFERENCE]} view differences and {calls[SMOOTH]} smoothing calls execute with actual terrain, geometry, SDK math and guarded state/ABI"
        )


if __name__ == "__main__":
    main()
