#!/usr/bin/env python3
"""Check complete SDK graphics source and game initialization/presentation.

Projection transfers and reference-view math execute in the bounded COP2 model.
Graph/display setup, draw-buffer offset application, GPU submission, VSync, font
operations and low-level ordering-table fill are supplied boundaries. These are
CPU/source checks, not rendered-pixel or ordinary-play evidence.
"""

import argparse
from collections import Counter
import itertools
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, short
from check_graphics import get, put
import check_graphics_init as initialization
import check_models as models
import check_presentation as presentation
import check_sdk_euler as euler
import check_sdk_view as view
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import same

SDK = (
    "GsInit3D",
    "GsSetProjection",
    "GsDrawOt",
    "GsClearOt",
    "GsSetWorkBase",
    "GsGetWorkBase",
)
ENGINE = (
    "InitGraphicsSystem",
    "PresentFrame",
    "SwitchDrawingBuffer",
    "CompactOrderingTable",
)
ORG = view.STATE["GsWSMATRIX_ORG"]
STATE = dict(
    view.STATE,
    **{
        "SdkScreenPosition": ORG - 248,
        "HWD0": ORG - 104,
        "VWD0": ORG - 100,
        "SdkDepthLimit": ORG - 96,
        "GsLIGHT_MODE": ORG - 92,
        "GsCLIP3near": ORG - 88,
        "SdkWorkBase": ORG + 280,
    },
)
BOUNDARIES = {
    "SetDispMask": 1,
    "GsInitGraph": 5,
    "GsDefDispBuff": 4,
    "GsSetDrawBuffOffset": 0,
    "FntLoad": 2,
    "FntOpen": 6,
    "ResetGraph": 1,
    "DrawSync": 1,
    "VSync": 1,
    "GsSwapDispBuff": 0,
    "GsSortClear": 4,
    "DrawOTag": 1,
    "ClearOTagR": 2,
}
EDGE = (
    -2147483648,
    -2147483647,
    -65537,
    -65536,
    -32769,
    -3,
    -1,
    0,
    1,
    3,
    32767,
    65535,
    65536,
    2147483647,
)


class GraphicsMachine(view.ViewMachine):
    def __init__(self, image, symbols, gp, target, sources=()):
        super().__init__(image, symbols, gp, target, sources)
        self.state.update(
            {
                name: address if sources else symbols[name]
                for name, address in STATE.items()
            }
        )
        self.state_base = self.state["GsWSMATRIX_ORG"] - 256
        self.symbols["SDKWorkBase"] = self.state["SdkWorkBase"]
        if sources:
            for name in STATE.keys() - view.STATE.keys():
                poison = b"\xd7" * 4
                put(self, symbols[name], poison)
                self.poison.append((symbols[name], poison))
        self.commands, self.visits = [], Counter()
        self.fill_tables, self.action, self.elapsed = False, None, 0
        for name in BOUNDARIES:
            at = symbols[name]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, name, begin=at, end=at
            )
        for name in (*SDK, *ENGINE):
            at = self.redirects.get(symbols[name], symbols[name])
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.enter, name, begin=at, end=at)
        at = symbols["SetGeomScreen"]
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.matrix_cop2, begin=at, end=at + 8)

    def enter(self, cpu, address, size, name):
        self.visits[name] += 1

    def boundary(self, cpu, address, size, name):
        stack = cpu.reg_read(mips.UC_MIPS_REG_SP)
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + index)
            if index < 4
            else struct.unpack("<I", get(self, stack + index * 4, 4))[0]
            for index in range(BOUNDARIES[name])
        )
        event = (name, args)
        if name == "GsSetDrawBuffOffset":
            event += (get(self, self.state["SdkScreenPosition"], 4),)
        self.commands.append(event)
        if name == "GsInitGraph":
            put(self, self.state["HWD0"], struct.pack("<2I", *args[:2]))
        if name == "ClearOTagR" and self.fill_tables:
            start, count = args
            if not 0 < count <= 2048:
                raise ValueError("unexpected integration ordering-table extent")
            for index in range(count):
                put(
                    self,
                    start + 4 * index,
                    struct.pack(
                        "<I",
                        0xFFFFFF if index == 0 else (start + 4 * index - 4) & 0xFFFFFF,
                    ),
                )
        if self.action:
            self.action(self, name, args)
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.elapsed if name == "VSync" else 0)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def reset(self):
        super().reset()
        put(self, self.state_base + 512, b"\x69" * 512)
        self.commands.clear()
        self.fill_tables, self.action = False, None

    def snapshot(self):
        return (*super().snapshot(), get(self, self.state_base + 512, 512))

    def call(self, *args, **kwargs):
        self.commands.clear()
        return super().call(*args, **kwargs)


