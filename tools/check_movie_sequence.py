#!/usr/bin/env python3
"""Check main-game movie dispatch, input latches and post-movie state restoration.

Uses the existing guarded state and saved-register fixtures. Formatting and map
storage setup execute; module loading/decoding, audio, GPU, memory clearing,
pad input and presentation are supplied boundaries, not playback or play proof.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine, SAVED
from check_backgrounds import value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import (
    CELLS_POINTER,
    DATA,
    DATA_POINTER,
    REGION,
    REGION_SIZE,
    RESIDENT,
    SCRATCH,
    SCRATCH_POINTER,
    SLOTS_POINTER,
    STORAGE,
    owned,
)
from check_sprite_spawns import half
from check_water_effects import peek

RUN, CODE, STORAGE_C = 0x8006320C, 0x80180000, 0x80190000
RESOURCE, COUNTS, RGB = 0x8008E9C0, 0x80085BA0, 0x8008E4D8
MODULE, FORMAT = 0x80013180, 0x800131A4
BOUNDARIES = {
    0x8001524C: ("module", 1),
    0x8006C524: ("display", 1),
    0x80080710: ("format", 3),
    0x800D0668: ("open", 2),
    0x800D07AC: ("decode", 0),
    0x800D088C: ("close", 0),
    0x800D0914: ("volume", 1),
    0x8001674C: ("master", 1),
    0x8006AA90: ("vsync", 1),
    0x80017280: ("present", 1),
    0x80015D38: ("pad", 0),
    0x800728D0: ("graph", 4),
    0x80073320: ("3d", 0),
    STORAGE: ("storage", 0),
    0x8007FA10: ("memset", 3),
    0x8006C740: ("clear", 4),
}


def checked_call(machine, entry, overrides=None):
    saved = {register: 0x12340000 + i * 17 for i, register in enumerate(SAVED)}
    saved.update(overrides or {})
    for register, number in saved.items():
        machine.cpu.reg_write(register, number & 0xFFFFFFFF)
    result = machine.call(entry)
    if (
        machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
        or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != 0x8008E464
        or any(machine.cpu.reg_read(reg) != n & 0xFFFFFFFF for reg, n in saved.items())
    ):
        raise ValueError("sequence did not preserve its caller's saved registers/SP/GP")
    return result


class MovieMachine(ThinkingMachine):
    def __init__(self, image, code=None, storage=None):
        super().__init__(image)
        self.source = code is not None
        if self.source:
            put(self, CODE, code)
            put(self, STORAGE_C, storage)
        self.events, self.indices, self.changes = [], {}, {}
        self.frames, self.inputs, self.module_result = (), (), 0
        for entry in (RUN, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address == RUN:
            if self.source:
                cpu.reg_write(mips.UC_MIPS_REG_PC, CODE)
            return
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        index = self.indices.get(name, 0)
        result = 0
        if name == "format":
            args = args[1:]
        elif name == "open":
            args = (get(self, args[0], 256).split(b"\0", 1)[0], args[1])
        elif name == "graph":
            args = (
                *args,
                struct.unpack(
                    "<I", get(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, 4)
                )[0],
            )
        elif name == "clear":
            args = (struct.unpack("<4h", get(self, args[0], 8)), *args[1:])
        elif name in ("decode", "pad"):
            values = self.frames if name == "decode" else self.inputs
            if index >= len(values) and name == "decode":
                raise ValueError("movie requested an unexpected extra decoded frame")
            result = values[index] if index < len(values) else 0
            args = (result & 0xFFFFFFFF,)
        elif name == "module":
            result = self.module_result
        self.events.append((name, args, get(self, RGB, 3)))
        self.indices[name] = index + 1
        for at, changed in self.changes.get((name, index), ()):
            put(self, at, changed)
        if name == "storage":
            if self.source:
                cpu.reg_write(mips.UC_MIPS_REG_PC, STORAGE_C + STORAGE - 0x80047E70)
            return
        if name == "format":
            return
        if name == "memset":
            put(self, args[0], bytes((args[1] & 255,)) * args[2])
            result = args[0]
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def expected_call(memory, inputs, frames, prior, changes):
    events, indices = [], {}

    def event(name, *args):
        args = tuple(arg & 0xFFFFFFFF if isinstance(arg, int) else arg for arg in args)
        events.append((name, args, peek(memory, RGB, 3)))
        index = indices.get(name, 0)
        indices[name] = index + 1
        for at, data in changes.get((name, index), ()):
            patch(memory, at, data)

    def limit():
        return value(memory, COUNTS + value(memory, RESOURCE, "<h") * 4)

    if limit() == 0:
        return 1, events
    event("module", MODULE)
    event("display", 1)
    resource = value(memory, RESOURCE, "<h")
    event("format", FORMAT, resource)
    event("open", f"\\TENCHU2\\MOVIE\\MOV{resource:02d}S.STR;1".encode(), 1)
    patch(memory, RGB, bytes(3))
    event("volume", -1)
    event("master", 127)
    frame, buttons, decoded, result = -1, prior, 0, 1
    for index in range(256):
        if frame < 0:
            frame = 0
        else:
            frame = signed(frames[decoded])
            decoded += 1
            event("decode", frame)
        event("vsync", 2)
        event("present", -1)
        previous = buttons
        raw = inputs[index] if index < len(inputs) else 0
        event("pad", raw)
        buttons = short(raw)
        if previous == 0 and buttons in (8, 0x2000):
            break
        if buttons == 9:
            result = -3
            break
        if frame >= signed(limit() - 3):
            break
    else:
        raise ValueError("movie fixture did not terminate")
    event("volume", 0)
    event("master", 0)
    event("close")
    event("graph", 320, 240, 0x34, 1, 0)
    event("3d")
    event("storage")
    event("memset", REGION, 0, REGION_SIZE)
    patch(memory, REGION, bytes(REGION_SIZE))
    for at, number in (
        (SLOTS_POINTER, REGION),
        (DATA_POINTER, DATA),
        (CELLS_POINTER, REGION + 0x5AC00),
        (SCRATCH_POINTER, SCRATCH),
    ):
        word(memory, at, number)
    half(memory, RESIDENT, -1)
    patch(memory, RGB, bytes(3))
    event("clear", (0, 0, 320, 480), 0, 0, 0)
    event("present", 0)
    return result, events


def check_case(
    machines,
    *,
    resource=1,
    count=100,
    inputs=(),
    frames=(97,),
    prior=0x12340011,
    changes=None,
    module_result=0,
    want=1,
    frame_counts=None,
):
    expected = owned(
        (),
        (
            (COUNTS - 8, 68),
            (RESOURCE - 8, 20),
            (RGB - 8, 24),
            (0x80010000 - 8, 0x838),
            (REGION - 8, REGION_SIZE + 16),
            (SLOTS_POINTER - 8, 44),
            (RESIDENT - 8, 20),
        ),
    )
    if frame_counts is None:
        for index in range(13):
            word(expected, COUNTS + index * 4, count)
        word(expected, COUNTS + resource * 4, count)
    else:
        patch(expected, COUNTS, frame_counts)
    half(expected, RESOURCE, resource)
    for machine in machines:
        for at, data in expected.items():
            put(machine, at, bytes(data))
        machine.events, machine.indices = [], {}
        machine.inputs, machine.frames = inputs, frames
        machine.changes, machine.module_result = changes or {}, module_result
    result, events = expected_call(expected, inputs, frames, prior, changes or {})
    if result != want:
        raise ValueError(f"movie scenario returned {result} instead of {want}")
    for machine in machines:
        actual = checked_call(machine, RUN, {mips.UC_MIPS_REG_S1: prior})
        if actual != want or machine.events != events:
            first = next(
                (i for i, (a, b) in enumerate(zip(machine.events, events)) if a != b),
                min(len(machine.events), len(events)),
            )
            raise ValueError(
                f"movie result/events differ: {actual} != {want}, at {first}: {machine.events[first : first + 2]} != {events[first : first + 2]}"
            )
    verify(machines, expected)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("run the exact GAME.EXE build before movie checks")
    units = {
        u["source"]: u
        for u in json.loads((ROOT / "config/units.json").read_text())["game.exe"]
    }
    code, storage = (
        compile_fixture(ROOT / path, address, units[path].get("gp_externs", ()))
        for path, address in (
            ("src/game.exe/movie_sequence.c", CODE),
            ("src/game.exe/map_model_storage.c", STORAGE_C),
        )
    )
    machines = [
        MovieMachine(original),
        MovieMachine(rebuilt),
        MovieMachine(rebuilt, code, storage),
    ]
    count = 0
    for resource in range(-1, 14):
        for length in (
            0,
            1,
            2,
            3,
            4,
            -1,
            -2147483648,
            -2147483647,
            -2147483646,
            -2147483645,
            2147483647,
        ):
            check_case(machines, resource=resource, count=length, frames=(0x7FFFFFFF,))
            count += 1
    print(f"Movie sequence: {count} resource/frame-limit edges pass", flush=True)

    count = 0
    for prior, buttons in itertools.product(
        (0, 1, 8, 0x10000, 0x80000000, 0xFFFFFFFF),
        (0, 8, 0x2000, 9, 0x2008, 0x8008, 0x10008, 0xFFFF0009),
    ):
        check_case(
            machines,
            prior=prior,
            inputs=(buttons, buttons, 0, 8),
            frames=(0, 0, 0),
            want=-3 if short(buttons) == 9 else 1,
        )
        count += 1
    for frames in ((-1, 97), (-1, -2, 97), (-2147483648, 0, 96, 97), (96, 95, 97)):
        check_case(machines, frames=frames)
        count += 1
    print(
        f"Movie sequence: {count} caller-latch, held/combined input and negative-frame recovery cases pass",
        flush=True,
    )

    mutations = (
        {("module", 0): ((RESOURCE, struct.pack("<h", 12)),)},
        {("open", 0): ((RGB, b"\x12\x34\x56"),)},
        {("master", 0): ((COUNTS + 4, struct.pack("<i", 3)),)},
        {("pad", 0): ((COUNTS + 4, struct.pack("<i", 0)),)},
        {
            ("decode", 0): (
                (RESOURCE, struct.pack("<h", 2)),
                (COUNTS + 8, struct.pack("<i", 1000)),
            )
        },
        {("close", 0): ((RGB, b"\xa1\xb2\xc3"), (RESIDENT, struct.pack("<h", 17)))},
    )
    for changes, loaded in itertools.product(mutations, (0, -1)):
        check_case(machines, changes=changes, module_result=loaded, frames=(97, 997))
    print(
        f"Movie sequence: {len(mutations) * 2} live module/frame/input/cleanup mutations pass with complete map/save/global guards and returning ABI",
        flush=True,
    )


if __name__ == "__main__":
    main()
