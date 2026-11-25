#!/usr/bin/env python3
"""Check trial session/resource transitions and complete mission handoffs.

Retail/rebuilt/independent C execute the complete session, eight resource helpers
and two font helpers. Selected cases also execute the complete mission draft and
its actor helpers. Menu/editor replies, reset, resource acquisition, preview/image
construction, GPU/device calls and the existing mission boundaries are supplied.
These CPU lifetimes are not ordinary menu/editor play or actual overlay loading.
"""

from collections import Counter
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import word
from check_geometry import ROOT, SOURCE_ARENA, memory_address, short
from check_graphics import get, put
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings
import check_trial_mission as mission

FONT, IMAGES, BACKGROUND = 0x80170040, 0x80171040, 0x80172040
REGIONS = struct.pack("<8h", 960, 0, 64, 256, 896, 256, 64, 256)
RESOURCE_NAMES = (
    "LoadTrialMenu",
    "InitTrialMenuResources",
    "RestoreTrialMenuResources",
    "FreeTrialMenu",
    "FreeTrialMenuResources",
    "TrialSessionStartHook",
    "TrialSessionEndHook",
    "LoadTrialMenuImages",
)
OWNED = (
    *RESOURCE_NAMES,
    "RunTrialSession",
    "SelectTrialMenuFontTable",
    "SetTrialMenuFontRegions",
)
PHASES = {
    "TrialSessionStartHook",
    "TrialSessionEndHook",
    "RunTrialMenu",
    "RunTrialMapEditor",
    "RunTrialMission",
    "LoadTrialMapTheme",
    "UpdateTrialMissionRecord",
}


def source_pack(symbols):
    base = SOURCE_ARENA + 0x10000
    rows = (
        ("session", base, (), None, ("RunTrialSession",)),
        (
            "menu_resources",
            base + 0x1000,
            ("TrialMenuFontArchive", "TrialMenuFontRanges", "TrialMenuPageBackground"),
            base + 0x8000,
            RESOURCE_NAMES,
        ),
        (
            "menu_font_select",
            base + 0x9000,
            ("TrialMenuFontArchive", "TrialMenuFontRanges", "TrialMenuFontGlyphCount"),
            None,
            ("SelectTrialMenuFontTable",),
        ),
        ("menu_font_regions", base + 0xA000, (), None, ("SetTrialMenuFontRegions",)),
    )
    result = []
    for stem, address, gp, rodata, names in rows:
        code = compile_fixture(
            ROOT / f"src/trial.exe/{stem}.c",
            address,
            gp,
            target="trial.exe",
            rodata_address=rodata,
        )
        if rodata is not None and code[rodata - address :] != REGIONS:
            raise ValueError("relocated menu font-region initializer changed")
        result.append(
            (address, code, tuple((n, symbols[n] - symbols[names[0]]) for n in names))
        )
    return tuple(result)


