#!/usr/bin/env python3
"""Check the complete results draft and existing JP score/reward records.

The historical oracle enters the score phase and skips presentation; the same
source region is compiled separately for that replay. Complete calls additionally
check framebuffer rows, resource/drawing boundaries, input exits and number glyphs.
TIM parsing, image preparation, formatting and RNG execute. Files, allocation,
GPU operations, sound and pad/VSync results are supplied, not hardware or play.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read
from check_actor_thinking import ThinkingMachine, SEED
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, RETURN, short, signed
from check_graphics import get, put, make_tim, sprite_bytes
from check_map_models import owned
from check_sprite_spawns import half
from check_water_effects import peek

RUN, PHASE, SHOW, PROGRESS, INPUT = (
    0x8006343C,
    0x8006380C,
    0x80063CD0,
    0x80063D8C,
    0x800642C0,
)
CODE, STATS, RANK, BACKGROUND = 0x80180000, 0x80140000, 0x80130100, 0x80130200
SAVE, RECORDS, STOCK, CARRY = 0x80010000, 0x80010074, 0x80010018, 0x800107C0
CURRENT, CHARACTER, STATS_POINTER, REWARDS = (
    0x8008E9BC,
    0x8008E9BE,
    0x8008E46C,
    0x80085BD4,
)
NUMBER, SPRITE, FORMAT = 0x800643C0, 0x80017944, 0x80080710
SCORE_FORMAT = 0x8008E9EC
GP = ("CurrentSequence", "CurrentCharacter", "ResultNumberSprite")
PRESENTATION = (
    0x80073970,
    0x8006C5BC,
    0x80072E40,
    0x80073F90,
    0x800739A0,
    0x80017CD8,
    0x8001796C,
)


class ResultsPhaseMachine(ThinkingMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.source = code is not None
        if code is not None:
            put(self, CODE, code)
        self.record, self.score, self.rank, self.new_best = 0, None, None, False
        self.formats = []
        for entry in (SHOW, INPUT, FORMAT, NUMBER, SPRITE, *PRESENTATION):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.cpu.hook_add(
            unicorn.UC_HOOK_MEM_WRITE,
            self.record_write,
            begin=SAVE & 0x1FFFFFFF,
            end=(SAVE & 0x1FFFFFFF) + 0x827,
        )

    def record_write(self, cpu, access, address, size, value, data):
        if address | 0x80000000 == self.record:
            self.new_best = True

    def boundary(self, cpu, address, size, data):
        if not self.source and address == SHOW:
            self.score = short(cpu.reg_read(mips.UC_MIPS_REG_S2))
            self.rank = short(cpu.reg_read(mips.UC_MIPS_REG_S3))
            cpu.reg_write(mips.UC_MIPS_REG_PC, PROGRESS)
            return
        if not self.source and address == INPUT:
            cpu.reg_write(mips.UC_MIPS_REG_PC, RETURN)
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3))
        if address == FORMAT:
            self.formats.append((args[1], signed(args[2])))
            if args[1] == SCORE_FORMAT:
                self.score = short(args[2])
        if address == SPRITE and args[0] == RANK:
            self.rank = (read(self, RANK + 15, "<B")[0] - 11) // 8
        cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def phase_source():
    source = (ROOT / "nonmatching/game.exe/mission_results.c").read_text()
    prefix, _ = source.split("short RunResults(short mode)", 1)
    begin = source.index("    if (MissionStats->bosses")
    end = source.index("    /* Retail leaves the prior input", begin)
    path = ROOT / ".build/fixtures/results_phase.c"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        prefix
        + """
