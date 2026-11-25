#!/usr/bin/env python3
"""Execute story resource consumers with independently relocated C tables.

Real bundle/TIM/model/allocator code executes; file acquisition and GPU upload/
sync retain the resource fixture's supplied boundaries. This is not ordinary play.
"""

import itertools
import json
import re
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, ROOT, compile_c, run
from check_effect_pool import patch
from check_geometry import SOURCE_ARENA, memory_address, short
from check_graphics import get, put
from check_map_object_loading import bundle
from check_sprite_spawns import half
import check_story_faces as faces
import check_story_resources as resources
from check_trial_camera import verified_images

CODE, TEXTURES, MAPS = SOURCE_ARENA, SOURCE_ARENA + 0x8010, SOURCE_ARENA + 0x8100
MAP_ENTRY, MAP_TABLE = 0x800D6E94, 0x800D75A8
SPANS = ((resources.REGIONS, TEXTURES, 64), (MAP_TABLE, MAPS, 568))


def source_pack():
    symbols = {
        name: int(at, 16)
        for name, at in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / "config/game_event.bin.symbols.ld").read_text(),
        )
    }
    sources = [
        (
            entry,
            ROOT
            / ("nonmatching" if entry in resources.DRAFTS else "src")
            / "game/event.bin"
            / source,
        )
        for entry, source in resources.SOURCES
    ] + [
        (MAP_ENTRY, ROOT / "src/game/event.bin/story_map.c"),
        (faces.DECODE, ROOT / "src/game/event.bin/story_face_image.c"),
    ]
    work = ROOT / ".build/fixtures/story_resource_data"
    objects = [
        compile_c(path, work / path.stem, small_data_limit=0) for _, path in sources
    ]
    data_objects = [
        compile_c(
            ROOT / "src/game/event.bin" / (name + ".c"),
            work / name,
            small_data_limit=0,
        )
        for name in ("story_texture_data", "story_map_data")
    ]
    script = work / "source.ld"
    script.write_text(
        "_gp = 0x8008e464;\n"
        f"StoryTextureRegions = {TEXTURES:#x};\n"
        f"StorySpriteOrigins = {TEXTURES + 48:#x};\n"
        'INCLUDE "config/game_event.bin.symbols.ld"\n'
        f"SECTIONS {{ .text {CODE:#x} : SUBALIGN(4) {{\n"
        + "".join(f'"{obj}"(.text)\n' for obj in objects)
        + "}\n"
        + f'.textures {TEXTURES:#x} : SUBALIGN(4) {{ "{data_objects[0]}"(.data) }}\n'
        + f'.maps {MAPS:#x} : SUBALIGN(4) {{ "{data_objects[1]}"(.data) }}\n'
        + ".unexpected : { *(.text .data .rodata .sdata .sbss .bss COMMON) }\n"
        + ".rel.dyn : { *(.rel.dyn) }\n"
        + "/DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) }\n"
        + "}\n"
        + 'ASSERT(SIZEOF(.unexpected) == 0, "unowned resource fixture data")\n'
        + 'ASSERT(SIZEOF(.rel.dyn) == 0, "unresolved resource fixture relocation")\n'
        + 'ASSERT(SIZEOF(.textures) == 64, "texture layout extent")\n'
        + 'ASSERT(SIZEOF(.maps) == 568, "map registry extent")\n'
    )
    elf, binary = work / "source.elf", work / "source.bin"
    run(
        [
            PREFIX + "ld",
            "-EL",
            "--orphan-handling=error",
            "-T",
            script,
            "-o",
            elf,
            *objects,
            *data_objects,
        ]
    )
    run(
        [
            PREFIX + "objcopy",
            "-O",
            "binary",
            "-j",
            ".text",
            "-j",
            ".textures",
            "-j",
            ".maps",
            elf,
            binary,
        ]
    )
    payload = binary.read_bytes()
    linked = {
        name: int(at, 16) & 0xFFFFFFFF
        for at, _, name in (
            row.split()
            for row in subprocess.check_output(
                [PREFIX + "nm", "--defined-only", elf], text=True
            ).splitlines()
        )
    }
    if (linked["StoryTextureData"], linked["StoryMapTable"]) != (TEXTURES, MAPS):
        raise ValueError("source tables did not move")
    entries = {
        entry: linked[next(name for name, at in symbols.items() if at == entry)]
        for entry, _ in sources
    }
    if any(not CODE <= at < TEXTURES - 16 for at in entries.values()):
        raise ValueError("resource source entry escaped its code reservation")
    return payload, entries


