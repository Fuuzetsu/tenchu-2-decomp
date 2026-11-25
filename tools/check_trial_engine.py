#!/usr/bin/env python3
"""Check shared TRIAL engine C with the executable's own calls, data and GP.

Reuses the existing movement, spline and pose fixtures. Additional owned cases
carry terrain/cache and contact-iterator state through retail, rebuilt and
independently relocated C. Only the existing bounded spline GTE and coordinate
publication hooks are supplied; these checks do not establish ordinary play.
"""

import hashlib
import itertools
import json
import random
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import dimensions, model_header, read, write
import check_geometry as geometry
from check_geometry import ROOT, SOURCE_ARENA, SOURCE_CAPACITY, Machine, signed
from check_graphics import get, put
import check_motion as motion
from check_motion import MotionMachine, check_poses, check_splines

MAP, WORK, SOURCE = 0x80120000, 0x80130000, SOURCE_ARENA
STACK, SCRATCHPAD = 0x801FF000, 0x1F800000
SAVED = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]


def bindings():
    return {
        name: int(address, 16)
        for name, address in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / "config/trial.exe.symbols.ld").read_text(),
        )
    }


class TrialMachine(MotionMachine):
    def __init__(self, image, symbols, gp, sources=None, *, model_coordinates=False):
        self.symbols = symbols
        self.model_coordinates = model_coordinates
        super().__init__(
            image,
            gp=gp,
            sqrt_address=symbols["SquareRoot0"],
            evaluate=symbols["EvaluateSpline"],
            publish=symbols["UpdateModelPart"],
            basis=symbols["SplineBasis"],
        )
        self.cpu.mem_map(SCRATCHPAD, 0x1000)
        # Adapt only top-level entries of the existing GAME fixture cases.
        # Calls within the executable use its actual TRIAL instruction targets.
        self.aliases = {
            motion.PLAY: symbols["PlayMotion"],
            motion.TANGENTS: symbols["UpdateSplineControl"],
            motion.SPLINE: symbols["GetSpline"],
            geometry.MOVE_SPEED: symbols["GetMoveSpeed"],
            geometry.DIRECTION: symbols["GetDirection"],
            geometry.SIN: symbols["rsin"],
            geometry.COS: symbols["rcos"],
            geometry.ATAN: symbols["ratan2"],
        }
        self.redirects = {}
        for address, code, entries in sources or ():
            self.load_source(address, code, entries)
            for original, offset in entries:
                self.redirects[original] = address + offset
                if original == symbols["EvaluateSpline"]:
                    self.cpu.hook_add(
                        unicorn.UC_HOOK_CODE,
                        self.cop2,
                        begin=address + offset,
                        end=address + offset + 0xC8,
                    )
                if original == symbols["UpdateModelPart"] and not model_coordinates:
                    continue
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
                )

    def publish(self, cpu, address, size, data):
        if not self.model_coordinates:
            super().publish(cpu, address, size, data)

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def call(self, address, *args, instruction_limit=100000):
        address = (
            self.symbols[address]
            if isinstance(address, str)
            else self.aliases.get(address, address)
        )
        saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
        for register, value in zip(SAVED, saved):
            self.cpu.reg_write(register, value)
        self.published.clear()
        result = Machine.call(self, address, *args, instruction_limit=instruction_limit)
        if (
            self.cpu.reg_read(mips.UC_MIPS_REG_SP) != STACK
            or self.cpu.reg_read(mips.UC_MIPS_REG_GP) != self.gp
            or [self.cpu.reg_read(register) for register in SAVED] != saved
        ):
            raise ValueError(f"TRIAL returning ABI differs at {address:#x}")
        return result


