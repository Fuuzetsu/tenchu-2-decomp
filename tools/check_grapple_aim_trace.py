#!/usr/bin/env python3
"""Check grapple targeting against retail and owned terrain replies.

Reuses item aiming's normalization/GTE, terrain-cell, dispatcher and ABI fixtures.
Carried aiming uses real terrain and both traces; posed attachment points and
final sprite submissions are supplied. This does not establish ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP
from check_actor_setup import read
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
import check_item_update as update
from check_item_aim_trace import (
    CODE,
    DIRECTION,
    MAIN_SYMBOLS as AIM_SYMBOLS,
    NODE,
    POSITION,
    AimMachine,
    normalize,
)
from check_map_models import owned
from check_map_objects import number
from check_sprite_spawns import half
from check_terrain_height import GP_EXTERNS as HEIGHT_GP, HeightMachine, cell, node
from check_terrain_probe import MISSING
from check_trial_surfaces import extend_region
from check_water_effects import peek

TRACE, HIT, MATERIAL, ATTACHMENT = 0x8005BED0, 0x800C62F0, 0x8008E814, 0x80143008
MAIN_SYMBOLS = {
    **update.MAIN_SYMBOLS,
    **AIM_SYMBOLS,
    "TraceGrappleAim": TRACE,
    "GrappleAimTracePosition": HIT,
    "TerrainMaterial": MATERIAL,
}


def terrain_node(reply):
    return node(
        y=reply.get("y", 0),
        dy=reply.get("dy", 0),
        bounds=reply.get("bounds", (-100, -100, 100, 100)),
        material=reply.get("node_material", reply.get("material", 0)),
        division=reply.get("division", 65535),
    )


class GrappleMachine(AimMachine):
    def __init__(
        self, image, code=None, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()
    ):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        if code is not None:
            put(self, CODE, code)
            trace = symbols["TraceGrappleAim"]
            self.redirects[trace] = CODE
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=trace, end=trace
            )

    def height(self, cpu, address, size, data):
        args = tuple(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4))
        current = self.symbols["TerrainCurrentNode"]
        self.queries.append((*args, read(self, current, "<I")[0]))
        if self.replies is None:
            return
        index = len(self.queries) - 1
        if index >= len(self.replies):
            raise ValueError("grapple made an unexpected extra terrain query")
        reply = self.replies[index]
        for target, contents in self.mutations.get(index, ()):
            put(self, target, contents)
        put(self, NODE, struct.pack("<6h2H", *terrain_node(reply)))
        put(
            self,
            self.symbols["TerrainMaterial"],
            struct.pack("<H", reply.get("material", 0)),
        )
        put(self, current, struct.pack("<I", NODE if reply.get("current", True) else 0))
        cpu.reg_write(mips.UC_MIPS_REG_V0, reply.get("height", 0) & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def expected_trace(
    state,
    step,
    count,
    replies,
    source,
    attachment,
    mutations,
    symbols=MAIN_SYMBOLS,
    material_mask=0xF00,
):
    hit, current = symbols["GrappleAimTracePosition"], symbols["TerrainCurrentNode"]
    material_address = symbols["TerrainMaterial"]
    queries = []
    if step is None:
        return 0, queries
    patch(state, hit, peek(state, source, 16))
    if step[0] == step[2] == 0:
        return 0, queries
    previous_height = number(state, hit + 4, "<i")
    attachment_y = number(state, attachment + 4, "<i")
    previous_material = 0

    def query(lower=False):
        point = struct.unpack("<3i", peek(state, hit, 12))
        queries.append(
            (
                point[0],
                signed(point[1] - (1000 if lower else 0)),
                point[2],
                2,
                number(state, current, "<I"),
            )
        )
        index = len(queries) - 1
        if index >= len(replies):
            raise ValueError("expected grapple exhausted supplied terrain replies")
        reply = replies[index]
        for target, contents in mutations.get(index, ()):
            patch(state, target, contents)
        patch(state, NODE, struct.pack("<6h2H", *terrain_node(reply)))
        half(state, material_address, reply.get("material", 0))
        word(state, current, NODE if reply.get("current", True) else 0)
        return reply.get("height", 0)

    while True:
        height = query()
        if height == MISSING:
            if number(state, material_address, "<H") & 0xF00 == 0x100:
                return 0, queries
            height = query(True)
            if height == MISSING:
                return 0, queries
        material = number(state, material_address, "<H")
        if (previous_material, material & 0x3000) in (
            (0x1000, 0x3000),
            (0x2000, 0x1000),
            (0x3000, 0x1000),
            (0x3000, 0x2000),
        ):
            return 0, queries
        steep = False
        node_address = number(state, current, "<I")
        if node_address:
            axis = number(state, node_address + 12, "<H") & 0xC000
            if axis in (0x8000, 0xC000):
                low = 4 if axis == 0x8000 else 6
                width = number(state, node_address + low + 4, "<h") - number(
                    state, node_address + low, "<h"
                )
                steep = width < number(state, node_address + 2, "<h")
        point = struct.unpack("<3i", peek(state, hit, 12))
        if (
            not steep
            and height < signed(point[1] + 1000)
            and height < signed(attachment_y - 1000)
            and height < signed(previous_height - 256)
        ):
            if material & material_mask:
                return 0, queries
            patch(
                state,
                hit,
                struct.pack(
                    "<3i",
                    signed(point[0] - (step[0] >> 1)),
                    signed(height + 30),
                    signed(point[2] - (step[2] >> 1)),
                ),
            )
            return hit, queries
        previous_height, previous_material = height, material & 0x3000
        patch(
            state,
            hit,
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
    symbols=MAIN_SYMBOLS,
    material_mask=0xF00,
):
    hit, current = symbols["GrappleAimTracePosition"], symbols["TerrainCurrentNode"]
    trace = symbols["TraceGrappleAim"]
    changes = dict(mutations)
    source = hit if alias else POSITION
    attachment = hit if attachment_alias else ATTACHMENT
    state = owned(
        (),
        (
            (hit - 8, 32),
            (POSITION - 8, 32),
            (DIRECTION - 8, 24),
            (NODE - 8, 32),
            (current - 8, 24),
            (ATTACHMENT - 8, 32),
        ),
    )
    patch(state, ATTACHMENT, struct.pack("<4i", 11, attachment_y, 13, 17))
    patch(state, source, struct.pack("<4i", *position, 0x12345678))
    patch(state, DIRECTION, struct.pack("<4h", *direction, -1234))
    word(state, current, NODE)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.replies, machine.mutations = replies, changes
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
                machine.checked_call(trace, source, attachment, DIRECTION, count)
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
        state,
        step,
        remaining,
        replies,
        source,
        attachment,
        changes,
        symbols,
        material_mask,
    )
    for machine in machines:
        actual = (
            machine.checked_call(trace, source, attachment, DIRECTION, count)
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


def supplied_checks(machines, math, symbols=MAIN_SYMBOLS, material_mask=0xF00):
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
        (*range(0, 0x1000, 0x100), 0x1100), (MISSING, -300, 0), (False, True)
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
        range(0, 0x1000, 0x100),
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
                mutations={
                    0: [
                        (
                            symbols["GrappleAimTracePosition"],
                            struct.pack("<4i", 100, 0, -100, 73),
                        )
                    ]
                },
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
            supplied_case(
                machines, math, symbols=symbols, material_mask=material_mask, **settings
            )
        except Exception as error:
            raise ValueError(f"grapple aim failed: {settings}") from error
    return len(cases)


def map_checks(machines, symbols=MAIN_SYMBOLS):
    cases = 0
    for direction, count, material, y in itertools.product(
        ((128, -128, 0), (-128, 0, 128), (127, 1, 0), (0, -100, 0)),
        (-1, 0, 1, 2, 62),
        range(0, 0x1000, 0x100),
        (-1, 1500),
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
            put(machine, symbols["GrappleAimTracePosition"] - 8, bytes([0x69] * 32))
            put(machine, POSITION, struct.pack("<4i", 0, y, 0, -987))
            put(machine, ATTACHMENT, struct.pack("<4i", 0, 2000, 0, -991))
            put(machine, DIRECTION, struct.pack("<4h", *direction, 1234))
            result = machine.checked_call(
                symbols["TraceGrappleAim"], POSITION, ATTACHMENT, DIRECTION, count
            )
            observed.append(
                (
                    result,
                    get(machine, symbols["GrappleAimTracePosition"] - 8, 32),
                    get(machine, symbols["CurrentTerrain"], 28),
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


class TargetingMachine(update.UpdateMachine):
    """Execute both targeting routines from the real item dispatcher."""

    def __init__(self, image, *, symbols=MAIN_SYMBOLS, **options):
        super().__init__(image, symbols=symbols, **options)
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.queries = []
        height = self.redirects.get(
            symbols["GetTerrainHeight"], symbols["GetTerrainHeight"]
        )
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.height, begin=height, end=height)

    def boundary(self, cpu, address, size, data):
        canonical = self.canonical.get(address, address)
        if canonical in (update.TRACE, update.GRAPPLE):
            args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
            if canonical == update.TRACE:
                self.emit(
                    (
                        "trace",
                        read(self, args[0], "<4i"),
                        read(self, args[1], "<4h"),
                        short(args[2]),
                    )
                )
            else:
                self.emit(
                    (
                        "grapple",
                        read(self, args[0], "<4i"),
                        read(self, args[1], "<4i"),
                        read(self, args[2], "<4h"),
                        short(args[3]),
                    )
                )
            return
        super().boundary(cpu, address, size, data)

    def height(self, cpu, address, size, data):
        args = tuple(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4))
        self.queries.append(
            (*args, read(self, self.symbols["TerrainCurrentNode"], "<I")[0])
        )


def dispatch_checks(
    machines, symbols=MAIN_SYMBOLS, *, campaign=True, material_mask=0xF00
):
    operations = 0
    for material, attachment_y, attachment_x, selected in itertools.product(
        range(0, 0x1000, 0x100), (500, 501, 2000), (0, 2000), (0, 1)
    ):
        state = update.setup(
            machines,
            symbols=symbols,
            campaign=campaign,
            held=False,
            handlers=(),
            selected=selected,
            origin=(attachment_x, attachment_y, 0, 43),
        )
        for address, size in (
            (symbols["CurrentTerrain"] - 8, 44),
            (symbols["TerrainDefaultProbe"] - 8, 32),
            (symbols["ItemAimTracePosition"] - 8, 32),
            (symbols["GrappleAimTracePosition"] - 8, 32),
            (MAP - 8, 0x410),
        ):
            extend_region(machines, state, address, size)
        cell(
            machines,
            [
                node(bounds=(-100, -100, 50, 100)),
                node(y=-50, bounds=(50, -100, 1000, 100), material=material),
            ],
            terrain_address=symbols["CurrentTerrain"],
            default_probe=symbols["TerrainDefaultProbe"],
        )
        ticks = 17
        for camera in (20, 20, 6, 0, 20):
            ticks = signed(ticks + 1) if camera == 20 else ticks if camera == 6 else 0
            observed = []
            for machine in machines:
                put(machine, symbols["CameraMode"], struct.pack("<i", camera))
                machine.events.clear()
                machine.queries.clear()
                machine.checked_call(symbols["UpdateItems"])
                observed.append(
                    (
                        machine.events[:],
                        machine.queries[:],
                        machine.sqrt_inputs[:],
                        tuple(
                            (base, get(machine, base, len(contents)))
                            for base, contents in state.items()
                        ),
                    )
                )
                if read(machine, symbols["ItemAimTicks"], "<i")[0] != ticks:
                    raise ValueError("carried targeting changed aim tick transitions")
                overlays = [event for event in machine.events if event[0] == "overlay"]
                if camera != 20:
                    if overlays or machine.queries:
                        raise ValueError(
                            "inactive aiming issued terrain queries/drawing"
                        )
                    continue
                valid = (
                    (material & material_mask) == 0
                    and attachment_y > 500
                    and not attachment_x
                )
                color = 0xFFFFFF if selected or valid else 0x404040
                if len(overlays) != 1 or overlays[0][2] != color:
                    raise ValueError(
                        f"wrong grapple feedback: {material:#x}, {attachment_y}, {attachment_x}, {selected}, {overlays}"
                    )
                if not selected:
                    if valid:
                        if read(machine, symbols["ItemAimPosition"], "<3i") != (
                            384,
                            -470,
                            0,
                        ):
                            raise ValueError("accepted ledge anchor changed")
                    elif read(machine, symbols["ItemAim"] + 12, "<i")[0] != -1:
                        raise ValueError("rejected grapple retained a usable aim")
            if observed[1:] != [observed[0]] * (len(observed) - 1):
                raise ValueError(
                    f"carried targeting differs: {material:#x}, {attachment_y}, {attachment_x}, {selected}, {camera}"
                )
            operations += 1
    return operations


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before grapple aim checks")
    code = compile_fixture(ROOT / "src/game.exe/grapple_aim_trace.c", CODE)
    machines = [
        GrappleMachine(original),
        GrappleMachine(rebuilt),
        GrappleMachine(original, code),
    ]
    print(
        f"Grapple aim: {supplied_checks(machines, HeightMachine(original))} supplied cases pass retail/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Grapple aim: {map_checks(machines)} real-cell cases pass retail/rebuilt/independent C",
        flush=True,
    )
    sources = []
    for index, (name, source, gp) in enumerate(
        (
            ("UpdateItems", "item_update", update.GP),
            ("TraceItemAim", "item_aim_trace", ()),
            ("TraceGrappleAim", "grapple_aim_trace", ()),
            ("GetTerrainHeight", "terrain_height", HEIGHT_GP),
        )
    ):
        address = 0x81000000 + index * 0x10000
        code = compile_fixture(ROOT / f"src/game.exe/{source}.c", address, gp)
        sources.append((address, code, [(MAIN_SYMBOLS[name], 0)]))
    machines = [
        TargetingMachine(original),
        TargetingMachine(rebuilt),
        TargetingMachine(original, sources=sources),
    ]
    print(
        f"Grapple aim: {dispatch_checks(machines)} real-terrain dispatcher operations pass retail/rebuilt/independent C",
        flush=True,
    )


if __name__ == "__main__":
    main()
