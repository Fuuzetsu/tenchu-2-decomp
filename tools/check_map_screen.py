#!/usr/bin/env python3
"""Check map-cell sample construction and screen acceptance through actual COP2 I/O.

Reuses the existing projected-triangle fixture to supply RTPT XY/depth results.
All 36 samples, early exits, cache visibility handoff and ABI execute as retail
instructions. This is not full GTE arithmetic, pixel output or ordinary play.
"""

from contextlib import ExitStack
import hashlib
import itertools
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import verify
from check_geometry import ROOT, short, signed
from check_map_culling import (
    ALL_WINDOWS,
    LIMIT_X,
    LIMIT_Y,
    SCREEN,
    CullingMachine,
    culling_case,
)
from check_map_models import RESIDENT, owned
from check_model_vertices import projected_triangles
from check_sprite_spawns import half

PROJECT, SCRATCH = 0x80070D80, 0x1F800000
RANGES = ((SCREEN, SCREEN + 3952), (PROJECT, PROJECT + 36))
OUTSIDE = (32767, -32768, 0)


class ScreenMachine(ThinkingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.cpu.mem_map(SCRATCH, 4096)
        self.calls = 0
        self.mutation = None
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.project, begin=PROJECT, end=PROJECT
        )

    def project(self, cpu, address, size, data):
        if self.calls == 0 and self.mutation is not None:
            for target, value in zip((RESIDENT, LIMIT_X, LIMIT_Y), self.mutation):
                cpu.mem_write(target & 0x1FFFFF, struct.pack("<h", short(value)))
        self.calls += 1


class CullingProjectionMachine(CullingMachine):
    def __init__(self, image):
        super().__init__(image)
        self.cpu.mem_map(SCRATCH, 4096)

    def boundary(self, cpu, address, size, data):
        if address != SCREEN:
            return super().boundary(cpu, address, size, data)
        arguments = tuple(
            signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(3)
        )
        self.events.append(
            (
                "screen",
                arguments,
                read(self, LIMIT_X, "<h")[0],
                read(self, LIMIT_Y, "<h")[0],
            )
        )
        self.probes += 1


def sample_points(position, resident):
    x, y, z = map(short, position)
    inner, outer = (1500, 3000) if short(resident) == 4 else (4000, 8000)
    offsets = [(0, 0, 0)]
    offsets += [
        (dx, dy, dz)
        for dy, dz, dx in itertools.product(
            (-inner, inner), (-4000, 4000), (-4000, 4000)
        )
    ]
    offsets += [
        (dx, dy, dz)
        for dz, dy, dx in itertools.product(
            (0, -8000, 8000), (-outer, 0, outer), (-8000, 0, 8000)
        )
    ]
    return [
        tuple(short(a + b) for a, b in zip((x, y, z), offset)) for offset in offsets
    ]


def screen_case(
    machines,
    *,
    resident=0,
    position=(0, 0, 0),
    limits=(400, 300),
    hit=None,
    sample=(0, 0, 123),
    results=None,
    mutation=None,
):
    if results is None:
        flat = [OUTSIDE] * 36
        if hit is not None:
            flat[hit] = sample
        results = [flat[index : index + 3] for index in range(0, 36, 3)]
    limits = tuple(map(short, limits))
    accepted = next(
        (
            index
            for index, point in enumerate(itertools.chain.from_iterable(results))
            if abs(short(point[0])) <= limits[0] and abs(short(point[1])) <= limits[1]
        ),
        None,
    )
    groups = 12 if accepted is None else accepted // 3 + 1
    initial = bytearray((i * 37 + 23) & 255 for i in range(1024))
    expected_scratch = initial.copy()
    for index, point in enumerate(sample_points(position, resident)):
        struct.pack_into("<3h", expected_scratch, index * 8, *point)
    inputs_expected = [
        bytes(expected_scratch[index * 24 : index * 24 + 24]) for index in range(groups)
    ]
    inner, outer = (1500, 3000) if short(resident) == 4 else (4000, 8000)
    struct.pack_into("<4h", expected_scratch, 0x12C, *limits, inner, outer)
    struct.pack_into(
        "<6h",
        expected_scratch,
        0x120,
        *(short(value) for point in results[groups - 1] for value in point[:2]),
    )
    expected = owned((), ((RESIDENT - 8, 20), (LIMIT_Y - 8, 24)))
    for address, value in (
        (RESIDENT, resident),
        (LIMIT_X, limits[0]),
        (LIMIT_Y, limits[1]),
    ):
        half(expected, address, value, machines)
    # Publish the guards too; half() above only publishes the selected fields.
    for machine in machines:
        for address, region in expected.items():
            machine.cpu.mem_write(address & 0x1FFFFF, bytes(region))
    if mutation is not None:
        for address, value in zip((RESIDENT, LIMIT_X, LIMIT_Y), mutation):
            half(expected, address, value)
    for machine in machines:
        machine.cpu.mem_write(SCRATCH, bytes(initial))
        machine.calls, machine.mutation = 0, mutation
        with projected_triangles(
            machine, SCREEN, results, code_ranges=RANGES
        ) as inputs:
            result = machine.checked_call(SCREEN, *position)
        if (
            result != int(accepted is not None)
            or inputs != inputs_expected
            or machine.calls != groups
        ):
            raise ValueError(
                f"map screen sample/batch/early-return mismatch: {position, resident, limits, hit}"
            )
        if bytes(machine.cpu.mem_read(SCRATCH, 1024)) != expected_scratch:
            raise ValueError(
                "map screen scratch layout, pads, cached limits or guards differ"
            )
    verify(machines, expected)


