#!/usr/bin/env python3
"""Check trial object rendering, broken models and flame-contact construction.

Actual allocation/free, copying, coordinate rotation and collision registration/
removal execute. Projection and final submissions are supplied boundaries.
Static/dynamic drawing and object registration C drafts execute separately from
exact coverage. These are owned CPU lifetimes, not rendered output or ordinary play.
"""

from collections import Counter
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import SAVED, ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_map_object_remnant import (
    ATTACKER,
    FACES,
    HEADER_A,
    HEADER_B,
    MODEL_A,
    MODEL_B,
    OBJECT,
    ROTATION,
    VERTICES,
    ExpectedRemnant,
    check_resources,
)
from check_memory import expect_layout
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
from check_water_effects import peek

STATIC, OTHER_STATIC, OTHER_DYNAMIC = 0x80140008, 0x80141008, 0x80142008
ACTOR, POSITION, PHASE = 0x80143008, 0x80144008, 0x80145008
STACK = 0x801FF000
NAMES = {
    "CreateMapObjectRemnant": "create",
    "FreeMapObjectRemnant": "free",
    "valloc": "allocate",
    "vfree": "release",
    "memcpy": "copy",
    "UpdateModelPart": "update",
    "DrawModelInstance": "model",
    "IsMapObjectOnScreen": "screen",
    "RegisterMapObjectCollision": "register",
    "UnregisterMapObjectCollision": "unregister",
    "SetModelPartCollision": "collision",
    "ProjectModelPoint": "project",
    "DrawSprite": "sprite",
    "memset": "clear",
    "rcos": "cos",
    "rsin": "sin",
    "SystemOut": "overflow",
}
SUPPLIED = {"model", "screen", "project", "sprite", "overflow"}


class DivisionTrap(Exception):
    pass