class SessionMachine(mission.MissionMachine):
    calls = {
        **mission.CALLS,
        **dict.fromkeys(OWNED, 0),
        "RunTrialMenu": 1,
        "RunTrialMapEditor": 0,
        "RunTrialMission": 0,
        "LoadTrialMapTheme": 2,
        "UpdateTrialMissionRecord": 0,
        "ResetTrialMissionData": 0,
        "InitGraphicsSystem": 0,
        "InitTrialMenuPreviews": 0,
        "FreeTrialMenuPreviews": 0,
        "SetTrialMenuTextMode": 1,
        "UpdateTrialMenuButtonHints": 3,
        "SetTrialMenuImageArchive": 1,
        "GetTrialMenuBackground": 1,
        "DrawTrialMenuFade": 1,
        "SelectTrialMenuFontTable": 1,
    }

    def __init__(self, image, symbols, sources=()):
        self.scenario, self.real_mission = {}, False
        super().__init__(image, symbols, sources)
        if sources:
            put(self, 0x80012EA8, b"\xd3" * 16)
            for at in (0x80012EA8, memory_address(0x80012EA8)):
                self.cpu.hook_add(
                    unicorn.UC_HOOK_MEM_READ,
                    self.reject_initializer,
                    begin=at,
                    end=at + 15,
                )

    def reject_initializer(self, *args):
        raise ValueError("independent session read the original region initializer")

    def configure(self, *args, **kwargs):
        self.execute = mission.EXECUTE | set(OWNED)
        if self.real_mission:
            self.execute.add("RunTrialMission")
        self.region_inputs, self.mission_inputs = [], []
        super().configure(*args, **kwargs)

    def observe(self, cpu, address, size, data):
        name, s = self.names[address], self.symbols
        index = self.indices[name]
        a0 = cpu.reg_read(mips.UC_MIPS_REG_A0)
        if sum(self.indices[n] for n in PHASES) > 150:
            raise ValueError("authored session did not terminate")
        if name == "SetTrialMenuFontRegions":
            self.region_inputs.append(get(self, a0, 16))
        if name == "RunTrialMission":
            self.mission_inputs.append(
                (
                    mission.read(self, s["TrialMissionHeaderData"] + 0x204, "<h"),
                    mission.read(self, mission.SAVE + 0x7BC, "<B"),
                    mission.read(self, s["TrialMenuFontArchive"], "<I"),
                )
            )
        super().observe(cpu, address, size, data)
        if name in ("RunTrialMenu", "RunTrialMapEditor", "RunTrialMission"):
            if name == "RunTrialMission" and self.real_mission:
                return
            replies = self.scenario.get(name, ())
            result = (
                replies[index]
                if index < len(replies)
                else 0
                if name == "RunTrialMission"
                else -1
            )
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        elif name == "LoadFile":
            paths = {
                s["TrialMenuFontArchivePath"]: FONT,
                s["TrialMenuImageArchivePath"]: IMAGES,
            }
            if a0 in paths:
                cpu.reg_write(mips.UC_MIPS_REG_V0, paths[a0])
        elif name == "GetTrialMenuBackground":
            cpu.reg_write(mips.UC_MIPS_REG_V0, BACKGROUND)


def initial(machine, cached=False, map_id=3, character=0):
    s = machine.symbols
    state = mission.initial(machine, objective=1)
    half(state, mission.ACTOR + mission.STRIDE + 8, 0)
    half(state, s["TrialMissionHeaderData"] + 0x204, map_id)
    half(state, s["TrialMissionHeaderData"] + 0x208, character)
    word(state, s["TrialMenuFontArchive"], FONT if cached else 0)
    word(state, s["TrialMenuFontRanges"], 0x80175000)
    word(state, s["TrialMenuFontGlyphCount"], 0x12345678)
    font = bytearray(b"\x69" * 32 + bytes(0x200) + b"\x96" * 8)
    for index in range(-2, 4):
        offset = 0x80 + index * 16
        struct.pack_into("<I", font, 32 + index * 4, offset)
        struct.pack_into("<I", font, 32 + offset, index + 7)
    state[FONT - 32] = font
    state[IMAGES - 8] = bytearray(b"\x69" * 8 + bytes(64) + b"\x96" * 8)
    regions = s["TrialMenuFontRegions"]
    state[regions - 32] = bytearray((i * 31 + 7) & 255 for i in range(80))
    return state


def run(machines, state, *, scenario=None, real=False, **kwargs):
    for machine in machines:
        machine.scenario = scenario or {}
        machine.real_mission = real
    record = mission.run_case(machines, state, **kwargs)
    if any(
        (m.region_inputs, m.mission_inputs)
        != (machines[0].region_inputs, machines[0].mission_inputs)
        for m in machines[1:]
    ):
        raise ValueError("session handoff arguments/state differ")
    return record


def field(state, at, fmt="<I"):
    return mission.field((None, None, state), at, fmt)


