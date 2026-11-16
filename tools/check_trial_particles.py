#!/usr/bin/env python3
"""Check trial particle/trail state and primitive packets with existing fixtures.

Projection and SDK matrix composition are supplied in the point cases. Carried
trails execute real pool, scratchpad dispatch and GPU packet code, comparing
trail state with the existing retail boundary harness and packet bytes with the
independent packet expectations. These are not rendered-pixel or play checks.
"""

import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

import check_effect_pool as pool
from check_geometry import ROOT, short
from check_graphics import get, put
import check_gpu_packets as packets
from check_map_effects import SCRATCH
import check_particle_bursts as bursts
import check_point_effects as points
from check_trial_engine import bindings, independent_sources
import check_water_effects as water
import check_weapon_trails as trails


class TrailFrameMachine(pool.PoolMachine):
    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.cpu.mem_map(SCRATCH, 0x1000)
        entry = self.redirects.get(
            symbols["DrawWeaponTrail"], symbols["DrawWeaponTrail"]
        )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.handler_stack, begin=entry, end=entry
        )

    def observe(self, cpu, address, size, data):
        super().observe(cpu, address, size, data)
        if self.pool_entries[address] == "RemoveEffect":
            self.events.append(
                (
                    "work_before_remove",
                    struct.unpack("<I", get(self, self.symbols["SDKWorkBase"], 4))[0],
                )
            )

    def handler_stack(self, cpu, address, size, data):
        if cpu.reg_read(mips.UC_MIPS_REG_SP) != SCRATCH + 0x3E4:
            raise ValueError("trial trail handler did not use the scratchpad stack")


def check_constructors(machines, symbols):
    for priority, handler, name in (
        (4, 1, "CreatePointEffect"),
        (5, 2, "CreateRectangleEffect"),
    ):
        for initial in (0, 61, 62):
            expected, active = water.prepare(
                machines, initial, (1, -2, 3, -4), 1, symbols
            )
            events = []
            record = water.construct(
                expected, active, priority, handler, events, symbols
            )
            pool.run(
                machines, expected, symbols[name], result=record + 12, events=events
            )
    return 6


