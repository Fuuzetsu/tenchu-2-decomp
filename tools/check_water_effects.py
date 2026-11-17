#!/usr/bin/env python3
"""Check water-effect construction with the real JP effect pool and RNG.

Reuses the existing bounded instruction fixture and optional surface-oracle
records. Rendering and particle updates are outside this construction check.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_idle import next_random
from check_actor_setup import read
from check_actor_thinking import RANDOM, SEED
from check_effect_pool import (
    MAIN_SYMBOLS as POOL_SYMBOLS,
    STRIDE,
    PoolMachine,
    expect_allocate,
    expect_unlink,
    patch,
    reset,
    run,
    seed_list,
    word,
)
from check_geometry import COS, MOVE_SPEED, ROOT, SIN, short, signed
from check_graphics import get, put

POINT_CREATE, RIPPLE_CREATE, RIPPLE, SPRAY = (
    0x8003CB84,
    0x800447E8,
    0x80044F98,
    0x80045008,
)
POOL, POSITION = 0x80100000, 0x801E0008
SPRITE_CREATE, SPLASH, SPLASH_SPRITE, EMBER_MOTION = (
    0x8003D6B8,
    0x8004518C,
    0x800C5570,
    0x8003E7C8,
)

MAIN_SYMBOLS = {
    **POOL_SYMBOLS,
    "rand": RANDOM,
    "RandomSeed": SEED,
    "GetMoveSpeed": MOVE_SPEED,
    "WaterSplashSprite": SPLASH_SPRITE,
    "CreatePointEffect": POINT_CREATE,
    "CreateWaterRipple": RIPPLE_CREATE,
    "CreateSpriteEffect": SPRITE_CREATE,
    "SpawnWaterRipple": RIPPLE,
    "SpawnWaterSpray": SPRAY,
    "SpawnWaterSplash": SPLASH,
    "DrawEmberSpriteEffect": EMBER_MOTION,
    "rsin": SIN,
    "rcos": COS,
}


class WaterMachine(PoolMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        entry = self.redirects.get(symbols["GetMoveSpeed"], symbols["GetMoveSpeed"])
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.move_speed, begin=entry, end=entry)
        if symbols["rand"] != RANDOM:
            entry = symbols["rand"]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.on_random, begin=entry, end=entry
            )

    def move_speed(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        self.events.append(("move", args[0], *map(short, args[1:])))

    def observe(self, cpu, address, size, data):
        super().observe(cpu, address, size, data)
        if self.pool_entries[address] == "RegisterEffect":
            event, record = self.events[-1]
            self.events[-1] = (event, record, get(self, record, STRIDE))

    def on_random(self, cpu, address, size, data):
        if address != self.symbols["rand"]:
            return
        self.random.append(read(self, self.symbols["RandomSeed"], "<I")[0])
        self.events.append(("random", self.random[-1]))


def peek(expected, address, size):
    for base, region in expected.items():
        offset = address - base
        if 0 <= offset <= len(region) - size:
            return bytes(region[offset : offset + size])
    raise ValueError("water fixture read outside owned memory")


def prepare(machines, count, position, seed, symbols=MAIN_SYMBOLS):
    expected = reset(machines, POOL, symbols=symbols)
    active = seed_list(
        machines, expected, POOL, [i % 5 for i in range(count)], symbols=symbols
    )
    word(
        expected,
        symbols["EffectFreeCursor"],
        symbols["EffectFreeSlots"] + count * 4,
        machines,
    )
    expected[POSITION - 8] = bytearray(
        b"\x69" * 8 + struct.pack("<4i", *position) + b"\x96" * 8
    )
    expected[symbols["RandomSeed"] - 8] = bytearray(
        b"\x71" * 8 + struct.pack("<I", seed) + b"\x17" * 8
    )
    expected[symbols["WaterSplashSprite"] - 8] = bytearray(
        (i * 13 + 37) & 255 for i in range(52)
    )
    for machine in machines:
        for base in (
            POSITION - 8,
            symbols["RandomSeed"] - 8,
            symbols["WaterSplashSprite"] - 8,
        ):
            put(machine, base, bytes(expected[base]))
        machine.random.clear()
    return expected, active


def construct(expected, active, priority, handler, events, symbols=MAIN_SYMBOLS):
    events.append(("allocate",))
    if len(active) == 62:
        record = next(
            address
            for address in active
            if struct.unpack("<i", peek(expected, address, 4))[0] >= 4
        )
        expect_unlink(expected, active, record, 61, symbols)
        events.extend([("remove", record), ("allocate",)])
        clear = expect_allocate(expected, record, 62, symbols)
        events.extend([clear, clear])
    else:
        record = struct.unpack(
            "<I", peek(expected, symbols["EffectFreeSlots"] + len(active) * 4, 4)
        )[0]
        events.append(expect_allocate(expected, record, len(active) + 1, symbols))
    patch(expected, record, struct.pack("<ii", priority, handler))
    if handler == 7:
        patch(expected, record + 12 + 0x12, struct.pack("<h", 1))
    events.append(("register", record, peek(expected, record, STRIDE)))
    word(expected, (active[-1] if active else symbols["EffectList"]) + 8, record)
    active.append(record)
    return record


def ripple(expected, active, source, speed, events, symbols=MAIN_SYMBOLS):
    record = construct(expected, active, 12, 13, events, symbols=symbols)
    payload = record + 12
    # Input is sampled after allocation, registration and the parent-pointer store.
    word(expected, payload + 0x94, 0)
    patch(expected, payload, peek(expected, source, 16))
    patch(expected, payload + 0xA8, struct.pack("<h", 32))
    word(expected, payload + 0x64, speed)
    patch(expected, payload + 0x74, struct.pack("<h", 1))
    patch(expected, payload + 0x7C, struct.pack("<h", 1))
    return record


def spray_burst(expected, active, source, size, lifetime, events, symbols=MAIN_SYMBOLS):
    seed = struct.unpack("<I", peek(expected, symbols["RandomSeed"], 4))[0]

    def random15():
        nonlocal seed
        events.append(("random", seed))
        seed, value = next_random(seed)
        return value

    record = construct(expected, active, 4, 1, events, symbols=symbols)
    payload = record + 12
    word(expected, payload + 0xE4, 0)
    position = list(struct.unpack("<4i", peek(expected, source, 16)))
    position[1] = signed(position[1] - (size >> 2))
    patch(expected, payload, struct.pack("<4i", *position))
    for i in range(12):
        x = (random15() & 63) + 64
        if random15() & 1:
            x = -x
        y = random15() & 511
        z = (random15() & 63) + 64
        if random15() & 1:
            z = -z
        patch(expected, payload + 0x10 + i * 8, struct.pack("<3h", x, y, z))
        patch(
            expected,
            payload + 0x70 + i * 8,
            struct.pack("<3h", x >> 2, -80, z >> 2),
        )
    patch(expected, payload + 0xD0, bytes((127, 127, 143)))
    patch(expected, payload + 0xDE, struct.pack("<3h", lifetime, 8, 1))
    word(expected, symbols["RandomSeed"], seed)
    return record


def spray(expected, active, source, size, events, symbols=MAIN_SYMBOLS):
    for _ in range(4):
        spray_burst(expected, active, source, size, 32, events, symbols=symbols)


def splash(expected, active, source, size, events, math_machine, symbols=MAIN_SYMBOLS):
    record = construct(expected, active, 6, 7, events, symbols=symbols)
    payload = record + 12
    word(expected, payload + 0xD8, 0)
    patch(expected, payload, peek(expected, source, 12))
    patch(expected, payload + 0xC, struct.pack("<4h", 0, -20, 0, 8))
    patch(expected, payload + 0x14, bytes((128, 128, 128)))
    patch(expected, payload + 0x18, struct.pack("<3h", -8, -8, -8))
    patch(
        expected,
        payload + 0x20,
        struct.pack(
            "<4h", short(size), short(size), short(size >> 4), short(size >> 4)
        ),
    )
    word(expected, payload + 0x28, 1)
    word(expected, payload + 0x2C, symbols["WaterSplashSprite"])
    patch(expected, payload + 0xCC, struct.pack("<h", 16))
    y = struct.unpack("<i", peek(expected, payload + 4, 4))[0]
    word(expected, payload + 4, y - 60)
    speed = short(size >> 5)
    for i in range(8):
        sine = short(-math_machine.call(symbols["rsin"], i * 512))
        cosine = short(-math_machine.call(symbols["rcos"], i * 512))
        x = short(signed(sine * speed) >> 12)
        z = short(signed(cosine * speed) >> 12)
        patch(expected, payload + 0x7C + i * 8, struct.pack("<3h", x, 0, z))
        events.append(("move", payload + 0x7C + i * 8, speed, 0, i * 512))
    word(expected, payload + 0xDC, symbols["DrawEmberSpriteEffect"])
    for i in range(4):
        points = (
            spray_burst(expected, active, source, size, 20, events, symbols=symbols)
            + 12
        )
        ring = construct(expected, active, 12, 13, events, symbols=symbols) + 12
        word(expected, ring + 0x94, 0)
        # The new allocation may have evicted and cleared the spray record.
        x = struct.unpack("<i", peek(expected, source, 4))[0]
        dx = struct.unpack("<h", peek(expected, points + 0x10, 2))[0]
        word(expected, ring, x + dx * 8)
        patch(expected, ring + 4, peek(expected, source + 4, 4))
        z = struct.unpack("<i", peek(expected, source + 8, 4))[0]
        dz = struct.unpack("<h", peek(expected, points + 0x14, 2))[0]
        patch(expected, ring + 0x98, struct.pack("<h", -15 - i * 4))
        patch(expected, ring + 0xA8, struct.pack("<h", 30))
        word(expected, ring + 0x64, 20)
        patch(expected, ring + 0x74, struct.pack("<h", 1))
        patch(expected, ring + 0x7C, struct.pack("<h", 1))
        word(expected, ring + 8, z + dz * 8)


def check_construction(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for initial, (entry, priority, handler) in itertools.product(
        (0, 61, 62),
        (
            (symbols["CreatePointEffect"], 4, 1),
            (symbols["CreateWaterRipple"], 12, 13),
            (symbols["CreateSpriteEffect"], 6, 7),
        ),
    ):
        expected, active = prepare(
            machines, initial, (1, 2, 3, -4), 0x12345678, symbols=symbols
        )
        events = []
        record = construct(expected, active, priority, handler, events, symbols=symbols)
        run(machines, expected, entry, result=record + 12, events=events)
        count += 1
    return count


def check_spawns(machines, symbols=MAIN_SYMBOLS):
    positions = (
        (0, 0, 0, 17),
        (-1, -5, -32768, -19),
        (2147483647, -2147483648, -2147483648, 0x76543210),
    )
    speeds = (-2147483648, -65536, -1, 0, 20, 59, 32767, 65536, 2147483647)
    ripples = sprays = 0
    for initial, position, speed in itertools.product((0, 61, 62), positions, speeds):
        expected, active = prepare(
            machines, initial, position, 0x87654321, symbols=symbols
        )
        events = []
        ripple(expected, active, POSITION, speed, events, symbols=symbols)
        run(
            machines,
            expected,
            symbols["SpawnWaterRipple"],
            (POSITION, speed),
            events=events,
        )
        ripples += 1
    sizes = (-2147483648, -32768, -5, -4, -1, 0, 1, 3, 4, 1024, 65537, 2147483647)
    for initial, seed, size in itertools.product(
        (0, 60, 61, 62), (0, 1, 0xFFFFFFFF), sizes
    ):
        expected, active = prepare(
            machines, initial, positions[sprays % len(positions)], seed, symbols=symbols
        )
        events = []
        spray(expected, active, POSITION, size, events, symbols=symbols)
        run(
            machines,
            expected,
            symbols["SpawnWaterSpray"],
            (POSITION, size),
            events=events,
        )
        if any(len(machine.random) != 240 for machine in machines):
            raise ValueError("water spray did not use exactly 240 RNG draws")
        sprays += 1
    return ripples, sprays


def check_aliases(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for entry, value in itertools.product(
        (
            symbols["SpawnWaterRipple"],
            symbols["SpawnWaterSpray"],
            symbols["SpawnWaterSplash"],
        ),
        (-5, 0, 1024, 2147483647),
    ):
        for initial, source in (
            (0, POOL),
            (0, POOL + 12),
            (61, POOL + 60 * STRIDE),
            (62, POOL + 4 * STRIDE + 12),
        ):
            expected, active = prepare(
                machines, initial, (1, -2, 3, -4), 17, symbols=symbols
            )
            events = []
            if entry == symbols["SpawnWaterSplash"]:
                splash(
                    expected,
                    active,
                    source,
                    value,
                    events,
                    machines[0],
                    symbols=symbols,
                )
            else:
                (ripple if entry == symbols["SpawnWaterRipple"] else spray)(
                    expected, active, source, value, events, symbols=symbols
                )
            run(machines, expected, entry, (source, value), events=events)
            count += 1
    return count


def check_splashes(machines, symbols=MAIN_SYMBOLS):
    count = 0
    positions = (
        (0, 0, 0, 17),
        (-1, -5, -32768, -19),
        (2147483647, -2147483648, -2147483648, 0x76543210),
    )
    sizes = (-2147483648, -32768, -5, -4, -1, 0, 1, 3, 4, 1024, 65537, 2147483647)
    for initial, seed, size in itertools.product(
        (0, 54, 60, 61, 62), (0, 1, 0xFFFFFFFF), sizes
    ):
        expected, active = prepare(
            machines, initial, positions[count % len(positions)], seed, symbols=symbols
        )
        events = []
        splash(expected, active, POSITION, size, events, machines[0], symbols=symbols)
        run(
            machines,
            expected,
            symbols["SpawnWaterSplash"],
            (POSITION, size),
            events=events,
        )
        if any(len(machine.random) != 240 for machine in machines):
            raise ValueError("water splash did not use exactly 240 RNG draws")
        count += 1

    # With one eligible record, every allocation replaces the same slot. A
    # ripple therefore reads particle offsets from the record it just cleared.
    for victim, alias, size in itertools.product(
        (0, 61), (None, 0, 12), (-5, 1024, 2147483647)
    ):
        expected, active = prepare(
            machines, 62, (121, -777, -333, -1), 0xFEDCBA98, symbols=symbols
        )
        for i, record in enumerate(active):
            word(expected, record, 4 if i == victim else i % 4, machines)
        source = POSITION if alias is None else active[victim] + alias
        events = []
        splash(expected, active, source, size, events, machines[0], symbols=symbols)
        run(
            machines,
            expected,
            symbols["SpawnWaterSplash"],
            (source, size),
            events=events,
        )
        count += 1
    return count


def vector(machine, address, fmt):
    return dict(zip(("x", "y", "z"), read(machine, address, fmt), strict=True))


def parent(machine, address):
    return None if read(machine, address, "<I")[0] == 0 else "unexpected"


def decode_ripple(machine, record):
    payload = record + 12
    x, y, z = read(machine, payload, "<3i")
    return {
        "Ripple": {
            "position": dict(x=x, y=y, z=z),
            "parent": parent(machine, payload + 0x94),
            "age": read(machine, payload + 0x98, "<h")[0],
            "lifetime": read(machine, payload + 0xA8, "<h")[0],
            "speed": read(machine, payload + 0x64, "<i")[0],
            "plane": {
                "extent": [
                    read(machine, payload + offset, "<h")[0] for offset in (0x74, 0x7C)
                ],
                "slope": [
                    read(machine, payload + offset, "<h")[0] for offset in (0x84, 0x8C)
                ],
            },
        }
    }


def decode_points(machine, record):
    payload = record + 12
    return {
        "Points": {
            "position": vector(machine, payload, "<3i"),
            "parent": parent(machine, payload + 0xE4),
            "particles": [
                {
                    "position": vector(machine, payload + 0x10 + i * 8, "<3h"),
                    "velocity": vector(machine, payload + 0x70 + i * 8, "<3h"),
                }
                for i in range(12)
            ],
            "color": list(get(machine, payload + 0xD0, 3)),
            "color_step": vector(machine, payload + 0xD4, "<3h"),
            "age": read(machine, payload + 0xDC, "<h")[0],
            "lifetime": read(machine, payload + 0xDE, "<h")[0],
            "gravity": read(machine, payload + 0xE0, "<h")[0],
            "blend": read(machine, payload + 0xE2, "<h")[0],
            "size": None,
        }
    }


def decode_sprites(machine, record):
    payload = record + 12
    frame_count = read(machine, payload + 0x28, "<i")[0]
    frames = [
        read(machine, payload + 0x2C + i * 4, "<I")[0] for i in range(frame_count)
    ]
    if (
        frames != [SPLASH_SPRITE]
        or read(machine, payload + 0xDC, "<I")[0] != EMBER_MOTION
    ):
        raise ValueError("unexpected splash sprite or motion callback")
    return {
        "Sprites": {
            "position": vector(machine, payload, "<3i"),
            "parent": parent(machine, payload + 0xD8),
            "velocity": vector(machine, payload + 0xC, "<3h"),
            "color": list(get(machine, payload + 0x14, 3)),
            "color_step": vector(machine, payload + 0x18, "<3h"),
            "size": [
                list(read(machine, payload + offset, "<2h")) for offset in (0x20, 0x24)
            ],
            "frames": [
                {"image": 29, "duration": read(machine, payload + 0x4C, "<h")[0]}
            ],
            "particles": [
                {
                    "offset": vector(machine, payload + 0x7C + i * 8, "<3h"),
                    "age": read(machine, payload + 0xBC + i * 2, "<h")[0],
                    "frame": read(machine, payload + 0x6C + i * 2, "<h")[0],
                    "clock": read(machine, payload + 0x5C + i * 2, "<h")[0],
                }
                for i in range(read(machine, payload + 0x12, "<h")[0])
            ],
            "lifetime": read(machine, payload + 0xCC, "<h")[0],
            "spin": read(machine, payload + 0xCE, "<h")[0],
            "gravity": read(machine, payload + 0xD0, "<h")[0],
            "depth_offset": read(machine, payload + 0xD4, "<i")[0],
            "motion": "Embers",
        }
    }


def replay_water(machines, directory):
    count = 0
    with (directory / "jp-surface-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            if not row["commands"] or any(
                c["name"] not in ("ripple", "splash") for c in row["commands"]
            ):
                continue
            expected, active = prepare(machines, 0, (0, 0, 0, 0), row["seed"])
            for command in row["commands"]:
                patch(
                    expected,
                    POSITION,
                    struct.pack("<4i", *command["position"], 0),
                    machines,
                )
                events = []
                if command["name"] == "ripple":
                    entry, value = RIPPLE, command["speed"]
                    ripple(expected, active, POSITION, value, events)
                else:
                    entry, value = SPLASH, command["size"]
                    splash(expected, active, POSITION, value, events, machines[0])
                run(
                    machines,
                    expected,
                    entry,
                    (POSITION, value),
                    events=events,
                )
            for machine in machines:
                decoders = {1: decode_points, 7: decode_sprites, 13: decode_ripple}
                actual = [
                    decoders[read(machine, record + 4, "<i")[0]](machine, record)
                    for record in active
                ]
                if (
                    actual != row["before"]
                    or read(machine, SEED, "<I")[0] != row["seed_after"]
                ):
                    raise ValueError(
                        f"saved JP water construction differs: record {count}"
                    )
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before water-effect checks")
    machines = [WaterMachine(original), WaterMachine(rebuilt)]
    constructors = check_construction(machines)
    ripples, sprays = check_spawns(machines)
    splashes = check_splashes(machines)
    aliases = check_aliases(machines)
    print(
        f"Water effects: {constructors} constructor, {ripples} ripple, {sprays} spray, {splashes} splash and {aliases} alias cases pass"
    )
    if args.private:
        print(
            f"Existing JP surface oracle: {replay_water(machines, args.private)} water construction records pass"
        )


if __name__ == "__main__":
    main()
