#!/usr/bin/env python3
"""Execute the complete trial menu dispatcher, helpers and placement handoff.

Retail, rebuilt and independently linked C compare complete owned buffers, calls
and returning ABI. Pad, page handlers, allocation and final presentation/device
operations are supplied. String operations and optional placement resets execute.
These authored CPU sessions are not ordinary menu play or memory-card transfers.
"""

from collections import Counter
import itertools
import json
import re
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_fixture
from check_actor_thinking import ThinkingMachine
from check_geometry import ROOT, SOURCE_ARENA, memory_address, short, signed
from check_graphics import get, put
from check_trial_camera import verified_images

CODE, RODATA = SOURCE_ARENA, SOURCE_ARENA + 0x8000
SELECTED, PATH, ALTERNATE = 0x80140080, 0x80140180, 0x80140200
SPRITE, BACKGROUND, IMAGE = 0x80141000, 0x80142000, 0x80143000
HELPERS = (
    "FillTrialMenuSpaces",
    "GetTrialMenuSprite",
    "GetTrialMenuBackground",
    "TrialMenuEntryHook",
    "InitTrialMenuPage",
)
MENU_GP = (
    "TrialMenuPage TrialMenuPageResult TrialMenuNextPage TrialMenuPreviousPage "
    "TrialMenuEntryMode TrialMenuRepeatTicks TrialMenuInitializePage "
    "TrialMenuNameLength TrialMenuExitHeldTicks TrialMenuSelectedSettings "
    "TrialMenuSelectedPath TrialMenuSettingsChanged TrialMenuRecordIndex "
    "TrialMenuRestoreStatus TrialMenuSwitchPending TrialMenuInput "
    "TrialMenuPressedInput TrialMenuPreviousInput"
).split()
HALFWORDS = {
    "TrialMenuRepeatTicks",
    "TrialMenuExitHeldTicks",
    "TrialMenuRecordIndex",
    "TrialMenuNameLength",
    "TrialMenuSettingsChanged",
    "TrialMenuRestoreStatus",
    "TrialMenuInput",
    "TrialMenuPreviousInput",
    "TrialMenuPressedInput",
    "TrialMissionMode",
}
OBSERVED = {
    "ReadPadPorts": 0,
    "LoadXaArchive": 2,
    "PlayXaTrack": 1,
    "StopXaTrack": 0,
    "PresentFrame": 1,
    "DrawTrialMenuFade": 1,
    "TrialMenuEntryHook": 1,
    "CreateSprite": 1,
    "CreateBackground": 1,
    "ResetTrialMissionPlacements": 1,
    "LoadFile": 1,
    "LoadTimImage": 1,
    "vfree": 1,
    "LoadTrialMenuPreview": 1,
    **{f"UpdateTrialMenuPage{i}": int(i in (2, 7)) for i in range(10)},
}


def symbols_for():
    return {
        name: int(at, 16)
        for name, at in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / "config/trial.exe.symbols.ld").read_text(),
        )
    }


def source_pack(symbols):
    units = json.loads((ROOT / "config/units.json").read_text())["trial.exe"]
    selected = [u for u in units if set(HELPERS).intersection(u.get("functions", ()))]
    wrapper = ROOT / ".build/fixtures/trial_menu_source.c"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '#include "../../nonmatching/trial.exe/menu.c"\n'
        '#include "../../nonmatching/trial.exe/mission_placement_reset.c"\n'
        + "".join(f'#include "../../{u["source"]}"\n' for u in selected)
    )
    gp = sorted(set(MENU_GP) | {n for u in selected for n in u.get("gp_externs", ())})
    code = compile_fixture(wrapper, CODE, gp, target="trial.exe", rodata_address=RODATA)
    linked = {
        name: int(at, 16) & 0xFFFFFFFF
        for at, _, name in (
            row.split()
            for row in subprocess.check_output(
                [PREFIX + "nm", "--defined-only", wrapper.with_suffix(".elf")],
                text=True,
            ).splitlines()
        )
    }
    names = (*HELPERS, "RunTrialMenu", "ResetTrialMissionPlacements")
    if any(not CODE <= linked[n] < RODATA for n in names):
        raise ValueError("menu source entry was not independently linked")
    # Each compiler jump table is aligned to eight bytes: 40 dispatcher bytes,
    # 28 placement bytes, four alignment bytes, then 28 page-initializer bytes.
    tables = code[RODATA - CODE :]
    if len(tables) != 100 or tables[68:72] != bytes(4):
        raise ValueError("menu/placement switch-table extent differs")
    return code, {symbols[n]: linked[n] for n in names}