def font_cases(machines):
    s, cases = machines[0].symbols, 0
    for index in (-2, -1, 0, 1, 2, 3, 0x40000000, 0x40000001, 0xFFFFFFFF):
        state = initial(machines[0], cached=True)
        at = (FONT + index * 4) & 0xFFFFFFFF
        table = (FONT + field(state, at)) & 0xFFFFFFFF
        count = field(state, table)
        record = run(machines, state, entry="SelectTrialMenuFontTable", args=(index,))
        if (
            field(record[2], s["TrialMenuFontRanges"]),
            field(record[2], s["TrialMenuFontGlyphCount"]),
        ) != (table + 4, count):
            raise ValueError(
                "font table selection changed index wrapping or relative offsets"
            )
        cases += 1
    for target in (
        "TrialMenuFontRanges",
        "TrialMenuFontGlyphCount",
        "TrialMenuFontArchive",
    ):
        state = initial(machines[0], cached=True)
        word(state, FONT, s[target] - FONT)
        count = field(state, s[target])
        record = run(machines, state, entry="SelectTrialMenuFontTable", args=(0,))
        if (
            field(record[2], s["TrialMenuFontGlyphCount"]) != count
            or field(record[2], s["TrialMenuFontRanges"]) != s[target] + 4
        ):
            raise ValueError("font selection lost its pre-store aliased count")
        cases += 1
    for offset in (-16, -12, -8, -4, -2, -1, 0, 1, 2, 4, 8, 12, 16):
        state = initial(machines[0])
        base = s["TrialMenuFontRegions"]
        before = bytearray(state[base - 32])
        # The original constant-size memcpy copies twelve bytes, then reloads
        # the final word. Preserve this ordering for overlapping input.
        before[32:44] = before[32 + offset : 44 + offset]
        before[44:48] = before[44 + offset : 48 + offset]
        record = run(
            machines, state, entry="SetTrialMenuFontRegions", args=(base + offset,)
        )
        if record[2][base - 32] != before:
            raise ValueError("font regions changed overlap/unaligned copy order")
        cases += 1
    return cases


def resource_cases(machines):
    s, cases = machines[0].symbols, 0
    loads = ("LoadTrialMenu", "InitTrialMenuResources", "RestoreTrialMenuResources")
    frees = ("FreeTrialMenu", "FreeTrialMenuResources")
    for entry, cached, live in itertools.product(
        (*loads, *frees), (False, True), (False, True)
    ):
        state = initial(machines[0], cached=cached)

        def mutate(machine, name, index):
            if (
                live
                and index == 0
                and name
                == (
                    "SetTrialMenuTextMode"
                    if entry in loads
                    else "UpdateTrialMenuButtonHints"
                )
            ):
                mission.store(machine, s["TrialMenuFontArchive"], 0 if cached else FONT)
            if name == "GetTrialMenuBackground":
                mission.store(machine, s["EffectImagesPending"], 0xABCD, "<H")

        record = run(machines, state, entry=entry, callback=mutate)
        present = cached != live
        if entry in loads:
            if mission.events(record, "SelectTrialMenuFontTable") != (
                [] if present else [(0,)]
            ):
                raise ValueError(
                    "font cache selection did not use the live archive pointer"
                )
            if (
                field(record[2], s["TrialMenuFontArchive"]) != FONT
                or field(record[2], s["TrialMenuPageBackground"]) != BACKGROUND
                or field(record[2], s["EffectImagesPending"], "<h") != 1
            ):
                raise ValueError(
                    "menu resource initialization lost its retained fields"
                )
            expected_count = 0x12345678 if present else 7
            expected_glyphs = 0x80175000 if present else FONT + 0x84
            steps = (
                (0, 1, 2, 3, 4, 5, 6, -1)
                if entry == "LoadTrialMenu"
                else (3, 4)
                if entry == "InitTrialMenuResources"
                else ()
            )
            if mission.events(record, "ShowMissionLoading") != [
                (n & 0xFFFFFFFF,) for n in steps
            ]:
                raise ValueError("menu progress steps changed")
            if entry == "LoadTrialMenu" and any(
                m.region_inputs != [REGIONS] for m in machines
            ):
                raise ValueError("menu loader lost its local font-region initializer")
        else:
            if mission.events(record, "vfree") != ([(FONT,)] if present else []):
                raise ValueError("menu release changed its conditional font ownership")
            expected_count, expected_glyphs = 0x12345678, 0 if present else 0x80175000
            if field(record[2], s["TrialMenuFontArchive"]):
                raise ValueError("menu release retained a freed archive")
        if (
            field(record[2], s["TrialMenuFontGlyphCount"]) != expected_count
            or field(record[2], s["TrialMenuFontRanges"]) != expected_glyphs
        ):
            raise ValueError("font cache count/pointer retention changed")
        if (
            record[2][FONT - 32] != state[FONT - 32]
            or record[2][IMAGES - 8] != state[IMAGES - 8]
        ):
            raise ValueError("resource helper changed supplied file data or guards")
        cases += 1
    return cases


