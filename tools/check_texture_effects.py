#!/usr/bin/env python3
"""Check animated VRAM copies and scrolling against retail instructions.

Executes the actual SDK move-packet/work helpers and reuses existing guarded
packet and effect-pool fixtures. Optional saved JP water-scroll records retain
state across ticks. These are CPU state/submission checks, not GPU or play tests.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_blood_spawns import remainder
from check_effect_pool import patch, reset, verify, word
from check_geometry import ROOT, short, signed
from check_gpu_packets import (
    MAIN_SYMBOLS as PACKET_SYMBOLS,
    PACKET,
    SOURCE,
    WORK_BASE,
    PacketMachine,
    integer,
    link,
    sample,
    setup,
)
from check_map_effects import INIT as MAP_INIT, POOL, STRIDE, construct

ANIMATE, INITIALIZE, SCROLL, MOVE = 0x8003C1E8, 0x8003C320, 0x8003C418, 0x8006F400
TRAPS = (0x8003C2E4, 0x8003C78C, 0x8003C7E4)

MAIN_SYMBOLS = {
    **PACKET_SYMBOLS,
    "DrawTextureAnimationEffect": ANIMATE,
    "InitTextureScrollEffect": INITIALIZE,
    "DrawTextureScrollEffect": SCROLL,
    "SetDrawMove": MOVE,
}


def traps(symbols):
    return (
        symbols["DrawTextureAnimationEffect"] + 0xFC,
        symbols["DrawTextureScrollEffect"] + 0x374,
        symbols["DrawTextureScrollEffect"] + 0x3CC,
    )


class TextureTrap(Exception):
    pass


class TextureMachine(PacketMachine):
    def __init__(self, image, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.texture_symbols = symbols
        scroll, animate = (
            symbols["DrawTextureScrollEffect"],
            symbols["DrawTextureAnimationEffect"],
        )
        self.texture_entries = {
            symbols["SetDrawMove"]: symbols["SetDrawMove"],
            self.redirects.get(scroll, scroll): scroll,
        }
        self.traps = traps(symbols)
        for original, entry in zip((animate, scroll, scroll), self.traps):
            relocated = self.redirects.get(original, original) + entry - original
            self.texture_entries[relocated] = entry
        for entry in self.texture_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe_texture, begin=entry, end=entry
            )

    def observe_texture(self, cpu, address, size, data):
        address = getattr(self, "texture_entries", {}).get(address, address)
        if address in getattr(self, "traps", TRAPS):
            self.events.append(("trap", address))
            raise TextureTrap(address)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        symbols = getattr(self, "texture_symbols", MAIN_SYMBOLS)
        if address == symbols["DrawTextureScrollEffect"]:
            self.events.append(("scroll", args[0]))
        else:
            self.events.append(
                (
                    "move",
                    args[0],
                    struct.unpack("<4h", cpu.mem_read(args[1] & 0x1FFFFFFF, 8)),
                    signed(args[2]),
                    signed(args[3]),
                )
            )


def unpack(expected, address, fmt):
    return struct.unpack(fmt, sample(expected, address, struct.calcsize(fmt)))


def byte(expected, address):
    return sample(expected, address, 1)[0]


def set_byte(expected, address, value):
    patch(expected, address, bytes([value & 255]))


def move(expected, events, packet, rectangle, x, y):
    events.append(("move", packet, tuple(rectangle), x, y))
    set_byte(expected, packet + 3, 5 if rectangle[2] and rectangle[3] else 0)
    word(expected, packet + 4, 0x01000000)
    word(expected, packet + 8, 0x80000000)
    patch(expected, packet + 12, struct.pack("<2h", *rectangle[:2]))
    patch(expected, packet + 16, struct.pack("<2h", x, y))
    patch(expected, packet + 20, struct.pack("<2h", *rectangle[2:]))
    link(expected, packet, 0)


def advance_work(expected, events, address, symbols=MAIN_SYMBOLS):
    events.append(("set", address, integer(expected, symbols["SDKWorkBase"])))
    word(expected, symbols["SDKWorkBase"], address)


def update(expected, entry, effect, symbols=MAIN_SYMBOLS):
    data, events = effect + 12, []
    packet = integer(expected, symbols["SDKWorkBase"])
    if entry == symbols["DrawTextureAnimationEffect"]:
        previous = byte(expected, data + 50)
        set_byte(expected, data + 50, previous - 1)
        if previous:
            return events, None
        frame = byte(expected, data + 51)
        set_byte(expected, data + 50, byte(expected, data + 40 + frame))
        rectangle = [
            unpack(expected, data + frame * 2, "<h")[0],
            unpack(expected, data + 16 + frame * 2, "<h")[0],
            *unpack(expected, data + 32, "<2h"),
        ]
        x, y = unpack(expected, data + 36, "<2h")
        events.append(("get", packet))
        advance_work(expected, events, packet + 24, symbols)
        move(expected, events, packet, rectangle, x, y)
        frames = byte(expected, data + 48)
        if not frames:
            events.append(("trap", traps(symbols)[0]))
            return events, traps(symbols)[0]
        set_byte(expected, data + 51, (byte(expected, data + 51) + 1) % frames)
        return events, None
    if entry == symbols["InitTextureScrollEffect"]:
        timer = byte(expected, data + 23)
        if timer == 0:
            rectangle = [
                *unpack(expected, data + 8, "<2h"),
                *unpack(expected, data + 4, "<2h"),
            ]
            events.append(("get", packet))
            advance_work(expected, events, packet + 24, symbols)
            move(
                expected, events, packet, rectangle, *unpack(expected, data + 12, "<2h")
            )
        elif timer >= 2:
            word(expected, effect + 4, 6)
            events, trap = update(
                expected, symbols["DrawTextureScrollEffect"], effect, symbols
            )
            if trap:
                return events, trap
            set_byte(expected, data + 23, byte(expected, data + 22))
        set_byte(expected, data + 23, byte(expected, data + 23) + 1)
        return events, None

    events.append(("scroll", effect))
    previous = byte(expected, data + 23)
    set_byte(expected, data + 23, previous - 1)
    if previous:
        return events, None
    set_byte(expected, data + 23, byte(expected, data + 22))
    x, y, width, height, target_x, target_y, buffer_x, buffer_y, step_x, step_y = (
        unpack(expected, data, "<10h")
    )
    dx, dy = short(buffer_x - x), short(buffer_y - y)
    left = short(width + dx) if dx < 0 else width
    top = short(height + dy) if dy < 0 else height
    columns = [(x, left, target_x)]
    rows = [(y, top, target_y)]
    if dx < 0:
        columns.append((buffer_x, short(width - left), short(target_x + left)))
    if dy < 0:
        rows.append((buffer_y, short(height - top), short(target_y + top)))
    events.append(("get", packet))
    for (source_y, h, destination_y), (source_x, w, destination_x) in itertools.product(
        rows, columns
    ):
        move(
            expected,
            events,
            packet,
            [source_x, source_y, w, h],
            destination_x,
            destination_y,
        )
        packet += 24
    for axis, (position, buffer, step, dimension) in enumerate(
        ((x, buffer_x, step_x, width), (y, buffer_y, step_y, height))
    ):
        if dimension == 0:
            trap = traps(symbols)[axis + 1]
            events.append(("trap", trap))
            return events, trap
        position = short(
            buffer + remainder(position - buffer + step + dimension, dimension)
        )
        patch(expected, data + axis * 2, struct.pack("<h", position))
    advance_work(expected, events, packet, symbols)
    return events, None


def run(machines, expected, entry, effect=SOURCE, symbols=MAIN_SYMBOLS):
    events, trap = update(expected, entry, effect, symbols)
    for machine in machines:
        machine.events.clear()
        try:
            machine.checked_call(entry, effect)
        except TextureTrap as failure:
            if failure.args != (trap,):
                raise ValueError("unexpected texture division stop") from failure
        else:
            if trap is not None:
                raise ValueError("texture division stop was skipped")
        if machine.events != events:
            raise ValueError(
                f"texture call trace differs: {machine.events} != {events}"
            )
    verify(machines, expected)
    return events, trap


def check_animation(machines, symbols=MAIN_SYMBOLS):
    count = traps = 0
    for frame, frames, timer, dimensions in itertools.product(
        (0, 1, 7, 8, 10, 31, 255),
        (0, 1, 8, 255),
        (0, 1, 127, 255),
        ((16, 64), (0, 64), (16, 0), (-32768, 32767)),
    ):
        expected = setup(machines, symbols=symbols)
        data = SOURCE + 12
        patch(
            expected,
            data,
            struct.pack(
                "<20h",
                *range(-32768, -32760),
                *range(32760, 32768),
                *dimensions,
                -100,
                100,
            ),
            machines,
        )
        patch(expected, data + 40, bytes((0, 1, 127, 255, 12, 13, 14, 15)), machines)
        patch(expected, data + 48, bytes((frames, 197, timer, frame)), machines)
        _, trap = run(
            machines, expected, symbols["DrawTextureAnimationEffect"], symbols=symbols
        )
        count += trap is None
        traps += trap is not None
    # Carry zero, delayed and byte-wrap timers through an entire animation cycle.
    expected = setup(machines, symbols=symbols)
    patch(
        expected,
        SOURCE + 12 + 40,
        bytes((0, 1, 255, 0, 0, 0, 0, 0, 3, 197, 0, 0)),
        machines,
    )
    for _ in range(550):
        run(machines, expected, symbols["DrawTextureAnimationEffect"], symbols=symbols)
        count += 1
        word(expected, symbols["SDKWorkBase"], PACKET, machines)
    return count, traps


def scroll_payload(rectangle, buffer, steps, interval, timer):
    return struct.pack(
        "<10h4B", *rectangle, -32768, 32767, *buffer, *steps, 79, 181, interval, timer
    )


def check_scroll(machines, symbols=MAIN_SYMBOLS):
    count = traps = 0
    rectangles = (
        (960, 256, 16, 64),
        (961, 257, 16, 64),
        (959, 255, 16, 64),
        (976, 320, 16, 64),
        (0, 0, 16, 64),
        (-32768, 32767, -1, -32768),
        (0, 0, 0, 64),
        (0, 0, 16, 0),
        (0, 0, 0, 0),
    )
    for entry, rectangle, steps, interval, timer in itertools.product(
        (symbols["InitTextureScrollEffect"], symbols["DrawTextureScrollEffect"]),
        rectangles,
        ((0, 0), (-32768, 32767), (-4, -12)),
        (0, 255),
        (0, 1, 2, 255),
    ):
        expected = setup(machines, symbols=symbols)
        patch(
            expected,
            SOURCE + 12,
            scroll_payload(rectangle, (960, 256), steps, interval, timer),
            machines,
        )
        _, trap = run(machines, expected, entry, symbols=symbols)
        count += trap is None
        traps += trap is not None
    # Difference and remainder semantics cross both halfword sign boundaries.
    for position, buffer in itertools.product((-32768, -1, 0, 32767), repeat=2):
        expected = setup(machines, symbols=symbols)
        patch(
            expected,
            SOURCE + 12,
            scroll_payload(
                (position, position, 17, 31), (buffer, buffer), (-32768, 32767), 0, 0
            ),
            machines,
        )
        run(machines, expected, symbols["DrawTextureScrollEffect"], symbols=symbols)
        count += 1
    return count, traps


def replay_private(machines, directory):
    records = json.loads((directory / "jp-water-scroll-oracle.json").read_text())
    previous_map, expected, count = None, None, 0
    for row in records:
        if row["map"] != previous_map:
            previous_map = row["map"]
            expected = reset(machines, POOL)
            expected.update(setup(machines))
            for machine in machines:
                machine.checked_call(MAP_INIT, row["map"])
            for index in range(2):
                construct(expected, index, 2)
                # Map initialization is separately checked; saved tick zero records
                # supply the two original layer configurations for this replay.
                initial = next(
                    r
                    for r in records
                    if r["map"] == row["map"] and r["tick"] == 0 and r["layer"] == index
                )
                patch(
                    expected,
                    POOL + index * STRIDE + 12,
                    struct.pack("<10h4B", *initial["rectangle"], 0, 0, 0, 0),
                )
            verify(machines, expected)
        effect = POOL + row["layer"] * STRIDE
        word(expected, WORK_BASE, PACKET, machines)
        entry = INITIALIZE if integer(expected, effect + 4) == 5 else SCROLL
        events, trap = run(machines, expected, entry, effect)
        if trap:
            raise ValueError("unexpected stop during saved water-scroll replay")
        moves = [
            [list(event[2]), event[3] & 0xFFFFFFFF, event[4] & 0xFFFFFFFF]
            for event in events
            if event[0] == "move"
        ]
        rectangle = list(read(machines[0], effect + 12, "<10h"))
        if moves != row["moves"] or rectangle != row["rectangle"]:
            raise ValueError(f"saved water-scroll record differs: {row}")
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
        raise ValueError("run the exact GAME.EXE build before texture checks")
    machines = [TextureMachine(original), TextureMachine(rebuilt)]
    animation, animation_traps = check_animation(machines)
    scroll, scroll_traps = check_scroll(machines)
    print(
        f"Textures: {animation} animation cases / {animation_traps} stops and {scroll} scroll cases / {scroll_traps} stops pass",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP water-scroll oracle: {replay_private(machines, args.private)} persistent records pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
