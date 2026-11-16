#!/usr/bin/env python3
"""Check JP event spline arithmetic with the existing owned-state/ABI fixture.

GAME.EXE and the loaded event module both execute at their retail addresses.
The third machine independently links the recovered helper C. These bounded
instruction cases are not evidence of rendered scenes or ordinary play.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_backgrounds import value
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_motion import EVALUATE, MotionMachine, divide
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, Span, name_hash, u32, volume_files

LOAD, POSITION, ROTATION = 0x800D0610, 0x800D3F5C, 0x800D4104
CODE, TRACK, CONTROL = 0x800F0000, 0x80110200, 0x80110600
GET_ROTATION, GET_POSITION, UPDATE = 0x800D38D0, 0x800D3BE8, 0x800D3554
HOLD, SPRITE, HOLD_SPRITE = 0x800D36D4, 0x800D3794, 0x800D38C8
OUTPUT, CLIP, ACTOR, MODEL = CONTROL + 32, 0x80110000, 0x80180000, 0x80190000
TEMP, STACK_WORD = 0x8017F000, 0xC5A39669


class StoryMotionMachine(MotionMachine, ThinkingMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image)
        put(self, LOAD, module)
        self.entries = {}
        self.events, self.interpolations, self.changes = [], [], {}
        for entry, at, code in replacements:
            if code:
                put(self, at, code)
            self.entries[entry] = at
        for entry in (
            POSITION,
            ROTATION,
            GET_POSITION,
            GET_ROTATION,
            EVALUATE,
            UPDATE,
            HOLD,
            SPRITE,
            HOLD_SPRITE,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        if address in (POSITION, ROTATION):
            self.events.append((address, *args[:2]))
        elif address in (GET_POSITION, GET_ROTATION):
            self.interpolations.append((address, *args))
        elif address == EVALUATE:
            key = struct.unpack("<I", get(self, args[1], 4))[0]
            self.events.append((address, args[1], args[2], get(self, key, 16)))
        if address in self.entries:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.entries[address])

    def publish(self, cpu, address, size, data):
        super().publish(cpu, address, size, data)
        for at, changed in self.changes.get(len(self.published) - 1, ()):
            put(self, at, changed)


def expected_tangents(state, entry, control):
    first = value(state, control)

    def time(at):
        return value(state, at + 6, "<H") & 0x1FFF

    previous = first - 8 if time(first) else first
    second = first + 8
    following = (
        second + 8 if time(second) < value(state, control + 10, "<h") else second
    )
    interval = (time(second) - time(first)) * 256
    denominators = time(second) - time(previous), time(following) - time(first)
    scales = tuple(divide(interval, span) if span else 0 for span in denominators)
    sources = (
        ((second, first), (following, second))
        if entry == POSITION
        else ((second, previous), (following, first))
    )
    for axis in range(3):
        for slot, (left, right) in enumerate(sources):
            a, b = (value(state, at + axis * 2, "<h") for at in (left, right))
            component = a + b if entry == POSITION else a - b
            half(
                state,
                control + 4 + slot * 8 + axis * 2,
                signed(scales[slot] * component) >> 8,
            )


def tangent_case(machines, entry, times, duration, flags, coordinates, control=CONTROL):
    state = owned((), ((TRACK - 128, 1408),))
    for i, (time, xyz) in enumerate(zip(times, coordinates)):
        patch(state, TRACK + i * 8, struct.pack("<3hH", *xyz, time | flags[i]))
    word(state, control, TRACK + 8)
    half(state, control + 10, duration)
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
    expected_tangents(state, entry, control)
    for machine in machines:
        machine.checked_call(entry, control)
    try:
        verify(machines, state)
    except ValueError as error:
        raise ValueError(
            f"story tangent case {entry:#x}, {times}, {duration}, {flags}, {control:#x}"
        ) from error


def check_tangents(machines):
    coordinates = (
        (-32768, 32767, -1),
        (32767, -32768, 1),
        (-32768, -32768, -32767),
        (32767, 32767, 32766),
    )
    time_sets = (
        (0, 0, 0, 0),
        (0, 0, 1, 2),
        (0, 1, 2, 3),
        (0, 1, 63, 64),
        (0, 1, 8190, 8191),
        (8191, 8190, 1, 0),
        (5, 1, 5, 1),
        (8190, 0, 8191, 0),
        (1, 8191, 0, 8190),
    )
    checked = 0
    for entry, times, duration, flag in itertools.product(
        (POSITION, ROTATION),
        time_sets,
        (-32768, -1, 0, 1, 3, 8191, 32767),
        range(0, 65536, 8192),
    ):
        tangent_case(machines, entry, times, duration, (flag,) * 4, coordinates)
        checked += 1
    rng = random.Random(POSITION)
    for entry in (POSITION, ROTATION):
        for _ in range(256):
            tangent_case(
                machines,
                entry,
                tuple(rng.randrange(8192) for _ in range(4)),
                rng.randrange(-32768, 32768),
                tuple(rng.randrange(8) << 13 for _ in range(4)),
                tuple(
                    tuple(rng.randrange(-32768, 32768) for _ in range(3))
                    for _ in range(4)
                ),
            )
            checked += 1
        for offset, times in itertools.product(range(-20, 32, 4), time_sets):
            tangent_case(
                machines,
                entry,
                times,
                8191,
                (0, 0x2000, 0xC000, 0xE000),
                coordinates,
                TRACK + offset,
            )
            checked += 1
    return checked


def expected_interpolation(state, entry, output, control, frame, option, basis):
    frame = short(frame)
    result, events = 0, []
    duration = value(state, control + 10, "<h")
    if duration < frame:
        if entry == GET_POSITION:
            return -1, events
        frame, result = duration, -1
    key = value(state, control)

    def time(at):
        return value(state, at + 6, "<H") & 0x1FFF

    if time(key + 8) < frame or frame < time(key):
        while frame < time(key):
            key -= 8
        while time(key + 8) < frame:
            key += 8
        word(state, control, key)
        helper = POSITION if entry == GET_POSITION else ROTATION
        events.append((helper, control, option & 0xFFFFFFFF))
        expected_tangents(state, helper, control)
    start, end = time(key), time(key + 8)
    flags = value(state, key + 14, "<H")
    shift, elapsed, duration = flags >> 14, frame - start, end - start
    if not flags & 0x2000 and duration < 64:
        if entry == GET_POSITION:
            saved = peek(state, key, 8)
            for offset in (4, 2, 0):
                half(state, key + offset, 0)
        fraction = short(divide(elapsed * 32, duration)) if duration else 0
        if not 0 <= fraction <= 32:
            raise ValueError("owned story spline exceeded the basis table")
        events.append(
            (EVALUATE, control, 0x80081D54 + fraction * 8, peek(state, key, 16))
        )
        coefficients = basis[fraction]
        values = []
        for axis in range(3):
            terms = tuple(
                value(state, at + axis * 2, "<h")
                for at in (key, key + 8, control + 4, control + 12)
            )
            gte = sum(terms[j] * coefficients[j] for j in range(3)) >> 12
            cpu = (terms[3] * coefficients[3] & 0xFFFFFFFF) >> 12
            values.append(short(gte + cpu))
        if entry == GET_POSITION:
            patch(state, key, saved)
            for axis, component in enumerate(values):
                word(state, output + axis * 4, component << shift)
        else:
            for axis, component in enumerate(values):
                half(state, output + axis * 2, component)
    else:
        for axis in range(3):
            a = value(state, key + axis * 2, "<h")
            b = value(state, key + 8 + axis * 2, "<h")
            if entry == GET_POSITION:
                component = (
                    divide(signed(b * elapsed << shift), duration)
                    if duration
                    else b << shift
                )
                word(state, output + axis * 4, component)
            else:
                component = (
                    a + divide(signed((b - a) * elapsed), duration) if duration else a
                )
                half(state, output + axis * 2, component)
    return 1 if frame == end else result, events


def interpolation_case(machines, entry, interval, flags, index, frames, output=OUTPUT):
    state = owned((), ((TRACK - 128, 1408),))
    coordinates = (
        (-32768, 32767, 121),
        (32767, -32768, -141),
        (-12345, 23456, -32768),
        (30001, -30002, 32767),
    )
    for i, xyz in enumerate(coordinates):
        patch(state, TRACK + i * 8, struct.pack("<3hH", *xyz, i * interval | flags))
    word(state, CONTROL, TRACK + index * 8)
    half(state, CONTROL + 10, interval * 3)
    expected_tangents(state, POSITION if entry == GET_POSITION else ROTATION, CONTROL)
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
    for frame in frames:
        option = 0x80010001
        wanted, events = expected_interpolation(
            state, entry, output, CONTROL, frame, option, machines[0].basis
        )
        for machine in machines:
            machine.events.clear()
            actual = machine.checked_call(entry, output, CONTROL, frame, option)
            if actual != wanted or machine.events != events:
                raise ValueError(
                    f"story interpolation result/calls differ: {entry:#x}, {interval}, {flags:#x}, {index}, {frame}, {output:#x}; {actual} != {wanted}; {machine.events} != {events}"
                )
        try:
            verify(machines, state)
        except ValueError as error:
            raise ValueError(
                f"story interpolation state differs: {entry:#x}, {interval}, {flags:#x}, {index}, {frame}, {output:#x}"
            ) from error
    return len(frames)


def check_interpolation(machines):
    count = 0
    for entry, interval, flags, index in itertools.product(
        (GET_POSITION, GET_ROTATION),
        (0, 1, 2, 31, 63, 64, 65, 1024, 2730),
        range(0, 65536, 8192),
        range(3),
    ):
        if interval == 0 and index:
            continue
        frames = (
            0,
            interval * 3,
            interval,
            0,
            interval + 1,
            interval * 3 + 1,
            0x10000 + interval,
        )
        count += interpolation_case(machines, entry, interval, flags, index, frames)
    for entry, flags, output in itertools.product(
        (GET_POSITION, GET_ROTATION),
        range(0, 65536, 8192),
        (*range(TRACK - 12, TRACK + 40, 4), *range(CONTROL, CONTROL + 24, 4)),
    ):
        for frame in (0, 7, 15, 22, 30):
            count += interpolation_case(machines, entry, 10, flags, 0, (frame,), output)
    return count


def caller_state(parts, flags, visual):
    state = owned((), ((CLIP - 8, 0x4010), (ACTOR - 8, 0x310), (MODEL - 8, 0x3010)))
    word(state, ACTOR + 0x1C0, visual)
    word(state, ACTOR + 0x1D8, CLIP + 16)
    half(state, CLIP + 20, parts)
    half(state, CLIP + 132, 3)
    patch(state, ACTOR, struct.pack("<3iI", -17, 223, -999, 0x12345678))
    patch(state, ACTOR + 16, struct.pack("<3i", 0x7FFFFFF0, -0x7FFFFFF0, 12345))
    for i in range(21):
        track, control = TRACK + i * 64, ACTOR + 28 + i * 20
        for k, xyz in enumerate(
            (
                (32767, -32768, 131),
                (-32768, 32767, -145),
                (17001, -9001, 32767),
                (-31001, 4101, -32768),
            )
        ):
            patch(state, track + k * 8, struct.pack("<3hH", *xyz, k * 20 | flags))
        word(state, control, track + 8)
        half(state, control + 10, 60)
        expected_tangents(state, POSITION if i == 0 else ROTATION, control)
    return state


def expected_caller(state, entry, frame, changes, basis):
    events, calls, published = [], [], []
    if entry == HOLD_SPRITE:
        return events, calls, published
    part = value(state, ACTOR + 0x1C0) + 0x5C
    state[TEMP] = bytearray(struct.pack("<I", STACK_WORD) * 8)
    if entry != HOLD:
        local = 0x801FF000 - 56 + (24 if entry == SPRITE else 16)
        calls.append((GET_POSITION, local, ACTOR + 28, short(frame) & 0xFFFFFFFF, 1))
        result, more = expected_interpolation(
            state, GET_POSITION, TEMP, ACTOR + 28, frame, 1, basis
        )
        events.extend(more)
        if result >= 0:
            for axis in range(3):
                current = value(state, ACTOR + 16 + axis * 4)
                previous = value(state, ACTOR + axis * 4)
                delta = value(state, TEMP + axis * 4)
                word(state, ACTOR + 16 + axis * 4, current + delta - previous)
                if entry == UPDATE:
                    word(
                        state, part + 24 + axis * 4, value(state, ACTOR + 16 + axis * 4)
                    )
            if result == 0:
                patch(state, ACTOR, peek(state, TEMP, 16))
        elif entry == UPDATE:
            for axis in range(3):
                word(state, part + 24 + axis * 4, value(state, ACTOR + 16 + axis * 4))
        if result != 0:
            for axis in (2, 1, 0):
                word(state, ACTOR + axis * 4, 0)
    else:
        for axis in range(3):
            word(state, part + 24 + axis * 4, value(state, ACTOR + 16 + axis * 4))
    if entry == SPRITE:
        calls.append(
            (
                GET_ROTATION,
                0x801FF000 - 56 + 16,
                ACTOR + 48,
                short(frame) & 0xFFFFFFFF,
                1,
            )
        )
        _, more = expected_interpolation(
            state, GET_ROTATION, TEMP + 16, ACTOR + 48, frame, 1, basis
        )
        events.extend(more)
        shade = ((value(state, TEMP + 18, "<h") + 0x800) & 0xFFFFFFFF) >> 4
        for channel in range(3):
            patch(
                state, value(state, ACTOR + 0x1C0) + 20 + channel, bytes((shade & 255,))
            )
    else:
        index = 0
        while index < value(state, value(state, ACTOR + 0x1D8) + 4, "<h"):
            if index >= 20:
                raise ValueError("owned caller case exceeded its twenty joint controls")
            control = ACTOR + 48 + index * 20
            calls.append(
                (GET_ROTATION, part + 80, control, short(frame) & 0xFFFFFFFF, 1)
            )
            _, more = expected_interpolation(
                state, GET_ROTATION, part + 80, control, frame, 1, basis
            )
            events.extend(more)
            published.append((part, peek(state, part + 80, 8)))
            for at, data in changes.get(index, ()):
                patch(state, at, data)
            index += 1
            part += 88
    del state[TEMP]
    return events, calls, published


def caller_case(machines, entry, parts, frame, flags=0, visual=MODEL, changes=None):
    changes = changes or {}
    state = caller_state(parts, flags, visual)
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
        put(machine, 0x801FEE00, struct.pack("<I", STACK_WORD) * 128)
        machine.events.clear()
        machine.interpolations.clear()
        machine.changes = changes
    expected = expected_caller(state, entry, frame, changes, machines[0].basis)
    for machine in machines:
        machine.checked_call(entry, ACTOR, frame)
        actual = machine.events, machine.interpolations, machine.published
        if actual != expected:
            raise ValueError(
                f"story caller order differs: {entry:#x}, {parts}, {frame}, {flags:#x}, {visual:#x}; {actual} != {expected}"
            )
    try:
        verify(machines, state)
    except ValueError as error:
        raise ValueError(
            f"story caller state differs: {entry:#x}, {parts}, {frame}, {flags:#x}, {visual:#x}"
        ) from error


def check_callers(machines):
    count = 0
    for entry, parts, frame, flags in itertools.product(
        (UPDATE, HOLD),
        (-32768, -1, 0, 1, 3, 20),
        (0, 7, 20, 41, 60, 61, 0x80010007),
        range(0, 65536, 8192),
    ):
        caller_case(machines, entry, parts, frame, flags)
        count += 1
    for frame, flags, visual in itertools.product(
        (0, 7, 20, 41, 60, 61, 0x80010007),
        range(0, 65536, 8192),
        (MODEL, ACTOR + 16, ACTOR + 0x1AC),
    ):
        caller_case(machines, SPRITE, 1, frame, flags, visual)
        count += 1
    for entry in (UPDATE, HOLD):
        for parts, changes in (
            (3, {0: [(CLIP + 20, struct.pack("<h", -1))]}),
            (1, {0: [(CLIP + 20, struct.pack("<h", 3))]}),
            (1, {0: [(ACTOR + 0x1D8, struct.pack("<I", CLIP + 128))]}),
            (3, {0: [(ACTOR + 0x1C0, struct.pack("<I", MODEL + 0x1000))]}),
            (3, {0: [(ACTOR + 48 + 20, struct.pack("<I", TRACK + 128 + 16))]}),
        ):
            caller_case(machines, entry, parts, 7, changes=changes)
            count += 1
        for frame in (0, 20, 61):
            caller_case(machines, entry, 0, frame, visual=ACTOR - 0x60)
            count += 1
    for frame in (-0x80000000, -1, 0, 0x7FFFFFFF):
        caller_case(machines, HOLD_SPRITE, -1, frame, visual=0)
        count += 1
    for machine in machines:
        machine.changes = {}
    return count


def story_script(files, event):
    pack = files[(name_hash(r"o:\cdimage\game\cab\event"), name_hash(f"E{event}.CAB"))]
    count = u32(pack.read(0, 4))
    if count > 4096:
        raise ValueError("excessive event CAB count")
    rows = list(struct.iter_unpack("<3I", pack.read(4, count * 12)))
    identity = name_hash(r"o:\cdimage\game\event"), name_hash(f"E{event}.EVT")
    for index, (offset, directory, name) in enumerate(rows):
        if (directory, name) != identity:
            continue
        end = 4 + rows[index + 1][0] if index + 1 < count else pack.size
        if offset < count * 12:
            raise ValueError("event CAB member overlaps its directory")
        member = Span(pack, 4 + offset, end - 4 - offset)
        return member.read(0, member.size)
    raise ValueError(f"missing event {event} script")


def replay(machines, volume, capture, spec):
    files = volume_files(File(volume))
    directory, name = spec["volume_path"].rsplit("\\", 1)
    module = files[(name_hash(directory), name_hash(name))]
    if hashlib.sha256(module.read(0, module.size)).hexdigest() != spec["sha256"]:
        raise ValueError(
            "story replay volume does not contain the verified JP event module"
        )
    scripts, count, cases = {}, 0, 0
    for line in capture.read_text().splitlines():
        case = json.loads(line)
        event, slot = case["event"], case["slot"]
        if event not in scripts:
            scripts[event] = story_script(files, event)
        script = scripts[event]
        if not 0 <= slot < u32(script):
            raise ValueError("story capture slot is outside its EVT script")
        offset = u32(script, 84 + slot * 4)
        length = u32(script, offset)
        if length > 0x50000 or offset + length > len(script):
            raise ValueError("story animation exceeds its owned buffer")
        block = script[offset : offset + length]
        (joints,) = struct.unpack_from("<h", block, 20)
        duration = struct.unpack_from("<H", block, 18)[0] & 0x1FFF
        if not 0 < joints <= 20:
            raise ValueError("story animation exceeds the original actor control array")
        state = owned(
            (), ((CLIP - 8, len(block) + 16), (ACTOR - 8, 0x310), (MODEL - 8, 0x3010))
        )
        patch(state, CLIP, block)
        patch(state, ACTOR, bytes(0x300))
        patch(state, MODEL, bytes(0x3000))
        patch(state, ACTOR + 16, block[4:16])
        word(state, ACTOR + 0x1C0, MODEL)
        word(state, ACTOR + 0x1D8, CLIP + 16)
        for i in range(joints + 1):
            track = u32(block, 28 + i * 4)
            if track + 16 > len(block):
                raise ValueError("story animation track is outside its owned block")
            at = ACTOR + 28 + i * 20
            word(state, at, CLIP + track)
            half(state, at + 10, duration)
        for machine in machines:
            for at, data in state.items():
                put(machine, at, bytes(data))
            put(machine, 0x801FEE00, bytes(0x200))
            for i in range(joints + 1):
                machine.checked_call(
                    POSITION if i == 0 else ROTATION, ACTOR + 28 + i * 20
                )
        for expected in case["states"]:
            snapshots = []
            for machine in machines:
                machine.events.clear()
                machine.interpolations.clear()
                machine.checked_call(UPDATE, ACTOR, expected["frame"])
                position = list(struct.unpack("<3i", get(machine, ACTOR + 16, 12)))
                rotations = [
                    list(struct.unpack("<3h", get(machine, MODEL + 0xAC + i * 0x58, 6)))
                    for i in range(joints)
                ]
                if (
                    position != expected["position"]
                    or rotations != expected["rotation"]
                ):
                    raise ValueError(
                        f"JP story motion differs: event {event}, slot {slot}, frame {expected['frame']}"
                    )
                snapshots.append(
                    (
                        tuple(
                            get(machine, at, len(data)) for at, data in state.items()
                        ),
                        machine.events[:],
                        machine.interpolations[:],
                        machine.published[:],
                    )
                )
            if snapshots[0] != snapshots[1] or snapshots[0] != snapshots[2]:
                raise ValueError(
                    f"JP story owned state/calls differ: event {event}, slot {slot}, frame {expected['frame']}"
                )
            count += 1
        cases += 1
    return count, cases, len(scripts)


def check():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--volume", type=Path)
    parser.add_argument("--capture", type=Path)
    args = parser.parse_args()
    if bool(args.volume) != bool(args.capture):
        parser.error("--volume and --capture must be supplied together")
    specs = json.loads((ROOT / "config/images.json").read_text())
    originals, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        spec = specs[target]
        original = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(original).hexdigest() != spec["sha256"] or result != original:
            raise ValueError(f"run the exact {target} build before story checks")
        originals.append(original)
        rebuilt.append(result)
    code = compile_fixture(
        ROOT / "src/game/event.bin/story_spline_control.c",
        CODE,
        target="game/event.bin",
    )
    replacements = [(POSITION, CODE, code), (ROTATION, CODE + 424, b"")]
    for entry, source, at in (
        (GET_POSITION, "src/game/event.bin/story_position.c", CODE + 0x1000),
        (GET_ROTATION, "src/game/event.bin/story_rotation.c", CODE + 0x2000),
        (UPDATE, "src/game/event.bin/story_actor_motion.c", CODE + 0x3000),
        (SPRITE, "nonmatching/game/event.bin/story_sprite_motion.c", CODE + 0x4000),
        (HOLD_SPRITE, "src/game/event.bin/story_sprite_hold.c", CODE + 0x5000),
    ):
        replacements.append(
            (entry, at, compile_fixture(ROOT / source, at, target="game/event.bin"))
        )
    replacements.append((HOLD, CODE + 0x3000 + 384, b""))
    machines = [
        StoryMotionMachine(*originals),
        StoryMotionMachine(*rebuilt),
        StoryMotionMachine(*originals, replacements),
    ]
    print(
        f"Story tangents: {check_tangents(machines)} cases pass retail/rebuilt/independent C; "
        "13-bit times, repeated/reversed keys, signed duration and product overflow, "
        "overlapping controls/keys, complete guarded state and returning ABI"
    )
    print(
        f"Story interpolation: {check_interpolation(machines)} cases pass retail/rebuilt/independent C; cached interval traversal, spline/linear boundaries, aliased outputs, source restoration and returning ABI",
        flush=True,
    )
    print(
        f"Story motion callers: {check_callers(machines)} cases pass retail/rebuilt/independent C; root accumulation/reset, live joint counts and pointers, sprite RGB aliases, held paths, complete guarded state and returning ABI",
        flush=True,
    )
    if args.volume:
        records, cases, events = replay(
            machines, args.volume, args.capture, specs["game/event.bin"]
        )
        print(
            f"JP story motion: {records} saved states / {cases} animation cases / {events} events pass with user-disc EVT tracks; full guarded state, interpolation calls and pose submissions; matrix publication is supplied, not rendered-scene or ordinary-play evidence"
        )


if __name__ == "__main__":
    check()
