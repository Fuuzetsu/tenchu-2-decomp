#!/usr/bin/env python3
"""Compare actor resource loading with owned synthetic MDL/ARC/CAB inputs.

File transport/existence and GPU uploads are supplied. Model creation/freeing,
pack relocation/freeing, TIM parsing, SDK string/page arithmetic and the allocator
execute normally. The nonmatching C is linked separately; this is not play proof.
"""

import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import CAST, DEFINITIONS, read, write
from check_geometry import ROOT, Machine, short
from check_graphics import (
    DEFER,
    DRAW_SYNC,
    IMAGE,
    LOAD_FILE,
    LOAD_IMAGE,
    expected_uploads,
    get,
    make_tim,
    put,
)
from check_memory import ALLOCATE, BASE, RELEASE, chain, initialize
from check_models import CREATE, FREE, IDENTITY, IDENTITY_MATRIX, set_colors

LOAD_RESOURCES = 0x8001BED4
LOAD_PACK = 0x8001515C
FILE_EXISTS = 0x80014FA4
FREE_BUNDLE = 0x80015B8C
PACKED_FILES = 0x8008E484
PACK_SIZE = 0x8008E488
DISC_FILE = 0x800934D8
TEXTURE_KINDS = 0x800C2EA8
PLACEMENTS = 0x800833E0
NAMES = 0x80110000
OLD_CLUT = 0x80112000
DRAFT = 0x801A0000
HEAP_BYTES = 0x20000
ACTOR_DIRECTORY = b"o:\\cdimage\\game\\actor\\"
PACK_DIRECTORY = b"o:\\cdimage\\game\\cab\\game\\"


def bundle(tims):
    result = bytearray(4 + 4 * len(tims))
    struct.pack_into("<I", result, 0, len(tims))
    for index, tim in enumerate(tims):
        result += bytes(-len(result) % 4)
        struct.pack_into("<I", result, 4 + 4 * index, len(result) - 4)
        result += tim
    return bytes(result)


def model(face_count):
    faces = b"".join(
        struct.pack("<2H", palette, page)
        + bytes((index * 53 + vertex * 37) & 255 for vertex in range(8))
        + bytes(range(16))
        for index, (palette, page) in enumerate(
            ((0x7845, 0x19), (0x8001, 0x8067), (0xFFFF, 0xFFFF))
        )
    )
    return (
        struct.pack("<I4hI", 0xA0000000, 0, 1, 0, face_count, 32)
        + struct.pack("<4hII", 0, -100, 0, -1, 0, 32 + len(faces))
        + faces
    )