class MenuMachine(ThinkingMachine):
    def __init__(self, image, symbols, gp, source=None):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols, self.routes = symbols, {}
        if source:
            payload, self.routes = source
            self.load_source(CODE, payload)
            for at in self.routes:
                self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.redirect, begin=at, end=at)
            for begin, size in ((0x80012E28, 28), (0x80012F44, 68)):
                put(self, begin, b"\xd3" * size)
                for alias in (begin, memory_address(begin)):
                    self.cpu.hook_add(
                        unicorn.UC_HOOK_MEM_READ,
                        self.reject_table,
                        begin=alias,
                        end=alias + size - 1,
                    )
        self.entries = {symbols[n]: n for n in OBSERVED}
        self.entries.update(
            {
                self.routes[at]: n
                for at, n in list(self.entries.items())
                if at in self.routes
            }
        )
        for at in self.entries:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)
        self.configure({})

    def call(self, address, *args, instruction_limit=3000000):
        return super().call(address, *args, instruction_limit=instruction_limit)

    def reject_table(self, *args):
        raise ValueError("independent menu source read an original switch table")

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def configure(self, row):
        self.row, self.events, self.calls, self.inputs = row, [], Counter(), []

    def value(self, name):
        return struct.unpack(
            "<h" if name in HALFWORDS else "<i",
            get(self, self.symbols[name], 2 if name in HALFWORDS else 4),
        )[0]

    def set_value(self, name, value):
        half = name in HALFWORDS
        put(
            self,
            self.symbols[name],
            struct.pack(
                "<h" if half else "<i", short(value) if half else signed(value)
            ),
        )

    def boundary(self, cpu, address, size, data):
        # Redirected entries are observed at their independently linked address.
        if address in self.routes:
            return
        name = self.entries[address]
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(OBSERVED[name])
        )
        index = self.calls[name]
        self.calls[name] += 1
        observed = args
        result = 0
        if name == "ReadPadPorts":
            pads = self.row.get("pads", (0,))
            result = pads[min(index, len(pads) - 1)]
            if index >= 800:
                raise ValueError(
                    f"authored menu session did not return: row={self.row}, "
                    f"page={self.value('TrialMenuPage')}, "
                    f"next={self.value('TrialMenuNextPage')}, "
                    f"result={self.value('TrialMenuPageResult')}"
                )
        elif name.startswith("UpdateTrialMenuPage"):
            page = int(name.removeprefix("UpdateTrialMenuPage"))
            self.inputs.append(
                (
                    page,
                    args,
                    tuple(
                        self.value(n)
                        for n in (
                            "TrialMenuInput",
                            "TrialMenuPreviousInput",
                            "TrialMenuPressedInput",
                            "TrialMenuRepeatTicks",
                            "TrialMenuExitHeldTicks",
                            "TrialMenuNextPage",
                        )
                    ),
                )
            )
            result = self.row.get("route", {}).get(
                page, self.row.get("destination", 10)
            )
        elif name in ("CreateSprite", "CreateBackground"):
            observed = (args[0], get(self, args[0], 28))
            result = SPRITE if name == "CreateSprite" else BACKGROUND
        elif name == "LoadFile":
            observed = (get(self, args[0], 64).split(b"\0", 1)[0],)
            result = IMAGE
        elif name == "LoadXaArchive":
            observed = (get(self, args[0], 64).split(b"\0", 1)[0], args[1])
        elif name == "LoadTrialMenuPreview":
            observed = (args[0], get(self, args[0], 128))
        elif name == "ResetTrialMissionPlacements":
            observed = (
                short(args[0]),
                get(self, self.symbols["TrialMissionSettingsData"], 128),
            )
        self.events.append((name, observed))
        for at, payload in self.row.get("changes", {}).get((name, index), ()):
            put(self, at, payload)
        if name == "TrialMenuEntryHook" or (
            name == "ResetTrialMissionPlacements" and self.row.get("actual_reset")
        ):
            return
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine, row):
    s = machine.symbols
    ranges = [
        (0x80083E40, 0x520),
        (s["TrialEditorMissionData"] - 8, 0x2010),
        (s["TrialMapLayout"] - 8, 32 * 32 * 12 + 16),
        (0x800C01D0, 0x2300),
        (0x80140000, 0x3100),
    ]
    for at, size in ranges:
        put(machine, at, bytes((i * 29 + 37) & 255 for i in range(size)))
    for name in set(MENU_GP) | {
        "TrialMenuRefreshPage",
        "TrialMenuTransitionStarted",
        "TrialMenuBackground",
        "TrialMenuPageBackground",
        "TrialMissionMode",
    }:
        machine.set_value(name, 0)
    for name, value in row.get("values", {}).items():
        machine.set_value(name, value)
    for name, value in (
        ("TrialMenuSelectedSettings", row.get("selected", SELECTED)),
        ("TrialMenuSelectedPath", row.get("path", PATH)),
        ("TrialMenuRecordIndex", row.get("record", -1)),
        ("TrialMenuBackground", BACKGROUND if row.get("cached") else 0),
    ):
        machine.set_value(name, value)
    put(machine, s["TrialMenuSprites"] - 8, b"\xa7" * 8 + bytes(48 * 4) + b"\x7a" * 8)
    if row.get("cached"):
        put(machine, s["TrialMenuSprites"] + 23 * 4, struct.pack("<I", SPRITE))
    put(machine, s["MissionStats"], struct.pack("<I", 0x80143080))
    put(machine, 0x80143081, bytes([row.get("outcome", 0)]))
    put(machine, s["TrialMenuStatus"], struct.pack("<2I", *row.get("status", (0, 0))))
    put(machine, s["TrialMenuInitialName"], row.get("initial_name", b"A\0BCDEFG"))
    put(machine, PATH, b"original-path\0")
    put(machine, ALTERNATE, b"replacement-path\0")
    for at, objective, version in (
        (
            s["TrialMissionSettingsData"],
            row.get("old_objective", 0),
            row.get("old_version", 3),
        ),
        (
            s["TrialMenuWorkingSettings"],
            row.get("new_objective", 1),
            row.get("version", 3),
        ),
        (SELECTED, row.get("new_objective", 1), row.get("version", 3)),
    ):
        put(
            machine,
            at + 4,
            struct.pack("<hH", short(row.get("map", 0)), 0xA5B0 | objective),
        )
        put(machine, at + 0x74, struct.pack("<h", short(version)))
    for at, payload in row.get("initial", ()):
        put(machine, at, payload)
    machine.configure(row)
    return ranges


