#!/usr/bin/env python3
"""Check complete area preparation and the existing campaign-entry records.

SDK formatting, TIM parsing and clearing execute. Title I/O, background lifecycle,
GPU calls, master volume and results remain observed, mutable boundaries.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_campaign import (
    Boundaries,
    CampaignMachine,
    CHARACTER,
    CURRENT,
    MAP,
    PREVIOUS_CHARACTER,
    PREVIOUS_MAP,
    STARTS,
    TABLE,
    record,
    setup as campaign_setup,
)
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_graphics import get, make_tim, put
from check_map_models import owned
from check_map_objects import number
from check_sprite_spawns import half
from check_water_effects import peek

PREPARE, CODE = 0x800646BC, 0x801A0000
STATS_POINTER, STATS, OTHER_STATS = 0x8008E46C, 0x801E0000, 0x801E0100
CARRY, TITLES = 0x800107BE, 0x80085BE4
PAGE, OT, PACKETS = 0x8008EA94, 0x8008EA9C, 0x8008EAA0
OT_BASE, PACKET_BASE = 0x800945E0, 0x800986A8
DATA, BG, IMAGE = 0x801D0000, 0x801D1000, 0x800945C0
FORMAT, DIRECTORY = 0x8001327C, 0x80013138
CALLS = {
    0x8001674C: ("volume", 1),
    0x8006343C: ("results", 1),
    0x8007FA10: ("clear", 3),
    0x80080710: ("format", 4),
    0x800152D0: ("begin", 1),
    0x80015394: ("poll", 0),
    0x80073DD0: ("tim", 2),
    0x80017600: ("load_tim", 1),
    0x8001798C: ("background", 1),
    0x80017CB0: ("draw_background", 2),
    0x80073970: ("draw_ot", 1),
    0x80017CD8: ("free_background", 1),
    0x800143E8: ("free", 1),
    0x8006C5BC: ("sync", 1),
    0x80072E40: ("swap", 0),
    0x80073F90: ("work", 1),
    0x800739A0: ("clear_ot", 3),
}
GP = ("CurrentSequence", "CurrentCharacter", "CurrentMap", "PreviousMissionArea")


class PrepareMachine(ThinkingMachine, Boundaries):
    read, write = CampaignMachine.read, CampaignMachine.write

    def __init__(self, image, code=None):
        super().__init__(image)
        self.code = code
        if code:
            put(self, CODE, code)
        for at in (PREPARE, *CALLS):
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def observe(self, cpu, address, size, data):
        if address == PREPARE:
            if self.code:
                cpu.reg_write(mips.UC_MIPS_REG_PC, CODE)
            return
        name, count = CALLS[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        if name == "format":
            args = args[1:]
        elif name == "begin":
            args = (get(self, args[0], 80).split(b"\0", 1)[0],)
        elif name == "tim":
            args = args[:1]
        elif name == "load_tim":
            args = (*args, get(self, args[0] + 20, 32))
        elif name == "draw_background":
            args = (*args, get(self, args[0], 36))
        result = self.boundary(name, *args)
        if name in ("format", "tim", "clear"):
            return
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedPreparation(Boundaries):
    def __init__(self, state):
        self.state = state

    def read(self, at, fmt="<h"):
        return number(self.state, at, fmt)

    def write(self, at, data):
        patch(self.state, at, data)

    def prepare(self):
        self.boundary("volume", 0)
        if self.read(TABLE + self.read(CURRENT) * 16, "<H") & 15 not in (3, 4):
            self.boundary("results", 0xFFFFFFFF)
            if self.read(PREVIOUS_MAP) != self.read(MAP) or self.read(
                PREVIOUS_CHARACTER
            ) != self.read(CHARACTER):
                sequence = self.read(CURRENT)
                row = STARTS + self.read(CHARACTER) * 22
                for _ in range(65536):
                    found = any(sequence == self.read(row + i * 2) for i in range(11))
                    sequence = short(sequence - 1)
                    if found:
                        break
                else:
                    raise ValueError("supplied mission-start scan does not terminate")
                for _ in range(65536):
                    if self.read(TABLE + sequence * 16, "<H") & 0xF0 == 0x30:
                        break
                    sequence = short(sequence + 1)
                else:
                    raise ValueError("supplied gameplay scan does not terminate")
                if sequence == self.read(CURRENT) or self.read(MAP) == 1:
                    stats = self.read(STATS_POINTER, "<I")
                    self.boundary("clear", stats, 0, 16)
                    patch(self.state, stats, bytes(16))
                    patch(self.state, CARRY, b"\x80")
                    for offset in (2, 32, 1):
                        patch(self.state, CARRY + offset, b"\0")
                row, map_id = TITLES + self.read(CHARACTER) * 24, self.read(MAP)
                found = next(
                    (i for i in range(12) if self.read(row + i * 2, "<B") == map_id),
                    None,
                )
                if found is not None:
                    title = self.read(row + found * 2 + 1, "<B")
                    self.boundary("format", FORMAT, DIRECTORY, title)
                    path = b"o:\\cdimage\\game\\image\\title\\%d.tim" % title
                    if short(self.boundary("begin", path)) > 0:
                        data = 0
                        while not data:
                            data = self.boundary("poll")
                        self.boundary("tim", data + 4)
                        half(self.state, data + 50, self.read(data + 50, "<H") | 0x8000)
                        image = self.boundary(
                            "load_tim", data, bytes(peek(self.state, data + 20, 32))
                        )
                        bg = self.boundary("background", image)
                        half(self.state, bg + 14, 16)
                        word(self.state, bg, self.read(bg, "<I") | 0x50000000)
                        self.boundary(
                            "draw_background", bg, 0, bytes(peek(self.state, bg, 36))
                        )
                        self.boundary("draw_ot", self.read(OT, "<I"))
                        self.boundary("free_background", bg)
                        self.boundary("free", data)
            self.boundary("sync", 0)
            self.boundary("swap")
            page = short(1 - self.read(PAGE))
            half(self.state, PAGE, page)
            packets = (PACKET_BASE + page * 0x14000) & 0xFFFFFFFF
            word(self.state, PACKETS, packets)
            self.boundary("work", packets)
            ot = (OT_BASE + self.read(PAGE) * 20) & 0xFFFFFFFF
            word(self.state, OT, ot)
            self.boundary("clear_ot", 0, 0, ot)
        half(self.state, PREVIOUS_MAP, self.read(MAP))
        half(self.state, PREVIOUS_CHARACTER, self.read(CHARACTER))


def setup(image, sequence=2, hero=0, map_id=3, previous=-1):
    state = campaign_setup(image, sequence=sequence, hero=hero)
    state.update(
        owned(
            (),
            (
                (STATS_POINTER - 8, 20),
                (STATS - 8, 32),
                (OTHER_STATS - 8, 32),
                (PAGE - 8, 36),
                (DATA - 8, 512),
                (BG - 8, 52),
            ),
        )
    )
    patch(state, TITLES, image[TITLES - 0x80011800 : TITLES + 72 - 0x80011800])
    word(state, STATS_POINTER, STATS)
    half(state, MAP, map_id)
    half(state, PREVIOUS_MAP, previous)
    half(state, PREVIOUS_CHARACTER, hero if previous != -1 else -1)
    half(state, PAGE, 0)
    word(state, OT, OT_BASE)
    patch(state, DATA, make_tim(0, list(range(16)), height=2))
    return state


def case(machines, state, begin=0, changes=None):
    config = dict(
        results={
            "begin": [begin],
            "poll": [0, 0, DATA],
            "load_tim": [IMAGE],
            "background": [BG],
        },
        changes=changes,
    )
    for machine in machines:
        machine.configure(**config)
        for at, data in state.items():
            put(machine, at, bytes(data))
    expected = ExpectedPreparation(state)
    expected.configure(**config)
    expected.prepare()
    for machine in machines:
        machine.checked_call(PREPARE)
        if machine.events != expected.events:
            raise ValueError(
                f"mission preparation call/state order differs: {machine.events} != {expected.events}"
            )
    verify(machines, state)


def synthetic(image, kind=1, sequence=2, **options):
    state = setup(image, sequence=sequence, **options)
    for i in range(6):
        record(state, i, 0x31 if i in (2, 4) else 0)
    record(state, sequence, 0x30 | kind)
    for hero in range(3):
        patch(state, STARTS + hero * 22, struct.pack("<11h", 1, *([-1] * 10)))
        patch(state, TITLES + hero * 24, bytes((3, 9)) * 12)
    return state


def owned_checks(machines, image):
    count = 0
    for kind, sequence, hero, previous in itertools.product(
        range(16), (2, 4), range(3), (-1, 3)
    ):
        case(machines, synthetic(image, kind, sequence, hero=hero, previous=previous))
        count += 1
    for page, begin, map_id in itertools.product(
        (-32768, -1, 0, 1, 2, 32767), (-32768, -1, 0, 1, 32767, 65536), (-1, 1, 3)
    ):
        state = synthetic(image, map_id=map_id, sequence=4)
        half(state, PAGE, page)
        case(machines, state, begin)
        count += 1
    # A gameplay record immediately before the matched start wins the forward scan.
    state = synthetic(image)
    record(state, 0, 0x31)
    case(machines, state)
    count += 1
    for index in (3, 11):
        state = synthetic(image)
        patch(state, TITLES, bytes((255, 0)) * 12)
        patch(state, TITLES + index * 2, bytes((3, 251)))
        if index == 3:
            patch(state, TITLES + 20, bytes((3, 128)))
        case(machines, state, 1)
        count += 1
    for event, writes in (
        (("volume", 0), [(TABLE + 32, struct.pack("<H", 0x33))]),
        (("results", 0), [(PREVIOUS_MAP, struct.pack("<2h", 3, 0))]),
        (
            ("clear", 0),
            [
                (STATS_POINTER, struct.pack("<I", OTHER_STATS)),
                (MAP, struct.pack("<h", 1)),
            ],
        ),
        (
            ("draw_background", 0),
            [
                (OT, struct.pack("<I", OT_BASE + 20)),
                (BG, struct.pack("<I", 0x81234567)),
            ],
        ),
        (("swap", 0), [(PAGE, struct.pack("<h", 32767))]),
        (("work", 0), [(PAGE, struct.pack("<h", -1))]),
        (
            ("clear_ot", 0),
            [(MAP, struct.pack("<h", 7)), (CHARACTER, struct.pack("<h", 2))],
        ),
    ):
        case(machines, synthetic(image), 1, {event: writes})
        count += 1
    return count


def replay(machines, image, private):
    count = 0
    for line in (private / "jp-campaign-entry-oracle.jsonl").read_text().splitlines():
        saved = json.loads(line)
        resource = struct.unpack_from(
            "<h", image, TABLE + saved["sequence"] * 16 + 2 - 0x80011800
        )[0]
        state = setup(
            image,
            saved["sequence"],
            saved["hero"],
            resource,
            saved["previous"] if saved["previous"] is not None else -1,
        )
        patch(state, STATS, struct.pack("<10Bhi", *saved["summary"]))
        patch(state, CARRY, bytes(saved["carry"]))
        case(machines, state)
        actual = dict(
            summary=list(struct.unpack("<10Bhi", peek(state, STATS, 16))),
            carry=list(peek(state, CARRY, 35)),
            previous=number(state, PREVIOUS_MAP, "<h"),
        )
        if actual != saved["expected"]:
            raise ValueError(f"saved campaign entry differs at {count}")
        count += 1
    if count != 336:
        raise ValueError(f"incomplete campaign entry records: {count}")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError(
            "run the exact GAME.EXE build before mission preparation checks"
        )
    code = compile_fixture(ROOT / "nonmatching/game.exe/mission_prepare.c", CODE, GP)
    machines = [
        PrepareMachine(original),
        PrepareMachine(rebuilt),
        PrepareMachine(rebuilt, code),
    ]
    count = owned_checks(machines, original)
    print(
        f"Mission preparation: {count} owned cases pass retail/rebuilt/independent draft, full guarded state, boundary order and ABI",
        flush=True,
    )
    if args.private:
        count = replay(machines, original, args.private)
        print(f"Mission preparation: all {count} saved JP entry records pass")


if __name__ == "__main__":
    main()