def controls(machines):
    count = 0
    rng = random.Random(0x106)
    words = sorted(
        {value & 0xFFFFFFFF for value in EDGE}
        | {rng.getrandbits(32) for _ in range(64)}
    )
    for value in words:
        states = []
        for machine in machines:
            machine.reset()
            initial = machine.snapshot()
            machine.call("GsSetProjection", value)
            expected = list(initial)
            expected[2] = list(expected[2])
            # The bounded model records the raw CTC2 input word, not a hardware
            # readback or projection result for the GTE's 16-bit H register.
            expected[2][26] = value
            if machine.snapshot() != tuple(expected):
                raise ValueError("projection transfer changed unrelated state")
            machine.call("GsSetWorkBase", value)
            if machine.call("GsGetWorkBase") & 0xFFFFFFFF != value:
                raise ValueError("packet work setter/getter differs")
            changed = value ^ 0xA55AA55A
            put(machine, machine.state["SdkWorkBase"], struct.pack("<I", changed))
            if machine.call("GsGetWorkBase") & 0xFFFFFFFF != changed:
                raise ValueError("packet work getter did not reload shared state")
            states.append(machine.snapshot())
        same(states, (value, "projection/work"))
        count += 1
    for length, origin, (offset, point) in itertools.product(
        (0, 1, 2, 11, 15, 30, 31, 32, 33, -1, -2147483648, 2147483647),
        (0, 1, view.INPUT + 64, 0x7FFFFFFC, 0xFFFFFFFC),
        ((0, 0), (1, 65535), (-1, -32768), (65536, 65537)),
    ):
        states = []
        tag = (origin + ((4 << (length & 31)) & 0xFFFFFFFF) - 4) & 0xFFFFFFFF
        for machine in machines:
            machine.reset()
            put(
                machine,
                view.INPUT,
                struct.pack(
                    "<5I", length & 0xFFFFFFFF, origin, 0x12345678, 0x87654321, 17
                ),
            )
            expected = bytearray(get(machine, view.WORK, 1024))
            struct.pack_into(
                "<3I",
                expected,
                view.INPUT - view.WORK + 8,
                offset & 65535,
                point & 65535,
                tag,
            )
            machine.call("GsClearOt", offset, point, view.INPUT)
            if get(machine, view.WORK, 1024) != expected or machine.commands != [
                ("ClearOTagR", (origin, (1 << (length & 31)) & 0xFFFFFFFF))
            ]:
                raise ValueError(
                    "ordering descriptor, shift or supplied fill call differs"
                )
            machine.call("GsDrawOt", view.INPUT)
            if (
                machine.commands != [("DrawOTag", (tag,))]
                or get(machine, view.WORK, 1024) != expected
            ):
                raise ValueError("ordering submission did not use the current tag")
            states.append(machine.snapshot())
        same(states, (length, origin, offset, point, "ordering controls"))
        count += 1
    return count


