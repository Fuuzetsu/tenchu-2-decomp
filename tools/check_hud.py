#!/usr/bin/env python3
"""Check JP HUD ownership/arithmetic and replay the existing HUD recorder.

Sprite/quad submission retains the recorder's boundaries. Full packet state,
call order and ABI are checked; this does not establish pixels or ordinary play.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read, write
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_map_objects import number
from check_sprite_effects import divide
from check_sprite_spawns import half
from check_water_effects import peek

INIT, DRAW, NUMBER, SHOW = 0x80061AD0, 0x80061BD8, 0x800620DC, 0x80062264
SPRITE, QUAD, ITEMS = 0x80017944, 0x80043C7C, 0x800515B0
SELECT, PICKUP = 0x800518CC, 0x80051BB0
CODE, ACTORS, RETICLE_STATE = 0x801A0000, 0x801C0000, 0x801D0000
ICONS, SELECTION, NOTICES = 0x800C6450, 0x800C6744, 0x800C6A20
AIM, KI, DIGIT, TRACKED = 0x800C53E8, 0x800C6A80, 0x800C6B10, 0x800C6B38
PLAYER_FILL, ENEMY_FILL, BREATH = 0x800C6B68, 0x800C6B90, 0x800C6BB8
PLAYER_FRAME, ENEMY_FRAME, TIMERS = 0x800C6BD0, 0x800C6BF8, 0x800C6C20
PULSE, PLAYER, ROW, RADAR = 0x8008E9B8, 0x8008E9C4, 0x8008E98C, 0x8008E824
ENTRIES = (INIT, DRAW, NUMBER, SHOW)
TRAPS = {
    0x80061C54: ("player", 7),
    0x80061C6C: ("player", 6),
    0x80061FB0: ("enemy", 7),
    0x80061FC8: ("enemy", 6),
}
IMAGES = {ICONS + i * 36: {"Item": i} for i in range(21)}
IMAGES.update({KI + i * 36: {"Ki": i} for i in range(4)})
IMAGES.update(
    {
        SELECTION: "Selection",
        PLAYER_FRAME: "PlayerFrame",
        PLAYER_FILL: "PlayerFill",
        ENEMY_FRAME: "EnemyFrame",
        ENEMY_FILL: "EnemyFill",
        DIGIT: {"Digit": 0},
        AIM: "Aim",
    }
)


class HudTrap(Exception):
    pass


class HudMachine(ThinkingMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.events, self.mutations = [], {}
        self.entries, self.indices = Counter(), Counter()
        self.bounded_items = True
        self.routes = {at: CODE + at - INIT for at in ENTRIES} if code else {}
        self.canonical = {target: entry for entry, target in self.routes.items()}
        if code:
            put(self, CODE, code)
            self.canonical.update({CODE + at - INIT: at for at in TRAPS})
        entries = {*ENTRIES, *TRAPS, SPRITE, QUAD, ITEMS}
        if code:
            entries.update(CODE + at - INIT for at in (*ENTRIES, *TRAPS))
        for at in entries:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def emit(self, event):
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        self.events.append(event)
        for at, data in self.mutations.get((event[0], index), ()):
            put(self, at, data)

    def observe(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        address = self.canonical.get(address, address)
        if address in ENTRIES:
            self.entries[address] += 1
            return
        if address in TRAPS:
            self.emit(("trap", *TRAPS[address]))
            raise HudTrap(*TRAPS[address])
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if address == SPRITE:
            self.emit(("sprite", args[0], short(args[1]), get(self, args[0], 36)))
        elif address == QUAD:
            self.emit(
                (
                    "quad",
                    args[0],
                    signed(args[1]),
                    short(args[2]),
                    get(self, args[0], 24),
                )
            )
        else:
            self.entries[ITEMS] += 1
            self.emit(("items",))
            if not self.bounded_items:
                return
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def seed(machines, state, mutations=None, bounded_items=True):
    for machine in machines:
        machine.events.clear()
        machine.entries.clear()
        machine.indices.clear()
        machine.mutations = mutations or {}
        machine.bounded_items = bounded_items
        for at, contents in state.items():
            put(machine, at, bytes(contents))


def setup():
    state = owned(
        (),
        (
            (0x800C63F8, 0x910),
            (AIM - 8, 52),
            (ROW - 8, 76),
            (RADAR - 8, 20),
            (ACTORS - 8, 0x2010),
            (RETICLE_STATE - 8, 40),
        ),
    )
    word(state, PLAYER, ACTORS)
    word(state, PULSE, 0)
    word(state, RADAR, -32768)
    for i in range(8):
        at = ACTORS + i * 0x200
        word(state, at, 0)
        patch(state, at + 4, bytes((i * 32, 0, 0, 100)))
        patch(state, at + 8, struct.pack("<2h", 100, 100))
    for i in range(5):
        word(state, TRACKED + 4 * i, 0)
        word(state, TIMERS + 4 * i, -1 if i == 0 else i)
    return state


def initialize(state):
    for at, x, y in (
        (PLAYER_FRAME, -100, 82),
        (PLAYER_FILL, -87, 88),
        (ENEMY_FRAME, -120, -92),
        (ENEMY_FILL, -120, -92),
        *((KI + i * 36, -130, 85) for i in range(4)),
    ):
        patch(state, at + 4, struct.pack("<2h", x, y))
    patch(state, TRACKED, bytes(20))
    patch(state, TIMERS, bytes(20))
    for at, color in ((0x800C6B50, (0, 0, 1)), (BREATH, (32, 64, 128))):
        patch(state, at + 3, bytes((5, *color, 0x28)))


def init_check(machines):
    state = setup()
    word(state, PULSE, -2147483648)
    seed(machines, state)
    initialize(state)
    run(machines, state, INIT)


def number_check(
    machines,
    value,
    x,
    y,
    base,
    priority,
    mutations=None,
    *,
    state=None,
    digit=DIGIT,
    entry=NUMBER,
):
    mutations = mutations or {}
    arguments = (value, x, y, priority)
    state = setup() if state is None else state
    patch(state, digit + 14, bytes((base,)))
    seed(machines, state, mutations)
    events = []

    def draw():
        index = len(events)
        events.append(("sprite", digit, short(priority), bytes(peek(state, digit, 36))))
        for at, data in mutations.get(("sprite", index), ()):
            patch(state, at, data)

    def shadow():
        word(state, digit + 20, 0)
        for offset in (4, 6):
            half(state, digit + offset, number(state, digit + offset, "<h") + 1)
        draw()

    half(state, digit + 4, x)
    half(state, digit + 6, y)
    value = signed(value)
    count = 0
    if value == 0:
        word(state, digit + 20, 0x80808080)
        draw()
        shadow()
        count = 1
    else:
        value = signed(-value) if value < 0 else value
        while value:
            quotient = divide(value, 10)
            glyph = value - quotient * 10
            patch(state, digit + 14, bytes(((base + glyph * 4) & 255,)))
            word(state, digit + 20, 0x80808080)
            draw()
            shadow()
            half(state, digit + 4, number(state, digit + 4, "<h") - 6)
            half(state, digit + 6, number(state, digit + 6, "<h") - 1)
            value = quotient
            count += 1
    patch(state, digit + 14, bytes((base,)))
    run(machines, state, entry, arguments, result=count, events=events)


def number_checks(machines):
    count = 0
    for value, position, base, priority in itertools.product(
        (
            -2147483648,
            -2147483647,
            -1001,
            -10,
            -1,
            0,
            1,
            9,
            10,
            99,
            100,
            1001,
            2147483647,
        ),
        ((-32768, 32767), (0, 0), (32767, -32768), (65539, -65537)),
        (0, 3, 252),
        (-32768, 1, 65537),
    ):
        number_check(machines, value, *position, base, priority)
        count += 1
    for value in (0, 10, -2147483648):
        for index in (0, 1, 2, 3):
            number_check(
                machines,
                value,
                32767,
                -32768,
                249,
                -65535,
                {
                    ("sprite", index): [
                        (DIGIT + 4, struct.pack("<2h", -2345, 32767)),
                        (DIGIT + 14, b"\x59"),
                        (DIGIT + 20, b"\x12\x34\x56\x78"),
                    ]
                },
            )
            count += 1
    return count


def show_check(machines, mask, actor, kind):
    state = setup()
    for i in range(5):
        word(state, TRACKED + 4 * i, ACTORS + (i + 1) * 0x200 if mask & (1 << i) else 0)
    if actor:
        patch(state, actor + 4, bytes((kind,)))
    seed(machines, state)
    slots = [number(state, TRACKED + 4 * i, "<I") for i in range(5)]
    if actor not in slots and 0 in slots:
        i = slots.index(0)
        word(state, TRACKED + 4 * i, actor)
        word(state, TIMERS + 4 * i, -1 if kind & 0xE0 == 0xE0 else 300)
    run(machines, state, SHOW, (actor,))


def show_checks(machines):
    count = 0
    for kind in range(256):
        show_check(machines, 0b10111, ACTORS, kind)
        count += 1
    for mask, actor in itertools.product(range(32), (0, ACTORS, ACTORS + 0x600)):
        show_check(machines, mask, actor, 0xE1)
        count += 1
    return count


def snapshot(machine, state):
    return (
        {at: get(machine, at, len(contents)) for at, contents in state.items()},
        machine.events[:],
        dict(machine.entries),
    )


def draw_check(machines, health, maximum, pulse, breath, radar, timer, mutations=None):
    state = setup()
    initialize(state)
    patch(state, ACTORS + 7, bytes((breath,)))
    for i in (0, 1):
        word(state, ACTORS + i * 0x200, 256 if pulse & 1 else 0)
        patch(state, ACTORS + i * 0x200 + 8, struct.pack("<2h", health, maximum))
    word(state, PULSE, pulse)
    word(state, RADAR, radar)
    word(state, TRACKED, ACTORS + 0x200)
    word(state, TIMERS, timer)
    seed(machines, state, mutations)
    snapshots = []
    for machine in machines:
        machine.checked_call(DRAW)
        snapshots.append(snapshot(machine, state))
        if mutations:
            continue
        width = divide(health * 57, maximum) & 65535
        enemy_width = (divide(health * 50, maximum) + 3) & 65535
        if (
            read(machine, PLAYER_FILL + 8, "<H")[0] != width
            or read(machine, ENEMY_FILL + 8, "<H")[0] != enemy_width
        ):
            raise ValueError("HUD lost signed health division/width truncation")
        if read(machine, TRACKED, "<I")[0] != (0 if timer == 1 else ACTORS + 0x200):
            raise ValueError("HUD enemy expiry differs")
        if read(machine, TIMERS, "<i")[0] != (timer - 1 if timer > 0 else timer):
            raise ValueError("HUD changed a nonpositive lifetime")
    if any(value != snapshots[0] for value in snapshots[1:]):
        raise ValueError("HUD draw guarded state/call order differs")


def draw_checks(machines):
    health = (-32768, -100, -1, 0, 1, 23, 24, 25, 99, 100, 32767)
    maximum = (-32768, -100, -1, 1, 100, 32767)
    pulse = (-2147483648, -1, 0, 15, 16, 29, 30, 31, 2147483647)
    breath = (0, 1, 99, 100, 101, 255)
    radar = (-2147483648, -32768, -3, -2, -1, 0, 1, 100, 2147483647)
    timers = (-2147483648, -1, 0, 1, 2, 300, 2147483647)
    cases = list(itertools.product(health, maximum))
    for i, (hp, mx) in enumerate(cases):
        draw_check(
            machines,
            hp,
            mx,
            pulse[i % len(pulse)],
            breath[i % len(breath)],
            radar[i % len(radar)],
            timers[i % len(timers)],
        )
    mutations = {
        ("items", 0): [
            (PLAYER, struct.pack("<I", ACTORS + 0x400)),
            (ACTORS + 0x407, bytes((50,))),
        ],
        ("sprite", 0): [(ACTORS + 0x408, struct.pack("<2h", -23, 99))],
        ("sprite", 1): [(RADAR, struct.pack("<i", -3)), (PULSE, struct.pack("<i", 15))],
        ("quad", 0): [(TRACKED, struct.pack("<I", ACTORS + 0x600))],
    }
    draw_check(machines, 99, 100, 1, 50, 7, 1, mutations)
    traps = 0
    for actor, side in ((ACTORS, "player"), (ACTORS + 0x200, "enemy")):
        state = setup()
        initialize(state)
        half(state, actor + 10, 0)
        word(state, TRACKED, ACTORS + 0x200)
        seed(machines, state)
        snapshots = []
        for machine in machines:
            try:
                machine.checked_call(DRAW)
            except HudTrap as trap:
                if trap.args != (side, 7):
                    raise
            else:
                raise ValueError("HUD omitted its zero-maximum-health trap")
            snapshots.append(snapshot(machine, state))
        if any(value != snapshots[0] for value in snapshots[1:]):
            raise ValueError("HUD arithmetic trap changed partial state/calls")
        traps += 1
    return len(cases) + 1, traps


def recorded_state(machine):
    frame = []
    for event in machine.events:
        if event[0] == "sprite":
            _, at, _, data = event
            image = IMAGES[at]
            if at == DIGIT:
                image = {"Digit": data[14] // 4}
            frame.append(
                {
                    "Sprite": {
                        "image": image,
                        "position": list(struct.unpack_from("<2h", data, 4)),
                        "width": struct.unpack_from("<H", data, 8)[0]
                        if at in (PLAYER_FILL, ENEMY_FILL)
                        else None,
                        "scale": struct.unpack_from("<h", data, 28)[0],
                        "rotation": struct.unpack_from("<i", data, 32)[0],
                        "color": list(data[20:23]),
                    }
                }
            )
        elif event[0] == "quad":
            xy = struct.unpack_from("<4h", event[-1], 8)
            frame.append({"Breath": xy[2] - xy[0]})
    enemies, pickups = [], []
    for i in range(5):
        actor = read(machine, TRACKED + i * 4, "<I")[0]
        timer = read(machine, TIMERS + i * 4, "<i")[0]
        enemies.append(
            None
            if not actor
            else {
                "actor": (actor - ACTORS) // 0x200,
                "remaining": None if timer < 0 else timer,
            }
        )
    for i in range(4):
        item, remaining = read(machine, NOTICES + i * 4, "<2h")
        pickups.append(None if item < 0 else {"item": item, "remaining": remaining})
    return {
        "frame": frame,
        "pulse": read(machine, PULSE, "<I")[0],
        "enemies": enemies,
        "pickups": pickups,
        "offset": read(machine, ROW, "<h")[0],
        "rotation": read(machine, SELECTION + 32, "<i")[0],
        "item_colors": [read(machine, ICONS + i * 36 + 20, "<B")[0] for i in range(21)],
        "reticle_rotation": read(machine, AIM + 32, "<i")[0],
    }


def replay(machines, directory):
    total, entries = 0, Counter()
    for case, line in enumerate(
        (directory / "jp-hud-oracle.jsonl").read_text().splitlines()
    ):
        row = json.loads(line)
        state = setup()
        patch(state, 0x800C6400, bytes(0x900))
        patch(state, ACTORS, bytes(0x2000))
        for at in IMAGES:
            patch(state, at, bytes(36))
            patch(state, at + 8, struct.pack("<2H", 24, 24))
            patch(state, at + 20, bytes((128, 128, 128)))
            patch(state, at + 24, struct.pack("<4H", 12, 12, 4096, 4096))
        for i in range(4):
            half(state, NOTICES + i * 4, -1)
        half(state, ROW, 0)
        seed(machines, state, bounded_items=False)
        for machine in machines:
            machine.checked_call(INIT)
            put(machine, ACTORS + 0x150, bytes(row["counts"]))
            for i, kind in enumerate(row["kinds"]):
                write(machine, ACTORS + i * 0x200 + 4, "<B", kind)
        for tick, record in enumerate(row["states"]):
            snapshots = []
            for machine in machines:
                machine.events.clear()
                machine.indices.clear()
                machine.entries.clear()
                for command in record["commands"]:
                    if "health" in command:
                        machine.checked_call(SHOW, ACTORS + command["health"] * 0x200)
                    if "pickup" in command:
                        machine.checked_call(PICKUP, command["pickup"])
                    if "select" in command:
                        machine.checked_call(SELECT, ACTORS, int(command["select"]))
                    if "selected" in command:
                        value = command["selected"]
                        write(
                            machine, ACTORS + 26, "<B", 255 if value is None else value
                        )
                    if "count" in command:
                        item, amount = command["count"]
                        write(machine, ACTORS + 0x150 + item, "<B", amount)
                for i, (hp, mx, poison) in enumerate(record["health"]):
                    at = ACTORS + i * 0x200
                    write(machine, at, "<I", 256 if poison else 0)
                    write(machine, at + 8, "<2h", hp, mx)
                write(machine, ACTORS + 7, "<B", record["breath"])
                write(machine, RADAR, "<i", record["ki"])
                if record["reticle"] is not None:
                    scale, ready = record["reticle"]
                    machine.cpu.reg_write(mips.UC_MIPS_REG_GP, 0x8008E464)
                    machine.cpu.reg_write(mips.UC_MIPS_REG_SP, 0x801AF000)
                    machine.cpu.reg_write(mips.UC_MIPS_REG_S1, RETICLE_STATE)
                    machine.cpu.reg_write(mips.UC_MIPS_REG_S4, scale)
                    machine.cpu.emu_start(
                        0x80052F68 if ready else 0x80052F8C, 0x80053008, count=1000
                    )
                    if machine.cpu.reg_read(mips.UC_MIPS_REG_PC) != 0x80053008:
                        raise ValueError("HUD recorder reticle slice did not finish")
                machine.checked_call(DRAW)
                actual = recorded_state(machine)
                if actual != record["state"]:
                    fields = [
                        key
                        for key, value in record["state"].items()
                        if actual[key] != value
                    ]
                    raise ValueError(
                        f"HUD case {case}, tick {tick} differs in {fields}"
                    )
                if read(machine, ACTORS + 26, "<B")[0] != record["selected"]:
                    raise ValueError("HUD replay item selection differs")
                snapshots.append(snapshot(machine, state))
            if any(value != snapshots[0] for value in snapshots[1:]):
                raise ValueError(f"HUD guarded state/calls differ at {case}/{tick}")
            entries.update(machines[0].entries)
            total += 1
    if total != 4260 or not all(entries[at] for at in (DRAW, NUMBER, SHOW, ITEMS)):
        raise ValueError("HUD replay omitted records or recovered callees")
    return total, entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before HUD checks")
    code = compile_fixture(ROOT / "src/game.exe/hud.c", CODE, ("HudPulse",))
    machines = [HudMachine(original), HudMachine(rebuilt), HudMachine(rebuilt, code)]
    init_check(machines)
    numbers, slots = number_checks(machines), show_checks(machines)
    draws, traps = draw_checks(machines)
    print(
        f"HUD: initialization, {numbers} numbers, {slots} ownership cases, {draws} drawing edges and {traps} division traps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        count, entries = replay(machines, args.private)
        print(
            f"HUD: all {count} saved JP updates pass full guarded state, submissions and ABI; "
            f"{entries[NUMBER]} number draws and {entries[SHOW]} health requests"
        )


if __name__ == "__main__":
    main()
