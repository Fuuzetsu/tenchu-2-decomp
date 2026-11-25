#!/usr/bin/env python3
"""Check complete SDK display setup, buffer swaps and game frame presentation.

The three CPU lanes retain real ordering insertion and geometry-offset/far-color
transfers. InitGeom, GPU environment publication, display masks, synchronization
and fonts are supplied device boundaries. This is not rendered-play evidence.
"""

import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, short, signed
from check_graphics import get, put
import check_graphics_init as initialization
import check_models as models
import check_sdk_euler as euler
import check_sdk_graphics as graphics
import check_sdk_view as view
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import same

WORK, OT, TAGS = 0x80180000, 0x80180200, 0x80181000
NEW = {
    "gs_graph": (
        "GsConfigureDisplay",
        "GsInitGraph2",
        "GsResetGraphState",
        "GsSortClear",
    ),
    "gs_display_offset": ("GsSetDrawBuffOffset",),
    "gs_display_clip": ("GsSetDrawBuffClip",),
    "gs_display_swap": ("GsSwapDispBuff",),
    "gs_display_buffers": ("GsDefDispBuff",),
}
ENTRIES = tuple(name for group in NEW.values() for name in group) + (
    "GsInitGraph",
    "gte_init",
)
ORG = 0x801C0000
DISPLAY_OFFSETS = {
    "GsDRAWENV": -240,
    "GsDISPENV": -144,
    "CLIP2": -120,
    "PSDIDX": -108,
    "PSDGPU": -106,
    "SdkDisplayX": -264,
    "SdkDisplayY": -260,
    "SdkDisplayOffsetX": -256,
    "SdkDisplayOffsetY": -252,
    "SdkClearTiles": -296,
    "SdkInitialLightMatrix": -80,
    "SdkInitialColorMatrix": -48,
    "GsORGOFSX": -124,
    "GsORGOFSY": -122,
}
STATE = {name: ORG + at - graphics.ORG for name, at in graphics.STATE.items()} | {
    name: ORG + offset for name, offset in DISPLAY_OFFSETS.items()
}
DEVICES = {"PutDrawEnv": 1, "PutDispEnv": 1, "InitGeom": 0}
OBSERVE = {"SetGeomOffset": 2, "SetFarColor": 3, "AddPrim": 2, "GetVideoMode": 0}


class WidthTrap(Exception):
    """The original or independent source reached its explicit BREAK 7."""


