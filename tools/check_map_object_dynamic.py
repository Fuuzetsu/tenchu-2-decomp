#!/usr/bin/env python3
"""Check dynamic-object drawing, collision lifetime and kind-14 breakage.

Reuses the owned MIPS/model/object fixtures. Collision registration/removal and
scalar SDK transforms execute. Model/screen/flame output and remnant resource
creation/release are explicit boundaries; these cases do not establish play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_actor_thinking import ThinkingMachine
from check_collision_iterator import ALLOCATE
from check_effect_pool import patch, verify, word
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_map_culling import ALTERNATE, CAMERA_ACTOR, VIEW
from check_map_models import owned
from check_map_object_drawing import (
    ACTOR,
    FLAME,
    HEADERS,
    MODE,
    MODEL_DATA,
    OBJECTS,
    OTHER_OBJECTS,
    OTHER_POINTERS,
    POINTERS,
    POSITION,
    ROTATE,
    ROTATE_PART,
    DrawingMachine,
)
from check_map_objects import COUNT, DIMENSIONS, DYNAMIC, MODELS, REGISTER, UNREGISTER
from check_map_objects import number
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

DRAW, BREAKING, CREATE, FREE = 0x80050DB8, 0x800509BC, 0x800503B0, 0x8005081C
BOUNDS, CELLS, REMNANT, REMNANT_HEADER = 0x80156008, 0x80157008, 0x80158008, 0x80159008
CELL_POINTER, SOUND = 0x8008EB50, 0x8001ECB4
DRAFT, BREAKING_DRAFT = 0x801C0000, 0x801B0000
GP = (
    "MapDynamicObjectCount",
    "MapDynamicObjects",
    "MapObjectModels",
    "MapObjectDimensions",
)


class DynamicMachine(DrawingMachine):
    def __init__(self, image, drafts=()):
        super().__init__(image)
        self.entry, self.breaking_entry = DRAW, BREAKING
        self.break_actual = False
        for entry, code in drafts:
            put(self, entry, code)
        if drafts:
            self.entry, self.breaking_entry = DRAFT, BREAKING_DRAFT
        for entry in (REGISTER, UNREGISTER, ALLOCATE, BREAKING, CREATE, FREE, SIN, COS):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        skip = address in (BREAKING, CREATE, FREE, FLAME)
        if address in (REGISTER, UNREGISTER):
            event = (
                "register" if address == REGISTER else "unregister",
                signed(args[0]),
            )
        elif address == ALLOCATE:
            event = ("collision", args[0], short(args[1]))
        elif address == BREAKING:
            if self.break_actual:
                if self.breaking_entry != BREAKING:
                    cpu.reg_write(mips.UC_MIPS_REG_PC, self.breaking_entry)
                return
            event = ("breaking", args[0], get(self, args[0], 120))
        elif address == CREATE:
            event = ("create_remnant", args[0], get(self, args[0], 120))
            cpu.reg_write(mips.UC_MIPS_REG_V0, REMNANT)
        elif address == FREE:
            event = ("free_remnant", args[0])
        elif address in (SIN, COS):
            event = ("trig", address, signed(args[0]))
        elif address == FLAME:
            event = (
                "flame",
                signed(args[1]),
                signed(args[2]),
                args[3],
                read(self, args[0], "<4i"),
            )
        else:
            return super().boundary(cpu, address, size, data)
        self.events.append(event)
        for target, contents in self.mutations.get(event[0], ()):
            put(self, target, contents)
        if skip:
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def scene(
    objects,
    *,
    camera,
    target,
    actor,
    alternate,
    count,
    heights,
    bounds,
    count_slots,
    cell_flags,
    remnant_yaw,
):
    expected = owned(
        (),
        (
            (OBJECTS - 8, 4 * 120 + 16),
            (OTHER_OBJECTS - 8, 4 * 120 + 16),
            (POINTERS - 8, 32),
            (OTHER_POINTERS - 8, 32),
            (MODEL_DATA - 8, 3 * 256 + 16),
            (HEADERS - 8, 3 * 32 + 16),
            (ACTOR - 8, 376),
            (POSITION - 8, 32),
            (ALTERNATE - 8, 64),
            (VIEW - 8, 48),
            (MODE - 8, 20),
            (CAMERA_ACTOR - 8, 20),
            (CELL_POINTER - 8, 20),
            (BOUNDS - 8, 3 * 12 + 16),
            (CELLS - 8, 48),
            (COLLISIONS - 8, 64 * 48 + 16),
            (COLLISION_COUNT - 8, 20),
            (REMNANT - 8, 196),
            (REMNANT_HEADER - 8, 48),
        ),
    )
    for address, value in (
        (DYNAMIC, OBJECTS),
        (MODELS, POINTERS),
        (DIMENSIONS, BOUNDS),
        (CELL_POINTER, CELLS),
        (CAMERA_ACTOR, ACTOR),
        (ACTOR + 44, POSITION),
        (REMNANT, REMNANT_HEADER),
        (REMNANT_HEADER, remnant_yaw),
    ):
        word(expected, address, value)
    half(expected, COUNT + 2, len(objects) if count is None else count)
    half(expected, ALTERNATE, alternate)
    half(expected, COLLISION_COUNT, count_slots)
    patch(expected, VIEW, struct.pack("<6i", *map(signed, (*camera, *target))))
    patch(expected, POSITION, struct.pack("<3i", *map(signed, actor)))
    for i in range(3):
        word(expected, POINTERS + i * 4, MODEL_DATA + i * 256)
        word(expected, OTHER_POINTERS + i * 4, MODEL_DATA + (2 - i) * 256)
        word(expected, MODEL_DATA + i * 256, HEADERS + i * 32)
        word(expected, HEADERS + i * 32, heights[i])
        patch(expected, BOUNDS + i * 12, struct.pack("<6h", *map(short, bounds)))
    for i in range(16):
        half(expected, CELLS + i * 2, cell_flags)
    for i in range(4):
        values = dict(
            position=(100, 200, 4000),
            kind=0,
            model=0,
            action=0,
            state=0,
            yaw=317,
            pad=0,
            slot=-1,
            cell=0,
        )
        values.update(objects[i] if i < len(objects) else dict(model=-1))
        for base in (OBJECTS, OTHER_OBJECTS):
            address = base + i * 120
            patch(
                expected,
                address + 88,
                struct.pack("<4i", *map(signed, (*values["position"], values["pad"]))),
            )
            patch(expected, address + 24, struct.pack("<4i", 17, -29, 41, -53))
            half(expected, address + 86, values["slot"])
            half(expected, address + 104, values["action"])
            half(expected, address + 106, values["state"])
            word(expected, address + 108, REMNANT)
            patch(
                expected,
                address + 112,
                struct.pack(
                    "<4h",
                    *map(
                        short,
                        (
                            values["model"],
                            values["yaw"],
                            values["kind"],
                            values["cell"],
                        ),
                    ),
                ),
            )
    return expected


class ExpectedDrawing:
    def __init__(self, expected, math, mutations):
        self.state, self.math, self.mutations = expected, math, mutations
        self.events = []

    def value(self, address, fmt="<h"):
        return number(self.state, address, fmt)

    def emit(self, event):
        self.events.append(event)
        for address, contents in self.mutations.get(event[0], ()):
            patch(self.state, address, contents)

    def model(self, object):
        return self.value(self.value(MODELS, "<I") + self.value(object + 112) * 4, "<I")

    def trig(self, routine, angle):
        self.emit(("trig", routine, signed(angle)))
        return self.math.call(routine, angle)

    def update(self, part):
        self.emit(("update", part, peek(self.state, part, 88), self.value(MODE, "<H")))
        put(self.math, ROTATE_PART, peek(self.state, part, 88))
        self.math.call(ROTATE, ROTATE_PART + 80, ROTATE_PART + 4)
        patch(self.state, part + 4, get(self.math, ROTATE_PART + 4, 32))
        word(self.state, part, 0)

    def draw(self, model):
        self.emit(
            ("model", model, peek(self.state, model, 180), self.value(MODE, "<H"))
        )

    def collision(self, index, register):
        state, value = self.state, self.value
        self.emit(("register" if register else "unregister", index))

        def object():
            return value(DYNAMIC, "<I") + index * 120

        slot = value(object() + 86)
        if not register:
            if index < value(COUNT + 2) and slot != -1:
                target = object()
                self.emit(("collision", target, 0))
                if value(target + 86) >= 0:
                    flags = COLLISIONS + value(target + 86) * 48 + 26
                    half(state, flags, value(flags, "<H") | 0x400)
                    half(state, target + 86, -1)
            return
        if slot != -1:
            return
        target = object()
        self.emit(("collision", target, 1))
        slot = value(COLLISION_COUNT)
        half(state, COLLISION_COUNT, slot + 1)
        half(state, target + 86, slot)
        record = COLLISIONS + slot * 48
        patch(state, record, bytes(48))
        word(state, record, target)

        def bounds():
            return value(DIMENSIONS, "<I") + value(object() + 112) * 12

        width, depth = value(bounds() + 8), value(bounds() + 10)
        if value(object() + 116) == 5:
            terms = [
                self.trig(routine, value(object() + 114))
                for routine in (COS, SIN, COS, SIN)
            ]
            width, depth = (
                short((width * terms[0] >> 12) - (depth * terms[1] >> 12)),
                short((depth * terms[2] >> 12) + (width * terms[3] >> 12)),
            )
        else:
            width = depth = max(width, depth)
        patch(
            state,
            record + 28,
            struct.pack("<3h", width, short(300 - value(bounds() + 6)), depth),
        )
        half(
            state,
            record + 26,
            0x1200 if value(object() + 116) in (5, 6, 7, 20) else 0x1000,
        )
        word(state, record + 36, object())

    def breaking(self, object):
        state, value = self.state, self.value
        if value(object + 106) == 1:
            self.emit(("create_remnant", object, peek(state, object, 120)))
            word(state, object + 108, REMNANT)
            for axis in range(3):
                word(
                    state,
                    self.model(object) + 116 + axis * 4,
                    value(object + 88 + axis * 4, "<i"),
                )
            half(state, self.model(object) + 172, 0)
            half(state, self.model(object) + 174, value(object + 114))
            half(state, self.model(object) + 176, 0)
            word(state, self.model(object) + 4, 0)
            self.update(self.model(object) + 92)
            self.draw(self.model(object))
            return
        if value(object + 106) > 80:
            self.emit(("free_remnant", value(object + 108, "<I")))
            for offset, contents in ((106, 0), (104, 0), (116, -1), (112, -1)):
                half(state, object + offset, contents)
            return
        if value(object + 106) == 30:
            self.emit(
                (
                    "sound",
                    object + 88,
                    0x2D,
                    struct.unpack("<4i", peek(state, object + 88, 16)),
                )
            )
        model = self.model(object)
        half(state, model + 172, 0)

        def yaw():
            return value(value(value(object + 108, "<I"), "<I"), "<i")

        half(state, model + 174, yaw())
        ramp = value(object + 106) < 15
        for axis, routine in ((2, COS), (0, SIN)):
            factor = -self.trig(routine, signed(yaw() + 1024))
            if ramp:
                movement = signed(signed(factor * value(object + 106)) * 10) >> 12
            else:
                movement = signed(factor * 150) >> 12
            word(
                state,
                model + 116 + axis * 4,
                signed(value(object + 88 + axis * 4, "<i") - movement),
            )
        age = value(object + 106)
        y = value(object + 92, "<i")
        if age < 31:
            y = signed(
                y
                - 1000
                + (min(1000, short((age - 10) * (age + 40))) if age >= 10 else 0)
            )
        word(state, model + 120, y)
        age = value(object + 106)
        tilt = (
            1024
            if age >= 61
            else min(1024, short((age - 20) * (divide(age - 20, 2) + 5)))
            if age >= 20
            else 0
        )
        half(state, model + 176, tilt)
        word(state, model + 4, 0)
        self.update(model + 92)
        self.draw(value(object + 108, "<I"))
        self.draw(model)

    def dynamic(self, distance, replies, break_actual=False):
        state, value = self.state, self.value
        view_y = signed(value(VIEW + 16, "<i") - value(VIEW + 4, "<i"))
        i, probe = 0, 0
        while i < value(COUNT + 2):
            object = value(DYNAMIC, "<I") + i * 120
            half(state, MODE, 3 if value(object + 116) in (6, 7) else 1)
            position = struct.unpack("<3i", peek(state, object + 88, 12))
            origin_address = (
                value(value(CAMERA_ACTOR, "<I") + 44, "<I")
                if value(ALTERNATE) == 0
                else VIEW + 12
            )
            origin = struct.unpack("<3i", peek(state, origin_address, 12))
            delta = [signed(a - b) for a, b in zip(position, origin)]
            absolute = [signed(abs(v)) for v in delta]
            kind = value(object + 116)
            if kind > 9 and kind != 18 and value(object + 104):
                half(state, object + 106, value(object + 106) + 1)
            visible = value(object + 112) >= 0
            if visible:
                height = value(value(self.model(object), "<I"), "<i")
                if height >= 700:
                    half(state, MODE, value(MODE, "<H") | 0x8000)
                elif view_y > 1500:
                    visible = position[1] >= value(VIEW + 4, "<i")
                elif view_y < -1500 and not (
                    absolute[1] < 2200 and absolute[0] < 1500 and absolute[2] < 1500
                ):
                    visible = position[1] <= value(VIEW + 4, "<i")
            extent = max(absolute)
            visible = visible and extent <= divide(signed(distance * 3), 4)
            if visible and extent > 3000:
                camera = struct.unpack("<3i", peek(state, VIEW, 12))
                self.emit(
                    (
                        "screen",
                        short(position[0] - camera[0]),
                        short(position[1] - height - camera[1]),
                        short(position[2] - camera[2]),
                    )
                )
                visible = short(replies[probe % len(replies)]) != 0
                probe += 1
            visible = (
                visible
                and value(object + 112) >= 0
                and not value(value(CELL_POINTER, "<I") + value(object + 118) * 2, "<H")
                & 0xF000
            )
            if not visible:
                self.collision(i, False)
            else:
                if value(object + 116) not in (-1, 19):
                    self.collision(i, True)
                if value(object + 116) == 14 and value(object + 104):
                    if break_actual:
                        self.breaking(object)
                    else:
                        self.emit(("breaking", object, peek(state, object, 120)))
                else:
                    for axis in range(3):
                        word(
                            state,
                            self.model(object) + 116 + axis * 4,
                            value(object + 88 + axis * 4, "<i"),
                        )
                    half(
                        state,
                        self.model(object) + 172,
                        value(object + 100) if value(object + 116) == 9 else 0,
                    )
                    half(state, self.model(object) + 174, value(object + 114))
                    half(state, self.model(object) + 176, 0)
                    word(state, self.model(object) + 4, 0)
                    self.update(self.model(object) + 92)
                    self.draw(self.model(object))
                    if value(object + 116) == 18:
                        offset = value(
                            value(DIMENSIONS, "<I") + value(object + 112) * 12 + 2
                        )
                        point = list(struct.unpack("<4i", peek(state, object + 24, 16)))
                        point[1] = signed(value(object + 92, "<i") + offset * 2 - 150)
                        scale = (
                            1024
                            if offset == -500
                            else 768
                            if -100 < offset < 0
                            else 1536
                            if offset < -500
                            else 1280
                        )
                        kind = (
                            0x8000
                            if scale == 1280 and value(object + 100, "<i") == 0
                            else 0
                        )
                        self.emit(("flame", kind, scale, object + 106, tuple(point)))
            i += 1
        return probe


def drawing_case(
    machines,
    math,
    *,
    objects=({},),
    camera=(0, 0, 0),
    target=(0, 0, 10000),
    actor=(0, 0, 0),
    alternate=0,
    distance=16000,
    count=None,
    heights=(100, 699, 700),
    bounds=(11, -200, 31, -300, 400, 600),
    count_slots=3,
    cell_flags=0,
    replies=(1,),
    remnant_yaw=12345,
    change=None,
    breaking=False,
    coupled=False,
    ticks=1,
):
    expected = scene(
        objects,
        camera=camera,
        target=target,
        actor=actor,
        alternate=alternate,
        count=count,
        heights=heights,
        bounds=bounds,
        count_slots=count_slots,
        cell_flags=cell_flags,
        remnant_yaw=remnant_yaw,
    )
    mutations = {}
    if change == "screen_model":
        mutations["screen"] = [(OBJECTS + 112, struct.pack("<h", -1))]
    elif change == "screen_cell":
        mutations["screen"] = [(CELLS, struct.pack("<H", 0x8000))]
    elif change == "screen_state":
        mutations["screen"] = [(OBJECTS + 106, struct.pack("<h", 32767))]
    elif change == "register_list":
        mutations["register"] = [(DYNAMIC, struct.pack("<I", OTHER_OBJECTS))]
    elif change == "update_model":
        mutations["update"] = [(MODELS, struct.pack("<I", OTHER_POINTERS))]
    elif change == "draw_kind":
        mutations["model"] = [(OBJECTS + 116, struct.pack("<h", 18))]
    elif change == "camera":
        mutations["model"] = [
            (VIEW, struct.pack("<6i", 10, -10000, 20, 30, -20000, 40))
        ]
    elif change == "shrink":
        mutations["model"] = [(COUNT + 2, struct.pack("<h", 0))]
    elif change == "grow":
        mutations["model"] = [(COUNT + 2, struct.pack("<h", 4))]
    elif change == "create":
        mutations["create_remnant"] = [
            (OBJECTS + 112, struct.pack("<h", 2)),
            (OBJECTS + 114, struct.pack("<h", -32768)),
        ]
    elif change == "trig":
        mutations["trig"] = [
            (OBJECTS + 106, struct.pack("<h", -32768)),
            (REMNANT_HEADER, struct.pack("<i", -2147483648)),
        ]
    elif change == "sound":
        mutations["sound"] = [
            (OBJECTS + 112, struct.pack("<h", 2)),
            (OBJECTS + 106, struct.pack("<h", 31)),
        ]
    for machine in machines:
        machine.events.clear()
        machine.probes = 0
        machine.mutations, machine.replies = mutations, replies
        machine.break_actual = breaking or coupled
        for address, contents in expected.items():
            put(machine, address, bytes(contents))
    for tick in range(ticks):
        if tick and breaking:
            half(
                expected,
                OBJECTS + 106,
                number(expected, OBJECTS + 106, "<h") + 1,
                machines,
            )
        oracle = ExpectedDrawing(expected, math, mutations)
        if breaking:
            oracle.breaking(OBJECTS)
        else:
            probes = oracle.dynamic(signed(distance), replies, coupled)
        for machine in machines:
            machine.events.clear()
            machine.probes = 0
            machine.checked_call(
                machine.breaking_entry if breaking else machine.entry,
                OBJECTS if breaking else distance,
            )
            if machine.events != oracle.events:
                for i, (actual, wanted) in enumerate(
                    itertools.zip_longest(machine.events, oracle.events)
                ):
                    if actual != wanted:
                        raise ValueError(
                            f"dynamic/breaking event {i}: {actual} != {wanted}"
                        )
            if not breaking and machine.probes != probes:
                raise ValueError("dynamic screen-call count differs")
        verify(machines, expected)


def check_dynamic(machines, math):
    cases = [
        dict(objects=(dict(kind=kind, action=action, state=32767),))
        for kind, action in itertools.product(
            (-32768, -1, 0, 4, 5, 6, 7, 8, 9, 10, 14, 18, 19, 20, 32767), (0, 1, -1)
        )
    ]
    cases += [
        dict(objects=(dict(position=position, model=model),), target=(0, pitch, 10000))
        for position, model, pitch in itertools.product(
            (
                (0, 1, 4000),
                (0, -1, 4000),
                (1499, 2199, 1499),
                (1500, 2200, 1500),
                (-2147483648,) * 3,
            ),
            (-1, 0, 1, 2),
            (-1501, -1500, 0, 1500, 1501),
        )
    ]
    cases += [
        dict(objects=(dict(position=(0, 0, range)),), distance=distance)
        for range, distance in itertools.product(
            (0, 2999, 3000, 3001, 12000, 12001),
            (-2147483648, -1, 0, 4000, 16000, 0x55555555, 0x7FFFFFFF),
        )
    ]
    cases += [
        dict(objects=(dict(kind=18, pad=pad),), bounds=(11, offset, 31, -300, 400, 600))
        for pad, offset in itertools.product(
            (0, 1, 65536, -2147483648),
            (-32768, -501, -500, -499, -100, -99, -1, 0, 32767),
        )
    ]
    cases += [
        dict(objects=(dict(slot=slot, action=1, kind=14),), cell_flags=flags)
        for slot, flags in itertools.product(
            (-32768, -2, -1, 0, 63), (0, 0xFFF, 0x1000, 0x8000, 0xF000)
        )
    ]
    cases += [
        dict(alternate=alt, actor=(0, 0, 30000), target=(0, 0, 4000))
        for alt in (0, 1, -1)
    ]
    cases += [dict(replies=(reply,)) for reply in (-32768, -1, 0, 65536, 65537)]
    cases += [dict(count=count) for count in (-32768, -1, 0)]
    cases += [
        dict(objects=({}, {}), change=change)
        for change in (
            "screen_model",
            "screen_cell",
            "screen_state",
            "register_list",
            "update_model",
            "draw_kind",
            "camera",
            "shrink",
            "grow",
        )
    ]
    cases += [
        dict(count_slots=63),
        dict(objects=(dict(kind=14, action=1, state=0),), coupled=True, ticks=82),
    ]
    for options in cases:
        try:
            drawing_case(machines, math, **options)
        except Exception as error:
            raise ValueError(f"dynamic case failed: {options}") from error
    return len(cases)


def check_breaking(machines, math):
    cases = [
        dict(objects=(dict(kind=14, action=1, state=age),), remnant_yaw=yaw)
        for age, yaw in itertools.product(
            (
                -32768,
                -1,
                0,
                1,
                2,
                9,
                10,
                14,
                15,
                19,
                20,
                21,
                29,
                30,
                31,
                59,
                60,
                61,
                80,
                81,
                32767,
            ),
            (-2147483648, -32768, -1, 0, 1024, 65537, 0x7FFFFFFF),
        )
    ]
    cases += [
        dict(objects=(dict(kind=14, action=1, state=age),), change=change)
        for age, change in (
            (1, "create"),
            (1, "update_model"),
            (2, "trig"),
            (30, "sound"),
            (60, "update_model"),
        )
    ]
    cases += [dict(objects=(dict(kind=14, action=1, state=1),), ticks=81)]
    for options in cases:
        try:
            drawing_case(machines, math, breaking=True, **options)
        except Exception as error:
            raise ValueError(f"breaking case failed: {options}") from error
    return len(cases)


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before dynamic-object checks")
    drafts = (
        (DRAFT, compile_fixture(ROOT / "src/game.exe/map_object_dynamic.c", DRAFT, GP)),
        (
            BREAKING_DRAFT,
            compile_fixture(
                ROOT / "src/game.exe/map_object_breaking.c",
                BREAKING_DRAFT,
                ("MapObjectModels",),
            ),
        ),
    )
    machines = [
        DynamicMachine(original),
        DynamicMachine(rebuilt),
        DynamicMachine(rebuilt, drafts),
    ]
    math = ThinkingMachine(original)
    dynamic, breaking = check_dynamic(machines, math), check_breaking(machines, math)
    print(
        f"Dynamic objects: {dynamic} drawing/collision and {breaking} breaking cases pass retail/rebuilt/independent C, including complete 81/82-tick lifecycles"
    )


if __name__ == "__main__":
    main()
