#!/usr/bin/env python3
"""Check SDK view scaling, twist, axis matrices and full camera publication.

Actual trig, square-root and matrix instructions execute. The existing bounded
matrix COP2 model and leading-zero transfers do not establish GTE flags, hardware
timing, projection, rendered pixels or ordinary play.
"""

import argparse
import itertools
import json
import random
import struct

from check_geometry import ROOT, signed
from check_graphics import get, put
import check_models as models
import check_sdk_coordinates as coordinates
import check_sdk_euler as euler
import check_sdk_hierarchy as hierarchy
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import same

WORK, INPUT, OUTPUT = 0x80180000, 0x80180100, 0x80180200
STATE = {
    "GsWSMATRIX_ORG": coordinates.IDENTITY - 64,
    "GsWSMATRIX": coordinates.IDENTITY - 32,
    "GsIDMATRIX": coordinates.IDENTITY,
    "GsIDMATRIX2": coordinates.IDENTITY + 32,
    "DSTACK": coordinates.IDENTITY + 64,
    "PSDCNT": coordinates.IDENTITY - 176,
}
NEW_ENTRIES = (
    "GsSetRefView2",
    "GsScaleReferenceView",
    "GsMaxViewCoordinate",
    "GsViewCoordinateBits",
    "Gssub_make_matrix",
    "gte_rotate_z_matrix",
)
ENTRIES = (*hierarchy.ENTRIES, *NEW_ENTRIES)
EDGE = (
    -2147483648,
    -2147483647,
    -65536,
    -32769,
    -32768,
    -32767,
    -1,
    0,
    1,
    32767,
    32768,
    32769,
    65535,
    65536,
    2147483646,
    2147483647,
)


class ViewMachine(hierarchy.HierarchyMachine):
    def __init__(self, image, symbols, gp, target, sources=()):
        super().__init__(image, symbols, gp, sources)
        self.state = {
            name: address if sources else symbols[name]
            for name, address in STATE.items()
        }
        self.state_base = self.state["GsWSMATRIX_ORG"] - 128
        # SquareRoot0's inherited leading-zero hook shares the matrix data bank.
        self.gte = self.gte_data
        if sources:
            for name in ("GsWSMATRIX_ORG", "GsIDMATRIX", "GsIDMATRIX2"):
                at = symbols[name]
                data = bytes((index * 23 + 0x69) & 255 for index in range(32))
                put(self, at, data)
                self.poison.append((at, data))
            at = 0x80013C2C if target == "game.exe" else 0x80014000
            data = b"\x59" * 140
            put(self, at, data)
            self.poison.append((at, data))

    def reset(self, identity=None, base=None):
        put(self, WORK, b"\x59" * 1024)
        put(self, self.state_base, b"\x69" * 512)
        put(self, self.state["PSDCNT"], struct.pack("<I", 17))
        put(self, self.state["DSTACK"], bytes(128))
        put(self, self.identity, identity or models.IDENTITY_MATRIX)
        put(self, self.state["GsIDMATRIX2"], base or models.IDENTITY_MATRIX)
        put(self, self.state["GsWSMATRIX"], coordinates.matrix(4))
        put(self, self.state["GsWSMATRIX_ORG"], coordinates.matrix(3))
        put(self, 0x801FE000, b"\x37" * 4096)
        self.gte_control[:] = [0] * 32
        self.gte_data[:] = [0] * 32

    def snapshot(self):
        for at, poison in self.poison:
            if get(self, at, len(poison)) != poison:
                raise ValueError("independent view source changed old SDK state/table")
        return (
            get(self, WORK, 1024),
            get(self, self.state_base, 512),
            self.gte_control[:],
            self.gte_data[:],
        )


def views():
    patterns = [(0,) * 6, (-2147483648,) * 6]
    for index, value in itertools.product(range(6), EDGE):
        row = [3, -7, 11, -13, 17, -19]
        row[index] = value
        patterns.append(tuple(row))
    rng = random.Random(0x131)
    patterns.extend(
        tuple(signed(rng.getrandbits(32)) for _ in range(6)) for _ in range(128)
    )
    return patterns


def scale_cases(machines):
    count = 0
    numbers = set(EDGE)
    for power, delta, sign in itertools.product(range(31), (-1, 0, 1), (-1, 1)):
        numbers.add(signed(sign * ((1 << power) + delta)))
    for value in sorted(numbers):
        for machine in machines:
            result = machine.call("GsViewCoordinateBits", value)
            if result != (value.bit_length() if value > 0 else 0):
                raise ValueError("view positive bit count differs")
        count += 1
    for values, delta in itertools.product(
        views(), (None, -28, -16, -4, 0, 4, 16, 28, 32)
    ):
        states = []
        maximum = max(signed(abs(value)) for value in values)
        shift = max(0, maximum.bit_length() - 15) if maximum > 0 else 0
        for machine in machines:
            machine.reset()
            put(machine, INPUT, struct.pack("<6i2I", *values, 0xA55AA55A, 0x12345678))
            output = OUTPUT if delta is None else INPUT + delta
            initial = get(machine, WORK, 1024)
            if machine.call("GsMaxViewCoordinate", INPUT) != maximum:
                raise ValueError("signed maximum/INT_MIN wrap differs")
            if get(machine, WORK, 1024) != initial:
                raise ValueError("view maximum changed its input")
            expected = bytearray(initial)
            for index in range(6):
                value = struct.unpack_from("<i", expected, INPUT - WORK + index * 4)[0]
                struct.pack_into(
                    "<i", expected, output - WORK + index * 4, value >> shift
                )
            machine.call("GsScaleReferenceView", INPUT, output)
            if get(machine, WORK, 1024) != expected:
                raise ValueError(
                    "ordered XYZ scaling/overlap or retained fields differ"
                )
            states.append(machine.snapshot())
        same(states, (values, delta, "view scale"))
        count += 1
    return count