def expected_phases(scenario, map_id):
    indices, result = Counter(), [("TrialSessionStartHook", ())]
    state, entry = "menu", 0

    def reply(name):
        index = indices[name]
        indices[name] += 1
        rows = scenario.get(name, ())
        return (
            rows[index] if index < len(rows) else 0 if name == "RunTrialMission" else -1
        )

    for _ in range(100):
        if state == "menu":
            result.append(("RunTrialMenu", (entry,)))
            answer = reply("RunTrialMenu") & 0xFFFFFFFF
            if answer == 0xFFFFFFFF:
                return [*result, ("TrialSessionEndHook", ())]
            state = "play" if answer == 0 else "editor"
        elif state == "editor":
            result.append(("RunTrialMapEditor", ()))
            if short(reply("RunTrialMapEditor")) == -1:
                state, entry = "menu", 0
            else:
                result.append(("RunTrialMission", ()))
                reply("RunTrialMission")
        else:
            result.extend(
                (
                    ("LoadTrialMapTheme", (short(map_id) & 0xFFFFFFFF, 0)),
                    ("RunTrialMission", ()),
                )
            )
            if short(reply("RunTrialMission")) == 0:
                result.append(("UpdateTrialMissionRecord", ()))
                state, entry = "menu", 3
    raise ValueError("unbounded expected session")


def session_cases(machines):
    s, cases = machines[0].symbols, 0
    scenarios = [({"RunTrialMenu": [value]}, 3, 0) for value in (-1, 0xFFFFFFFF)]
    scenarios += [
        (
            {
                "RunTrialMenu": [menu],
                "RunTrialMapEditor": [editor],
                "RunTrialMission": [play],
            },
            3,
            character,
        )
        for menu, editor, play, character in itertools.product(
            (1, 0xFFFF, 0x80000000),
            (0, 0x10000, 0x8000FFFF),
            (-1, 0x10000),
            (-32768, -1, 0, 1, 2, 256, 32767),
        )
    ]
    scenarios += [
        ({"RunTrialMenu": [0], "RunTrialMission": replies}, map_id, 0)
        for map_id, replies in itertools.product(
            (-32768, -1, 0, 3, 32767),
            (
                (0,),
                (0x10000,),
                (1, 0),
                (-1, 0),
                (0xFFFF, 0),
                (0x80000000,),
                (1, -1, 65536),
            ),
        )
    ]
    scenarios.append(
        (
            {
                "RunTrialMenu": [1, 0, 1],
                "RunTrialMapEditor": [0, 1, -1, 0, -1],
                "RunTrialMission": [1, -1, 1, 0, 1],
            },
            7,
            3,
        )
    )
    for scenario, map_id, character in scenarios:
        state = initial(machines[0], map_id=map_id, character=character)
        record = run(machines, state, entry="RunTrialSession", scenario=scenario)
        phases = [(n, args) for n, args, _ in record[1] if n in PHASES]
        if phases != expected_phases(scenario, map_id):
            raise ValueError(f"session transitions differ: {scenario}: {phases}")
        expected_character = (character - 1) & 255 if short(character) else 0
        for _, actual_character, archive in machines[0].mission_inputs:
            if archive or actual_character != expected_character:
                raise ValueError(
                    "playtest did not release fonts or narrow its character override"
                )
        if len(mission.events(record, "ResetTrialMissionData")) != 1:
            raise ValueError(
                "session reset repeated across menu/editor/mission transitions"
            )
        if field(record[2], s["TrialMenuFontArchive"]) or field(
            record[2], s["TrialMenuFontRanges"]
        ):
            raise ValueError("session exit did not release font ownership")
        cases += 1
    return cases