class RenderingMachine(ThinkingMachine):
    def __init__(self, image, symbols, gp, sources=()):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols = symbols
        self.events, self.mutations, self.totals = [], {}, Counter()
        self.allocations, self.releases = 0, 0
        self.replies, self.probes = (1,), 0
        self.trig_calls = 0
        self.projection = (16, (137, -211))
        self.routes = {}
        for at, code, entries in sources:
            self.load_source(at, code, entries)
            self.routes.update((entry, at + offset) for entry, offset in entries)
        self.canonical = {at: entry for entry, at in self.routes.items()}
        for entry, at in self.routes.items():
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, at, begin=entry, end=entry
            )
        self.names = {symbols[name]: event for name, event in NAMES.items()}
        for entry in self.names:
            at = self.routes.get(entry, entry)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)
        self.registration = self.routes.get(
            symbols["RegisterMapObjectCollision"], symbols["RegisterMapObjectCollision"]
        )
        for name in ("PlayActorSound", "rand", "GetTerrainHeight"):
            if name in symbols:
                at = self.routes.get(symbols[name], symbols[name])
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.forbidden, name, begin=at, end=at
                )
        entry = self.routes.get(
            symbols["DrawMapObjectFlame"], symbols["DrawMapObjectFlame"]
        )
        for offset in range(0, 704, 4):
            if get(self, entry + offset, 4) in (
                b"\x0d\x00\x07\x00",
                b"\x0d\x00\x06\x00",
            ):
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE,
                    self.trap,
                    begin=entry + offset,
                    end=entry + offset,
                )

    def redirect(self, cpu, address, size, destination):
        cpu.reg_write(mips.UC_MIPS_REG_PC, destination)

    def trap(self, cpu, address, size, data):
        raise DivisionTrap()

    def forbidden(self, cpu, address, size, name):
        raise ValueError(f"trial rendering unexpectedly called {name}")

    def boundary(self, cpu, address, size, data):
        name = self.names[self.canonical.get(address, address)]
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if name in ("sin", "cos"):
            caller = cpu.reg_read(mips.UC_MIPS_REG_RA)
            if not self.registration <= caller < self.registration + 600:
                return
            # The registration body retains the selected slot in S7. Observe
            # flags/owner before the arithmetic callbacks, as well as their yaw.
            slot = short(cpu.reg_read(mips.UC_MIPS_REG_S7))
            record = self.symbols["ActorCollisions"] + slot * 48
            event = (name, signed(args[0]), self.trig_calls, get(self, record, 48))
            self.trig_calls += 1
        elif name == "clear":
            if args[2] != 88:
                return
            event = (name, args[0], args[1], args[2])
        elif name == "allocate":
            event = (name, args[0], self.allocations)
            self.allocations += 1
        elif name in ("update", "model"):
            event = (name, args[0], get(self, args[0], 88 if name == "update" else 180))
        elif name == "copy":
            event = (name, *args)
        elif name == "screen":
            event = (name, *map(short, args))
        elif name in ("register", "unregister"):
            event = (name, signed(args[0]))
        elif name == "collision":
            event = (name, args[0], short(args[1]))
        elif name == "project":
            event = (name, args[0], get(self, args[0], 88), get(self, args[1] - 4, 36))
        elif name == "sprite":
            event = (name, short(args[1]), get(self, args[0], 36))
        else:
            event = (name, args[0])
        self.events.append(event)
        self.totals[name] += 1
        key = (name, event[2]) if name == "allocate" else (name,)
        if name in ("sin", "cos"):
            key = (name, event[2])
        if (
            name == "update"
            and args[0] == self.symbols["MapFlameContact"]
            and ("global_update",) in self.mutations
        ):
            key = ("global_update",)
        if name == "release":
            indexed = (name, self.releases)
            if indexed in self.mutations:
                key = indexed
            self.releases += 1
        for at, data in self.mutations.get(key, ()):
            put(self, at, data)
        result = 12345
        if name == "screen":
            result = self.replies[self.probes % len(self.replies)]
            self.probes += 1
        elif name == "project":
            result, xy = self.projection
            if xy is not None:
                put(self, args[1], struct.pack("<2h", *map(short, xy)))
        if name in SUPPLIED:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class Scene(ExpectedRemnant):
    def __init__(
        self,
        machines,
        component,
        symbols,
        *,
        dynamic=False,
        kind=0,
        position=(0, 0, 4000, 7654321),
        camera=(0, 0, 0),
        target=(0, 0, 10000),
        actor=(0, 0, 0),
        height=100,
        count=1,
        model=0,
        yaw=317,
        phase=-511,
        action=0,
        variant=0,
        replies=(1,),
        change=None,
        flame=False,
        depth=16,
        slot=-1,
        collision_count=8,
        previous=-1,
        frame=False,
        object_slot=3,
    ):
        s = symbols
        state = owned(
            (),
            (
                (OBJECT - 8, 4 * 120 + 16),
                (OTHER_DYNAMIC - 8, 4 * 120 + 16),
                (STATIC - 8, 4 * 24 + 16),
                (OTHER_STATIC - 8, 4 * 24 + 16),
                (MODEL_A - 8, 196),
                (MODEL_B - 8, 196),
                (HEADER_A - 8, 48),
                (HEADER_B - 8, 48),
                (FACES - 10, 8 * 28 + 20),
                (VERTICES - 24, 16 * 8 + 48),
                (ATTACKER - 8, 376),
                (ROTATION - 8, 32),
                (ACTOR - 8, 376),
                (POSITION - 8, 32),
                (PHASE - 8, 20),
                (s["CameraReferenceView"] - 8, 48),
                (s["CameraActor"] - 8, 20),
                (s["MapDynamicObjectCount"] - 8, 48),
                (s["TrialMapObjectModels"] - 8, 32),
                (s["ModelDrawMode"] - 8, 20),
                (s["PreviousMapFlameCollision"] - 8, 20),
                (s["MapFlameContact"] - 8, 104),
                (s["ActorCollisionCount"] - 8, 20),
                (s["ModelCollisionCursor"] - 8, 36),
                (s["ActorCollisions"] - 56, 66 * 48 + 16),
                (s["FlameSprites"] + 4 * 36 - 8, 52),
                (s["MemoryBase"] - 8, 4112),
                (s["LastAllocation"] - 8, 20),
            ),
        )
        super().__init__(state, component, {}, s)
        self.machines, self.dynamic, self.probes, self.replies = (
            machines,
            dynamic,
            0,
            replies,
        )
        self.frame = frame
        self.projection, self.flame_stack = (
            (depth, (137, -211)),
            STACK - (40 if frame else 0) - (64 if dynamic else 0) - 168,
        )
        self.flame_only = flame
        self.own_flame_stack = flame or (
            dynamic and kind == 18 and model >= 0 and count > 0
        )
        if self.own_flame_stack:
            self.state.update(
                owned((), ((self.flame_stack + 16, 36), (self.flame_stack + 56, 88)))
            )
            if dynamic:
                self.state.update(
                    owned((), ((STACK - (40 if frame else 0) - 64 + 16, 16),))
                )
        elif frame:
            self.state.update(owned((), ((STACK - 88, 16),)))
        for at, value in (
            (s["MapDynamicObjects"], OBJECT),
            (s["MapStaticObjects"], STATIC),
            (s["CameraActor"], ACTOR),
            (ACTOR + 44, POSITION),
            (s["TrialMapObjectModels"], MODEL_A),
            (s["TrialMapObjectModels"] + 4, MODEL_B),
            (MODEL_A, HEADER_A),
            (MODEL_B, HEADER_B),
            (ATTACKER + 48, ROTATION),
            (s["MemoryBase"], 0),
            (s["MemoryBase"] + 4, 1022),
            (s["LastAllocation"], s["MemoryBase"] + 8),
            (s["PreviousMapFlameCollision"], previous),
        ):
            word(state, at, value)
        for name in ("MapDynamicObjectCount", "MapStaticObjectCount"):
            half(state, s[name], count)
        half(state, s["ActorCollisionCount"], collision_count)
        half(state, s["MapFlameContact"] + 86, slot)
        if frame:
            half(state, s["MapStaticObjectCount"], 0)
            half(state, s["MapObjectActionCount"], 0)
            for i in range(-1, 65):
                word(state, s["ActorCollisions"] + i * 48 + 16, 0)
                patch(state, s["ActorCollisions"] + i * 48 + 40, bytes(8))
        half(state, PHASE, phase)
        half(state, ROTATION + 2, -1234)
        patch(
            state,
            s["CameraReferenceView"],
            struct.pack("<6i", *map(signed, (*camera, *target))),
        )
        patch(state, POSITION, struct.pack("<4i", *actor, 9876))
        for header in (HEADER_A, HEADER_B):
            word(state, header, height)
            half(state, header + 8, 6)
            half(state, header + 10, 4)
            word(state, header + 12, FACES)
            word(state, header + 28, VERTICES)
        for i in range(-2, 16):
            patch(
                state,
                VERTICES + i * 8,
                struct.pack(
                    "<4h",
                    i * 101,
                    (0, -2000, -1000, -1, 0, 2000)[i % 6],
                    -i * 313,
                    -12345,
                ),
            )
        for i, face in enumerate(
            ((0, 8, 16, 24), (8, 16, 24, 0), (32, 16, 8, 40), (0, 8, 16, -1))
        ):
            patch(state, FACES + i * 28 + 20, struct.pack("<4h", *face))
        for i in range(4):
            for base in (STATIC, OTHER_STATIC):
                patch(state, base + i * 24, struct.pack("<4i", *map(signed, position)))
                patch(
                    state,
                    base + i * 24 + 16,
                    struct.pack(
                        "<4h",
                        short(kind if i == 0 else -1),
                        short(yaw),
                        short(phase),
                        -1234,
                    ),
                )
            for base in (OBJECT, OTHER_DYNAMIC):
                at = base + i * 120
                patch(
                    state, at + 24, struct.pack("<4i", -1357, 2468, -3579, 0x12345678)
                )
                patch(state, at + 88, struct.pack("<4i", *map(signed, position)))
                half(state, at + 86, object_slot + i)
                half(state, at + 104, action)
                half(state, at + 106, phase)
                word(state, at + 108, ATTACKER)
                patch(
                    state,
                    at + 112,
                    struct.pack(
                        "<4h",
                        short(model if i == 0 else -1),
                        short(yaw),
                        short(kind if i == 0 else -1),
                        short(variant),
                    ),
                )
        if change == "model":
            self.mutations[("update",)] = [
                (s["TrialMapObjectModels"], struct.pack("<I", MODEL_B))
            ]
        elif change == "kind":
            self.mutations[("update",)] = [
                ((OBJECT + 112) if dynamic else (STATIC + 16), struct.pack("<h", 1))
            ]
        elif change == "shrink":
            self.mutations[("model",)] = [
                (
                    s["MapDynamicObjectCount" if dynamic else "MapStaticObjectCount"],
                    bytes(2),
                )
            ]
        elif change == "grow":
            self.mutations[("model",)] = [
                (
                    s["MapDynamicObjectCount" if dynamic else "MapStaticObjectCount"],
                    struct.pack("<h", 3),
                )
            ]
        elif change == "list":
            self.mutations[("model",)] = [
                (
                    s["MapDynamicObjects" if dynamic else "MapStaticObjects"],
                    struct.pack("<I", OTHER_DYNAMIC if dynamic else OTHER_STATIC),
                )
            ]
        elif change == "projection":
            self.mutations[("screen",)] = [
                (
                    (OBJECT + 112) if dynamic else (STATIC + 16),
                    struct.pack("<h", -1 if dynamic else 1),
                )
            ]
        elif change == "register":
            self.mutations[("register",)] = [
                (OBJECT + 116, struct.pack("<h", -1)),
                (OBJECT + 114, struct.pack("<h", -32768)),
            ]
        elif change in ("project", "sprite", "clear", "collision"):
            self.mutations[(change,)] = [
                (PHASE, struct.pack("<H", 0x80FE)),
                (POSITION, struct.pack("<4i", 1234, -5678, 9012, -42)),
            ]
        elif change == "global_update":
            self.mutations[(change,)] = [
                (s["MapFlameContact"] + 86, struct.pack("<h", 17)),
                (PHASE, struct.pack("<H", 0x80FE)),
            ]
        self.install()

    def emit(self, event):
        if event[0] in ("sin", "cos"):
            self.events.append(event)
            for at, data in self.mutations.get((event[0], event[2]), ()):
                patch(self.state, at, data)
        elif (
            event[0] == "update"
            and event[1] == self.symbols["MapFlameContact"]
            and ("global_update",) in self.mutations
        ):
            self.events.append(event)
            for at, data in self.mutations[("global_update",)]:
                patch(self.state, at, data)
        else:
            super().emit(event)

    def install(self):
        self.trig_calls = 0
        for machine in self.machines:
            machine.events.clear()
            machine.mutations = self.mutations
            machine.allocations, machine.releases, machine.probes = 0, 0, 0
            machine.trig_calls = 0
            machine.replies, machine.projection = self.replies, self.projection
            for at, data in self.state.items():
                put(machine, at, bytes(data))

    def vector(self, address):
        return struct.unpack("<4i", peek(self.state, address, 16))

    def screen(self, position):
        self.emit(("screen", *map(short, position)))
        result = short(self.replies[self.probes % len(self.replies)])
        self.probes += 1
        return result != 0

    def collision(self, part, enabled):
        self.emit(("collision", part, enabled))
        if enabled and self.value(self.symbols["ActorCollisionCount"]) >= 64:
            self.emit(("overflow", self.symbols["CollisionOverflowMessage"]))
        slot = self.value(part + 86)
        if enabled and slot < 0:
            slot = self.value(self.symbols["ActorCollisionCount"])
            half(self.state, self.symbols["ActorCollisionCount"], slot + 1)
            record = self.symbols["ActorCollisions"] + slot * 48
            patch(self.state, record, bytes(48))
            half(self.state, part + 86, slot)
            word(self.state, record, part)
        elif not enabled and slot >= 0:
            at = self.symbols["ActorCollisions"] + slot * 48 + 26
            half(self.state, at, self.value(at, "<H") | 0x400)
            half(self.state, part + 86, -1)
        return self.value(part + 86)

    def register(self, index, dimensions):
        s, state = self.symbols, self.state
        self.emit(("register", index))

        def active():
            return (self.value(s["MapDynamicObjects"], "<I") + index * 120) & 0xFFFFFFFF

        obj = active()
        if self.value(obj + 86) != -1 or self.value(obj + 116) == 18:
            return
        half(state, obj + 86, -1)
        record = s["ActorCollisions"] + self.collision(obj, 1) * 48
        half(state, record + 26, 0x1000)
        word(state, record + 36, active())
        kind = self.value(active() + 116)
        if kind == 4:
            dimensions = (1000, 400, 1000)
        elif kind == 5:
            values = []
            for name, symbol in (("cos", "rcos"), ("sin", "rsin")) * 2:
                yaw = self.value(active() + 114)
                self.emit((name, yaw, self.trig_calls, peek(state, record, 48)))
                self.trig_calls += 1
                values.append(self.component.call(s[symbol], yaw))
            dimensions = (
                (1000 * values[0] >> 12) - (10 * values[1] >> 12),
                500,
                (10 * values[2] >> 12) + (1000 * values[3] >> 12),
            )
            half(state, record + 26, 0x1200)
        elif kind in (6, 7):
            dimensions = (1000, 5, 1000)
            half(state, record + 26, 0x1200)
        elif kind == 14:
            dimensions = (30, 4000, 30)
        elif kind in (11, 13, 15):
            height = self.value(active() + 118, "<H") + 300
            if kind == 11:
                quadrant = (self.value(active() + 114, "<H") >> 10) & 3
                dimensions = (
                    (1000, height, 500) if quadrant % 2 == 0 else (500, height, 1000)
                )
            else:
                width = 1000 if kind == 13 else 500
                dimensions = (width, height, width)
        patch(state, record + 28, struct.pack("<3h", *map(short, dimensions)))

    def unregister(self, index):
        s = self.symbols
        self.emit(("unregister", index))
        part = self.value(s["MapDynamicObjects"], "<I") + index * 120
        if (
            index < self.value(s["MapDynamicObjectCount"])
            and self.value(part + 86) != -1
        ):
            self.collision(part, 0)

    def draw_model(self, model):
        self.emit(("model", model, peek(self.state, model, 180)))

    def breaking(self, obj):
        if obj != OBJECT:
            raise ValueError(
                "broken resource fixture owns the first object's heap lifecycle"
            )
        age = self.value(obj + 106)
        if age == 1:
            self.first_breaking_tick()
        elif age > 80:
            self.free(self.value(obj + 108, "<I"))
            for offset, val in ((106, 0), (104, 0), (116, -1), (112, -1)):
                half(self.state, obj + offset, val)
        else:
            model, remnant = self.model(), self.value(obj + 108, "<I")
            half(self.state, model + 172, 0)
            heading = self.value(self.value(remnant, "<I"), "<i")
            half(self.state, model + 174, heading)
            distance = age * 10 if age < 15 else 150
            for name, offset in (("rcos", 124), ("rsin", 116)):
                heading = self.value(
                    self.value(self.value(obj + 108, "<I"), "<I"), "<i"
                )
                value = self.component.call(self.symbols[name], signed(heading + 1024))
                delta = signed(signed(-value) * distance) >> 12
                word(
                    self.state,
                    model + offset,
                    self.value(obj + 88 + offset - 116, "<i") - delta,
                )
            if age >= 31:
                dy = 0
            elif age >= 10:
                dy = min(short((age - 10) * (age + 40)), 1000) - 1000
            else:
                dy = -1000
            word(self.state, model + 120, self.value(obj + 92, "<i") + dy)
            tilt = (
                1024
                if age >= 61
                else min(short((age - 20) * (divide(age - 20, 2) + 5)), 1024)
                if age >= 20
                else 0
            )
            half(self.state, model + 176, tilt)
            word(self.state, model + 4, 0)
            self.update(model + 92)
            self.draw_model(self.value(obj + 108, "<I"))
            self.draw_model(model)

    def draw(self, distance):
        s = self.symbols
        view = s["CameraReferenceView"]
        view_y = signed(self.value(view + 16, "<i") - self.value(view + 4, "<i"))
        index = 0
        while index < self.value(
            s["MapDynamicObjectCount" if self.dynamic else "MapStaticObjectCount"]
        ):
            obj = self.value(
                s["MapDynamicObjects" if self.dynamic else "MapStaticObjects"], "<I"
            ) + index * (120 if self.dynamic else 24)
            pos = obj + (88 if self.dynamic else 0)
            kind = self.value(obj + (116 if self.dynamic else 16))
            mode = 3 if self.dynamic and kind in (6, 7) else 1
            half(self.state, s["ModelDrawMode"], mode)
            if not self.dynamic and kind < 0:
                index = short(index + 1)
                continue
            y = signed(
                self.value(pos + 4, "<i")
                - self.value(
                    self.value(self.value(s["CameraActor"], "<I") + 44, "<I") + 4, "<i"
                )
            )
            if self.dynamic and kind > 9 and kind != 18 and self.value(obj + 104):
                half(self.state, obj + 106, self.value(obj + 106) + 1)
            model_index = self.value(obj + 112) if self.dynamic else kind
            hidden = model_index < 0
            if not hidden:
                model = self.value(s["TrialMapObjectModels"] + model_index * 4, "<I")
                height = self.value(self.value(model, "<I"), "<i")
                if height >= 700:
                    half(self.state, s["ModelDrawMode"], mode | 0x8000)
                elif view_y > 1500:
                    hidden = self.value(view + 4, "<i") > self.value(pos + 4, "<i")
                elif view_y < -1500:
                    hidden = self.value(view + 4, "<i") < self.value(pos + 4, "<i")
                if not hidden:
                    actor = self.value(self.value(s["CameraActor"], "<I") + 44, "<I")
                    x = signed(self.value(pos, "<i") - self.value(actor, "<i"))
                    z = signed(self.value(pos + 8, "<i") - self.value(actor + 8, "<i"))
                    extent = max(signed(abs(a)) for a in (x, y, z))
                    large = not self.dynamic and height >= 2000
                    limit = (
                        signed(distance) if large else divide(signed(distance * 3), 4)
                    )
                    hidden = extent > limit
                    if not hidden and not large and extent > 3000:
                        hidden = not self.screen(
                            (
                                self.value(pos, "<i") - self.value(view, "<i"),
                                self.value(pos + 4, "<i")
                                - self.value(self.value(model, "<I"), "<i")
                                - self.value(view + 4, "<i"),
                                self.value(pos + 8, "<i") - self.value(view + 8, "<i"),
                            )
                        )
                    if self.dynamic and self.value(obj + 112) < 0:
                        hidden = True
            if hidden:
                if self.dynamic:
                    self.unregister(index)
            else:
                if self.dynamic and self.value(obj + 116) != -1:
                    # These are the original/draft drawing caller's live
                    # S4/S3/S0 values on unhandled registration kinds.
                    self.register(index, (view_y, view, obj))
                if (
                    self.dynamic
                    and self.value(obj + 116) == 14
                    and self.value(obj + 104)
                ):
                    self.breaking(obj)
                else:

                    def current_model():
                        return self.value(
                            s["TrialMapObjectModels"]
                            + self.value(obj + (112 if self.dynamic else 16)) * 4,
                            "<I",
                        )

                    for axis in range(3):
                        word(
                            self.state,
                            current_model() + 116 + axis * 4,
                            self.value(pos + axis * 4, "<i"),
                        )
                    if self.dynamic:
                        half(self.state, current_model() + 172, 0)
                    half(
                        self.state,
                        current_model() + 174,
                        self.value(obj + (114 if self.dynamic else 18)),
                    )
                    half(self.state, current_model() + 176, 0)
                    word(self.state, current_model() + 4, 0)
                    self.update(current_model() + 92)
                    self.draw_model(current_model())
                    if self.dynamic and self.value(obj + 116) == 18:
                        local = STACK - (40 if self.frame else 0) - 64 + 16
                        patch(self.state, local, peek(self.state, obj + 24, 16))
                        variant = self.value(obj + 118)
                        offset = {0x10: 2150, 0x20: 900, 0x70: 1150, 0x30: 500}.get(
                            variant
                        )
                        if offset is not None:
                            word(
                                self.state,
                                local + 4,
                                self.value(pos + 4, "<i") - offset,
                            )
                        if variant == 0x30:
                            angle = self.value(obj + 114)
                            axis, delta = (
                                (8, -500)
                                if angle == 0
                                else (0, -500)
                                if angle == 1024
                                else (8, 500)
                                if angle == 2048
                                else (0, 500)
                            )
                            word(
                                self.state,
                                local + axis,
                                self.value(local + axis, "<i") + delta,
                            )
                        self.flame(local, variant, 1024, obj + 106)
            index = short(index + 1)

    def flame(self, position, kind, scale, phase):
        s, state = self.symbols, self.state
        sprite, part = self.flame_stack + 16, self.flame_stack + 56
        self.emit(("clear", part, 0, 88))
        patch(state, part, bytes(88))
        patch(state, sprite, peek(state, s["FlameSprites"] + 4 * 36, 36))
        patch(state, part + 24, peek(state, position, 12))
        scale = 4096 if kind == 0x20 else 2048 if kind == 0x30 else signed(scale)
        self.update(part)
        self.emit(("project", part, peek(state, part, 88), peek(state, sprite, 36)))
        depth, xy = self.projection
        if xy is not None:
            patch(state, sprite + 4, struct.pack("<2h", *map(short, xy)))
        if depth > 0:
            denominator = signed(depth * 4)
            if not denominator:
                return True
            size = short(divide(signed(scale * 3600), denominator))
            half(state, sprite + 28, 32767 if size < 0 else size)
            half(state, sprite + 30, 32767 if size < 0 else size)
            self.emit(("sprite", short(depth), peek(state, sprite, 36)))
            half(state, phase, (self.value(phase) + 1) & ~128)
        if (
            depth <= 0
            or self.value(s["PreviousMapFlameCollision"], "<i")
            == self.value(phase) >> 8
        ):
            half(state, phase, 0)
        elif (
            self.value(phase) & 127 > 45 and self.value(s["MapFlameContact"] + 86) == -1
        ):
            global_part = s["MapFlameContact"]
            patch(state, global_part + 24, peek(state, position, 12))
            patch(state, global_part + 80, bytes(6))
            word(state, global_part, 0)
            self.update(global_part)
            half(state, global_part + 86, -1)
            slot = self.collision(global_part, 1)
            record = s["ActorCollisions"] + slot * 48
            patch(
                state,
                record + 28,
                struct.pack(
                    "<3h", *((150, 100, 150) if kind == 0 else (500, 300, 500))
                ),
            )
            word(state, record + 36, 0)
            half(state, record + 26, 0x5061)
            half(
                state,
                phase,
                self.value(phase, "<B") | (self.value(global_part + 86) << 8),
            )
        return False

    def step(self, distance=16000, kind=0, scale=1024):
        self.events.clear()
        self.trig_calls = 0
        for machine in self.machines:
            machine.events.clear()
            machine.trig_calls = 0
        if self.frame:
            part = self.symbols["MapFlameContact"]
            if self.value(part + 86) != -1:
                word(
                    self.state,
                    self.symbols["PreviousMapFlameCollision"],
                    self.value(part + 86),
                )
                half(self.state, self.symbols["ModelCollisionCursor"], -1)
                self.collision(part, 0)
            self.draw(distance)
            # Actual contacts/actions have no active work in this flame scene;
            # their local vector initialization overwrites the caller's old local.
            patch(self.state, STACK - 88, struct.pack("<4i", 0, -128, 0, 0))
            trap = False
        elif self.flame_only:
            trap = self.flame(POSITION, kind, scale, PHASE)
        else:
            trap = self.draw(distance)
        for machine in self.machines:
            try:
                if self.frame:
                    machine.checked_call(self.symbols["DrawMapObjects"], distance)
                elif self.flame_only:
                    machine.checked_call(
                        self.symbols["DrawMapObjectFlame"], POSITION, kind, scale, PHASE
                    )
                else:
                    machine.checked_call(
                        self.symbols[
                            "DrawDynamicMapObjects"
                            if self.dynamic
                            else "DrawStaticMapObjects"
                        ],
                        distance,
                    )
            except DivisionTrap:
                if not trap:
                    raise ValueError("unexpected trial flame division trap") from None
            else:
                if trap:
                    raise ValueError("missing trial flame division trap")
            if machine.events != self.events:
                mismatch = next(
                    (i, a, b)
                    for i, (a, b) in enumerate(
                        itertools.zip_longest(machine.events, self.events)
                    )
                    if a != b
                )
                raise ValueError(f"trial rendering event differs: {mismatch}")
        verify(self.machines, self.state)
        return bool(trap)


