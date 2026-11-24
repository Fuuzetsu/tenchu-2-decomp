#!/usr/bin/env python3
"""Check authored map data through independently linked engine consumers.

The source machines reject CPU reads from the retail table span and check the
whole relocated C payload and guards after every call. Existing scalar/owned-state
fixtures supply file acquisition, model allocation, final drawing/projection and
device calls. Loader cases supply animation setup, tested separately through real
pool allocation and carried texture/palette updates. These are CPU/source checks,
not physical disc transport, rendered maps or ordinary play.
"""

import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_fixture, run as build_run
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, verify
from check_geometry import ROOT, SOURCE_ARENA, short
from check_graphics import get, put
import check_map_cells as cells
import check_map_culling as culling
import check_map_draw as drawing
import check_map_loading as loading
import check_map_models as models
import check_map_resources as resources
import check_map_story as story
from check_trial_camera import verified_images

TABLE, TABLE_BYTES = 0x80083950, 980
CODE, DATA = SOURCE_ARENA, SOURCE_ARENA + 0xF000
ANIMATIONS, OVERRIDES, WINDOWS = 480, 672, 852


def source_pack(payload):
    units = json.loads((ROOT / "config/units.json").read_text())["game.exe"]
    entries = (
        (resources.TEXTURES, "src/game.exe/map_textures.c"),
        (models.ANIMATIONS, "src/game.exe/map_texture_animation.c"),
        (culling.CULL, "src/game.exe/map_visibility.c"),
        (story.LOAD, "nonmatching/game.exe/map_story.c"),
        (drawing.DRAW, "nonmatching/game.exe/map_draw.c"),
        (loading.LOAD, "src/game.exe/map_load.c"),
        (cells.STREAM, "src/game.exe/map_stream.c"),
    )
    result = {}
    for index, (entry, source) in enumerate(entries):
        address = CODE + index * 0x2000
        wrapper = ROOT / ".build/fixtures" / ("map_data_" + str(index) + ".c")
        wrapper.parent.mkdir(parents=True, exist_ok=True)
        wrapper.write_text(
            f'#include "../../src/game.exe/map_data.c"\n#include "../../{source}"\n'
        )
        gp = next(
            (unit.get("gp_externs", ()) for unit in units if unit["source"] == source),
            loading.GP_NAMES,
        )
        code = compile_fixture(wrapper, address, gp, data_address=DATA)
        if code[DATA - address :] != payload:
            raise ValueError(f"independent map data differs in {source}")
        text = wrapper.with_suffix(".text.bin")
        build_run(
            [
                PREFIX + "objcopy",
                "-O",
                "binary",
                "-j",
                ".text",
                wrapper.with_suffix(".elf"),
                text,
            ]
        )
        instructions = text.read_bytes()
        if len(instructions) > 0x2000:
            raise ValueError("map consumer exceeds its source reservation")
        result[entry] = (address, instructions)
    return result, code[DATA - address :]


class RetailTableRead(Exception):
    pass


class SourceTables:
    def __init__(self, image, pack=None, payload=None):
        super().__init__(image)
        self.map_sources = pack or {}
        self.source_reads = set()
        self.source_tables = {}
        if pack is None:
            return
        for entry, (address, code) in pack.items():
            self.load_source(address, code)
            if entry == culling.CULL and isinstance(self, culling.CullingMachine):
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE,
                    self.matrix,
                    begin=address,
                    end=address + len(code) - 1,
                )
        guarded = b"\x69" * 8 + payload + b"\x96" * 8
        self.load_source(DATA - 8, guarded)
        self.source_tables[DATA - 8] = guarded
        # Unicorn's MIPS memory callbacks use physical addresses; register the
        # cached alias too, so a backend change cannot silently remove this gate.
        for base in (TABLE, TABLE & 0x1FFFFFFF):
            self.cpu.hook_add(
                unicorn.UC_HOOK_MEM_READ,
                self.retail_read,
                begin=base,
                end=base + TABLE_BYTES - 1,
            )
        for base in (DATA, DATA & 0x1FFFFFFF):
            self.cpu.hook_add(
                unicorn.UC_HOOK_MEM_READ,
                self.source_read,
                begin=base,
                end=base + TABLE_BYTES - 1,
            )
        # A deliberate original-table load must fail before any consumer cases.
        probe = CODE + 0xE000
        self.load_source(
            probe, struct.pack("<4I", 0x3C028008, 0x8C423950, 0x03E00008, 0)
        )
        try:
            self.checked_call(probe)
        except RetailTableRead:
            pass
        else:
            raise ValueError("original-table read guard is inactive")

    def retail_read(self, cpu, access, address, size, value, data):
        raise RetailTableRead(f"independent consumer read retail table at {address:#x}")

    def source_read(self, cpu, access, address, size, value, data):
        offset = (address & 0x1FFFFFFF) - (DATA & 0x1FFFFFFF)
        self.source_reads.update(range(offset, offset + size))

    def checked_call(self, entry, *arguments):
        address = self.map_sources.get(entry, (entry,))[0]
        result = super().checked_call(address, *arguments)
        verify((self,), self.source_tables)
        return result


