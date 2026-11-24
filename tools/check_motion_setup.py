#!/usr/bin/env python3
"""Check motion library relocation, registries, allocation and selection edges.

Uses the existing bounded motion/allocator fixtures. Only library file acquisition
is stubbed; sprintf, relocation, registration, allocation and selection execute.
"""

from contextlib import contextmanager
import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, short
from check_memory import ALLOCATE, BASE, expect_layout, initialize
from check_motion import (
    CLIP,
    CONTROLS,
    MANAGER,
    MODEL,
    OVERLAY,
    SELECT,
    MotionMachine,
    divide,
    get,
    load_clip,
    pack_control,
    put,
    tangent_values,
)

LOAD = 0x8001A534
REGISTER = 0x8001A638
SETUP = 0x8001A714
LOAD_FILE = 0x80014F24
LIBRARY = 0x8008E4F4
COMMON = 0x8008E4F8
COMMON_ROWS = 0x800D2F68
PREFIXES = 0x8008E4FC
REGISTRY = 0x80165000
FALLBACK = 0x80165800
LIBRARY_LIST = 0x80165C00
SECOND_CLIP = 0x80130000


def clip_data(identity, bones, duration=20, blend=4):
    times = (0,) if duration == 0 else (0, duration // 2, duration)
    return dict(
        id=identity,
        bones=bones,
        duration=duration,
        blend=blend,
        forward=0,
        side=0,
        tracks=[
            [
                (
                    short(identity * 71 + bone * 617 + time * 71),
                    short(-bone * 2137 + time * 511),
                    short(1703 - time * 231),
                    time,
                )
                for time in times
            ]
            for bone in range(bones + 1)
        ],
    )


def initial_state(machine, new_bones=3, duration=20, blend=4, model_bones=5):
    old = clip_data(7, 3)
    new = clip_data(-300, max(new_bones, 0), duration, blend)
    old_pointers = load_clip(machine, old, CLIP)
    new_pointers = load_clip(machine, new, SECOND_CLIP)
    put(machine, SECOND_CLIP + 4, struct.pack("<h", new_bones))
    model = bytearray(b"\xa5" * (0x5C + 20 * 0x58))
    struct.pack_into("<I", model, 0, 0x80161000)
    struct.pack_into("<h", model, 0x5A, -640)
    values = (-32768, -6145, -4096, -2049, -2048, -1, 0, 2048, 2049, 4096, 6145, 32767)
    for bone in range(20):
        struct.pack_into(
            "<4h",
            model,
            0xAC + bone * 0x58,
            *(values[(bone * 3 + axis) % len(values)] for axis in range(3)),
            0x4321,
        )
    state = bytearray(
        struct.pack(
            "<4h5I",
            0x900,
            11,
            2,
            min(3, model_bones),
            0x15555,
            CLIP,
            MODEL,
            REGISTRY,
            CONTROLS,
        )
    )
    controls = bytearray(b"\x96" * (21 * 20))
    for index, (pointer, track) in enumerate(zip(old_pointers, old["tracks"])):
        controls[index * 20 : (index + 1) * 20] = pack_control(
            pointer, track, 0, old["duration"]
        )
    for address, data in ((MODEL, model), (MANAGER, state), (CONTROLS, controls)):
        put(machine, address - 8, b"\x69" * 8 + data + b"\x96" * 8)
    put(machine, 0x80161006, struct.pack("<h", model_bones))
    put(
        machine,
        REGISTRY,
        struct.pack("<hhIhhIhhI", 0x900, 7, CLIP, 0x901, -300, SECOND_CLIP, -2, -1, 0),
    )
    put(
        machine,
        FALLBACK,
        struct.pack(
            "<hhIhhIhhI", 0x902, -300, SECOND_CLIP, 0x900, -300, SECOND_CLIP, -1, -1, 0
        ),
    )
    put(machine, COMMON, struct.pack("<I", FALLBACK))
    put(machine, LIBRARY_LIST, struct.pack("<3I", CLIP, SECOND_CLIP, 0))
    put(machine, LIBRARY, struct.pack("<I", LIBRARY_LIST))
    return old, new, old_pointers, new_pointers, model, state, controls


def selected_state(
    clip,
    pointers,
    model,
    state,
    controls,
    model_bones,
    action,
    new_bones,
    overlay,
    *,
    clip_address=None,
):
    saved_state, saved_controls = bytes(state), bytes(controls)
    parts = min(model_bones, new_bones)
    struct.pack_into("<4h", state, 0, action, short(-clip["blend"]), 0, parts)
    struct.pack_into("<I", state, 8, struct.unpack_from("<I", state, 8)[0] | 0x80000000)
    if clip_address is None:
        clip_address = CLIP if clip["id"] == 7 else SECOND_CLIP
    struct.pack_into("<I", state, 12, clip_address)
    for index in range(parts + 1):
        struct.pack_into("<I", controls, index * 20, pointers[index])
        struct.pack_into("<h", controls, index * 20 + 10, clip["duration"])
        if clip["duration"]:
            start, end = tangent_values(clip["tracks"][index], 0, clip["duration"])
            struct.pack_into("<3h", controls, index * 20 + 4, *start)
            struct.pack_into("<3h", controls, index * 20 + 12, *end)
        if index:
            for axis in range(3):
                offset = 0xAC + (index - 1) * 0x58 + axis * 2
                value = struct.unpack_from("<h", model, offset)[0]
                if abs(value) > 2048:
                    value = short(value + (4096 if value < 0 else -4096))
                value -= divide(value, 4096) * 4096
                struct.pack_into("<h", model, offset, value)
    if overlay is not None:
        state[:6] = saved_state[:6]
        state[12:16] = saved_state[12:16]
        if not overlay & 1:
            controls[:20] = saved_controls[:20]
        # Retail leaves the last selected bone replaced even if its bit is clear.
        for bone in range(parts - 1):
            if not overlay & (1 << bone):
                start = (bone + 1) * 20
                controls[start : start + 20] = saved_controls[start : start + 20]
    return clip["id"]


def check_selection(machines):
    checked = 0
    for new_bones, model_bones, duration, blend in (
        (3, 5, 20, 4),
        (7, 5, 20, -32768),
        (1, 5, 0, 0),
        (0, 0, 20, 1),
        (-1, 5, 20, -1),
    ):
        for action in (0x900, 0x901, 0x902, -1, 0x903, -3):
            for overlay in (None, 0, 1, 2, 0xFFFFFFFF):
                for machine in machines:
                    old, new, old_ptrs, new_ptrs, model, state, controls = (
                        initial_state(machine, new_bones, duration, blend, model_bones)
                    )
                    result = -1
                    if action in (0x900, -1):
                        result = selected_state(
                            old,
                            old_ptrs,
                            model,
                            state,
                            controls,
                            model_bones,
                            action,
                            old["bones"],
                            overlay,
                        )
                    elif action in (0x901, 0x902):
                        result = selected_state(
                            new,
                            new_ptrs,
                            model,
                            state,
                            controls,
                            model_bones,
                            action,
                            new_bones,
                            overlay,
                        )
                    entry, args = (
                        (SELECT, (MANAGER, action))
                        if overlay is None
                        else (OVERLAY, (MANAGER, action, overlay))
                    )
                    actual = machine.call(entry, *args)
                    if actual != result or machine.published:
                        raise ValueError(
                            f"selection result/publication differs: {action, overlay, new_bones}"
                        )
                    for address, data in (
                        (MODEL, model),
                        (MANAGER, state),
                        (CONTROLS, controls),
                    ):
                        if (
                            get(machine, address - 8, len(data) + 16)
                            != b"\x69" * 8 + data + b"\x96" * 8
                        ):
                            raise ValueError(
                                f"selection state/guard differs: {address:#x}, {action, overlay, new_bones, model_bones, duration}"
                            )
                checked += 1
    for common in (0, FALLBACK):
        for machine in machines:
            _, _, _, _, model, state, controls = initial_state(machine)
            put(machine, COMMON, struct.pack("<I", common))
            if common:
                put(machine, FALLBACK, struct.pack("<hhI", -1, -1, 0))
            before = [
                get(machine, address, len(data))
                for address, data in (
                    (MODEL, model),
                    (MANAGER, state),
                    (CONTROLS, controls),
                )
            ]
            if machine.call(SELECT, MANAGER, 0x902) != -1:
                raise ValueError("missing common action did not fail")
            after = [
                get(machine, address, len(data))
                for address, data in (
                    (MODEL, model),
                    (MANAGER, state),
                    (CONTROLS, controls),
                )
            ]
            if after != before:
                raise ValueError("failed selection changed state")
        checked += 1
    return checked


def check_registries(machines):
    cases = ((), (7,), (-300, 7, -300), (99, 0, -32768))
    for ids in cases:
        for machine in machines:
            initial_state(machine)
            rows = b"".join(
                struct.pack("<hhI", i, identity, 0x12345678)
                for i, identity in enumerate(ids)
            )
            rows += struct.pack("<hhI", -2, 17, 0x87654321)
            expected = bytearray(rows)
            for index, identity in enumerate(ids):
                struct.pack_into(
                    "<I",
                    expected,
                    index * 8 + 4,
                    {7: CLIP, -300: SECOND_CLIP}.get(identity, 0),
                )
            put(machine, REGISTRY - 8, b"\x69" * 8 + rows + b"\x96" * 8)
            if machine.call(REGISTER, REGISTRY) & 0xFFFFFFFF != REGISTRY:
                raise ValueError("registration return pointer differs")
            if (
                get(machine, REGISTRY - 8, len(rows) + 16)
                != b"\x69" * 8 + expected + b"\x96" * 8
            ):
                raise ValueError(f"registration/terminator differs: {ids}")
    return len(cases)


def check_managers(machines):
    checked = 0
    for supplied_registry in (False, True):
        for owned in (False, True):
            for supplied_model in (False, True):
                for machine in machines:
                    initial_state(machine)
                    initialize(machine, [(256, False)])
                    registry = machine.call(ALLOCATE, 24) & 0xFFFFFFFF
                    control = machine.call(ALLOCATE, 80) & 0xFFFFFFFF
                    rows = struct.pack(
                        "<hhIhhIhhI",
                        0x900,
                        7,
                        CLIP,
                        0x901,
                        -300,
                        SECOND_CLIP,
                        -1,
                        -1,
                        int(owned),
                    )
                    put(machine, registry, rows)
                    state = bytearray(get(machine, MANAGER, 28))
                    struct.pack_into("<II", state, 20, registry, control)
                    put(machine, MANAGER, state)
                    model_before = get(machine, MODEL, 0x5C + 20 * 0x58)
                    machine.call(
                        SETUP,
                        MANAGER,
                        registry if supplied_registry else 0,
                        MODEL if supplied_model else 0,
                    )
                    struct.pack_into("<I", state, 8, 0xFFFFFFFF)
                    released_registry = owned and not supplied_registry
                    if supplied_model:
                        new_control = BASE + (6 + 2 + 20 + 2) * 4 + 8
                        struct.pack_into("<I", state, 24, new_control)
                        expected_blocks = [
                            (6, not released_registry),
                            (20, True),
                            (30, True),
                            (194, False),
                        ]
                    else:
                        expected_blocks = (
                            [(256, False)]
                            if released_registry
                            else [(6, True), (248, False)]
                        )
                    expect_layout(machine, expected_blocks)
                    if (
                        get(machine, MANAGER, 28) != state
                        or get(machine, MODEL, len(model_before)) != model_before
                    ):
                        raise ValueError("manager setup changed unexpected fields")
                    marker = struct.unpack("<I", get(machine, registry + 20, 4))[0]
                    if marker != (0 if released_registry else int(owned)):
                        raise ValueError("registry ownership marker/release differs")
                checked += 1
    return checked


def encoded_library(clips):
    data = bytearray((len(clips) + 1) * 4)
    pointers = []
    for number, clip in enumerate(clips):
        header_at = len(data)
        pointers.append(CLIP + header_at)
        struct.pack_into("<I", data, number * 4, header_at)
        header = bytearray(16 + clip["bones"] * 4)
        struct.pack_into(
            "<6h",
            header,
            0,
            clip["id"],
            clip["duration"],
            clip["bones"],
            clip["blend"],
            0,
            0,
        )
        tracks = bytearray()
        for index, track in enumerate(clip["tracks"]):
            struct.pack_into(
                "<I", header, 12 + index * 4, header_at + len(header) + len(tracks)
            )
            tracks += b"".join(struct.pack("<4h", *key) for key in track)
        data += header + tracks
    expected = bytearray(data)
    for index, (clip, pointer) in enumerate(zip(clips, pointers)):
        struct.pack_into("<I", expected, index * 4, pointer)
        for track in range(clip["bones"] + 1):
            offset = pointer - CLIP + 12 + track * 4
            struct.pack_into(
                "<I", expected, offset, struct.unpack_from("<I", data, offset)[0] + CLIP
            )
    return data, expected, pointers


@contextmanager
def file_fixture(machine, calls):
    def load(cpu, address, size, data):
        name = cpu.reg_read(mips.UC_MIPS_REG_A0)
        calls.append(get(machine, name, 256).split(b"\0", 1)[0])
        cpu.reg_write(mips.UC_MIPS_REG_V0, CLIP)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    hook = machine.cpu.hook_add(
        unicorn.UC_HOOK_CODE, load, begin=LOAD_FILE, end=LOAD_FILE
    )
    try:
        yield
    finally:
        machine.cpu.hook_del(hook)


def check_libraries(machines):
    cases = ((0, 0), (1, 1), (2, 17), (0, -1), (1, -32768), (2, 32767))
    for character, stage in cases:
        for machine in machines:
            clips = [clip_data(7, 3), clip_data(8, 0, 0)]
            raw, expected, pointers = encoded_library(clips)
            put(machine, CLIP - 8, b"\x69" * 8 + raw + b"\x96" * 8)
            put(
                machine,
                COMMON_ROWS,
                struct.pack("<hhIhhIhhI", 1, 8, 0, 2, 7, 0, -1, -1, 0),
            )
            calls = []
            with file_fixture(machine, calls):
                machine.call(LOAD, character, stage)
            prefix = get(machine, PREFIXES + character, 1)
            path = (
                b"o:\\graphic\\motion\\bin\\mot\\"
                + prefix
                + f"_{stage:02d}.mot".encode()
            )
            if (
                calls != [path]
                or get(machine, CLIP - 8, len(raw) + 16)
                != b"\x69" * 8 + expected + b"\x96" * 8
            ):
                raise ValueError(f"motion file/relocation differs: {character, stage}")
            if get(machine, LIBRARY, 8) != struct.pack("<II", CLIP, COMMON_ROWS):
                raise ValueError("library/common registry globals differ")
            if get(machine, COMMON_ROWS, 24) != struct.pack(
                "<hhIhhIhhI", 1, 8, pointers[1], 2, 7, pointers[0], -1, -1, 0
            ):
                raise ValueError("common registration after relocation differs")
    return len(cases)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before setup checks")
    machines = [MotionMachine(original), MotionMachine(rebuilt)]
    selections = check_selection(machines)
    registries = check_registries(machines)
    managers = check_managers(machines)
    libraries = check_libraries(machines)
    print(
        f"Motion setup: {selections} selection/overlay, {registries} registry, {managers} lifecycle and {libraries} library cases pass original/rebuilt"
    )


if __name__ == "__main__":
    main()