def drawing_checks(machines, component, symbols):
    cases = [
        dict(
            dynamic=dynamic,
            height=height,
            target=(0, pitch, 10000),
            position=(0, y, 100, -99),
        )
        for dynamic, height, pitch, y in itertools.product(
            (False, True),
            (-0x80000000, -1, 699, 700, 1999, 2000, 0x7FFFFFFF),
            (-1501, -1500, 0, 1500, 1501),
            (-1, 0, 1),
        )
    ]
    cases += [
        dict(
            dynamic=dynamic,
            position=position,
            height=height,
            distance=distance,
            replies=(reply,),
        )
        for dynamic, position, height, distance, reply in itertools.product(
            (False, True),
            (
                (3000, 0, 0, 123),
                (3001, 0, 0, 123),
                (12000, 0, 0, 123),
                (12001, 0, 0, 123),
                (16000, 0, 0, 123),
                (16001, 0, 0, 123),
            ),
            (100, 1999, 2000),
            (16000,),
            (0, 1, 0x10000, 0x10001),
        )
    ]
    cases += [
        dict(dynamic=dynamic, distance=distance, position=position, height=height)
        for dynamic, distance, position, height in itertools.product(
            (False, True),
            (-0x80000000, -7, -1, 0, 1, 0x7FFFFFFF),
            ((0, 0, 0, -1), (-0x80000000, 0x7FFFFFFF, 65536, -1)),
            (699, 2000),
        )
    ]
    cases += [
        dict(dynamic=dynamic, count=count)
        for dynamic, count in itertools.product((False, True), (-32768, -1, 0, 4))
    ]
    cases += [dict(kind=kind) for kind in (-32768, -1, 0x8010, 0x8011, 1)]
    cases += [
        dict(
            dynamic=True,
            kind=kind,
            phase=0 if kind == 14 else 32767,
            action=action,
            model=model,
        )
        for kind, action, model in itertools.product(
            (-32768, -1, 0, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 19, 20, 32767),
            (0, 1),
            (-1, 0),
        )
    ]
    cases += [
        dict(dynamic=True, kind=18, variant=variant, yaw=yaw, phase=45)
        for variant, yaw in itertools.product(
            (-32768, -1, 0, 0x10, 0x20, 0x30, 0x70, 0x7FFF), (0, 1024, 2048, 3072, -1)
        )
    ]
    cases += [
        dict(dynamic=dynamic, change=change)
        for dynamic, change in itertools.product(
            (False, True),
            ("model", "kind", "shrink", "grow", "list", "projection", "register"),
        )
    ]
    for options in cases:
        setup = dict(options)
        distance = setup.pop("distance", 16000)
        try:
            Scene(machines, component, symbols, **setup).step(distance)
        except Exception as error:
            raise ValueError(f"trial drawing case failed: {options}") from error
    return len(cases)


