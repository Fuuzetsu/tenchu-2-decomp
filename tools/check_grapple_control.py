#!/usr/bin/env python3
"""Check grapple travel and rope construction with owned state and SDK math.

World points, projection, final line/model submission, impact particles and
sound are explicit boundaries. Pool removal, normalization, square root, clamps
and the complete rope helpers execute. This is not ordinary-play or pixel proof.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_effect_geometry import LINE_SUBMIT
from check_effect_pool import MEMSET, patch, run, verify, word
from check_fragment_effects import MATH_INPUT, NORMAL
from check_geometry import ROOT, SQRT, short, signed
from check_graphics import get, put
from check_grapple_launch import (
    ACTIVE,
    AIM_POSITION,
    AIM_TICKS,
    COUNT,
    GP,
    GRAPPLE_POSITION,
    LAUNCH,
    TICKS,
    ExpectedGrapple,
    GrappleMachine,
    GrappleMath,
    prepare as launch_state,
)
from check_item_motion import DRAW
from check_item_pool import (
    ACTOR,
    CURSOR,
    LIST,
    POOL,
    POSITION,
    RESET,
    SLOTS,
    WORLD_RESULT,
)
from check_grapple_launch import MAIN_SYMBOLS as GRAPPLE_SYMBOLS
from check_trial_surfaces import extend_region
from check_map_object_contacts import PLAYER
from check_model_draw import ROT_TRANS_PERS
from check_pickup_control import ACTOR_B
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

CONTROL, ROPE, TRAIL = 0x80054810, 0x80054D14, 0x80054EA8
TRANSFORM, IMPACT, POINTS, PULL = 0x8003D588, 0x80041AE4, 0x800C6768, 0x800C6A10
CODE, ROPE_CODE, LAUNCH_CODE = 0x801A0000, 0x801B0000, 0x801C0000

DRAFT = 0x810F0000
MAIN_SYMBOLS = {
    **GRAPPLE_SYMBOLS,
    "ControlGrapple": CONTROL,
    "DrawGrappleRope": ROPE,
    "UpdateGrappleTrail": TRAIL,
    "SetEffectTransform": TRANSFORM,
    "SpawnImpactParticles": IMPACT,
    "GrapplePoints": POINTS,
    "GrapplePullDirection": PULL,
    "PlayerActor": PLAYER,
    "RotTransPers": ROT_TRANS_PERS,
    "DrawGouraudLine": LINE_SUBMIT,
    "DrawItem": DRAW,
    "memset": MEMSET,
    "VectorNormal": NORMAL,
    "SquareRoot0": SQRT,
    "ActiveGrapple": ACTIVE,
    "GrapplePointCount": COUNT,
    "GrappleTicks": TICKS,
    "ItemAimTicks": AIM_TICKS,
    "ItemAimPosition": AIM_POSITION,
    "GrapplePosition": GRAPPLE_POSITION,
    "LaunchActorGrapple": LAUNCH,
    "ModelWorldPoint": WORLD_RESULT,
    "ItemFreeCursor": CURSOR,
    "ItemFreeSlots": SLOTS,
    "ItemList": LIST,
    "ResetItems": RESET,
}


class TravelMachine(GrappleMachine):
    def __init__(
        self,
        image,
        codes=(),
        *,
        symbols=MAIN_SYMBOLS,
        gp=0x8008E464,
        sources=(),
        draft=None,
    ):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.projections = (((-150, 91), 1600), ((120, -77), 3200))
        for original, target, code in codes:
            self.routes[original] = target
            self.canonical[target] = original
            put(self, target, code)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=target, end=target
            )
        if codes:
            self.routes[self.symbols["UpdateGrappleTrail"]] = ROPE_CODE + 404
            self.canonical[ROPE_CODE + 404] = self.symbols["UpdateGrappleTrail"]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                self.boundary,
                begin=ROPE_CODE + 404,
                end=ROPE_CODE + 404,
            )
        if draft is not None:
            self.load_source(DRAFT, draft)
            self.redirects[symbols["ControlGrapple"]] = DRAFT
            self.canonical[DRAFT] = symbols["ControlGrapple"]
            entry = symbols["ControlGrapple"]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        for entry in (
            self.symbols["ControlGrapple"],
            self.symbols["DrawGrappleRope"],
            self.symbols["UpdateGrappleTrail"],
            self.symbols["SetEffectTransform"],
            self.symbols["RotTransPers"],
            self.symbols["DrawGouraudLine"],
            self.symbols["SpawnImpactParticles"],
            self.symbols["DrawItem"],
        ):
            entry = self.redirects.get(entry, entry)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        canonical = self.canonical.get(address, address)
        if canonical == self.symbols["ControlGrapple"]:
            return
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if canonical == self.symbols["memset"] and args[2] == 8:
            event = ("zero_origin", args[1], args[2])
        elif canonical == self.symbols["DrawGrappleRope"]:
            event = ("rope", args[0])
        elif canonical == self.symbols["UpdateGrappleTrail"]:
            event = ("trail", get(self, args[0], 8) if args[0] else None)
        elif canonical == self.symbols["SetEffectTransform"]:
            event = ("transform", get(self, args[0], 16), args[1])
        elif canonical == self.symbols["RotTransPers"]:
            event = ("project", get(self, args[0], 8), args[2], args[3])
        elif canonical == self.symbols["DrawGouraudLine"]:
            event = (
                "line",
                get(self, args[0] + 4, 3),
                read(self, args[0] + 8, "<2h"),
                get(self, args[0] + 12, 3),
                read(self, args[0] + 16, "<2h"),
                short(args[1]),
                signed(args[2]),
            )
        elif canonical == self.symbols["SpawnImpactParticles"]:
            event = ("impact", get(self, args[0], 16), read(self, args[1], "<3i"))
        elif canonical == self.symbols["DrawItem"]:
            event = ("draw", args[0], get(self, args[0], 148))
        else:
            return super().boundary(cpu, address, size, data)
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if canonical == self.symbols["RotTransPers"]:
            xy, depth = self.projections[min(index, len(self.projections) - 1)]
            put(self, args[1], struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, depth & 0xFFFFFFFF)
        if canonical not in (
            self.symbols["memset"],
            self.symbols["DrawGrappleRope"],
            self.symbols["UpdateGrappleTrail"],
        ):
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedTravel(ExpectedGrapple):
    def __init__(self, state, math, mutations=None, symbols=MAIN_SYMBOLS):
        super().__init__(state, math, mutations, symbols)
        self.projections = (((-150, 91), 1600), ((120, -77), 3200))
        self.roots = []

    def read(self, address, fmt="<i"):
        return self.value(address, fmt)

    def normal_with_length(self, vector):
        self.emit("normal", tuple(vector))
        put(self.math, MATH_INPUT, struct.pack("<4i", *vector, 0))
        length = self.math.call(self.symbols["VectorNormal"], MATH_INPUT, MATH_INPUT)
        return read(self.math, MATH_INPUT, "<3i"), length

    def world_hand(self):
        index = self.indices["world"]
        actor = self.read(self.symbols["PlayerActor"], "<I")
        self.emit("world", self.read(actor + 96, "<I") + 1060, 0)
        patch(
            self.state,
            self.symbols["ModelWorldPoint"],
            struct.pack(
                "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
            ),
        )
        return self.symbols["ModelWorldPoint"]

    def transform(self, position):
        self.emit("transform", peek(self.state, position, 16), 0)

    def project(self):
        index = self.indices["project"]
        self.emit("project", bytes(8), 0, 0)
        return self.projections[min(index, len(self.projections) - 1)]

    @staticmethod
    def color(depth):
        return bytes(
            max(0, min(255, signed(base - (depth >> 2)))) for base in (224, 192, 96)
        )

    def trail(self, point):
        self.emit("trail", point)
        if point is not None:
            count = self.read(self.symbols["GrapplePointCount"])
            patch(self.state, self.symbols["GrapplePoints"] + count * 8, point)
            if count < 64:
                word(self.state, self.symbols["GrapplePointCount"], count + 1)
        color = self.color(self.read(self.symbols["GrapplePoints"] + 4))
        i = 1
        while i < self.read(self.symbols["GrapplePointCount"]):
            following = self.color(self.read(self.symbols["GrapplePoints"] + 8 * i + 4))
            first = struct.unpack(
                "<2h", peek(self.state, self.symbols["GrapplePoints"] + 8 * (i - 1), 4)
            )
            last = struct.unpack(
                "<2h", peek(self.state, self.symbols["GrapplePoints"] + 8 * i, 4)
            )
            self.emit(
                "line",
                color,
                first,
                following,
                last,
                0,
                self.read(self.symbols["GrapplePoints"] + 8 * (i - 1) + 4),
            )
            color = following
            i += 1
        return self.read(self.symbols["GrapplePointCount"])

    def rope(self, object=POOL + 8):
        self.emit("rope", object)
        self.emit("zero_origin", 0, 8)
        self.transform(self.world_hand())
        first, near = self.project()
        near >>= 2
        self.transform(object + 32)
        last, far = self.project()
        far >>= 2
        color = self.color(near)
        following = self.color(far)[:2] + color[2:]
        self.emit("line", color, first, following, last, 0, near >> 2)

    def control(self):
        phase = self.read(POOL + 8)
        if phase == 0:
            if self.read(POOL + 136) == 0:
                self.emit("zero_origin", 0, 8)
                self.transform(self.world_hand())
                hand, _ = self.project()
                count = self.read(self.symbols["GrapplePointCount"])
                for i in range(max(0, count - 1)):
                    for axis in range(2):
                        last = self.read(
                            self.symbols["GrapplePoints"] + (count - 1) * 8 + axis * 2,
                            "<h",
                        )
                        target = signed(
                            hand[axis] + divide(signed((last - hand[axis]) * i), count)
                        )
                        address = self.symbols["GrapplePoints"] + i * 8 + axis * 2
                        half(
                            self.state,
                            address,
                            signed(self.read(address, "<h") * 3 + target) >> 2,
                        )
                self.trail(None)
                ticks = self.read(self.symbols["GrappleTicks"])
                word(self.state, self.symbols["GrappleTicks"], ticks - 1)
                if ticks <= 0:
                    word(self.state, POOL + 8, self.read(POOL + 8) + 1)
                    vector = tuple(
                        signed(
                            self.read(POOL + 40 + 4 * i)
                            - self.read(self.symbols["GrapplePosition"] + 4 * i)
                        )
                        for i in range(3)
                    )
                    patch(
                        self.state,
                        self.symbols["GrapplePullDirection"],
                        struct.pack("<3i", *vector),
                    )
                    vector, length = self.normal_with_length(vector)
                    patch(
                        self.state,
                        self.symbols["GrapplePullDirection"],
                        struct.pack("<3i", *vector),
                    )
                    self.roots.append(length & 0xFFFFFFFF)
                    word(
                        self.state,
                        self.symbols["GrapplePullDirection"] + 12,
                        self.math.call(self.symbols["SquareRoot0"], length),
                    )
                    if self.read(self.symbols["GrapplePullDirection"] + 4) > 0:
                        word(self.state, POOL + 8, self.read(POOL + 8) + 1)
            else:
                direction = tuple(
                    signed(
                        self.read(self.symbols["ItemAimPosition"] + 4 * i)
                        - self.read(POOL + 40 + 4 * i)
                    )
                    for i in range(3)
                )
                direction, _ = self.normal_with_length(direction)
                ticks = self.read(self.symbols["GrappleTicks"])
                velocity = tuple(
                    signed(self.read(POOL + 104 + 4 * i) * ticks + direction[i]) >> 4
                    for i in range(3)
                )
                patch(self.state, POOL + 104, struct.pack("<3i", *velocity))
                velocity, _ = self.normal_with_length(velocity)
                patch(self.state, POOL + 104, struct.pack("<3i", *velocity))
                speed = self.read(POOL + 136)
                word(
                    self.state,
                    self.symbols["GrappleTicks"],
                    self.read(self.symbols["GrappleTicks"]) - 1,
                )
                for i in range(3):
                    word(
                        self.state,
                        POOL + 40 + 4 * i,
                        self.read(POOL + 40 + 4 * i)
                        + (signed(velocity[i] * speed) >> 12),
                    )
                if self.read(self.symbols["GrappleTicks"]) < 0:
                    patch(
                        self.state,
                        POOL + 40,
                        peek(self.state, self.symbols["ItemAimPosition"], 12),
                    )
                    word(self.state, POOL + 136, 0)
                    self.emit(
                        "impact", peek(self.state, POOL + 40, 16), tuple(direction)
                    )
                    self.emit("sound", POOL + 40, 49, peek(self.state, POOL + 40, 16))
                    word(self.state, self.symbols["GrappleTicks"], 4)
                self.transform(POOL + 40)
                self.emit("zero_origin", 0, 8)
                xy, depth = self.project()
                if self.trail(struct.pack("<2hi", *xy, depth >> 2)) >= 63:
                    word(self.state, POOL + 8, 2)
        elif phase == 1:
            self.rope()
            for i in range(3):
                word(
                    self.state,
                    self.symbols["GrapplePosition"] + 4 * i,
                    self.read(self.symbols["GrapplePosition"] + 4 * i)
                    + (
                        signed(
                            self.read(self.symbols["GrapplePullDirection"] + 4 * i)
                            * 400
                        )
                        >> 12
                    ),
                )
            word(
                self.state,
                self.symbols["GrapplePullDirection"] + 12,
                self.read(self.symbols["GrapplePullDirection"] + 12) - 400,
            )
            if self.read(self.symbols["GrapplePullDirection"] + 12) <= 0:
                word(self.state, POOL + 8, self.read(POOL + 8) + 1)
        else:
            word(self.state, self.symbols["ActiveGrapple"], 0)
            self.remove(POOL)
            return
        word(self.state, POOL + 16, 0)
        self.emit("draw", POOL, peek(self.state, POOL, 148))


def prepare(
    machines,
    math,
    *,
    phase=0,
    speed=600,
    ticks=4,
    count=3,
    position=(100, -300, 500, -777),
    target=(1000, -5000, 7000, 8192),
    velocity=(1000, -3000, 2000, 4),
    pull=(2000, -2000, 1000, 800),
    origin=(0, 0, 0, 123),
    changes=None,
    projections=None,
    symbols=MAIN_SYMBOLS,
):
    previous, _ = launch_state((), math, symbols=symbols)
    state = previous.state
    for address, size in (
        (symbols["GrapplePoints"] - 16, 0x2E0),
        (symbols["PlayerActor"] - 8, 20),
        (ACTOR_B - 8, 376),
    ):
        extend_region((), state, address, size)
    word(state, symbols["PlayerActor"], ACTOR)
    word(state, symbols["ItemFreeCursor"], symbols["ItemFreeSlots"] + 4)
    word(state, symbols["ItemList"] + 4, POOL)
    word(state, POOL + 4, 0)
    half(state, POOL, 0)
    half(state, POOL + 2, 6)
    word(state, POOL + 8, phase)
    word(state, POOL + 136, speed)
    word(state, symbols["ActiveGrapple"], POOL + 8)
    word(state, symbols["GrapplePointCount"], count)
    word(state, symbols["GrappleTicks"], ticks)
    patch(state, POOL + 40, struct.pack("<4i", *position))
    patch(state, POOL + 104, struct.pack("<4i", *velocity))
    for i in range(-2, 68):
        patch(
            state,
            symbols["GrapplePoints"] + i * 8,
            struct.pack(
                "<2hi",
                short(i * 1111 - 30000),
                short(30000 - i * 1597),
                signed(i * 47 - 63),
            ),
        )
    patch(state, symbols["ItemAimPosition"], struct.pack("<4i", *target))
    patch(state, symbols["GrapplePullDirection"], struct.pack("<4i", *pull))
    patch(state, symbols["GrapplePosition"], struct.pack("<4i", *origin))
    expected = ExpectedTravel(state, math, changes, symbols)
    if projections is not None:
        expected.projections = projections
    for machine in machines:
        machine.mutations = changes or {}
        machine.projections, machine.attachments = (
            expected.projections,
            expected.attachments,
        )
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        put(machine, 0x801FEC00, bytes([0x5A]) * 1024)
    return expected


def step(machines, expected, entry, args=()):
    symbols = expected.symbols
    expected.events.clear()
    expected.indices.clear()
    expected.roots.clear()
    for machine in machines:
        machine.indices.clear()
        machine.normal_address = None
    try:
        if entry == symbols["ResetItems"]:
            expected.reset()
            result = None
        elif entry == symbols["LaunchActorGrapple"]:
            result = expected.launch(args[1])
        elif entry == symbols.get("UpdateItems"):
            if expected.read(symbols["ItemList"] + 4, "<I"):
                expected.control()
            word(expected.state, symbols["ItemAimTicks"], 0)
            result = None
        elif entry == symbols["ControlGrapple"]:
            expected.control()
            result = None
        elif entry == symbols["DrawGrappleRope"]:
            expected.rope()
            result = None
        else:
            result = (
                expected.trail(peek(expected.state, args[0], 8) if args[0] else None)
                & 0xFFFFFFFF
            )
    except unicorn.UcError as fault:
        if fault.errno != unicorn.UC_ERR_EXCEPTION:
            raise
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(entry, *args)
            except unicorn.UcError as actual:
                if (
                    actual.errno != fault.errno
                    or machine.normal_address != expected.math.normal_address
                ):
                    raise ValueError(
                        "grapple control normalization trap differs"
                    ) from actual
            else:
                raise ValueError(
                    "grapple control no longer traps normalization overflow"
                )
            if machine.events != expected.events:
                raise ValueError("grapple trapping call sequence differs")
        verify(machines, expected.state)
        return True
    run(machines, expected.state, entry, args, result, expected.events)
    if any(machine.sqrt_inputs != expected.roots for machine in machines):
        raise ValueError("grapple pull square-root inputs differ")
    return False


def control_cases(machines, math, symbols=MAIN_SYMBOLS):
    cases = [
        dict(phase=p, speed=s, ticks=t, count=n)
        for p, s, t, n in itertools.product(
            (-2147483648, -1, 0, 1, 2, 2147483647),
            (-600, 0, 600),
            (-1, 0, 1, 4),
            (0, 1, 2, 63),
        )
    ]
    cases += [
        dict(speed=0, ticks=t, count=n, origin=o)
        for t, n, o in itertools.product(
            (-2147483648, 0, 2147483647),
            (-2, 3, 64, 65),
            ((100, -300, 500, 0), (100, -301, 500, 0)),
        )
    ]
    cases += [
        dict(phase=1, pull=(2147483647, -2147483648, -400, d))
        for d in (-2147483648, -1, 0, 399, 400, 401, 2147483647)
    ]
    cases += [
        dict(ticks=0, target=t)
        for t in (
            (46340, -32768, 32767, 1),
            (0, 0, 0, 0),
            (2147483647, -2147483648, 1, 2),
        )
    ]
    cases += [
        dict(ticks=0, changes={event: changes})
        for event, changes in (
            (("normal", 0), [(symbols["GrappleTicks"], struct.pack("<i", 0))]),
            ("impact", [(POOL + 40, struct.pack("<4i", 123, 456, 789, 321))]),
            ("sound", [(symbols["GrappleTicks"], struct.pack("<i", 99))]),
            (("project", 0), [(symbols["GrapplePointCount"], struct.pack("<i", 62))]),
            (("line", 0), [(symbols["GrapplePointCount"], struct.pack("<i", 1))]),
        )
    ]
    trapped = 0
    for settings in cases:
        try:
            expected = prepare(machines, math, symbols=symbols, **settings)
            trapped += step(machines, expected, symbols["ControlGrapple"], (POOL,))
        except Exception as error:
            raise ValueError(f"grapple control failed: {settings}") from error
    return len(cases), trapped


def rope_cases(machines, math, symbols=MAIN_SYMBOLS):
    count = 0
    for near, far, xy in itertools.product(
        (-2147483648, -1, 0, 15, 16, 1536, 4000, 2147483647),
        (-2147483648, -1, 0, 16, 1536, 4000, 2147483647),
        (((-32768, 32767), (32767, -32768)), ((111, -222), (-333, 444))),
    ):
        expected = prepare(
            machines, math, symbols=symbols, projections=((xy[0], near), (xy[1], far))
        )
        step(machines, expected, symbols["DrawGrappleRope"], (POOL + 8,))
        count += 1
    for n, source in itertools.product(
        (-1, 0, 1, 2, 62, 63, 64, 65),
        (0, POSITION, symbols["GrapplePoints"], symbols["GrapplePoints"] + 4),
    ):
        expected = prepare(machines, math, symbols=symbols, count=n)
        patch(
            expected.state,
            POSITION,
            struct.pack("<2hi", -32768, 32767, -2147483648),
            machines,
        )
        step(machines, expected, symbols["UpdateGrappleTrail"], (source,))
        count += 1
    for changes in (
        [(symbols["GrapplePointCount"], struct.pack("<i", 5))],
        [(symbols["GrapplePointCount"], struct.pack("<i", 0))],
        [(symbols["GrapplePoints"] + 16, struct.pack("<2hi", 321, -654, 700))],
    ):
        expected = prepare(
            machines, math, symbols=symbols, changes={("line", 0): changes}
        )
        step(machines, expected, symbols["UpdateGrappleTrail"], (0,))
        count += 1
    return count


def lifecycle(machines, math, symbols=MAIN_SYMBOLS, *, dispatch=False):
    def setup_dispatch(expected):
        if not dispatch:
            return
        for name in ("HeldItemModel", "CameraMode", "ItemAimTicks"):
            extend_region(machines, expected.state, symbols[name] - 8, 20)
        word(expected.state, symbols["HeldItemModel"], 0, machines)
        word(expected.state, symbols["CameraMode"], 0, machines)

    def tick(expected):
        if dispatch:
            step(machines, expected, symbols["UpdateItems"])
        else:
            step(machines, expected, symbols["ControlGrapple"], (POOL,))

    count = 0
    for ticks in (0, 1, 4):
        expected = prepare(machines, math, symbols=symbols, ticks=ticks, count=0)
        setup_dispatch(expected)
        for _ in range(64):
            tick(expected)
            count += 1
            if not expected.read(symbols["ActiveGrapple"], "<I"):
                break
        else:
            raise ValueError(
                "grapple lifecycle failed to finish within its travel budget"
            )
        if expected.read(symbols["ItemList"] + 4, "<I"):
            raise ValueError("finished grapple remained in the item list")
        if dispatch:
            for _ in range(2):
                tick(expected)
                count += 1
    for aiming in (0, 1, 63):
        expected = prepare(machines, math, symbols=symbols, count=0)
        step(machines, expected, symbols["ResetItems"])
        word(expected.state, symbols["ActiveGrapple"], 0, machines)
        word(expected.state, symbols["ItemAimTicks"], aiming, machines)
        patch(
            expected.state,
            POSITION,
            struct.pack("<4i", 1200, -2400, 3600, 4096),
            machines,
        )
        step(machines, expected, symbols["LaunchActorGrapple"], (ACTOR, POSITION))
        count += 2
        setup_dispatch(expected)
        for _ in range(128):
            tick(expected)
            count += 1
            if not expected.read(symbols["ActiveGrapple"], "<I"):
                break
        else:
            raise ValueError("launched grapple failed to complete its lifecycle")
        if expected.read(symbols["ItemList"] + 4, "<I"):
            raise ValueError("launched grapple remained linked after removal")
        if dispatch:
            for _ in range(2):
                tick(expected)
                count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before grapple control checks")
    control = compile_fixture(
        ROOT / "nonmatching/game.exe/grapple_control.c",
        CODE,
        ("ActiveGrapple", "GrapplePointCount", "GrappleTicks"),
    )
    rope = compile_fixture(
        ROOT / "src/game.exe/grapple_rope.c", ROPE_CODE, ("GrapplePointCount",)
    )
    launch = compile_fixture(ROOT / "src/game.exe/grapple_launch.c", LAUNCH_CODE, GP)
    machines = [
        TravelMachine(original),
        TravelMachine(rebuilt),
        TravelMachine(
            original,
            (
                (CONTROL, CODE, control),
                (ROPE, ROPE_CODE, rope),
                (LAUNCH, LAUNCH_CODE, launch),
            ),
        ),
    ]
    math = GrappleMath(original)
    cases, trapped = control_cases(machines, math)
    print(
        f"Grapple control draft: {cases} cases ({trapped} normalization traps) pass retail/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Grapple ropes: {rope_cases(machines, math)} cases pass retail/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Grapple lifecycle: {lifecycle(machines, math)} steps pass retail/rebuilt/independent C",
        flush=True,
    )


if __name__ == "__main__":
    main()