class DataMachine(resources.ResourceMachine):
    def __init__(self, image, module, lane, witness, source=None):
        self.source, self.lane, self.witness = source, lane, witness
        self.original_entries = (
            {at: entry for entry, at in source[1].items()} if source else {}
        )
        self.active, self.reads = False, []
        replacements = (
            [(entry, at, None) for entry, at in source[1].items()] if source else ()
        )
        super().__init__(image, module, replacements)
        if source:
            self.load_source(CODE, source[0])
            for at in self.original_entries:
                self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)
        for entry in (MAP_ENTRY, faces.DECODE):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        for old, new, size in SPANS:
            # Authored neighbors preserve unchecked accesses: object slot four
            # reads just beyond the sprite origins, and map search has no bound.
            for at in (old, new) if source else (old,):
                for alias in (at, memory_address(at)):
                    self.cpu.hook_add(
                        unicorn.UC_HOOK_MEM_READ,
                        self.observe_read,
                        begin=alias - 16,
                        end=alias + size + 15,
                    )
                    if source and at == old:
                        self.cpu.hook_add(
                            unicorn.UC_HOOK_MEM_WRITE,
                            self.forbidden,
                            begin=alias - 16,
                            end=alias + size + 15,
                        )

    def forbidden(self, cpu, access, address, size, value, data):
        if self.active:
            raise ValueError(f"source accessed original table at {address:#x}")

    def boundary(self, cpu, address, size, data):
        if address in self.entries:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.entries[address])
            return
        original = self.original_entries.get(address)
        if original is None:
            return super().boundary(cpu, address, size, data)
        # Calls between independently linked bodies bypass the retail entry.
        # Observe them once without redirecting an already-relocated function.
        destination = self.entries.pop(original)
        try:
            super().boundary(cpu, original, size, data)
        finally:
            self.entries[original] = destination

    def observe_read(self, cpu, access, address, size, value, data):
        if not self.active:
            return
        address = memory_address(address) | 0x80000000
        for old, new, extent in SPANS:
            if self.source and old - 16 <= address < old + extent + 16:
                self.forbidden(cpu, access, address, size, value, data)
            base = new if self.source else old
            if base - 16 <= address < base + extent + 16:
                self.reads.append(
                    (address - base + old, size, get(self, address, size))
                )
                return

    def reset(self, files, changes=None):
        def relocated(address):
            if self.source:
                for old, new, size in SPANS:
                    if old - 16 <= address < old + size + 16:
                        return address - old + new
            return address

        changes = {
            event: [(relocated(at), payload) for at, payload in values]
            for event, values in (changes or {}).items()
        }
        super().reset(files, changes)

    def checked_call(self, entry, *args):
        self.reads = []
        if self.source:
            for old, new, size in SPANS:
                put(self, new - 16, get(self, old - 16, size + 32))
                put(self, old - 16, b"\xd3" * (size + 32))
        self.active = True
        result = super().checked_call(entry, *args)
        self.active = False
        if self.source:
            for old, new, size in SPANS:
                put(self, old - 16, get(self, new - 16, size + 32))
        observed = (entry, args, self.reads)
        if self.lane == 0:
            self.witness[:] = [observed]
        elif self.witness != [observed]:
            raise ValueError(
                f"resource table read order/value differs in lane {self.lane}: {entry:#x}"
            )
        return result


def check_maps(machines, initial):
    rows = list(struct.iter_unpack("<2h", initial))
    count = 0
    for authored in (False, True):
        active = [
            (event, short(32767 - i * 4099) if authored else area)
            for i, (event, area) in enumerate(rows)
        ]
        if authored:
            active[-1] = (active[0][0], -12345)
        table = b"".join(struct.pack("<2h", *row) for row in active)
        guarded = (
            b"\xa7" * 16 + table + struct.pack("<2h", -32768, -23456) + b"\x7a" * 12
        )
        expected = {}
        for event, area in [*active, (-32768, -23456)]:
            expected.setdefault(event, area)
        for event, high in itertools.product(
            expected, (0, 0x10000, -0x10000, 0x7FFF0000)
        ):
            for machine in machines:
                put(machine, MAP_TABLE - 16, guarded)
                result = machine.checked_call(MAP_ENTRY, event + high)
                if (
                    result != expected[event]
                    or get(machine, MAP_TABLE - 16, len(guarded)) != guarded
                ):
                    raise ValueError(
                        "story map first-match/narrowing/retention differs"
                    )
            count += 1
    print(
        f"Story source map registry: {count} cases pass, including duplicate-first and unchecked following-row reads",
        flush=True,
    )


