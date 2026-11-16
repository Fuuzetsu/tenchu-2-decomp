#!/usr/bin/env python3
"""Check graphics initialization and its first presentation/page transitions.

Reuses the existing presentation, guarded-state and ABI fixtures. Video-mode,
memset, SDK work pointers and ordering descriptors execute; hardware setup,
projection, view, font upload/open and low-level table fill remain boundaries.
"""

import hashlib
import itertools
import json

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read, write
from check_geometry import ROOT
from check_graphics import get, put
from check_map_models import owned
from check_presentation import (
    BUFFER,
    CODE,
    COMMON_GP,
    CURRENT,
    PAGE,
    PAGES,
    PRESENT,
    SWITCH,
    TABLES,
    TICK,
    WORK,
    PresentationMachine,
    calls,
    change,
    execute,
    setup as presentation_setup,
    state,
)

INIT, VIEW, TAGS, DEPTH, VIDEO = (
    0x8001715C,
    0x80094608,
    0x80094668,
    0x8008EA98,
    0x80087338,
)
(
    SET_VIDEO,
    MASK,
    GRAPH,
    BUFFERS,
    INIT_3D,
    PROJECTION,
    MEMSET,
    SET_VIEW,
    FONT_LOAD,
    FONT_OPEN,
) = (
    0x8006B790,
    0x8006C524,
    0x80072740,
    0x80073280,
    0x80073320,
    0x800733A0,
    0x8007FA10,
    0x80073FB0,
    0x8006B800,
    0x8006B8A0,
)
BOUNDARIES = {
    SET_VIDEO: ("video", 1),
    MASK: ("mask", 1),
    GRAPH: ("graph", 5),
    BUFFERS: ("buffers", 4),
    INIT_3D: ("init_3d", 0),
    PROJECTION: ("projection", 1),
    MEMSET: ("memset", 3),
    SET_VIEW: ("view", 1),
    FONT_LOAD: ("font_load", 2),
    FONT_OPEN: ("font_open", 6),
}
INIT_GP = (
    "ModelDepthLimit",
    "GameTick",
    "DrawingPage",
    "CurrentDrawPackets",
    "CurrentOrderingTable",
)


class InitMachine(PresentationMachine):
    def __init__(self, image, code=None):
        super().__init__(image, code)
        for address in (INIT, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        if address == INIT:
            if address in self.code:
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.code[address][0])
            return
        if address not in BOUNDARIES:
            return super().boundary(cpu, address, size, data)
        name, count = BOUNDARIES[address]
        stack = cpu.reg_read(mips.UC_MIPS_REG_SP)
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i)
            if i < 4
            else read(self, stack + i * 4, "<I")[0]
            for i in range(count)
        )
        index = self.calls[name]
        self.calls[name] += 1
        observed = dict(
            state(self), view=get(self, VIEW, 32), depth=read(self, DEPTH, "<i")
        )
        self.events.append((name, args, observed))
        for at, value in self.changes.get((name, index), ()):
            put(self, at, value)
        if address in (SET_VIDEO, MEMSET):
            return
        cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machines, *, changes=None, **parameters):
    presentation_setup(machines, changes=changes, **parameters)
    extra = ((TABLES - 8, 88), (TAGS - 8, 0x4040 + 16), (VIDEO - 8, 20))
    owned(machines, extra)
    for machine in machines:
        machine.regions = [
            region for region in machine.regions if region[0] != TABLES - 8
        ] + list(extra)
        machine.integration = True
        write(machine, VIDEO, "<i", -7)
        write(machine, DEPTH, "<i", -321)


def check_defaults(machines):
    count = 0
    for page, tick in itertools.product(
        (-32768, -1, 0, 1, 32767), (-2147483648, -1, 0, 2147483647)
    ):
        setup(machines, page=page, tick=tick, phase=-7, pending=-1)
        before = state(machines[0])
        tags = get(machines[0], TAGS, 0x4040)
        second = read(machines[0], TABLES + 20, "<5I")
        _, events = execute(machines, INIT)
        expected = [
            ("video", (0,)),
            ("mask", (0,)),
            ("graph", (320, 240, 0x34, 1, 0)),
            ("buffers", (0, 0, 0, 240)),
            ("init_3d", ()),
            ("projection", (300,)),
            ("memset", (VIEW, 0, 32)),
            ("view", (VIEW,)),
            ("set_work", (PAGES,)),
            ("clear", (0, 0, TABLES)),
            ("clear_tags", (TAGS, 2048)),
            ("font_load", (960, 256)),
            ("font_open", (0xFFFFFF70, 0xFFFFFF98, 288, 208, 0, 2048)),
        ]
        if calls(events) != expected:
            raise ValueError(
                "graphics initialization call order or stack arguments differ"
            )
        wanted = dict(
            before,
            tick=(0,),
            page=(0,),
            buffer=(PAGES,),
            current=(TABLES,),
            work=(PAGES,),
        )
        if (
            state(machines[0]) != wanted
            or read(machines[0], VIDEO, "<i") != (0,)
            or read(machines[0], DEPTH, "<i") != (1750,)
        ):
            raise ValueError(
                "initialization reset or retained presentation state differs"
            )
        if get(machines[0], VIEW, 32) != bytes(32) or next(
            event[2]["view"] for event in events if event[0] == "view"
        ) != bytes(32):
            raise ValueError("view was not fully cleared before SDK submission")
        if read(machines[0], TABLES, "<5I") != (11, TAGS, 0, 0, TAGS + 8188) or read(
            machines[0], TABLES + 20, "<5I"
        ) != (11, TAGS + 0x2040, *second[2:]):
            raise ValueError(
                "two ordering descriptors or initial clear ownership differ"
            )
        if get(machines[0], TAGS + 8192, 0x2040) != tags[8192:]:
            raise ValueError("initial clear overwrote the table gap or second page")
        count += 1
    return count


