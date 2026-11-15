#!/usr/bin/env python3
"""Check grapple construction, launch arithmetic, basis and public state helpers.

Reuses item ownership, SDK normalization/trigonometry and the existing bounded
GTE cross-product model. World attachment and sound are supplied/observed
boundaries; this does not verify grapple flight, rendered rope or ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_effect_pool import patch, run, verify, word
from check_fragment_effects import CROSS, NORMAL, FragmentMachine, cross, normalize
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_item_pool import (
    ACTOR,
    IDENTITY,
    MODEL,
    POOL,
    POSITION,
    WORLD,
    WORLD_RESULT,
    ExpectedItem,
    ItemMachine,
    initial,
)
from check_map_models import owned
from check_map_object_contacts import SOUND
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_terrain_height import HeightMachine
from check_water_effects import peek

LAUNCH, STATUS, RELEASE, POINT = 0x80054404, 0x800547C0, 0x800547E4, 0x80054804
ACTIVE, COUNT, TICKS, AIM_TICKS = 0x8008E970, 0x8008E978, 0x8008E97C, 0x8008EBB0
GRAPPLE_POSITION, AIM_POSITION = 0x800C6430, 0x800C6968
CODE = 0x801A0000
GP = ("ActiveGrapple", "GrapplePointCount", "GrappleTicks", "ItemAimTicks")
CONTROL_SEED = tuple(0x12340000 + i * 101 for i in range(32))


class GrappleMachine(ItemMachine):
    cop2 = FragmentMachine.cop2

    def __init__(self, image, code=None):
        routes = (
            tuple(
                (entry, CODE + entry - LAUNCH)
                for entry in (LAUNCH, STATUS, RELEASE, POINT)
            )
            if code
            else ()
        )
        super().__init__(image, routes, ((CODE, code),) if code else ())
        self.gte_control = list(CONTROL_SEED)
        self.gte_data = self.gte
        self.indices = Counter()
        self.attachments = ((111, -222, 333, -444), (555, -666, 777, -888))
        self.normal_address = None
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMAL, end=0x8006FF0C
        )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.cop2, begin=CROSS, end=CROSS + 0x58
        )
        for entry in (LAUNCH, STATUS, RELEASE, POINT, NORMAL, CROSS, SIN, COS, SOUND):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def normal(self, cpu, address, size, data):
        self.normal_address = address
        HeightMachine.normal(self, cpu, address, size, data)

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        address = self.canonical.get(address, address)
        if address in (LAUNCH, STATUS, RELEASE, POINT):
            return
        if address not in (WORLD, NORMAL, CROSS, SIN, COS, SOUND):
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address == WORLD:
            event = ("world", *args[:2])
        elif address == NORMAL:
            event = ("normal", read(self, args[0], "<3i"))
        elif address == CROSS:
            event = ("cross", read(self, args[0], "<3i"), read(self, args[1], "<3i"))
        elif address in (SIN, COS):
            event = ("sin" if address == SIN else "cos", signed(args[0]))
        else:
            event = ("sound", args[0], short(args[1]), get(self, args[0], 16))
        self.events.append(event)
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if address == WORLD:
            put(
                self,
                WORLD_RESULT,
                struct.pack(
                    "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
                ),
            )
            cpu.reg_write(mips.UC_MIPS_REG_V0, WORLD_RESULT)
        if address in (WORLD, SOUND):
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class GrappleMath(FragmentMachine):
    def normal(self, cpu, address, size, data):
        self.normal_address = address
        HeightMachine.normal(self, cpu, address, size, data)


class ExpectedGrapple(ExpectedItem):
    def __init__(self, state, math, mutations=None):
        super().__init__(state, math, mutations)
        self.indices = Counter()
        self.attachments = ((111, -222, 333, -444), (555, -666, 777, -888))

    def emit(self, *event):
        self.events.append(event)
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            patch(self.state, target, contents)

    def world(self):
        index = self.indices["world"]
        self.emit("world", self.value(ACTOR + 0x60) + 180, 0)
        patch(
            self.state,
            WORLD_RESULT,
            struct.pack(
                "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
            ),
        )
        return WORLD_RESULT

    def normal(self, vector):
        self.emit("normal", tuple(vector))
        return list(normalize(self.math, vector))

    def cross(self, first, second):
        self.emit("cross", tuple(first), tuple(second))
        return list(cross(first, second))

    def launch(self, direction=POSITION):
        position = self.world()
        active = self.value(ACTIVE)
        if active:
            return active
        if (
            self.value(direction + 4, "<i") >= 0
            or self.value(direction + 12, "<i") < 0
            or not self.value(AIM_POSITION + 12, "<i")
        ):
            self.emit("sound", position, 6, peek(self.state, position, 16))
            return 0
        slot = self.allocate()
        word(self.state, ACTIVE, slot + 8)
        half(self.state, slot, 0)
        half(self.state, slot + 2, 6)
        self.register(slot)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        patch(self.state, slot + 40, peek(self.state, position, 16))
        ticks = divide(self.value(AIM_POSITION + 12, "<i"), 600)
        word(self.state, TICKS, ticks)
        drop = signed(ticks * ticks * 16) >> 3
        along = list(struct.unpack("<3i", peek(self.state, direction, 12)))
        along[1] = signed(along[1] - drop)
        along = self.normal(along)
        aiming = signed(self.value(AIM_TICKS, "<i") + 1)
        word(self.state, AIM_TICKS, aiming)
        angle = (aiming * 2) & 127
        ticks = self.value(TICKS, "<i")
        word(self.state, TICKS, ticks + (signed(ticks * angle) >> 10))
        if aiming & 1:
            angle = -angle
        self.emit("sin", angle)
        sine = self.math.call(SIN, angle)
        self.emit("cos", angle)
        cosine = self.math.call(COS, angle)
        along[0] = signed(along[0] * cosine - along[2] * sine) >> 12
        along[2] = signed(along[0] * sine + along[2] * cosine) >> 12
        velocity = self.normal(along)
        patch(self.state, slot + 104, struct.pack("<4i", *velocity, 4))
        word(self.state, slot + 128, ACTOR)
        up = [0, 0, -velocity[1]] if velocity[0] == velocity[2] == 0 else [0, -4096, 0]
        along = self.normal(self.cross(up, velocity))
        up = self.normal(self.cross(velocity, along))
        for column, vector in enumerate((along, up, velocity)):
            for row, value in enumerate(vector):
                half(self.state, slot + 20 + 2 * (3 * row + column), -value)
        word(self.state, slot + 136, 600)
        position = self.world()
        patch(self.state, GRAPPLE_POSITION, peek(self.state, position, 16))
        word(self.state, COUNT, 0)
        return slot + 8


def prepare(
    machines,
    math,
    *,
    direction=(1200, -2400, 3600, 4096),
    distance=8000,
    aiming=0,
    active=0,
    changes=None,
    alias=False,
):
    state = initial(())
    state.update(
        owned(
            (),
            (
                (ACTIVE - 8, 32),
                (GRAPPLE_POSITION - 8, 32),
                (AIM_POSITION - 8, 32),
            ),
        )
    )
    expected = ExpectedGrapple(state, math, changes)
    expected.reset()
    expected.events.clear()
    expected.indices.clear()
    word(state, ACTIVE, active)
    word(state, COUNT, 123)
    word(state, TICKS, -987)
    word(state, AIM_TICKS, aiming)
    patch(state, AIM_POSITION, struct.pack("<4i", 1111, -2222, 3333, distance))
    source = POOL + 40 if alias else POSITION
    patch(state, source, struct.pack("<4i", *direction))
    for machine in machines:
        for address, data in state.items():
            put(machine, address, bytes(data))
        machine.mutations, machine.attachments = changes or {}, expected.attachments
        machine.indices.clear()
        machine.gte_control[:] = CONTROL_SEED
        machine.normal_address = None
    return expected, source


def case(machines, math, **settings):
    expected, source = prepare(machines, math, **settings)
    try:
        result = expected.launch(source)
    except unicorn.UcError as fault:
        if fault.errno != unicorn.UC_ERR_EXCEPTION:
            raise
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(LAUNCH, ACTOR, source)
            except unicorn.UcError as actual:
                if (
                    actual.errno != fault.errno
                    or machine.normal_address != math.normal_address
                ):
                    raise ValueError(
                        "grapple launch changed normalization trap"
                    ) from actual
            else:
                raise ValueError(
                    "grapple launch stopped trapping normalization overflow"
                )
            if machine.events != expected.events:
                raise ValueError("trapping grapple launch changed callback order")
        verify(machines, expected.state)
        return True
    run(machines, expected.state, LAUNCH, (ACTOR, source), result, expected.events)
    for machine in machines:
        if tuple(machine.gte_control) != CONTROL_SEED:
            raise ValueError("grapple basis changed saved GTE controls")
    return False


def checks(machines, math):
    cases = [
        dict(direction=d, distance=distance, active=a)
        for d, distance, a in itertools.product(
            (
                (0, 0, 0, 0),
                (1, 1, 2, 3),
                (0, -4096, 0, 0),
                (1200, -2400, 3600, -1),
                (1200, -2400, 3600, 4096),
                (-32768, -32768, 32767, 1),
            ),
            (0, 1, 599, 600, 601, -1, -600, 8000, 32767, 2147483647, -2147483648),
            (0, POOL + 8),
        )
    ]
    cases += [
        dict(aiming=t, distance=distance)
        for t, distance in itertools.product(
            (-2147483648, -65, -2, -1, 0, 1, 31, 62, 63, 64, 127, 2147483647),
            (600, 12345),
        )
    ]
    cases += [
        dict(direction=d)
        for d in (
            (1, -1, 0, 0),
            (0, -1, 1, 0),
            (-1, -1, -1, 1),
            (46340, -1, 0, 1),
            (32767, -32768, 32767, 1),
            (2147483647, -2147483648, -2147483648, 1),
        )
    ]
    cases += [
        dict(changes={event: changes})
        for event, changes in (
            (("world", 0), [(ACTIVE, struct.pack("<I", POOL + 8))]),
            (
                "register",
                [
                    (AIM_POSITION + 12, struct.pack("<i", 600)),
                    (WORLD_RESULT, struct.pack("<4i", 1, 2, 3, 4)),
                ],
            ),
            (
                ("normal", 0),
                [(AIM_TICKS, struct.pack("<i", 62)), (TICKS, struct.pack("<i", -5))],
            ),
            (("normal", 1), [(ACTOR + 0x60, struct.pack("<I", MODEL + 88))]),
            (
                ("world", 1),
                [
                    (COUNT, struct.pack("<i", 39)),
                    (ACTIVE, struct.pack("<I", POOL + 156)),
                ],
            ),
            ("register", [(POSITION, struct.pack("<4i", 0, -4096, 0, 777))]),
        )
    ]
    cases += [
        dict(alias=True),
        dict(active=POOL + 8, changes={("world", 0): [(ACTIVE, struct.pack("<I", 0))]}),
    ]
    trapped = 0
    for settings in cases:
        try:
            trapped += case(machines, math, **settings)
        except Exception as error:
            raise ValueError(f"grapple launch case failed: {settings}") from error
    return len(cases), trapped


def helpers(machines, math):
    count = 0
    for active, status in itertools.product(
        (0, POOL + 8), (-2147483648, -1, 0, 1, 2, 2147483647)
    ):
        expected, _ = prepare(machines, math, active=active)
        word(expected.state, POOL + 8, status, machines)
        run(
            machines,
            expected.state,
            STATUS,
            result=(status if active else -1) & 0xFFFFFFFF,
        )
        if active:
            word(expected.state, active, 2)
        run(machines, expected.state, RELEASE, result=2 if active else 0xFFFFFFFF)
        run(machines, expected.state, RELEASE, result=2 if active else 0xFFFFFFFF)
        run(machines, expected.state, POINT, result=GRAPPLE_POSITION)
        count += 1
    for aiming in (0, 1, 63):
        expected, source = prepare(machines, math, aiming=aiming)
        result = expected.launch(source)
        run(machines, expected.state, LAUNCH, (ACTOR, source), result, expected.events)
        expected.events.clear()
        result = expected.launch(source)
        run(machines, expected.state, LAUNCH, (ACTOR, source), result, expected.events)
        run(machines, expected.state, STATUS, result=0)
        word(expected.state, result, 2)
        run(machines, expected.state, RELEASE, result=2)
        run(machines, expected.state, STATUS, result=2)
        run(machines, expected.state, POINT, result=GRAPPLE_POSITION)
        count += 1
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before grapple launch checks")
    code = compile_fixture(ROOT / "src/game.exe/grapple_launch.c", CODE, GP)
    machines = [
        GrappleMachine(original),
        GrappleMachine(rebuilt),
        GrappleMachine(original, code),
    ]
    math = GrappleMath(original)
    cases, trapped = checks(machines, math)
    print(
        f"Grapple launch: {cases} cases ({trapped} normalization traps) pass retail/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Grapple helpers: {helpers(machines, math)} state/lifecycle sequences pass retail/rebuilt/independent C",
        flush=True,
    )


if __name__ == "__main__":
    main()