class ResourceTables(SourceTables, resources.MapResourceMachine):
    pass


class DrawTables(SourceTables, drawing.DrawMachine):
    pass


class CullingTables(SourceTables, culling.CullingMachine):
    pass


class AnimationTables(SourceTables, models.MapModelMachine):
    pass


class StreamTables(SourceTables, cells.MapStreamMachine):
    pass


class LoaderAnimationBoundary:
    def boundary(self, cpu, address, size, data):
        if address == models.ANIMATIONS:
            self.events.append(("animations", short(cpu.reg_read(mips.UC_MIPS_REG_A0))))
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
        else:
            super().boundary(cpu, address, size, data)


class LoadingTables(SourceTables, LoaderAnimationBoundary, loading.LoadingMachine):
    pass


class StoryTables(SourceTables, LoaderAnimationBoundary, story.StoryMachine):
    pass


def check_resources(machines, settings):
    count = 0
    for map_id, resident, sequence in itertools.product(
        range(24), (-1, 0, 23), (0, 16, 26, 117, 186)
    ):
        distance, flags, *_ = settings[map_id]
        resources.texture_case(
            machines, map_id, resident, flags, sequence, distance, count % 4
        )
        count += 1
    return count


def check_drawing(machines, math, payload):
    count = 0
    # The SDK length/angle approximations, rather than floating-point atan,
    # determine which side of the authored color threshold each sample reaches.
    horizontal = drawing.length(math, (10000, 0, 0))
    pitches = tuple(
        math.call(drawing.ATAN, drawing.length(math, (0, y, 0)), horizontal)
        for y in (-3570, -3580)
    )
    if pitches != (223, 224):
        raise ValueError("color samples no longer straddle the actual pitch threshold")
    for map_id, alternate, effect, dy, tick in itertools.product(
        range(24), (0, 1), (0, 1), (-5000, -3570, -3580, 0, 5000), (0, 1)
    ):
        drawing.draw_case(
            machines,
            math,
            resident=map_id,
            alternate=alternate,
            effect=effect,
            tick=tick,
            settings=payload[:ANIMATIONS],
            view=(0, 0, 0, 10000, dy, 0, 0, 0),
            pattern=map_id % 5,
            replies={drawing.SLOTS + 184: -1},
        )
        count += 1
    return count


def check_culling(machines, math, windows):
    count = 0
    # Cardinal/diagonal views and both sides of sector boundaries.
    directions = (
        (0, 16000),
        (12000, 12000),
        (16000, 0),
        (12000, -12000),
        (0, -16000),
        (-12000, -12000),
        (-16000, 0),
        (-12000, 12000),
        (6600, 16000),
        (6626, 16000),
        (-6626, 16000),
        (-6650, 16000),
    )
    sectors = tuple(
        ((math.call(culling.ATAN, x, z) + 0x700) & 0xFFF) >> 9
        for x, z in directions[-4:]
    )
    if sectors != (3, 4, 3, 2):
        raise ValueError("view samples no longer cross both actual sector boundaries")
    for map_id, alternate, direction, actor_y in itertools.product(
        (0, 4, 9, 23), (0, 1), directions, (-8000, -11801, -19000, -19001)
    ):
        culling.culling_case(
            machines,
            math,
            resident=map_id,
            alternate=alternate,
            camera=(0, -8000, 0),
            target=(direction[0], actor_y, direction[1]),
            actor=(32000, actor_y, 32000),
            dimensions=(6, 6, 6),
            windows=windows,
            pattern=count % 7,
        )
        count += 1
    return count


def check_loaders(machines, math, settings, overrides=None):
    count = 0
    for map_id, resident, sequence in itertools.product(
        range(24), (False, True), (0, 16, 26)
    ):
        distance, flags, *_ = settings[map_id]
        options = dict(
            map_id=map_id,
            resident=resident,
            sequence=sequence,
            distance=distance,
            flags=flags,
            fog=int(resident),
        )
        if overrides is None:
            loading.loading_case(machines, math, **options)
        else:
            row = overrides[count % len(overrides)]
            story.story_case(
                machines,
                math,
                **options,
                overrides=overrides,
                resource=row[4],
                regions=(story.DEFAULT_BOUNDS, story.SECOND_BOUNDS),
                origin=(-128, 0, -128),
                dimensions=(6, 3, 6),
            )
        count += 1
    if overrides is not None:
        # Every authored override, its neighbors and the special depth additions.
        resources_to_check = sorted(
            {r[4] + d for r in overrides for d in (-1, 0, 1)}
            | {23, 75, 77, 87, 104, 132, 138, -1}
        )
        for resource, regions in itertools.product(
            resources_to_check, ((), (story.DEFAULT_BOUNDS, story.SECOND_BOUNDS))
        ):
            story.story_case(
                machines,
                math,
                flags=settings[0][1],
                overrides=overrides,
                resource=resource,
                regions=regions,
                origin=(-128, 0, -128),
            )
            count += 1
    return count


