#!/usr/bin/env python3
"""Check game data-module entry points with owned state and the existing CPU fixture.

RNG and SDK trigonometry execute. File acquisition, training, arrow construction
and polygon submission are explicit boundaries. These cases do not establish
full training/equipment flow, GPU rendering or ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_idle import next_random
from check_actor_thinking import DIFFICULTY, MAP, RANDOM, SEED, ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import COS, ROOT, SIN, Machine, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half
from check_story_faces import number
from check_water_effects import peek

LOAD, INIT, DRAW, UPDATE, TRAINING, ARROW = (
    0x800D0610,
    0x800D0C60,
    0x800D1F20,
    0x800D1FA8,
    0x800D202C,
    0x800D2D34,
)
FILE, POLY, SPAWN = 0x80014F24, 0x80071BC0, 0x8005C304
ATTACKS, QUAD, PLAYER, TICK, OT = (
    0x800D74E0,
    0x800D8F84,
    0x8008E9C4,
    0x8008EAA4,
    0x8008EA9C,
)
ACTOR, ACTOR_B, POSITION, POSITION_B, CODE = (
    0x80110000,
    0x80110200,
    0x80110400,
    0x80110420,
    0x800F0000,
)
SOURCES = (
    (INIT, "equipment_init.c"),
    (DRAW, "equipment_description_draw.c"),
    (UPDATE, "mission_scenario.c"),
    (ARROW, "mission_arrow.c"),
)


class DifficultyTrap(Exception):
    pass


class ScenarioMachine(ThinkingMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image)
        put(self, LOAD, module)
        self.routes = {}
        for entry, at, code in replacements:
            put(self, at, code)
            self.routes[entry] = at
        for entry in (FILE, POLY, SPAWN, TRAINING):
            put(self, entry, bytes.fromhex("0800e00300000000"))
        for entry in (*dict(SOURCES), FILE, POLY, SPAWN, TRAINING, RANDOM, SIN, COS):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        for entry in {ARROW, self.routes.get(ARROW, ARROW)}:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE,
                self.trap,
                begin=entry + 0x78,
                end=entry + 0x78,
            )
        self.reset()

    def reset(self, changes=None, file_result=0x80118000):
        self.changes, self.file_result = changes or {}, file_result
        self.events, self.counts = [], Counter()

    def trap(self, cpu, address, size, data):
        if get(self, address, 4) != bytes.fromhex("0d000700"):
            raise ValueError("mission arrow division trap no longer matches break 7")
        raise DifficultyTrap()

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        event = None
        if address == FILE:
            event = ("file", get(self, args[0], 64).split(b"\0", 1)[0])
        elif address == POLY:
            event = ("poly", args[0], args[1], args[2], get(self, args[0], 40))
        elif address == SPAWN:
            event = ("spawn", get(self, args[0], 16), get(self, args[1], 16))
        elif address in (TRAINING, ARROW):
            event = ("training" if address == TRAINING else "arrow", short(args[0]))
        elif address == RANDOM:
            event = ("random", struct.unpack("<I", get(self, SEED, 4))[0])
        elif address in (SIN, COS):
            event = ("sin" if address == SIN else "cos", signed(args[0]))
        if event is not None:
            self.events.append(event)
            index = self.counts[event[0]]
            self.counts[event[0]] += 1
            for at, changed in self.changes.get((event[0], index), ()):
                put(self, at, changed)
        if address in (FILE, POLY, SPAWN, TRAINING):
            for register in (
                *range(mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_T7 + 1),
                mips.UC_MIPS_REG_T8,
                mips.UC_MIPS_REG_T9,
                mips.UC_MIPS_REG_V1,
            ):
                cpu.reg_write(register, 0xBADC0000 + register)
            cpu.reg_write(
                mips.UC_MIPS_REG_V0, self.file_result if address == FILE else 0
            )
        elif address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])


def initial(*, tick=300, difficulty=0, seed=0, actor_state=0):
    state = owned(
        (),
        (
            (SEED - 8, 24),
            (MAP - 10, 32),
            (DIFFICULTY - 8, 24),
            (OT - 8, 32),
            (ATTACKS - 8, 20),
            (QUAD - 8, 56),
            (ACTOR - 8, 376),
            (ACTOR_B - 8, 376),
            (POSITION - 8, 64),
        ),
    )
    word(state, SEED, seed)
    half(state, MAP, 6)
    half(state, DIFFICULTY, difficulty)
    word(state, TICK, tick)
    word(state, OT, 0x80123000)
    word(state, PLAYER, ACTOR)
    for actor, position, xyz in (
        (ACTOR, POSITION, (2147483647, -2147483648, -1234567, 9876)),
        (ACTOR_B, POSITION_B, (-2147483648, 2147483647, 1234567, -9876)),
    ):
        word(state, actor + 44, position)
        patch(state, actor + 5, bytes((actor_state,)))
        patch(state, position, struct.pack("<4i", *xyz))
    return state


class Reference:
    def __init__(self, state, math, changes=None):
        self.state, self.math, self.changes = state, math, changes or {}
        self.events, self.counts = [], Counter()

    def emit(self, *event):
        self.events.append(event)
        index = self.counts[event[0]]
        self.counts[event[0]] += 1
        for at, changed in self.changes.get((event[0], index), ()):
            patch(self.state, at, changed)

    def random(self):
        self.emit("random", number(self.state, SEED))
        seed, result = next_random(number(self.state, SEED))
        word(self.state, SEED, seed)
        return result

    def arrow(self, updating):
        state = self.state
        self.emit("arrow", short(updating))
        if not short(updating) or number(state, TICK, "<i") % 300:
            return
        random = self.random()
        difficulty = number(state, DIFFICULTY, "<h") + 1
        if not difficulty:
            raise DifficultyTrap()
        if random % difficulty:
            return
        at = number(state, number(state, PLAYER) + 44)
        position = list(struct.unpack("<4i", peek(state, at, 16)))
        angle = self.random() & 4095
        self.emit("sin", angle)
        x = self.math.call(SIN, angle) * 4
        position[0] = signed(position[0] - x)
        self.emit("cos", angle)
        z = self.math.call(COS, angle) * 4
        position[2] = signed(position[2] - z)
        player = number(state, PLAYER)
        position[1] = (
            0
            if number(state, player + 5, "<B") == 5
            else number(state, number(state, player + 44) + 4, "<i")
        )
        position[1] = signed(position[1] - (self.random() % 3 + 2) * 1000)
        position[3] = self.random() % 2000 + 6000
        player_y = number(state, number(state, number(state, PLAYER) + 44) + 4, "<i")
        direction = (
            signed(x * position[3]) >> 14,
            signed(player_y - position[1]),
            signed(z * position[3]) >> 14,
            -1,
        )
        self.emit(
            "spawn", struct.pack("<4i", *position), struct.pack("<4i", *direction)
        )

    def run(self, entry, args, file_result):
        state = self.state
        if entry == INIT:
            self.emit("file", b"o:\\cdimage\\game\\weapon\\atktbl.dat")
            word(state, ATTACKS, file_result)
        elif entry == DRAW:
            left, right = number(state, QUAD + 12, "<B"), number(state, QUAD + 20, "<B")
            if left or right:
                x, y = args
                for offset, value in (
                    (24, x),
                    (8, x),
                    (18, y),
                    (10, y),
                    (34, y + 15),
                    (26, y + 15),
                    (32, x + right - left),
                    (16, x + right - left),
                ):
                    half(state, QUAD + offset, value)
                self.emit("poly", QUAD, number(state, OT), 1, peek(state, QUAD, 40))
        elif entry == ARROW:
            self.arrow(args[0])
        else:
            map_id = number(state, MAP, "<h")
            if map_id == 0:
                self.emit("training", short(args[0]))
            elif map_id in (6, 21, 23):
                self.arrow(args[0])


def case(machines, math, state, entry, args, changes=None, file_result=0x80118000):
    for machine in machines:
        machine.reset(changes, file_result)
        for at, data in state.items():
            put(machine, at, bytes(data))
    reference = Reference(state, math, changes)
    trapped = False
    try:
        reference.run(entry, args, file_result)
    except DifficultyTrap:
        trapped = True
    for machine in machines:
        actual_trap = False
        try:
            machine.checked_call(entry, *args)
        except DifficultyTrap:
            actual_trap = True
        if trapped != actual_trap:
            raise ValueError(f"mission scenario trap differs: {entry:#x}, {args}")
        if machine.events != reference.events:
            raise ValueError(
                f"mission scenario calls differ: {entry:#x}, {args}: {machine.events} != {reference.events}"
            )
    verify(machines, state)
    return reference.events


def check():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("game.exe", "game/datamng.bin"):
        spec = specs[target]
        source = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(source).hexdigest() != spec["sha256"] or result != source:
            raise ValueError(f"run exact {target} build before mission scenario checks")
        original.append(source)
        rebuilt.append(result)
    replacements = [
        (
            entry,
            CODE + i * 0x1000,
            compile_fixture(
                ROOT / "src/game/datamng.bin" / source,
                CODE + i * 0x1000,
                target="game/datamng.bin",
            ),
        )
        for i, (entry, source) in enumerate(SOURCES)
    ]
    machines = [
        ScenarioMachine(*original),
        ScenarioMachine(*rebuilt),
        ScenarioMachine(*original, replacements),
    ]
    math = Machine(original[0])
    for result in (0, 1, 0x80118000, 0x801FFFFC):
        case(
            machines,
            math,
            initial(),
            INIT,
            (),
            {("file", 0): [(ATTACKS, struct.pack("<I", 0x12345678))]},
            result,
        )
    count = 0
    for map_id, updating in itertools.product(
        (-32768, -1, 0, 1, 5, 6, 7, 20, 21, 22, 23, 24, 32767),
        (-32768, 0, 1, 32767, 65536, 65537),
    ):
        state = initial()
        half(state, MAP, map_id)
        case(machines, math, state, UPDATE, (updating,))
        count += 1
    print(
        f"Mission init/dispatch: 4 file and {count} signed map/update cases pass",
        flush=True,
    )
    count = 0
    for uv, x, y in itertools.product(
        ((0, 0), (0, 1), (0, 255), (255, 0), (1, 1), (255, 255), (117, 213)),
        (-2147483648, -32768, -1, 0, 32767, 65535),
        (-32768, -16, 0, 32767),
    ):
        state = initial()
        patch(state, QUAD + 12, bytes((uv[0],)))
        patch(state, QUAD + 20, bytes((uv[1],)))
        case(machines, math, state, DRAW, (x, y))
        count += 1
    print(
        f"Equipment description drawing: {count} UV, coordinate and whole-primitive cases pass",
        flush=True,
    )
    count = 0
    for updating, tick, difficulty, seed in itertools.product(
        (-32768, 0, 1, 65536, 65537),
        (
            -2147483648,
            -900,
            -301,
            -300,
            -1,
            0,
            1,
            299,
            300,
            600,
            2147483400,
            2147483647,
        ),
        (-32768, -2, 0, 1, 2, 3, 32767),
        (0, 42, 0xFFFFFFFF),
    ):
        case(
            machines,
            math,
            initial(
                tick=tick,
                difficulty=difficulty,
                seed=seed,
                actor_state=5 if seed == 42 else 0,
            ),
            ARROW,
            (updating,),
        )
        count += 1
    for seed in (0, 42, 0xFFFFFFFF):
        case(machines, math, initial(difficulty=-1, seed=seed), ARROW, (1,))
    print(
        f"Mission arrows: {count} tick/RNG/difficulty/position cases and 3 division traps pass",
        flush=True,
    )
    changes = (
        {("random", 0): [(DIFFICULTY, struct.pack("<h", -1))]},
        {("random", 0): [(DIFFICULTY, struct.pack("<h", 1))]},
        {("random", 1): [(PLAYER, struct.pack("<I", ACTOR_B))]},
        {("sin", 0): [(ACTOR + 5, b"\x05")]},
        {("cos", 0): [(POSITION + 4, struct.pack("<i", 1234567))]},
        {("random", 2): [(POSITION + 4, struct.pack("<i", 1234567))]},
        {("random", 3): [(PLAYER, struct.pack("<I", ACTOR_B))]},
        {("random", 1): [(SEED, struct.pack("<I", 0xFFFFFFFF))]},
    )
    for mutation in changes:
        case(machines, math, initial(), ARROW, (1,), mutation)
    print(
        f"Mission arrow live reads: {len(changes)} callback mutation cases pass",
        flush=True,
    )
    state = initial(difficulty=2)
    spawned = 0
    for tick in range(1199, 3602):
        word(state, TICK, tick)
        events = case(machines, math, state, UPDATE, (1,))
        spawned += sum(event[0] == "spawn" for event in events)
    print(
        f"Carried mission scenario: 2403 ticks pass with {spawned} arrow submissions and retained RNG",
        flush=True,
    )


if __name__ == "__main__":
    check()