def axis_cases(machines):
    count = 0
    pairs = (
        (0, 4096),
        (4096, 0),
        (-4096, 0),
        (32767, -32768),
        (-32768, 32767),
        (-1, 1),
    )
    cases = [
        (axis, pairs[axis % len(pairs)], axis % 3, None) for axis in range(-128, 128)
    ]
    cases.extend(
        itertools.product(
            (0, 88, 89, 90, 120, 121, 122, 344, -134),
            pairs,
            range(3),
            (None, -32, -16, -4, 0, 4, 16, 28, 32),
        )
    )
    for axis, (sine, cosine), pattern, delta in cases:
        states = []
        for machine in machines:
            machine.reset(identity=coordinates.matrix(pattern))
            identity = machine.identity
            output = OUTPUT if delta is None else identity + delta
            regions = {
                WORK: bytearray(get(machine, WORK, 1024)),
                machine.state_base: bytearray(get(machine, machine.state_base, 512)),
            }

            def region(at):
                return next(
                    (data, at - base)
                    for base, data in regions.items()
                    if base <= at < base + len(data)
                )

            source, start = region(identity)
            destination, first = region(output)
            for offset, size in ((0, 12), (12, 12), (24, 8)):
                sample = bytes(source[start + offset : start + offset + size])
                destination[first + offset : first + offset + size] = sample
            writes = {
                88: ((8, cosine), (16, cosine), (10, -sine), (14, sine)),
                89: ((0, cosine), (16, cosine), (4, sine), (12, -sine)),
                90: ((0, cosine), (8, cosine), (2, -sine), (6, sine)),
            }.get((axis & 255) & ~32, ())
            for offset, value in writes:
                struct.pack_into("<H", destination, first + offset, value & 65535)
            machine.call("Gssub_make_matrix", output, sine, cosine, axis)
            if any(get(machine, at, len(data)) != data for at, data in regions.items()):
                raise ValueError(
                    "axis matrix copy/store order or retained bytes differ"
                )
            states.append(machine.snapshot())
        same(states, (axis, sine, cosine, pattern, delta, "axis matrix"))
        count += 1
    return count


def twist_cases(machines):
    rng = random.Random(0x119)
    angles = set(EDGE)
    angles.update(signed(rng.getrandbits(32)) for _ in range(128))
    angles.update(
        phase * 360 + offset
        for phase, offset in itertools.product(
            (-4097, -4096, -1024, -1, 0, 1, 1024, 4095, 4096), (-359, -1, 0, 1, 359)
        )
    )
    count = 0
    for angle, pattern in itertools.product(sorted(angles), range(5)):
        states = []
        for machine in machines:
            machine.reset()
            put(machine, INPUT, coordinates.matrix(pattern))
            before = get(machine, WORK, 1024)
            machine.call("gte_rotate_z_matrix", INPUT, angle)
            after = get(machine, WORK, 1024)
            if after[:256] != before[:256] or after[276:] != before[276:]:
                raise ValueError("twist changed translation or matrix guards")
            if angle == 0 and after != before:
                raise ValueError("zero twist changed its matrix")
            states.append(machine.snapshot())
        same(states, (angle, pattern, "view twist"))
        count += 1
    return count