def check_streaming(machines, settings):
    count = 0
    for map_id, position, loaded in itertools.product(
        range(24),
        ((40000, -8000, 40000), (56000, -8000, 40000), (-16000, -20000, 0)),
        (0, 1),
    ):
        cells.case(
            machines,
            map_id=map_id,
            flags=settings[map_id][1],
            position=position,
            all_loaded=loaded,
            existing=(1, 22, 55),
            cells=((22, 0x4000),),
            view=(1, 2, 1, 2, 1, 2),
        )
        count += 1
    return count


def check_animations(machines, rows):
    ticks = 0
    for index, row in enumerate(rows):
        expected, active = models.prepare(machines, 0, (0, 0, 0, 0), 1)
        table = models.ANIMATION_TABLE + index * 8
        expected[table - 8] = bytearray(
            b"\x69" * 8 + struct.pack("<4h", *row) + b"\x96" * 8
        )
        for machine in machines:
            put(machine, table - 8, bytes(expected[table - 8]))
            machine.animation_calls, machine.animation_mutation = 0, None
        events, records = [], []
        if row[0] != -1:
            events.append(("create_animation",))
            first = models.construct(expected, active, 1, 4, events)
            models.animation(expected, first)
            patch(expected, first + 52, bytes(8))
            events.append(("create_animation",))
            second = models.construct(expected, active, 1, 4, events)
            models.animation(expected, second, row)
            patch(expected, first + 52, models.INTERVALS)
            records = (first, second)
        run(machines, expected, models.ANIMATIONS, (index,), events=events)
        if not records:
            continue
        expected.update(models.packet_setup(machines))
        for _ in range(64):
            for record in records:
                events, trap = models.update(expected, models.ANIMATE, record)
                if trap:
                    raise ValueError("authored map animation trapped")
                run(machines, expected, models.ANIMATE, (record,), events=events)
                ticks += 1
        for machine in machines:
            if get(machine, first + 62, 2) != get(machine, second + 62, 2):
                raise ValueError("authored texture and palette phases diverged")
    return len(rows), ticks


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("game.exe", specs)
    payload = original[TABLE - 0x80011800 : TABLE - 0x80011800 + TABLE_BYTES]
    settings = list(struct.iter_unpack("<iI6h", payload[:ANIMATIONS]))
    animations = list(struct.iter_unpack("<4h", payload[ANIMATIONS:OVERRIDES]))
    overrides = list(struct.iter_unpack("<4i2h", payload[OVERRIDES:WINDOWS]))
    windows = list(struct.iter_unpack("<4i", payload[WINDOWS:]))
    pack, compiled_data = source_pack(payload)
    math = ThinkingMachine(original)
    reads = set()

    def machines(kind):
        return [kind(original), kind(rebuilt), kind(rebuilt, pack, compiled_data)]

    for name, kind, function, args in (
        ("texture resources", ResourceTables, check_resources, (settings,)),
        ("drawing", DrawTables, check_drawing, (math, payload)),
        ("view windows", CullingTables, check_culling, (math, windows)),
        ("mission loading", LoadingTables, check_loaders, (math, settings)),
        (
            "story loading/overrides",
            StoryTables,
            check_loaders,
            (math, settings, overrides),
        ),
        ("cell streaming", StreamTables, check_streaming, (settings,)),
        (
            "animation rows/carried ticks",
            AnimationTables,
            check_animations,
            (animations,),
        ),
    ):
        group = machines(kind)
        result = function(group, *args)
        reads.update(group[2].source_reads)
        print(
            f"Map data {name}: {result} pass retail/rebuilt/independent C", flush=True
        )
    for offset, count, stride in (
        (0, 24, 20),
        (ANIMATIONS, 24, 8),
        (OVERRIDES, 9, 20),
        (WINDOWS, 8, 16),
    ):
        if any(
            not reads.intersection(
                range(offset + i * stride, offset + (i + 1) * stride)
            )
            for i in range(count)
        ):
            raise ValueError(
                "an authored map-table row had no independent consumer read"
            )
    print(
        "All 65 rows consumed from relocated C; original-table reads rejected, full data/guards and ABI checked"
    )


if __name__ == "__main__":
    main()