def independent_sources(symbols, target="trial.exe", *, start_address=SOURCE):
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    spec = json.loads((ROOT / "config/images.json").read_text())[target]
    base = int(spec["load"], 0) - spec["header_size"]
    if not SOURCE <= start_address < SOURCE + SOURCE_CAPACITY or start_address % 16:
        raise ValueError("independent source start is outside its aligned arena")
    sources, address = [], start_address
    for unit in units:
        initialized = [section for section in ("data", "sdata") if section in unit]
        if (
            not unit.get("size")
            and len(initialized) == 1
            and set(unit) <= {"source", "functions", *initialized}
        ):
            # The ordinary engine fixture keeps globals at their retail bindings.
            # Load owned initialized storage from C too; separate data-consumer
            # fixtures relocate and poison its original address to test binding.
            section = initialized[0]
            data = unit[section]
            destination = base + int(data["start"], 0)
            payload = compile_fixture(
                ROOT / unit["source"],
                destination,
                target=target,
                **{section + "_address": destination},
            )
            if len(payload) != data["size"]:
                raise ValueError(
                    f"independent TRIAL data extent changed: {unit['source']}"
                )
            sources.append((destination, payload, []))
            continue
        if "data" in unit or not unit.get("size"):
            raise ValueError(
                "declare mixed text/data fixtures before adding those TRIAL units"
            )
        end = address + unit["size"]
        data_addresses = {}
        for kind in ("rodata", "sdata"):
            if kind in unit:
                start = (end + 15) & ~15
                data_addresses[kind + "_address"] = start
                end = start + unit[kind]["size"]
        code = compile_fixture(
            ROOT / unit["source"],
            address,
            unit.get("gp_externs", ()),
            target=target,
            kind=unit.get("kind", "c"),
            **data_addresses,
        )
        if len(code) != end - address:
            raise ValueError(f"independent TRIAL extent changed: {unit['source']}")
        retail = base + int(unit["start"], 0)
        entries = [
            (symbols[name], symbols[name] - retail) for name in unit["functions"]
        ]
        sources.append((address, code, entries))
        address = (address + len(code) + 15) & ~15
    if address > SOURCE + SOURCE_CAPACITY:
        raise ValueError("independent TRIAL code exceeds its fixture reservation")
    return sources


def same(states, label):
    if any(state != states[0] for state in states[1:]):
        raise ValueError(f"TRIAL implementations differ: {label}")
    return states[0]


def terrain_setup(machine, material=0, dy=0, division=65535):
    symbols = machine.symbols
    data = bytearray(0x200)
    struct.pack_into("<I6h", data, 0, 0xA0000000, -100, -100, 1, 1, 200, 1)
    struct.pack_into("<6hI", data, 16, -32768, 32767, 1, 0, 0, 0, MAP + 0x100)
    struct.pack_into(
        "<6h2H", data, 0x100, 100, dy, -100, -100, 100, 100, material, division
    )
    put(machine, MAP - 8, b"\x69" * 8 + data + b"\x96" * 8)
    put(machine, symbols["CurrentTerrain"], bytes(28))
    write(machine, symbols["CurrentTerrain"], "<I", MAP)
    write(machine, symbols["ActorCollisionCount"], "<h", 37)
    machine.cpu.mem_write(SCRATCHPAD, b"\x71" * 0x1000)
    for name in (
        "TerrainDefaultProbe",
        "TerrainTraversalPosition",
        "TerrainRayPosition",
    ):
        put(machine, symbols[name], bytes(16))
    put(machine, WORK - 8, b"\x69" * 8 + bytes(0x80) + b"\x96" * 8)


def terrain_state(machine):
    symbols = machine.symbols
    if (
        get(machine, MAP - 8, 8) != b"\x69" * 8
        or get(machine, MAP + 0x200, 8) != b"\x96" * 8
        or get(machine, WORK - 8, 8) != b"\x69" * 8
        or get(machine, WORK + 0x80, 8) != b"\x96" * 8
        or bytes(machine.cpu.mem_read(SCRATCHPAD + 0x100, 0xF00)) != b"\x71" * 0xF00
    ):
        raise ValueError("TRIAL terrain wrote outside its owned buffers")
    return (
        get(machine, symbols["CurrentTerrain"], 28),
        get(machine, MAP - 8, 0x210),
        get(machine, WORK - 8, 0x90),
        tuple(
            get(machine, symbols[name], 16)
            for name in (
                "TerrainDefaultProbe",
                "TerrainTraversalPosition",
                "TerrainRayPosition",
            )
        ),
    )