def flame_checks(machines, component, symbols):
    cases = [
        dict(kind=kind, phase=phase, depth=depth)
        for kind, phase, depth in itertools.product(
            (0, 1, 0x10, 0x20, 0x30, 0x70, -1),
            (-32768, -257, -1, 0, 44, 45, 46, 126, 127, 128, 255, 32767),
            (-0x80000000, -1, 0, 1, 16, 32768, 0x20000000, 0x40000000, 0x7FFFFFFF),
        )
    ]
    cases += [
        dict(kind=kind, phase=45, scale=scale)
        for kind, scale in itertools.product(
            (0, 0x20, 0x30), (-0x80000000, -1, 0, 1, 1023, 1280, 4096, 0x7FFFFFFF)
        )
    ]
    cases += [
        dict(phase=phase, previous=previous, slot=slot, collision_count=count)
        for phase, previous, slot, count in itertools.product(
            (45, 0x082D, -211), (-1, 0, 8), (-2, -1, 0, 63), (-1, 0, 63)
        )
    ]
    cases += [
        dict(phase=45, change=change)
        for change in ("clear", "project", "sprite", "collision", "global_update")
    ]
    traps = 0
    for options in cases:
        setup = dict(options)
        kind, scale = setup.pop("kind", 0), setup.pop("scale", 1024)
        try:
            traps += Scene(machines, component, symbols, flame=True, **setup).step(
                kind=kind, scale=scale
            )
        except Exception as error:
            raise ValueError(f"trial flame case failed: {options}") from error
    return len(cases), traps


