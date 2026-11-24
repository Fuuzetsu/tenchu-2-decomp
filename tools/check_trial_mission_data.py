#!/usr/bin/env python3
"""Check trial mission reset and objective placements against JP instructions.

Actual memset, map decoding and actor setup execute in three instruction lanes.
Scalar oracles check complete retained data, callback order and returning ABI.
Model construction, motion/equipment and pad replies retain the placement
checker's supplied boundaries; these checks do not establish ordinary play.
"""

from collections import Counter
import itertools
import json
import re
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, SOURCE_ARENA, short
from check_graphics import get
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings
from check_trial_map_resources import Expected as MapExpected
from check_trial_placements import (
    Expected as PlacementExpected,
    PlacementMachine,
    sources as placement_sources,
    state_for as placement_state,
)
from check_water_effects import peek

KINDS = 0x80168008
RESET_NAMES = {"ResetTrialMissionPlacements", "memset"}
MAP_NAMES = {
    "DecodeTrialMap": "decode",
    "FindTrialTerrainVariant": "variant",
    "memset": "clear",
}


def reset_event(name, args, contents):
    if name == "ResetTrialMissionPlacements":
        return name, short(args[0])
    address, value, size = args
    # Includes the slot's kind/count/coordinates and both clearing guards.
    return name, address, value, size, contents(address - 4, size + 8)


class MissionDataMachine(PlacementMachine):
    calls = {
        **PlacementMachine.calls,
        "ResetTrialMissionData": 0,
        "ResetTrialMissionPlacements": 1,
        "DecodeTrialMap": 1,
        "FindTrialTerrainVariant": 3,
    }
    execute = PlacementMachine.execute | {
        "ResetTrialMissionData",
        "ResetTrialMissionPlacements",
        "DecodeTrialMap",
        "FindTrialTerrainVariant",
    }

    def configure(self, *args, **kwargs):
        self.reset_events, self.map_events = [], []
        super().configure(*args, **kwargs)

    def observe(self, cpu, address, size, data):
        name = self.names[address]
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(self.calls[name])
        )
        if name in RESET_NAMES:
            self.reset_events.append(
                reset_event(name, args, lambda at, length: get(self, at, length))
            )
        if name in MAP_NAMES:
            self.map_events.append((MAP_NAMES[name], *args))
        super().observe(cpu, address, size, data)


def state_for(machine, objective=0, map_index=0, salt=37):
    s = machine.symbols
    state = placement_state(machine, objective)
    base = s["TrialEditorMissionData"]
    del state[s["TrialMissionHeaderData"] - 8]
    del state[s["TrialMapPlacements"] - 164]
    state[base - 8] = bytearray(
        b"\x69" * 8 + bytes((i * 29 + salt) & 255 for i in range(0x2000)) + b"\x96" * 8
    )
    layout = s["TrialMapLayout"]
    state[layout - 8] = bytearray(
        b"\x69" * 8
        + bytes((i * 17 + salt) & 255 for i in range(1024 * 12))
        + b"\x96" * 8
    )
    half(state, base + 0x204, map_index)
    half(state, base + 0x206, 0xA5B0 | objective)
    indices = (-32768, -2, -1, 0, 1, 2, 32767)
    # Signed map indexing is intentionally unchecked in the original.
    for n, index in enumerate(indices):
        at = s["TrialEditorActorKinds"] + index * 4
        state[at] = bytearray(struct.pack("<I", KINDS + n * 64))
    state[KINDS - 8] = bytearray(
        b"\x69" * 8
        + bytes((i * 13 + salt) & 255 for i in range(len(indices) * 64))
        + b"\x96" * 8
    )
    return state