def check_carried(machines, oracle, symbols, *, force_finish=False):
    table = get(machines[0], symbols["EffectDrawFunctions"], 15 * 4)
    if struct.unpack_from("<I", table)[0] != symbols["DrawWeaponTrail"]:
        raise ValueError("retail trial trail handler changed")
    expected = pool.reset(machines, trails.RECORD, symbols=symbols)
    expected.update(packets.setup(machines, symbols=symbols))
    for base, value in (
        (symbols["WeaponTrailQuad"] - 8, b"\x69" * 8 + b"\x35" * 52 + b"\x96" * 8),
        (symbols["FlameSprites"] - 8, bytes((i * 31 + 79) & 255 for i in range(196))),
        (symbols["EffectDrawFunctions"] - 8, b"\x69" * 8 + table + b"\x96" * 8),
        (trails.SAMPLE - 8, b"\x69" * 8 + bytes(12) + b"\x96" * 8),
    ):
        expected[base] = bytearray(value)
        for machine in machines:
            put(machine, base, value)
    trails.initialize(oracle)
    clear = pool.expect_allocate(expected, trails.RECORD, 1, symbols)
    pool.patch(expected, trails.RECORD, get(oracle, trails.RECORD, pool.STRIDE))
    pool.word(expected, symbols["EffectList"] + 8, trails.RECORD)
    pool.run(
        machines,
        expected,
        symbols["CreateWeaponTrail"],
        result=trails.PAYLOAD,
        events=[("allocate",), clear, ("register", trails.RECORD)],
    )
    count, submissions, removed_at = 1, 0, None
    for tick in range(56):
        if tick < 24:
            sample = struct.pack(
                "<4hi",
                short(-32768 + tick * 3107),
                short(32767 - tick * 1271),
                short(tick * 4517),
                short(-tick * 2311),
                tick & 7,
            )
            pool.patch(expected, trails.SAMPLE, sample, machines)
            put(oracle, trails.SAMPLE, sample)
        if tick <= 24:
            source = trails.SAMPLE if tick < 24 else 0
            oracle.checked_call(symbols["UpdateWeaponTrail"], trails.PAYLOAD, source)
            pool.patch(expected, trails.RECORD, get(oracle, trails.RECORD, pool.STRIDE))
            pool.run(
                machines,
                expected,
                symbols["UpdateWeaponTrail"],
                (trails.PAYLOAD, source),
            )
            count += 1
        if force_finish and tick == 24:
            pool.patch(expected, trails.PAYLOAD + 0xC8, b"\x01\x00", machines)
            put(oracle, trails.PAYLOAD + 0xC8, b"\x01\x00")
        pool.word(expected, symbols["GameTick"], 0x7FFFFFFE + tick, machines)
        pool.word(expected, symbols["SDKWorkBase"], packets.PACKET, machines)
        events = []
        if not oracle.removed:
            oracle.events.clear()
            oracle.packets.clear()
            oracle.checked_call(symbols["DrawWeaponTrail"], trails.RECORD)
            pool.patch(expected, trails.RECORD, get(oracle, trails.RECORD, pool.STRIDE))
            for quad, depth in oracle.packets:
                pool.patch(expected, symbols["WeaponTrailQuad"], quad)
                packets.primitive(
                    expected,
                    symbols["DrawTexturedQuad"],
                    symbols["WeaponTrailQuad"],
                    1,
                    depth,
                    symbols,
                )
                submissions += 1
            put(
                oracle,
                symbols["WeaponTrailQuad"],
                packets.sample(expected, symbols["WeaponTrailQuad"], 52),
            )
            if oracle.removed:
                removed_at = tick
                pool.expect_unlink(expected, [trails.RECORD], trails.RECORD, 0, symbols)
                events = [
                    ("remove", trails.RECORD),
                    (
                        "work_before_remove",
                        packets.integer(expected, symbols["SDKWorkBase"]),
                    ),
                ]
                if force_finish and not oracle.packets:
                    raise ValueError("forced trail retirement did not submit packets")
        flame = symbols["FlameSprites"]
        pool.patch(
            expected,
            flame + 4 * 36 + 14,
            packets.sample(expected, flame + ((tick + 2) & 3) * 36 + 14, 2),
        )
        for machine in machines:
            machine.cpu.mem_write(SCRATCH, b"\xad" * 1024)
        pool.run(machines, expected, symbols["DrawEffects"], events=events)
        for machine in machines:
            if (
                machine.cpu.mem_read(SCRATCH, 512) != b"\xad" * 512
                or struct.unpack("<I", machine.cpu.mem_read(SCRATCH + 0x3FC, 4))[0]
                != 0x801FEFE0
            ):
                raise ValueError("trial trail dispatch damaged its scratchpad guards")
        count += 1
    if removed_at is None or not submissions:
        raise ValueError("carried trial trail did not submit and retire")
    print(
        f"Trial carried trail ({'forced finish' if force_finish else 'decay'}): "
        f"{count} operations / {submissions} packets / retired at tick {removed_at}",
        flush=True,
    )
    return count


def check():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before particle checks")
    symbols = bindings()
    symbols.update(RandomSeed=0x800CBE38, SDKWorkBase=0x800CA848)
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (rebuilt, sources))

    def machines(kind):
        return [
            kind(image, symbols=symbols, gp=gp, sources=code) for image, code in images
        ]

    counts = {}
    cases = machines(points.PointMachine)
    counts["constructors"] = check_constructors(cases, symbols)
    counts["transforms"] = points.check_transforms(cases, symbols)
    counts["particle updates"] = points.check_updates(cases, symbols)
    cases = machines(water.WaterMachine)
    tables = get(cases[0], symbols["PointBurstWeights"], 480)
    counts["weighted bursts"] = bursts.check_bursts(cases, tables, symbols)
    counts["directed bursts"] = bursts.check_directed(cases, tables, symbols)
    cases = machines(trails.TrailMachine)
    for label, check_cases in (
        ("trail samples", trails.check_sampling),
        ("trail decay", trails.check_decay),
        ("trail quads", trails.check_quads),
    ):
        counts[label] = check_cases(cases)
    counts["trail lifecycle"] = pool.check_trail_lifecycle(
        machines(pool.PoolMachine), symbols
    )
    cases = machines(packets.PacketMachine)
    for label, check_cases in (
        ("primitive packets", packets.check_primitives),
        ("texture pages", packets.check_pages),
        ("consecutive packets", packets.check_sequences),
    ):
        counts[label] = check_cases(cases, symbols)
    cases = machines(TrailFrameMachine)
    oracle = trails.TrailMachine(original, symbols=symbols, gp=gp)
    for forced in (False, True):
        counts["carried forced trail" if forced else "carried trail decay"] = (
            check_carried(cases, oracle, symbols, force_finish=forced)
        )
    print(
        f"Trial particles: {sum(counts.values())} retail/rebuilt/independent cases pass; {counts}",
        flush=True,
    )


if __name__ == "__main__":
    check()
