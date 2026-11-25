#!/usr/bin/env python3
"""Execute trial pause pixels and their complete mission-loop callers.

Independently linked TIM parser and game C execute. GPU upload/sync,
file acquisition and the mission fixture's other boundaries remain supplied;
these checks do not establish rendered output or ordinary play.
"""

import itertools
import json
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_geometry import ROOT, SOURCE_ARENA, short
from check_graphics import get, put
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings
import check_trial_mission as mission

CODE = SOURCE_ARENA + 0x20000
PAUSE, QUIT = 0x80160010, 0x80161010


class PauseMachine(mission.MissionMachine):
    calls = {
        **mission.CALLS,
        "GsGetTimInfo": 1,
        "LoadImage": 0,
        "DrawSync": 1,
    }
    execute = mission.EXECUTE | {"DrawTrialPauseImage", "GsGetTimInfo"}

    def configure(self, *args, **kwargs):
        self.uploads, self.draws, self.descriptor = [], [], None
        super().configure(*args, **kwargs)

    def observe(self, cpu, address, size, data):
        name = self.names[address]
        a0, a1 = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        if name == "GsGetTimInfo":
            self.descriptor = a1
        elif name == "LoadImage":
            rect = struct.unpack("<4h", get(self, a0, 8))
            if rect[2:] != (1, 1):
                raise ValueError("pause renderer stopped uploading single pixels")
            self.uploads.append((rect, get(self, a1, 2)))
        elif name == "DrawSync":
            self.uploads.append(("sync", a0))
        elif name == "DrawTrialPauseImage":
            self.draws.append((a0, a1, cpu.reg_read(mips.UC_MIPS_REG_A2)))
        super().observe(cpu, address, size, data)
        if name == "LoadFile":
            paths = {
                self.symbols["TrialPauseImagePath"]: PAUSE,
                self.symbols["TrialQuitImagePath"]: QUIT,
            }
            if a0 in paths:
                cpu.reg_write(mips.UC_MIPS_REG_V0, paths[a0])


