#!/usr/bin/env python3
"""Execute complete options, difficulty, sound-mode and button-prompt controls.

Retail, rebuilt and independent C use actual cache/layout/slice/fade helpers.
The three owned layouts relocate and original accesses fail. Input, allocation,
RNG replies, font/audio transport, draw submission and five unrecovered option
screens are supplied. These are CPU fixtures, not rendered or ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import random
import re
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_fixture
from check_geometry import ROOT, SOURCE_ARENA, Machine, memory_address, short
from check_menu_title import SAVED, STACK, TitleMachine

CODE, RODATA, DATA = SOURCE_ARENA, SOURCE_ARENA + 0x8000, SOURCE_ARENA + 0x9000
BUNDLE, TIM, IMAGE = 0x801A0000, 0x801A1000, 0x801A5000
SPRITES, BACKGROUND, BUTTONS = 0x801A6000, 0x801AA000, 0x801AB000
FONT, LARGE_FONT = 0x801AC000, 0x801AD000
PACKETS, ORDERING, TAG = 0x801B0000, 0x801B8000, 0x801B8100
LAYOUTS = {
    "OptionsImageLayout": 240,
    "DifficultyImageLayout": 80,
    "SoundModeImageLayout": 70,
}
OWNED = (
    "RunOptionsMenu RunDifficultyMenu RunSoundModeMenu DrawMenuButtonPrompts "
    "SetMenuImageArchive DrawMenuImageLayout GetMenuSprite "
    "SliceMenuSpriteHorizontal SliceMenuSpriteVertical GetMenuBackground ClearMenuScreen"
).split()
SCREENS = (
    "RunRecordsMenu RunDifficultyMenu RunSoundModeMenu RunVolumeMenu "
    "RunControlTypeMenu RunVibrationMenu RunSaveOptionsMenu"
).split()
SUPPLIED = {name: 0 for name in SCREENS if name not in OWNED}
SUPPLIED.update(
    ReadPadPorts=0,
    PresentFrame=1,
    LoadFile=1,
    RelocatePointerBundle=1,
    FreePointerBundle=1,
    LoadTimImage=1,
    CreateSprite=1,
    FreeSprite=1,
    CreateBackground=1,
    FreeBackground=1,
    DrawSprite=2,
    DrawBackground=2,
    vfree=1,
    SelectMenuFont=1,
    LoadXaArchive=2,
    PlayXaTrack=1,
    StopXaTrack=0,
    VSync=1,
    PlaySoundEffect=2,
    rand=0,
    GsGetWorkBase=0,
    GsSetWorkBase=1,
)


def source_pack():
    units = json.loads((ROOT / "config/units.json").read_text())["menu.exe"]
    selected = [u for u in units if set(u["functions"]) & set(OWNED)]
    selected += [
        u
        for u in units
        if u["source"]
        in {
            "src/menu.exe/options_layout.c",
            "src/menu.exe/difficulty_layout.c",
            "src/menu.exe/sound_mode_layout.c",
        }
    ]
    sources = [
        "nonmatching/menu.exe/options.c",
        "nonmatching/menu.exe/button_prompts.c",
    ]
    sources += [u["source"] for u in selected]
    wrapper = ROOT / ".build/fixtures/menu_options_source.c"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text("".join(f'#include "../../{p}"\n' for p in sources))
    gp = {n for u in selected for n in u.get("gp_externs", ())}
    gp.update(
        (
            "OptionsFontData",
            "OptionsLargeFontData",
            "MenuButtonSprite",
            "MenuButtonLabelSprite",
            "MenuButtonPromptY",
        )
    )
    code = compile_fixture(
        wrapper,
        CODE,
        sorted(gp),
        target="menu.exe",
        rodata_address=RODATA,
        data_address=DATA,
    )
    symbols = {
        name: int(at, 16) & 0xFFFFFFFF
        for at, _, name in (
            row.split()
            for row in subprocess.check_output(
                [PREFIX + "nm", "--defined-only", wrapper.with_suffix(".elf")],
                text=True,
            ).splitlines()
        )
    }
    assert all(CODE <= symbols[n] < RODATA for n in OWNED)
    assert len(code) == DATA - CODE + sum(LAYOUTS.values())
    return code, {n: symbols[n] for n in (*OWNED, *LAYOUTS)}


class OptionsMachine(TitleMachine):
    def __init__(self, image, spec, symbols, source=None):
        # Reuse menu memory/argument helpers, with a separate options fixture.
        Machine.__init__(self, image[:2048], gp=int(spec["gp"], 0))
        self.cpu.mem_write(int(spec["load"], 0) & 0x1FFFFF, image[2048:])
        self.symbols = dict(symbols)
        self.executed = Counter()
        if source:
            code, linked = source
            self.load_source(CODE, code)
            self.symbols.update(linked)
            for name, length in LAYOUTS.items():
                at = symbols[name]
                self.put(at, b"\xd3" * length)
                for alias in (at, memory_address(at)):
                    self.cpu.hook_add(
                        unicorn.UC_HOOK_MEM_READ | unicorn.UC_HOOK_MEM_WRITE,
                        self.reject_layout,
                        begin=alias,
                        end=alias + length - 1,
                    )
                    if name != "OptionsImageLayout":
                        self.cpu.hook_add(
                            unicorn.UC_HOOK_MEM_READ,
                            self.reject_layout,
                            begin=alias + 2550,
                            end=alias + 2570,
                        )
        self.initial_ram = bytes(self.cpu.mem_read(0, 0x200000))
        self.initial_layouts = {
            n: self.get(self.symbols[n], size) for n, size in LAYOUTS.items()
        }
        self.entries = {self.symbols[n]: n for n in (*OWNED, *SUPPLIED)}
        for at in self.entries:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)

    def reject_layout(self, *args):
        raise ValueError("independent options C accessed an original layout")

    def make_sprite(self, at, index):
        payload = bytearray(b"\x6d" * 36)
        widths = self.row.get("widths", (128, 48))
        width = widths[index & 1] if at >= BUTTONS else 128
        struct.pack_into("<IhhHH", payload, 0, 0x20000000, -17, 23, width, 168)
        payload[14:16] = bytes((249, 240))
        payload[20:23] = bytes((128, 128, 128))
        self.put(at, bytes(payload))

    def configure(self, row):
        self.cpu.mem_write(0, self.initial_ram)
        self.row, self.events, self.calls = row, [], Counter()
        self.pointer, self.tim_kind = PACKETS, 0
        for name, payload in self.initial_layouts.items():
            self.put(self.symbols[name], payload)
        self.put(0x8000FFF0, b"\xa7" * 16 + b"\x5a" * 0x828 + b"\x7a" * 16)
        self.write(0x80010009, row.get("difficulty", 1), "<B")
        self.write(0x8001000A, row.get("mono", 0), "<B")
        self.initial_save = self.get(0x8000FFF0, 0x848)
        for name in (
            "MenuPreviousInput",
            "MenuInput",
            "MenuSelection",
            "MenuFade",
            "MenuButtonSprite",
            "MenuButtonLabelSprite",
            "MenuBackground",
            "OptionsFontData",
            "OptionsLargeFontData",
        ):
            self.write(self.symbols[name], 0)
        self.write(self.symbols["MenuInput"], row.get("held", 0))
        self.write(self.symbols["MenuButtonPromptY"], 104, "<h")
        self.put(self.symbols["MenuImages"], bytes(48 * 28))
        self.put(self.symbols["MenuSprites"], bytes(48 * 4))
        self.put(SPRITES, b"\x6d" * (48 * 64))
        self.put(BACKGROUND, b"\x6d" * 36)
        self.put(PACKETS - 8, b"\x69" * 8 + b"\x5a" * 128 + b"\x96" * 8)
        self.write(ORDERING + 4, TAG)
        self.write(TAG, 0xA5FFFFFF)
        self.write(self.symbols["CurrentOrderingTable"], ORDERING)
        self.write(BUNDLE, 24 | 0x80000000)
        for i in range(48):
            self.write(BUNDLE + 4 + i * 4, TIM + i * 16)
        for index, name in enumerate(("MenuButtonSprite", "MenuButtonLabelSprite")):
            at = BUTTONS + index * 64
            self.make_sprite(at, index)
            if row.get("cached", 0) & (1 << index):
                self.write(self.symbols[name], BUTTONS if row.get("alias") else at)
        # Supplied neighboring rows expose unchecked lookup/narrowing for a
        # corrupt saved byte without claiming those rows as recovered data.
        for name in row.get("neighbor_rows", ()):
            for index in (255, 256):
                self.write(self.symbols[name] + index * 10 + 4, -1000 - index, "<h")

    def boundary(self, cpu, address, size, data):
        name = self.entries[address]
        index = self.calls[name]
        self.calls[name] += 1
        if name in OWNED:
            self.executed[name] += 1
            if name in SCREENS or name == "RunOptionsMenu":
                self.events.append((name, self.read(self.symbols["MenuSelection"])))
            elif name == "DrawMenuButtonPrompts":
                self.events.append((name, self.arguments(3)))
            elif name == "SetMenuImageArchive":
                self.events.append((name, self.arguments(1)))
            return

        args, result = self.arguments(SUPPLIED[name]), 0
        observed = args
        if name == "ReadPadPorts":
            pads = self.row.get("pads", [0])
            if index >= len(pads):
                raise ValueError(f"options did not leave its input trace: {self.row}")
            result = pads[index]
            observed = (result,)
        elif name == "rand":
            values = self.row.get("rng")
            result = (
                values[index % len(values)] if values else (index * 97 + 43) & 0x7FFF
            )
            observed = (result,)
        elif name in ("LoadFile", "LoadXaArchive"):
            path = self.get(args[0], 96).split(b"\0", 1)[0]
            observed = (path, *args[1:])
            if path.endswith(b"button.tim"):
                result = TIM - 32
            elif path.endswith(b"select.tim"):
                result = TIM - 16
            elif path.endswith(b"font.tim"):
                result = FONT
            elif path.endswith(b"dai.tim"):
                result = LARGE_FONT
            else:
                result = BUNDLE
        elif name == "RelocatePointerBundle":
            result = args[0]
        elif name == "LoadTimImage":
            self.tim_kind = (args[0] - TIM) // 16
            self.put(
                IMAGE,
                struct.pack(
                    "<IhhHHIhhHHI",
                    8,
                    64,
                    32,
                    128,
                    168,
                    TIM + self.tim_kind,
                    256,
                    480,
                    16,
                    1,
                    TIM + 128,
                ),
            )
            result = IMAGE
        elif name in ("CreateSprite", "CreateBackground"):
            if args[0] == IMAGE:
                item = self.tim_kind + 2
                result = BUTTONS + item * 64
            else:
                item = (args[0] - self.symbols["MenuImages"]) // 28
                result = SPRITES + item * 64 if name == "CreateSprite" else BACKGROUND
            self.make_sprite(result, item)
            observed = (item, self.get(args[0], 28))
        elif name in ("DrawSprite", "DrawBackground"):
            observed = (self.get(args[0], 36), args[1])
        elif name == "PlayXaTrack":
            self.write(self.symbols["XaPlaybackState"], 0, "<h")
            result = 1
        elif name == "VSync":
            if index >= self.row.get("xa_wait", 2):
                self.write(self.symbols["XaPlaybackState"], 4, "<h")
        elif name == "GsGetWorkBase":
            result = self.pointer
        elif name == "GsSetWorkBase":
            self.pointer = args[0]
        elif name == "PresentFrame":
            assert PACKETS <= self.pointer <= PACKETS + 128
            observed = (
                args,
                self.get(self.symbols["MenuPreviousInput"], 16),
                self.get(PACKETS, self.pointer - PACKETS),
                self.read(TAG),
            )
            self.pointer = PACKETS
            self.write(TAG, 0xA5FFFFFF)
        elif name in SCREENS:
            # Preserve the parent controller's responsibility for restoring its
            # retained choice and fade after another screen changes shared state.
            self.write(self.symbols["MenuSelection"], 0x1234)
            self.write(self.symbols["MenuFade"], -248, "<i")
            self.write(self.symbols["MenuInput"], 0x4000)
        self.events.append((name, observed))
        for key, payload in self.row.get("changes", {}).get((name, index), ()):
            self.put(self.symbols.get(key, key), payload)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def run(self, name, *args):
        values = [0x12340000 + i * 17 for i in range(len(SAVED))]
        for register, value in zip(SAVED, values):
            self.cpu.reg_write(register, value)
        self.call(self.symbols[name], *args, instruction_limit=20000000)
        assert self.cpu.reg_read(mips.UC_MIPS_REG_SP) == STACK
        assert self.cpu.reg_read(mips.UC_MIPS_REG_GP) == self.gp
        assert [self.cpu.reg_read(r) for r in SAVED] == values

    def state(self):
        s = self.symbols
        return (
            tuple(self.get(s[n], size) for n, size in LAYOUTS.items()),
            self.get(0x8000FFF0, 0x848),
            self.get(s["MenuPreviousInput"], 16),
            self.get(s["MenuButtonSprite"], 24),
            self.get(s["OptionsFontData"], 8),
            self.get(s["MenuImages"], 48 * 28),
            self.get(s["MenuSprites"], 48 * 4),
            self.get(s["MenuBackground"], 4),
            self.get(s["MenuHorizontalSlice"], 84),
            self.get(SPRITES, 48 * 64),
            self.get(BACKGROUND, 36),
            self.get(BUTTONS, 128),
            self.get(PACKETS - 8, 144),
            self.read(TAG),
        )


def compare(machines, name, row, args=()):
    results = []
    for machine in machines:
        machine.configure(row)
        machine.run(name, *args)
        results.append((machine.events, machine.state()))
    for lane, result in enumerate(results[1:], 1):
        if result != results[0]:
            for index, pair in enumerate(
                itertools.zip_longest(results[0][0], result[0])
            ):
                if pair[0] != pair[1]:
                    raise ValueError(f"{name} lane {lane} event {index}: {pair}; {row}")
            differences = [
                i
                for i, pair in enumerate(zip(results[0][1], result[1]))
                if pair[0] != pair[1]
            ]
            raise ValueError(f"{name} lane {lane} state regions {differences}; {row}")
    return machines[0]


def check_prompts(machines):
    count = 0
    for cached, args in itertools.product(
        range(4),
        (
            (-1, 0, 0),
            (-2, 0, 0),
            (0xA1, -1, -1),
            (1, 0x82, -1),
            (0x50, 0xA1, 0x22),
            (0xFF, 0xFFFF, 0xFF),
            (0x1234FFFF, 0, 0),
            (0x123400A1, 0x43210022, 0x5678FFFF),
        ),
    ):
        for widths in ((128, 48), (0, 65535)):
            machine = compare(
                machines,
                "DrawMenuButtonPrompts",
                {"cached": cached, "widths": widths},
                args,
            )
            expected = (
                0
                if short(args[0]) < 0
                else 2
                if args[1] & 0xFFFF == 0xFFFF
                else 4
                if short(args[2]) == -1
                else 6
            )
            assert machine.calls["DrawSprite"] == expected
            if short(args[0]) == -1:
                assert machine.get(machine.symbols["MenuButtonSprite"], 8) == bytes(8)
            count += 1
    for args in ((-1, 0, 0), (1, 0x82, -1)):
        compare(machines, "DrawMenuButtonPrompts", {"cached": 3, "alias": True}, args)
        count += 1
    for args, changes in (
        ((-1, 0, 0), {("FreeSprite", 0): [("MenuButtonLabelSprite", bytes(4))]}),
        ((1, 0x82, -1), {("DrawSprite", 0): [(BUTTONS + 8, struct.pack("<H", 4095))]}),
        (
            (1, 0x82, -1),
            {("DrawSprite", 0): [("MenuButtonPromptY", struct.pack("<h", -32768))]},
        ),
    ):
        compare(
            machines, "DrawMenuButtonPrompts", {"cached": 3, "changes": changes}, args
        )
        count += 1
    return count


def check_choices(machines):
    count, frames = 0, 0
    for name, field, maximum in (
        ("RunDifficultyMenu", "difficulty", 2),
        ("RunSoundModeMenu", "mono", 1),
    ):
        for initial, terminal, keys in itertools.product(
            range(maximum + 1),
            (0x2000, 0x4000),
            ([], [0x10, 0] * 4, [0x40, 0] * 4, [0x50, 0, 0x2010, 0], [0x40] * 8 + [0]),
        ):
            pads = [0] * 32 + keys + [terminal] + [0] * 40
            machine = compare(
                machines, name, {field: initial, "pads": pads, "held": 0x2000}
            )
            selected = machine.read(machine.symbols["MenuSelection"])
            expected = bytearray(machine.initial_save)
            expected[0x19 if field == "difficulty" else 0x1A] = (
                selected if terminal == 0x2000 else initial
            )
            assert machine.get(0x8000FFF0, 0x848) == expected
            assert 0 <= selected <= maximum
            assert machine.read(machine.symbols["MenuFade"], "<i") == -248
            count += 1
            frames += machine.calls["PresentFrame"]
        layout = (
            "DifficultyImageLayout" if field == "difficulty" else "SoundModeImageLayout"
        )
        for terminal in (0x2000, 0x4000):
            row = {
                field: 255,
                "pads": [0] * 32 + [0x40, 0, terminal] + [0] * 40,
                "neighbor_rows": [layout],
            }
            machine = compare(machines, name, row)
            assert machine.read(machine.symbols["MenuSelection"]) == 256
            expected = bytearray(machine.initial_save)
            expected[0x19 if field == "difficulty" else 0x1A] = (
                0 if terminal == 0x2000 else 255
            )
            assert machine.get(0x8000FFF0, 0x848) == expected
            count += 1
            frames += machine.calls["PresentFrame"]
    return count, frames


def check_options(machines):
    routes = (
        [],
        [0x40, 0],
        [0x40, 0] * 2,
        [0x40, 0] * 3,
        [0x20, 0],
        [0x20, 0, 0x40, 0],
        [0x20, 0, 0x40, 0, 0x40, 0],
    )
    frames = 0
    rows = [{"pads": [0] * 32 + [0x4000] + [0] * 40, "screen": None}]
    for index, route in enumerate(routes):
        pads = [0] * 32 + route + [0x2000] + [0] * 30
        if index in (1, 2):
            pads += [0] * 32 + [0x40, 0, 0x2000] + [0] * 30
        pads += [0] * 32 + [0x4000] + [0] * 40
        rows.append({"pads": pads, "screen": index, "xa_wait": index})
    # Crossing back from the right column adds one row: 0 -> 4 -> 1.
    rows.append(
        {
            "pads": [0] * 32 + [0x20, 0, 0x80, 0, 0x4000] + [0] * 40,
            "screen": None,
            "selection": 1,
        }
    )
    rng = random.Random(0x8010B1B4)
    for _ in range(8):
        pads = [0] * 32
        for _ in range(30):
            pads += [
                rng.choice((0, 0x10, 0x20, 0x40, 0x80, 0x50, 0x2010))
            ] * rng.randrange(1, 5) + [0]
        rows.append({"pads": pads + [0, 0x4000] + [0] * 40, "screen": None})
    for row in rows:
        machine = compare(machines, "RunOptionsMenu", row)
        calls = [event[0] for event in machine.events if event[0] in SCREENS]
        assert calls == ([] if row["screen"] is None else [SCREENS[row["screen"]]])
        if "selection" in row:
            assert machine.read(machine.symbols["MenuSelection"]) == row["selection"]
        expected = bytearray(machine.initial_save)
        if row["screen"] in (1, 2):
            expected[0x19 if row["screen"] == 1 else 0x1A] = (
                2 if row["screen"] == 1 else 1
            )
        assert machine.get(0x8000FFF0, 0x848) == expected
        assert machine.calls["StopXaTrack"] == 1
        assert machine.get(machine.symbols["MenuSprites"], 48 * 4) == bytes(48 * 4)
        frames += machine.calls["PresentFrame"]
    return len(rows), frames


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["menu.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/menu.exe/image.bin").read_bytes()
    assert (
        hashlib.sha256(original).hexdigest() == spec["sha256"] and original == rebuilt
    )
    symbols = {
        n: int(at, 16)
        for n, at in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / "config/menu.exe.symbols.ld").read_text(),
        )
    }
    source = source_pack()
    machines = [
        OptionsMachine(original, spec, symbols),
        OptionsMachine(rebuilt, spec, symbols),
        OptionsMachine(original, spec, symbols, source),
    ]
    print(
        f"Menu prompts: {check_prompts(machines)} cache/preload/drawing cases pass",
        flush=True,
    )
    print(f"Menu choices: {check_choices(machines)} sessions/frames pass", flush=True)
    print(f"Menu options: {check_options(machines)} sessions/frames pass", flush=True)
    assert all(
        machines[2].executed[name]
        for name in OWNED
        if name != "SliceMenuSpriteHorizontal"
    )
    print(
        "Retail/rebuilt/independent C; relocated layouts, owned buffers and ABI; supplied device/subscreen boundaries",
        flush=True,
    )


if __name__ == "__main__":
    main()
