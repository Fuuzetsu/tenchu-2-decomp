#!/usr/bin/env python3
"""Check the complete JP story loop and cleanup with owned boundary schedules.

Reuses the existing instruction machine and returning ABI checks. Scene setup,
motion/effect/rendering helpers, pad/XA timing and GPU submission are supplied
boundaries. These bounded cases are not input recordings or ordinary play.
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
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half
from check_story_motion import CODE, StoryMotionMachine

RUN, CLEANUP = 0x800D12CC, 0x800D1270
FRAME, PAUSED, SCRIPT = 0x800D8188, 0x800D7D30, 0x800D7CA0
EXIT, NEXT, RESET, VISIBLE = 0x800D7E20, 0x800D8628, 0x800D6F2E, 0x800D6F2C
PICTURE, DURATION, REMAINING = 0x800D6F70, 0x800D6F72, 0x800D6F74
SPRITE, CAPTION, UPLOADS = 0x800D7970, 0x800D6F7E, 0x800D78A0
FADE, TINT, WARP, RESULTS = 0x800D7DC0, 0x800D7DE0, 0x800D7E00, 0x800D6EF4
SEQUENCES, CURRENT, RESOURCE, MAP = 0x80084B2C, 0x8008E9BC, 0x8008E9C0, 0x8008E9C2
OFFSET, XA, LAST, BACKGROUND = 0x8008EA6C, 0x8008EA70, 0x8008E464, 0x8008E4D8
CLIP, PIXELS, SPAD, STACK = 0x80110000, 0x80180000, 0x1F800000, 0x801FEFA0

BOUNDARIES = {
    0x800D1150: ("scene", 0),
    0x800733A0: ("projection", 1),
    0x8006AA90: ("vsync", 1),
    0x80015D38: ("pad", 0),
    0x800663AC: ("clear_vram", 0),
    0x8001707C: ("xa_volume", 1),
    0x800696C0: ("cd", 3),
    0x80016C68: ("track", 1),
    0x8003BA58: ("blend", 4),
    0x80017944: ("sprite", 2),
    0x800D2C7C: ("camera", 1),
    0x800D42B4: ("commands", 1),
    0x800D4C20: ("presentation", 1),
    0x800D53C4: ("faces", 1),
    0x800D52B4: ("step_presentation", 1),
    0x800D2E6C: ("actors", 2),
    0x8003B134: ("effects", 0),
    0x8004C764: ("map", 0),
    0x8002E9E8: ("collisions", 0),
    0x80043C7C: ("quad", 3),
    0x800140BC: ("allocate", 1),
    0x8006C868: ("upload", 2),
    0x8006C5BC: ("sync", 1),
    0x800174C4: ("present", 1),
    0x80016FEC: ("stop_xa", 0),
    0x80016834: ("sound", 2),
    0x8004CE34: ("free_map", 0),
    0x8003B0DC: ("clear_effects", 1),
    0x8003AB40: ("reset_effects", 1),
}
SCRATCH_CALLS = {"camera", "commands", "presentation", "faces", "step_presentation"}
WRITABLE = (
    (FRAME, 4),
    (PAUSED, 2),
    (EXIT, 2),
    (NEXT, 2),
    (RESET, 2),
    (PICTURE, 2),
    (REMAINING, 2),
    (SPRITE + 20, 3),
    (CAPTION, 2),
    (UPLOADS, 4),
    (FADE, 4),
    (FADE + 16, 4),
    (TINT + 2, 2),
    (WARP + 2, 2),
    (LAST, 4),
    (BACKGROUND, 3),
    (PIXELS, 0x4000),
)


class PlaybackMachine(StoryMotionMachine):
    def __init__(self, image, module, replacements=(), *, retail_presentation=False):
        super().__init__(image, module, replacements)
        self.cpu.mem_map(SPAD, 0x1000)
        for entry in BOUNDARIES:
            if entry != 0x800D4C20 or not retail_presentation:
                put(self, entry, bytes.fromhex("0800e00300000000"))
        for entry in (RUN, CLEANUP, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def number(self, at, fmt="<i"):
        return struct.unpack(fmt, get(self, at, struct.calcsize(fmt)))[0]

    def call(self, address, *args):
        return ThinkingMachine.call(self, address, *args, instruction_limit=2000000)

    def boundary(self, cpu, address, size, data):
        if address in (RUN, CLEANUP):
            if address == CLEANUP:
                self.events.append(("cleanup", (), self.number(FRAME)))
            if address in self.entries:
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.entries[address])
            return
        if address not in BOUNDARIES:
            super().boundary(cpu, address, size, data)
            return
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        index = self.counts[name]
        self.counts[name] += 1
        frame = self.number(FRAME)
        sp = cpu.reg_read(mips.UC_MIPS_REG_SP)
        if name in SCRATCH_CALLS:
            if sp != SPAD + 0x3E4 or bytes(
                cpu.mem_read(SPAD + 0x3FC, 4)
            ) != struct.pack("<I", STACK):
                raise ValueError(
                    "story callback did not use the reviewed scratchpad stack"
                )
        elif name == "blend" and self.options.get("historical"):
            if not SPAD + 0x100 <= sp < SPAD + 0x3E4:
                raise ValueError(
                    "retail presentation did not retain the scratchpad stack"
                )
        elif (
            name
            not in (
                "stop_xa",
                "projection",
                "sound",
                "free_map",
                "clear_effects",
                "reset_effects",
            )
            and sp != STACK
        ):
            raise ValueError(
                f"story callback {name} did not restore the normal stack: {sp:#x}, source={bool(self.entries)}"
            )
        if name == "presentation" and self.options.get("historical"):
            self.events.append((name, tuple(map(signed, args)), frame))
            return
        result = 0
        if name == "pad":
            self.overlays, self.letterbox = [], 0
            if index >= 300:
                raise ValueError("story input schedule failed to terminate")
            values = self.options.get("pads", ())
            result = values[index] if index < len(values) else 0
            args = (short(result), self.number(RESET, "<h"), self.number(UPLOADS))
        elif name == "track":
            result = self.options.get("track", 1)
            put(self, XA, struct.pack("<h", 0 if self.options.get("ready", 2) else 4))
            args = (short(args[0]),)
        elif name == "vsync":
            args = (signed(args[0]),)
            if args[0] == 0 and self.counts["track"]:
                self.waits += 1
                if self.waits >= self.options.get("ready", 2):
                    put(self, XA, struct.pack("<h", 4))
        elif name == "sprite":
            args = (args[0], short(args[1]), get(self, args[0], 36))
        elif name == "blend":
            args = (*map(short, args[:3]), signed(args[3]))
            self.overlays.append(args[0])
        elif name == "quad":
            args = (
                get(self, args[0] + 4, 3),
                struct.unpack("<8h", get(self, args[0] + 8, 16)),
                signed(args[1]),
                short(args[2]),
            )
            if args[1][1] < 0:
                self.letterbox = -120 - args[1][1]
        elif name == "allocate":
            if args != (0x4000,):
                raise ValueError("unexpected story allocation size")
            result = PIXELS
            put(self, LAST, struct.pack("<I", result))
        elif name == "upload":
            if get(self, args[1], 0x4000) != bytes(0x4000):
                raise ValueError("letterbox upload did not clear all 4096 words")
            args = (struct.unpack("<4h", get(self, args[0], 8)), args[1])
        elif name == "present":
            args = (
                short(args[0]),
                frame,
                self.number(EXIT, "<h"),
                self.number(NEXT, "<h"),
            )
            age, mode = self.number(FADE, "<h"), self.number(FADE + 2, "<h")
            self.frames.append(
                {
                    "frame": self.processed_frame,
                    "exit_age": args[2],
                    "fade": None
                    if mode == 0
                    else {
                        "white": mode in (7, 8),
                        "outward": mode in (6, 8),
                        "duration": self.number(FADE + 16),
                        "age": age,
                    },
                    "overlays": self.overlays[:],
                    "offset": self.letterbox,
                }
            )
            positions = self.options.get("audio", ())
            if index < len(positions):
                put(self, OFFSET, struct.pack("<i", positions[index]))
        elif name == "sound":
            args = tuple(map(short, args))
        elif name in ("xa_volume", "clear_effects", "reset_effects"):
            args = (short(args[0]),)
        elif name in SCRATCH_CALLS or name == "actors":
            args = tuple(map(signed, args))
            if name == "camera":
                self.processed_frame = args[0]
        elif name == "projection":
            args = (signed(args[0]),)
        self.events.append((name, args, frame))
        for at, changed in self.options.get("changes", {}).get((name, index), ()):
            put(self, at, changed)
        # Supplied callees may destroy every caller-saved integer register.
        for reg in (
            *range(mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_T7 + 1),
            mips.UC_MIPS_REG_T8,
            mips.UC_MIPS_REG_T9,
            mips.UC_MIPS_REG_V1,
        ):
            cpu.reg_write(reg, 0xBADC0000 + reg)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)


def initial(options):
    state = owned(
        (),
        (
            (0x800D6EE4, 0x1760),
            (SEQUENCES - 24, 176),
            (CURRENT - 8, 40),
            (OFFSET - 8, 32),
            (LAST - 8, 24),
            (BACKGROUND - 8, 24),
            (CLIP - 8, 144),
            (PIXELS - 8, 0x4010),
        ),
    )
    word(state, SCRIPT, CLIP)
    word(state, CLIP + 8, options.get("duration", 3))
    word(state, FRAME, options.get("frame", 0))
    word(state, OFFSET, options.get("offset", 0))
    for at, number in (
        (PAUSED, 0),
        (EXIT, options.get("exit", 0)),
        (RESET, options.get("reset", 0)),
        (NEXT, options.get("next", 0)),
        (VISIBLE, options.get("visible", 1)),
        (PICTURE, options.get("picture", 0)),
        (DURATION, options.get("picture_duration", 16)),
        (REMAINING, options.get("picture_remaining", 8)),
        (CURRENT, 0),
        (RESOURCE, -7),
        (MAP, options.get("map", 2)),
        (XA, -1),
        (FADE, 3),
        (FADE + 2, options.get("fade", 5)),
        (TINT + 2, 4),
        (WARP + 2, 9),
    ):
        half(state, at, number)
    word(state, FADE + 16, 8)
    for index in range(28):
        half(state, RESULTS + index * 2, index * 3 - 5)
    for index, row in enumerate(options.get("sequences", ((0x10, 7, 1), (0x30, 2, 0)))):
        patch(
            state, SEQUENCES + index * 16, struct.pack("<3H", *(v & 65535 for v in row))
        )
    for at, changed in options.get("initial", ()):
        patch(state, at, changed)
    return state


def check_guards(machine, before, options):
    allowed = [*WRITABLE, (OFFSET, 4), (XA, 2)]
    allowed += [
        (at, len(changed))
        for changes in options.get("changes", {}).values()
        for at, changed in changes
    ]
    for base, data in before.items():
        after = get(machine, base, len(data))
        spans = sorted(
            (max(0, at - base), min(len(data), at + size - base))
            for at, size in allowed
            if at < base + len(data) and at + size > base
        )
        cursor = 0
        for first, last in (*spans, (len(data), len(data))):
            if after[cursor:first] != data[cursor:first]:
                raise ValueError(
                    f"story changed an unowned field/guard at {base + cursor:#x}"
                )
            cursor = max(cursor, last)
    if (
        bytes(machine.cpu.mem_read(SPAD, 0x100)) != b"\x5a" * 0x100
        or bytes(machine.cpu.mem_read(SPAD + 0x400, 0xC00)) != b"\x5a" * 0xC00
    ):
        raise ValueError("story callbacks crossed the scratchpad guard")


def execute(machines, options, entry=RUN):
    state = initial(options)
    outcomes = []
    for machine in machines:
        for at, data in state.items():
            put(machine, at, bytes(data))
        machine.cpu.mem_write(SPAD, b"\x5a" * 0x1000)
        machine.options = options
        machine.events, machine.counts, machine.waits = [], Counter(), 0
        machine.frames, machine.overlays, machine.letterbox, machine.processed_frame = (
            [],
            [],
            0,
            -1,
        )
        try:
            result = machine.checked_call(entry)
        except Exception as error:
            raise ValueError(
                f"story execution at {machine.cpu.reg_read(mips.UC_MIPS_REG_PC):#x}, source={bool(machine.entries)}, last={machine.events[-3:]}"
            ) from error
        check_guards(machine, state, options)
        outcomes.append(
            (
                result,
                machine.events[:],
                {at: get(machine, at, len(data)) for at, data in state.items()},
            )
        )
        if machine.number(LAST, "<I") != 0:
            raise ValueError("story cleanup retained the allocation marker")
        if entry == RUN and get(machine, BACKGROUND, 3) != bytes(3):
            raise ValueError("story loop did not clear the background color")
    if not all(outcome == outcomes[0] for outcome in outcomes[1:]):
        for index, outcome in enumerate(outcomes[1:], 1):
            if outcome[1] != outcomes[0][1]:
                for step, (left, right) in enumerate(
                    itertools.zip_longest(outcomes[0][1], outcome[1])
                ):
                    if left != right:
                        raise ValueError(
                            f"story call {step}, placement {index}: {left} != {right}; {options}"
                        )
        raise ValueError(f"story return/guarded state differs: {options}")
    if entry == RUN and result != options.get("result", 0):
        raise ValueError(f"unexpected story result {result}: {options}")
    tail = [event[0] for event in outcomes[0][1][-7:]]
    if tail != [
        "cleanup",
        "stop_xa",
        "projection",
        "sound",
        "free_map",
        "clear_effects",
        "reset_effects",
    ]:
        raise ValueError(f"story cleanup order differs: {tail}")
    return outcomes[0][1]


def events_named(events, name):
    return [args for event, args, frame in events if event == name]


def check():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--private",
        type=Path,
        help="existing PC campaign research directory containing jp-story-exit-oracle.jsonl",
    )
    args = parser.parse_args()
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        spec = specs[target]
        source = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(source).hexdigest() != spec["sha256"] or source != result:
            raise ValueError(
                f"run the exact {target} build before story playback checks"
            )
        original.append(source)
        rebuilt.append(result)
    replacements = [
        (
            entry,
            CODE + offset,
            compile_fixture(
                ROOT / "src/game/event.bin" / file,
                CODE + offset,
                target="game/event.bin",
            ),
        )
        for entry, file, offset in (
            (RUN, "story_playback.c", 0),
            (CLEANUP, "story_cleanup.c", 0x2000),
        )
    ]
    machines = [
        PlaybackMachine(*original),
        PlaybackMachine(*rebuilt),
        PlaybackMachine(*original, replacements),
    ]
    count = 0
    for kind, resource, fade in itertools.product(
        (0, 0x10, 0x20, 0x30, 0x31, 0x32, 0x33, 0x34, 0x35, 0x40, 0xF0),
        (1, 2, 0xFFFF),
        (0, 5, 6),
    ):
        events = execute(
            machines,
            {
                "frame": 1,
                "duration": 1,
                "fade": fade,
                "sequences": ((0x10, 7, 1), (kind, resource, 0)),
            },
        )
        immediate = (
            (kind & 0xF0) == 0x30 and resource != 1 and (kind & 15) in (3, 4)
        ) or ((kind & 0xF0) in (0, 0x20, 0x40) and not fade)
        if len(events_named(events, "present")) != (1 if immediate else 17):
            raise ValueError("story exit duration differs")
        should_clear = immediate or (kind & 0xF0) not in (0, 0x20, 0x30, 0x40)
        if events_named(events, "upload") != (
            [((32, 208, 256, 32), PIXELS), ((32, 448, 256, 32), PIXELS)]
            if should_clear
            else []
        ):
            raise ValueError("story exit framebuffer clearing policy differs")
        count += 1
    for frame, duration, offset, track, ready in itertools.product(
        (-3, 0, 1),
        (0, 2, 6),
        (-2147483648, -5, -1, 0, 4, 5, 25, 1000),
        (0, 1, 0x10000, 0xFFFF),
        (0, 2),
    ):
        events = execute(
            machines,
            {
                "frame": frame,
                "duration": duration,
                "offset": offset,
                "track": track,
                "ready": ready,
            },
        )
        if any(args != (2, *args[1:]) for args in events_named(events, "present")):
            raise ValueError("story presentation interval differs")
        count += 1
    events = execute(machines, {"duration": 6, "offset": 25})
    if [args for args in events_named(events, "actors") if args[1] == 0] != [
        (i, 0) for i in range(1, 6)
    ]:
        raise ValueError("XA catch-up did not advance the five undrawn actor updates")
    if len(events_named(events, "faces")) != len(
        [args for args in events_named(events, "actors") if args[1] == 1]
    ):
        raise ValueError("story catch-up incorrectly updated facial drawing")
    count += 1
    for remaining, duration in itertools.product(
        (-32768, -1, 0, 1, 7, 8, 9, 15, 16, 32767), (-32768, -1, 8, 16, 32767)
    ):
        events = execute(
            machines,
            {
                "duration": 0,
                "fade": 0,
                "picture": 1,
                "picture_remaining": remaining,
                "picture_duration": duration,
                "sequences": ((0x10, 7, 0),),
            },
        )
        intensity, shade = (
            (short(remaining << 5), (remaining * 16) & 255)
            if remaining < 8
            else (
                short((duration - remaining) << 5),
                ((duration - remaining) * 16) & 255,
            )
            if remaining > duration - 8
            else (255, 128)
        )
        if events_named(events, "blend") != [(intensity, 0, 2, 3)] or events_named(
            events, "sprite"
        )[0][2][20:23] != bytes([shade] * 3):
            raise ValueError("story picture fade arithmetic differs")
        count += 1
    for button, frame in itertools.product(
        (0, 8, 0x2000, 0x4000, 0x6000, 0xFFFF, 0x10000, 0x14000), (0, 1)
    ):
        result = 1 if frame > 0 and short(button) != -1 and button & 0x4000 else 0
        events = execute(
            machines,
            {
                "frame": frame,
                "duration": 3,
                "pads": [button] * 8,
                "result": result,
                "sequences": ((0x10, 7, 1), (0x10, 8, 2), (0x10, 9, 3), (0x33, 2, 0)),
            },
        )
        if frame > 0 and button & 0x6000 and short(button) != -1:
            wanted = 0x30 if result else 0x10
            if events_named(events, "present")[0][3] != wanted:
                raise ValueError("scene/sequence skip policy differs")
        count += 1
    for hold, pads, result in (
        (0, [9] * 62, -3),
        (60, [9, 9], -3),
        (61, [9], -3),
        (32767, [9], -3),
        (-1, [9] * 63, -3),
        (-32768, [9] * 3, 0),
        (61, [0, 9], 0),
        (61, [0xFFFF, 9], -3),
    ):
        events = execute(
            machines,
            {
                "duration": 90 if result else 3,
                "reset": hold,
                "pads": pads,
                "result": result,
            },
        )
        if bool(events_named(events, "clear_vram")) != (result == -3):
            raise ValueError("reset-hold exit policy differs")
        count += 1
    for exit_frame, kind in itertools.product((-1, 1, 15, 16, 32767), (0, 0x30, 0x40)):
        execute(machines, {"frame": 2, "duration": 2, "exit": exit_frame, "next": kind})
        count += 1
    changes = (
        {("camera", 0): [(FRAME, struct.pack("<i", 4))]},
        {("commands", 0): [(PAUSED, struct.pack("<h", 1))]},
        {("effects", 0): [(VISIBLE, struct.pack("<h", 0))]},
        {("collisions", 0): [(CLIP + 8, struct.pack("<i", 0))]},
        {("vsync", 3): [(OFFSET, struct.pack("<i", 35))]},
        {("step_presentation", 0): [(OFFSET, struct.pack("<i", -1))]},
        {
            ("actors", 1): [
                (SCRIPT, struct.pack("<I", CLIP + 32)),
                (CLIP + 40, struct.pack("<i", 2)),
            ]
        },
        {("quad", 0): [(EXIT, struct.pack("<h", 16))]},
        {
            ("blend", 0): [
                (REMAINING, struct.pack("<h", 1)),
                (DURATION, struct.pack("<h", 9)),
            ]
        },
        {("sprite", 0): [(REMAINING, struct.pack("<h", -32768))]},
        {
            ("cd", 0): [
                (CURRENT, struct.pack("<h", -1)),
                (SEQUENCES - 12, struct.pack("<h", 1)),
            ]
        },
        {
            ("free_map", 0): [(MAP, struct.pack("<h", -32768))],
            ("clear_effects", 0): [(MAP, struct.pack("<h", 32767))],
        },
        # The retail local pause flag has no identified writer. Exercise its retained branch explicitly.
        {("scene", 0): [(STACK + 48, struct.pack("<i", 1))]},
    )
    for mutation in changes:
        execute(
            machines,
            {
                "duration": 6,
                "offset": 15,
                "picture": 1,
                "picture_remaining": 12,
                "pads": [0, 0, 8],
                "changes": mutation,
            },
        )
        count += 1
    cleanup_count = 0
    for area, changed in itertools.product((-32768, -1, 0, 27, 32767), (False, True)):
        mutations = (
            {
                ("free_map", 0): [(MAP, struct.pack("<h", -7))],
                ("clear_effects", 0): [(MAP, struct.pack("<h", 11))],
                ("reset_effects", 0): [(LAST, struct.pack("<I", PIXELS + 16))],
            }
            if changed
            else {}
        )
        events = execute(machines, {"map": area, "changes": mutations}, CLEANUP)
        if events_named(events, "clear_effects") != [
            (-7 if changed else area,)
        ] or events_named(events, "reset_effects") != [(11 if changed else area,)]:
            raise ValueError("cleanup cached a map across external boundaries")
        cleanup_count += 1
    print(
        f"Story playback: {count} owned schedules pass retail/rebuilt/independent C; XA catch-up, input edges/reset holds, picture fades, campaign exits, ordered calls, live state and guarded memory"
    )
    print(
        f"Story cleanup: {cleanup_count} signed/live-map cases pass; scratchpad restoration and returning ABI checked, helper internals and ordinary play remain outside this fixture"
    )
    if args.private:
        machines = [
            PlaybackMachine(*original, retail_presentation=True),
            PlaybackMachine(*rebuilt, retail_presentation=True),
            PlaybackMachine(*original, replacements, retail_presentation=True),
        ]
        records = [
            json.loads(line)
            for line in (args.private / "jp-story-exit-oracle.jsonl")
            .read_text()
            .splitlines()
        ]
        # The existing recorder executes the retail presentation body and supplies its drawing boundaries.
        fade_duration = original[1][RESULTS + 4 - 0x800D0610 : RESULTS + 6 - 0x800D0610]
        total = 0
        for record in records:
            kind, button = record["next_kind"], record["button"]
            options = {
                "historical": True,
                "duration": 5,
                "track": 0,
                "ready": 0,
                "pads": [0, 0, button],
                "result": 1 if button == 0x4000 else 0,
                "sequences": (
                    (0x10, 4, 0 if kind == -1 else 1),
                    (max(0, kind), 2, 2),
                    (0x31, 2, 3),
                ),
                "initial": [
                    (0x800D7800, bytes(0xE34)),
                    (0x800D6F20, bytes(0x60)),
                    (SCRIPT, struct.pack("<I", CLIP)),
                    (FRAME, bytes(4)),
                    (FADE, struct.pack("<2h", 0, 8 if record["fade"] else 0)),
                    (FADE + 16, struct.pack("<i", 100)),
                    (RESULTS + 4, fade_duration),
                    (RESOURCE, struct.pack("<h", 4)),
                ],
            }
            execute(machines, options)
            for machine in machines:
                if machine.frames != record["states"]:
                    raise ValueError(
                        f"saved story exit differs for {kind, record['fade'], button}: {machine.frames}"
                    )
            total += len(record["states"])
        print(
            f"Saved JP story exits: {len(records)} traces / {total} presented states pass retail/rebuilt/independent loop C with the real retail presentation body; supplied draw/audio/input boundaries, not ordinary play"
        )


if __name__ == "__main__":
    check()
