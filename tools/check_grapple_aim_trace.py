#!/usr/bin/env python3
"""Check the grapple-targeting draft against retail and owned terrain replies.

Reuses item aiming's normalization/GTE, terrain-cell and ABI fixtures. This
checks the complete targeting algorithm, not grapple travel or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, TERRAIN
from check_actor_setup import read
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_item_aim_trace import (
    CODE,
    CURRENT,
    DIRECTION,
    NODE,
    POSITION,
    AimMachine,
    normalize,
)
from check_map_models import owned
from check_map_objects import number
from check_sprite_spawns import half
from check_terrain_height import HeightMachine, cell, node
from check_terrain_probe import MISSING
from check_water_effects import peek

TRACE, HIT, MATERIAL, ATTACHMENT = 0x8005BED0, 0x800C62F0, 0x8008E814, 0x80143008


def terrain_node(reply):
    return node(
        y=reply.get("y", 0),
        dy=reply.get("dy", 0),
        bounds=reply.get("bounds", (-100, -100, 100, 100)),
        material=reply.get("node_material", reply.get("material", 0)),
        division=reply.get("division", 65535),
    )


class GrappleMachine(AimMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        if code is not None:
            put(self, CODE, code)
            self.redirects[TRACE] = CODE
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=TRACE, end=TRACE
            )

    def height(self, cpu, address, size, data):
        args = tuple(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4))
        self.queries.append((*args, read(self, CURRENT, "<I")[0]))
        if self.replies is None:
            return
        index = len(self.queries) - 1
        if index >= len(self.replies):
            raise ValueError("grapple made an unexpected extra terrain query")
        reply = self.replies[index]
        for target, contents in self.mutations.get(index, ()):
            put(self, target, contents)
        put(self, NODE, struct.pack("<6h2H", *terrain_node(reply)))
        put(self, MATERIAL, struct.pack("<H", reply.get("material", 0)))
        put(self, CURRENT, struct.pack("<I", NODE if reply.get("current", True) else 0))
        cpu.reg_write(mips.UC_MIPS_REG_V0, reply.get("height", 0) & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def expected_trace(state, step, count, replies, source, attachment, mutations):
    queries = []
    if step is None:
        return 0, queries
    patch(state, HIT, peek(state, source, 16))
    if step[0] == step[2] == 0:
        return 0, queries
    previous_height = number(state, HIT + 4, "<i")
    attachment_y = number(state, attachment + 4, "<i")
    previous_material = 0

    def query(lower=False):
        point = struct.unpack("<3i", peek(state, HIT, 12))
        queries.append(
            (
                point[0],
                signed(point[1] - (1000 if lower else 0)),
                point[2],
                2,
                number(state, CURRENT, "<I"),
            )
        )
        index = len(queries) - 1
        if index >= len(replies):
            raise ValueError("expected grapple exhausted supplied terrain replies")
        reply = replies[index]
        for target, contents in mutations.get(index, ()):
            patch(state, target, contents)
        patch(state, NODE, struct.pack("<6h2H", *terrain_node(reply)))
        half(state, MATERIAL, reply.get("material", 0))
        word(state, CURRENT, NODE if reply.get("current", True) else 0)
        return reply.get("height", 0)

    while True:
        height = query()
        if height == MISSING:
            if number(state, MATERIAL, "<H") & 0xF00 == 0x100:
                return 0, queries
            height = query(True)
            if height == MISSING:
                return 0, queries
        material = number(state, MATERIAL, "<H")
        if (previous_material, material & 0x3000) in (
            (0x1000, 0x3000),
            (0x2000, 0x1000),
            (0x3000, 0x1000),
            (0x3000, 0x2000),
        ):
            return 0, queries
        steep = False
        current = number(state, CURRENT, "<I")
        if current:
            axis = number(state, current + 12, "<H") & 0xC000
            if axis in (0x8000, 0xC000):
                low = 4 if axis == 0x8000 else 6
                width = number(state, current + low + 4, "<h") - number(
                    state, current + low, "<h"
                )
                steep = width < number(state, current + 2, "<h")
        point = struct.unpack("<3i", peek(state, HIT, 12))
        if (
            not steep
            and height < signed(point[1] + 1000)
            and height < signed(attachment_y - 1000)
            and height < signed(previous_height - 256)
        ):
            if material & 0xF00:
                return 0, queries
            patch(
                state,
                HIT,
                struct.pack(
                    "<3i",
                    signed(point[0] - (step[0] >> 1)),
                    signed(height + 30),
                    signed(point[2] - (step[2] >> 1)),
                ),
            )
            return HIT, queries
        previous_height, previous_material = height, material & 0x3000
        patch(
            state,
            HIT,
            struct.pack("<3i", *(signed(p + d) for p, d in zip(point, step))),
        )
        old_count, count = count, short(count - 1)
        if old_count <= 0:
            return 0, queries


def supplied_case(
    machines,
    math,
    *,
    direction=(100, 0, -100),
    count=1,
    position=(0, 0, 0),
    attachment_y=5000,
    replies=({}, {}),
    mutations=(),
    alias=False,
    attachment_alias=False,
):
    changes = dict(mutations)
    source = HIT if alias else POSITION
    attachment = HIT if attachment_alias else ATTACHMENT
    state = owned(
        (),
        (
            (HIT - 8, 32),
            (POSITION - 8, 32),
            (DIRECTION - 8, 24),
            (NODE - 8, 32),
            (CURRENT - 8, 24),
            (ATTACHMENT - 8, 32),
        ),
    )
    patch(state, ATTACHMENT, struct.pack("<4i", 11, attachment_y, 13, 17))
    patch(state, source, struct.pack("<4i", *position, 0x12345678))
    patch(state, DIRECTION, struct.pack("<4h", *direction, -1234))
    word(state, CURRENT, NODE)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.replies, machine.mutations = replies, changes
        machine.queries.clear()
        machine.normal_address = None
    try:
        step, remaining, roots = normalize(math, (*direction, -1234), count)
    except unicorn.UcError as error:
        if error.errno != unicorn.UC_ERR_EXCEPTION:
            raise
        squares = [value * value for value in direction]
        fault = 0x8006FE70 if sum(squares[:2]) > 0x7FFFFFFF else 0x8006FE74
        for machine in machines:
            try:
                machine.checked_call(TRACE, source, attachment, DIRECTION, count)
            except unicorn.UcError as actual:
                if (
                    actual.errno != unicorn.UC_ERR_EXCEPTION
                    or machine.normal_address != fault
                ):
                    raise ValueError("wrong grapple normalization trap") from actual
            else:
                raise ValueError("grapple normalization overflow no longer traps")
            if machine.queries or machine.sqrt_inputs:
                raise ValueError("normalization overflow issued later calls")
        verify(machines, state)
        return
    if short(count) < 0:
        remaining = 46
    result, queries = expected_trace(
        state, step, remaining, replies, source, attachment, changes
    )
    for machine in machines:
        actual = (
            machine.checked_call(TRACE, source, attachment, DIRECTION, count)
            & 0xFFFFFFFF
        )
        if (
            actual != result
            or machine.queries != queries
            or machine.sqrt_inputs != roots
        ):
            raise ValueError(
                f"grapple result/calls differ: {actual:#x}, {result:#x}; {machine.queries} != {queries}"
            )
    verify(machines, state)


def supplied_checks(machines, math):
    cases = []
    for direction, count in itertools.product(
        (
            (0, 0, 0),
            (0, 4096, 0),
            (1, 0, 0),
            (127, -100, -127),
            (-300, 700, 800),
            (32767, 0, -32768),
            (-32768, -32768, 0),
            (-32768, 32767, -32768),
        ),
        (-32768, -1, 0, 1, 2, 62, 0x10000, 0x10001),
    ):
        cases.append(dict(direction=direction, count=count, replies=({},) * 256))
    for first, last in itertools.product((0, 0x1000, 0x2000, 0x3000), repeat=2):
        cases.append(
            dict(replies=[dict(material=first), dict(material=last, height=-300)])
        )
    for material, retry, current in itertools.product(
        (0, 0x100, 0x200, 0x300, 0x400, 0x1100), (MISSING, -300, 0), (False, True)
    ):
        cases.append(
            dict(
                count=1,
                replies=[
                    dict(height=MISSING, material=material, current=current),
                    dict(height=retry),
                    {},
                ],
            )
        )
    for height, position_y, attachment_y in itertools.product(
        (-1001, -1000, -999, -257, -256, -255, 0, 999, 1000),
        (-1000, 0, 1000),
        (0, 1000, 5000),
    ):
        cases.append(
            dict(
                position=(0, position_y, 0),
                attachment_y=attachment_y,
                replies=[dict(height=height)] * 2,
            )
        )
    for material, dy, bounds, current in itertools.product(
        (0, 0x4000, 0x8000, 0xC000),
        (-32768, 199, 200, 201, 32767),
        ((-100, -100, 100, 100), (100, 100, -100, -100)),
        (False, True),
    ):
        cases.append(
            dict(
                replies=[
                    dict(
                        height=-300,
                        node_material=material,
                        dy=dy,
                        bounds=bounds,
                        current=current,
                    )
                ]
                * 2
            )
        )
    for material, step, alias, attachment_alias in itertools.product(
        (0, 0x100, 0x200, 0x300),
        ((1, 0, -1), (-32768, 32767, -32768)),
        (False, True),
        (False, True),
    ):
        cases.append(
            dict(
                direction=step,
                alias=alias,
                attachment_alias=attachment_alias,
                replies=[dict(height=-2000, material=material)] * 2,
            )
        )
    cases.extend(
        (
            dict(
                position=(2147483647, 2147483647, -2147483648),
                replies=[dict(height=-2147483647)] * 2,
            ),
            dict(attachment_y=-2147483648, replies=[dict(height=-300)] * 2),
            dict(replies=[{}, dict(height=-257)]),
            dict(replies=[{}, dict(height=-256)]),
            dict(
                replies=[dict(height=MISSING), dict(height=-300)],
                mutations={0: [(HIT, struct.pack("<4i", 100, 0, -100, 73))]},
            ),
            dict(
                replies=[dict(height=-300)],
                mutations={
                    0: [
                        (ATTACHMENT + 4, struct.pack("<i", -5000)),
                        (DIRECTION, struct.pack("<4h", 1, 2, 3, 4)),
                    ]
                },
            ),
        )
    )
    for settings in cases:
        try:
            supplied_case(machines, math, **settings)
        except Exception as error:
            raise ValueError(f"grapple aim failed: {settings}") from error
    return len(cases)


def map_checks(machines):
    cases = 0
    for direction, count, material, y in itertools.product(
        ((128, -128, 0), (-128, 0, 128), (127, 1, 0), (0, -100, 0)),
        (-1, 0, 1, 2, 62),
        (0, 0x100, 0x200, 0x300),
        (-1, 1500),
    ):
        cell(machines, [node(material=material)])
        observed = []
        for machine in machines:
            machine.replies = None
            machine.queries.clear()
            put(machine, HIT - 8, bytes([0x69] * 32))
            put(machine, POSITION, struct.pack("<4i", 0, y, 0, -987))
            put(machine, ATTACHMENT, struct.pack("<4i", 0, 2000, 0, -991))
            put(machine, DIRECTION, struct.pack("<4h", *direction, 1234))
            result = machine.checked_call(TRACE, POSITION, ATTACHMENT, DIRECTION, count)
            observed.append(
                (
                    result,
                    get(machine, HIT - 8, 32),
                    get(machine, TERRAIN, 28),
                    get(machine, MAP, 0x400),
                    get(machine, POSITION, 16),
                    get(machine, ATTACHMENT, 16),
                    get(machine, DIRECTION, 8),
                    machine.queries[:],
                    machine.sqrt_inputs[:],
                )
            )
        if observed[1:] != [observed[0]] * 2:
            raise ValueError(
                f"real-cell grapple aim differs: {direction, count, material, y}"
            )
        cases += 1
    return cases


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before grapple aim checks")
    code = compile_fixture(ROOT / "nonmatching/game.exe/grapple_aim_trace.c", CODE)
    machines = [
        GrappleMachine(original),
        GrappleMachine(rebuilt),
        GrappleMachine(original, code),
    ]
    print(
        f"Grapple aim: {supplied_checks(machines, HeightMachine(original))} supplied cases pass retail/rebuilt/independent draft",
        flush=True,
    )
    print(
        f"Grapple aim: {map_checks(machines)} real-cell cases pass retail/rebuilt/independent draft",
        flush=True,
    )


if __name__ == "__main__":
    main()