def check_screen(machines):
    cases = [dict(hit=hit) for hit in (*range(36), None)]
    for resident, position, hit in itertools.product(
        (0, 4, -1, 65540),
        ((-32768, 32767, -1), (65536, 65537, 65535), (2147483647, -2147483648, 32768)),
        (0, 8, 17, 26, 35, None),
    ):
        cases.append(dict(resident=resident, position=position, hit=hit))
    for limits, sample, hit in itertools.product(
        ((400, 300), (0, 0), (-1, 300), (400, -1), (32767, 32767), (65536, 65536)),
        (
            (400, 300, 0),
            (-400, -300, 65535),
            (401, 300, 1),
            (400, 301, 2),
            (0, 0, 0),
            (-32768, 0, 0),
            (32767, 32767, 0),
            (65536, 65536, 0),
        ),
        (0, 35),
    ):
        cases.append(dict(limits=limits, sample=sample, hit=hit))
    for resident, mutation, hit in itertools.product(
        (0, 4), ((4, -1, -1), (0, 32767, 32767)), (0, 17, 35, None)
    ):
        cases.append(
            dict(resident=resident, mutation=mutation, hit=hit, sample=(400, 300, 0))
        )
    rng = random.Random(SCREEN)
    for _ in range(70):
        cases.append(
            dict(
                resident=rng.randrange(-1, 6),
                position=tuple(
                    rng.randrange(-2147483648, 2147483648) for _ in range(3)
                ),
                limits=(rng.randrange(-1, 500), rng.randrange(-1, 400)),
                results=[
                    [
                        tuple(rng.randrange(-1024, 1024) for _ in range(3))
                        for _ in range(3)
                    ]
                    for _ in range(12)
                ],
            )
        )
    for options in cases:
        try:
            screen_case(machines, **options)
        except Exception as error:
            raise ValueError(f"map screen case failed: {options}") from error
    return len(cases)


def check_coupled(machines, math):
    count = 0
    for resident, accepted, vector in itertools.product(
        (0, 4), (0, 1), ((32768, 0, 0), (8192, 0, 0))
    ):
        results = [[(0, 0, 0) if accepted else OUTSIDE] * 3] * 2048
        with ExitStack() as stack:
            inputs = [
                stack.enter_context(
                    projected_triangles(machine, SCREEN, results, code_ranges=RANGES)
                )
                for machine in machines
            ]
            culling_case(
                machines,
                math,
                resident=resident,
                isolated=vector,
                camera=(0, 0, 0),
                depth=10000,
                windows=ALL_WINDOWS,
                replies=(accepted,),
            )
            for machine, received in zip(machines, inputs):
                if not machine.probes or len(received) != machine.probes * (
                    1 if accepted else 12
                ):
                    raise ValueError(
                        "coupled culling did not execute complete screen predicates"
                    )
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before map screen checks")
    count = check_screen([ScreenMachine(original), ScreenMachine(rebuilt)])
    coupled = check_coupled(
        [CullingProjectionMachine(original), CullingProjectionMachine(rebuilt)],
        ThinkingMachine(original),
    )
    print(
        f"Map screen: {count} sample/acceptance cases and {coupled} complete culling/screen handoffs pass retail and rebuilt"
    )


if __name__ == "__main__":
    main()
