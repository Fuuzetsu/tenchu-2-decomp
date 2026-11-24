#!/usr/bin/env python3
"""Check motion state/arithmetic and optionally replay the existing PC pose oracle.

The bounded MVMVA hook and private clip/state format follow the PC port's
pose-oracle.py. Matrix publication is stubbed. These are isolated pose fixtures,
not rendering, complete GTE emulation or ordinary-play validation.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, SQRT, Machine, short, signed, memory_address

PLAY = 0x8001ACDC
SWEEP = 0x8001AD80
HOLD = 0x8001B04C
ACTIVE = 0x8001B19C
TANGENTS = 0x8001B2DC
SPLINE = 0x8001B468
EVALUATE = 0x8002F628
PUBLISH = 0x80017FD0
SELECT = 0x8001A824
OVERLAY = 0x8001AB10
BASIS = 0x80081D54
MODEL = 0x80160000
MANAGER = 0x80170000
CONTROLS = 0x80171000
CLIP = 0x80110000
OUTPUT = 0x801C0000


def put(machine, address, data):
    machine.cpu.mem_write(memory_address(address), bytes(data))


def get(machine, address, size):
    return bytes(machine.cpu.mem_read(memory_address(address), size))


def divide(numerator, denominator):
    result = abs(numerator) // abs(denominator)
    return -result if (numerator < 0) != (denominator < 0) else result


class MotionMachine(Machine):
    def __init__(
        self,
        image,
        *,
        gp=0x8008E464,
        sqrt_address=SQRT,
        evaluate=EVALUATE,
        publish=PUBLISH,
        basis=BASIS,
    ):
        super().__init__(image, gp=gp, sqrt_address=sqrt_address)
        self.gte_control = [0] * 32
        self.gte_data = [0] * 32
        self.published = []
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.cop2, begin=evaluate, end=evaluate + 0xC8
        )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.publish, begin=publish, end=publish
        )
        self.basis = list(struct.iter_unpack("<4h", get(self, basis, 33 * 8)))

    def publish(self, cpu, address, size, data):
        part = cpu.reg_read(mips.UC_MIPS_REG_A0)
        self.published.append((part, get(self, part + 0x50, 8)))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def cop2(self, cpu, address, size, data):
        instruction = struct.unpack("<I", get(self, address, 4))[0]
        opcode = instruction >> 26
        rt, rd, rs = (
            (instruction >> 16) & 31,
            (instruction >> 11) & 31,
            (instruction >> 21) & 31,
        )
        if opcode == 0x32:
            source = (
                cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            ) & 0xFFFFFFFF
            self.gte_data[rt] = struct.unpack("<I", get(self, source, 4))[0]
        elif opcode == 0x12:
            if rs == 6:
                self.gte_control[rd] = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            elif rs == 0:
                cpu.reg_write(mips.UC_MIPS_REG_0 + rt, self.gte_data[rd])
            elif instruction == 0x4A486012:
                matrix = [
                    short(value >> shift)
                    for value in self.gte_control[:5]
                    for shift in (0, 16)
                ][:9]
                vector = [
                    short(self.gte_data[0]),
                    short(self.gte_data[0] >> 16),
                    short(self.gte_data[1]),
                ]
                for axis in range(3):
                    self.gte_data[25 + axis] = (
                        sum(matrix[axis * 3 + j] * vector[j] for j in range(3)) >> 12
                    ) & 0xFFFFFFFF
            else:
                raise ValueError(
                    f"unsupported spline COP2 at {address:#x}: {instruction:#x}"
                )
        else:
            return
        cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)

    def call(self, address, *arguments, instruction_limit=100000):
        self.published.clear()
        return super().call(address, *arguments, instruction_limit=instruction_limit)


def tangent_values(track, index, duration):
    a, b = track[index : index + 2]
    previous = track[index - 1] if a[3] else a
    following = track[index + 2] if b[3] < duration else b
    interval = ((b[3] - a[3] + 128) % 256 - 128) * 256
    slopes = (
        short(divide(interval, b[3] - previous[3])),
        short(divide(interval, following[3] - a[3])),
    )
    return [
        tuple(short(signed(slope * (q[axis] - p[axis])) >> 8) for axis in range(3))
        for slope, p, q in ((slopes[0], previous, b), (slopes[1], a, following))
    ]


def pack_control(address, track, index, duration):
    start, end = (
        tangent_values(track, index, duration) if duration else ((0, 0, 0), (0, 0, 0))
    )
    return struct.pack("<I8h", address + index * 8, *start, duration, *end, 0x3210)


def sample(track, index, count, duration, basis):
    while count < track[index][3]:
        index -= 1
    while count > track[index + 1][3]:
        index += 1
    a, b = track[index : index + 2]
    start, end = tangent_values(track, index, duration)
    row = basis[divide((count - a[3]) * 32, b[3] - a[3])]
    value = tuple(
        short(
            ((a[axis] * row[0] + b[axis] * row[1] + start[axis] * row[2]) >> 12)
            + ((end[axis] * row[3] & 0xFFFFFFFF) >> 12)
        )
        for axis in range(3)
    )
    return value, index


def load_clip(machine, clip, address):
    header = bytearray(16 + clip["bones"] * 4)
    struct.pack_into(
        "<6h",
        header,
        0,
        clip["id"],
        clip["duration"],
        clip["bones"],
        clip["blend"],
        clip["forward"],
        clip["side"],
    )
    cursor = address + len(header)
    pointers = []
    for index, track in enumerate(clip["tracks"]):
        pointers.append(cursor)
        struct.pack_into("<I", header, 12 + index * 4, cursor)
        encoded = b"".join(struct.pack("<4h", *key) for key in track)
        put(machine, cursor, encoded)
        cursor += len(encoded)
    if cursor >= address + 0x20000:
        raise ValueError("motion fixture exceeds its reserved region")
    put(machine, address, header)
    return pointers


def check_splines(machines):
    checked = 0
    for interval in (1, 2, 10, 63, 127, 128, 129, 255, 256, 257, 1023):
        duration = interval * 3
        track = [
            (32767, -32768, 5, 0),
            (-32768, 32767, -7, interval),
            (17001, -7013, 311, interval * 2),
            (-4000, 14009, -8192, duration),
        ]
        for machine in machines:
            put(machine, CLIP, b"".join(struct.pack("<4h", *key) for key in track))
            for index in range(3):
                control = bytearray(b"\xa5" * 20)
                struct.pack_into("<I", control, 0, CLIP + index * 8)
                struct.pack_into("<h", control, 10, duration)
                expected = bytearray(control)
                start, end = tangent_values(track, index, duration)
                struct.pack_into("<3h", expected, 4, *start)
                struct.pack_into("<3h", expected, 12, *end)
                put(machine, CONTROLS - 8, b"\x69" * 8 + control + b"\x96" * 8)
                machine.call(TANGENTS, CONTROLS)
                if (
                    get(machine, CONTROLS - 8, 36)
                    != b"\x69" * 8 + expected + b"\x96" * 8
                ):
                    raise ValueError(
                        f"spline tangent/guard mismatch: {interval}, {index}"
                    )
            index = 0
            put(machine, CONTROLS, pack_control(CLIP, track, index, duration))
            for count in (
                0,
                duration,
                interval,
                0,
                interval + 1,
                duration - 1,
                duration + 1,
            ):
                before = struct.pack("<4h", 123, -456, 789, 0x4321)
                put(machine, OUTPUT, before)
                expected = before
                if count <= duration:
                    value, index = sample(track, index, count, duration, machine.basis)
                    expected = struct.pack("<4h", *value, 0x4321)
                machine.call(SPLINE, OUTPUT, CONTROLS, count)
                if get(machine, OUTPUT, 8) != expected or get(
                    machine, CONTROLS, 20
                ) != pack_control(CLIP, track, index, duration):
                    raise ValueError(
                        f"spline seek/output mismatch: {interval}, {count}"
                    )
        checked += 10
    return checked


def check_evaluator(machines, *, entry=EVALUATE):
    rows = machines[0].basis + [
        (32767,) * 4,
        (-32768,) * 4,
        (0, 0, 0, 4096),
        (0, 0, 0, -4096),
        (1, -1, 1, -1),
    ]
    patterns = [
        ((0, 0, 0),) * 4,
        ((32767, 32767, 32767),) * 4,
        ((-32768, -32768, -32768),) * 4,
        (
            (1234, -3141, 32767),
            (-32768, -457, 1982),
            (32767, -32768, -1),
            (-32768, 32767, 1),
        ),
    ]
    for row in rows:
        for first, second, start, end in patterns:
            keys = struct.pack("<8h", *first, 0, *second, 20)
            control = struct.pack("<I8h", CLIP, *start, 0x1357, *end, 0x2468)
            basis = struct.pack("<4h", *row)
            expected = struct.pack(
                "<4h",
                *(
                    short(
                        (
                            (
                                first[axis] * row[0]
                                + second[axis] * row[1]
                                + start[axis] * row[2]
                            )
                            >> 12
                        )
                        + ((end[axis] * row[3] & 0xFFFFFFFF) >> 12)
                    )
                    for axis in range(3)
                ),
                0x4321,
            )
            inputs = ((CLIP, keys), (CONTROLS, control), (CLIP + 0x100, basis))
            for machine in machines:
                for address, data in inputs:
                    put(machine, address - 8, b"\x69" * 8 + data + b"\x96" * 8)
                put(
                    machine,
                    OUTPUT - 8,
                    b"\x69" * 8
                    + struct.pack("<4h", 123, -456, 789, 0x4321)
                    + b"\x96" * 8,
                )
                machine.call(entry, OUTPUT, CONTROLS, CLIP + 0x100)
                if get(machine, OUTPUT - 8, 24) != b"\x69" * 8 + expected + b"\x96" * 8:
                    raise ValueError(
                        f"spline MAC/narrowing/output guard differs: {row}, {first, second, start, end}"
                    )
                for address, data in inputs:
                    if (
                        get(machine, address - 8, len(data) + 16)
                        != b"\x69" * 8 + data + b"\x96" * 8
                    ):
                        raise ValueError("spline evaluator input/guard changed")
    return len(rows) * len(patterns)


def check_pose_case(machine, tracks, duration, count, loops, mask, skip):
    bones = len(tracks) - 1
    clip = dict(
        id=7, duration=duration, bones=bones, blend=4, forward=0, side=0, tracks=tracks
    )
    pointers = load_clip(machine, clip, CLIP)
    model = bytearray(b"\xa5" * (0x5C + 0x58 * bones))
    struct.pack_into("<I", model, 0, 0x80161000)
    struct.pack_into("<h", model, 0x5A, -640)
    struct.pack_into("<3i", model, 0x74, 379, -777, 93)
    for bone in range(bones):
        struct.pack_into(
            "<4h",
            model,
            0xAC + bone * 0x58,
            short(bone * 17001),
            short(-2111 - bone * 537),
            -32768,
            0x4321,
        )
    state = bytearray(
        struct.pack("<4h5I", 0x900, count, loops, bones, mask, CLIP, MODEL, 0, CONTROLS)
    )
    controls = bytearray(
        b"".join(
            pack_control(pointer, track, 0, duration)
            for pointer, track in zip(pointers, tracks)
        )
    )
    for address, data in ((MODEL, model), (MANAGER, state), (CONTROLS, controls)):
        put(machine, address - 8, b"\x69" * 8 + data + b"\x96" * 8)
    expected_publish = []
    result = -1
    if loops >= 0:
        if not skip:
            blend, held = count < 0, duration == 0
            for index, track in enumerate(tracks):
                bit = max(index - 1, 0) & 31
                if not mask & (1 << bit):
                    continue
                if blend or held:
                    value = track[0][:3]
                else:
                    value, key_index = sample(track, 0, count, duration, machine.basis)
                    controls[index * 20 : (index + 1) * 20] = pack_control(
                        pointers[index], track, key_index, duration
                    )
                offset = 0x74 if index == 0 else 0xAC + (index - 1) * 0x58
                format_ = "<3i" if index == 0 else "<3h"
                if index == 0:
                    value = (value[0], (value[1] * -640) >> 12, value[2])
                if blend:
                    current = struct.unpack_from(format_, model, offset)
                    value = tuple(
                        signed(old + divide(signed(new - old), short(-count)))
                        for old, new in zip(current, value)
                    )
                if index:
                    value = tuple(short(axis) for axis in value)
                struct.pack_into(format_, model, offset, *value)
                if index:
                    expected_publish.append(
                        (
                            MODEL + 0x5C + (index - 1) * 0x58,
                            bytes(model[offset : offset + 8]),
                        )
                    )
            if not blend and not held and not mask & 0x80000000:
                struct.pack_into("<i", model, 0x74, 0)
                struct.pack_into("<i", model, 0x7C, 0)
            if held and not blend:
                loops = -2
        count = short(count + 1)
        if count > duration:
            count, loops = 0, short(loops + 1)
        struct.pack_into("<hh", state, 2, count, loops)
        result = count
    actual = machine.call(PLAY, MANAGER, skip)
    if actual != result or machine.published != expected_publish:
        raise ValueError(
            f"motion result/publication mismatch: {duration, count, loops, mask, skip}"
        )
    for address, data in ((MODEL, model), (MANAGER, state), (CONTROLS, controls)):
        if (
            get(machine, address - 8, len(data) + 16)
            != b"\x69" * 8 + data + b"\x96" * 8
        ):
            raise ValueError(
                f"motion state/guard mismatch at {address:#x}: {duration, count, loops, mask, skip}"
            )


def check_poses(machines):
    checked = 0
    for duration, counts in (
        (0, (-32768, -4, -1, 0)),
        (20, (-32768, -4, -1, 0, 9, 10, 19, 20)),
    ):
        tracks = [
            [
                (
                    short(1000 + bone * 93 + time * 411),
                    short(-2000 + time * 317),
                    short(bone * 1701 - time * 211),
                    time,
                )
                for time in ((0,) if duration == 0 else (0, 10, 20))
            ]
            for bone in range(34)
        ]
        for count in counts:
            for mask in (0, 1, 2, 0x15555, 0x80000000, 0x7FFFFFFE, 0xFFFFFFFF):
                for skip in (0, 1):
                    for machine in machines:
                        check_pose_case(machine, tracks, duration, count, 0, mask, skip)
                    checked += 1
        for count, loops, skip in (
            (0, -1, 0),
            (0, -2, 0),
            (duration, 32767, 1),
            (32767, 0, 1),
        ):
            for machine in machines:
                check_pose_case(
                    machine, tracks, duration, count, loops, 0xFFFFFFFF, skip
                )
            checked += 1
    return checked


def snapshot(machine, result):
    state = get(machine, MANAGER, 28)
    return dict(
        result=result,
        action=struct.unpack_from("<h", state)[0],
        frame=struct.unpack_from("<h", state, 2)[0],
        loops=struct.unpack_from("<h", state, 4)[0],
        mask=struct.unpack_from("<I", state, 8)[0],
        root=list(struct.unpack("<3i", get(machine, MODEL + 0x74, 12))),
        rotation=[
            list(struct.unpack("<3h", get(machine, MODEL + 0xAC + bone * 0x58, 6)))
            for bone in range(20)
        ],
    )


def replay_private(machines, directory):
    clips = json.loads((directory / "jp-motion-library.json").read_text())
    checked = 0
    records = 0
    for line in (directory / "jp-pose-oracle.jsonl").read_text().splitlines():
        record = json.loads(line)
        clip = clips[str(record["clip"])]
        for machine in machines:
            load_clip(machine, clip, CLIP)
            put(machine, MODEL, b"\0" * 0x1000)
            put(machine, MODEL, struct.pack("<I", 0x80161000))
            put(machine, MODEL + 0x5A, struct.pack("<h", -640))
            put(machine, MODEL + 0x74, struct.pack("<3i", 379, -777, 93))
            put(machine, 0x80161006, struct.pack("<h", 20))
            for bone in range(20):
                put(
                    machine,
                    MODEL + 0xAC + bone * 0x58,
                    struct.pack(
                        "<3h",
                        *[
                            (bone * 617 + axis * 2111) % 12000 - 6000
                            for axis in range(3)
                        ],
                    ),
                )
            put(
                machine,
                0x80165000,
                struct.pack(
                    "<hhIhhIhhI",
                    0x900,
                    record["clip"],
                    CLIP,
                    0x901,
                    70,
                    0x80130000,
                    -1,
                    -1,
                    0,
                ),
            )
            put(
                machine,
                MANAGER,
                struct.pack(
                    "<4h5I", -2, 0, 0, 0, 0xFFFFFFFF, 0, MODEL, 0x80165000, CONTROLS
                ),
            )
            for event in record["events"]:
                op = event["op"]
                if op == "select":
                    result = machine.call(SELECT, MANAGER, event["value"])
                elif op == "overlay":
                    load_clip(machine, clips["70"], 0x80130000)
                    result = machine.call(
                        OVERLAY, MANAGER, event["value"], event["mask"]
                    )
                elif op == "seek":
                    put(machine, MANAGER + 2, struct.pack("<hh", event["frame"], 0))
                    put(machine, MANAGER + 8, struct.pack("<I", event["mask"]))
                    result = machine.call(PLAY, MANAGER, 0)
                elif op == "step":
                    result = machine.call(PLAY, MANAGER, int(event["skip"]))
                else:
                    raise ValueError(f"unknown existing pose fixture operation: {op}")
                if snapshot(machine, result) != event["expected"]:
                    raise ValueError(
                        f"existing pose fixture differs: clip {record['clip']}, {event}"
                    )
        checked += len(record["events"])
        records += 1
    print(
        f"Existing private pose oracle: {records} clips / {checked} recorded states pass original/rebuilt"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--private",
        type=Path,
        help="existing PC campaign directory with JP motion library and pose oracle",
    )
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before motion checks")
    machines = [MotionMachine(original), MotionMachine(rebuilt)]
    evaluations = check_evaluator(machines)
    splines = check_splines(machines)
    poses = check_poses(machines)
    print(
        f"Motion: {evaluations} evaluator, {splines} tangent/seek and {poses} playback cases pass original/rebuilt"
    )
    if args.private:
        replay_private(machines, args.private)


if __name__ == "__main__":
    main()