def check_terrain(machines):
    checked = 0
    for material, dy, division in itertools.product(
        (0, 0x100, 0x200, 0x300, 0x8000, 0xC000), (-101, 0, 101), (0xFFFF, 0x8001)
    ):
        for machine in machines:
            terrain_setup(machine, material, dy, division)
        # Carry the cached node and mode-specific side effects between queries.
        for x, y, z, mode in (
            (0, -2000, 0, 2),
            (999, -2000, -999, 1),
            (-999, -2000, 999, 3),
            (0, 1000, 0, 0),
            (0, 2000, 0, 2),
            (1000, 0, 0, 2),
            (-1001, 0, 0, 2),
            (0, -655370, 0, 0x10002),
        ):
            results = []
            for machine in machines:
                result = machine.call("GetTerrainHeight", x, y, z, mode)
                results.append((result, terrain_state(machine)))
            same(results, (material, dy, division, x, y, z, mode))
            checked += 1
    for width, avoid, options, default in itertools.product(
        (-32768, -450, 0, 450, 32767), (0, 1), (0, 1), (False, True)
    ):
        results = []
        for machine in machines:
            terrain_setup(machine, 0x200)
            write(machine, machine.symbols["TerrainAvoidWater"], "<h", avoid)
            write(machine, machine.symbols["TerrainOptions"], "<H", options)
            destination = machine.symbols["TerrainDefaultProbe"] if default else WORK
            write(machine, STACK + 16, "<I", 0 if default else destination)
            result = machine.call("ProbeTerrain", 0, 0, 0, width)
            if result != signed(destination):
                raise ValueError("TRIAL probe returned the wrong output buffer")
            results.append(terrain_state(machine))
        same(results, (width, avoid, options, default))
        checked += 1
    for name, step, count in itertools.product(
        ("TraverseTerrainRay", "TraceTerrainRay"),
        ((0, 0, 0), (127, 0, 127), (128, 0, -128), (500, 0, 0), (-500, 200, 500)),
        (1, 2, 9),
    ):
        results = []
        for machine in machines:
            terrain_setup(machine)
            write(machine, WORK, "<4i", 0, 0, 0, 12345)
            write(machine, WORK + 16, "<4h", *step, -23456)
            result = machine.call(name, WORK, WORK + 16, count)
            results.append((result, terrain_state(machine)))
        same(results, (name, step, count))
        checked += 1
    return checked


def check_collision(machines):
    checked = 0
    for machine in machines:
        terrain_setup(machine)
        pool = machine.symbols["ActorCollisions"]
        put(machine, pool - 8, b"\x69" * 8 + b"\xa5" * (64 * 48) + b"\x96" * 8)
        machine.call("InitTerrain", -1)
        if (
            get(machine, pool - 8, 64 * 48 + 16)
            != b"\x69" * 8 + bytes(64 * 48) + b"\x96" * 8
        ):
            raise ValueError("TRIAL terrain reset changed its collision pool extent")
        write(machine, WORK + 0x56, "<h", -1)
        if machine.call("SetModelPartCollision", WORK, 1) != 0:
            raise ValueError("TRIAL failed to register its first collision")
        if machine.call("SetModelPartCollision", WORK, 1) != 0:
            raise ValueError("TRIAL registered an already registered part twice")
        if read(machine, machine.symbols["ActorCollisionCount"], "<h")[0] != 1:
            raise ValueError("TRIAL collision count changed on repeated registration")
    checked += 3
    for mask in (0, 1, 2, 1 << 31, 1 << 32, 1 << 63, (1 << 64) - 1):
        for machine in machines:
            pool = machine.symbols["ActorCollisions"]
            for index in range(64):
                write(
                    machine,
                    pool + index * 48 + 4,
                    "<4i",
                    index * 1001,
                    -index * 711,
                    index * 1999,
                    1,
                )
            write(machine, pool + 0x28, "<Q", mask)
            machine.call("NextModelCollision", 0, -1)
        for index in (-1, -1, -1, 63, 64, 0, 32767):
            results = []
            for machine in machines:
                result = machine.call("NextModelCollision", WORK, index)
                results.append(
                    (
                        result,
                        get(machine, machine.symbols["ModelCollisionCursor"], 24),
                        get(
                            machine,
                            machine.symbols["ActorCollisions"] - 8,
                            64 * 48 + 16,
                        ),
                        get(machine, WORK - 8, 0x90),
                    )
                )
                if index == 63 and result != 63:
                    raise ValueError(
                        "TRIAL direct contact query lost its mask/count bypass"
                    )
            same(results, (mask, index))
            checked += 1
    for machine in machines:
        if machine.call("SetModelPartCollision", WORK, 0) != -1:
            raise ValueError("TRIAL collision removal failed")
        if read(machine, machine.symbols["ActorCollisions"] + 0x1A, "<H")[0] != 0x400:
            raise ValueError("TRIAL collision removal lost its deferred-removal flag")
    return checked + 1