class Expected:
    def __init__(self, symbols, state, mutations=None):
        self.s = symbols
        self.state = {at: bytearray(data) for at, data in state.items()}
        self.mutations = mutations or {}
        self.events, self.indices = [], Counter()

    def value(self, at, fmt="<B"):
        return struct.unpack(fmt, peek(self.state, at, struct.calcsize(fmt)))[0]

    def emit(self, name, *args):
        self.events.append(
            reset_event(name, args, lambda at, size: peek(self.state, at, size))
        )
        index = self.indices[name]
        self.indices[name] += 1
        for at, data in self.mutations.get((name, index), ()):
            patch(self.state, at, data)

    def clear(self, at, size):
        self.emit("memset", at, 0, size)
        patch(self.state, at, bytes(size))

    def placements(self, reset):
        self.emit("ResetTrialMissionPlacements", reset)
        state, s = self.state, self.s
        base = s["TrialMapPlacements"]
        if short(reset):
            for i in range(1024):
                patch(state, s["TrialMapLayout"] + i * 12 + 11, b"\xff")
            for i in range(20):
                at = base + i * 164
                patch(state, at, b"\xff")
                patch(state, at + 3, b"\x01")
                self.clear(at + 4, 160)
                patch(state, at + 2, b"\0")
                patch(state, at + 1, b"\0")
            patch(state, base, bytes((0, 4, 2, 1, 0x88)))
        objective = self.value(s["TrialEditorMissionData"] + 0x206, "<H") & 15
        selections = {1: (9,), 2: (9,), 3: (1, 2), 4: (0, 3), 5: (0, 5), 6: (6, 7, 8)}
        count = 1 if objective == 0 else len(selections.get(objective, ()))
        if objective == 0:
            patch(state, base + 164, b"\xed")
        elif objective != 2 or short(reset):
            for i, index in enumerate(selections.get(objective, ()), 1):
                theme = self.value(s["TrialEditorMissionData"] + 0x204, "<h")
                kinds = self.value(s["TrialEditorActorKinds"] + theme * 4, "<I")
                kind = self.value(kinds + index)
                if objective == 2:
                    # Kind is read before coordinates change, but stored afterward.
                    patch(state, base + 165, bytes((4, 7, 1, 0x88)))
                patch(state, base + i * 164, bytes((kind,)))
        if short(reset) and objective != 2:
            columns = {1: (4,), 2: (3, 6), 3: (2, 4, 6)}.get(count, ())
            for i, column in enumerate(columns, 1):
                patch(state, base + i * 164 + 1, bytes((column, 7, 1, 0x88)))
        return count + 1

    def reset(self):
        state, base = self.state, self.s["TrialEditorMissionData"]
        self.clear(base, 0x2000)
        for offset in (0x264, 0x254, 0x244):
            word(state, base + offset, -1)
        for i in range(1024):
            patch(state, base + 0x281 + i * 2, b"\x3f")
        half(state, base + 0x274, 3)
        self.placements(1)

    def check(self, machines, before, entry, *args, result=None, retained=False):
        for machine in machines:
            machine.mutations = self.mutations
            machine.configure({} if retained else before)
            value = machine.checked_call(self.s[entry], *args)
            if result is not None and value != result:
                raise ValueError(f"{entry}: return {value} != {result}")
            if machine.reset_events != self.events:
                difference = next(
                    (i, a, b)
                    for i, (a, b) in enumerate(
                        itertools.zip_longest(machine.reset_events, self.events)
                    )
                    if a != b
                )
                raise ValueError(f"{entry}: boundary differs {difference}")
        verify(machines, self.state)


def scalar_cases(machines, component):
    s, count = component.symbols, 0
    for objective, reset, theme in itertools.product(
        range(16), (0, 1, -1, 0x10000, 0x10001, 0x8000), (-1, 0, 2)
    ):
        state = state_for(component, objective, theme, objective * 19 + reset)
        oracle = Expected(s, state)
        result = oracle.placements(reset)
        oracle.check(
            machines, state, "ResetTrialMissionPlacements", reset, result=result
        )
        count += 1
    for objective, theme, reset in itertools.product(range(7), (-32768, 32767), (0, 1)):
        state = state_for(component, objective, theme)
        oracle = Expected(s, state)
        result = oracle.placements(reset)
        oracle.check(
            machines, state, "ResetTrialMissionPlacements", reset, result=result
        )
        count += 1
    for salt in (0, 1, 79, 255):
        state = state_for(component, salt=salt)
        oracle = Expected(s, state)
        oracle.reset()
        oracle.check(machines, state, "ResetTrialMissionData")
        count += 1
    return count


def alias_cases(machines, component):
    s, count = component.symbols, 0
    for objective, reset, offset in itertools.product(
        range(1, 7), (0, 1), range(-9, 5)
    ):
        state = state_for(component, objective)
        word(state, s["TrialEditorActorKinds"], s["TrialMapPlacements"] + 164 + offset)
        oracle = Expected(s, state)
        result = oracle.placements(reset)
        oracle.check(
            machines, state, "ResetTrialMissionPlacements", reset, result=result
        )
        count += 1
    return count


def mutation_cases(machines, component):
    s, count = component.symbols, 0
    for full, objective, index in itertools.product(
        (False, True), range(16), (0, 9, 19)
    ):
        state = state_for(component)
        slot = s["TrialMapPlacements"] + index * 164
        mutations = {
            ("memset", index + int(full)): (
                (slot, bytes((47, 25, 26, 9))),
                (slot + 4, b"\x12" * 160),
                (s["TrialEditorMissionData"] + 0x204, struct.pack("<hH", 2, objective)),
                (s["TrialMapLayout"] + 11, b"\x73"),
            )
        }
        oracle = Expected(s, state, mutations)
        if full:
            oracle.reset()
            oracle.check(machines, state, "ResetTrialMissionData")
        else:
            result = oracle.placements(1)
            oracle.check(
                machines, state, "ResetTrialMissionPlacements", 1, result=result
            )
        count += 1
    return count