void CheckResultsPhase(MissionRecord *record, GsSPRITE *rank_sprite, GsBG *background)
{
    unsigned long buffer[160];
    short i, j, score, rank, count, item, amount;
"""
        + source[begin:end]
        + "}\n"
    )
    return compile_fixture(path, CODE, GP)


def prepare(machines, row):
    expected = owned(
        (),
        (
            (SAVE - 8, 0x838),
            (STATS - 8, 32),
            (CURRENT - 8, 20),
            (STATS_POINTER - 8, 20),
            (SEED - 8, 20),
        ),
    )
    for i, record in enumerate(row["records"]):
        patch(expected, RECORDS + i * 8, struct.pack("<BBhi", *record))
    word(expected, RECORDS + 33 * 8 + 4, 0)
    patch(expected, SAVE + 8, bytes((row["flags"],)))
    for i, stock in enumerate(row["stocks"]):
        patch(expected, STOCK + i * 30, bytes(stock) + b"\xff" * (30 - len(stock)))
    patch(expected, CARRY, bytes(row["remaining"]))
    half(expected, CURRENT, row["sequence"])
    half(expected, CHARACTER, row["hero"])
    word(expected, SEED, row["seed"])
    word(expected, STATS_POINTER, STATS)
    patch(
        expected,
        STATS,
        struct.pack(
            "<10Bhi",
            0,
            0,
            *row["population"],
            *row["kills"][:3],
            row["detections"],
            row["kills"][3],
            row["effort"],
            row["time"],
        ),
    )
    slot = row["hero"] * 11 + row["mission"]
    for machine in machines:
        for address, data in expected.items():
            put(machine, address, bytes(data))
        put(machine, RANK - 8, bytes(52))
        put(machine, RANK + 10, struct.pack("<H", 8))
        put(machine, RANK + 15, b"\x0b")
        machine.record = RECORDS + slot * 8
        machine.score, machine.rank, machine.new_best = None, None, False
        machine.random, machine.formats = [], []
    return expected, slot


def apply_record(expected, row, slot):
    after = row["expected"]
    patch(expected, STATS + 2, struct.pack("<8Bhi", *after["summary"]))
    for i, record in enumerate(after["records"]):
        patch(expected, RECORDS + i * 8, struct.pack("<BBhi", *record))
    for i, stock in enumerate(after["stocks"]):
        patch(expected, STOCK + i * 30, bytes(stock))
    patch(expected, SAVE + 8, bytes((after["flags"],)))
    word(expected, SEED, after["seed"])
    if slot == 32:
        word(expected, RECORDS + 33 * 8 + 4, 59999)
    return expected


def replay_case(machines, row):
    expected, slot = prepare(machines, row)
    apply_record(expected, row, slot)
    after = row["expected"]
    outputs = []
    for machine in machines:
        if machine.source:
            machine.checked_call(CODE, machine.record, RANK, BACKGROUND)
        else:
            machine.cpu.reg_write(mips.UC_MIPS_REG_S4, RANK)
            machine.cpu.reg_write(mips.UC_MIPS_REG_S6, machine.record)
            machine.call(PHASE, STATS)
        actual = (machine.score, machine.rank, machine.new_best)
        wanted = (after["score"], after["rank"], after["new_best"])
        if actual != wanted:
            raise ValueError(f"result score/rank/record differs: {actual} != {wanted}")
        outputs.append((machine.random[:], machine.formats[:]))
    verify(machines, expected)
    if any(output != outputs[0] for output in outputs[1:]):
        raise ValueError("result formatting inputs or RNG order differ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before result checks")
    machines = [
        ResultsPhaseMachine(original),
        ResultsPhaseMachine(rebuilt),
        ResultsPhaseMachine(rebuilt, phase_source()),
    ]
    rows = [
        json.loads(line)
        for line in (args.private / "jp-results-oracle.jsonl").read_text().splitlines()
    ]
    count = 0
    for row in rows:
        replay_case(machines, row)
        count += 1
    print(
        f"Mission results: {count} existing JP score/record/reward cases pass",
        flush=True,
    )
    print(
        f"Mission results: {full_checks(original, rebuilt, rows)} complete framebuffer/resource/input cases pass",
        flush=True,
    )


FULL_CODE, NUMBER_CODE, NUMBER_SPRITE = CODE, 0x80190000, 0x80130000
FILES = (0x80110000, 0x80112000, 0x80114000)
PAGE, OT, PACKETS, WORK = 0x8008EA94, 0x8008EA9C, 0x8008EAA0, 0x800CEFF0
OT_BASE, PACKET_BASE, LOADED_IMAGE = 0x800945E0, 0x800986A8, 0x800945C0
NUMBER_POINTER, STARTS = 0x8008EBE4, 0x80085B5C
READ_FRAME, WRITE_FRAME = 0x8006EDC4, 0x8006ECD8
FULL_BOUNDARIES = {
    0x80047FBC: ("map_textures", 1),
    0x80016834: ("sound_bank", 2),
    0x80014F24: ("file", 1),
    0x8001798C: ("background", 1),
    0x80017848: ("sprite", 1),
    0x80017CB0: ("draw_background", 2),
    0x800143E8: ("free", 1),
    0x80017944: ("draw_sprite", 2),
    0x8006C868: ("upload", 2),
    0x8006C5BC: ("sync", 1),
    0x80073970: ("draw_ot", 1),
    0x80072E40: ("swap", 0),
    0x800739A0: ("clear_ot", 3),
    0x80017CD8: ("free_background", 1),
    0x8001796C: ("free_sprite", 1),
    0x8006AA90: ("vsync", 1),
    0x80015D38: ("pad", 0),
    0x80016A14: ("sound", 2),
    0x8006C740: ("clear", 4),
    0x80017280: ("present", 1),
}


class ResultsMachine(ThinkingMachine):
    def __init__(self, image, code=None, number=None):
        super().__init__(image)
        self.source = code is not None
        if code is not None:
            put(self, FULL_CODE, code)
            put(self, NUMBER_CODE, number)
        self.events, self.inputs, self.rows = [], [], []
        self.file_index = self.sprite_index = 0
        self.frame_row = 0
        self.frame = None
        self.expected_row = None
        self.draw_changes = {}
        for at in (RUN, NUMBER, READ_FRAME, WRITE_FRAME, *FULL_BOUNDARIES):
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)

    def call(self, address, *args, instruction_limit=100000):
        return super().call(address, *args, instruction_limit=4000000)

    def boundary(self, cpu, address, size, data):
        if address == RUN:
            if self.source:
                cpu.reg_write(mips.UC_MIPS_REG_PC, FULL_CODE)
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        if address == NUMBER:
            self.events.append(
                (
                    "number",
                    get(self, args[0], 64).split(b"\0", 1)[0],
                    short(args[1]),
                    short(args[2]),
                )
            )
            if self.source:
                cpu.reg_write(mips.UC_MIPS_REG_PC, NUMBER_CODE)
            return
        result = 0
        if address in (READ_FRAME, WRITE_FRAME):
            rect = read(self, args[0], "<4h")
            page = read(self, PAGE, "<h")[0]
            y = self.frame_row + (
                240 if (page == 0 if address == READ_FRAME else page != 0) else 0
            )
            if rect != (0, y, 320, 1):
                raise ValueError(f"results framebuffer rectangle differs: {rect}")
            if address == READ_FRAME:
                pixels = self.frame[self.frame_row]
                put(self, args[1], pixels)
                colors = struct.unpack("<320H", pixels)
                gray = [
                    max(c & 31, (c >> 5) & 31, (c >> 10) & 31) // 2 * 0x421
                    for c in colors
                ]
                self.expected_row = struct.pack("<320H", *gray)
            else:
                if get(self, args[1], 640) != self.expected_row:
                    raise ValueError("results grayscale pixels differ")
                self.rows.append((rect, hashlib.sha256(self.expected_row).hexdigest()))
                self.frame_row += 1
        else:
            name, count = FULL_BOUNDARIES[address]
            event = (name, *args[:count])
            if name == "file":
                event = (name, get(self, args[0], 80).split(b"\0", 1)[0])
                result = FILES[self.file_index]
                self.file_index += 1
            elif name in ("background", "sprite"):
                event = (name, get(self, args[0], 28))
                if name == "background":
                    result = BACKGROUND
                else:
                    result = (NUMBER_SPRITE, RANK)[self.sprite_index]
                    self.sprite_index += 1
            elif name in ("draw_background", "draw_sprite"):
                event = (name, args[0], short(args[1]), get(self, args[0], 36))
            elif name in ("upload", "clear"):
                rect = read(self, args[0], "<4h")
                payload = (
                    get(self, args[1], rect[2] * rect[3] * 2)
                    if name == "upload"
                    else args[1:4]
                )
                event = (name, rect, payload)
            elif name == "pad":
                if not self.inputs:
                    raise ValueError("results input sequence exhausted")
                result = self.inputs.pop(0) & 0xFFFFFFFF
                event = (name, result)
            self.events.append(event)
            if name == "draw_sprite":
                index = sum(event[0] == "draw_sprite" for event in self.events) - 1
                for at, changed in self.draw_changes.get(index, ()):
                    put(self, at, changed)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def check_full_case(
    machines, row, mode, page, choice, frame, inputs=None, prior=None, draw_changes=None
):
    expected, slot = prepare(machines, row)
    memory = owned(
        (),
        (
            (NUMBER_SPRITE - 8, 0x240),
            (LOADED_IMAGE - 8, 80),
            (PAGE - 8, 36),
            (NUMBER_POINTER - 8, 20),
            (WORK - 8, 20),
            (0x8008E4D8 - 8, 24),
            (0x80084B2C, 4096),
            (STARTS, 66),
        ),
    )
    expected.update(memory)
    half(expected, PAGE, page)
    half(expected, 0x8008E4DC, 0)
    word(expected, OT, OT_BASE + page * 20)
    word(expected, PACKETS, PACKET_BASE + page * 0x14000)
    word(expected, WORK, PACKET_BASE + page * 0x14000)
    for hero in range(3):
        for i in range(11):
            at = row["sequence"] if i == row["mission"] else 32 + i
            half(expected, STARTS + hero * 22 + i * 2, at)
            half(expected, 0x80084B2C + at * 16, 0x40)
    patch(expected, NUMBER_SPRITE, sprite_bytes(0, 640, 96, 5, 12, 640, 480, 0x7E))
    patch(expected, RANK, sprite_bytes(0, 640, 96, 5, 196, 640, 480, 0x7E))
    patch(
        expected,
        BACKGROUND,
        struct.pack(
            "<I6h4BI4hi",
            0x08000000,
            0,
            0,
            20,
            32,
            0,
            0,
            128,
            128,
            128,
            0x7E,
            0x80130300,
            10,
            16,
            4096,
            4096,
            0,
        ),
    )
    for at, height in zip(FILES, (32, 144, 196)):
        blob = make_tim(0, list(range(16)), height)
        expected.update(owned((), ((at - 8, len(blob) + 16),)))
        patch(expected, at, blob)
    for machine in machines:
        for address, data in expected.items():
            put(machine, address, bytes(data))
        machine.events, machine.rows = [], []
        machine.draw_changes = draw_changes or {}
        machine.file_index = machine.sprite_index = machine.frame_row = 0
        machine.frame, machine.inputs = (
            frame,
            list(inputs if inputs is not None else [0, choice]),
        )
    if short(mode) == 0:
        apply_record(expected, row, slot)
        patch(expected, SAVE + 0x7BE, b"\x80")
        half(expected, PAGE, 1 - page)
        word(expected, OT, OT_BASE + (1 - page) * 20)
        word(expected, PACKETS, PACKET_BASE + (1 - page) * 0x14000)
        word(expected, WORK, PACKET_BASE + (1 - page) * 0x14000)
        word(expected, NUMBER_POINTER, NUMBER_SPRITE)
        patch(expected, 0x8008E4D8, bytes(3))
        word(expected, BACKGROUND, 0x58000000)
        patch(expected, BACKGROUND + 16, bytes((64, 64, 64)))
        for at in FILES[:2]:
            half(expected, at + 20 + 30, 0x800F)
        for i in range(1, 16):
            half(expected, FILES[2] + 20 + i * 2, i | 0x8000)
        patch(
            expected,
            LOADED_IMAGE,
            struct.pack(
                "<IhhHHIhhHHI",
                0,
                640,
                96,
                5,
                196,
                FILES[2] + 64,
                640,
                480,
                16,
                1,
                FILES[2] + 20,
            ),
        )
        word(expected, NUMBER_SPRITE, 0x50000000)
        # Last total-score string has minimum width four; sprite X is advanced
        # for every character, including spaces, and its original V is restored.
        length = len(f"{row['expected']['score']:4d}")
        half(expected, NUMBER_SPRITE + 4, 105 + 8 * length)
        half(expected, NUMBER_SPRITE + 6, 60)
        half(expected, RANK + 4, 46)
        half(expected, RANK + 6, 60)
        half(expected, RANK + 10, 28)
        half(expected, RANK + 26, 14)
        patch(expected, RANK + 15, bytes(((96 + 28 * row["expected"]["rank"]) & 255,)))
    result = {8: -1, 0x4000: -2, 9: -3, 0x2000: 0}[choice] if short(mode) == 0 else 0
    traces = []
    for machine in machines:
        if prior is None:
            actual = machine.checked_call(RUN, mode)
        else:
            machine.cpu.reg_write(mips.UC_MIPS_REG_S7, prior)
            actual = machine.call(RUN, mode)
            if (
                machine.cpu.reg_read(mips.UC_MIPS_REG_S7) != prior
                or machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
                or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != 0x8008E464
            ):
                raise ValueError(
                    "results initial-input case did not restore its caller state"
                )
        if actual != result or machine.frame_row != 240:
            raise ValueError(
                f"results return/row count differs: {actual}, {machine.frame_row}"
            )
        traces.append((machine.events, machine.rows, machine.random))
    verify(machines, expected)
    if any(trace != traces[0] for trace in traces[1:]):
        raise ValueError("results complete call/packet/resource order differs")


def full_checks(original, rebuilt, rows):
    code = compile_fixture(
        ROOT / "nonmatching/game.exe/mission_results.c", FULL_CODE, GP
    )
    number = compile_fixture(
        ROOT / "src/game.exe/result_number.c",
        NUMBER_CODE,
        ["ResultNumberSprite"],
    )
    machines = [
        ResultsMachine(original),
        ResultsMachine(rebuilt),
        ResultsMachine(rebuilt, code, number),
    ]
    frame = [
        struct.pack("<320H", *((y * 320 * 43 + x * 43) & 65535 for x in range(320)))
        for y in range(240)
    ]
    count = 0
    for page in (0, 1):
        for mode in (-32768, -1, 1, 32767):
            check_full_case(machines, rows[0], mode, page, 0x2000, frame)
            count += 1
        for index, choice in enumerate((8, 0x4000, 9, 0x2000)):
            check_full_case(machines, rows[index], 0, page, choice, frame)
            count += 1
        check_full_case(machines, rows[1], 0, page, 8, frame, inputs=[8, 0, 8])
        check_full_case(machines, rows[1], 0, page, 8, frame, inputs=[8], prior=0)
        count += 2
        # The first prior-input test uses the entire incoming S7 word. Later
        # polls replace it with the signed-short result of ReadPadPorts.
        for prior in (0x10000, 0x80000000, 0xFFFF0000, 0x12340000):
            check_full_case(
                machines,
                rows[1],
                0,
                page,
                8,
                frame,
                inputs=[8, 0, 0x10008],
                prior=prior,
            )
            count += 1
    print(
        f"Result numbers: {number_checks(machines)} glyph/coordinate/live-pointer cases pass",
        flush=True,
    )
    return count


def number_checks(machines):
    text_at, other = 0x80150000, NUMBER_SPRITE + 0x80
    count = 0
    cases = [
        (text, height, x, y, False)
        for text in (b"", b" -0123456789+ ", bytes(range(1, 256)), b"3\0+5")
        for height, x, y in (
            (0, -32768, 32767),
            (1, 32767, -32768),
            (31, -1, 0),
            (256, 0, 1),
            (65535, 0x12345678, -65537),
        )
    ]
    cases += [(b"12+ ", 12, 123, -17, True), (b" 12", 65535, 32767, 0, True)]
    for text, height, x, y, mutation in cases:
        expected = owned(
            (),
            (
                (NUMBER_SPRITE - 8, 0x100),
                (NUMBER_POINTER - 8, 20),
                (text_at - 8, len(text) + 17),
            ),
        )
        word(expected, NUMBER_POINTER, NUMBER_SPRITE)
        for at, h, v in ((NUMBER_SPRITE, height, 241), (other, 19, 34)):
            patch(expected, at, sprite_bytes(0, 640, v, 5, h, 640, 480, 0x7E))
        half(expected, other + 4, 313)
        patch(expected, text_at, text + b"\0")
        changes = (
            {0: ((NUMBER_POINTER, struct.pack("<I", other)), (text_at + 2, b"-"))}
            if mutation
            else {}
        )
        for machine in machines:
            for at, data in expected.items():
                put(machine, at, bytes(data))
            machine.draw_changes, machine.events = changes, []
        half(expected, NUMBER_SPRITE + 4, x)
        half(expected, NUMBER_SPRITE + 6, y)
        events = [("number", text.split(b"\0", 1)[0][:64], short(x), short(y))]
        at, emitted = text_at, 0
        while (character := peek(expected, at, 1)[0]) != 0:
            sprite = struct.unpack("<I", peek(expected, NUMBER_POINTER, 4))[0]
            if character != 32:
                digit = (
                    10 if character == 43 else 11 if character == 45 else character - 48
                )
                h = struct.unpack("<H", peek(expected, sprite + 10, 2))[0]
                patch(expected, sprite + 15, bytes(((241 + h * digit) & 255,)))
                events.append(("draw_sprite", sprite, 0, peek(expected, sprite, 36)))
                for target, changed in changes.get(emitted, ()):
                    patch(expected, target, changed)
                emitted += 1
            sprite = struct.unpack("<I", peek(expected, NUMBER_POINTER, 4))[0]
            position = struct.unpack("<h", peek(expected, sprite + 4, 2))[0]
            half(expected, sprite + 4, position + 8)
            at += 1
        sprite = struct.unpack("<I", peek(expected, NUMBER_POINTER, 4))[0]
        patch(expected, sprite + 15, b"\xf1")
        for machine in machines:
            machine.checked_call(NUMBER, text_at, x, y)
            if machine.events != events:
                raise ValueError(
                    "result number glyph/order/live-pointer behavior differs"
                )
        verify(machines, expected)
        count += 1
    return count


if __name__ == "__main__":
    main()