def run_session(machines, row):
    results = []
    for machine in machines:
        ranges = initialize(machine, row)
        s = machine.symbols
        before = {
            name: get(machine, s[name], 128)
            for name in ("TrialMissionSettingsData", "TrialMenuWorkingSettings")
        }
        result = machine.checked_call(s["RunTrialMenu"], row.get("entry", 0))
        results.append(
            (
                result,
                [(at, get(machine, at, size)) for at, size in ranges],
                machine.events[:],
                machine.inputs[:],
            )
        )
        destination = machine.value("TrialMenuPage")
        if result != row.get(
            "return", -1 if destination == 10 else 1 if destination == 11 else 0
        ):
            raise ValueError("menu terminal return differs")
        resets = [
            event
            for event in machine.events
            if event[0] == "ResetTrialMissionPlacements"
        ]
        if "resets" in row and len(resets) != row["resets"]:
            raise ValueError("menu placement-reset policy differs")
        if destination == 11 and not row.get("changes"):
            expected = bytearray(before["TrialMenuWorkingSettings"])
            for offset in (0x44, 0x54, 0x64):
                struct.pack_into("<i", expected, offset, -1)
            if get(machine, s["TrialMissionSettingsData"], 128) != expected:
                raise ValueError("accepted settings or record resets differ")
        if destination == 12 and not row.get("changes"):
            if (
                get(machine, s["TrialMenuWorkingSettings"], 128)
                != before["TrialMissionSettingsData"]
            ):
                raise ValueError("settings rollback does not retain all 128 bytes")
        if row.get("actual_reset") and resets:
            placements = get(machine, s["TrialMapPlacements"], 20 * 164)
            if placements[:5] != bytes((0, 4, 2, 1, 0x88)):
                raise ValueError(
                    "menu did not execute the actual player placement reset"
                )
            layout = get(machine, s["TrialMapLayout"], 1024 * 12)
            if layout[11::12] != b"\xff" * 1024:
                raise ValueError("menu did not reset all working-cell placement tags")
    if any(result != results[0] for result in results[1:]):
        for lane, result in enumerate(results[1:], 1):
            if result != results[0]:
                fields = [i for i in range(4) if result[i] != results[0][i]]
                raise ValueError(
                    f"menu original/source session differs: lane={lane}, fields={fields}, row={row}"
                )
    return len(machines[0].inputs), machines[0].calls["PresentFrame"]


