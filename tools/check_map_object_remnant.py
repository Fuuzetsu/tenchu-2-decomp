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
FREE_PAIR, BLEND = 0x8005087C, 0x80050910
BLEND_MODEL, BLEND_HEADER, BLEND_FACES = 0x80170008, 0x80170108, 0x80090008

MAIN_SYMBOLS = {
    "MemoryBase": BASE,
    "LastAllocation": LAST_ALLOCATION,
    "valloc": ALLOCATE,
    "vfree": RELEASE,
    "RotMatrixYXZ": ROTATE,
    "MapObjectModels": MODELS,
    "CreateMapObjectRemnant": CREATE,
    "FreeMapObjectRemnant": FREE,
    "DrawBreakingMapObject": BREAKING,
}


class RemnantMachine(ThinkingMachine):
    def __init__(self, image, code=None, helpers=None):
        super().__init__(image)
        self.events, self.mutations, self.allocations = [], {}, 0
        self.releases = 0
        self.routes = {} if code is None else {CREATE: DRAFT, FREE: DRAFT + 1132}
        if code is not None:
            put(self, DRAFT, code)
        for entry, (address, binary) in (helpers or {}).items():
            self.routes[entry] = address
            put(self, address, binary)
        for entry in (
            CREATE,
            FREE,
            FREE_PAIR,
            BLEND,
            ALLOCATE,
            RELEASE,
            COPY,
            UPDATE,
            MODEL_DRAW,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def call(self, entry, *args, instruction_limit=100000):
        return super().call(
            entry,
            *args,
            instruction_limit=1000000 if entry == BLEND else instruction_limit,
        )

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address == CREATE:
            event = ("create", args[0])
        elif address == FREE:
            event = ("free", args[0])
        elif address == FREE_PAIR:
            event = ("free_pair", args[0])
        elif address == BLEND:
            event = ("blend", args[0], short(args[1]))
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
        key = event[:1] if address != ALLOCATE else ("allocate", event[2])
        if address == RELEASE:
            indexed = ("release", self.releases)
            if indexed in self.mutations:
                key = indexed
            self.releases += 1
        for target, contents in self.mutations.get(key, ()):
            put(self, target, contents)
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
        elif address == MODEL_DRAW:
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedRemnant:
    def __init__(self, state, component, mutations, symbols=None):
        self.state, self.component, self.mutations = state, component, mutations
        self.symbols = MAIN_SYMBOLS if symbols is None else symbols
        self.events, self.allocations = [], 0
        self.releases = 0

    def value(self, address, fmt="<h"):
        return number(self.state, address, fmt)

    def emit(self, event):
        self.events.append(event)
        key = ("allocate", event[2]) if event[0] == "allocate" else event[:1]
        if event[0] == "release":
            indexed = ("release", self.releases)
            if indexed in self.mutations:
                key = indexed
            self.releases += 1
        for target, contents in self.mutations.get(key, ()):
            patch(self.state, target, contents)

    def memory(self, entry, argument):
        # The already verified allocator is a component oracle, not a new heap model.
        base, last = self.symbols["MemoryBase"], self.symbols["LastAllocation"]
        put(self.component, base - 8, peek(self.state, base - 8, 4112))
        put(self.component, last, peek(self.state, last, 4))
        result = self.component.call(entry, argument) & 0xFFFFFFFF
        patch(self.state, base - 8, get(self.component, base - 8, 4112))
        patch(self.state, last, get(self.component, last, 4))
        return result

    def allocate(self, size):
        self.emit(("allocate", size, self.allocations))
        self.allocations += 1
        return self.memory(self.symbols["valloc"], size)

    def model(self):
        table = self.symbols.get("TrialMapObjectModels")
        if table is None:
            table = self.value(self.symbols["MapObjectModels"], "<I")
        return self.value(table + self.value(OBJECT + 112) * 4, "<I")

    def update(self, part):
        self.emit(("update", part, peek(self.state, part, 88)))
        put(self.component, ROTATE_PART, peek(self.state, part, 88))
        self.component.call(
            self.symbols["RotMatrixYXZ"], ROTATE_PART + 80, ROTATE_PART + 4
        )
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
                self.memory(self.symbols["vfree"], pointer)
            self.emit(("release", model))
            self.memory(self.symbols["vfree"], model)

    def free_pair(self, models):
        self.emit(("free_pair", models))
        if not models:
            return
        for model in (models, models + 180):
            for offset in (12, 28, None):
                header = self.value(model, "<I")
                pointer = (
                    header if offset is None else self.value(header + offset, "<I")
                )
                self.emit(("release", pointer))
                self.memory(RELEASE, pointer)
        self.emit(("release", models))
        self.memory(RELEASE, models)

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
    symbols=None,
):
    s = MAIN_SYMBOLS if symbols is None else symbols
    base, last = s["MemoryBase"], s["LastAllocation"]
    table = s.get("TrialMapObjectModels", TABLE)
    pointer_regions = (
        () if "TrialMapObjectModels" in s else ((s["MapObjectModels"] - 8, 20),)
    )
    expected = owned(
        (),
        (
            (OBJECT - 8, 136),
            (table - 8, 32),
            (MODEL_A - 8, 196),
            (MODEL_B - 8, 196),
            (HEADER_A - 8, 48),
            (HEADER_B - 8, 48),
            (FACES - 10, 8 * 28 + 20),
            (VERTICES - 24, 16 * 8 + 48),
            (ATTACKER - 8, 376),
            (ROTATION - 8, 32),
            *pointer_regions,
            (base - 8, 4112),
            (last - 8, 20),
        ),
    )
    for address, value in (
        (table, MODEL_A),
        (table + 4, MODEL_B),
        (MODEL_A, HEADER_A),
        (MODEL_B, HEADER_B),
        (OBJECT + 108, ATTACKER),
        (ATTACKER + 48, ROTATION),
        (base, 0),
        (base + 4, 1022),
        (last, base + 8),
    ):
        word(expected, address, value)
    if "TrialMapObjectModels" not in s:
        word(expected, s["MapObjectModels"], table)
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
        machine.releases = 0
        machine.mutations = mutations
        for address, contents in expected.items():
            put(machine, address, bytes(contents))
    oracle = ExpectedRemnant(expected, component, mutations, s)
    model = oracle.first_breaking_tick() if coupled else oracle.create()
    for machine in machines:
        result = (
            machine.checked_call(
                s["DrawBreakingMapObject" if coupled else "CreateMapObjectRemnant"],
                OBJECT,
            )
            & 0xFFFFFFFF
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
        machine.checked_call(s["FreeMapObjectRemnant"], model)
        if machine.events != oracle.events:
            raise ValueError("remnant allocation release order differs")
        if release_mode is None:
            expect_layout(machine, [(1022, False)], s)
    verify(machines, expected)
    for machine in machines:
        machine.events.clear()
        machine.checked_call(s["FreeMapObjectRemnant"], 0)
        if machine.events != [("free", 0)]:
            raise ValueError("null remnant performed resource releases")
    verify(machines, expected)


def check_resources(machines, component, symbols=None):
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
            resource_case(machines, component, symbols=symbols, **options)
        except Exception as error:
            raise ValueError(f"remnant resource case failed: {options}") from error
    return len(cases)


def check_pairs(machines, component):
    cases = ["normal", "null", "null_faces", "duplicate", "shared_header"]
    cases += [
        (release, field)
        for release in range(6)
        for field in ("first_header", "second_header", "vertices")
    ]
    for mode in cases:
        state = owned((), ((BASE - 8, 4112), (LAST_ALLOCATION - 8, 20)))
        word(state, BASE, 0)
        word(state, BASE + 4, 1022)
        word(state, LAST_ALLOCATION, BASE + 8)
        oracle = ExpectedRemnant(state, component, {})
        models = oracle.allocate(360)
        allocations = [oracle.allocate(size) for size in (32, 84, 48, 32, 56, 40)]
        first, faces0, vertices0, second, faces1, vertices1 = allocations
        for model, header, faces, vertices in (
            (models, first, faces0, vertices0),
            (models + 180, second, faces1, vertices1),
        ):
            word(state, model, header)
            word(state, header + 12, faces)
            word(state, header + 28, vertices)
        mutations = {}
        pointer = models
        if mode == "null":
            pointer = 0
        elif mode == "null_faces":
            word(state, first + 12, 0)
        elif mode == "duplicate":
            word(state, first + 12, vertices0)
        elif mode == "shared_header":
            word(state, models + 180, first)
        elif isinstance(mode, tuple):
            release, field = mode
            at, changed = {
                "first_header": (models, second),
                "second_header": (models + 180, first),
                "vertices": (first + 28, vertices1),
            }[field]
            mutations[("release", release)] = [(at, struct.pack("<I", changed))]
        for machine in machines:
            machine.events, machine.releases, machine.mutations = [], 0, mutations
            for at, data in state.items():
                put(machine, at, bytes(data))
        oracle.events, oracle.releases, oracle.mutations = [], 0, mutations
        oracle.free_pair(pointer)
        for machine in machines:
            machine.checked_call(FREE_PAIR, pointer)
            if machine.events != oracle.events:
                raise ValueError(f"paired model release order differs: {mode}")
            if mode == "normal":
                expect_layout(machine, [(1022, False)])
        verify(machines, state)
    return len(cases)


def blend_case(machines, count, enabled, first_word=0, alias=None):
    size = max(count, 1) * 28 + 16
    state = owned((), ((BLEND_MODEL - 8, 4096), (BLEND_FACES - 8, size)))
    word(state, BLEND_MODEL, BLEND_HEADER)
    half(state, BLEND_HEADER + 10, count)
    word(state, BLEND_HEADER + 12, BLEND_FACES)
    for i in range(max(count, 0)):
        half(state, BLEND_FACES + i * 28 + 2, first_word + i)
    if alias == "count":
        word(state, BLEND_HEADER + 12, BLEND_HEADER + 8)
        half(state, BLEND_HEADER + 10, 1 if enabled else 0x60)
    elif alias == "faces":
        word(state, BLEND_HEADER + 12, BLEND_HEADER + 10)
    elif alias == "header":
        word(state, BLEND_MODEL, BLEND_HEADER if enabled else BLEND_HEADER + 0x60)
        for header in (BLEND_HEADER, BLEND_HEADER + 0x60):
            half(state, header + 10, 3)
            word(state, header + 12, BLEND_MODEL - 2)
    for machine in machines:
        machine.events, machine.releases, machine.mutations = [], 0, {}
        for at, data in state.items():
            put(machine, at, bytes(data))
    i = 0
    while i < number(state, number(state, BLEND_MODEL, "<I") + 10, "<h"):
        header = number(state, BLEND_MODEL, "<I")
        at = number(state, header + 12, "<I") + i * 28 + 2
        old = number(state, at, "<H")
        half(state, at, old | 0x60 if short(enabled) else old & ~0x60)
        i += 1
    for machine in machines:
        machine.checked_call(BLEND, BLEND_MODEL, enabled)
        if machine.events != [("blend", BLEND_MODEL, short(enabled))]:
            raise ValueError("face blend called an unexpected resource helper")
    try:
        verify(machines, state)
    except ValueError as error:
        raise ValueError(
            f"face blend differs: {count, enabled, first_word, alias}: {error}"
        ) from error


def check_blend(machines):
    count = 0
    for length, enabled in itertools.product(
        (-32768, -1, 0, 1, 3, 8),
        (-2147483648, -32768, -1, 0, 1, 32767, 65536, 65537),
    ):
        blend_case(machines, length, enabled, 0x8123)
        count += 1
    for enabled in (0, 1):
        for first, length in ((0, 32767), (32767, 32767), (65534, 2)):
            blend_case(machines, length, enabled, first)
            count += 1
        for alias in ("count", "faces", "header"):
            blend_case(machines, 3, enabled, alias=alias)
            count += 1
    return count


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before remnant checks")
    code = compile_fixture(
        ROOT / "src/game.exe/map_object_remnant.c", DRAFT, ("MapObjectModels",)
    )
    helpers = {}
    for entry, name, address in (
        (FREE_PAIR, "model_pair_free", 0x801B0000),
        (BLEND, "model_face_blend", 0x801C0000),
    ):
        helpers[entry] = (
            address,
            compile_fixture(ROOT / f"src/game.exe/{name}.c", address),
        )
    machines = [
        RemnantMachine(original),
        RemnantMachine(rebuilt),
        RemnantMachine(original, code, helpers),
    ]
    cases = check_resources(machines, ThinkingMachine(original))
    print(
        f"Map-object remnants: {cases} complete resource cases pass retail/rebuilt/independent C, including actual breaking-to-construction handoffs and allocator cleanup",
        flush=True,
    )
    print(
        f"Paired owned models: {check_pairs(machines, ThinkingMachine(original))} cleanup/alias/live-pointer cases pass; actual allocator frees, guarded heap and ABI",
        flush=True,
    )
    print(
        f"Model face blend: {check_blend(machines)} cases pass, including all 65,536 texture-page words in both modes, signed counts, low-halfword mode and live header/face/count aliases",
        flush=True,
    )


if __name__ == "__main__":
    main()