def check_retail_layout(machines, textures):
    directories = {
        "event": resources.string(machines[0], 0x800D1000),
        "character": resources.string(machines[0], 0x800D1120),
    }
    files = {
        directory + b"owned" + extension: resources.HEADER
        if extension == b".mdl"
        else resources.ARCHIVE
        for directory in directories.values()
        for extension in (b".arc", b".mdl", b".spr", b".tim")
    }
    cases = 0
    for entry, slots, modes in (
        (resources.CHARACTER, range(6), (-2, -1, 0, 1)),
        (resources.OBJECT, range(4), (0, 1)),
        (resources.SPRITE_LOAD, range(4), (-1, 4096)),
        (resources.CLOTH_TEXTURE, range(6), (-1, 10, 25, 99)),
    ):
        for slot, mode, pixel_mode in itertools.product(
            slots, modes, (0, 1, 2) if entry != resources.CLOTH_TEXTURE else (0,)
        ):
            state = resources.initial(
                faces=8, relocated=entry == resources.CLOTH_TEXTURE
            )
            patch(state, resources.REGIONS, textures)
            half(
                state,
                resources.CHAR_SLOT
                if entry in (resources.CHARACTER, resources.CLOTH_TEXTURE)
                else resources.SPRITE_SLOT,
                slot,
            )
            image = resources.images(1, pixel_mode)[0]
            data, _ = bundle([image], resources.ARCHIVE)
            patch(
                state,
                resources.ARCHIVE,
                image if entry == resources.SPRITE_LOAD else data,
            )
            args = (
                (mode, resources.NAME)
                if entry == resources.CHARACTER
                else (
                    resources.MODEL
                    if entry == resources.CLOTH_TEXTURE
                    else resources.NAME,
                    mode,
                )
            )
            resources.case(machines, state, entry, args, files, directories)
            cases += 1
    for count in range(1, 7):
        state = resources.initial()
        patch(state, resources.REGIONS, textures)
        data, _ = resources.texture_archive(
            [(1, resources.images(1, i % 3)) for i in range(count)]
        )
        patch(state, resources.ARCHIVE, data)
        resources.case(
            machines,
            state,
            resources.ARCHIVE_UPLOAD,
            (resources.ARCHIVE,),
            files,
            directories,
        )
        cases += 1
    print(
        f"Story source texture layout: {cases} retail-layout resource cases pass across all six character and four sprite slots",
        flush=True,
    )


def check_face_layout(machines, textures):
    count = 0
    for authored, flags, size, slot, alias in itertools.product(
        (False, True),
        (0, 8, 9, 0xFFFFFFFB),
        (-16, -12, 0, 12, 15, 44, 47, 1024),
        (-32768, -1, *range(9)),
        (False, True),
    ):
        state = faces.image_state()
        if not authored:
            patch(state, resources.REGIONS, textures)
        at = faces.DATA + 0x100
        image = at - 4 if alias else faces.OUTPUT
        patch(state, at, struct.pack("<Ii", flags, size))
        for machine in machines:
            machine.reset({})
            for address, contents in state.items():
                put(machine, address, bytes(contents))
        faces.expected_decode(state, at, image, slot)
        for machine in machines:
            machine.checked_call(faces.DECODE, at, image, slot)
            if machine.events:
                raise ValueError("face decoder unexpectedly called a supplied boundary")
        resources.verify(machines, state)
        count += 1
    print(
        f"Story source face layout: {count} decoder/alias cases pass with retained descriptor fields and unchecked slots",
        flush=True,
    )


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        old, new = verified_images(target, specs)
        original.append(old)
        rebuilt.append(new)
    source = source_pack()
    for old, new, size in SPANS:
        expected = original[1][old - 0x800D0610 : old - 0x800D0610 + size]
        if source[0][new - CODE : new - CODE + size] != expected:
            raise ValueError(
                "independent source initializer differs from verified module"
            )
    witness = []
    machines = [
        DataMachine(*original, 0, witness),
        DataMachine(*rebuilt, 1, witness),
        DataMachine(*original, 2, witness, source),
    ]
    resources.check(machines)
    check_maps(machines, source[0][MAPS - CODE : MAPS - CODE + 568])
    check_retail_layout(machines, source[0][TEXTURES - CODE : TEXTURES - CODE + 64])
    check_face_layout(machines, source[0][TEXTURES - CODE : TEXTURES - CODE + 64])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