def check_sessions(machines):
    s = machines[0].symbols
    rows = [
        dict(entry=entry, destination=end)
        for entry, end in itertools.product(range(10), range(10, 16))
    ]
    rows += [
        dict(entry=3, record=record, outcome=outcome, cached=cached, destination=11)
        for record, outcome, cached in itertools.product(
            (-1, 0, 32767), (0, 255), (False, True)
        )
    ]
    for end, old, new, version in itertools.product(
        (11, 12, 13), range(7), range(7), (-1, 3)
    ):
        reset = (old != new or version < 3) if end == 11 else version < 3
        rows.append(
            dict(
                entry=5,
                destination=end,
                old_objective=old,
                new_objective=new,
                version=version,
                old_version=version,
                resets=int(reset),
            )
        )
    for pads, values, status in itertools.product(
        ((-1,), (0x10000,), (0x10009,), (0xCF0,), (0x8000,), (0, -1, 9)),
        ({}, {"TrialMenuRepeatTicks": 32767}, {"TrialMenuExitHeldTicks": 60}),
        ((0, 0), (2, 0), (0, 14)),
    ):
        held_exit = short(pads[-1]) == 9 and status == (0, 0)
        rows.append(
            dict(
                entry=0,
                destination=10,
                pads=pads,
                values=values,
                status=status,
                **({"return": -1} if held_exit else {}),
            )
        )
    for current in (-1, 0, 2, 9, 10, 17, 0x7FFFFFFF):
        rows.append(
            dict(
                entry=16,
                values={
                    "TrialMenuPage": current,
                    "TrialMenuPreviousPage": 10,
                    "TrialMenuPageResult": 10,
                },
                destination=16,
                # An already-retained terminal page does not return until a
                # transition occurs. Supply a later external result change.
                **(
                    {
                        "changes": {
                            ("PresentFrame", 70): [
                                (s["TrialMenuPageResult"], struct.pack("<i", 15))
                            ]
                        }
                    }
                    if current == 10
                    else {}
                ),
            )
        )
    # Retained transition chains exercise preview acquisition/release, previous
    # page resolution, status-bit promotion and the short 2 -> 13 transition.
    for route, entry in (
        ({0: 1, 1: 2, 2: 8, 8: 9, 9: 11}, 0),
        ({2: 1, 1: 9, 9: 10}, 2),
        ({8: 0, 0: 13}, 8),
        ({2: 13}, 2),
        ({1: 16, 0: 10}, 1),
    ):
        rows.append(
            dict(
                entry=entry,
                route=route,
                status=(0x202, 0xA10),
                values={"TrialMenuRestoreStatus": 1},
            )
        )
    for end, objective in itertools.product((11, 12, 13), range(7)):
        rows.append(
            dict(
                entry=5,
                destination=end,
                old_objective=objective,
                new_objective=objective,
                old_version=2,
                version=2,
                actual_reset=True,
                resets=1,
            )
        )
    for event in (
        "ReadPadPorts",
        "PresentFrame",
        "ResetTrialMissionPlacements",
        "StopXaTrack",
    ):
        rows.append(
            dict(
                entry=5,
                destination=11,
                changes={
                    (event, 0): [
                        (s["TrialMenuSelectedPath"], struct.pack("<I", ALTERNATE)),
                        (s["TrialMenuWorkingSettings"] + 6, struct.pack("<H", 0xA5B6)),
                    ]
                },
            )
        )
    for selected in (
        0,
        s["TrialMissionSettingsData"],
        s["TrialMissionSettingsData"] + 4,
        s["TrialMissionSettingsData"] - 4,
        s["TrialMenuWorkingSettings"],
    ):
        rows.append(dict(entry=2, destination=13, selected=selected))
    pages = frames = 0
    for row in rows:
        count, shown = run_session(machines, row)
        pages += count
        frames += shown
    print(
        f"Trial menu: {len(rows)} complete sessions / {pages} page calls / {frames} supplied presentations pass",
        flush=True,
    )