class ResourceMachine(Machine):
    def __init__(self, image):
        super().__init__(image)
        self.events = []
        self.resources = {}
        self.packed_resources = {}
        self.stage_pack = 0
        for entry in (
            LOAD_FILE,
            FILE_EXISTS,
            LOAD_PACK,
            FREE_BUNDLE,
            RELEASE,
            LOAD_IMAGE,
            DRAW_SYNC,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        argument = cpu.reg_read(mips.UC_MIPS_REG_A0)
        if address in (LOAD_PACK, FREE_BUNDLE, RELEASE):
            value = (
                self.path(argument) if address == LOAD_PACK and argument else argument
            )
            self.events.append((address, value))
            return
        result = 0
        if address in (LOAD_FILE, FILE_EXISTS):
            path = self.path(argument)
            packed = read(self, PACKED_FILES, "<I")[0]
            resources = (
                self.packed_resources
                if packed == self.stage_pack and path.endswith(b".arc")
                else self.resources
            )
            pointer, size = resources[path]
            write(self, DISC_FILE + 4, "<I", size)
            self.events.append((address, path))
            result = pointer if address == LOAD_FILE else 1
        elif address == LOAD_IMAGE:
            rect = read(self, argument, "<4h")
            source = cpu.reg_read(mips.UC_MIPS_REG_A1)
            self.events.append(
                (address, rect, get(self, source, rect[2] * rect[3] * 2))
            )
        else:
            self.events.append((address, argument, get(self, DEFER, 2)))
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def path(self, pointer):
        return get(self, pointer, 64).split(b"\0", 1)[0]

    def allocate(self, data):
        pointer = self.call(ALLOCATE, len(data)) & 0xFFFFFFFF
        put(self, pointer, data)
        return pointer


def cases():
    # Each row specifies the expected file order and kinds receiving texture slots.
    yield [], {}, (), ["hero"], ["hero"], []
    yield [0x20, 0x21], {}, (), ["hero", "a", "b"], ["hero", "a", "b"], [0x20, 0x21]
    yield (
        [0x20, 0x20, 0x21],
        {},
        (),
        ["hero", "a", "b"],
        ["hero", "a", "b"],
        [0x20, 0x21],
    )
    yield (
        [0x20, 0x21, 0x22],
        {0x21: "a", 0x23: "a"},
        (0x23,),
        ["hero", "a", "c"],
        ["hero", "a", "c"],
        [0x20, 0x22],
    )
    yield [0x20, 0x80], {0x20: "hero"}, (), ["hero", "fixed0"], ["hero", "fixed0"], []
    yield (
        list(range(0x20, 0x28)),
        {},
        (),
        ["hero", *"abcdefgh"],
        ["hero", *"abcdef"],
        list(range(0x20, 0x26)),
    )
    yield [0x20, 0x21], {}, (0, 0x20), ["b"], ["hero", "b"], [0x21]
    yield (
        [0x80, 0x81, 0x82, 0xF8, 0xF9, 0x20],
        {},
        (),
        ["hero", "fixed0", "fixed1", "fixed2", "fixed3", "fixed4", "a"],
        ["hero", "fixed0", "fixed1", "fixed2", "fixed3", "fixed4", "a"],
        [0x20],
    )
    yield [0x65], {}, (), ["hero", "mati_m"], ["hero", "mati_m"], [0x65]
    yield [0x65], {}, (0x65,), ["hero"], ["hero"], []


def setup(machine, case, profile, deferred):
    cast, aliases, cached, loaded, archives, slots = case
    hero = profile % 3
    current_map = 12 if 0x65 in cast else profile
    names = {hero: "hero", **{0x20 + i: name for i, name in enumerate("abcdefgh")}}
    names.update(zip((0x80, 0x81, 0x82, 0xF8, 0xF9), (f"fixed{i}" for i in range(5))))
    names[0x65] = "town"
    names.update(aliases)
    cached = tuple(hero if kind == 0 else kind for kind in cached)
    put(machine, BASE, bytes(HEAP_BYTES))
    initialize(machine, [((HEAP_BYTES - 8) // 4, False)])
    put(machine, IDENTITY, IDENTITY_MATRIX)
    set_colors(machine)
    machine.resources.clear()
    machine.packed_resources.clear()
    locations = {}
    for index, name in enumerate(sorted(set(names.values()) | {"mati_m"})):
        locations[name] = NAMES + index * 16
        put(machine, locations[name], name.encode() + b"\0")
    face_count = (3, 0, -1, 3)[profile]
    original_model = model(face_count)
    models = {}
    for name in locations:
        models[name] = machine.allocate(original_model)
        machine.resources[ACTOR_DIRECTORY + name.encode() + b".mdl"] = (
            models[name],
            len(original_model),
        )
    rows, caches = bytearray(), {}
    for kind, name in names.items():
        pointer = 0
        if kind in cached:
            pointer = machine.allocate(original_model)
            temporary = machine.call(CREATE, pointer) & 0xFFFFFFFF
            machine.call(FREE, temporary)
        caches[kind] = pointer
        rows += struct.pack(
            "<2hII4hI", kind, 137, locations[name], 0, 0, 12, 23, 34, pointer
        )
    rows += struct.pack("<2hII4hI", -1, 313, 0, 0, 0, 0, 0, 0, 0x12345678)
    put(machine, DEFINITIONS - 8, b"\x69" * 8 + bytes(rows) + b"\x96" * 8)
    put(machine, CAST, b"\xff\xff" * (24 * 3 * 16))
    write(
        machine,
        CAST + current_map * 96 + hero * 32,
        "<" + "h" * (len(cast) + 1),
        *cast,
        -1,
    )
    write(machine, 0x8008E9BE, "<h", hero)
    write(machine, 0x8008E9C2, "<h", current_map)
    put(machine, 0x8008E7F0, b"xyz")
    write(machine, DEFER, "<h", deferred)
    put(machine, TEXTURE_KINDS - 4, b"\x73" * 20)
    # Nonzero authored origin, nonuniform slots and short overflow exercise both axes.
    placement = [(640 + 64 * i, (128 * i) % 512, 64 * i, 400 + i) for i in range(6)]
    if profile == 3:
        placement[0] = (-32768, 32767, -32768, 32767)
        placement[5] = (32767, -32768, 32767, -32768)
    put(machine, PLACEMENTS, b"".join(struct.pack("<4h", *row) for row in placement))
    tims = [make_tim(0, list(range(16))), make_tim(2), make_tim(1, [0x8001] * 256)]
    if profile == 1:
        tims = []
    arc = bundle(tims)
    hero_arc = machine.allocate(arc)
    machine.resources[ACTOR_DIRECTORY + b"hero.arc"] = (hero_arc, len(arc))
    packed_names = list(locations)
    pack = bytearray(4 + 12 * len(packed_names))
    struct.pack_into("<I", pack, 0, len(packed_names))
    offsets = {}
    for index, name in enumerate(packed_names):
        pack += bytes(-len(pack) % 4)
        offsets[name] = len(pack)
        struct.pack_into("<III", pack, 4 + index * 12, len(pack) - 4, 0, 0)
        pack += arc
    machine.stage_pack = machine.allocate(bytes(pack))
    for name, offset in offsets.items():
        machine.packed_resources[ACTOR_DIRECTORY + name.encode() + b".arc"] = (
            machine.stage_pack + offset,
            len(arc),
        )
    cab = PACK_DIRECTORY + f"tex{'xyz'[hero]}{current_map:02d}.cab".encode()
    machine.resources[cab] = (machine.stage_pack, len(pack))
    previous_pack = machine.allocate(bytes(16))
    write(machine, PACKED_FILES, "<II", previous_pack, 1234)
    put(machine, OLD_CLUT, b"\x17\x23\x34\x45")
    write(machine, IMAGE, "<I4hI4hI", 0, 0, 0, 0, 0, 0, 120, 300, 2, 1, OLD_CLUT)
    machine.events.clear()
    return (
        names,
        locations,
        rows,
        caches,
        models,
        placement,
        tims,
        cab,
        previous_pack,
        hero_arc,
        len(pack),
        original_model,
    )


def expected_gpu(tims, archives, slots, names, placement, deferred):
    result = []
    clut = ((120, 300, 2, 1), b"\x17\x23\x34\x45")
    by_name = {names[kind]: slot for slot, kind in enumerate(slots)}
    for name in archives:
        slot = by_name.get(name)
        for tim in tims:
            _, uploads, _ = expected_uploads(tim)
            result += uploads
            if len(uploads) == 2:
                clut = uploads[1][1:]
            if not deferred:
                result.append((DRAW_SYNC, 0, struct.pack("<h", deferred)))
            if slot is not None:
                for upload, axes in ((uploads[0][1:], (0, 1)), (clut, (2, 3))):
                    rect, pixels = upload
                    delta = [
                        short(placement[slot][axis] - placement[5][axis])
                        for axis in axes
                    ]
                    shifted = (
                        short(rect[0] + delta[0]),
                        short(rect[1] + delta[1]),
                        *rect[2:],
                    )
                    result.append((LOAD_IMAGE, shifted, pixels))
                result.append((DRAW_SYNC, 0, struct.pack("<h", deferred)))
    return result


def check_case(machine, case, profile, deferred):
    cast, aliases, cached, loaded, archives, slots = case
    (
        names,
        locations,
        rows,
        caches,
        models,
        placement,
        tims,
        cab,
        previous_pack,
        hero_arc,
        pack_size,
        original_model,
    ) = setup(machine, case, profile, deferred)
    machine.call(LOAD_RESOURCES)
    expected_rows = bytearray(rows)
    if 0x65 in cast:
        names[0x65] = "mati_m"
        index = list(names).index(0x65)
        struct.pack_into("<I", expected_rows, index * 24 + 4, 0x8008E7E8)
    for index, (kind, name) in enumerate(names.items()):
        pointer = models[name] if name in loaded else caches[kind]
        struct.pack_into("<I", expected_rows, index * 24 + 20, pointer)
    if (
        get(machine, DEFINITIONS - 8, len(rows) + 16)
        != b"\x69" * 8 + expected_rows + b"\x96" * 8
    ):
        raise ValueError("model-name patch, shared caches or definition guards differ")
    files = [event[1] for event in machine.events if event[0] == LOAD_FILE]
    expected_files = [ACTOR_DIRECTORY + name.encode() + b".mdl" for name in loaded]
    expected_files += [ACTOR_DIRECTORY + b"hero.arc"]
    expected_files += [cab] if cast else []
    expected_files += [
        ACTOR_DIRECTORY + name.encode() + b".arc" for name in archives[1:]
    ]
    if files != expected_files:
        raise ValueError(
            f"two-pass resource order differs: {files!r} != {expected_files!r}"
        )
    if [event[1] for event in machine.events if event[0] == LOAD_PACK] != (
        [cab, 0] if cast else [0]
    ):
        raise ValueError("stage pack load/unload order differs")
    if [event[1] for event in machine.events if event[0] == FREE_BUNDLE] != [hero_arc]:
        raise ValueError("standalone versus packed archive ownership differs")
    if read(machine, PACKED_FILES, "<II") != (
        previous_pack,
        pack_size if cast else 1234,
    ):
        raise ValueError("saved pack pointer/retained pack size differ")
    used = {address + 8 for address, words in chain(machine) if words & 0x80000000}
    if (
        hero_arc in used
        or (machine.stage_pack in used) == bool(cast)
        or (previous_pack in used) != bool(cast)
    ):
        raise ValueError(
            "archive/pack frees or restored dangling empty-cast pointer differ"
        )
    if get(machine, TEXTURE_KINDS - 4, 20) != b"\x73" * 4 + bytes(12) + b"\x73" * 4:
        raise ValueError("texture slots were not consumed exactly once")
    uploads = [event for event in machine.events if event[0] in (LOAD_IMAGE, DRAW_SYNC)]
    if uploads != expected_gpu(tims, archives, slots, names, placement, deferred):
        raise ValueError(
            "TIM palette/image uploads, stale CLUT or sync ordering differ"
        )
    for name in loaded:
        pointer = models[name]
        expected = bytearray(original_model)
        struct.pack_into("<h", expected, 4, -32768)
        struct.pack_into("<I", expected, 12, pointer + 32)
        struct.pack_into("<I", expected, 28, pointer + len(expected))
        slot = next(
            (index for index, kind in enumerate(slots) if names[kind] == name), None
        )
        if slot is not None and profile in (0, 3):
            x, y, cx, cy = placement[slot]
            page = ((y & 0x100) >> 4) | ((x & 0x3FF) >> 6) | ((y & 0x200) << 2)
            for index in range(3):
                offset = 32 + index * 28
                palette, old_page = struct.unpack_from("<2H", expected, offset)
                new_x = short(cx - placement[5][2] + (palette & 63) * 16)
                new_y = short(cy - placement[5][3] + (short(palette) >> 6))
                struct.pack_into(
                    "<2H",
                    expected,
                    offset,
                    ((new_x >> 4) | (new_y << 6)) & 65535,
                    page | (old_page & 0xFFE0),
                )
                if not slot & 1:
                    for vertex in range(4):
                        uv = offset + 5 + vertex * 2
                        expected[uv] = (expected[uv] + 128) & 255
        if get(machine, pointer, len(expected)) != expected:
            raise ValueError(f"relocated model/palette/page/UV fields differ: {name}")
    return get(machine, BASE, HEAP_BYTES), machine.events, get(machine, IMAGE, 28)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before resource checks")
    machines = [
        ResourceMachine(original),
        ResourceMachine(rebuilt),
        ResourceMachine(rebuilt),
    ]
    put(
        machines[2],
        DRAFT,
        compile_fixture(ROOT / "nonmatching/game.exe/actor_resources.c", DRAFT),
    )
    write(
        machines[2], LOAD_RESOURCES, "<II", 0x08000000 | ((DRAFT >> 2) & 0x3FFFFFF), 0
    )
    count = 0
    for case in cases():
        for profile in range(4):
            for deferred in (0, 1, -1):
                snapshots = [
                    check_case(machine, case, profile, deferred) for machine in machines
                ]
                if snapshots[1:] != snapshots[:1] * 2:
                    raise ValueError(
                        f"original/rebuilt/draft resource states differ: {case, profile, deferred}"
                    )
                count += 1
    print(
        f"Actor resources: {count} cache, ownership, slot and upload cases pass original/rebuilt/separate C draft"
    )


if __name__ == "__main__":
    main()