def initialization_cases(machines):
    count = 0
    for width, height, mutate in itertools.product(EDGE, EDGE, (False, True)):
        states = []
        position = struct.pack(
            "<2h",
            *(
                short(value // 2 if value >= 0 else -((-value) // 2))
                for value in (width, height)
            ),
        )
        for machine in machines:
            machine.reset()
            put(machine, machine.state["HWD0"], struct.pack("<2i", width, height))
            expected = bytearray(get(machine, machine.state_base, 1024))
            first = machine.state["SdkScreenPosition"] - machine.state_base
            expected[first : first + 4] = position
            if mutate:

                def alter(current, name, args):
                    if name == "GsSetDrawBuffOffset":
                        for field, value in (
                            ("SdkScreenPosition", 0x12345678),
                            ("HWD0", 123),
                            ("GsCLIP3near", 456),
                            ("GsLIGHT_MODE", 789),
                            ("SdkDepthLimit", 999),
                        ):
                            put(current, current.state[field], struct.pack("<I", value))

                machine.action = alter
                struct.pack_into("<I", expected, first, 0x12345678)
                struct.pack_into(
                    "<I", expected, machine.state["HWD0"] - machine.state_base, 123
                )
            for field, value in (
                ("GsCLIP3near", 10),
                ("GsLIGHT_MODE", 0),
                ("SdkDepthLimit", 0x3FFF),
            ):
                struct.pack_into(
                    "<I", expected, machine.state[field] - machine.state_base, value
                )
            machine.call("GsInit3D")
            if get(
                machine, machine.state_base, 1024
            ) != expected or machine.commands != [
                ("GsSetDrawBuffOffset", (), position)
            ]:
                raise ValueError(
                    "3D initialization truncation, callback or store order differs"
                )
            states.append(machine.snapshot())
        same(states, (width, height, mutate, "3D initialization"))
        count += 1
    return count


def frame_state(machine):
    return (
        presentation.state(machine),
        tuple(get(machine, at, size) for at, size in machine.regions),
        get(machine, machine.symbols["CameraReferenceView"], 32),
        get(machine, machine.symbols["ModelDepthLimit"], 4),
        machine.snapshot(),
        machine.commands[:],
    )


def lifetimes(machines):
    count = 0
    for entry in ("PresentFrame", "SwitchDrawingBuffer"):
        for machine in machines:
            machine.reset()
            initialization.setup([machine])
            machine.fill_tables = True
            machine.call("InitGraphicsSystem")
            if get(machine, machine.state["SdkScreenPosition"], 4) != struct.pack(
                "<2h", 160, 120
            ):
                raise ValueError("game initialization did not center the SDK screen")
            if machine.gte_control[26] != 300:
                raise ValueError("game initialization did not publish projection")
            if get(machine, machine.state["GsWSMATRIX"], 32) != models.IDENTITY_MATRIX:
                raise ValueError("zero initial camera did not publish identity")
        same([frame_state(machine) for machine in machines], (entry, "initialize"))
        for frame in range(64):
            used, elapsed, interval = (
                (64, 0, 2),
                (0x14000, 480, 2),
                (64, 480, -1),
                (64, 480, 2),
                (0, 240, 0),
                (0x13FFC, 239, 1),
            )[frame % 6]
            rows = []
            for machine in machines:
                s = machine.symbols
                machine.elapsed = elapsed
                page = struct.unpack("<h", get(machine, s["DrawingPage"], 2))[0]
                tick = struct.unpack("<i", get(machine, s["GameTick"], 4))[0]
                packet = struct.unpack("<I", get(machine, s["CurrentDrawPackets"], 4))[
                    0
                ]
                put(
                    machine,
                    machine.state["SdkWorkBase"],
                    struct.pack("<I", packet + used),
                )
                put(
                    machine,
                    s["CameraReferenceView"],
                    struct.pack(
                        "<7iI",
                        71 * frame - 2500,
                        -1700,
                        -131 * frame + 3000,
                        17,
                        -37,
                        53,
                        (257 * frame - 1024) * 360,
                        0,
                    ),
                )
                machine.call("GsSetRefView2", s["CameraReferenceView"])
                result = machine.call(entry, interval)
                next_page = struct.unpack("<h", get(machine, s["DrawingPage"], 2))[0]
                if result != 1 - page or next_page != result:
                    raise ValueError("carried page transition differs")
                if used >= 0x14000 or interval < 0:
                    if struct.unpack("<i", get(machine, s["GameTick"], 4))[0] != tick:
                        raise ValueError(
                            "overflow/negative interval advanced the clock"
                        )
                expected_work = s["DrawPackets"] + next_page * 0x14000
                if (
                    struct.unpack("<I", get(machine, machine.state["SdkWorkBase"], 4))[
                        0
                    ]
                    != expected_work
                ):
                    raise ValueError("carried work pointer did not follow the page")
                rows.append(frame_state(machine))
            same(rows, (entry, frame, "carried graphics"))
            count += 1
        for machine in machines:
            machine.call("InitGraphicsSystem")
        same([frame_state(machine) for machine in machines], (entry, "reinitialize"))
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--part", choices=("all", "controls", "init", "lifetime"), default="all"
    )
    args = parser.parse_args()
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols = (
            dict(models.MAIN_SYMBOLS) | initialization.MAIN_SYMBOLS | bindings(target)
        )
        if target == "trial.exe":
            symbols.update(
                MemoryBase=0x800DB000, MemoryCapacity=0x483FE, SDKVideoMode=0x8007C8E4
            )
        spec = specs[target]
        offset = symbols["SdkRotationTrig"] - int(spec["load"], 0) + spec["header_size"]
        sources = euler.source_pack(
            target,
            original[offset : offset + euler.TABLE_BYTES],
            False,
            extra_entries=(*view.ENTRIES, *SDK, *ENGINE),
            extra_units=tuple(
                {"source": f"nonmatching/sdk/{file}.c", "functions": [name]}
                for file, name in (
                    ("gs_coordinate", "GsInitCoordinate2"),
                    ("gs_get_lw", "GsGetLw"),
                    ("gs_get_ls", "GsGetLs"),
                    ("gs_view_scale", "GsScaleReferenceView"),
                    ("gs_reference_view", "GsSetRefView2"),
                    ("gs_init_3d", "GsInit3D"),
                    ("gs_set_work", "GsSetWorkBase"),
                )
            ),
            extra_symbols=STATE,
            rodata_bytes=140,
        )
        machines = [
            GraphicsMachine(image, symbols, int(spec["gp"], 0), target, source)
            for image, source in ((original, ()), (rebuilt, ()), (original, sources))
        ]
        for part, check in (
            ("controls", controls),
            ("init", initialization_cases),
            ("lifetime", lifetimes),
        ):
            if args.part in ("all", part):
                print(
                    f"{target}: {check(machines)} SDK graphics {part} cases pass "
                    "original, rebuilt and independent source",
                    flush=True,
                )
        if args.part == "all" and any(
            not machines[2].visits[name] for name in (*SDK, *ENGINE)
        ):
            raise ValueError("complete graphics source/consumer was not executed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