def check_helpers(machines):
    cases = 0
    for length in (-32768, -1, 0, 1, 2, 3, 7, 8, 63, 64, 65):
        for machine in machines:
            initialize(machine, {})
            before = bytes((i * 31 + 9) & 255 for i in range(96))
            expected = bytearray(before)
            expected[8 : 8 + max(0, (length + 1) // 2) * 2] = b"\x81\x40" * max(
                0, (length + 1) // 2
            )
            put(machine, PATH - 8, before)
            machine.checked_call(machine.symbols["FillTrialMenuSpaces"], PATH, length)
            if get(machine, PATH - 8, 96) != expected:
                raise ValueError("whole-character space fill or retained guards differ")
        cases += 1
    for name, index, cached in itertools.product(
        ("GetTrialMenuSprite", "GetTrialMenuBackground"),
        (-1, 0, 1, 16, 23, 31, 0x40000000),
        (False, True),
    ):
        for machine in machines:
            s = machine.symbols
            initialize(machine, {})
            at = (
                (s["TrialMenuSprites"] + index * 4) & 0xFFFFFFFF
                if name == "GetTrialMenuSprite"
                else s["TrialMenuBackground"]
            )
            expected = SPRITE if name == "GetTrialMenuSprite" else BACKGROUND
            put(machine, at, struct.pack("<I", expected if cached else 0))
            result = machine.checked_call(s[name], index) & 0xFFFFFFFF
            if result != expected or get(machine, at, 4) != struct.pack("<I", expected):
                raise ValueError("lazy menu resource cache differs")
            constructor = (
                "CreateSprite" if name == "GetTrialMenuSprite" else "CreateBackground"
            )
            if machine.calls[constructor] != int(not cached):
                raise ValueError("cached menu resource was recreated")
            if (
                not cached
                and machine.events[0][1][0]
                != (s["TrialMenuImages"] + index * 28) & 0xFFFFFFFF
            ):
                raise ValueError("menu image index was narrowed or clamped")
        cases += 1
    for page in (-32768, -1, *range(10), 0x10000, 0x7FFFFFFF):
        for machine in machines:
            initialize(
                machine,
                {"values": {"TrialMenuInitializePage": 7, "TrialMenuRefreshPage": 9}},
            )
            s = machine.symbols
            machine.checked_call(s["InitTrialMenuPage"], page)
            expected = (
                1 if page in (0, 6) else 7,
                1 if page == 2 else 9,
                BACKGROUND if page in (0, 1, 4) else 0,
            )
            actual = tuple(
                machine.value(n) & 0xFFFFFFFF
                for n in (
                    "TrialMenuInitializePage",
                    "TrialMenuRefreshPage",
                    "TrialMenuPageBackground",
                )
            )
            if actual != expected:
                raise ValueError(
                    "page initialization changed a retained flag or background"
                )
        cases += 1
    print(f"Trial menu helpers: {cases} fill/cache/page cases pass", flush=True)


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    symbols, gp = symbols_for(), int(specs["trial.exe"]["gp"], 0)
    source = source_pack(symbols)
    machines = [
        MenuMachine(original, symbols, gp),
        MenuMachine(rebuilt, symbols, gp),
        MenuMachine(original, symbols, gp, source),
    ]
    check_helpers(machines)
    check_sessions(machines)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