def live_session_cases(machines):
    s, cases = machines[0].symbols, 0
    for option in (0, 256, 65537, -1, 32767, -32768):
        state = initial(machines[0])
        scenario = {"RunTrialMenu": [1], "RunTrialMapEditor": [0, -1]}

        def change_character(machine, name, index):
            if name == "vfree" and index == 0:
                mission.store(
                    machine, s["TrialMissionHeaderData"] + 0x208, option, "<H"
                )

        run(
            machines,
            state,
            entry="RunTrialSession",
            scenario=scenario,
            callback=change_character,
        )
        expected = (short(option) - 1) & 255 if short(option) else 0
        if machines[0].mission_inputs != [(3, expected, 0)]:
            raise ValueError("playtest cached its character before resource release")
        cases += 1

    state = initial(machines[0])
    scenario = {"RunTrialMenu": [0], "RunTrialMission": [1, 0]}

    def change_map(machine, name, index):
        if name == "FreeTrialMenuResources" and index == 0:
            mission.store(machine, s["TrialMissionHeaderData"] + 0x204, -1, "<H")
        if name == "LoadTrialMapTheme" and index == 0:
            mission.store(machine, s["TrialMissionHeaderData"] + 0x204, -32768, "<H")
        if name == "UpdateTrialMissionRecord":
            mission.store(machine, s["TrialMissionHeaderData"] + 0x204, 32767, "<H")

    record = run(
        machines, state, entry="RunTrialSession", scenario=scenario, callback=change_map
    )
    if mission.events(record, "LoadTrialMapTheme") != [
        (0xFFFFFFFF, 0),
        (0xFFFF8000, 0),
    ]:
        raise ValueError(
            "selected mission retries cached the map before release/loading"
        )
    if machines[0].mission_inputs != [(-32768, 0, 0), (-32768, 0, 0)]:
        raise ValueError("mission did not receive the live post-loader header")
    if field(record[2], s["TrialMissionHeaderData"] + 0x204, "<h") != 32767:
        raise ValueError("results/menu handoff lost the updated mission header")
    return cases + 1


def mission_cases(machines):
    cases, presentations = 0, 0
    for editor, character in itertools.product((False, True), (0, 1, 3)):
        state = initial(machines[0], character=character if editor else 0)
        scenario = {"RunTrialMenu": [1 if editor else 0], "RunTrialMapEditor": [0, -1]}
        record = run(
            machines, state, entry="RunTrialSession", scenario=scenario, real=True
        )
        phases = [(n, args) for n, args, _ in record[1] if n in PHASES]
        if phases != expected_phases(scenario, 3):
            raise ValueError(
                "complete mission did not return through the session dispatcher"
            )
        if (
            len(mission.events(record, "ComputeActorCollisions")) == 0
            or len(machines[0].mission_inputs) != 1
        ):
            raise ValueError("session fixture bypassed its complete mission body")
        if machines[0].mission_inputs[0][2]:
            raise ValueError("actual mission began with a retained menu font archive")
        presentations += len(mission.events(record, "PresentFrame"))
        cases += 1
    return cases, presentations


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    symbols = bindings()
    sources = (*mission.independent_sources(), *source_pack(symbols))
    machines = [SessionMachine(image, symbols) for image in (original, rebuilt)]
    machines.append(SessionMachine(rebuilt, symbols, sources))
    print(
        f"Trial session fonts: {font_cases(machines)} selection/alias/copy cases pass",
        flush=True,
    )
    print(
        f"Trial session resources: {resource_cases(machines)} cache/lifetime cases pass",
        flush=True,
    )
    print(
        f"Trial session dispatcher: {session_cases(machines)} complete scenarios pass",
        flush=True,
    )
    print(
        f"Trial session dispatcher: {live_session_cases(machines)} live handoffs pass",
        flush=True,
    )
    cases, presentations = mission_cases(machines)
    print(
        f"Trial session/mission: {cases} complete handoffs / {presentations} presentation calls pass",
        flush=True,
    )


if __name__ == "__main__":
    main()