def make_image(width, height, style=0, mode=0):
    colors = (
        [0] * 16
        if style == 0
        else [0x8000, 0, 0x7FFF, 0xFFFF] * 4
        if style == 1
        else [0x8000 + i * 31 for i in range(16)]
    )
    # Keep following storage explicit even for zero-width/height metadata.
    pixels = [0x3210, 0x7654, 0xBA98, 0xFEDC] * max(4, (width * height + 3) // 4)
    result = struct.pack("<II", 16, mode | 8)
    result += struct.pack("<I4H", 44, 640, 480, 16, 1)
    result += struct.pack("<16H", *colors)
    result += struct.pack("<I4H", 12 + width * height * 2, 700, 30, width, height)
    result += struct.pack("<" + "H" * len(pixels), *pixels)
    return result


def add_image(state, address, image):
    state[address - 8] = bytearray(b"\x69" * 8 + image + b"\x96" * 8)


def expected_pixels(image, x_center, y_center, page, change=None):
    colors = list(struct.unpack_from("<16H", image, 20))
    width, height = struct.unpack_from("<2H", image, 60)
    pixels = list(struct.unpack_from("<" + "H" * ((len(image) - 64) // 2), image, 64))
    x, y, result = 0, 0, []
    while y < height:
        color = colors[(pixels[y * width + x // 4] >> (x % 4 * 4)) & 15]
        if color:
            result.append(
                (
                    (
                        short(x_center - width * 2 + x),
                        short(y_center - height // 2 + y + (1 - short(page)) * 240),
                        1,
                        1,
                    ),
                    struct.pack("<H", color),
                )
            )
            if len(result) == 1 and change:
                # The parser's two pointers have already been cached. Mutating
                # those descriptor fields cannot redirect subsequent reads.
                page = change["page"]
                if change["resize"]:
                    width, height = 2, 2
                pixels[1] = 0xFEDC
                colors[14] = 0x8432
        x += 1
        if x >= width * 4:
            x = 0
            y += 1
        if len(result) > 1000:
            raise ValueError("unbounded authored pause fixture")
    return [*result, ("sync", 0)]


def compare_uploads(machines, expected):
    for machine in machines:
        if machine.uploads != expected:
            raise ValueError(f"pause uploads differ: {machine.uploads} != {expected}")


def scalar_cases(machines):
    s, cases = machines[0].symbols, 0
    layouts = ((0, 0), (0, 1), (1, 0), (1, 1), (2, 3), (5, 2))
    rows = [
        (width, height, style, mode, page, 160, 102)
        for (width, height), style, mode, page in itertools.product(
            layouts, range(3), range(4), (0, 1, -1)
        )
    ]
    rows.extend(
        (3, 2, 1, 0, page, x, y)
        for page, (x, y) in itertools.product(
            (-32768, -1, 0, 1, 2, 32767),
            (
                (-2147483648, 2147483647),
                (2147483647, -2147483648),
                (-65537, 65536),
                (65536, -65537),
                (-32769, 32768),
                (32768, -32769),
                (-1, 0),
                (0, -1),
            ),
        )
    )
    rows.extend((width, 0, 2, 0, 0, 0, 0) for width in (32767, 32768, 65535))
    for width, height, style, mode, page, x, y in rows:
        image = make_image(width, height, style, mode)
        state = mission.initial(machines[0])
        half(state, s["DrawingPage"], page)
        add_image(state, PAUSE, image)
        before = bytes(state[PAUSE - 8])
        record = mission.run_case(
            machines,
            state,
            entry="DrawTrialPauseImage",
            args=(PAUSE, x, y),
            label=f"pause {width, height, style, mode, page, x, y}",
        )
        compare_uploads(machines, expected_pixels(image, x, y, page))
        if record[2][PAUSE - 8] != before:
            raise ValueError("pause drawing changed the input image or its guards")
        if mission.events(record, "GsGetTimInfo") != [(PAUSE + 4,)]:
            raise ValueError("pause drawing lost the TIM magic-word skip")
        cases += 1
    return cases


def live_cases(machines):
    s, cases = machines[0].symbols, 0
    for resize, page in itertools.product((False, True), (-32768, 0, 1, 32767)):
        change = {"resize": resize, "page": page}
        image = make_image(1, 1, 2)
        state = mission.initial(machines[0])
        half(state, s["DrawingPage"], 0)
        add_image(state, PAUSE, image)

        def mutate(machine, name, index):
            if name != "LoadImage" or index:
                return
            mission.store(machine, s["DrawingPage"], page, "<H")
            if resize:
                put(machine, machine.descriptor + 8, struct.pack("<2H", 2, 2))
            mission.store(machine, machine.descriptor + 12, 0xDEAD0000)
            mission.store(machine, machine.descriptor + 24, 0xDEAD1000)
            mission.store(machine, PAUSE + 66, 0xFEDC, "<H")
            mission.store(machine, PAUSE + 48, 0x8432, "<H")

        record = mission.run_case(
            machines,
            state,
            entry="DrawTrialPauseImage",
            args=(PAUSE, 32768, -32769),
            callback=mutate,
        )
        compare_uploads(machines, expected_pixels(image, 32768, -32769, 0, change))
        expected = bytearray(image)
        struct.pack_into("<H", expected, 66, 0xFEDC)
        struct.pack_into("<H", expected, 48, 0x8432)
        if record[2][PAUSE - 8] != b"\x69" * 8 + expected + b"\x96" * 8:
            raise ValueError("live image mutations changed unrelated bytes")
        cases += 1
    return cases


def mission_cases(machines):
    s, cases, frames = machines[0].symbols, 0, 0
    for page, action in itertools.product((0, 1), ("resume", "quit", "reset")):
        state = mission.initial(machines[0], objective=1, controls=1)
        half(state, mission.ACTOR + mission.STRIDE + 8, 0)
        half(state, s["DrawingPage"], page)
        images = (make_image(2, 3, 1), make_image(1, 2, 2))
        for at, image in zip((PAUSE, QUIT), images):
            add_image(state, at, image)
        pads = (0x10008, 0, 8 if action == "resume" else 0x4000)
        if action == "reset":
            pads = (8, *([9] * 60))
        record = mission.run_case(machines, state, pads=pads, label=action)
        expected = expected_pixels(images[0], 160, 102, page)
        expected += expected_pixels(images[1], 158, 156, page)
        compare_uploads(machines, expected)
        for machine in machines:
            if machine.draws != [(PAUSE, 160, 102), (QUIT, 158, 156)]:
                raise ValueError("mission pause image order/centers changed")
        if action == "reset":
            if record[0] != "LaunchExecutable":
                raise ValueError("paused held-reset did not launch the menu")
        else:
            if record[0] != (0 if action == "resume" else 1):
                raise ValueError("pause resume/quit mission result changed")
            mission.check_cleanup(record, s, record[0], 0)
        for at in (PAUSE, QUIT):
            if record[2][at - 8] != state[at - 8]:
                raise ValueError("mission pause changed an image or guard")
        frames += len(mission.events(record, "PresentFrame"))
        cases += 1
    return cases, frames


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    symbols = bindings()
    pause = compile_fixture(
        ROOT / "src/trial.exe/pause_image.c", CODE, target="trial.exe"
    )
    if len(pause) != 348:
        raise ValueError("complete pause source extent changed")
    tim = compile_fixture(ROOT / "src/sdk/gs_tim.c", CODE + 0x10000, target="trial.exe")
    if len(tim) != 228:
        raise ValueError("complete TIM parser source extent changed")
    sources = (
        *mission.independent_sources(),
        (CODE, pause, (("DrawTrialPauseImage", 0),)),
        (CODE + 0x10000, tim, (("GsGetTimInfo", 0),)),
    )
    machines = [PauseMachine(image, symbols) for image in (original, rebuilt)]
    machines.append(PauseMachine(rebuilt, symbols, sources))
    print(f"Trial pause image: {scalar_cases(machines)} scalar cases pass", flush=True)
    print(f"Trial pause image: {live_cases(machines)} live cases pass", flush=True)
    cases, frames = mission_cases(machines)
    print(
        f"Trial pause/mission: {cases} complete cases / {frames} frames pass",
        flush=True,
    )


if __name__ == "__main__":
    main()
