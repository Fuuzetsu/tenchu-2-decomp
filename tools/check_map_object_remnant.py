#!/usr/bin/env python3
"""Check broken-model allocation, face/vertex selection and owned release.

The existing allocator, memory-copy and scalar SDK rotation execute. Full owned
heap/state and call order are compared; model submission is the only drawing
boundary. No GPU pixels or ordinary-play evidence is claimed.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_graphics import get, put
from check_map_models import owned
from check_map_object_drawing import MODEL_DRAW, ROTATE, ROTATE_PART, UPDATE
from check_map_object_dynamic import BREAKING, CREATE, FREE
from check_map_objects import MODELS, number
from check_memory import ALLOCATE, BASE, LAST_ALLOCATION, RELEASE, expect_layout
from check_sprite_spawns import half
from check_water_effects import peek

OBJECT, TABLE, MODEL_A, MODEL_B, HEADER_A, HEADER_B = (
    0x80130008,
    0x80130108,
    0x80131008,
    0x80132008,
    0x80133008,
    0x80134008,
)
FACES, VERTICES, ATTACKER, ROTATION = 0x8013500A, 0x80136018, 0x80137008, 0x80138008
COPY, DRAFT = 0x8007F960, 0x801A0000


class RemnantMachine(ThinkingMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.events, self.mutations, self.allocations = [], {}, 0
        self.routes = {} if code is None else {CREATE: DRAFT, FREE: DRAFT + 1132}
        if code is not None:
            put(self, DRAFT, code)
        for entry in (CREATE, FREE, ALLOCATE, RELEASE, COPY, UPDATE, MODEL_DRAW):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address == CREATE:
            event = ("create", args[0])
        elif address == FREE:
            event = ("free", args[0])
        elif address == ALLOCATE:
            event = ("allocate", args[0], self.allocations)
            self.allocations += 1
        elif address == RELEASE:
            event = ("release", args[0])
        elif address == COPY:
            event = ("copy", *args)
        elif address == UPDATE:
            event = ("update", args[0], get(self, args[0], 88))
        else:
            event = ("model", args[0], get(self, args[0], 180))
        self.events.append(event)
        for target, contents in self.mutations.get(
            event[:1] if address != ALLOCATE else ("allocate", event[2]), ()
        ):
            put(self, target, contents)
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
        elif address == MODEL_DRAW:
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedRemnant:
    def __init__(self, state, component, mutations):
        self.state, self.component, self.mutations = state, component, mutations
        self.events, self.allocations = [], 0

    def value(self, address, fmt="<h"):
        return number(self.state, address, fmt)

    def emit(self, event):
        self.events.append(event)
        key = ("allocate", event[2]) if event[0] == "allocate" else event[:1]
        for target, contents in self.mutations.get(key, ()):
            patch(self.state, target, contents)

    def memory(self, entry, argument):
        # The already verified allocator is a component oracle, not a new heap model.
        put(self.component, BASE - 8, peek(self.state, BASE - 8, 4112))
        put(self.component, LAST_ALLOCATION, peek(self.state, LAST_ALLOCATION, 4))
        result = self.component.call(entry, argument) & 0xFFFFFFFF
        patch(self.state, BASE - 8, get(self.component, BASE - 8, 4112))
        patch(self.state, LAST_ALLOCATION, get(self.component, LAST_ALLOCATION, 4))
        return result

    def allocate(self, size):
        self.emit(("allocate", size, self.allocations))
        self.allocations += 1
        return self.memory(ALLOCATE, size)

    def model(self):
        return self.value(self.value(MODELS, "<I") + self.value(OBJECT + 112) * 4, "<I")

    def update(self, part):
        self.emit(("update", part, peek(self.state, part, 88)))
        put(self.component, ROTATE_PART, peek(self.state, part, 88))
        self.component.call(ROTATE, ROTATE_PART + 80, ROTATE_PART + 4)
        patch(self.state, part + 4, get(self.component, ROTATE_PART + 4, 32))
        word(self.state, part, 0)

    def create(self):
        state, value = self.state, self.value
        self.emit(("create", OBJECT))
        source = value(self.model(), "<I")
        model = self.allocate(180)
        header = self.allocate(32)
        word(state, model, header)
        patch(state, header, peek(state, source, 32))
        patch(state, model + 4, peek(state, self.model() + 4, 88))
        patch(state, model + 92, peek(state, self.model() + 92, 88))
        half(state, header + 10, 3)
        faces = self.allocate(84)
        word(state, header + 12, faces)
        vertices = self.allocate(value(source + 8) * 8)
        word(state, header + 28, vertices)
        count = value(source + 8)
        self.emit(("copy", vertices, value(source + 28, "<I"), count * 8))
        patch(state, vertices, peek(state, value(source + 28, "<I"), count * 8))
        for i in range(value(source + 8)):
            if value(vertices + i * 8 + 2) == -2000:
                half(state, vertices + i * 8 + 2, -1000)
        copied = 0
        for i in range(value(source + 10)):
            face = value(source + 12, "<I") + i * 28
            offsets = struct.unpack("<4h", peek(state, face + 20, 8))
            heights = [
                value(value(source + 28, "<I") + (offset >> 3) * 8 + 2)
                for offset in offsets
            ]
            if 0 in heights[:3]:
                target = faces + copied * 28
                patch(state, target, peek(state, face, 28))
                for index, height in enumerate(heights):
                    if height:
                        address = target + 5 + index * 2
                        patch(
                            state, address, bytes([(value(address, "<B") + 17) & 255])
                        )
                copied += 1
            if copied == 3:
                break
        for axis in range(3):
            word(state, model + 116 + axis * 4, value(OBJECT + 88 + axis * 4, "<i"))
        half(state, model + 172, 0)
        half(state, model + 174, value(OBJECT + 114))
        half(state, model + 176, 0)
        word(state, model + 4, 0)
        self.update(model + 92)
        actor = value(OBJECT + 108, "<I")
        word(state, header, value(value(actor + 48, "<I") + 2))
        return model

    def free(self, model):
        self.emit(("free", model))
        if model:
            for offset in (12, 28, None):
                header = self.value(model, "<I")
                pointer = (
                    header if offset is None else self.value(header + offset, "<I")
                )
                self.emit(("release", pointer))
                self.memory(RELEASE, pointer)
            self.emit(("release", model))
            self.memory(RELEASE, model)

    def first_breaking_tick(self):
        model = self.create()
        word(self.state, OBJECT + 108, model)
        for axis in range(3):
            word(
                self.state,
                self.model() + 116 + axis * 4,
                self.value(OBJECT + 88 + axis * 4, "<i"),
            )
        half(self.state, self.model() + 172, 0)
        half(self.state, self.model() + 174, self.value(OBJECT + 114))
        half(self.state, self.model() + 176, 0)
        word(self.state, self.model() + 4, 0)
        self.update(self.model() + 92)
        self.emit(("model", self.model(), peek(self.state, self.model(), 180)))
        return model


def resource_case(
    machines,
    component,
    *,
    ys=(0, -2000, -1000, -1, 0, 2000),
    offsets=((0, 8, 16, 24), (8, 16, 24, 0), (32, 16, 8, 40), (0, 8, 16, -1)),
    vertex_count=None,
    face_count=None,
    yaw=317,
    attacker_yaw=-32768,
    position=(-2147483648, 2147483647, -1234567),
    change=None,
    coupled=False,
    release_mode=None,
):
    expected = owned(
        (),
        (
            (OBJECT - 8, 136),
            (TABLE - 8, 32),
            (MODEL_A - 8, 196),
            (MODEL_B - 8, 196),
            (HEADER_A - 8, 48),
            (HEADER_B - 8, 48),
            (FACES - 10, 8 * 28 + 20),
            (VERTICES - 24, 16 * 8 + 48),
            (ATTACKER - 8, 376),
            (ROTATION - 8, 32),
            (MODELS - 8, 20),
            (BASE - 8, 4112),
            (LAST_ALLOCATION - 8, 20),
        ),
    )
    for address, value in (
        (MODELS, TABLE),
        (TABLE, MODEL_A),
        (TABLE + 4, MODEL_B),
        (MODEL_A, HEADER_A),
        (MODEL_B, HEADER_B),
        (OBJECT + 108, ATTACKER),
        (ATTACKER + 48, ROTATION),
        (BASE, 0),
        (BASE + 4, 1022),
        (LAST_ALLOCATION, BASE + 8),
    ):
        word(expected, address, value)
    for header in (HEADER_A, HEADER_B):
        half(expected, header + 8, len(ys) if vertex_count is None else vertex_count)
        half(expected, header + 10, len(offsets) if face_count is None else face_count)
        word(expected, header + 12, FACES)
        word(expected, header + 28, VERTICES)
    patch(expected, OBJECT + 88, struct.pack("<4i", *position, -9876))
    half(expected, OBJECT + 104, 1)
    half(expected, OBJECT + 106, 1)
    half(expected, OBJECT + 112, 0)
    half(expected, OBJECT + 114, yaw)
    half(expected, OBJECT + 116, 14)
    half(expected, ROTATION + 2, attacker_yaw)
    for i in range(-2, 16):
        patch(
            expected,
            VERTICES + i * 8,
            struct.pack(
                "<4h", short(i * 101), short(ys[i % len(ys)]), short(-i * 313), -12345
            ),
        )
    for i, face in enumerate(offsets):
        patch(expected, FACES + i * 28 + 20, struct.pack("<4h", *face))
    mutations = {}
    if change == "allocation":
        mutations[("allocate", 0)] = [(OBJECT + 112, struct.pack("<h", 1))]
    elif change == "vertices":
        mutations[("allocate", 3)] = [(VERTICES + 2, struct.pack("<h", -2000))]
    elif change == "copy":
        mutations[("copy",)] = [(HEADER_A + 10, struct.pack("<h", 0))]
    elif change == "update":
        mutations[("update",)] = [
            (ROTATION + 2, struct.pack("<h", 32767)),
            (OBJECT + 114, struct.pack("<h", -32768)),
        ]
    for machine in machines:
        machine.events.clear()
        machine.allocations = 0
        machine.mutations = mutations
        for address, contents in expected.items():
            put(machine, address, bytes(contents))
    oracle = ExpectedRemnant(expected, component, mutations)
    model = oracle.first_breaking_tick() if coupled else oracle.create()
    for machine in machines:
        result = (
            machine.checked_call(BREAKING if coupled else CREATE, OBJECT) & 0xFFFFFFFF
        )
        if (not coupled and result != model) or machine.events != oracle.events:
            raise ValueError(
                f"remnant construction result/calls differ: {machine.events} != {oracle.events}"
            )
    verify(machines, expected)
    header = number(expected, model, "<I")
    if release_mode == "null_faces":
        word(expected, header + 12, 0, machines)
    elif release_mode == "duplicate":
        word(expected, header + 12, number(expected, header + 28, "<I"), machines)
    for machine in machines:
        machine.events.clear()
    oracle.events.clear()
    oracle.free(model)
    for machine in machines:
        machine.checked_call(FREE, model)
        if machine.events != oracle.events:
            raise ValueError("remnant allocation release order differs")
        if release_mode is None:
            expect_layout(machine, [(1022, False)])
    verify(machines, expected)
    for machine in machines:
        machine.events.clear()
        machine.checked_call(FREE, 0)
        if machine.events != [("free", 0)]:
            raise ValueError("null remnant performed resource releases")
    verify(machines, expected)


def check_resources(machines, component):
    cases = [
        dict(ys=ys, offsets=faces)
        for ys, faces in itertools.product(
            (
                (0, -2000, -1000, -1, 0, 2000),
                (1,) * 6,
                (0,) * 6,
                (-32768, 32767, -2001, -1999, 0, -2000),
            ),
            (
                ((0, 8, 16, 24),),
                ((8, 16, 24, 0),),
                ((0, 8, 16, -1),),
                ((7, 9, 23, -8),),
                (
                    (8, 16, 24, 0),
                    (0, 8, 16, 24),
                    (32, 16, 8, 40),
                    (0, 8, 16, -1),
                    (0, 8, 16, 24),
                ),
            ),
        )
    ]
    cases += [
        dict(vertex_count=vertices, face_count=faces)
        for vertices, faces in itertools.product((0, 1, 6), (-32768, -1, 0, 1, 2, 3, 4))
    ]
    cases += [
        dict(yaw=yaw, attacker_yaw=attacker, coupled=True)
        for yaw, attacker in itertools.product(
            (-32768, -1, 0, 1024, 32767), (-32768, -1, 0, 32767)
        )
    ]
    cases += [
        dict(change=change, coupled=coupled)
        for change, coupled in itertools.product(
            ("allocation", "vertices", "copy", "update"), (False, True)
        )
    ]
    cases += [dict(release_mode=mode) for mode in ("null_faces", "duplicate")]
    for options in cases:
        try:
            resource_case(machines, component, **options)
        except Exception as error:
            raise ValueError(f"remnant resource case failed: {options}") from error
    return len(cases)


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before remnant checks")
    code = compile_fixture(
        ROOT / "src/game.exe/map_object_remnant.c", DRAFT, ("MapObjectModels",)
    )
    machines = [
        RemnantMachine(original),
        RemnantMachine(rebuilt),
        RemnantMachine(rebuilt, code),
    ]
    cases = check_resources(machines, ThinkingMachine(original))
    print(
        f"Map-object remnants: {cases} complete resource cases pass retail/rebuilt/independent C, including actual breaking-to-construction handoffs and allocator cleanup"
    )


if __name__ == "__main__":
    main()
