#!/usr/bin/env python3
"""Replay the existing JP equipment oracle through the complete selector.

Uses the existing MIPS/returning-ABI fixture. Pointer-bundle relocation/free
dispatch and memset execute; files, image/sprite/background acquisition and
presentation, audio and controller reads are supplied boundaries. Saved CPU
records and bounded owned cases do not establish rendered output or ordinary play.
"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import SAVED, ThinkingMachine
from check_effect_pool import patch, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_map_models import owned
from check_mission_scenario import LOAD
from check_sprite_spawns import half

RUN, CODE, RODATA = 0x800D0C90, 0x800F0000, 0x800F4000
SAVE, CHARACTER, MAP, ICONS = 0x80010000, 0x8008E9BE, 0x8008E9C2, 0x800C6450
BUNDLE, IMAGE, BACKGROUND = 0x80110040, 0x80111040, 0x80111240
SPRITES = tuple(0x80112040 + index * 0x100 for index in range(5))
STACK, FRAME = 0x801FF000, 0x801FEF00
MEMSET, RELOCATE, FREE_BUNDLE = 0x8007FA10, 0x80015B24, 0x80015B8C
BOUNDARIES = {
    0x80014F24: ("file", 1),
    0x800143E8: ("release", 1),
    0x80017600: ("tim", 1),
    0x8001798C: ("background", 1),
    0x80017848: ("sprite", 1),
    0x80015D38: ("pad", 0),
    0x80016290: ("input", 2),
    0x80016A14: ("sound", 2),
    0x80017944: ("draw_sprite", 2),
    0x800D1B24: ("description", 2),
    0x800D1F20: ("draw_description", 2),
    0x800620DC: ("number", 4),
    0x80017CB0: ("draw_background", 2),
    0x8003BA58: ("fade", 4),
    0x80017280: ("present", 1),
    0x80017CD8: ("free_background", 1),
    0x8001796C: ("free_sprite", 1),
    0x8006C740: ("clear", 4),
    0x8006C5BC: ("sync", 1),
}


class EquipmentMachine(ThinkingMachine):
    def __init__(self, image, module, code=None):
        super().__init__(image)
        put(self, LOAD, module)
        self.source = code is not None
        if code is not None:
            put(self, CODE, code)
        for entry in BOUNDARIES:
            put(self, entry, bytes.fromhex("0800e00300000000"))
        for entry in (RUN, MEMSET, RELOCATE, FREE_BUNDLE, *BOUNDARIES):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )
        self.reset(())

    def reset(self, inputs, changes=None):
        self.inputs, self.changes = inputs, changes or {}
        self.events, self.frames, self.sounds = [], [], []
        self.counts = Counter()
        self.tick, self.sprite = -1, 0

    def call(self, address, *args, instruction_limit=4000000):
        return super().call(address, *args, instruction_limit=instruction_limit)

    def invoke(self, previous):
        saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
        saved[-1] = previous & 0xFFFFFFFF
        for register, value in zip(SAVED, saved):
            self.cpu.reg_write(register, value)
        result = self.call(RUN)
        if (
            self.cpu.reg_read(mips.UC_MIPS_REG_SP) != STACK
            or self.cpu.reg_read(mips.UC_MIPS_REG_GP) != 0x8008E464
            or [self.cpu.reg_read(register) for register in SAVED] != saved
        ):
            raise ValueError("equipment selector changed returning ABI")
        return result

    def snapshot(self):
        if self.cpu.reg_read(mips.UC_MIPS_REG_SP) != FRAME:
            raise ValueError("equipment snapshot requires the reviewed 256-byte frame")
        slots = [
            dict(
                zip(
                    ("item", "count"),
                    struct.unpack("<2h", get(self, FRAME + 40 + i * 4, 4)),
                )
            )
            for i in range(6)
        ]
        hero = struct.unpack("<h", get(self, CHARACTER, 2))[0]
        return {
            "selected": signed(self.cpu.reg_read(mips.UC_MIPS_REG_S5)),
            "description": short(self.cpu.reg_read(mips.UC_MIPS_REG_S7)),
            "remaining": struct.unpack("<h", get(self, FRAME + 184, 2))[0],
            "slots": [slot for slot in slots if slot["count"]],
            "stock": list(get(self, SAVE + 24 + hero * 30, 21)),
            "fade": signed(self.cpu.reg_read(mips.UC_MIPS_REG_S6)),
            "sounds": self.sounds[:],
        }

    def boundary(self, cpu, address, size, data):
        if address == RUN:
            if self.source:
                cpu.reg_write(mips.UC_MIPS_REG_PC, CODE)
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        result = 0
        if address == MEMSET:
            event = ("memset", *args[:3])
        elif address in (RELOCATE, FREE_BUNDLE):
            event = ("relocate" if address == RELOCATE else "free_bundle", args[0])
        else:
            name, count = BOUNDARIES[address]
            event = (name, *args[:count])
            if name == "file":
                event = (name, get(self, args[0], 80).split(b"\0", 1)[0])
                result = BUNDLE
            elif name == "tim":
                result = IMAGE
            elif name == "background":
                result = BACKGROUND
            elif name == "sprite":
                result = SPRITES[self.sprite]
                self.sprite += 1
            elif name == "pad":
                self.tick += 1
                self.sounds.clear()
            elif name == "input":
                if not 0 <= self.tick < len(self.inputs):
                    raise ValueError(
                        f"equipment input sequence exhausted at tick {self.tick}"
                    )
                result = short(self.inputs[self.tick])
                event = (name, short(args[1]), result)
            elif name == "sound":
                self.sounds.append(args[0])
            elif name == "draw_sprite":
                event = (name, args[0], short(args[1]), get(self, args[0], 36))
            elif name == "draw_background":
                event = (name, args[0], short(args[1]), get(self, args[0], 40))
            elif name == "description":
                event = (name, args[0], short(args[1]))
            elif name == "draw_description":
                event = (name, *map(short, args[:2]))
            elif name == "number":
                event = (
                    name,
                    signed(args[0]),
                    short(args[1]),
                    short(args[2]),
                    signed(args[3]),
                )
            elif name == "clear":
                event = (name, get(self, args[0], 8), *args[1:])
            elif name == "fade":
                event = (name, *map(short, args[:3]), signed(args[3]))
                if short(args[0]) == 240:
                    self.frames.append(self.snapshot())
            elif name == "present":
                self.frames.append(self.snapshot())
        self.events.append(event)
        index = self.counts[event[0]]
        self.counts[event[0]] += 1
        for at, contents in self.changes.get((event[0], index), ()):
            put(self, at, contents)
        if address in BOUNDARIES:
            for register in (
                *range(mips.UC_MIPS_REG_A0, mips.UC_MIPS_REG_T7 + 1),
                mips.UC_MIPS_REG_T8,
                mips.UC_MIPS_REG_T9,
                mips.UC_MIPS_REG_V1,
            ):
                cpu.reg_write(register, 0xBADC0000 + register)
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)


def initial(module, record, hero=0, dimensions=(128, 200), equipment_flags=0):
    state = owned(
        (),
        (
            (SAVE - 8, 0x850),
            (CHARACTER - 8, 32),
            (ICONS - 8, 21 * 36 + 16),
            (BUNDLE - 8, 0x300),
            (IMAGE - 8, 48),
            (BACKGROUND - 8, 56),
            *((address - 8, 52) for address in SPRITES),
        ),
    )
    state[LOAD] = bytearray(module[: 0x800D0C60 - LOAD])
    state[0x800D2F68] = bytearray(module[0x800D2F68 - LOAD :])
    half(state, CHARACTER, hero)
    half(state, MAP, record["map"])
    patch(state, SAVE + 8, bytes((4 if record["double"] else 0,)))
    patch(state, SAVE + 24 + hero * 30, bytes(record["stock"]) + b"\xff" * 9)
    patch(state, SAVE + 0x7BE, bytes((equipment_flags,)))
    patch(state, SAVE + 0x7C0, bytes(30))
    word(state, BUNDLE, 7)
    for index in range(7):
        word(state, BUNDLE + 4 + index * 4, 0x100 + index * 0x40 - 4)
    for address in SPRITES:
        patch(state, address, bytes(36))
        patch(state, address + 8, struct.pack("<2H", *dimensions))
        patch(state, address + 24, struct.pack("<2h", 64, 100))
    patch(state, ICONS, bytes(21 * 36))
    return state


def run_case(
    machines, state, record, *, hero=0, previous=0, history=None, changes=None
):
    results, outputs = [], []
    for machine in machines:
        machine.reset(record["inputs"], changes)
        for at, data in state.items():
            put(machine, at, bytes(data))
        put(machine, STACK - 4096, bytes(4096))
        if history is not None:
            put(machine, FRAME + 64, struct.pack("<32h", *history))
        try:
            cancelled = machine.invoke(previous)
        except unicorn.UcError as error:
            pc = machine.cpu.reg_read(mips.UC_MIPS_REG_PC)
            raise ValueError(
                f"equipment CPU fault at {pc:#x}, source={machine.source}, map={record['map']}, tick={machine.tick}"
            ) from error
        result = {
            "inventory": list(get(machine, SAVE + 0x7C0, 21)),
            "stock": list(get(machine, SAVE + 24 + hero * 30, 21)),
            "alternate": bool(get(machine, SAVE + 0x7BE, 1)[0] & 2),
            "cancel": cancelled != 0,
        }
        if "result" in record and result != record["result"]:
            raise ValueError(
                f"equipment result differs: {result!r} != {record['result']!r}"
            )
        if "states" in record and machine.frames != record["states"]:
            for index, (actual, expected) in enumerate(
                zip(machine.frames, record["states"])
            ):
                if actual != expected:
                    raise ValueError(
                        f"equipment frame {index} differs: {actual!r} != {expected!r}"
                    )
            raise ValueError("equipment frame count differs")
        results.append((result, machine.frames[:], machine.events[:]))
        outputs.append({at: get(machine, at, len(data)) for at, data in state.items()})
    if not all(result == results[0] for result in results[1:]):
        raise ValueError("equipment helper order, presentation or frame state differs")
    if not all(output == outputs[0] for output in outputs[1:]):
        raise ValueError("equipment complete guarded buffers differ")
    return results[0], outputs[0]


def check():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--private", type=Path, help="existing tenchu2-campaign-20261108 directory"
    )
    args = parser.parse_args()
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = [], []
    for target in ("game.exe", "game/datamng.bin"):
        spec = specs[target]
        source = (ROOT / spec["path"]).read_bytes()
        result = (ROOT / ".build" / target / "image.bin").read_bytes()
        if hashlib.sha256(source).hexdigest() != spec["sha256"] or result != source:
            raise ValueError(f"run exact {target} build before equipment checks")
        original.append(source)
        rebuilt.append(result)
    code = compile_fixture(
        ROOT / "nonmatching/game/datamng.bin/equipment_select.c",
        CODE,
        target="game/datamng.bin",
        rodata_address=RODATA,
    )
    machines = [
        EquipmentMachine(*original),
        EquipmentMachine(*rebuilt),
        EquipmentMachine(*original, code),
    ]
    count = 0
    for hero in range(3):
        for map_id in (0, 1, 2, 65535):
            for finish in (8, 9):
                record = {
                    "map": map_id,
                    "double": False,
                    "stock": [99] * 21,
                    "inputs": [0] * 32 + [0x2000, 0, finish] + [0] * 35,
                }
                inventory, stock = [0] * 21, [99] * 21
                inventory[0] = 1
                if map_id == 1:
                    inventory[1], inventory[4] = 1, 5
                elif map_id not in (0, 1):
                    if finish == 8:
                        inventory[1], stock[1] = 1, 98
                    else:
                        inventory = [0] * 21
                        stock[0] += 1
                record["result"] = {
                    "inventory": inventory,
                    "stock": stock,
                    "alternate": False,
                    "cancel": map_id not in (0, 1) and finish == 9,
                }
                run_case(
                    machines, initial(original[1], record, hero), record, hero=hero
                )
                count += 1
    print(
        f"Equipment selection: {count} character/map/confirm/cancel owned cases pass",
        flush=True,
    )
    count = 0
    for address, length in ((0x800D8D34, 17), (0x800D8D58, 7)):
        command = struct.unpack_from("<" + "h" * length, original[1], address - LOAD)
        for previous in (command[0], command[0] ^ 1, command[0] | 65536, -1):
            stock = ([0, 98, 99, 255] * 6)[:21]
            record = {
                "map": 2,
                "double": False,
                "stock": stock,
                "inputs": [command[0]] + [0] * 31 + [8] + [0] * 35,
            }
            expected = stock[:]
            if previous != command[0]:
                expected = (
                    [0 if count == 255 else count for count in expected]
                    if length == 17
                    else [
                        min(count + 1, 99) if count < 99 else count
                        for count in expected
                    ]
                )
            record["result"] = {
                "inventory": [1] + [0] * 20,
                "stock": expected,
                "alternate": False,
                "cancel": False,
            }
            history = list(command[1:]) + [0] * (33 - length)
            run_case(
                machines,
                initial(original[1], record),
                record,
                previous=previous,
                history=history,
            )
            count += 1
    print(
        f"Equipment selection: {count} retained input-register/history cheat cases pass",
        flush=True,
    )
    record = {
        "map": 2,
        "double": True,
        "stock": [99] * 21,
        "inputs": [0] * 32 + [0x2000, 0, 8] + [0] * 35,
    }
    count = 0
    for dimensions in ((0, 0), (1, 9), (65535, 65535), (257, 101)):
        for flags in (0, 2, 0xA5, 0xFF):
            state = initial(
                original[1], record, dimensions=dimensions, equipment_flags=flags
            )
            for at in SPRITES[2:]:
                word(state, at + 32, 0x7FFFFFFF)
            run_case(machines, state, record)
            count += 1
    changes = (
        {("sound", 0): [(CHARACTER, struct.pack("<h", 1))]},
        {("input", 32): [(MAP, struct.pack("<h", 0))]},
        {("draw_sprite", 1): [(SPRITES[1] + 10, struct.pack("<H", 65535))]},
        {("release", 0): [(SAVE + 0x7C0, bytes([0xA5]) * 30)]},
        {("free_background", 0): [(SAVE + 0x7BE, b"\xff")]},
    )
    for mutation in changes:
        run_case(machines, initial(original[1], record), record, changes=mutation)
    print(
        f"Equipment selection: {count} sprite/flag/wrapped-rotation cases and {len(changes)} live helper mutations pass",
        flush=True,
    )
    if args.private:
        records = [
            json.loads(line)
            for line in (args.private / "jp-equipment-oracle.jsonl")
            .read_text()
            .splitlines()
            if line
        ]
        total = 0
        for index, record in enumerate(records):
            hero = index % 3
            run_case(machines, initial(original[1], record, hero), record, hero=hero)
            total += len(record["states"])
        print(
            f"Equipment selection: all {len(records)} existing JP traces / {total} recorded updates pass retail/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    check()