def registration_step(scene, index, saved, remove=False):
    scene.events.clear()
    scene.trig_calls = 0
    if remove:
        scene.unregister(index)
    else:
        scene.register(index, (saved[4], saved[3], saved[0]))
    for machine in scene.machines:
        machine.events.clear()
        machine.trig_calls = 0
        for register, value in zip(SAVED, saved):
            machine.cpu.reg_write(register, value)
        machine.call(
            scene.symbols[
                "UnregisterMapObjectCollision"
                if remove
                else "RegisterMapObjectCollision"
            ],
            index,
        )
        if (
            machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != STACK
            or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != machine.gp
            or [machine.cpu.reg_read(register) for register in SAVED] != list(saved)
        ):
            raise ValueError("trial object registration failed to preserve its ABI")
        if machine.events != scene.events:
            raise ValueError(
                f"trial object registration calls differ: {machine.events} != {scene.events}"
            )
    verify(scene.machines, scene.state)


def registration_checks(machines, component, symbols):
    patterns = (
        tuple(0x12340000 + i * 17 for i in range(9)),
        tuple(0xFFFF8000 + i * 19 for i in range(9)),
        (0x7FFFFFFF, 0, 0x80000000, 0xAAAAFFFF, 0xBBBB8000, 5, 6, 7, 8),
    )
    cases = [
        dict(kind=kind, variant=variant, yaw=yaw)
        for kind, variant, yaw in itertools.product(
            (4, 5, 6, 7, 11, 13, 14, 15),
            (-32768, -301, -300, -1, 0, 32467, 32767),
            (-32768, -4097, -3073, -1, 0, 1023, 1024, 2047, 2048, 3071, 3072, 32767),
        )
    ]
    cases += [
        dict(kind=kind, saved=saved)
        for kind, saved in itertools.product(
            (-32768, -2, -1, 0, 1, 2, 3, 8, 9, 10, 12, 16, 17, 19, 20, 32767),
            patterns,
        )
    ]
    cases += [
        dict(kind=kind, object_slot=slot, collision_count=count)
        for kind, slot, count in itertools.product(
            (0, 5, 14, 18), (-32768, -2, -1, 0, 63), (-1, 0, 63, 64)
        )
    ]
    cases += [
        dict(index=index, count=count, kind=kind)
        for index, count, kind in itertools.product(
            (-65536, -1, 0, 1, 65536, 0x40000000), (-32768, 0, 1, 32767), (5, 11, 18)
        )
    ]
    cases += [dict(change=change, kind=5) for change in ("allocation", "yaw", "slot")]
    for options in cases:
        setup = dict(options)
        saved, index = setup.pop("saved", patterns[0]), setup.pop("index", 0)
        change = setup.pop("change", None)
        setup.setdefault("object_slot", -1)
        scene = Scene(machines, component, symbols, **setup)
        word(scene.state, symbols["MapDynamicObjects"], OBJECT - index * 120)
        if change == "allocation":
            scene.mutations[("collision",)] = [
                (symbols["MapDynamicObjects"], struct.pack("<I", OTHER_DYNAMIC)),
                (OTHER_DYNAMIC + 114, struct.pack("<3h", 1024, 11, 32767)),
            ]
        elif change == "yaw":
            scene.mutations[("cos", 0)] = [(OBJECT + 114, struct.pack("<h", -32768))]
            scene.mutations[("sin", 1)] = [(OBJECT + 114, struct.pack("<h", 1025))]
            scene.mutations[("cos", 2)] = [
                (symbols["MapDynamicObjects"], struct.pack("<I", OTHER_DYNAMIC)),
                (OTHER_DYNAMIC + 114, struct.pack("<3h", -3073, 18, -1234)),
            ]
        elif change == "slot":
            scene.mutations[("collision",)] = [(OBJECT + 86, struct.pack("<h", 17))]
        scene.install()
        try:
            registration_step(scene, index, saved)
        except Exception as error:
            raise ValueError(f"trial object registration failed: {options}") from error

    steps = 0
    for kind, count in itertools.product((0, 4, 5, 7, 11, 14, 18), (0, 62)):
        scene = Scene(
            machines,
            component,
            symbols,
            kind=kind,
            object_slot=-1,
            collision_count=count,
        )
        for remove in (False, False, True, True, False, False, True):
            registration_step(scene, 0, patterns[0], remove)
            steps += 1
    return len(cases), steps


