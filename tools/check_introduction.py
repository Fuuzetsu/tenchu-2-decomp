#!/usr/bin/env python3
"""Check complete introductions and replay the existing JP presentation records.

The saved recorder's resource/audio/input/presentation boundaries are retained.
Formatting and column clearing execute; resource acquisition/construction/free,
drawing, XA readiness/completion and frame ticks are supplied, not actual play.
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
from check_actor_thinking import ThinkingMachine, SAVED
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_graphics import get, put
from check_map_models import owned
from check_movie_sequence import checked_call
from check_sprite_spawns import half
from check_water_effects import peek

RUN, CODE, RODATA = 0x80062B90, 0x80190000, 0x80198000
RESOURCE, XA, TICK = 0x8008E9C0, 0x8008EA70, 0x8008EAA4
TRACKS, TRACK_BYTES = 0x800812E4, 288
SPRITES = (0x801B0100, 0x801B0200, 0x801B0300)
BACKGROUND, FILE, COLUMNS = 0x801B0400, 0x801C0000, 0x801FEFB0
TITLE, SUBTITLE, BACK_FORMAT, TEXT_FORMAT, DIRECTORY, AUDIO = (
    0x800130D4,
    0x800130FC,
    0x80013124,
    0x80013150,
    0x80013138,
    0x80013164,
)
BOUNDARIES = {
    0x80014F24: ("file", 1),
    0x80017600: ("tim", 1),
    0x80017848: ("sprite", 1),
    0x8001798C: ("background", 1),
    0x800143E8: ("free_file", 1),
    0x8001796C: ("free_sprite", 1),
    0x80017CD8: ("free_background", 1),
    0x80017944: ("draw_sprite", 2),
    0x80017CB0: ("draw_background", 2),
    0x8003BA58: ("fade", 4),
    0x80017280: ("present", 1),
    0x80015D38: ("pad", 0),
    0x80016B9C: ("archive", 2),
    0x80016C68: ("track", 1),
    0x80016FEC: ("stop", 0),
    0x8006AA90: ("vsync", 1),
    0x80080710: ("format", 4),
    0x8007FA10: ("memset", 3),
}


def template(width=256, height=192, v=0):
    data = bytearray(36)
    struct.pack_into("<2H", data, 8, width, height)
    data[15] = v
    struct.pack_into("<2H", data, 24, width // 2, height // 2)
    return bytes(data)


class IntroductionBoundaries:
    def configure(self, options, templates):
        self.options, self.templates = options, templates
        self.events, self.states, self.frame_sprites = [], [], []
        self.counts = Counter()
        self.phase, self.tick, self.frame_fade, self.presented = 0, -1, None, 0
        self.live, self.created, self.background_live = set(), [], False

    def number(self, at, fmt="<i"):
        return struct.unpack(fmt, self.read_memory(at, struct.calcsize(fmt)))[0]

    def set_half(self, at, number):
        self.write_memory(at, struct.pack("<h", short(number)))

    def event(self, name, *args):
        index = self.counts[name]
        self.counts[name] += 1
        result = 0
        if name in ("file", "tim"):
            result = FILE
        elif name == "sprite":
            result = SPRITES[index]
            self.write_memory(result, self.templates[index])
            self.created.append(result)
            self.live.add(result)
            args = (*args, result)
        elif name == "background":
            result, self.background_live = BACKGROUND, True
        elif name == "free_sprite":
            self.live.remove(args[0])
        elif name == "free_background":
            if args != (BACKGROUND,) or not self.background_live:
                raise ValueError("invalid introduction background release")
            self.background_live = False
        elif name == "draw_sprite":
            p = args[0]
            sprite = self.read_memory(p, 36)
            self.frame_sprites.append(
                {
                    "slot": SPRITES.index(p) + 1,
                    "position": list(struct.unpack_from("<2h", sprite, 4)),
                    "size": list(struct.unpack_from("<2H", sprite, 8)),
                    "uv": list(sprite[14:16]),
                    "pivot": list(struct.unpack_from("<2H", sprite, 24)),
                    "color": list(sprite[20:23]),
                }
            )
            args = (*args, sprite)
        elif name == "fade":
            self.frame_fade = short(args[0])
            args = (self.frame_fade, *args[1:])
        elif name == "pad":
            self.tick += 1
            self.frame_fade, self.frame_sprites = None, []
            for phase, start, hold, buttons in self.options["presses"]:
                if phase == self.phase and start <= self.tick < start + hold:
                    result = buttons
            if self.phase == 1 and self.tick >= self.options["audio_end"]:
                self.set_half(XA, -1)
            args = (self.phase, self.tick, result & 0xFFFFFFFF)
        elif name == "track":
            self.phase, self.tick = 1, -1
            self.set_half(XA, 0 if self.options["ready_after"] else 4)
        elif name == "vsync":
            if index + 1 >= self.options["ready_after"]:
                self.set_half(XA, 4)
        elif name == "present":
            if self.frame_sprites or self.phase == 1:
                self.states.append(
                    {
                        "phase": self.phase,
                        "tick": self.tick,
                        "fade": self.frame_fade,
                        "sprites": self.frame_sprites[:],
                    }
                )
            self.frame_sprites = []
            if self.phase == 1 and (self.options["historical"] or args[0] == 4):
                steps = self.options["steps"]
                tick = self.number(TICK, "<I") + steps[self.presented % len(steps)]
                self.write_memory(TICK, struct.pack("<I", tick & 0xFFFFFFFF))
                self.presented += 1
        self.events.append((name, args))
        for at, data in self.options["changes"].get((name, index), ()):
            self.write_memory(at, data)
        return result


class IntroductionMachine(ThinkingMachine, IntroductionBoundaries):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.source = code is not None
        if self.source:
            put(self, CODE, code)
        for entry in (RUN, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def read_memory(self, at, size):
        return get(self, at, size)

    def write_memory(self, at, data):
        put(self, at, data)

    def call(self, address, *args, instruction_limit=100000):
        return super().call(address, *args, instruction_limit=4000000)

    def boundary(self, cpu, address, size, data):
        if address == RUN:
            if self.source:
                cpu.reg_write(mips.UC_MIPS_REG_PC, CODE)
            return
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        if name == "file":
            args = (get(self, args[0], 80).split(b"\0", 1)[0],)
        elif name == "format":
            args = (*args[1:3], short(args[3]))
        elif name == "track":
            args = (short(args[0]),)
        elif name == "memset":
            if args != (COLUMNS, 0, 32):
                raise ValueError(f"unexpected introduction column clear: {args}")
            args = args[1:]
        result = self.event(name, *args)
        if name not in ("format", "memset"):
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedIntroduction(IntroductionBoundaries):
    def __init__(self, memory, table=TRACKS):
        self.memory = memory
        self.table = table

    def read_memory(self, at, size):
        return peek(self.memory, at, size)

    def write_memory(self, at, data):
        patch(self.memory, at, data)

    def run(self, paths, saved):
        e, n, h = self.event, self.number, self.set_half
        m = self.memory
        for path in paths[:2]:
            e("file", path)
            e("tim", FILE)
            e("sprite", FILE)
            e("free_file", FILE)
        choice = short(n(RESOURCE, "<h") - 2)
        row, track = {
            0: (0, 1),
            1: (1, 2),
            2: (2, 3),
            6: (2, 4),
            7: (0, -1),
            8: (1, 5),
            9: (2, 6),
        }.get(choice, (short(saved[mips.UC_MIPS_REG_S0]), saved[mips.UC_MIPS_REG_S4]))
        for p in SPRITES[:2]:
            height = n(p + 10, "<H") // 3
            h(p + 26, height // 2)
            h(p + 10, height // 2 if p == SPRITES[0] else height)
            patch(m, p + 15, bytes(((n(p + 15, "<B") + height * row) & 255,)))
        buttons, result, title = saved[mips.UC_MIPS_REG_S3], 0, 256
        while True:
            previous, buttons = buttons, short(e("pad"))
            if title > 0:
                if buttons == 9:
                    result, title = -3, -title
                if previous == 0 and buttons in (8, 0x2000):
                    result, title = 1, -title
            h(SPRITES[0] + 6, -50)
            e("draw_sprite", SPRITES[0], 1)
            e("draw_sprite", SPRITES[1], 1)
            e("fade", abs(title), 0, 2, 0)
            e("present", 0)
            title = short(title - 1)
            if title <= -256:
                break
        e("free_sprite", SPRITES[0])
        e("present", 0)
        if result:
            return result
        index = 0
        while n(self.table + index * 8, "<h") not in (0, track):
            index += 1
        if not n(self.table + index * 8, "<h"):
            return 1
        for fmt, kind, stem in (
            (BACK_FORMAT, "background", b"intro\\nback"),
            (TEXT_FORMAT, "sprite", b"intro\\intro"),
        ):
            resource = n(RESOURCE, "<h")
            e("format", fmt, DIRECTORY, resource)
            e("file", paths[2] + stem + str(resource).encode() + b".tim")
            e("tim", FILE)
            e(kind, FILE)
            e("free_file", FILE)
        sprite = SPRITES[2]
        width = n(sprite + 8, "<H") // 16
        h(sprite + 8, width)
        h(sprite + 24, width // 2)
        word(m, sprite, n(sprite, "<I") | 0x50000000)
        e("memset", 0, 32)
        patch(m, COLUMNS, bytes(32))
        e("archive", AUDIO, self.table)
        e("track", short(track))
        while n(XA, "<h") != 4:
            e("vsync", 0)
        word(m, TICK, 0)
        fade = 256
        for _ in range(2000):
            previous, buttons = buttons, short(e("pad"))
            if (
                n(XA, "<h") == -1
                or (previous == 0 and buttons in (8, 0x2000))
                or buttons == 9
            ):
                result = -3 if buttons == 9 else 1
                if fade >= 0:
                    fade = short(fade - 256)
            for index in range(16):
                at = COLUMNS + index * 2
                if n(TICK) == (index + 1) * 40:
                    h(at, 1)
                elif n(at, "<h"):
                    patch(m, sprite + 14, bytes(((15 - index) * 16,)))
                    x = short(n(at, "<h") - 160)
                    h(sprite + 4, x)
                    distance = short(abs(x) - 128)
                    color = 128 if distance <= 0 else (128 - distance * 4) & 255
                    patch(m, sprite + 20, bytes((color,)) * 3)
                    e("draw_sprite", sprite, 1)
                    age = short(n(at, "<h") + 1)
                    h(at, 0 if age > 320 else age)
            e("draw_background", BACKGROUND, 2)
            if fade > 0:
                fade = short(fade - 4)
                e("fade", fade, 0, 2, 0)
            elif fade < 0:
                fade = short(fade + 4)
                e("fade", fade + 256, 0, 2, 0)
                if fade >= 0:
                    break
            e("present", 4)
        else:
            raise ValueError("introduction fixture did not finish")
        e("present", 0)
        e("stop")
        e("free_sprite", sprite)
        e("free_sprite", SPRITES[1])
        e("free_background", BACKGROUND)
        return result


def check_case(
    machines,
    image,
    *,
    resource=2,
    presses=(),
    audio_end=1100,
    ready_after=0,
    steps=(1,),
    historical=False,
    changes=None,
    overrides=None,
    templates=None,
    saved_row=None,
    want=None,
    table=TRACKS,
    table_data=None,
):
    options = dict(
        presses=presses,
        audio_end=audio_end,
        ready_after=ready_after,
        steps=steps,
        historical=historical,
        changes=changes or {},
    )
    templates = templates or (template(), template(), template(height=240))
    expected = owned(
        (),
        (
            (RESOURCE - 8, 20),
            (XA - 8, 20),
            (TICK - 8, 20),
            (0x80010000 - 8, 0x838),
            (table - 8, TRACK_BYTES + 16),
            (FILE - 8, 80),
            (BACKGROUND - 8, 52),
            (COLUMNS, 32),
            *((p - 8, 52) for p in SPRITES),
        ),
    )
    patch(
        expected,
        table,
        table_data
        if table_data is not None
        else image[TRACKS - 0x80011800 : TRACKS - 0x80011800 + TRACK_BYTES],
    )
    half(expected, RESOURCE, resource)
    half(expected, XA, 0)
    word(expected, TICK, 0x12345678)
    paths = tuple(
        image[at - 0x80011800 : at - 0x80011800 + 80].split(b"\0", 1)[0]
        for at in (TITLE, SUBTITLE, DIRECTORY)
    )
    for machine in machines:
        for at, data in expected.items():
            put(machine, at, bytes(data))
        machine.configure(options, templates)
    model = ExpectedIntroduction(expected, table)
    model.configure(options, templates)
    saved = {reg: 0x12340000 + i * 17 for i, reg in enumerate(SAVED)}
    saved.update(overrides or {})
    result = model.run(paths, saved)
    if want is not None and result != want:
        raise ValueError(f"introduction scenario returned {result} != {want}")
    if saved_row is not None and (
        model.states != saved_row["states"] or result != saved_row["result"]
    ):
        raise ValueError(
            "independent introduction model differs from saved JP presentation record"
        )
    for machine in machines:
        actual = checked_call(machine, RUN, overrides)
        if (
            actual != result
            or machine.events != model.events
            or machine.states != model.states
            or machine.live != model.live
            or machine.background_live != model.background_live
        ):
            first = next(
                (
                    i
                    for i, (a, b) in enumerate(zip(machine.events, model.events))
                    if a != b
                ),
                min(len(machine.events), len(model.events)),
            )
            raise ValueError(
                f"introduction result/events differ: {actual} != {result}, at {first}: {machine.events[first : first + 2]} != {model.events[first : first + 2]}"
            )
    verify(machines, expected)
    return len(model.states)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("run the exact GAME.EXE build before introduction checks")
    code = compile_fixture(
        ROOT / "src/game.exe/introduction.c",
        CODE,
        ("CurrentResource",),
        rodata_address=RODATA,
    )
    machines = [
        IntroductionMachine(original),
        IntroductionMachine(rebuilt),
        IntroductionMachine(rebuilt, code),
    ]
    if args.private:
        rows = [
            json.loads(line)
            for line in (args.private / "jp-intro-oracle.jsonl")
            .read_text()
            .splitlines()
        ]
        if len(rows) != 49 or sum(len(row["states"]) for row in rows) != 36516:
            raise ValueError("incomplete existing JP introduction records")
        draws = 0
        for row in rows:
            draws += check_case(
                machines,
                original,
                resource=row["resource"],
                presses=(
                    (row["press_phase"], row["press_tick"], row["hold"], row["button"]),
                ),
                audio_end=row["audio_end"],
                historical=True,
                overrides=dict.fromkeys(SAVED, 0),
                saved_row=row,
            )
        print(
            f"Introduction: all {len(rows)} existing JP traces / {draws} drawing snapshots pass",
            flush=True,
        )

    count = 0
    for resource, height, width in itertools.product(
        (2, 3, 4, 8, 9, 10, 11), (0, 1, 5, 193, 65535), (0, 256, 65535)
    ):
        templates = (
            template(width, height, 253),
            template(width, height, 251),
            template(),
        )
        check_case(
            machines,
            original,
            resource=resource,
            templates=templates,
            presses=((0, 0, 1, 9),),
            want=-3,
        )
        count += 1
    for resource, prior in itertools.product(
        (-32768, -1, 0, 1, 5, 6, 7, 12, 32767), (0, 0x80000000)
    ):
        check_case(
            machines,
            original,
            resource=resource,
            presses=((0, 0, 1, 8),),
            overrides={
                mips.UC_MIPS_REG_S0: -1,
                mips.UC_MIPS_REG_S3: prior,
                mips.UC_MIPS_REG_S4: -1,
            },
            want=1,
        )
        count += 1
    for prior, button in itertools.product(
        (0, 1, 0x10000), (8, 0x2000, 9, 0x10008, 0x8008, 0x2008)
    ):
        check_case(
            machines,
            original,
            resource=9,
            presses=((0, 0, 3, button), (0, 4, 1, 8)),
            overrides={mips.UC_MIPS_REG_S3: prior},
            want=-3 if button == 9 else 1,
        )
        count += 1
    print(
        f"Introduction: {count} title slicing, caller-held state, unsupported resources and early-exit cases pass",
        flush=True,
    )

    count = 0
    for when, button, delay in itertools.product(
        (0, 1, 63, 64, 160, 512), (8, 9, 0x2000), (0, 2)
    ):
        check_case(
            machines,
            original,
            presses=((1, when, 1, button),),
            ready_after=delay,
            want=-3 if button == 9 and when != 0 else 1,
        )
        count += 1
    for steps in ((0,), (3,), (1, 3), (-1,), (0x7FFFFFFF, 1)):
        check_case(machines, original, steps=steps, audio_end=100, want=1)
        count += 1
    for width in (0, 1, 15, 16, 17, 65535):
        check_case(
            machines,
            original,
            templates=(template(), template(), template(width, 65535, 251)),
            audio_end=120,
            want=1,
        )
        count += 1
    # Audio completion can overwrite an earlier quit result during the final fade.
    check_case(machines, original, presses=((1, 100, 1, 9),), audio_end=101, want=1)
    count += 1
    # A one-poll quit at fade 256 only sets fade zero; a second poll starts fade-out.
    check_case(machines, original, presses=((1, 0, 2, 9),), want=-3)
    count += 1
    print(
        f"Introduction: {count} narration transitions, XA waits, supplied ticks and text-width cases pass",
        flush=True,
    )

    changes = (
        {("track", 0): ((TICK, struct.pack("<i", -1)),)},
        {("pad", 513): ((TICK, struct.pack("<i", 40)),)},
        {
            ("pad", 513): (
                (
                    COLUMNS,
                    struct.pack(
                        "<16h",
                        -32768,
                        32767,
                        -32608,
                        -1,
                        1,
                        31,
                        32,
                        159,
                        160,
                        288,
                        289,
                        319,
                        320,
                        321,
                        0,
                        100,
                    ),
                ),
            )
        },
        {
            ("draw_sprite", 1024): (
                (TICK, struct.pack("<i", 80)),
                (COLUMNS, struct.pack("<h", 32767)),
            )
        },
        {("free_file", 1): ((RESOURCE, struct.pack("<h", 11)),)},
    )
    for change in changes:
        check_case(machines, original, changes=change, audio_end=150, want=1)
    print(
        f"Introduction: {len(changes)} live resource/audio/column/drawing mutations pass with complete owned sprites, columns, save/globals, guards and returning ABI",
        flush=True,
    )


if __name__ == "__main__":
    main()
