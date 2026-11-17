#!/usr/bin/env python3
"""Check trial line trails, projected quads, world lines and sprite wrappers.

Actual pool, transforms, model coordinates, normalization and sprite wrappers
execute. Matrix composition, projection and final drawing remain supplied
boundaries. These owned instruction checks do not establish pixels or play.
"""

import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

import check_effect_geometry as geometry
import check_effect_pool as pool
from check_geometry import ROOT, short
from check_graphics import get, put
from check_map_effects import SCRATCH
import check_model_draw as models
from check_trial_engine import TrialMachine, bindings, independent_sources
from check_trial_scene_effects import run_frame
from check_trial_surfaces import extend_region
import check_water_effects as water


class SpriteMachine(TrialMachine):
    # TrialMachine.call already verifies the returning ABI.
    checked_call = TrialMachine.call


class FrameMachine(geometry.GeometryMachine):
    def __init__(self, image, **kwargs):
        super().__init__(image, **kwargs)
        self.cpu.mem_map(SCRATCH, 0x1000)
        self.handlers = {
            self.redirects.get(self.symbols[name], self.symbols[name]): name
            for name in ("DrawLineTrail", "DrawProjectedQuadEffect")
        }
        for entry in self.handlers:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.enter, begin=entry, end=entry)

    def enter(self, cpu, address, size, data):
        if cpu.reg_read(mips.UC_MIPS_REG_SP) != SCRATCH + 0x3E4:
            raise ValueError("trial geometry handler did not use its scratchpad stack")
        self.events.append(
            ("handler", self.handlers[address], cpu.reg_read(mips.UC_MIPS_REG_A0))
        )
        self.project_index = 0


def check_carried(machines, symbols):
    expected, active = geometry.setup(machines, symbols=symbols)
    table = get(machines[0], symbols["EffectDrawFunctions"], 60)
    for kind, name in ((3, "DrawLineTrail"), (8, "DrawProjectedQuadEffect")):
        if struct.unpack_from("<I", table, kind * 4)[0] != symbols[name]:
            raise ValueError("trial geometry handler table changed")
    extend_region(machines, expected, symbols["EffectDrawFunctions"] - 8, 76)
    pool.patch(expected, symbols["EffectDrawFunctions"], table, machines)
    extend_region(machines, expected, symbols["FlameSprites"] - 8, 196)
    extend_region(machines, expected, symbols["GameTick"] - 8, 20)
    records = []
    for name, priority, kind in (
        ("CreateLineTrail", 3, 3),
        ("CreateProjectedQuadEffect", 7, 8),
    ):
        events = []
        record = water.construct(expected, active, priority, kind, events, symbols)
        pool.run(machines, expected, symbols[name], result=record + 12, events=events)
        records.append(record)
    trail, quad = records
    data = trail + 12
    pool.patch(expected, data + 0xC0, bytes((5, 128, 250, 0x71)), machines)
    pool.patch(expected, data + 0xC4, struct.pack("<3h", -17, 19, 257), machines)
    pool.patch(expected, data + 0xCC, struct.pack("<h", 5), machines)
    pool.patch(
        expected,
        quad + 12,
        struct.pack("<4I", *(geometry.POINTS + i * 16 for i in range(4))),
        machines,
    )
    pool.patch(expected, quad + 12 + 0x8C, struct.pack("<h", -32768), machines)
    operations, lines, quads = 2, 0, 0
    for tick in range(66):
        if tick <= 60:
            source = geometry.SOURCE if tick < 60 else 0
            count = geometry.field(expected, data + 0xD0)
            if source:
                point = struct.pack(
                    "<2h", short(32767 + tick * 513), short(-32768 - tick * 31)
                )
                pool.patch(expected, source, point, machines)
                pool.patch(expected, data + count * 4, point)
                count = min(count + 1, 47)
                pool.patch(expected, data + 0xD0, struct.pack("<h", count))
            else:
                pool.patch(expected, data + 0xCE, struct.pack("<h", 1))
            pool.run(
                machines, expected, symbols["UpdateLineTrail"], (data, source), count
            )
            operations += 1
        if tick == 65:
            pool.expect_unlink(expected, active, quad, 0, symbols)
            pool.run(
                machines,
                expected,
                symbols["RemoveEffect"],
                (quad,),
                events=[("remove", quad)],
            )
            operations += 1
        for i in range(4):
            pool.patch(
                expected,
                geometry.POINTS + i * 16,
                struct.pack("<4i", tick * 17 + i, -tick * 31, i * 7 - tick, -193),
                machines,
            )
        projections = [
            (
                (short(tick * 997 + i), short(-tick * 313 - i)),
                (0, -1, 2147483647, 400)[(tick + i) & 3],
            )
            for i in range(4)
        ]
        for machine in machines:
            machine.projections = projections
        events = []
        for record in list(active):
            name = "DrawLineTrail" if record == trail else "DrawProjectedQuadEffect"
            events.append(("handler", name, record))
            events += (
                geometry.line_events(expected, active, record, symbols)
                if record == trail
                else geometry.projected_events(expected, record, projections)
            )
        run_frame(machines, expected, symbols, tick, events)
        operations += 1
        lines += sum(event[0] == "line" for event in events)
        quads += sum(event[0] == "quad" for event in events)
    if active:
        raise ValueError("trial geometry lifecycle did not release both records")
    print(
        f"Trial carried geometry: {operations} operations / {lines} lines / {quads} quads pass",
        flush=True,
    )
    return operations


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before geometry checks")
    symbols = bindings()
    symbols.update(RandomSeed=0x800CBE38, SDKIdentityMatrix=0x800CA770)
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (rebuilt, sources))
    machines = [
        geometry.GeometryMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts = {"construction": geometry.check_construction(machines, symbols)}
    counts["line samples"], counts["line draws"] = geometry.check_lines(
        machines, symbols
    )
    counts["projected quads"] = geometry.check_projected(machines, symbols)
    counts["shadows"] = geometry.check_shadows(
        machines, geometry.GeometryMachine(original, symbols=symbols, gp=gp), symbols
    )
    print(f"Trial effect geometry: {counts}", flush=True)
    machines = [
        geometry.WorldLineMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["world lines"] = geometry.check_world_lines(machines, symbols)
    machines = [
        SpriteMachine(image, symbols, gp, code, model_coordinates=True)
        for image, code in images
    ]
    for machine in machines:
        put(machine, symbols["SDKIdentityMatrix"], models.IDENTITY_MATRIX)
    counts["story/screen sprites"] = models.check_effect_sprites(machines, symbols)
    machines = [
        FrameMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["carried geometry"] = check_carried(machines, symbols)
    print(
        f"Trial geometry: {sum(counts.values())} original/rebuilt/independent cases pass: {counts}"
    )


if __name__ == "__main__":
    main()
