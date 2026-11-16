#!/usr/bin/env python3
"""Check JP story commands and presentation with owned state and saved records.

Uses the existing instruction/ABI machine and original overlay/face recorder
contracts. Effect construction, texture upload and GPU submission are supplied
boundaries. These checks do not establish rendered scenes or ordinary play.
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
from check_effect_pool import patch, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_sprite_spawns import half
from check_story_motion import CODE, StoryMotionMachine, story_script
from check_story_playback import (
    BACKGROUND,
    CAPTION,
    FADE,
    FRAME,
    PAUSED,
    PICTURE,
    REMAINING,
    SCRIPT,
    TINT,
    UPLOADS,
    VISIBLE,
    WARP,
)
from disc import File, volume_files

COMMAND, DRAW, STEP, FACES = 0x800D42B4, 0x800D4C20, 0x800D52B4, 0x800D53C4
CURSOR, EXPRESSION = 0x800D7E1C, 0x800D8184
PORTRAITS, AGES, COLOR = 0x800D7998, 0x800D7E28, 0x800D6F28
FACE_STATES, OWNERS, ARCHIVE_TABLE = 0x800D7E38, 0x800D7F38, 0x800D7D38
ACTOR_POINTER, VIEW, SEED = 0x800D7E30, 0x80094608, 0x800D05E0
CLIP, COMMANDS, EXPRESSIONS, ARCHIVES = 0x80100000, 0x80160000, 0x80161000, 0x80164000
ACTORS, POOL, WORK, OT, ORG, TIM = (
    0x80180000,
    0x80190000,
    0x801E0000,
    0x801D0000,
    0x801D1000,
    0x801E8000,
)
OT_POINTER = 0x8008EA9C
ENTRIES = (COMMAND, DRAW, STEP)
BOUNDARIES = {
    0x80041E60: ("sparks", "vv"),
    0x80042104: ("hit_blood", "vh"),
    0x80041988: ("pool", "v"),
    0x8002F374: ("direction", "pihh"),
    0x80041C94: ("blood", "vvih"),
    0x8002F2AC: ("velocity", "pihh"),
    0x8003DB48: ("dust", "vsi"),
    0x80045008: ("spray", "vi"),
    0x80046CFC: ("leaves", "vvii"),
    0x80046630: ("disperse", "vvi"),
    0x8003EC74: ("explosion", "vi"),
    0x8003DDEC: ("smoke", "vi"),
    0x80044F98: ("ripple", "vi"),
    0x8004518C: ("splash", "vi"),
    0x80042130: ("slow_blood", "vhih"),
    0x80017600: ("tim", "p"),
    0x80043154: ("init_sprite", "ppi"),
    0x800D5758: ("face", "pi"),
    0x800D66BC: ("flames", "pi"),
    0x800D6908: ("prepare_caption", ""),
    0x8003BA58: ("fade", "hhhi"),
    0x8003BDDC: ("tint", "iihi"),
    0x8003B3DC: ("warp", "hhhi"),
    0x80017944: ("sprite", "ph"),
    0x80073FA0: ("get_work", ""),
    0x80073F90: ("set_work", "p"),
    0x800D6A00: ("caption", "hhi"),
}


class CommandMachine(StoryMotionMachine):
    def __init__(self, image, module, replacements=()):
        super().__init__(image, module, replacements)
        for entry in BOUNDARIES:
            put(self, entry, bytes.fromhex("0800e00300000000"))
        for entry in (*ENTRIES, FACES, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.reset()

    def reset(self, options=None):
        self.options = options or {}
        self.counts, self.events, self.overlays, self.face_changes = (
            Counter(),
            [],
            [],
            [],
        )
        self.work = WORK

    def number(self, at, fmt="<i"):
        return struct.unpack(fmt, get(self, at, struct.calcsize(fmt)))[0]

    def boundary(self, cpu, address, size, data):
        if address in (*ENTRIES, FACES):
            if address in self.entries:
                cpu.reg_write(mips.UC_MIPS_REG_PC, self.entries[address])
            return
        if address not in BOUNDARIES:
            return super().boundary(cpu, address, size, data)
        name, layout = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(len(layout)))
        semantic = []
        for value, kind in zip(args, layout):
            semantic.append(
                struct.unpack(
                    "<3i" if kind == "v" else "<3h",
                    get(self, value, 12 if kind == "v" else 6),
                )
                if kind in ("v", "s")
                else short(value)
                if kind == "h"
                else signed(value)
                if kind == "i"
                else value
            )
        result = 0
        if name in ("direction", "velocity"):
            semantic[0] = "output"
            put(
                self,
                args[0],
                struct.pack("<3i" if name == "direction" else "<3h", 1027, -257, -515),
            )
        elif name == "pool":
            result = 0 if self.options.get("pool_full") else POOL
        elif name == "tim":
            result = TIM
        elif name == "get_work":
            result = WORK if self.options.get("historical") else self.work
        elif name == "set_work":
            self.work = args[0]
        elif name == "sprite":
            semantic.append(get(self, args[0], 36))
        elif name == "face":
            self.face_changes.append(
                {"Patch": {"model": args[1], "index": args[0] & 255}}
            )
            put(
                self,
                UPLOADS,
                struct.pack("<H", (self.number(UPLOADS, "<H") + 1) & 65535),
            )
        elif name == "flames":
            self.face_changes.append({"Ignite": {"slot": (args[0] - ACTORS) // 488}})
        elif name in ("fade", "tint"):
            rgb = (
                [short(args[0])] * 3
                if name == "fade"
                else [(args[0] >> shift) & 255 for shift in (0, 8, 16)]
            )
            self.overlays.append(dict(rgb=rgb, subtract=args[2] == 2, layer=args[3]))
        self.events.append((name, tuple(semantic)))
        index = self.counts[name]
        self.counts[name] += 1
        for at, changed in self.options.get("changes", {}).get((name, index), ()):
            put(self, at, changed)
        for reg in (
            *range(mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_T7 + 1),
            mips.UC_MIPS_REG_T8,
            mips.UC_MIPS_REG_T9,
            mips.UC_MIPS_REG_V1,
        ):
            cpu.reg_write(reg, 0xBADC0000 + reg)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)


def initial():
    state = owned(
        (),
        (
            (0x800D6EE4, 0x1760),
            (VIEW - 8, 56),
            (BACKGROUND - 8, 24),
            (OT_POINTER - 8, 24),
            (CLIP - 8, 144),
            (COMMANDS - 8, 0x810),
            (EXPRESSIONS - 8, 0x110),
            (ARCHIVES - 8, 0xA010),
            (ACTORS - 8, 488 * 32 + 16),
            (POOL - 8, 188),
            (WORK - 8, 240),
            (OT - 8, 48),
            (ORG - 8, 48),
            (SEED - 8, 24),
        ),
    )
    for at, size in ((FADE, 28), (TINT, 28), (WARP, 28), (AGES, 7), (FACE_STATES, 256)):
        patch(state, at, bytes(size))
    for at, value in (
        (SCRIPT, CLIP),
        (CLIP + 8, 100),
        (FRAME, 5),
        (CURSOR, COMMANDS),
        (EXPRESSION, EXPRESSIONS),
        (ACTOR_POINTER, ACTORS),
        (OT_POINTER, OT),
        (OT + 4, ORG),
    ):
        word(state, at, value)
    for at, value in (
        (PAUSED, 0),
        (CAPTION, 0),
        (VISIBLE, 1),
        (0x800D6F78, 16),
        (0x800D6F7A, -5),
        (0x800D6F7C, 0),
    ):
        half(state, at, value)
    patch(state, VIEW, struct.pack("<7i", -0x80000000, -79, 401, 300, 80, -59, 17))
    patch(state, OWNERS, b"\xff" * 588)
    half(state, OWNERS + 20, 0)
    half(state, OWNERS + 22, 31)
    for slot in range(32):
        word(state, ARCHIVE_TABLE + slot * 4, ARCHIVES + slot * 0x500)
        for expression in range(272):
            word(
                state,
                ARCHIVES + slot * 0x500 + 4 + expression * 4,
                0x81000000 + expression,
            )
    for i in range(7):
        patch(
            state,
            PORTRAITS + i * 36 + 4,
            struct.pack(
                "<2h2H", -32760 + i * 9181, 32760 - i * 7997, 65535 - i * 10011, 32
            ),
        )
    for i in range(8):
        word(state, 0x800D7950 + i * 4, 0x81100000 + i * 16)
    word(state, UPLOADS, 0)
    patch(state, COMMANDS, command(30000, 0))
    patch(state, EXPRESSIONS, struct.pack("<hhI", 30000, -1, 0))
    return state


def command(frame, kind, identity=1, duration=5, heading=-257):
    return struct.pack(
        "<hh4i4h",
        frame,
        kind,
        0x7FFFFFFF,
        -0x80000000,
        -515,
        identity,
        -1,
        heading,
        32767,
        duration,
    )


def execute(machines, state, entry, frame=5, options=None):
    snapshots = []
    for machine in machines:
        machine.reset(options)
        for base, data in state.items():
            put(machine, base, bytes(data))
        machine.checked_call(entry, frame)
        snapshots.append(
            (
                tuple(
                    (base, get(machine, base, len(data)))
                    for base, data in state.items()
                ),
                machine.events,
            )
        )
    writable = [(FADE, 4), (AGES, 7)]
    if entry == COMMAND:
        writable += [
            (FADE + 16, 4),
            (WARP, 4),
            (WARP + 16, 4),
            (TINT + 2, 2),
            (CURSOR, 4),
            (EXPRESSION, 4),
            (COLOR, 4),
            (VISIBLE, 2),
            (BACKGROUND, 3),
            (PICTURE, 6),
            (0x800D7970 + 28, 2),
            (CAPTION, 2),
            (FACE_STATES, 256),
            (POOL + 168, 2),
            (POOL + 152, 2),
            (UPLOADS, 2),
            (VIEW + 24, 4),
            *((COMMANDS + i * 28 + 8, 4) for i in range(73)),
            *((PORTRAITS + i * 36 + 4, 4) for i in range(7)),
        ]
    elif entry == DRAW:
        writable += [(CAPTION, 2), (ORG + 16, 4), (WORK, 224)]
        writable += [(PORTRAITS + i * 36 + 20, 3) for i in range(7)]
    for mutations in (options or {}).get("changes", {}).values():
        writable += [(at, len(data)) for at, data in mutations]
    for base, actual in snapshots[0][0]:
        expected = bytearray(state[base])
        for at, size in writable:
            start, end = max(base, at) - base, min(base + len(actual), at + size) - base
            if start < end:
                expected[start:end] = actual[start:end]
        if actual != expected:
            changed = next(
                i for i, (a, b) in enumerate(zip(actual, expected)) if a != b
            )
            raise ValueError(
                f"story {entry:#x} wrote a guard or immutable field at {base + changed:#x}"
            )
    if any(snapshot != snapshots[0] for snapshot in snapshots[1:]):
        for i, snapshot in enumerate(snapshots[1:], 1):
            if snapshot != snapshots[0]:
                differences = [
                    (
                        hex(a[0]),
                        next(
                            (j for j, (x, y) in enumerate(zip(a[1], b[1])) if x != y),
                            None,
                        ),
                    )
                    for a, b in zip(snapshots[0][0], snapshot[0])
                    if a != b
                ]
                raise ValueError(
                    f"story {entry:#x} machine {i}: memory {differences}; calls {snapshots[0][1]} != {snapshot[1]}"
                )
    return machines[0]


def overlays(machine, frame, draw, picture):
    age, mode = struct.unpack("<2h", get(machine, FADE, 4))
    tint, warp = machine.number(TINT + 2, "<h"), machine.number(WARP + 2, "<h")
    color = 0x104050 if tint == 27 else machine.number(COLOR, "<I")
    index, total, remaining = struct.unpack("<3h", get(machine, PICTURE, 6))
    return dict(
        frame=frame,
        draw=draw,
        fade=None
        if mode not in (5, 6, 7, 8)
        else dict(
            white=mode in (7, 8),
            outward=mode in (6, 8),
            duration=machine.number(FADE + 16),
            age=age,
        ),
        tint=None
        if tint not in (27, 30, 31)
        else dict(
            rgb=[(color >> shift) & 255 for shift in (0, 8, 16)],
            subtract=tint == 31,
            layer=1,
        ),
        warp=None
        if warp not in (9, 32)
        else dict(variant=warp == 32, phase=machine.number(WARP + 16)),
        portraits=[
            dict(
                position=list(
                    struct.unpack("<2h", get(machine, PORTRAITS + i * 36 + 4, 4))
                ),
                age=machine.number(AGES + i, "<B"),
            )
            for i in range(7)
        ],
        picture=None
        if index <= 0
        else dict(index=index - 1, duration=total, remaining=remaining),
        remaining=machine.number(CAPTION, "<h"),
        caption_shown=bool(machine.counts["caption"]),
        picture_shown=picture,
        camera_roll=machine.number(VIEW + 24),
        weather=machine.number(VISIBLE, "<h") != 0,
        overlays=machine.overlays,
    )


def replay(machines, volume, private):
    files = volume_files(File(volume))
    total = 0
    for record in map(
        json.loads,
        (private / "jp-story-overlays-oracle.jsonl").read_text().splitlines(),
    ):
        script = bytearray(story_script(files, record["event"]))
        offset = struct.unpack_from("<I", script, 80)[0]
        at = offset
        while struct.unpack_from("<h", script, at)[0] != 30000:
            if struct.unpack_from("<h", script, at + 2)[0] in (
                1,
                2,
                3,
                4,
                11,
                12,
                13,
                17,
                18,
                19,
                20,
                24,
                25,
                26,
                29,
                34,
            ):
                struct.pack_into("<h", script, at + 2, 0)
            at += 28
        for machine in machines:
            put(machine, CLIP, bytes(script))
            put(machine, 0x800D7800, bytes(0x1800))
            for address, value in (
                (SCRIPT, CLIP),
                (CURSOR, CLIP + offset),
                (EXPRESSION, EXPRESSIONS),
                (FADE + 16, 8),
                (VIEW + 24, 0),
                (OT_POINTER, OT),
                (OT + 4, ORG),
            ):
                put(machine, address, struct.pack("<I", value))
            put(machine, EXPRESSIONS, struct.pack("<h", 30000))
            put(machine, FADE, struct.pack("<2h", 0, 5))
            put(machine, PICTURE, bytes(8))
            put(machine, CAPTION, bytes(2))
            put(machine, VISIBLE, struct.pack("<h", 1))
        for saved in record["states"]:
            frame, draw = saved["frame"], saved["draw"]
            for machine in machines:
                machine.reset({"historical": True})
                put(machine, FRAME, struct.pack("<i", frame))
                picture = None
                index, duration, remaining = struct.unpack(
                    "<3h", get(machine, PICTURE, 6)
                )
                if draw and index > 0:
                    intensity = (
                        remaining * 16
                        if remaining < 8
                        else (duration - remaining) * 16
                        if duration - 8 < remaining
                        else 128
                    )
                    picture = [index - 1, intensity]
                    put(machine, REMAINING, struct.pack("<h", short(remaining - 1)))
                    if remaining <= 0:
                        put(machine, PICTURE, bytes(2))
                machine.checked_call(COMMAND, frame)
                machine.checked_call(DRAW if draw else STEP)
                actual = overlays(machine, frame, draw, picture)
                if actual != saved:
                    raise ValueError(
                        f"saved JP overlays differ at event {record['event']}, frame {frame}: {actual} != {saved}"
                    )
            total += 1
    print(
        f"Saved JP overlays: {total} updates pass retail/rebuilt/independent C",
        flush=True,
    )
    total = 0
    for record in map(
        json.loads, (private / "jp-story-faces-oracle.jsonl").read_text().splitlines()
    ):
        script = story_script(files, record["event"])
        actors = [
            (actor["slot"], actor["model"]) for actor in record["states"][0]["actors"]
        ]
        for machine in machines:
            put(machine, CLIP, script)
            put(machine, ARCHIVE_TABLE, bytes(128))
            put(machine, FACE_STATES, bytes(256))
            put(machine, OWNERS, b"\xff" * 588)
            for at, value in (
                (SCRIPT, CLIP),
                (PAUSED, 0),
                (ACTOR_POINTER, ACTORS),
                (CURSOR, COMMANDS),
                (EXPRESSION, CLIP + struct.unpack_from("<I", script, 76)[0]),
                (SEED, record["seed"]),
            ):
                put(machine, at, struct.pack("<I", value))
            put(machine, COMMANDS, struct.pack("<h", 30000))
            for slot, model in actors:
                track = struct.unpack_from("<I", script, 88 + slot * 4)[0]
                if struct.unpack_from("<h", script, track + 16)[0] != model:
                    raise ValueError(
                        "saved facial actor does not belong to the JP script"
                    )
                arc = ARCHIVES + slot * 0x500
                for at, value in (
                    (ARCHIVE_TABLE + slot * 4, arc),
                    (FACE_STATES + slot * 8 + 4, 0x80),
                    (ACTORS + slot * 488 + 480, model),
                ):
                    put(machine, at, struct.pack("<I", value))
                put(machine, OWNERS + model * 2, struct.pack("<h", slot))
                for i in range(32):
                    put(machine, arc + 4 + i * 4, struct.pack("<I", 0x81000000 + i))
        for saved in record["states"]:
            for machine in machines:
                machine.reset()
                put(machine, FRAME, struct.pack("<i", saved["frame"]))
                put(machine, UPLOADS, bytes(2))
                machine.checked_call(COMMAND, saved["frame"])
                if saved["draw"]:
                    machine.checked_call(FACES)
                actual_actors = [
                    dict(
                        model=model,
                        slot=slot,
                        held=list(get(machine, FACE_STATES + slot * 8, 2)),
                        cycle=[
                            v & 127 if v & 128 else None
                            for v in get(machine, FACE_STATES + slot * 8 + 4, 2)
                        ],
                    )
                    for slot, model in actors
                ]
                if (
                    actual_actors,
                    machine.face_changes,
                    machine.number(SEED, "<I"),
                ) != (saved["actors"], saved["changes"], saved["seed"]):
                    raise ValueError(
                        f"saved JP faces differ at event {record['event']}, frame {saved['frame']}"
                    )
            total += 1
    print(
        f"Saved JP faces: {total} updates pass retail/rebuilt/independent command and facial C; supplied texture/flame boundaries",
        flush=True,
    )


def check():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("saved records require both --private and --volume")
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("game.exe", "game/event.bin"):
        spec = specs[target]
        source = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(source).hexdigest() != spec["sha256"] or source != result:
            raise ValueError(
                f"run the exact {target} build before story command checks"
            )
        original.append(source)
        rebuilt.append(result)
    replacements = [
        (
            entry,
            CODE + i * 0x2000,
            compile_fixture(
                ROOT
                / ("nonmatching" if entry == COMMAND else "src")
                / "game/event.bin"
                / file,
                CODE + i * 0x2000,
                rodata_address=CODE + i * 0x2000 + 0x1000,
                target="game/event.bin",
            ),
        )
        for i, (entry, file) in enumerate(
            (
                (COMMAND, "story_commands.c"),
                (DRAW, "story_presentation.c"),
                (STEP, "story_presentation_step.c"),
                (FACES, "story_faces.c"),
            )
        )
    ]
    machines = [
        CommandMachine(*original),
        CommandMachine(*rebuilt),
        CommandMachine(*original, replacements),
    ]
    template = initial()

    def fresh():
        return {at: bytearray(data) for at, data in template.items()}

    commands = 0
    for kind, identity, duration in itertools.product(
        (*range(39), -32768, -1, 32767), (1, 2, 7), (1, -32768)
    ):
        state = fresh()
        patch(state, COMMANDS, command(5, kind, identity, duration) + command(30000, 0))
        machine = execute(machines, state, COMMAND)
        if machine.number(CURSOR, "<I") != COMMANDS + 28:
            raise ValueError("story command cursor did not advance one record")
        commands += 1
    for first, second, model in itertools.product(
        (0, 11, 12, 13, 14, 15, 255), (0, 12, 13, 14, 255), (-1, 10, 11, 293)
    ):
        state = fresh()
        patch(
            state,
            EXPRESSIONS,
            struct.pack(
                "<hhIhhI", 6, model, first | second << 8 | 0xA9C50000, 30000, -1, 0
            ),
        )
        patch(state, FACE_STATES, struct.pack("<2I", 0x35210203, 0xA51289EF))
        execute(machines, state, COMMAND)
        commands += 1
    for frame, current, paused, time in itertools.product(
        (-1, 5, 32767, 0x7FFFFFFF), (5, 100), (-1, 0), (4, 5, 6)
    ):
        state = fresh()
        word(state, FRAME, current)
        half(state, PAUSED, paused)
        patch(state, COMMANDS, command(time, 5) + command(-32768, 0))
        # A sentinel above the signed frame+1 threshold keeps each owned case finite.
        if frame == 32767:
            continue
        execute(machines, state, COMMAND, frame)
        commands += 1
    presentation = 0
    for mode, age, duration, entry in itertools.product(
        (0, 5, 6, 7, 8, 9, 10, 32),
        (-32768, -1, 0, 8, 9, 32767),
        (-32768, -1, 8, 32768),
        (DRAW, STEP),
    ):
        state = fresh()
        half(state, FADE, age)
        half(state, FADE + 2, mode)
        word(state, FADE + 16, duration)
        patch(state, AGES, bytes((0, 1, 8, 9, 82, 90, 255)))
        execute(machines, state, entry)
        presentation += 1
    for tint, warp, paused, caption in itertools.product(
        (0, 27, 30, 31), (0, 9, 32), (0, 1), (-32768, -1, 0, 1)
    ):
        state = fresh()
        half(state, TINT + 2, tint)
        half(state, WARP + 2, warp)
        half(state, PAUSED, paused)
        half(state, CAPTION, caption)
        patch(state, AGES, bytes((2, 7, 81, 83, 89, 91, 254)))
        execute(machines, state, DRAW)
        presentation += 1
    # Later calls must use live command, face, caption and portrait storage.
    for changes in (
        {("blood", 0): [(CURSOR, struct.pack("<I", COMMANDS + 28))]},
        {("pool", 0): [(COMMANDS + 16, struct.pack("<i", 2))]},
        {
            ("face", 0): [
                (EXPRESSION, struct.pack("<I", EXPRESSIONS + 8)),
                (FACE_STATES, struct.pack("<I", 0x81920706)),
            ]
        },
        {("face", 0): [(ARCHIVE_TABLE, struct.pack("<I", ARCHIVES + 0x500))]},
        {
            ("fade", 0): [
                (FADE, struct.pack("<2h", 20, 8)),
                (FADE + 16, struct.pack("<i", 7)),
            ]
        },
        {("sprite", 0): [(AGES, bytes((255, 83, 0, 0, 0, 0, 0)))]},
        {("caption", 0): [(0x800D6F7C, struct.pack("<h", 1))]},
    ):
        state = fresh()
        patch(state, COMMANDS, command(5, 4) + command(5, 3) + command(30000, 0))
        patch(
            state,
            EXPRESSIONS,
            struct.pack("<hhIhhIhhI", 5, 10, 0x0302, 5, 11, 0x0E0D, 30000, -1, 0),
        )
        half(state, FADE + 2, 5)
        word(state, FADE + 16, 8)
        half(state, CAPTION, -1)
        patch(state, AGES, b"\1" * 7)
        for entry in ENTRIES:
            execute(machines, state, entry, options={"changes": changes})
        commands += 1
        presentation += 2
    state = fresh()
    patch(state, COMMANDS, command(5, 3) + command(30000, 0))
    execute(machines, state, COMMAND, options={"pool_full": True})
    print(
        f"Story commands: {commands + 1} owned cases pass retail/rebuilt/independent C; all kinds, facial channels, cursor timing, live reads and pool failure",
        flush=True,
    )
    print(
        f"Story presentation: {presentation} owned draw/step cases pass; fades, seven portrait slots, packets, ordering table, captions, guarded buffers and returning ABI",
        flush=True,
    )
    if args.private:
        # Historical records have a different boundary/initialization contract.
        replay(
            [
                CommandMachine(*original),
                CommandMachine(*rebuilt),
                CommandMachine(*original, replacements),
            ],
            args.volume,
            args.private,
        )


if __name__ == "__main__":
    check()