def check_dimensions(machines):
    cases = [[], [(32767, -32768, 32767, -1), (1, -1, 1, 0)]]
    rng = random.Random(0x8002E740)
    for _ in range(40):
        cases.append(
            [
                (
                    *[rng.randrange(-32768, 32768) for _ in range(3)],
                    rng.randrange(-1, index),
                )
                for index in range(rng.randrange(1, 22))
            ]
        )
    for parts in cases:
        header = model_header(parts)
        for origin in ((0, 0, 0, 0), (-7, 23, 51, -12345)):
            expected = struct.pack("<4h", *dimensions(parts, origin))
            for machine in machines:
                result = machine.symbols["ModelDimensions"]
                put(machine, MAP - 8, b"\x69" * 8 + header + b"\x96" * 8)
                write(machine, WORK, "<I", MAP)
                write(machine, machine.symbols["ProjectionOrigin"], "<4h", *origin)
                put(machine, result - 4, b"\x71" * 16)
                if machine.call("GetModelDimensions", WORK) != signed(result):
                    raise ValueError(
                        "TRIAL model dimensions returned the wrong shared buffer"
                    )
                if get(machine, result - 4, 16) != b"\x71" * 4 + expected + b"\x71" * 4:
                    raise ValueError("TRIAL model dimensions/guards differ")
                if (
                    get(machine, MAP - 8, len(header) + 16)
                    != b"\x69" * 8 + header + b"\x96" * 8
                ):
                    raise ValueError("TRIAL model dimensions changed its input")
    return len(cases) * 2


def check_vectors(machines):
    checked = 0
    vectors = [
        (0, 0, 0),
        (3, 4, -5),
        (32767, -32768, 32766),
        (-32768, 32767, -32768),
        (32768, -32769, 1),
        (-2147483648, 1, 0),
        (2147483647, -2147483648, 2147483647),
    ]
    rng = random.Random(0x80040CD0)
    vectors += [
        tuple(rng.randrange(-100000, 100000) for _ in range(3)) for _ in range(100)
    ]
    for vector in vectors:
        results = [machine.call("GetVectorLength", *vector) for machine in machines]
        same(results, ("length", vector))
        checked += 1
    for dx, dz, rotation, output in itertools.product(
        (-32768, -32767, -3, 0, 3, 32766, 32767),
        (-32768, 0, 4, 32767),
        (-32768, 0, 32767, 0x18000),
        (8, 40, 72),
    ):
        before = bytearray(b"\x5a" * 96)
        struct.pack_into("<4i", before, 8, 2147483647, -123456, -2147483648, 17)
        struct.pack_into(
            "<4i",
            before,
            40,
            signed(2147483647 + dx),
            654321,
            signed(-2147483648 + dz),
            -19,
        )
        results = []
        for machine in machines:
            put(machine, WORK - 8, b"\x69" * 8 + before + b"\x96" * 8)
            distance = machine.call("GetHorizontalDistance", WORK + 8, WORK + 40)
            result = machine.call(
                "GetHorizontalDistanceAndDirection",
                WORK + 8,
                WORK + 40,
                rotation,
                WORK + output,
            )
            if result != distance:
                raise ValueError(
                    "TRIAL aliased direction output changed the sampled distance"
                )
            results.append(
                (result, get(machine, WORK - 8, 112), tuple(machine.sqrt_inputs))
            )
            actual = get(machine, WORK, 96)
            if (
                actual[:output] != before[:output]
                or actual[output + 2 :] != before[output + 2 :]
                or get(machine, WORK - 8, 8) != b"\x69" * 8
                or get(machine, WORK + 96, 8) != b"\x96" * 8
            ):
                raise ValueError(
                    "TRIAL distance/direction changed unrelated fields or guards"
                )
        same(results, ("distance/direction", dx, dz, rotation, output))
        checked += 1
    return checked


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before engine checks")
    symbols, gp = bindings(), int(spec["gp"], 0)
    sources = independent_sources(symbols)
    machines = [
        TrialMachine(original, symbols, gp),
        TrialMachine(rebuilt, symbols, gp),
        TrialMachine(original, symbols, gp, sources),
    ]
    counts = {
        "spline": check_splines(machines),
        "pose": check_poses(machines),
        "movement/direction": sum(
            geometry.check_movement(machines, random.Random(0x2E8D0))
        ),
        "terrain": check_terrain(machines),
        "collision": check_collision(machines),
        "dimensions": check_dimensions(machines),
        "vectors": check_vectors(machines),
    }
    print(
        f"TRIAL engine: {sum(counts.values())} owned cases pass retail/rebuilt/independent source; {counts}; returning ABI/guards"
    )


if __name__ == "__main__":
    main()
