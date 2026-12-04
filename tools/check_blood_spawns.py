#!/usr/bin/env python3
"""Check blood/impact construction against scalar and saved JP expectations.

Reuses the pool, weighted-particle and bounded SDK normalization fixtures.
Private replay uses the existing JP surface construction records, including
mixed blood/pool/ripple/splash/impact sequences and actual disc-map queries.
This establishes neither drawing nor ordinary play.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import read
from check_actor_thinking import SEED
from check_blood_effects import (
    MAIN_SYMBOLS as BLOOD_SYMBOLS,
    ARENA,
    CURRENT_NODE,
    BloodMachine,
    decode as decode_blood,
    setup as prepare_blood,
)
from check_effect_pool import CAPACITY, CURSOR, LIST, SLOTS, STRIDE, patch, verify, word
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_particle_bursts import (
    MAIN_SYMBOLS as PARTICLE_SYMBOLS,
    CONTROLS,
    POINT,
    TABLES,
    initialize,
    integer,
)
from check_sprite_effects import divide
from check_sprite_spawns import half, random15
from check_surface_effects import POOL_SPAWN, decode as decode_surface
from check_terrain_height import HeightMachine
from check_water_effects import (
    POSITION,
    RIPPLE,
    SPLASH,
    construct,
    decode_points,
    decode_ripple,
    decode_sprites,
    peek,
)
from disc import File, name_hash, volume_files

BLOOD, HIT, IMPACT, DIRECTED, NARROW = (
    0x80042130,
    0x80042104,
    0x80041AE4,
    0x80041C94,
    0x80041E60,
)
PHASE, DIRECTION = 0x8008E930, 0x801E0048
NORMAL, NORMAL_INPUT, NORMAL_OUTPUT = 0x8006FDDC, 0x801E0088, 0x801E00A8
ZERO_SPEED = BLOOD + 0x90


MAIN_SYMBOLS = {
    **BLOOD_SYMBOLS,
    **PARTICLE_SYMBOLS,
    "SpawnBlood": BLOOD,
    "SpawnHitBlood": HIT,
    "SpawnImpactParticles": IMPACT,
    "SpawnDirectionalBlood": DIRECTED,
    "SpawnNarrowImpactParticles": NARROW,
    "BloodBurstPhase": PHASE,
    "VectorNormalS": NORMAL,
    "InitPointBurst": POINT,
    "PointBurstWeights": TABLES,
    "RandomSeed": SEED,
    "rsin": SIN,
    "rcos": COS,
}


class ZeroBloodSpeed(Exception):
    pass


class BloodSpawnMachine(BloodMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.zero_speed = symbols["SpawnBlood"] + 0x90
        self.spawn_entries = {
            self.redirects.get(symbols[name], symbols[name]): symbols[name]
            for name in ("VectorNormalS", "InitPointBurst")
        }
        entry = self.redirects.get(symbols["SpawnBlood"], symbols["SpawnBlood"]) + 0x90
        self.spawn_entries[entry] = self.zero_speed
        for entry in self.spawn_entries:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.spawn, begin=entry, end=entry)
        normal = symbols["VectorNormalS"]
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=normal + 0x74, end=normal + 0x130
        )

    normal = HeightMachine.normal

    def move_speed(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        target = "controls" if 0x801FEE00 <= args[0] < 0x801FF000 else args[0]
        self.events.append(("move", target, *map(short, args[1:])))

    def spawn(self, cpu, address, size, data):
        address = self.spawn_entries[address]
        if address == self.zero_speed:
            self.events.append(("zero_speed",))
            raise ZeroBloodSpeed()
        elif address == self.symbols["VectorNormalS"]:
            source = cpu.reg_read(mips.UC_MIPS_REG_A0)
            self.events.append(("normal", source, read(self, source, "<3i")))
        else:
            args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
            controls = tuple(read(self, args[2] + i * 8, "<3h") for i in range(4))
            self.events.append(("burst", args[0], args[1], controls, signed(args[3])))


def setup(machines, count, seed=1, phase=0, symbols=MAIN_SYMBOLS):
    expected, active, _ = prepare_blood(machines, None, count, 0, symbols=symbols)
    for address, data in (
        (POSITION, struct.pack("<4i", 1234567, -7654321, 32768, 0x76543210)),
        (DIRECTION, struct.pack("<4i", -70000, 12345, 80000, -17)),
        (symbols["RandomSeed"], struct.pack("<I", seed)),
    ):
        expected[address - 8] = bytearray(b"\x69" * 8 + data + b"\x96" * 8)
    base = symbols["WeatherEnabled"] - 8
    region = expected[base]
    end = symbols["BloodBurstPhase"] + 12
    region.extend(bytes((i * 17 + 71) & 255 for i in range(end - base - len(region))))
    word(expected, symbols["BloodBurstPhase"], phase)
    expected[symbols["PointBurstWeights"] - 8] = bytearray(
        get(machines[0], symbols["PointBurstWeights"] - 8, 256)
    )
    for machine in machines:
        machine.random.clear()
        for base, data in expected.items():
            put(machine, base, bytes(data))
    return expected, active


def move(math_machine, forward, yaw, symbols=MAIN_SYMBOLS):
    forward, yaw = short(forward), short(yaw)
    sine = short(-math_machine.call(symbols["rsin"], yaw))
    cosine = short(-math_machine.call(symbols["rcos"], yaw))
    return short(signed(sine * forward) >> 12), short(signed(cosine * forward) >> 12)


def burst(expected, payload, source, controls, gravity, events, symbols=MAIN_SYMBOLS):
    controls = tuple(tuple(map(short, vector)) for vector in controls)
    events.append(("burst", payload, source, controls, gravity))
    data = bytearray().join(struct.pack("<4h", *v, 0) for v in controls)
    initialize(
        expected | {CONTROLS: data},
        payload,
        source,
        CONTROLS,
        gravity,
        0,
        symbols=symbols,
    )


def remainder(value, divisor):
    return value - divide(value, divisor) * divisor


def blood(
    expected,
    active,
    source,
    yaw,
    speed,
    gravity,
    events,
    math_machine,
    symbols=MAIN_SYMBOLS,
):
    spread = signed(speed) >> 1
    for i in range(3):
        payload = construct(expected, active, 4, 1, events, symbols=symbols) + 12
        word(expected, payload + 0xE4, 0)
        controls = []
        for j in range(4):
            value = random15(expected, events, symbols=symbols)
            if not spread:
                events.append(("zero_speed",))
                raise ZeroBloodSpeed()
            forward = short(speed - remainder(value, spread))
            angle = short(yaw + (-64 if j % 2 == 0 else 64))
            events.append(("move", "controls", forward, 0, angle))
            x, z = move(math_machine, forward, angle, symbols=symbols)
            controls.append((x, -20 if j < 2 else 0, z))
        burst(
            expected,
            payload,
            source,
            controls,
            short(gravity >> 1),
            events,
            symbols=symbols,
        )
        half(expected, payload + 0xDC, -i * 4)
        half(expected, payload + 0xDE, 24)
        patch(expected, payload + 0xD0, bytes((128, 0, 0)))
        patch(expected, payload + 0xD4, bytes(6))
        half(expected, payload + 0xE2, 0)
    word(
        expected,
        symbols["BloodBurstPhase"],
        (integer(expected, symbols["BloodBurstPhase"], "<I") + 1) & 1,
    )
    payload = construct(expected, active, 8, 9, events, symbols=symbols) + 12
    word(expected, payload + 0x94, 0)
    for j, offset in enumerate((-160, 160, -320, 320)):
        value = random15(expected, events, symbols=symbols)
        phase = integer(expected, symbols["BloodBurstPhase"], "<H")
        forward = short(speed + phase * 32 - remainder(value, spread))
        angle = short(yaw + offset)
        target = payload + 0x40 + j * 8
        events.append(("move", target, forward, 0, angle))
        x, z = move(math_machine, forward, angle, symbols=symbols)
        half(expected, target, x)
        half(expected, target + 4, z)
    half(expected, payload + 0xA8, 180)
    half(expected, payload + 0xAA, gravity)
    for j in range(4):
        half(expected, payload + 0x98 + j * 2, integer(expected, payload + 0xA8, "<h"))
    count = random15(expected, events, symbols=symbols) & 3
    for j in range(count + 1):
        value = random15(expected, events, symbols=symbols)
        phase = integer(expected, symbols["BloodBurstPhase"], "<H")
        half(
            expected,
            payload + 0x42 + j * 8,
            -spread - phase * 32 - remainder(value, spread),
        )
        patch(expected, payload + j * 16, peek(expected, source, 16))
        half(expected, payload + 0x98 + j * 2, -j - phase * 4)
        word(
            expected,
            payload + 0x64 + j * 4,
            random15(expected, events, symbols=symbols) % 200 + 150,
        )


def impact(
    expected,
    active,
    source,
    direction,
    mode,
    color,
    gravity,
    events,
    math_machine,
    symbols=MAIN_SYMBOLS,
):
    vector = struct.unpack("<3i", peek(expected, direction, 12))
    if mode == symbols["SpawnDirectionalBlood"]:
        normal = tuple(map(short, vector))
    else:
        events.append(("normal", direction, vector))
        put(math_machine, NORMAL_INPUT, struct.pack("<3i", *vector))
        math_machine.call(symbols["VectorNormalS"], NORMAL_INPUT, NORMAL_OUTPUT)
        normal = read(math_machine, NORMAL_OUTPUT, "<3h")
    if mode == symbols["SpawnNarrowImpactParticles"]:
        heights, shift, gravity = (-10, -20, 20, 10), 9, 0
    else:
        start, end = (
            (-20, 40) if mode == symbols["SpawnDirectionalBlood"] else (-40, -20)
        )
        heights = [
            (start if i < 2 else end) - random15(expected, events, symbols=symbols) % 20
            for i in range(4)
        ]
        shift = 8
        gravity = short(gravity) if mode == symbols["SpawnDirectionalBlood"] else 6
    payload = construct(expected, active, 4, 1, events, symbols=symbols) + 12
    word(expected, payload + 0xE4, 0)
    x, _, z = normal
    controls = [
        ((x + side * z) >> shift, heights[i], (z + side * x) >> shift)
        for i, side in enumerate((2, -2, 2, -2))
    ]
    burst(expected, payload, source, controls, gravity, events, symbols=symbols)
    half(
        expected, payload + 0xDE, 30 if mode == symbols["SpawnDirectionalBlood"] else 24
    )
    half(expected, payload + 0xDC, 0)
    if mode == symbols["SpawnDirectionalBlood"]:
        word(expected, payload + 0xD0, color)
    else:
        patch(expected, payload + 0xD0, bytes((128, 128, 64)))
    patch(expected, payload + 0xD4, bytes(6))
    half(expected, payload + 0xE2, 1)
    return payload


def run(machines, expected, entry, args, events, result=None, stopped=False):
    for machine in machines:
        machine.events.clear()
        try:
            returned = machine.checked_call(entry, *args)
        except ZeroBloodSpeed:
            if not stopped:
                raise ValueError("unexpected zero-speed trap") from None
        else:
            if stopped or (result is not None and returned & 0xFFFFFFFF != result):
                raise ValueError("blood spawn result/stopping point differs")
        if machine.events != events:
            mismatch = next(
                (
                    i
                    for i, pair in enumerate(zip(machine.events, events))
                    if pair[0] != pair[1]
                ),
                min(len(machine.events), len(events)),
            )
            raise ValueError(
                f"blood spawn call order differs at {mismatch}: {machine.events[mismatch : mismatch + 2]} != {events[mismatch : mismatch + 2]}"
            )
    verify(machines, expected)


def check_owned(machines, math_machine, symbols=MAIN_SYMBOLS):
    count = traps = 0
    yaws = (-2147483648, -65537, -32768, -1, 0, 1024, 32767, 65536, 2147483647)
    gravities = (-2147483648, -65537, -32768, -1, 0, 17, 32767, 65536, 2147483647)
    for initial, seed, speed in itertools.product(
        (0, 59, 60, 61, 62),
        (0, 1, 17, 0xFFFFFFFF),
        (-2147483648, -65537, -32768, -3, -1, 2, 100, 32767, 65536, 2147483647),
    ):
        expected, active = setup(
            machines, initial, seed, count % 4 - 2, symbols=symbols
        )
        args = (
            POSITION,
            yaws[count % len(yaws)],
            speed,
            gravities[count % len(gravities)],
        )
        events = []
        blood(expected, active, *args, events, math_machine, symbols=symbols)
        run(machines, expected, symbols["SpawnBlood"], args, events)
        count += 1
    for initial, yaw in itertools.product((0, 60, 62), yaws):
        expected, active = setup(
            machines, initial, 0x12345678, count % 2, symbols=symbols
        )
        events = []
        blood(
            expected,
            active,
            POSITION,
            short(yaw),
            100,
            20,
            events,
            math_machine,
            symbols=symbols,
        )
        run(machines, expected, symbols["SpawnHitBlood"], (POSITION, yaw), events)
        count += 1
    for initial, offset in itertools.product((0, 61, 62), (0, 12, 28, 0xE4)):
        expected, active = setup(machines, initial, 0xDEADBEEF, 1, symbols=symbols)
        victim = ARENA if initial == 0 else active[4] if initial == 62 else active[-1]
        source = victim + offset
        events = []
        blood(
            expected,
            active,
            source,
            -32767,
            -777,
            -65537,
            events,
            math_machine,
            symbols=symbols,
        )
        run(
            machines,
            expected,
            symbols["SpawnBlood"],
            (source, -32767, -777, -65537),
            events,
        )
        count += 1
    for initial, speed in itertools.product((0, 61, 62), (0, 1)):
        expected, active = setup(machines, initial, 17, 0xFFFFFFFF, symbols=symbols)
        events = []
        try:
            blood(
                expected,
                active,
                POSITION,
                0,
                speed,
                20,
                events,
                math_machine,
                symbols=symbols,
            )
        except ZeroBloodSpeed:
            pass
        else:
            raise ValueError("zero-speed model did not stop")
        run(
            machines,
            expected,
            symbols["SpawnBlood"],
            (POSITION, 0, speed, 20),
            events,
            stopped=True,
        )
        traps += 1
    vectors = (
        (0, 0, 0),
        (4096, 0, 0),
        (0, -4096, 0),
        (0, 0, -4096),
        (-32768, 0, 0),
        (32767, -32767, 0),
        (-70000, 12345, 80000),
    )
    for mode, initial, vector, seed in itertools.product(
        (
            symbols["SpawnImpactParticles"],
            symbols["SpawnDirectionalBlood"],
            symbols["SpawnNarrowImpactParticles"],
        ),
        (0, 61, 62),
        vectors,
        (0, 1, 0xFFFFFFFF),
    ):
        expected, active = setup(machines, initial, seed, symbols=symbols)
        patch(expected, DIRECTION, struct.pack("<3i", *vector), machines)
        color, gravity = (
            (0x00000080, 0xFF123456, 0)[count % 3],
            gravities[count % len(gravities)],
        )
        events = []
        result = impact(
            expected,
            active,
            POSITION,
            DIRECTION,
            mode,
            color,
            gravity,
            events,
            math_machine,
            symbols=symbols,
        )
        args = (
            (POSITION, DIRECTION, color, gravity)
            if mode == symbols["SpawnDirectionalBlood"]
            else (POSITION, DIRECTION)
        )
        run(
            machines,
            expected,
            mode,
            args,
            events,
            result=result if mode == symbols["SpawnDirectionalBlood"] else None,
        )
        count += 1
    for mode, offset in itertools.product(
        (
            symbols["SpawnImpactParticles"],
            symbols["SpawnDirectionalBlood"],
            symbols["SpawnNarrowImpactParticles"],
        ),
        (0, 12, 28),
    ):
        expected, active = setup(machines, 62, 17, symbols=symbols)
        victim = active[4]
        patch(expected, victim + 12, struct.pack("<4i", 17, -31, 4096, 255), machines)
        events = []
        result = impact(
            expected,
            active,
            victim + offset,
            victim + 12,
            mode,
            0xFE000080,
            -17,
            events,
            math_machine,
            symbols=symbols,
        )
        args = (
            (victim + offset, victim + 12, 0xFE000080, -17)
            if mode == symbols["SpawnDirectionalBlood"]
            else (victim + offset, victim + 12)
        )
        run(
            machines,
            expected,
            mode,
            args,
            events,
            result=result if mode == symbols["SpawnDirectionalBlood"] else None,
        )
        count += 1
    return count, traps


def entries(machine):
    result, visited = [], set()
    record = read(machine, LIST + 8, "<I")[0]
    while record:
        if (
            record in visited
            or not ARENA <= record < ARENA + 62 * STRIDE
            or (record - ARENA) % STRIDE
        ):
            raise ValueError("invalid constructed effect list")
        visited.add(record)
        kind = read(machine, record + 4, "<i")[0]
        if kind == 9:
            result.append({"Blood": decode_blood(machine, record, None)})
        elif kind == 10:
            if read(machine, record + 12 + 0x94, "<I")[0]:
                raise ValueError("unexpected pool parent")
            result.append({"Pool": decode_surface(machine, record, None, pool=True)})
        else:
            result.append(
                {1: decode_points, 7: decode_sprites, 13: decode_ripple}[kind](
                    machine, record
                )
            )
        record = read(machine, record + 8, "<I")[0]
    return result


def replay(machines, directory, volume):
    files = volume_files(File(volume))
    records = calls = descriptors = 0
    for line_number, line in enumerate(
        (directory / "jp-surface-oracle.jsonl").read_text().splitlines(), 1
    ):
        row = json.loads(line)
        expected, _ = setup(machines, 0, row["seed"], int(row["phase"]))
        load_map(machines, files, row["map"])
        size = files[
            (
                name_hash(r"o:\cdimage\game\stage\map" + str(row["map"])),
                name_hash("map.mcd"),
            )
        ].size
        expected[MAP] = bytearray(get(machines[0], MAP, size))
        del expected[CURRENT_NODE - 8]
        expected[TERRAIN - 8] = bytearray(
            b"\x69" * 8 + struct.pack("<7I", MAP, 0, 0, 0, 0, 0, 0) + b"\x96" * 8
        )
        for machine in machines:
            put(machine, TERRAIN - 8, bytes(expected[TERRAIN - 8]))
            machine.responses = None
        for command in row["commands"]:
            position = command["position"]
            if isinstance(position, dict):
                position = [position[axis] for axis in "xyz"]
            patch(expected, POSITION, struct.pack("<4i", *position, 0), machines)
            match command["name"]:
                case "blood":
                    entry, args = (
                        BLOOD,
                        (
                            POSITION,
                            command["yaw"],
                            command["speed"],
                            command["gravity"],
                        ),
                    )
                case "impact":
                    patch(
                        expected,
                        DIRECTION,
                        struct.pack("<3i", *command["direction"]),
                        machines,
                    )
                    entry, args = IMPACT, (POSITION, DIRECTION)
                case "pool":
                    entry, args = POOL_SPAWN, (POSITION,)
                case "ripple":
                    entry, args = RIPPLE, (POSITION, command["speed"])
                case "splash":
                    entry, args = SPLASH, (POSITION, command["size"])
                case _:
                    raise ValueError("unsupported saved surface command")
            for machine in machines:
                machine.events.clear()
                machine.checked_call(entry, *args)
            if any(machine.events != machines[0].events for machine in machines[1:]):
                raise ValueError(
                    f"surface construction calls differ at line {line_number}"
                )
            # Captured descriptors/RNG/phase below are independent evidence.
            # Here compare all runs and preserve every guard/immutable region.
            for base, length in (
                (ARENA, CAPACITY * STRIDE),
                (SLOTS, CAPACITY * 4),
                (LIST + 8, 4),
                (CURSOR, 4),
                (SEED, 4),
                (PHASE, 4),
                (TERRAIN, 28),
            ):
                patch(expected, base, get(machines[0], base, length))
            verify(machines, expected)
            calls += 1
        for machine in machines:
            if (
                entries(machine) != row["before"]
                or read(machine, SEED, "<I")[0] != row["seed_after"]
                or bool(read(machine, PHASE, "<I")[0]) != row["phase_after"]
            ):
                raise ValueError(
                    f"saved JP surface construction differs at line {line_number}"
                )
        records += 1
        descriptors += len(row["before"])
    print(
        f"Existing JP surface construction: {records} records / {calls} calls / {descriptors} descriptors pass",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError(
            "run the exact GAME.EXE build before blood construction checks"
        )
    machines = [
        BloodSpawnMachine(original),
        BloodSpawnMachine(rebuilt),
    ]
    count, traps = check_owned(machines, BloodSpawnMachine(original))
    print(
        f"Blood/impact construction: {count} returning cases and {traps} zero-speed stops pass original/rebuilt",
        flush=True,
    )
    if args.private:
        if args.volume is None:
            parser.error("--private needs the user's extracted --volume")
        replay(machines, args.private, args.volume)


if __name__ == "__main__":
    main()