class DisplayMachine(graphics.GraphicsMachine):
    def __init__(self, image, symbols, gp, target, sources=()):
        super().__init__(image, symbols, gp, target, sources)
        self.independent = bool(sources)
        self.state.update(
            {name: at if sources else symbols[name] for name, at in STATE.items()}
        )
        self.identity = self.state["GsIDMATRIX"]
        self.state_base = self.state["GsWSMATRIX_ORG"] - 328
        self.original_base = symbols["GsWSMATRIX_ORG"] - 328
        self.symbols["SDKWorkBase"] = self.state["SdkWorkBase"]
        self.poison = []
        if sources:
            self.poison = [
                (self.original_base, b"\xd7" * 1024),
                (0x80013C2C if target == "game.exe" else 0x80014000, b"\x59" * 140),
            ]
        self.tag_words = set()
        for name in ENTRIES:
            at = self.redirects.get(symbols[name], symbols[name])
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.enter, name, begin=at, end=at)
        for name in DEVICES.keys() | OBSERVE.keys():
            at = symbols[name]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, name, begin=at, end=at
            )
        for name, extent in (("SetGeomOffset", 24), ("SetFarColor", 32)):
            at = symbols[name]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.matrix_cop2, begin=at, end=at + extent - 4
            )
        at = self.redirects.get(
            symbols["GsResetGraphState"], symbols["GsResetGraphState"]
        )
        end = min(v for v in self.redirects.values() if v > at) if sources else at + 544
        traps = [
            pc
            for pc in range(at, end, 4)
            if get(self, pc, 4) == struct.pack("<I", 0x0007000D)
        ]
        if len(traps) != 1:
            raise ValueError("graph state body does not contain its one divide trap")
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.width_trap, begin=traps[0], end=traps[0]
        )

    def width_trap(self, cpu, address, size, data):
        raise WidthTrap(address)

    def canonical(self, pointer):
        if self.independent and self.state_base <= pointer < self.state_base + 1024:
            return pointer - self.state_base + self.original_base
        return pointer

    def boundary(self, cpu, address, size, name):
        if name in ENTRIES:
            return
        if name not in DEVICES and name not in OBSERVE:
            return super().boundary(cpu, address, size, name)
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i)
            for i in range((DEVICES | OBSERVE)[name])
        )
        if name in ("PutDrawEnv", "PutDispEnv"):
            event = (
                name,
                self.canonical(args[0]),
                get(self, args[0], 92 if name == "PutDrawEnv" else 20),
            )
        elif name == "AddPrim":
            event = (name, tuple(self.canonical(a) for a in args))
            self.tag_words.update(args)
        else:
            event = (name, args)
        self.commands.append(event)
        if self.action:
            self.action(self, name, args)
        if name in OBSERVE:
            return
        if name == "InitGeom":
            # Authored initial control-register values; the CP0/SDK version
            # setup inside InitGeom remains a supplied device boundary.
            for index, value in (
                (29, 0x155),
                (30, 0x100),
                (26, 1000),
                (27, -4194),
                (28, 0x1400000),
                (24, 0),
                (25, 0),
            ):
                self.gte_control[index] = value & 0xFFFFFFFF
        cpu.reg_write(mips.UC_MIPS_REG_V0, args[0] if args else 0)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def reset(self):
        for at, poison in self.poison:
            put(self, at, poison)
        put(self, self.state_base, b"\x69" * 1024)
        put(self, WORK, b"\x59" * 8192)
        put(self, 0x801FE000, b"\x37" * 4096)
        for name, fmt, values in (
            ("PSDIDX", "h", (0,)),
            ("PSDGPU", "h", (4,)),
            ("PSDCNT", "I", (17,)),
            ("HWD0", "i", (320,)),
            ("VWD0", "i", (240,)),
            ("CLIP2", "4h", (3, -7, 320, 240)),
            ("SdkDisplayX", "2h", (-17, 29)),
            ("SdkDisplayY", "2h", (37, 277)),
            ("SdkScreenPosition", "2h", (160, 120)),
        ):
            put(self, self.state[name], struct.pack("<" + fmt, *values))
        for name in ("GsIDMATRIX", "GsIDMATRIX2", "GsWSMATRIX", "GsWSMATRIX_ORG"):
            put(self, self.state[name], models.IDENTITY_MATRIX)
        put(self, self.state["DSTACK"], bytes(128))
        put(self, self.symbols["SDKVideoMode"], bytes(4))
        put(self, OT, struct.pack("<5I", 5, TAGS, 0, 0, TAGS + 28))
        self.gte_control[:] = [0] * 32
        self.gte_data[:] = [0] * 32
        self.commands, self.tag_words = [], set()
        self.fill_tables, self.action, self.elapsed = False, None, 0

    def normalized(self, at, size):
        result = bytearray(get(self, at, size))
        if self.independent:
            if at <= OT + 16 <= at + size - 4:
                offset = OT + 16 - at
                pointer = struct.unpack_from("<I", result, offset)[0]
                struct.pack_into("<I", result, offset, self.canonical(pointer))
            for word in self.tag_words:
                if at <= word <= at + size - 4:
                    value = struct.unpack_from("<I", result, word - at)[0]
                    pointer = (value & 0xFFFFFF) | 0x80000000
                    value = (value & 0xFF000000) | (self.canonical(pointer) & 0xFFFFFF)
                    struct.pack_into("<I", result, word - at, value)
        return bytes(result)

    def snapshot(self):
        for at, poison in self.poison:
            if get(self, at, len(poison)) != poison:
                raise ValueError(
                    "independent display source changed original SDK storage"
                )
        return (
            self.normalized(WORK, 8192),
            self.normalized(self.state_base, 1024),
            self.gte_control[:],
            self.gte_data[:],
            self.commands[:],
        )


def frame_state(machine):
    return (
        graphics.presentation.state(machine),
        tuple(machine.normalized(at, size) for at, size in machine.regions),
        get(machine, machine.symbols["CameraReferenceView"], 32),
        get(machine, machine.symbols["ModelDepthLimit"], 4),
        machine.snapshot(),
    )


def display_cases(machines):
    count = 0
    for entry, page, gpu, values in itertools.product(
        ("GsSetDrawBuffOffset", "GsSetDrawBuffClip", "GsDefDispBuff", "GsSwapDispBuff"),
        (0, 1),
        (0, 4, -1),
        (
            (0, 0, 0, 240),
            (-32768, 32767, -1, 1),
            (0x12348000, 0x80007FFF, 65535, 65536),
        ),
    ):
        traces = []
        for machine in machines:
            machine.reset()
            put(machine, machine.state["PSDIDX"], struct.pack("<h", page))
            put(machine, machine.state["PSDGPU"], struct.pack("<h", gpu))
            put(
                machine,
                machine.state["PSDCNT"],
                struct.pack("<I", (0, 0xFFFFFFFE, 0xFFFFFFFF)[count % 3]),
            )
            put(
                machine,
                machine.state["SdkScreenPosition"],
                struct.pack("<2h", *(short(v) for v in values[:2])),
            )
            machine.call(entry, *(values if entry == "GsDefDispBuff" else ()))
            traces.append(machine.snapshot())
            if entry == "GsSwapDispBuff":
                if get(machine, machine.state["PSDIDX"], 2) != struct.pack(
                    "<h", 1 - page
                ):
                    raise ValueError("display buffer index did not toggle")
                epoch = struct.unpack("<I", get(machine, machine.state["PSDCNT"], 4))[0]
                if epoch != (1, 0xFFFFFFFF, 1)[count % 3]:
                    raise ValueError("display cache epoch wrap differs")
        same(traces, (entry, page, gpu, values))
        count += 1
    return count


