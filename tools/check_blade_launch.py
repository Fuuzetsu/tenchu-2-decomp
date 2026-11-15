#!/usr/bin/env python3
"""Check shuriken/kunai construction with real item, effect and collision pools.

SDK normalization and cross products use the existing bounded GTE model. World
attachments are supplied inputs. This is not flight, rendering or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_effect_pool import (
    ALLOCATE as EFFECT_ALLOCATE,
    CURSOR as EFFECT_CURSOR,
    MEMSET,
    REGISTER as EFFECT_REGISTER,
    REMOVE as EFFECT_REMOVE,
    SLOTS as EFFECT_SLOTS,
    STRIDE as EFFECT_STRIDE,
    patch,
    reset as effect_reset,
    run,
    seed_list,
    verify,
    word,
)
from check_geometry import ROOT
from check_graphics import get, put
from check_grapple_launch import (
    CONTROL_SEED,
    ExpectedGrapple,
    GrappleMachine,
    GrappleMath,
)
from check_item_pool import (
    ACTOR,
    CURSOR,
    MODEL,
    POOL,
    POSITION,
    SLOTS,
    WORLD_RESULT,
    initial,
)
from check_sprite_spawns import half
from check_water_effects import construct, peek

SHURIKEN, KUNAI, TRAIL = 0x8005356C, 0x80053D64, 0x8003C848
CODE, EFFECT_POOL = 0x801A0000, 0x80100000


class BladeMachine(GrappleMachine):
    def __init__(self, image, codes=()):
        super().__init__(image)
        for entry, target, code in codes:
            self.routes[entry] = target
            self.canonical[target] = entry
            put(self, target, code)
        for entry in (
            SHURIKEN,
            KUNAI,
            TRAIL,
            EFFECT_ALLOCATE,
            EFFECT_REGISTER,
            EFFECT_REMOVE,
            *self.routes.values(),
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (SHURIKEN, KUNAI):
            return
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if entry == TRAIL:
            event = ("trail_create",)
        elif entry == EFFECT_ALLOCATE:
            event = ("effect_allocate",)
        elif entry == EFFECT_REGISTER:
            event = ("effect_register", args[0], get(self, args[0], EFFECT_STRIDE))
        elif entry == EFFECT_REMOVE:
            event = ("effect_remove", args[0])
        elif entry == MEMSET and args[2] == EFFECT_STRIDE:
            event = ("effect_clear", *args, read(self, EFFECT_CURSOR, "<I")[0])
        else:
            return super().boundary(cpu, address, size, data)
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)


class ExpectedBlade(ExpectedGrapple):
    def __init__(self, state, math, effects, changes=None):
        super().__init__(state, math, changes)
        self.effects = effects

    def launch_blade(self, entry, direction):
        slot = self.allocate()
        self.emit("world", self.value(ACTOR + 96) + 1060, 0)
        patch(self.state, WORLD_RESULT, struct.pack("<4i", *self.attachments[0]))
        half(self.state, slot, 4 if entry == SHURIKEN else 30)
        half(self.state, slot + 2, 0 if entry == SHURIKEN else 1)
        self.register(slot)
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        velocity = self.normal(struct.unpack("<3i", peek(self.state, direction, 12)))
        patch(self.state, slot + 104, struct.pack("<4i", *velocity, 0))
        word(self.state, slot + 128, ACTOR)
        word(self.state, slot + 136, 500 if entry == SHURIKEN else 300)
        self.emit("trail_create")
        events = []
        effect = construct(self.state, self.effects, 0, 0, events)
        for event in events:
            self.emit("effect_" + event[0], *event[1:])
        half(self.state, effect + 12 + 0xC2, 4)
        word(self.state, slot + 144, effect + 12)
        velocity = struct.unpack("<3i", peek(self.state, slot + 104, 12))
        if velocity[0] == velocity[2] == 0:
            up = (0, 0, -velocity[1])
        else:
            up = (0, 4096 if entry == SHURIKEN else -4096, 0)
        along = self.normal(self.cross(up, velocity))
        velocity = struct.unpack("<3i", peek(self.state, slot + 104, 12))
        up = self.normal(self.cross(velocity, along))
        velocity = struct.unpack("<3i", peek(self.state, slot + 104, 12))
        for column, vector in enumerate((along, up, velocity)):
            for row, value in enumerate(vector):
                half(
                    self.state,
                    slot + 20 + 2 * (3 * row + column),
                    value if column == 1 else -value,
                )
        half(self.state, slot + 102, -1)
        collision = self.collision(slot + 16, 1)
        patch(
            self.state,
            COLLISIONS + collision * 48 + 28,
            struct.pack("<3h", 400, 100, 400),
        )
        word(self.state, COLLISIONS + collision * 48 + 36, ACTOR)
        half(self.state, COLLISIONS + collision * 48 + 26, 0x5044)
        return slot + 8


def prepare(
    machines,
    math,
    *,
    direction=(1200, -2400, 3600),
    effects=0,
    source=POSITION,
    changes=None,
):
    state = initial(())
    state.update(effect_reset((), EFFECT_POOL))
    active = seed_list((), state, EFFECT_POOL, [i % 5 for i in range(effects)])
    word(state, EFFECT_CURSOR, EFFECT_SLOTS + effects * 4)
    expected = ExpectedBlade(state, math, active, changes)
    expected.reset()
    expected.events.clear()
    expected.indices.clear()
    patch(state, source, struct.pack("<4i", *direction, -7654))
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.mutations, machine.attachments = changes or {}, expected.attachments
        machine.gte_control[:] = CONTROL_SEED
        machine.indices.clear()
        machine.normal_address = None
    return expected


def launch(machines, expected, entry, source=POSITION):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
        machine.normal_address = None
    try:
        result = expected.launch_blade(entry, source)
    except unicorn.UcError as fault:
        if fault.errno != unicorn.UC_ERR_EXCEPTION:
            raise
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(entry, ACTOR, source)
            except unicorn.UcError as actual:
                if (
                    actual.errno != fault.errno
                    or machine.normal_address != expected.math.normal_address
                ):
                    raise ValueError(
                        "blade constructor changed SDK normalization trap"
                    ) from actual
            else:
                raise ValueError(
                    "blade constructor stopped trapping normalization overflow"
                )
            if machine.events != expected.events:
                raise ValueError("trapping blade constructor changed callback order")
        verify(machines, expected.state)
        return True
    run(machines, expected.state, entry, (ACTOR, source), result, expected.events)
    for machine in machines:
        if tuple(machine.gte_control) != CONTROL_SEED:
            raise ValueError("blade basis changed saved GTE rotation controls")
    return False


def cases(machines, math):
    directions = (
        (0, 0, 0),
        (0, -4096, 0),
        (0, 4096, 0),
        (4096, 0, 0),
        (-4096, 0, 0),
        (0, 0, 4096),
        (0, 0, -4096),
        (1, -1, 1),
        (1200, -2400, 3600),
        (32767, -32768, 32767),
        (46340, 0, 0),
        (46341, 0, 0),
        (-2147483648, 2147483647, -1),
    )
    settings = [
        dict(direction=d, effects=n)
        for d, n in itertools.product(directions, (0, 61, 62))
    ]
    settings += [dict(source=s) for s in (WORLD_RESULT, POOL + 40, POOL + 104)]
    settings += [
        dict(changes={event: changes})
        for event, changes in (
            ("allocate", [(ACTOR + 96, struct.pack("<I", MODEL + 88))]),
            (("world", 0), [(POSITION, struct.pack("<3i", 0, -4096, 0))]),
            ("register", [(WORLD_RESULT, struct.pack("<4i", 99, -88, 77, -66))]),
            ("register", [(POSITION, struct.pack("<3i", 0, 0, -4096))]),
            ("trail_create", [(POOL + 104, struct.pack("<3i", 0, 4096, 0))]),
            ("trail_create", [(POOL + 136, struct.pack("<i", -1))]),
            ("collision", [(COLLISION_COUNT, struct.pack("<h", 5))]),
        )
    ]
    count = trapped = 0
    for entry, setting in itertools.product((SHURIKEN, KUNAI), settings):
        try:
            expected = prepare(machines, math, **setting)
            trapped += launch(
                machines, expected, entry, setting.get("source", POSITION)
            )
        except Exception as error:
            raise ValueError(
                f"blade launch case failed: {entry:#x}, {setting}"
            ) from error
        count += 1
    return count, trapped


def lifecycle(machines, math):
    expected = prepare(machines, math)
    for i in range(33):
        launch(machines, expected, SHURIKEN if i & 1 else KUNAI)
    if expected.value(CURSOR) != SLOTS + 30 * 4 or len(expected.effects) != 33:
        raise ValueError("blade launch changed item recycling or effect ownership")
    return 33


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before blade launch checks")
    codes = tuple(
        (
            entry,
            CODE + i * 0x1000,
            compile_fixture(ROOT / f"src/game.exe/{name}_launch.c", CODE + i * 0x1000),
        )
        for i, (entry, name) in enumerate(((SHURIKEN, "shuriken"), (KUNAI, "kunai")))
    )
    machines = [
        BladeMachine(original),
        BladeMachine(rebuilt),
        BladeMachine(original, codes),
    ]
    math = GrappleMath(original)
    count, trapped = cases(machines, math)
    print(
        f"Blade launch: {count} cases ({trapped} normalization traps) pass retail/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Blade ownership: {lifecycle(machines, math)} consecutive launches pass retail/rebuilt/independent C",
        flush=True,
    )


if __name__ == "__main__":
    main()