def visibility_lifetimes(machines, component, symbols):
    ticks, allocations, removals = 0, 0, 0
    for kind in (0, 4, 5, 6, 7, 11, 13, 14, 15, 18, 19):
        scene = Scene(
            machines,
            component,
            symbols,
            dynamic=True,
            frame=True,
            kind=kind,
            phase=0,
            object_slot=-1,
            variant=123,
            position=(0, 0, 1000, 9876),
        )
        for tick in range(90):
            # Consecutive visible calls retain a collider. The last two frames
            # of each group hide the object, removing it once before re-entry.
            scene.step(16000 if tick % 10 < 8 else 0)
            ticks += 1
            allocations += sum(
                event[0] == "collision" and event[2] == 1 for event in scene.events
            )
            removals += sum(
                event[0] == "collision" and event[2] == 0 for event in scene.events
            )
    return ticks, allocations, removals


def carried(machines, component, symbols):
    ticks, allocations = 0, 0
    for yaw in (-32768, -1, 0, 1024, 32767):
        scene = Scene(
            machines,
            component,
            symbols,
            dynamic=True,
            kind=14,
            action=1,
            phase=0,
            yaw=yaw,
            position=(-0x80000000, 0x7FFFFFFF, -1234567, -9876),
            height=2000,
        )
        # Keep the camera owner at the object to expose the wrapped animation,
        # while bypassing screen projection with zero relative distance.
        patch(scene.state, POSITION, peek(scene.state, OBJECT + 88, 16))
        scene.install()
        for tick in range(84):
            scene.step()
            ticks += 1
            allocations += sum(event[0] == "allocate" for event in scene.events)
        if scene.value(OBJECT + 112) != -1 or scene.value(OBJECT + 116) != -1:
            raise ValueError("trial broken object did not retire")
        for machine in machines:
            expect_layout(machine, [(1022, False)], symbols)
    frame_ticks, flame_allocations = 0, 0
    for variant in (0, 0x20, 0x30):
        scene = Scene(
            machines,
            component,
            symbols,
            dynamic=True,
            kind=18,
            phase=0,
            variant=variant,
            frame=True,
        )
        ignition_ticks = []
        for tick in range(180):
            depth = 0 if 20 <= tick < 25 else 16
            scene.projection = (depth, (137, -211))
            for machine in machines:
                machine.projection = scene.projection
            scene.step()
            frame_ticks += 1
            created = sum(
                event[0] == "collision" and event[2] == 1 for event in scene.events
            )
            flame_allocations += created
            if created:
                ignition_ticks.append(tick)
        if (
            ignition_ticks != [70, 117, 164]
            or scene.value(symbols["ActorCollisionCount"]) != 11
        ):
            raise ValueError("trial carried flame allocation cadence differs")
    if allocations != 20 or flame_allocations != 9:
        raise ValueError(
            f"trial carried model/flame lifecycle differs: {allocations, flame_allocations}"
        )
    return ticks, frame_ticks, allocations, flame_allocations


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    symbols = bindings()
    symbols["MemoryBase"] = 0x800DB000
    sources = independent_sources(symbols)
    start = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    for name, function, size, gp in (
        (
            "map_object_static",
            "DrawStaticMapObjects",
            1032,
            ("MapStaticObjectCount", "MapStaticObjects"),
        ),
        (
            "map_object_dynamic",
            "DrawDynamicMapObjects",
            1420,
            ("MapDynamicObjectCount", "MapDynamicObjects"),
        ),
        (
            "map_object_collision",
            "RegisterMapObjectCollision",
            600,
            ("MapDynamicObjects",),
        ),
    ):
        code = compile_fixture(
            ROOT / f"nonmatching/trial.exe/{name}.c", start, gp, target="trial.exe"
        )
        if len(code) != size:
            raise ValueError(f"trial rendering draft extent changed: {name}")
        sources.append((start, code, [(symbols[function], 0)]))
        start = (start + len(code) + 15) & ~15
    gp = int(specs["trial.exe"]["gp"], 0)
    machines = [RenderingMachine(image, symbols, gp) for image in (original, rebuilt)]
    machines.append(RenderingMachine(rebuilt, symbols, gp, sources))
    component = ThinkingMachine(original, gp=gp, sqrt_address=symbols["SquareRoot0"])
    resources = check_resources(machines, component, symbols)
    print(
        f"Trial remnants: {resources} resource cases pass with actual allocator/rotation",
        flush=True,
    )
    registrations, registration_ticks = registration_checks(
        machines, component, symbols
    )
    print(
        f"Trial object collision: {registrations} registration cases and {registration_ticks} carried register/remove steps pass with actual collision allocation and trigonometry",
        flush=True,
    )
    drawing = drawing_checks(machines, component, symbols)
    print(
        f"Trial static/dynamic drawing: {drawing} cases pass, including both C drafts",
        flush=True,
    )
    flames, traps = flame_checks(machines, component, symbols)
    print(
        f"Trial flames: {flames} cases pass, including {traps} division traps",
        flush=True,
    )
    ticks, frames, allocations, collisions = carried(machines, component, symbols)
    visibility, created, removed = visibility_lifetimes(machines, component, symbols)
    print(
        f"Trial object visibility: {visibility} full frames / {created} collision allocations / {removed} removals pass with actual registration, contacts and actions",
        flush=True,
    )
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("trial rendering callback totals differ")
    print(
        f"Trial rendering: {ticks} breaking ticks / {allocations} allocations and {frames} full object frames / {collisions} flame allocations pass with {len(sources)} independently linked units; calls={dict(machines[0].totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