def clear_cases(machines):
    count = 0
    for page, width, rgb24, placement in itertools.product(
        (0, 1),
        (-2147483648, -1, 0, 1, 319, 320, 65535, 2147483647),
        (0, 1, 255),
        (None, 0, 4, 12, 16),
    ):
        traces = []
        for machine in machines:
            machine.reset()
            put(machine, machine.state["PSDIDX"], struct.pack("<h", page))
            put(machine, machine.state["HWD0"], struct.pack("<i", width))
            put(machine, machine.state["VWD0"], struct.pack("<i", -32769))
            put(machine, machine.state["GsDISPENV"] + 17, bytes((rgb24,)))
            if placement is not None:
                put(
                    machine,
                    OT + 16,
                    struct.pack(
                        "<I", machine.state["SdkClearTiles"] + page * 16 + placement
                    ),
                )
            machine.call("GsSortClear", 0x12345678, 0xFFFFFFFF, 0x80000000, OT)
            traces.append(machine.snapshot())
            tile = get(machine, machine.state["SdkClearTiles"] + page * 16, 16)
            if placement is None:
                product = signed(width * 3)
                scaled = -((-product) // 2) if product < 0 else product // 2
                expected_width = short(scaled if rgb24 else width)
                if tile[4:7] != bytes((0x78, 0xFF, 0)) or struct.unpack_from(
                    "<2h", tile, 12
                ) != (expected_width, 32767):
                    raise ValueError("clear primitive color/width arithmetic differs")
        same(traces, ("clear", page, width, rgb24, placement))
        count += 1
    return count


def clear_alias_cases(machines):
    count = 0
    # The original does not validate the signed buffer index. These bounded
    # indices reach neighboring SDK fields, including PSDIDX at page eleven.
    # Widths zero/one keep the resulting late AddPrim pointer in owned storage.
    for page, width, rgb24, overlap in itertools.product(
        (-1, 2, 3, 4, 5, 8, 9, 10, 11, 12), (0, 1), (0, 1), (False, True)
    ):
        traces = []
        for machine in machines:
            machine.reset()
            put(machine, machine.state["PSDIDX"], struct.pack("<h", page))
            put(machine, machine.state["HWD0"], struct.pack("<i", width))
            put(machine, machine.state["GsDISPENV"] + 17, bytes((rgb24,)))
            if overlap:
                put(
                    machine,
                    OT + 16,
                    struct.pack("<I", machine.state["SdkClearTiles"] + page * 16),
                )
            machine.call("GsSortClear", 19, 37, 53, OT)
            traces.append(machine.snapshot())
        same(traces, ("clear neighbor alias", page, width, rgb24, overlap))
        count += 1
    return count


def initialize_cases(machines):
    count = 0
    for entry, dimensions, mode, video in itertools.product(
        ("GsInitGraph", "GsInitGraph2", "GsResetGraphState"),
        ((320, 240), (1, 65535), (65535, 1), (0x12340040, 0xFFFF0010), (0, 240)),
        (0, 1, 4, 0x34),
        (0, 1, -1),
    ):
        traces = []
        for machine in machines:
            machine.reset()
            put(machine, machine.symbols["SDKVideoMode"], struct.pack("<i", video))
            trapped = False
            try:
                machine.call(entry, *dimensions, mode, 0x12345678, 0xFFFF00FF)
            except WidthTrap:
                trapped = True
            if trapped != (dimensions[0] == 0):
                raise ValueError("zero-width graph initialization trap differs")
            if get(machine, machine.state["HWD0"], 8) != struct.pack(
                "<2I", *(v & 65535 for v in dimensions)
            ):
                raise ValueError(
                    f"graph dimensions differ: {entry, dimensions, mode, video, machine.independent}; {get(machine, machine.state['HWD0'], 8).hex()}"
                )
            traces.append(machine.snapshot())
        same(traces, (entry, dimensions, mode, video))
        count += 1
    return count


def live_cases(machines):
    count = 0
    for entry, event in (
        ("GsInitGraph", "ResetGraph"),
        ("GsInitGraph", "GetVideoMode"),
        ("GsInitGraph", "InitGeom"),
        ("GsDefDispBuff", "PutDrawEnv"),
        ("GsSwapDispBuff", "PutDispEnv"),
        ("GsSwapDispBuff", "SetDispMask"),
        ("GsSetDrawBuffOffset", "SetGeomOffset"),
    ):
        for change in ("origins", "page", "mode", "epoch", "clip", "screen"):
            traces = []
            for machine in machines:
                machine.reset()
                if event == "SetGeomOffset":
                    put(machine, machine.state["PSDGPU"], bytes(2))

                def mutate(current, name, args):
                    if name != event:
                        return
                    field, payload = {
                        "origins": (
                            "SdkDisplayX",
                            struct.pack("<4h", 32767, -32768, -1, 1),
                        ),
                        "page": ("PSDIDX", struct.pack("<h", 1)),
                        "mode": ("PSDGPU", struct.pack("<h", 0)),
                        "epoch": ("PSDCNT", struct.pack("<I", 0xFFFFFFFF)),
                        "clip": ("CLIP2", struct.pack("<4h", 17, -31, 99, -111)),
                        "screen": (
                            "SdkScreenPosition",
                            struct.pack("<2h", -32768, 32767),
                        ),
                    }[change]
                    put(current, current.state[field], payload)
                    current.action = None

                machine.action = mutate
                args = (
                    (320, 240, 0x34, 1, 0)
                    if entry == "GsInitGraph"
                    else (0, 0, 0, 240)
                    if entry == "GsDefDispBuff"
                    else ()
                )
                machine.call(entry, *args)
                if machine.action:
                    raise ValueError("live display callback was not reached")
                traces.append(machine.snapshot())
            same(traces, ("live", entry, event, change))
            count += 1
    return count


def lifetimes(machines):
    count = 0
    for entry in ("PresentFrame", "SwitchDrawingBuffer"):
        for machine in machines:
            machine.reset()
            initialization.setup([machine])
            machine.fill_tables = True
            machine.call("InitGraphicsSystem")
        same([frame_state(m) for m in machines], (entry, "initialize"))
        for frame in range(96):
            traces = []
            for machine in machines:
                s = machine.symbols
                page = struct.unpack("<h", get(machine, s["DrawingPage"], 2))[0]
                packet = struct.unpack("<I", get(machine, s["CurrentDrawPackets"], 4))[
                    0
                ]
                used, machine.elapsed, interval = (
                    (64, 0, 2),
                    (0x14000, 480, 2),
                    (64, 480, -1),
                    (64, 480, 2),
                    (0, 240, 0),
                    (0x13FFC, 239, 1),
                )[frame % 6]
                put(
                    machine,
                    machine.state["SdkWorkBase"],
                    struct.pack("<I", packet + used),
                )
                if frame == 48:
                    put(machine, machine.state["PSDGPU"], bytes(2))
                result = machine.call(entry, interval)
                if result != 1 - page:
                    raise ValueError("carried game page transition differs")
                traces.append(frame_state(machine))
            same(traces, (entry, frame))
            count += 1
        for machine in machines:
            machine.call("InitGraphicsSystem")
        same([frame_state(m) for m in machines], (entry, "reinitialize"))
    return count


def main():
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
        extras = [
            {"source": f"nonmatching/sdk/{file}.c", "functions": list(names)}
            for file, names in NEW.items()
        ]
        extras += [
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
        ]
        sources = euler.source_pack(
            target,
            original[offset : offset + euler.TABLE_BYTES],
            False,
            extra_entries=(*view.ENTRIES, *graphics.SDK, *graphics.ENGINE, *ENTRIES),
            extra_units=extras,
            extra_symbols=STATE,
            rodata_bytes=140,
        )
        machines = [
            DisplayMachine(image, symbols, int(spec["gp"], 0), target, source)
            for image, source in ((original, ()), (rebuilt, ()), (original, sources))
        ]
        for label, check in (
            ("controls", display_cases),
            ("clear packets", clear_cases),
            ("clear neighboring aliases", clear_alias_cases),
            ("initialization", initialize_cases),
            ("live changes", live_cases),
            ("carried game frames", lifetimes),
        ):
            print(
                f"{target}: {check(machines)} complete display {label} pass", flush=True
            )
        required = (*ENTRIES, *graphics.SDK, *graphics.ENGINE)
        if not all(machines[2].visits[n] for n in required) or any(
            m.visits != machines[0].visits for m in machines[1:]
        ):
            raise ValueError(
                "display source and game callers were not exercised equally"
            )


if __name__ == "__main__":
    main()