def carried_setups(machines, component):
    s, count = component.symbols, 0
    kinds = (
        (0x10, 0x11, 3, 4, 5, 0x60, 7, 8, 9, 0x17),
        (0x10, 0x11, 0x60, 0x17, 5, 0x93, 0x10, 0x11, 0x92, 0x90),
        (0x10, 0x11, 0x17, 0x60, 5, 6, 0x60, 0x17, 8, 9),
    )
    for objective, theme, motion in itertools.product(range(7), range(3), (-1, 0)):
        state = state_for(component)
        start = s["TrialMapLayout"] - 8
        end = s["TrialTerrainDefinitions"] + 64 * 4 + 8
        state[start].extend(b"\xa7" * (end - start - len(state[start])))
        patch(state, s["TrialTerrainGroups"], bytes(36 * 20))
        half(state, s["TrialTerrainGroups"] + 2, 2)
        half(state, s["TrialTerrainGroups"] + 4, 1)
        half(state, s["TrialTerrainGroups"] + 6, 0)
        half(state, s["TrialTerrainModelCount"], 1)
        patch(state, s["TrialTerrainDefinitions"], bytes(64 * 4))
        # Dry ground, positive-height action surfaces and forced support replacement.
        action, heights = ((1, 0), (0x400, 0x0307), (0x5000, 0x0802))[theme]
        patch(
            state,
            s["TrialTerrainDefinitions"],
            struct.pack("<4H", action, heights, 1, 0x100),
        )
        word(state, s["TrialEditorActorKinds"] + theme * 4, KINDS)
        patch(state, KINDS, bytes(kinds[theme]))

        oracle = Expected(s, state)
        oracle.reset()
        oracle.check(machines, state, "ResetTrialMissionData")
        state = oracle.state
        # The settings controller selects the objective/theme between reset calls.
        half(state, s["TrialEditorMissionData"] + 0x204, theme, machines)
        half(state, s["TrialEditorMissionData"] + 0x206, objective, machines)
        oracle = Expected(s, state)
        result = oracle.placements(1)
        oracle.check(
            machines,
            state,
            "ResetTrialMissionPlacements",
            1,
            result=result,
            retained=True,
        )

        decoded = MapExpected((), component, s, oracle.state)
        decoded.decode(s["TrialPackedMap"])
        for machine in machines:
            machine.configure({})
            machine.checked_call(s["DecodeTrialMap"], s["TrialPackedMap"])
            if machine.map_events != decoded.events:
                raise ValueError("retained reset/map decoding call order differs")
        verify(machines, decoded.state)

        placed = PlacementExpected(machines, component, decoded.state)
        placed.motion_result = motion
        placed.setup()
        for machine in machines:
            machine.motion_result = motion
            machine.configure({})
            machine.checked_call(s["SetupTrialMissionActors"])
            if machine.placement_events != placed.events:
                raise ValueError("retained reset/map/actor setup call order differs")
        verify(machines, placed.state)
        count += 1
    return count


def sources(symbols):
    pack = placement_sources(symbols)
    units = json.loads((ROOT / "config/units.json").read_text())["trial.exe"]
    variant = next(
        u for u in units if "FindTrialTerrainVariant" in u.get("functions", ())
    )
    for offset, path, name, gp, rodata in (
        (0, "src/trial.exe/mission_data_reset.c", "ResetTrialMissionData", (), None),
        (
            0x1000,
            "nonmatching/trial.exe/mission_placement_reset.c",
            "ResetTrialMissionPlacements",
            (),
            SOURCE_ARENA + 0xC000,
        ),
        (
            0x3000,
            "nonmatching/trial.exe/map_decode.c",
            "DecodeTrialMap",
            ("TrialLayoutObjectCount", "TrialPlacementCount"),
            None,
        ),
        (
            0x4000,
            variant["source"],
            "FindTrialTerrainVariant",
            variant.get("gp_externs", ()),
            None,
        ),
    ):
        at = SOURCE_ARENA + offset
        code = compile_fixture(
            ROOT / path, at, gp, target="trial.exe", rodata_address=rodata
        )
        pack.append((at, code, [(name, 0)]))
    return pack


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    module, rebuilt_module = verified_images("trial/datamng.bin", specs)
    symbols = bindings()
    symbols["MemoryBase"] = 0x800DB000
    symbols.update(
        {
            name: int(at, 16)
            for name, at in re.findall(
                r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
                (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
            )
        }
    )
    pack = sources(symbols)
    machines = [
        MissionDataMachine(original, module, symbols),
        MissionDataMachine(rebuilt, rebuilt_module, symbols),
        MissionDataMachine(rebuilt, rebuilt_module, symbols, pack),
    ]
    component = MissionDataMachine(original, module, symbols)
    for label, check in (
        ("scalar resets/objectives", scalar_cases),
        ("aliased kind lists", alias_cases),
        ("live clearing boundaries", mutation_cases),
        ("retained reset/map/actor setups", carried_setups),
    ):
        print(
            f"Trial mission data {label}: {check(machines, component)} cases pass",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
