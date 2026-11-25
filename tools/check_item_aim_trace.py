#!/usr/bin/env python3
"""Check item aiming traversal with owned height replies and real terrain cells.

Reuses the existing SDK normalization/GTE and terrain instruction fixtures.
Complete state, query order, ABI and original arithmetic traps are checked;
this does not establish rendered aiming or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, TERRAIN, TERRAIN_SCRATCH
from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, SQRT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_map_objects import number
from check_terrain_height import NORMAL, HeightMachine, cell, node
from check_terrain_probe import MISSING
from check_water_effects import peek

TRACE, CODE, HIT = 0x80052628, 0x801A0000, 0x800C62E0
POSITION, DIRECTION, NODE = 0x80140008, 0x80141008, 0x80142008
CURRENT = 0x8008E810

MAIN_SYMBOLS = {
    "TraceItemAim": TRACE,
    "ItemAimTracePosition": HIT,
    "TerrainCurrentNode": CURRENT,
    "CurrentTerrain": TERRAIN,
    "VectorNormalSS": NORMAL,
    "SquareRoot0": SQRT,
    "TerrainDefaultProbe": TERRAIN_SCRATCH,
    "GetTerrainHeight": 0x8002D960,
}


class AimDivisionTrap(Exception):
    pass


class AimMachine(ThinkingMachine):
    def __init__(
        self, image, code=None, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()
    ):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols = symbols
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.replies, self.mutations, self.normal_address = None, {}, None
        self.queries = []
        self.redirects = {}
        if code is not None:
            put(self, CODE, code)
            self.redirects[symbols["TraceItemAim"]] = CODE
        for address, contents, entries in sources:
            self.load_source(address, contents, entries)
            self.redirects.update(
                (entry, address + offset) for entry, offset in entries
            )
        for entry in self.redirects:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        height = self.redirects.get(
            symbols["GetTerrainHeight"], symbols["GetTerrainHeight"]
        )
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.height, begin=height, end=height)
        normal = symbols["VectorNormalSS"]
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=normal, end=normal + 0xF0
        )
        trace = self.redirects.get(symbols["TraceItemAim"], symbols["TraceItemAim"])
        self.traps = {trace + offset: offset for offset in (0x220, 0x2A4)}
        for address in self.traps:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.trap, begin=address, end=address
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def trap(self, cpu, address, size, data):
        raise AimDivisionTrap(self.traps[address])

    def normal(self, cpu, address, size, data):
        self.normal_address = address
        HeightMachine.normal(self, cpu, address, size, data)

    def height(self, cpu, address, size, data):
        args = tuple(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4))
        self.queries.append(
            (*args, read(self, self.symbols["TerrainCurrentNode"], "<I")[0])
        )
        if self.replies is None:
            return
        index = len(self.queries) - 1
        if index >= len(self.replies):
            raise ValueError("item aiming made an unexpected extra terrain query")
        reply = self.replies[index]
        for target, contents in self.mutations.get(index, ()):
            put(self, target, contents)
        put(self, NODE, struct.pack("<6h2H", *reply_node(reply)))
        if "current" in reply:
            put(
                self,
                self.symbols["TerrainCurrentNode"],
                struct.pack("<I", NODE if reply["current"] else 0),
            )
        cpu.reg_write(mips.UC_MIPS_REG_V0, reply.get("height", 0) & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def reply_node(reply):
    return node(
        bounds=reply.get("bounds", (-100, -100, 100, 100)),
        division=reply.get("division", 65535),
        material=reply.get("material", 0),
    )


def normalize(math, direction, count, symbols=MAIN_SYMBOLS):
    count = short(count)
    roots = []
    if count > 0:
        return direction[:3], count, roots
    put(math, DIRECTION, struct.pack("<4h", *direction))
    length = math.call(symbols["VectorNormalSS"], DIRECTION, DIRECTION + 16)
    roots.append(length & 0xFFFFFFFF)
    if math.call(symbols["SquareRoot0"], length) == 0:
        return None, count, roots
    step = tuple(value >> 4 for value in read(math, DIRECTION + 16, "<3h"))
    if count == 0:
        squared = sum(value * value for value in direction[:3]) & 0xFFFFFFFF
        roots.append(squared)
        count = short((math.call(symbols["SquareRoot0"], squared) & 0xFFFFFFFF) >> 8)
    else:
        count = 62
    return step, count, roots


def expected_trace(
    state, step, count, replies, position, mutations, symbols=MAIN_SYMBOLS
):
    queries = []
    if step is None or step[0] == step[2] == 0:
        return 0, queries, None
    patch(state, symbols["ItemAimTracePosition"], peek(state, position, 16))
    while True:
        point = list(
            struct.unpack("<3i", peek(state, symbols["ItemAimTracePosition"], 12))
        )
        queries.append((*point, 1, number(state, symbols["TerrainCurrentNode"], "<I")))
        index = len(queries) - 1
        if index >= len(replies):
            raise ValueError("expected aiming exhausted supplied terrain replies")
        reply = replies[index]
        for target, contents in mutations.get(index, ()):
            patch(state, target, contents)
        patch(state, NODE, struct.pack("<6h2H", *reply_node(reply)))
        if "current" in reply:
            word(state, symbols["TerrainCurrentNode"], NODE if reply["current"] else 0)
        point = list(
            struct.unpack("<3i", peek(state, symbols["ItemAimTracePosition"], 12))
        )
        if reply.get("height", 0) == MISSING:
            if number(state, symbols["TerrainCurrentNode"], "<I"):
                patch(
                    state,
                    symbols["ItemAimTracePosition"],
                    struct.pack("<3i", *(signed(p - d) for p, d in zip(point, step))),
                )
            return symbols["ItemAimTracePosition"], queries, None
        current = number(state, symbols["TerrainCurrentNode"], "<I")
        if not current:
            raise ValueError("successful supplied height must publish a terrain node")
        division = number(state, current + 14, "<h")
        advance = 1
        if not division:
            distances = []
            for axis, bounds_offset, trap in ((0, 4, 0x220), (2, 6, 0x2A4)):
                delta = step[axis]
                if not delta:
                    distances.append(32767)
                    continue
                boundary = number(
                    state, current + bounds_offset + (4 if delta > 0 else 0), "<h"
                )
                numerator = signed(boundary * 10 - point[axis])
                if numerator == -2147483648 and delta == -1:
                    return None, queries, trap
                quotient = abs(numerator) // abs(delta)
                distances.append(
                    -quotient if (numerator < 0) != (delta < 0) else quotient
                )
            advance = max(1, signed(min(distances) + 1))
        count = short(count - advance)
        point = [signed(p + signed(d * advance)) for p, d in zip(point, step)]
        patch(state, symbols["ItemAimTracePosition"], struct.pack("<3i", *point))
        if not division:
            distance = signed(point[1] - reply.get("height", 0))
            if signed(abs(distance)) >= 500:
                word(state, symbols["TerrainCurrentNode"], 0)
        if count <= 0:
            return 0, queries, None


def supplied_case(
    machines,
    math,
    direction=(128, 0, 0),
    count=1,
    position=(0, -1, 0),
    replies=({"current": True},),
    mutations=(),
    alias=False,
    symbols=MAIN_SYMBOLS,
):
    mutations = dict(mutations)
    source = symbols["ItemAimTracePosition"] if alias else POSITION
    state = owned(
        (),
        (
            (symbols["ItemAimTracePosition"] - 8, 32),
            (POSITION - 8, 32),
            (DIRECTION - 8, 24),
            (NODE - 8, 32),
            (symbols["TerrainCurrentNode"] - 8, 20),
        ),
    )
    patch(state, source, struct.pack("<4i", *position, 0x12345678))
    patch(state, DIRECTION, struct.pack("<4h", *direction, -1234))
    word(state, symbols["TerrainCurrentNode"], NODE)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.replies, machine.mutations = replies, mutations
        machine.queries.clear()
        machine.normal_address = None
    try:
        step, remaining, roots = normalize(math, (*direction, -1234), count, symbols)
    except unicorn.UcError as error:
        if error.errno != unicorn.UC_ERR_EXCEPTION:
            raise
        squares = [value * value for value in direction]
        fault = symbols["VectorNormalSS"] + (
            0x50 if sum(squares[:2]) > 0x7FFFFFFF else 0x54
        )
        for machine in machines:
            try:
                machine.checked_call(symbols["TraceItemAim"], source, DIRECTION, count)
            except unicorn.UcError as actual:
                if (
                    actual.errno != unicorn.UC_ERR_EXCEPTION
                    or machine.normal_address != fault
                ):
                    raise ValueError("wrong normalization overflow trap") from actual
            else:
                raise ValueError("normalization overflow no longer traps")
            if machine.queries or machine.sqrt_inputs:
                raise ValueError("overflow issued a terrain or square-root call")
        verify(machines, state)
        return
    result, queries, trap = expected_trace(
        state, step, remaining, replies, source, mutations, symbols
    )
    for machine in machines:
        try:
            actual = (
                machine.checked_call(symbols["TraceItemAim"], source, DIRECTION, count)
                & 0xFFFFFFFF
            )
        except AimDivisionTrap as failure:
            if failure.args != (trap,):
                raise ValueError("wrong aiming division trap") from failure
        else:
            if trap is not None or actual != result:
                raise ValueError(
                    f"wrong aiming return: {actual:#x}, expected {result}, trap {trap}"
                )
        if machine.queries != queries or machine.sqrt_inputs != roots:
            raise ValueError(f"aiming calls differ: {machine.queries} != {queries}")
    verify(machines, state)


def supplied_checks(machines, math, symbols=MAIN_SYMBOLS):
    cases = []
    for direction, count in itertools.product(
        (
            (0, 0, 0),
            (0, 4096, 0),
            (1, 0, 0),
            (127, -100, -127),
            (128, 0, 128),
            (-300, 700, 800),
            (32767, 0, -32768),
            (-32768, -32768, 0),
            (-32768, 32767, -32768),
        ),
        (-32768, -1, 0, 1, 2, 62, 0x10000, 0x10001),
    ):
        cases.append(
            dict(direction=direction, count=count, replies=({"current": True},) * 256)
        )
    for direction, current, first, alias in itertools.product(
        ((1, 2, 3), (-32768, 32767, -32768)),
        (False, True),
        (False, True),
        (False, True),
    ):
        replies = [] if first else [{"current": True}]
        replies.append(dict(height=MISSING, current=current))
        cases.append(dict(direction=direction, count=3, replies=replies, alias=alias))
    for direction, position, bounds in itertools.product(
        (
            (100, 10, 0),
            (-100, -10, 0),
            (0, 10, 100),
            (0, -10, -100),
            (1, 0, 1),
            (100, -200, -100),
        ),
        ((0, -1, 0), (1001, -1, -1001), (2147483647, -2147483648, -2147483648)),
        (
            (-100, -100, 100, 100),
            (-32768, -32768, 32767, 32767),
            (100, 100, -100, -100),
        ),
    ):
        cases.append(
            dict(
                direction=direction,
                position=position,
                replies=[
                    dict(current=True, division=0, bounds=bounds),
                    dict(height=MISSING),
                ],
            )
        )
    for y, height, material in itertools.product(
        (-2147483648, -500, -499, 499, 500), (0, 1), (0, 0x200, 0x300)
    ):
        cases.append(
            dict(
                position=(0, y, 0),
                replies=[
                    dict(current=True, division=0, height=height, material=material)
                ],
            )
        )
    for direction, position in (
        ((-1, 0, 0), (-2147483648, 0, 0)),
        ((0, 0, -1), (0, 0, -2147483648)),
    ):
        cases.append(
            dict(
                direction=direction,
                position=position,
                replies=[dict(current=True, division=0, bounds=(0, 0, 0, 0))],
            )
        )
    cases.extend(
        (
            dict(
                replies=[dict(current=True)],
                mutations={
                    0: [
                        (
                            symbols["ItemAimTracePosition"],
                            struct.pack("<4i", -100, 499, 300, -456),
                        )
                    ]
                },
            ),
            dict(
                count=3,
                replies=[
                    dict(current=True, division=0, bounds=(0, 0, 10, 10)),
                    dict(height=MISSING),
                ],
                mutations={0: [(DIRECTION, struct.pack("<4h", 300, 400, 500, 600))]},
            ),
            dict(
                direction=(300, 0, 0),
                count=0,
                replies=[dict(current=True)],
                mutations={0: [(POSITION, bytes(16))]},
            ),
        )
    )
    for settings in cases:
        try:
            supplied_case(machines, math, symbols=symbols, **settings)
        except Exception as error:
            raise ValueError(f"item aim case failed: {settings}") from error
    return len(cases)


def map_checks(machines, symbols=MAIN_SYMBOLS):
    cases = 0
    for direction, count, material, y in itertools.product(
        ((128, 0, 0), (-128, 0, 128), (127, 1, 0), (0, -100, 0)),
        (-1, 0, 1, 2, 62),
        (0, 0x200, 0x300),
        (-1, 1),
    ):
        cell(
            machines,
            [node(material=material)],
            terrain_address=symbols["CurrentTerrain"],
            default_probe=symbols["TerrainDefaultProbe"],
        )
        observed = []
        for machine in machines:
            machine.replies = None
            machine.queries.clear()
            put(machine, symbols["ItemAimTracePosition"] - 8, bytes([0x69] * 32))
            put(machine, POSITION, struct.pack("<4i", 0, y, 0, -987))
            put(machine, DIRECTION, struct.pack("<4h", *direction, 1234))
            result = machine.checked_call(
                symbols["TraceItemAim"], POSITION, DIRECTION, count
            )
            observed.append(
                (
                    result,
                    get(machine, symbols["ItemAimTracePosition"] - 8, 32),
                    get(machine, symbols["CurrentTerrain"], 28),
                    get(machine, MAP, 0x400),
                    get(machine, POSITION, 16),
                    get(machine, DIRECTION, 8),
                    machine.queries[:],
                    machine.sqrt_inputs[:],
                )
            )
        if observed[1:] != [observed[0]] * 2:
            raise ValueError(
                f"real-cell item trace differs: {direction, count, material, y}"
            )
        cases += 1
    return cases


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before item aim checks")
    code = compile_fixture(ROOT / "src/game.exe/item_aim_trace.c", CODE)
    machines = [AimMachine(original), AimMachine(rebuilt), AimMachine(original, code)]
    print(
        f"Item aim: {supplied_checks(machines, HeightMachine(original))} supplied cases pass retail/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Item aim: {map_checks(machines)} real-cell cases pass retail/rebuilt/independent C",
        flush=True,
    )


if __name__ == "__main__":
    main()