def check_callbacks(machines):
    edits = [
        ("graph", [change(VIEW, "<8I", *range(8)), change(TICK, "<i", 123)]),
        ("view", [change(DEPTH, "<i", 789), change(PAGE, "<h", 1)]),
        ("set_work", [change(PAGE, "<h", 1)]),
        ("clear", [change(TICK, "<i", 456), change(CURRENT, "<I", TABLES + 20)]),
        ("font_load", [change(VIEW, "<i", -789), change(DEPTH, "<i", 1900)]),
        ("font_open", [change(PAGE, "<h", -1), change(BUFFER, "<I", PAGES + 64)]),
    ]
    for name, changes in edits:
        setup(machines, changes={(name, 0): changes})
        _, events = execute(machines, INIT)
        if name == "set_work" and ("clear", (0, 0, TABLES + 20)) not in calls(events):
            raise ValueError(
                "initialization did not reload the page after SDK work setup"
            )
        if name == "view" and (
            read(machines[0], DEPTH, "<i") != (1750,)
            or read(machines[0], PAGE, "<h") != (0,)
        ):
            raise ValueError("initialization failed to overwrite view callback state")
        if name == "font_load" and read(machines[0], DEPTH, "<i") != (1900,):
            raise ValueError("initialization overwrote final font callback state")
    return len(edits)


def check_frames(machines):
    count = 0
    for entry in (PRESENT, SWITCH):
        setup(machines)
        execute(machines, INIT)
        for used, elapsed, interval in (
            (64, 0, 2),
            (0x14000, 480, 2),
            (64, 480, -1),
            (64, 480, 2),
        ):
            page = read(machines[0], PAGE, "<h")[0]
            tick = read(machines[0], TICK, "<i")[0]
            for machine in machines:
                machine.elapsed = elapsed
                write(machine, WORK, "<I", read(machine, BUFFER, "<I")[0] + used)
            execute(machines, entry, interval)
            next_page = 1 - page
            expected_tick = tick + int(used < 0x14000 and interval >= 0)
            if read(machines[0], PAGE, "<h") != (next_page,) or read(
                machines[0], TICK, "<i"
            ) != (expected_tick,):
                raise ValueError(
                    "initialized graphics did not retain ordinary/overflow/negative-interval transitions"
                )
            if read(machines[0], TABLES + next_page * 20, "<5I") != (
                11,
                TAGS + next_page * 0x2040,
                0,
                0,
                TAGS + next_page * 0x2040 + 8188,
            ):
                raise ValueError(
                    "presentation lost the initialized ordering-table spacing"
                )
            count += 1
        execute(machines, INIT)
        if read(machines[0], PAGE, "<h") != (0,) or read(machines[0], TICK, "<i") != (
            0,
        ):
            raise ValueError("reinitialization did not restart the graphics clock/page")
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError(
            "run the exact GAME.EXE build before graphics initialization checks"
        )
    code = {
        PRESENT: (
            CODE,
            compile_fixture(
                ROOT / "src/game.exe/present_frame.c",
                CODE,
                (
                    *COMMON_GP,
                    "PresentationUnknownFlag",
                    "FrameLateness",
                    "LateFramePhase",
                ),
            ),
        ),
        SWITCH: (
            CODE + 0x10000,
            compile_fixture(
                ROOT / "src/game.exe/drawing_buffer.c", CODE + 0x10000, COMMON_GP
            ),
        ),
        INIT: (
            CODE + 0x20000,
            compile_fixture(
                ROOT / "src/game.exe/graphics_init.c", CODE + 0x20000, INIT_GP
            ),
        ),
    }
    machines = [
        InitMachine(original),
        InitMachine(rebuilt),
        InitMachine(original, code),
    ]
    print(
        f"Graphics initialization: {check_defaults(machines)} retained-state and {check_callbacks(machines)} live-callback cases pass original/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Initialized graphics: {check_frames(machines)} presentation/overflow/reinitialization steps pass",
        flush=True,
    )


if __name__ == "__main__":
    main()
