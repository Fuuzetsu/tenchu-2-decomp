#!/usr/bin/env python3
"""Check mission-map packets and reveal state against retail and readable C.

Reuses the existing guarded-memory, ABI, packet and scalar-geometry machinery.
SDK packet setup, work-base access and trigonometry execute. This is instruction
evidence, not rendered pixels, controller capture/replay or ordinary play.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import COS, MOVE_SPEED, ROOT, SIN, Machine, short, signed
from check_gpu_packets import SET_WORK
from check_graphics import put
from check_map_models import owned
from check_model_draw import CURRENT_OT, GET_WORK, WORK_BASE
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

DRAW, MODE = 0x80058AE0, 0x8006F4D0
DRAFT, MOVE_C = 0x80180000, 0x80190000
MAP, PLAYER, TICK = 0x8008E9C2, 0x8008E9C4, 0x8008EAA4
MARKERS, COLORS, SCALES, LAYER_POINTERS = (
    0x80083D44,
    0x80083D5C,
    0x80083D74,
    0x80083E9C,
)
COMMAND, REVEALED, EXPLORED, PROGRESS, LAST = (
    0x80084018,
    0x8008E984,
    0x8008E988,
    0x8008E990,
    0x8008E994,
)
BASE, ACTOR, PLAYER_ACTOR, OTHER_ACTOR = (
    0x80120000,
    0x80120080,
    0x80120400,
    0x80120600,
)
POINTS, OTHER_POINT, ROTATION, OTHER_ROTATION = (
    0x80121000,
    0x80121100,
    0x80121200,
    0x80121210,
)
LAYERS, EXPLORATION, PACKET, OT, TAGS = (
    0x80121400,
    0x80121500,
    0x80122000,
    0x80124000,
    0x80124100,
)
GP_NAMES = (
    "MissionMapLastDrawTick",
    "MissionMapRevealProgress",
    "MissionMapRevealed",
    "MapExplorationBits",
)


class LayerBoundary(Exception):
    pass


def value(expected, address, fmt="<I"):
    return struct.unpack(fmt, peek(expected, address, struct.calcsize(fmt)))[0]


class MapMachine(ThinkingMachine):
    def __init__(self, image, draft=None, movement=None):
        super().__init__(image)
        self.events, self.changes, self.counts = [], {}, {}
        self.layer_boundary = 0
        self.cpu.hook_add(
            unicorn.UC_HOOK_MEM_READ,
            self.check_layer,
            begin=(LAYERS + 34) & 0x1FFFFF,
            end=(LAYERS + 34) & 0x1FFFFF,
        )
        self.routes = {}
        if draft is not None:
            put(self, DRAFT, draft)
            put(self, MOVE_C, movement)
            self.routes = {DRAW: DRAFT, MOVE_SPEED: MOVE_C}
            for entry in self.routes:
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
                )
        for entry in (MODE, GET_WORK, MOVE_SPEED, SET_WORK):
            at = self.routes.get(entry, entry)
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def check_layer(self, cpu, access, address, size, value, data):
        if self.layer_boundary:
            raise LayerBoundary(self.layer_boundary)

    def observe(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        if address == MODE:
            event = (
                "mode",
                *args[1:],
                read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<I")[0],
                *read(self, PROGRESS, "<2i"),
            )
        elif address == GET_WORK:
            event = (
                "get",
                read(self, WORK_BASE, "<I")[0],
                read(self, MARKERS + 20, "<I")[0],
            )
        elif address == SET_WORK:
            event = ("set", args[0])
        else:
            event = ("move", *(signed(arg) for arg in args[1:]))
        self.events.append(event)
        key = (event[0], self.counts.get(event[0], 0))
        self.counts[event[0]] = key[1] + 1
        for at, changed in self.changes.get(key, ()):
            put(self, at, changed)


def setup(
    machines,
    original,
    *,
    map_id=4,
    tick=8,
    last=7,
    progress=0,
    buttons=0,
    previous=0,
    revealed=0,
    markers=31,
    yaw=0,
    xyz=(12345, 501, -23456),
    scale=None,
    exploration=0x35,
    alias=False,
):
    expected = owned(
        (),
        (
            (BASE - 8, 0x5000 + 16),
            (MARKERS - 8, 0x300),
            (MAP - 8, 28),
            (REVEALED - 8, 40),
            (CURRENT_OT - 8, 36),
            (WORK_BASE - 8, 20),
        ),
    )
    at = MARKERS - 8
    patch(expected, at, original[at - 0x80011800 : at - 0x80011800 + 0x300])
    half(expected, MAP, map_id)
    word(expected, PLAYER, PLAYER_ACTOR)
    word(expected, TICK, tick)
    word(expected, LAST, last)
    word(expected, PROGRESS, progress)
    word(expected, REVEALED, revealed)
    word(expected, CURRENT_OT, OT)
    word(expected, OT + 4, TAGS)
    word(expected, WORK_BASE, PACKET)
    word(expected, EXPLORED, PACKET + 16 if alias else EXPLORATION)
    patch(expected, EXPLORATION, bytes([exploration]) * 48)
    half(expected, ACTOR + 0xF0, buttons)
    half(expected, ACTOR + 0xF2, previous)
    word(expected, PLAYER_ACTOR + 0x2C, POINTS + 80)
    word(expected, PLAYER_ACTOR + 0x30, ROTATION)
    word(expected, OTHER_ACTOR + 0x2C, OTHER_POINT)
    word(expected, OTHER_ACTOR + 0x30, OTHER_ROTATION)
    half(expected, ROTATION + 2, yaw)
    half(expected, OTHER_ROTATION + 2, -1943)
    patch(expected, OTHER_POINT, struct.pack("<3i", -16000, -100, 23456))
    for i in range(6):
        point = (
            xyz
            if i == 5
            else (
                signed(xyz[0] + i * 10001),
                501 - i * 700,
                signed(xyz[2] - i * 7777),
            )
        )
        patch(expected, POINTS + i * 16, struct.pack("<3i", *point))
        word(expected, MARKERS + i * 4, POINTS + i * 16 if markers & (1 << i) else 0)
    if scale is not None:
        word(expected, LAYER_POINTERS + map_id * 4, LAYERS)
        half(expected, SCALES + map_id * 2, scale)
        for i, height in enumerate((32767, 0, -10, -32768)):
            patch(
                expected,
                LAYERS + i * 8,
                struct.pack(
                    "<3hH",
                    (i - 2) * 16000,
                    height,
                    (2 - i) * 15500,
                    (0, 0xFFFF, 0xFE01, 0x01FE)[i],
                ),
            )
    for machine in machines:
        for base, data in expected.items():
            put(machine, base, bytes(data))
    return expected


def coordinates(expected, position, boundary):
    map_id = value(expected, MAP, "<h")
    layers = value(expected, LAYER_POINTERS + map_id * 4)
    height = divide(value(expected, position + 4, "<i"), 10)
    while True:
        if layers + 2 == boundary:
            raise LayerBoundary(boundary)
        if height > value(expected, layers + 2, "<h"):
            break
        layers += 8
    origin = value(expected, layers + 6, "<H")
    scale = value(expected, SCALES + map_id * 2, "<h")
    dx = signed(
        divide(value(expected, position, "<i"), 10) - value(expected, layers, "<h")
    )
    dz = signed(
        divide(value(expected, position + 8, "<i"), 10)
        - value(expected, layers + 4, "<h")
    )
    return (
        (origin & 255) + (signed(dx * scale) >> 16) - 80,
        (origin >> 8) - ((signed(dz * scale) >> 16) + 60),
    )


def draw_expected(expected, oracle, changes, boundary=0):
    events, counts = [], {}

    def event(name, *args):
        events.append((name, *args))
        key = (name, counts.get(name, 0))
        counts[name] = key[1] + 1
        for at, data in changes.get(key, ()):
            patch(expected, at, data)

    def emit(packet, payload, depth):
        # Every low tag is replaced by addPrim; packet templates retain only length.
        patch(expected, packet, struct.pack("<I", len(payload) // 4 << 24) + payload)
        ot = value(expected, CURRENT_OT)
        slot = value(expected, ot + 4) + depth * 4
        word(
            expected,
            packet,
            (value(expected, packet) & 0xFF000000) | (value(expected, slot) & 0xFFFFFF),
        )
        slot = value(expected, ot + 4) + depth * 4
        word(expected, slot, (value(expected, slot) & 0xFF000000) | (packet & 0xFFFFFF))
        return packet + len(payload) + 4

    if value(expected, MAP, "<h") == 0:
        return events, 0
    tick, last = value(expected, TICK, "<i"), value(expected, LAST, "<i")
    word(expected, LAST, tick)
    progress = value(expected, PROGRESS, "<i")
    if signed(tick - last) < 4:
        pressed = ~value(expected, ACTOR + 0xF2, "<h") & value(
            expected, ACTOR + 0xF0, "<h"
        )
        if pressed & value(expected, COMMAND + progress * 2, "<h"):
            progress = signed(progress + 1)
        elif progress < 7 and (pressed & ~1):
            progress = 0
    else:
        progress = 0
    word(expected, PROGRESS, progress)
    event("mode", 0, 0, 15, 0, progress, tick)
    word(expected, MARKERS + 20, value(expected, value(expected, PLAYER) + 0x2C))
    event("get", value(expected, WORK_BASE), value(expected, MARKERS + 20))
    packet = value(expected, WORK_BASE)
    mode = struct.pack("<2I", 0xE100000F, 0)
    packet = emit(packet, mode, 4)
    for row in range(15):
        explored = value(expected, EXPLORED) + row * 3
        for column in range(20):
            visible = (
                value(expected, explored + column // 8, "<B") >> (column & 7) & 1
                or value(expected, REVEALED)
                or value(expected, PROGRESS, "<i") >= 7
            )
            tile = struct.pack(
                "<4B2h2BH",
                128,
                128,
                128,
                0x74,
                -80 + column * 8,
                -60 + row * 8,
                column * 8,
                row * 8 + (0 if visible else 120),
                0x3C3C,
            )
            packet = emit(packet, tile, 4)
    try:
        x, y = coordinates(expected, value(expected, MARKERS + 20), boundary)
        arrow = bytearray(peek(expected, COLORS + 20, 3) + b"\x20")
        for forward, side in ((4, 0), (-4, -2), (-4, 2)):
            yaw = value(
                expected, value(expected, value(expected, PLAYER) + 0x30) + 2, "<h"
            )
            event("move", forward, side, yaw)
            sine, cosine = short(-oracle.call(SIN, yaw)), short(-oracle.call(COS, yaw))
            dx = signed(sine * forward - cosine * side) >> 12
            dz = signed(cosine * forward + sine * side) >> 12
            arrow += struct.pack("<2h", short(x + short(dx)), short(y - short(dz)))
        packet = emit(packet, bytes(arrow), 3)
        if value(expected, TICK) & 8:
            for i in range(5):
                point = value(expected, MARKERS + i * 4)
                if point:
                    x, y = coordinates(expected, point, boundary)
                    rgb = peek(expected, COLORS + i * 4, 3) + b"\x40"
                    for left, right in ((-2, 2), (2, -2)):
                        line = rgb + struct.pack(
                            "<4h",
                            short(x + left),
                            short(y - 2),
                            short(x + right),
                            short(y + 2),
                        )
                        packet = emit(packet, line, 3)
    except LayerBoundary as failure:
        return events, failure.args[0]
    packet = emit(packet, mode, 4)
    event("set", packet)
    word(expected, WORK_BASE, packet)
    return events, 0


def check_case(machines, oracle, original, *, changes=None, boundary=0, **options):
    expected = setup(machines, original, **options)
    draw_and_check(
        machines,
        oracle,
        expected,
        changes or {},
        boundary,
        0 if options.get("map_id") == 0 else ACTOR,
    )


def draw_and_check(machines, oracle, expected, changes, boundary=0, actor=ACTOR):
    events, stopped = draw_expected(expected, oracle, changes, boundary)

    for machine in machines:
        machine.events, machine.counts, machine.changes = [], {}, changes
        machine.layer_boundary = boundary
        try:
            result = machine.checked_call(DRAW, actor)
            if stopped or result:
                raise ValueError("map overlay returned unexpectedly")
        except LayerBoundary as failure:
            if failure.args != (stopped,) or not stopped:
                raise ValueError(
                    "map layer search stopped at the wrong boundary"
                ) from failure
        finally:
            machine.layer_boundary = 0
        if machine.events != events:
            raise ValueError(
                f"map overlay call/state order differs: {machine.events} != {events}"
            )
    verify(machines, expected)


def check_lifecycle(machines, oracle, original):
    expected = setup(machines, original, tick=100, last=90)
    steps = [(100, 0, 0, 4)]
    tick = 101
    for button in (8192, 8192, 512, 512, 8192, 8192, 256):
        steps += [(tick, button, 0, 4), (tick + 1, 0, button, 4)]
        tick += 2
    steps += [
        (tick, 1, 0, 4),  # The sentinel at command[7] also accepts bit zero.
        (tick + 1, 0x8000, 0, 4),
        (tick + 2, 0, 0, 0),  # No-map return leaves the previous draw tick intact.
        (tick + 5, 8192, 0, 4),  # Four ticks since the last draw reset the command.
        (tick + 6, 8192, 0, 4),
        (tick + 7, 1, 0, 4),
        (tick + 8, 0x4000, 0, 4),
    ]
    wanted = [0]
    for stage in range(1, 8):
        wanted += [stage, stage]
    wanted += [8, 8, 8, 0, 1, 1, 0]
    for (tick, buttons, previous, map_id), progress in zip(steps, wanted, strict=True):
        word(expected, TICK, tick, machines)
        word(expected, WORK_BASE, PACKET, machines)
        half(expected, MAP, map_id, machines)
        half(expected, ACTOR + 0xF0, buttons, machines)
        half(expected, ACTOR + 0xF2, previous, machines)
        draw_and_check(machines, oracle, expected, {})
        if value(expected, PROGRESS) != progress:
            raise ValueError("carried reveal-command expectation is inconsistent")
    return len(steps)


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before mission-map checks")
    draft = compile_fixture(
        ROOT / "nonmatching/game.exe/mission_map.c", DRAFT, GP_NAMES
    )
    movement = compile_fixture(ROOT / "src/game.exe/move_speed.c", MOVE_C)
    machines = [
        MapMachine(original),
        MapMachine(rebuilt),
        MapMachine(rebuilt, draft, movement),
    ]
    oracle = Machine(original)
    count = 0
    for map_id, blink, markers in itertools.product(range(24), (0, 8), (0, 21, 31)):
        check_case(
            machines,
            oracle,
            original,
            map_id=map_id,
            markers=markers,
            tick=blink,
            last=blink - 1,
            exploration=0xA5 if markers else 0,
            revealed=-1 if markers == 21 else 0,
            yaw=map_id * 411 - 4096,
        )
        count += 1
    for map_id, heights in (
        (4, (500, -6000, -12000, -21000, -27000)),
        (22, (2500, -3000)),
    ):
        for height, adjustment in itertools.product(heights, (-1, 0, 1)):
            check_case(
                machines,
                oracle,
                original,
                map_id=map_id,
                xyz=(12345, height + adjustment, -23456),
            )
            count += 1
    print(
        f"Mission map: {count} original-table, layer-boundary and marker cases pass",
        flush=True,
    )

    arithmetic = 0
    for scale, height in itertools.product(
        (-32768, -1, 0, 1, 32767),
        (-327679, -101, -100, -99, -1, 0, 1, 327669, 327670, 327671),
    ):
        edge = (-2147483648, -32769, -11, -1, 0, 1, 9, 10, 32768, 2147483647)[
            arithmetic % 10
        ]
        check_case(
            machines,
            oracle,
            original,
            scale=scale,
            xyz=(edge, height, signed(~edge)),
            yaw=short(arithmetic * 6553),
            exploration=255 if arithmetic & 1 else 0,
        )
        arithmetic += 1
    for offset in (-9, -1, 0, 1, 9):
        check_case(machines, oracle, original, xyz=(offset, 1, -offset), alias=True)
        arithmetic += 1
    print(
        f"Mission map: {arithmetic} signed coordinate, truncation and output-alias cases pass",
        flush=True,
    )

    command = 0
    for progress, delta, kind in itertools.product(
        range(9), (-1, 0, 1, 3, 4), range(6)
    ):
        required = struct.unpack_from(
            "<h", original, COMMAND - 0x80011800 + progress * 2
        )[0]
        buttons = (0, 1, 0x4000, required, required | 0x4000, required)[kind]
        check_case(
            machines,
            oracle,
            original,
            progress=progress,
            tick=100 + delta,
            last=100,
            buttons=buttons,
            previous=buttons if kind == 5 else 0,
            markers=0,
        )
        command += 1
    for tick, last in (
        (-2147483648, 2147483647),
        (2147483647, -2147483648),
        (-2147483648, 0),
        (0, -2147483648),
    ):
        check_case(
            machines, oracle, original, tick=tick, last=last, progress=1, buttons=8192
        )
        command += 1
    print(
        f"Mission map: {command} reveal-command, held-input and tick-wrap cases pass",
        flush=True,
    )

    changes = [
        {("mode", 0): ((MAP, struct.pack("<h", 0)), (REVEALED, struct.pack("<i", -1)))},
        {("get", 0): ((PLAYER, struct.pack("<I", OTHER_ACTOR)),)},
        {("get", 0): ((TICK, struct.pack("<i", 0)),)},
        {
            ("move", 0): (
                (PLAYER, struct.pack("<I", OTHER_ACTOR)),
                (COLORS + 20, b"\x12\x34\x56"),
                (MAP, struct.pack("<h", 22)),
            )
        },
        {
            ("move", 1): (
                (TICK, struct.pack("<i", 8)),
                (MARKERS, struct.pack("<I", OTHER_POINT)),
                (COLORS, b"\x12\x34\x56"),
            )
        },
        {("move", 2): ((MARKERS + 20, struct.pack("<I", OTHER_POINT)),)},
    ]
    for i, mutation in enumerate(changes):
        check_case(
            machines,
            oracle,
            original,
            changes=mutation,
            tick=0 if i == 4 else 8,
            last=-1 if i == 4 else 7,
        )
    print(f"Mission map: {len(changes)} SDK-boundary state mutations pass", flush=True)

    boundary = LAYERS + 4 * 8 + 2
    for height in (-327680, -2147483648):
        check_case(
            machines,
            oracle,
            original,
            scale=32767,
            xyz=(123, height, -456),
            boundary=boundary,
        )
    check_case(
        machines,
        oracle,
        original,
        scale=1,
        boundary=boundary,
        changes={("get", 0): ((POINTS + 3 * 16 + 4, struct.pack("<i", -327680)),)},
    )
    print(
        "Mission map: 3 unterminated layer searches preserve partial packets/state at the next record read",
        flush=True,
    )
    print(
        f"Mission map: {check_lifecycle(machines, oracle, original)} carried reveal-command steps pass retail/rebuilt/independent draft",
        flush=True,
    )


if __name__ == "__main__":
    main()
