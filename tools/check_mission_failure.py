#!/usr/bin/env python3
"""Check complete failure-screen calls with the existing resource/ABI fixtures.

Formatting, TIM parsing/preparation, background construction/drawing/disposal and
allocation/free execute. Files, GPU submission, fades, audio, pad input and frame
ticks are supplied boundaries. This is not displayed output or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_backgrounds import (
    BackgroundMachine,
    ExpectedBackground,
    BACKGROUND,
    CAPACITY,
    CREATE,
    CURRENT_OT,
    DRAW,
    FREE,
    value,
)
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import (
    DEFER,
    IMAGE,
    expected_uploads,
    get,
    make_tim,
    put,
)
from check_map_models import owned
from check_memory import ALLOCATE, BASE, RELEASE, expect_layout
from check_sprite_spawns import half

RUN, CODE, BACKGROUND_C, MEMORY_C = 0x80064494, 0x80180000, 0x80190000, 0x801A0000
SAVE, TIMEOUT, TICK, CHARACTER = 0x80010000, 0x80010820, 0x8008EAA4, 0x8008E9BE
PREFIXES, RGB, FILE = 0x8008E9F0, 0x8008E4D8, BASE + 8
FORMAT, PATH_FORMAT, DIRECTORY = 0x80080710, 0x80013250, 0x80013138
MUSIC, TRACKS = 0x80013260, 0x80081244
BOUNDARIES = {
    FORMAT: ("format", 4),
    0x80016834: ("sound_bank", 2),
    0x80014F24: ("file", 1),
    0x80016B9C: ("archive", 2),
    0x80016C68: ("track", 1),
    0x80016FEC: ("stop", 0),
    0x80016A14: ("sound", 2),
    0x80015D38: ("pad", 0),
    0x80017280: ("present", 1),
    0x8003BA58: ("fade", 4),
    0x8006C868: ("upload", 2),
    0x8006C5BC: ("sync", 1),
}


class FailureMachine(BackgroundMachine):
    def __init__(self, image, routes=()):
        super().__init__(image, routes)
        self.inputs, self.steps = (), (1,)
        for entry in BOUNDARIES:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        result = 0
        index = self.counts.get(name, 0)
        if name == "format":
            args = (*args[1:], get(self, RGB, 3))
        elif name == "file":
            args = (get(self, args[0], 40).split(b"\0", 1)[0],)
            result = FILE
        elif name == "pad":
            result = self.inputs[index] if index < len(self.inputs) else 0
            args = (result & 0xFFFFFFFF,)
        elif name == "present":
            args = (*args, struct.unpack("<I", get(self, TICK, 4))[0])
        elif name == "upload":
            rect = struct.unpack("<4h", get(self, args[0], 8))
            args = (rect, get(self, args[1], rect[2] * rect[3] * 2))
        self.events.append((name, *args))
        self.counts[name] = index + 1
        for at, changed in self.changes.get((name, index), ()):
            put(self, at, changed)
        if name == "present" and args[0] == 2:
            tick = struct.unpack("<I", get(self, TICK, 4))[0]
            step = self.steps[index % len(self.steps)]
            put(self, TICK, struct.pack("<I", (tick + step) & 0xFFFFFFFF))
        if name != "format":
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedFailure(ExpectedBackground):
    def event(self, name, *args):
        super().event(name, *args)
        if name == "present" and args[0] == 2:
            index = self.counts[name] - 1
            word(
                self.memory,
                TICK,
                value(self.memory, TICK) + self.steps[index % len(self.steps)],
            )

    def run(self, inputs, root, blob, descriptor):
        m = self.memory
        self.event("sound_bank", 255, -1)
        suffix = value(m, PREFIXES + value(m, CHARACTER, "<h"), "<B")
        patch(m, RGB, bytes(3))
        self.event("format", PATH_FORMAT, DIRECTORY, suffix, bytes(3))
        self.event(
            "file", (root + b"gover_" + bytes((suffix,)) + b".tim").split(b"\0", 1)[0]
        )
        changed, uploads, _ = expected_uploads(blob)
        patch(m, FILE, changed)
        for _, rect, pixels in uploads:
            self.event("upload", rect, pixels)
        if not value(m, DEFER, "<h"):
            self.event("sync", 0)
        patch(m, IMAGE, descriptor)
        background = self.create()
        self.release(FILE)
        self.event("archive", MUSIC, TRACKS)
        self.event("track", 4)
        word(m, TICK, 0)

        buttons = result = 0
        fade = 256
        for index in range(512):
            previous = buttons
            raw = inputs[index] if index < len(inputs) else 0
            self.event("pad", raw)
            buttons = short(raw)
            if not result and signed(value(m, TIMEOUT) * 30) < value(m, TICK, "<i"):
                result, fade = -3, -256
            if previous == 0 and result == 0 and fade == 0:
                result = {0x2000: -1, 8: -2, 9: -3}.get(buttons, 0)
                if result:
                    self.event("sound", 2, 127)
                    fade = -256
            if fade > 0:
                fade -= 4
                self.event("fade", fade, 0, 2, 0)
            elif fade < 0:
                fade += 4
                self.event("fade", fade + 256, 0, 2, 0)
                if fade == 0:
                    break
            self.draw(background, 0)
            self.event("present", 2, value(m, TICK, "<i"))
        else:
            raise ValueError("failure fixture did not reach an exit")
        self.free(background)
        self.event("present", 0, value(m, TICK, "<i"))
        self.event("stop")
        self.event("sound_bank", -1, -1)
        return result


def check_case(
    machines,
    *,
    inputs=(),
    timeout=10,
    character=0,
    steps=(1,),
    changes=None,
    deferred=0,
    want=-3,
    selected=None,
):
    blob = make_tim(0, list(range(16)), height=16)
    descriptor = struct.pack(
        "<IhhHHIhhHHI", 0, 640, 96, 5, 16, FILE + 64, 640, 480, 16, 1, FILE + 20
    )
    expected = ExpectedFailure((), descriptor, CAPACITY)
    m = expected.memory
    m.update(
        owned(
            (),
            (
                (SAVE - 8, 0x838),
                (CHARACTER - 8, 18),
                (PREFIXES - 8, 32),
                (RGB - 8, 24),
                (IMAGE - 8, 44),
            ),
        )
    )
    word(m, TIMEOUT, timeout)
    word(m, TICK, 0x12345678)
    half(m, CHARACTER, character)
    half(m, DEFER, deferred)
    patch(m, PREFIXES, b"rat\0")
    patch(m, FILE, blob)
    root = get(machines[0], DIRECTORY, 40).split(b"\0", 1)[0]
    for machine in machines:
        for at, data in m.items():
            put(machine, at, bytes(data))
        machine.events, machine.counts = [], {}
        machine.inputs, machine.steps, machine.changes = inputs, steps, changes or {}
    expected.steps, expected.changes = steps, changes or {}
    result = expected.run(inputs, root, blob, descriptor)
    if result != want:
        raise ValueError(f"scenario selected the wrong result: {result} != {want}")
    sounds = [i for i, event in enumerate(expected.events) if event[0] == "sound"]
    if selected is None:
        if sounds:
            raise ValueError("timeout scenario unexpectedly accepted input")
    else:
        pads = (
            sum(event[0] == "pad" for event in expected.events[: sounds[0]]) - 1
            if sounds
            else None
        )
        if len(sounds) != 1 or pads != selected:
            raise ValueError(f"input accepted on the wrong poll: {pads} != {selected}")
    for machine in machines:
        if machine.checked_call(RUN) != want:
            raise ValueError("failure return differs")
        if machine.events != expected.events:
            first = next(
                (
                    i
                    for i, (actual, wanted) in enumerate(
                        zip(machine.events, expected.events)
                    )
                    if actual != wanted
                ),
                min(len(machine.events), len(expected.events)),
            )
            raise ValueError(
                f"failure calls differ at {first}: {machine.events[first : first + 2]} != {expected.events[first : first + 2]}"
            )
        expect_layout(machine, [(words, used) for _, words, used in expected.blocks])
    verify(machines, m)
    return len(expected.events)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("run the exact GAME.EXE build before failure checks")
    units = {
        unit["source"]: unit
        for unit in json.loads((ROOT / "config/units.json").read_text())["game.exe"]
    }
    sources = (
        ("src/game.exe/mission_failure.c", CODE),
        ("src/game.exe/background.c", BACKGROUND_C),
        ("src/game.exe/memory.c", MEMORY_C),
    )
    code = [
        (
            address,
            compile_fixture(ROOT / path, address, units[path].get("gp_externs", ())),
        )
        for path, address in sources
    ]
    routes = (
        (RUN, CODE),
        (CREATE, BACKGROUND_C),
        (DRAW, BACKGROUND_C + 804),
        (FREE, BACKGROUND_C + 844),
        (ALLOCATE, MEMORY_C),
        (RELEASE, MEMORY_C + 812),
    )
    machines = [
        FailureMachine(original),
        FailureMachine(rebuilt),
        FailureMachine(rebuilt, routes),
    ]
    for address, body in code:
        put(machines[2], address, body)

    count = 0
    for character, choice, deferred in itertools.product(
        (-1, 0, 1, 2, 3), (0x2000, 8, 9), (0, 1, -1)
    ):
        check_case(
            machines,
            character=character,
            inputs=(0,) * 64 + (choice,),
            want={0x2000: -1, 8: -2, 9: -3}[choice],
            selected=64,
            deferred=deferred,
        )
        count += 1
    print(f"Mission failure: {count} character/input/resource calls pass", flush=True)

    count = 0
    for poll, choice in itertools.product(
        (0, 1, 31, 62, 63, 64, 65, 70), (0x2000, 8, 9)
    ):
        inputs = (0,) * poll + (choice,) * 3 + (0, choice)
        selected = poll if poll >= 64 else poll + 4 if poll + 4 >= 64 else None
        want = {0x2000: -1, 8: -2, 9: -3}[choice] if selected is not None else -3
        check_case(machines, inputs=inputs, timeout=3, want=want, selected=selected)
        count += 1
    for rejected in (1, 2, 0x4000, 0x2008, 0x8008, 0xFFFF, 0x10000, 0x12345678):
        check_case(
            machines,
            inputs=(0,) * 64 + (rejected, 8, 0, 8),
            want=-2,
            selected=65 if short(rejected) == 0 else 67,
        )
        count += 1
    for choice in (0x12000, 0x10008, 0xFFFF0009):
        check_case(
            machines,
            inputs=(0,) * 64 + (choice,),
            want={0x2000: -1, 8: -2, 9: -3}[short(choice)],
            selected=64,
        )
        count += 1
    print(
        f"Mission failure: {count} fade gates, held/combined input and return narrowing cases pass",
        flush=True,
    )

    count = 0
    for timeout in (
        -2147483648,
        -71582789,
        -71582788,
        -1,
        0,
        1,
        2,
        3,
        71582788,
        71582789,
        2147483647,
    ):
        bound = signed(timeout * 30)
        selected = 65 if bound >= 65 else None
        check_case(
            machines,
            timeout=timeout,
            inputs=(0,) * 65 + (8,),
            want=-2 if selected is not None else -3,
            selected=selected,
        )
        count += 1
    for ticks in ((0,), (3,), (1, 3), (3, 3, 1, 1)):
        bound = sum(ticks[i % len(ticks)] for i in range(65))
        check_case(
            machines,
            timeout=3,
            steps=ticks,
            inputs=(0,) * 65 + (8,),
            want=-2 if bound <= 90 else -3,
            selected=65 if bound <= 90 else None,
        )
        count += 1
    for tick in (-2147483648, -1, 0, 89, 90, 91, 2147483647):
        changes = {("pad", 65): ((TICK, struct.pack("<i", tick)),)}
        selected = 65 if tick <= 90 else None
        check_case(
            machines,
            timeout=3,
            inputs=(0,) * 65 + (8,),
            changes=changes,
            want=-2 if selected is not None else -3,
            selected=selected,
        )
        count += 1
    print(
        f"Mission failure: {count} signed timeout edges and supplied tick schedules pass",
        flush=True,
    )

    changes = (
        {("sound_bank", 0): ((CHARACTER, struct.pack("<h", 2)), (PREFIXES + 2, b"X"))},
        {("track", 0): ((TICK, struct.pack("<I", 0xFFFFFFFF)),)},
        {("pad", 65): ((TIMEOUT, struct.pack("<i", 2)),)},
        {("sound", 0): ((TIMEOUT, struct.pack("<i", -1)),)},
        {
            ("fade", 64): (
                (CURRENT_OT, struct.pack("<I", 0x80130200)),
                (BACKGROUND + 16, b"\x12\x34\x56"),
            )
        },
    )
    for change in changes:
        expired = ("pad", 65) in change
        check_case(
            machines,
            inputs=(0,) * 65 + (8,),
            changes=change,
            want=-3 if expired else -2,
            selected=None if expired else 65,
        )
    print(
        f"Mission failure: {len(changes)} live resource/input/audio boundary mutations pass with full heap/save/global guards and returning ABI",
        flush=True,
    )


if __name__ == "__main__":
    main()
