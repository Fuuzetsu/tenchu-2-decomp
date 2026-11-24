#!/usr/bin/env python3
"""Check recovered Hermite coefficients with actual motion code and pose records.

The original table is poisoned for independently linked C consumers. The shared
bounded COP2/MAC hook and model-publication boundary remain supplied; this is
CPU/source-data evidence, not rendered animation or ordinary play.
"""

import argparse
import json
from pathlib import Path
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import SAVED
from check_geometry import ROOT
from check_motion import (
    BASIS,
    CLIP,
    CONTROLS,
    OUTPUT,
    OVERLAY,
    PLAY,
    SELECT,
    SPLINE,
    TANGENTS,
    MotionMachine,
    check_evaluator,
    check_poses,
    check_splines,
    divide,
    get,
    pack_control,
    put,
    replay_private,
    sample,
)
from check_trial_camera import verified_images

CODE, DATA = 0x801B0000, 0x801B8000
TABLE_BYTES = 33 * 8
ENTRIES = (PLAY, TANGENTS, SPLINE, SELECT, OVERLAY)


def mathematical_rows():
    # With t = n/32, scaling each cubic by 4096 leaves a denominator of 8.
    # Truncation is per coefficient, including negative h11, never normalization.
    return [
        tuple(
            divide(numerator, 8)
            for numerator in (
                2 * n**3 - 96 * n**2 + 32768,
                -2 * n**3 + 96 * n**2,
                n**3 - 64 * n**2 + 1024 * n,
                n**3 - 32 * n**2,
            )
        )
        for n in range(33)
    ]


def source_image(payload):
    wrapper = ROOT / ".build/fixtures/spline_table_source.c"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '#include "motion.h"\n'
        "int SourceMotionCall(int op, void *first, unsigned int second, int third) {\n"
        "    switch (op) {\n"
        "    case 0: return PlayMotion(first, second);\n"
        "    case 1: UpdateSplineControl(first); return 0;\n"
        "    case 2: GetSpline(first, (SplineControl *)second, third); return 0;\n"
        "    case 3: return UpdateMotion(first, second);\n"
        "    default: return OverlayMotion(first, second, third);\n"
        "    }\n}\n"
        '#include "../../src/game.exe/spline_basis.c"\n'
        '#include "../../src/game.exe/motion.c"\n'
        '#include "../../src/game.exe/motion_setup.c"\n'
    )
    code = compile_fixture(
        wrapper,
        CODE,
        ("MotionLibrary", "CommonMotionRegistry"),
        rodata_address=CODE + 0x7000,
        data_address=DATA,
    )
    if code[DATA - CODE :] != payload:
        raise ValueError("independently linked spline coefficients differ")
    return code


class SplineMachine(MotionMachine):
    def __init__(self, image, payload, code=None):
        super().__init__(image)
        self.source = code is not None
        if code is not None:
            put(self, CODE, code)
        self.tables = {
            BASIS - 8: b"\x69" * 8
            + (b"\x55" * TABLE_BYTES if self.source else payload)
            + b"\x96" * 8,
            DATA - 8: b"\x96" * 8
            + (payload if self.source else b"\x55" * TABLE_BYTES)
            + b"\x69" * 8,
        }
        for address, contents in self.tables.items():
            put(self, address, contents)
        if self.basis != mathematical_rows():
            raise ValueError(
                "retail spline coefficients do not match the stated cubics"
            )

    def call(self, address, *args, instruction_limit=100000):
        saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
        for register, value in zip(SAVED, saved, strict=True):
            self.cpu.reg_write(register, value)
        if self.source and address in ENTRIES:
            args = (ENTRIES.index(address), *args)
            address = CODE
        result = super().call(address, *args, instruction_limit=instruction_limit)
        if (
            self.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
            or self.cpu.reg_read(mips.UC_MIPS_REG_GP) != self.gp
            or [self.cpu.reg_read(register) for register in SAVED] != saved
        ):
            raise ValueError(f"motion returning ABI differs at {address:#x}")
        for table, contents in self.tables.items():
            if get(self, table, len(contents)) != contents:
                raise ValueError(f"spline table or guard changed at {table:#x}")
        return result


def all_fractions(machines):
    cases = 0
    for interval in (32, 64, 128, 256):
        duration = interval * 3
        track = [
            (32767, -32768, 1, 0),
            (-32768, 32767, -16385, interval),
            (17001, -7003, 12345, interval * 2),
            (-4000, 14009, -8192, duration),
        ]
        keys = b"".join(struct.pack("<4h", *key) for key in track)
        counts = [
            segment * interval + fraction * interval // 32
            for segment in range(3)
            for fraction in range(33)
        ]
        counts += list(reversed(counts)) + [duration + 1]
        for machine in machines:
            put(machine, CLIP - 8, b"\x69" * 8 + keys + b"\x96" * 8)
            put(
                machine,
                CONTROLS - 8,
                b"\x69" * 8 + pack_control(CLIP, track, 0, duration) + b"\x96" * 8,
            )
            index = 0
            for count in counts:
                initial = struct.pack("<4h", 123, -456, 789, 0x4321)
                put(machine, OUTPUT - 8, b"\x69" * 8 + initial + b"\x96" * 8)
                expected = initial
                if count <= duration:
                    vector, index = sample(
                        track, index, count, duration, mathematical_rows()
                    )
                    expected = struct.pack("<4h", *vector, 0x4321)
                machine.call(SPLINE, OUTPUT, CONTROLS, count)
                if (
                    get(machine, OUTPUT - 8, 24) != b"\x69" * 8 + expected + b"\x96" * 8
                    or get(machine, CONTROLS - 8, 36)
                    != b"\x69" * 8
                    + pack_control(CLIP, track, index, duration)
                    + b"\x96" * 8
                    or get(machine, CLIP - 8, len(keys) + 16)
                    != b"\x69" * 8 + keys + b"\x96" * 8
                ):
                    raise ValueError(
                        f"carried spline seek differs: interval={interval}, count={count}"
                    )
        cases += len(counts)
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--private", type=Path, help="existing PC JP motion/pose evidence directory"
    )
    args = parser.parse_args()
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("game.exe", specs)
    base = int(specs["game.exe"]["load"], 0) - specs["game.exe"]["header_size"]
    payload = original[BASIS - base : BASIS - base + TABLE_BYTES]
    expected = b"".join(struct.pack("<4h", *row) for row in mathematical_rows())
    if payload != expected:
        raise ValueError(
            "retail spline payload differs from independent cubic coefficients"
        )
    code = source_image(payload)
    machines = [
        SplineMachine(original, payload),
        SplineMachine(rebuilt, payload),
        SplineMachine(original, payload, code),
    ]
    evaluations = check_evaluator(machines)
    splines = check_splines(machines)
    poses = check_poses(machines)
    print(
        "Spline data: all 33 rows / 132 signed coefficients match independent cubics",
        flush=True,
    )
    print(
        f"Spline data: {evaluations} evaluator, {splines} tangent/seek, {poses} playback cases pass retail/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Spline data: {all_fractions(machines)} carried all-fraction seeks pass",
        flush=True,
    )
    if args.private:
        replay_private(machines, args.private)
        print(
            "Saved JP pose records also pass independently linked C with poisoned original coefficients",
            flush=True,
        )


if __name__ == "__main__":
    main()