def reference_cases(machines):
    count = 0
    directions = (
        (0, 0, 0),
        (0, 1, 0),
        (0, -1, 0),
        (1, 0, 0),
        (-1, 0, 0),
        (0, 0, 1),
        (0, 0, -1),
        (379, -733, 1009),
        (32768, -32768, 65536),
    )
    origins = ((0, 0, 0), (32767, -65536, 17), (2147483647, -2147483648, -1))
    for origin, direction, twist, parent in itertools.product(
        origins, directions, (0, 359, -360, 1024 * 360), (False, True)
    ):
        values = origin + tuple(signed(a + b) for a, b in zip(origin, direction))
        states = []
        for machine in machines:
            machine.reset()
            parent_at = WORK + 0x300 if parent else 0
            if parent:
                put(
                    machine,
                    parent_at,
                    struct.pack("<I", 0)
                    + coordinates.matrix(1)
                    + coordinates.matrix(4)
                    + bytes(12),
                )
            put(
                machine,
                INPUT,
                struct.pack("<6i2I", *values, twist & 0xFFFFFFFF, parent_at),
            )
            result = machine.call("GsSetRefView2", INPUT)
            if result not in (0, 1):
                raise ValueError("unexpected reference-view status")
            if result == 1 and get(
                machine, machine.state["GsWSMATRIX_ORG"], 32
            ) != coordinates.matrix(3):
                raise ValueError("zero-distance view changed its saved matrix")
            states.append((result, machine.snapshot()))
        same(states, (values, twist, parent, "reference view"))
        count += 1
    # These placements keep the parent word outside the live view matrix while
    # allowing orientation/publication to overwrite input XYZ fields.
    for offset, twist, parent in itertools.product(
        (None, -28, -24, -16, -8, 0, 4, 8, 16, 32, 48),
        (-360, 1024 * 360),
        (False, True),
    ):
        states = []
        for machine in machines:
            machine.reset()
            parent_at = WORK + 0x300 if parent else 0
            if parent:
                put(
                    machine,
                    parent_at,
                    struct.pack("<I", 0)
                    + coordinates.matrix(1)
                    + coordinates.matrix(4)
                    + bytes(12),
                )
            view = (
                machine.state["GsWSMATRIX_ORG"]
                if offset is None
                else machine.identity + offset
            )
            put(
                machine,
                view,
                struct.pack(
                    "<6i2I",
                    193,
                    -721,
                    1309,
                    811,
                    337,
                    -541,
                    twist & 0xFFFFFFFF,
                    parent_at,
                ),
            )
            result = machine.call("GsSetRefView2", view)
            states.append((result, machine.snapshot()))
        same(states, (offset, twist, parent, "reference-view state alias"))
        count += 1
    return count


def model_frame(machines, model, cycle, frame):
    states = []
    for machine in machines:
        put(
            machine,
            machine.state["PSDCNT"],
            struct.pack("<I", (0xFFFFFFF0 + cycle * 64 + frame) & 0xFFFFFFFF),
        )
        parent = model + 4 + 88 * (frame % 4)
        put(
            machine,
            INPUT,
            struct.pack(
                "<7iI",
                frame * 71 - 2500,
                -1700,
                frame * -131 + 3000,
                17,
                -37,
                53,
                (frame * 257 - cycle * 1024) * 360,
                parent,
            ),
        )
        result = machine.call("GsSetRefView2", INPUT)
        machine.call("GsGetLs", model + 4 + 88 * 3, OUTPUT)
        machine.call("GsSetLsMatrix", OUTPUT)
        states.append((result, get(machine, model, 356), machine.snapshot()))
    same(states, (cycle, frame, "carried reference view"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--part",
        choices=("all", "scale", "axis", "twist", "view", "lifetime"),
        default="all",
    )
    args = parser.parse_args()
    specs = json.loads((ROOT / "config/images.json").read_text())
    dependencies = (*hierarchy.MATRIX_ENTRIES, "TransposeMatrix")
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols = dict(models.MAIN_SYMBOLS) | bindings(target)
        if target == "trial.exe":
            symbols.update(MemoryBase=0x800DB000, MemoryCapacity=0x483FE)
        spec = specs[target]
        offset = symbols["SdkRotationTrig"] - int(spec["load"], 0) + spec["header_size"]
        sources = euler.source_pack(
            target,
            original[offset : offset + euler.TABLE_BYTES],
            False,
            extra_entries=(*ENTRIES, *dependencies),
            extra_units=tuple(
                {"source": f"nonmatching/sdk/{file}.c", "functions": [name]}
                for file, name in (
                    ("gs_coordinate", "GsInitCoordinate2"),
                    ("gs_get_lw", "GsGetLw"),
                    ("gs_get_ls", "GsGetLs"),
                    ("gs_view_scale", "GsScaleReferenceView"),
                    ("gs_reference_view", "GsSetRefView2"),
                    ("gte_transpose", "TransposeMatrix"),
                )
            ),
            extra_symbols=STATE,
            rodata_bytes=140,
        )
        machines = [
            ViewMachine(image, symbols, int(spec["gp"], 0), target, source)
            for image, source in ((original, ()), (rebuilt, ()), (original, sources))
        ]
        for part, check in (
            ("scale", scale_cases),
            ("axis", axis_cases),
            ("twist", twist_cases),
            ("view", reference_cases),
        ):
            if args.part in ("all", part):
                count = check(machines)
                print(
                    f"{target}: {count} SDK {part} cases pass original, rebuilt and independent source",
                    flush=True,
                )
        if args.part in ("all", "lifetime"):
            for machine in machines:
                machine.reset()
            count = euler.model_lifetime(
                machines, symbols, initialize_identity=False, frame_observer=model_frame
            )
            print(
                f"{target}: {count} updates / 256 carried camera-model frames pass",
                flush=True,
            )
        if args.part == "all" and any(
            not machines[2].entries[symbols[name]]
            for name in (*euler.ENTRIES, *ENTRIES, *dependencies)
        ):
            raise ValueError("complete independent view/model source was not executed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
