#!/usr/bin/env python3
"""Check the complete trial mission loop and its actor-lifecycle helpers.

Original, rebuilt and independently linked C run from entry through return or
the executable handoff. The three actor helpers, SDK formatting/clearing,
direction arithmetic and RNG execute. Resource, simulation, HUD, device and
presentation replies are supplied. These are bounded instruction fixtures,
not ordinary-play recordings or proof of rendered output/resource lifetimes.
"""

from collections import Counter
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_campaign import BoundaryStop
from check_effect_pool import patch, word
from check_geometry import ROOT, SOURCE_ARENA, short
from check_graphics import get, put
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings

SAVE, STATS, SEED = 0x80010000, 0x800107E0, 0x800CBE38
ACTOR, POSITION, SCROLL, FILE = 0x80120008, 0x80130008, 0x80140008, 0x80141008
STRIDE, COUNT = 0x200, 6
HELPERS, CODE, RODATA = SOURCE_ARENA, SOURCE_ARENA + 0x1000, SOURCE_ARENA + 0x9000
GP = (
    "TrialElapsedTicks",
    "TrialRemainingEnemies",
    "TrialMissionMode",
    "TrialProtectionPhase",
)
CALLS = {
    "LoadModule": 1,
    "InitTerrain": 1,
    "LoadMissionSound": 2,
    "LoadXaArchive": 2,
    "ShowMissionLoading": 1,
    "BuildTrialTerrainModels": 0,
    "sprintf": 4,
    "LoadFilePack": 1,
    "LoadFile": 1,
    "LoadTimBundle": 1,
    "InitMissionEquipment": 0,
    "InitEffects": 1,
    "InitMissionItems": 0,
    "InitTrialMissionHud": 0,
    "InitMapEffects": 1,
    "LoadMotion": 2,
    "BuildTrialCollisionMap": 0,
    "LoadMissionActors": 2,
    "SetupTrialMissionActors": 0,
    "CreateTextureScrollEffect": 0,
    "InitCamera": 1,
    "RefreshActorItemSelection": 1,
    "UpdateActorActivation": 0,
    "memset": 3,
    "ResetPadActuators": 0,
    "ReadPadPorts": 0,
    "UpdateCamera": 0,
    "UpdateAndDrawActors": 0,
    "DrawTrialTerrain": 0,
    "UpdateItems": 0,
    "DrawEffects": 0,
    "DrawTrialMissionHud": 0,
    "DrawTrialTimeNotice": 0,
    "DrawTrialMissionTimer": 0,
    "PlayActorSound": 2,
    "StopXaTrack": 0,
    "DrawTrialPauseImage": 3,
    "VSync": 1,
    "LaunchExecutable": 2,
    "PlaySoundEffect": 2,
    "PlayXaTrack": 1,
    "PresentFrame": 1,
    "ComputeActorCollisions": 0,
    "CountTrialRemainingEnemies": 1,
    "GetDirection": 3,
    "ResetTrialFailurePrompt": 1,
    "ShowTrialTimeNotice": 1,
    "StopTrialActorThinking": 0,
    "rand": 0,
    "DrawPatternedScreenBlend": 4,
    "DrawTrialFailurePrompt": 0,
    "SetPadVibration": 4,
    "ClearMapEffects": 1,
    "FreeTrialActorPatrols": 0,
    "vfree": 1,
    "CreateActor": 2,
    "FreeTrialMap": 0,
    "ResetEffectSystem": 1,
    "FreeMissionItems": 0,
}
EXECUTE = {
    "sprintf",
    "memset",
    "GetDirection",
    "rand",
    "CountTrialRemainingEnemies",
    "StopTrialActorThinking",
    "FreeTrialActorPatrols",
}


def read(machine, address, fmt="<i"):
    return struct.unpack(fmt, get(machine, address, struct.calcsize(fmt)))[0]


def store(machine, address, value, fmt="<I"):
    put(
        machine,
        address,
        struct.pack(fmt, value & ((1 << (8 * struct.calcsize(fmt))) - 1)),
    )


class MissionMachine(ThinkingMachine):
    calls = CALLS
    execute = EXECUTE

    def __init__(self, image, symbols, sources=()):
        super().__init__(image, gp=0x80083A44, sqrt_address=symbols["SquareRoot0"])
        self.symbols, self.routes, self.names = symbols, {}, {}
        for at, code, entries in sources:
            self.load_source(at, code, entries)
            for name, offset in entries:
                original, destination = symbols[name], at + offset
                self.routes[original] = destination
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
                )
        for name in self.calls:
            at = self.routes.get(symbols[name], symbols[name])
            self.names[at] = name
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])

    def call(self, address, *args, instruction_limit=2000000):
        return super().call(address, *args, instruction_limit=instruction_limit)

    def configure(self, state, callback=None, pads=(), prompt=0, stop=None):
        for at, data in state.items():
            put(self, at, bytes(data))
        put(self, 0x801FE000, b"\xa5" * 0x1000)
        self.state, self.callback = state, callback
        self.events, self.indices = [], Counter()
        self.pads, self.prompt, self.stop = list(pads), prompt, stop
        self.frame, self.prompt_seen = -1, False

    def snapshot(self):
        s = self.symbols
        return (
            get(self, s["TrialElapsedTicks"], 12),
            get(self, s["GameTick"], 4),
            get(self, s["PadButtonMapping"], 4),
            get(self, s["TerrainEffectsDisabled"], 2),
            get(self, STATS, 16),
            get(self, s["SoundEffectNote"], 2),
            get(self, s["CameraMode"], 16),
            get(self, SEED, 4),
            tuple(
                (
                    get(self, ACTOR + i * STRIDE, 12),
                    get(self, ACTOR + i * STRIDE + 224, 16),
                )
                for i in range(COUNT)
            ),
        )

    def observe(self, cpu, address, size, data):
        name, s = self.names[address], self.symbols
        index = self.indices[name]
        self.indices[name] += 1
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(self.calls[name])
        )
        if name == "UpdateCamera":
            self.frame += 1
            if self.frame > 900:
                raise ValueError("bounded trial mission did not terminate")
        if name == "PresentFrame" and args == (2,):
            store(self, s["GameTick"], read(self, s["GameTick"]) + 1)
        if self.callback:
            self.callback(self, name, index)
        if name == "sprintf":
            args = (*args[1:], read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16))
        elif name == "memset" and 0x801FE000 <= args[0] < 0x801FF000:
            args = ("previous_events", *args[1:])
        elif name == "LoadFilePack" and args[0]:
            args = (get(self, args[0], 64).split(b"\0", 1)[0],)
        self.events.append((name, args, self.snapshot()))
        if name == "LaunchExecutable":
            raise BoundaryStop(name)
        if self.stop and self.stop == (name, index):
            raise BoundaryStop(self.stop)
        if name in self.execute:
            return
        result = 0
        if name == "ReadPadPorts":
            result = (
                self.pads.pop(0)
                if self.pads
                else self.prompt
                if self.prompt_seen
                else 0
            )
        elif name == "LoadFile":
            result = FILE + index * 32
        elif name == "CreateTextureScrollEffect":
            result = SCROLL
        elif name == "DrawTrialFailurePrompt":
            self.prompt_seen = True
        elif name == "InitCamera":
            store(self, s["CameraActor"], args[0])
        for index, register in enumerate(
            (
                *(mips.UC_MIPS_REG_A0 + i for i in range(4)),
                *(mips.UC_MIPS_REG_T0 + i for i in range(8)),
                mips.UC_MIPS_REG_T8,
                mips.UC_MIPS_REG_T9,
                mips.UC_MIPS_REG_V1,
                mips.UC_MIPS_REG_HI,
                mips.UC_MIPS_REG_LO,
            )
        ):
            cpu.reg_write(register, 0x13570000 + 17 * index)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initial(machine, *, objective=7, mode=0, theme=0, character=0, controls=0):
    s = machine.symbols
    spans = (
        (SAVE, 0x830),
        (0x80083A30, 0x900),
        (s["Actors"] - 8, COUNT * 4 + 16),
        (s["TrialMissionHeaderData"] - 8, 0x220),
        (s["TrialMissionPackPath"] - 8, 80),
        (s["PlayerSpotter"] - 8, 20),
        (s["TrialItemCarriers"] - 8, 32),
        (SEED - 8, 20),
        (SCROLL - 8, 40),
    )
    state = {at: bytearray(get(machine, at, length)) for at, length in spans}
    for i in range(COUNT):
        at, position = ACTOR + i * STRIDE, POSITION + i * 64
        state[at - 8] = bytearray(b"\x69" * 8 + bytes(360) + b"\x96" * 8)
        state[position - 8] = bytearray(b"\x69" * 8 + bytes(24) + b"\x96" * 8)
        word(state, s["Actors"] + i * 4, at)
        word(state, at, 0xABC00018)
        patch(state, at + 4, bytes([0x10, 0, 0, 0]))
        half(state, at + 8, 100)
        half(state, at + 14, 1700)
        word(state, at + 44, position)
        word(state, at + 48, position + 16)
        word(state, at + 224, 0x800CF458)
        half(state, position + 18, i * 137)
    word(state, s["PlayerActor"], ACTOR)
    word(state, s["PlayerSpotter"], ACTOR + STRIDE)
    half(state, s["ActorCount"], COUNT)
    half(state, s["TrialMissionMode"], mode)
    half(state, s["TrialRemainingEnemies"], 91)
    half(state, s["SoundEffectNote"], 36)
    half(state, s["XaPlaybackState"], -1)
    word(state, s["LastAllocation"], 0x80100008)
    patch(state, s["TrialMissionHeaderData"], bytes(0x20C))
    half(state, s["TrialMissionHeaderData"] + 0x204, theme)
    half(state, s["TrialMissionHeaderData"] + 0x206, objective)
    patch(state, SAVE + 0x7BC, bytes([character]))
    patch(state, SAVE + 13, bytes([controls]))
    patch(state, s["TrialItemCarriers"], bytes(16))
    patch(state, SEED - 8, b"\x69" * 8 + struct.pack("<I", 0x123456) + b"\x96" * 8)
    patch(state, SCROLL - 8, b"\x69" * 8 + b"\xa5" * 24 + b"\x96" * 8)
    return state


def run_case(
    machines,
    state,
    *,
    entry="RunTrialMission",
    args=(),
    callback=None,
    pads=(),
    prompt=0,
    stop=None,
    result=None,
    label="",
):
    records = []
    for machine in machines:
        machine.configure(state, callback, pads, prompt, stop)
        try:
            value = machine.checked_call(machine.symbols[entry], *args)
        except BoundaryStop as ended:
            value = ended.args[0]
        if result is not None and value != result:
            raise ValueError(f"{label}: result {value!r} != {result!r}")
        record = (
            value,
            machine.events[:],
            {at: get(machine, at, len(data)) for at, data in state.items()},
        )
        for i in range(COUNT):
            for at in (ACTOR + i * STRIDE, POSITION + i * 64):
                contents = record[2][at - 8]
                if contents[:8] != b"\x69" * 8 or contents[-8:] != b"\x96" * 8:
                    raise ValueError(f"{label}: actor/vector guard changed")
        seed = 0x123456
        for _ in events(record, "rand"):
            seed = (seed * 0x41C64E6D + 12345) & 0xFFFFFFFF
        if field(record, SEED, "<I") != seed:
            raise ValueError(f"{label}: SDK RNG order/state changed")
        if records and record != records[0]:
            for index, (actual, expected) in enumerate(zip(record[1], records[0][1])):
                if actual != expected:
                    raise ValueError(
                        f"{label}: boundary {index} differs: {actual} != {expected}"
                    )
            if len(record[1]) != len(records[0][1]):
                raise ValueError(f"{label}: boundary counts differ")
            for at in state:
                if record[2][at] != records[0][2][at]:
                    raise ValueError(f"{label}: owned region {at:#x} differs")
            raise ValueError(f"{label}: result differs")
        records.append(record)
    return records[0]


def events(record, name):
    return [args for event, args, snapshot in record[1] if event == name]


def field(record, address, fmt="<i"):
    for at, data in record[2].items():
        if at <= address and address + struct.calcsize(fmt) <= at + len(data):
            return struct.unpack_from(fmt, data, address - at)[0]
    raise ValueError(f"unowned field {address:#x}")


def helper_cases(machines):
    s, cases = machines[0].symbols, 0
    for objective, tick, force in itertools.product(
        (0, 1, 15, 16),
        (-21, -20, -1, 0, 1, 9, 10, 11, 2147483647, -2147483648),
        (0, 1, -1, 65536, 65537),
    ):
        state = initial(machines[0], objective=objective)
        kinds, health = (0, 0x10, 0xED, 0x60, 0x25, 0x25), (100, 100, 1, 100, 0, 1)
        for i, (kind, hp) in enumerate(zip(kinds, health)):
            patch(state, ACTOR + i * STRIDE + 4, bytes([kind]))
            half(state, ACTOR + i * STRIDE + 8, hp)
        word(state, s["GameTick"], tick)
        record = run_case(
            machines,
            state,
            entry="CountTrialRemainingEnemies",
            args=(force,),
            label=f"count {objective, tick, force}",
        )
        expected = (
            91 if short(force) == 0 and tick % 10 == 0 else 1 + int(objective & 15 != 0)
        )
        if field(record, s["TrialRemainingEnemies"], "<h") != expected:
            raise ValueError("enemy count changed its tick/short/kind/health gates")
        cases += 1
    for count, owner in itertools.product((-32768, -1, 0, 1, COUNT), (0, COUNT - 1)):
        state = initial(machines[0])
        half(state, s["ActorCount"], count)
        word(state, s["PlayerActor"], ACTOR + owner * STRIDE)
        record = run_case(machines, state, entry="StopTrialActorThinking")
        for i in range(COUNT):
            flags = 0xABC00008 if i < count else 0xABC00018
            thinking = s["IgnoreActorInput"] if i == owner or i < count else 0x800CF458
            if (
                field(record, ACTOR + i * STRIDE, "<I"),
                field(record, ACTOR + i * STRIDE + 224, "<I"),
            ) != (flags, thinking):
                raise ValueError("trial stop changed ownership/count behavior")
        cases += 1
    for kind, health, objective in itertools.product(
        (0, 15, 16, 31, 32, 96, 111, 127, 237, 239, 255),
        (-32768, -1, 0, 1, 32767),
        (0, 1),
    ):
        state = initial(machines[0], objective=objective)
        patch(state, ACTOR + STRIDE + 4, bytes([kind]))
        half(state, ACTOR + STRIDE + 8, health)
        record = run_case(
            machines, state, entry="CountTrialRemainingEnemies", args=(1,)
        )
        excluded = (
            kind in (*range(16, 32), *range(96, 112)) or objective == 0 and kind == 237
        )
        if field(record, s["TrialRemainingEnemies"], "<h") != int(
            health > 0 and not excluded
        ):
            raise ValueError("enemy count lost signed health or kind boundaries")
        cases += 1
    for count, change in itertools.product((-1, 0, 1, 2, COUNT), (False, True)):
        state = initial(machines[0])
        half(state, s["ActorCount"], count)
        for i in range(COUNT):
            word(state, ACTOR + i * STRIDE + 220, 0 if i == 2 else 0x80150000 + i * 16)

        def freed(machine, name, index):
            if change and name == "vfree" and index == 0:
                store(machine, s["ActorCount"], COUNT, "<H")
                store(machine, ACTOR + 3 * STRIDE + 220, 0x80151110)

        record = run_case(
            machines, state, entry="FreeTrialActorPatrols", callback=freed
        )
        used = COUNT if count > 1 and change else max(1, count)
        expected = [
            (0x80151110 if i == 3 and change else 0x80150000 + i * 16,)
            for i in range(1, used)
            if i != 2
        ]
        if events(record, "vfree") != expected:
            raise ValueError("patrol cleanup lost ordered live count/pointer reloads")
        cases += 1
    return cases


def check_cleanup(record, s, result, mode):
    cleanup = [
        "StopXaTrack",
        "SetPadVibration",
        "InitTerrain",
        "ClearMapEffects",
        "LoadMissionSound",
        "FreeTrialActorPatrols",
        "CreateActor",
        "FreeTrialMap",
        "ResetEffectSystem",
        "FreeMissionItems",
        "LoadFilePack",
    ]
    if mode == 0 or mode == 1 and result == 0:
        cleanup.append("LoadMissionSound")
    names = [name for name, args, snapshot in record[1]]
    if names[-len(cleanup) :] != cleanup:
        raise ValueError("trial cleanup ordering changed")
    if (
        field(record, s["LastAllocation"], "<I") != 0
        or field(record, s["PadButtonMapping"], "<I") != s["GamePadButtonMapping"]
        or field(record, STATS + 12) != field(record, s["TrialElapsedTicks"])
    ):
        raise ValueError(
            "trial cleanup did not retain time/reset allocation and controls"
        )


def mission_cases(machines):
    s, cases, frames = machines[0].symbols, 0, 0
    for objective, theme, controls in itertools.product(
        range(7), (0, 3, 10, 11, 12), (0, 3)
    ):
        state = initial(
            machines[0],
            objective=objective,
            theme=theme,
            character=objective % 3,
            controls=controls,
        )
        if objective == 1:
            half(state, ACTOR + STRIDE + 8, 0)
        if objective == 5:
            word(state, s["TrialItemCarriers"], ACTOR)
        if objective == 6:
            for i in (1, 2, 3):
                word(state, s["TrialItemCarriers"] + i * 4, ACTOR)
        record = run_case(
            machines, state, result=0, label=f"success {objective, theme, controls}"
        )
        check_cleanup(record, s, 0, 0)
        if events(record, "ShowMissionLoading") != [
            (i,) for i in (*range(9), 0xFFFFFFFF)
        ]:
            raise ValueError(
                "mission initialization did not traverse all loading steps"
            )
        if theme == 3:
            wanted = struct.pack(
                "<10h3B", 0, 0, 16, 64, 560, 192, 768, 0, 0, -6, 0, 0, 0
            )
            data = record[2][SCROLL - 8]
            if data != b"\x69" * 8 + wanted + b"\xa5" + b"\x96" * 8:
                raise ValueError("theme-three texture scroll initialization differs")
        elif events(record, "CreateTextureScrollEffect"):
            raise ValueError("another theme created the texture scroll")
        fades = events(record, "DrawPatternedScreenBlend")
        if fades != [(min(i * 8, 255), 0, 2, 1) for i in range(1, 33)]:
            raise ValueError("success fade does not retain all 32 steps")
        frames += len(events(record, "UpdateCamera"))
        cases += 1

    for reason, mode, prompt in itertools.product(
        ("death", "timeout", "stealth", "quit"), (0, 1, 2), (8, 0x2000)
    ):
        objective = 0x17 if reason == "stealth" else 7
        state = initial(machines[0], objective=objective, mode=mode, controls=2)
        if reason == "death":
            half(state, ACTOR + 8, 0)
            half(state, ACTOR + 124, -32768)
        if reason == "timeout":
            half(state, s["TrialMissionHeaderData"] + 0x20A, 1)

        def failure(machine, name, index):
            if name == "ComputeActorCollisions" and index == 0:
                if reason == "stealth":
                    store(machine, STATS + 8, 1, "<B")
                elif reason == "timeout":
                    store(machine, s["GameTick"], 30)

        result = 0 if mode == 1 and prompt == 8 else 1
        record = run_case(
            machines,
            state,
            callback=failure,
            result=result,
            pads=(8, 0, 0x4000) if reason == "quit" else (),
            prompt=prompt,
            label=f"failure {reason, mode, prompt}",
        )
        check_cleanup(record, s, result, mode)
        if field(record, STATS + 1, "<B") != (255 if result == 0 else 0):
            raise ValueError("retry/back selection returned the wrong saved outcome")
        if reason == "quit" and field(record, s["TerrainEffectsDisabled"], "<h") != 0:
            raise ValueError("manual quit incorrectly disabled terrain effects")
        if mode == 1 and not events(record, "DrawTrialFailurePrompt"):
            raise ValueError("retry mode never reached its prompt")
        if mode != 1 and events(record, "DrawTrialFailurePrompt"):
            raise ValueError("non-retry mode drew the retry prompt")
        frames += len(events(record, "UpdateCamera"))
        cases += 1
    return cases, frames


def edge_cases(machines):
    s, cases = machines[0].symbols, 0
    stop = ("ReadPadPorts", 1)
    # Each case starts at the real entry and stops at the next input acquisition.
    # The full lifetimes above separately check the ensuing scenes/teardown.
    for axis, distance in itertools.product(
        (0, 8), (-2147483647, -1801, -1800, -1799, 0, 1799, 1800, 1801, 2147483647)
    ):
        state = initial(machines[0], objective=0)
        word(state, POSITION + 64 + axis, distance)
        record = run_case(
            machines, state, stop=stop, result=stop, label=f"proximity {axis, distance}"
        )
        if len(events(record, "GetDirection")) != (2 if abs(distance) < 1800 else 0):
            raise ValueError("objective proximity lost its strict signed boundary")
        cases += 1
    for player_y, target_y in itertools.product(
        (-1001, -1000, -999, 0, 999, 1000, 1001), repeat=2
    ):
        state = initial(machines[0], objective=0)
        word(state, POSITION + 4, player_y)
        word(state, POSITION + 68, target_y)
        record = run_case(
            machines,
            state,
            stop=stop,
            result=stop,
            label=f"height buckets {player_y, target_y}",
        )
        if len(events(record, "GetDirection")) != (
            2 if int(player_y / 1000) == int(target_y / 1000) else 0
        ):
            raise ValueError("objective height buckets lost truncation toward zero")
        cases += 1
    for flags, action, height, health in (
        (0, 0, -1700, 100),
        (0, 0, -1699, 100),
        (0, 10, 0, 100),
        (0x1000, 0, 0, 100),
        (0x1000, 4, 0, 100),
        (0, 0, 0, 0),
    ):
        state = initial(machines[0], objective=0)
        word(state, ACTOR, flags)
        patch(state, ACTOR + 5, bytes([action]))
        word(state, ACTOR + 272, height)
        half(state, ACTOR + 8, health)
        record = run_case(machines, state, stop=stop, result=stop)
        succeeds = (
            height != -1700 and action != 10 and (not flags & 0x1000 or action == 4)
        )
        if len(events(record, "GetDirection")) != (2 if succeeds else 0):
            raise ValueError(
                "reach-objective actor gate changed, including missing death gate"
            )
        cases += 1
    for angle, tick in itertools.product(
        (-32768, -301, -300, 0, 300, 301, 32767), (-60, -1, 0, 59, 60)
    ):
        state = initial(machines[0], objective=4)
        half(state, ACTOR + STRIDE + 150, angle)

        def escort(machine, name, index):
            if name == "ComputeActorCollisions" and index == 0:
                store(machine, s["TrialProtectionPhase"], 2, "<H")
                store(machine, s["GameTick"], tick)

        record = run_case(machines, state, callback=escort, stop=stop, result=stop)
        # Negative tick is clamped before the escort state is evaluated.
        expected = 3 if abs(angle) < 301 and max(tick, 0) % 60 == 0 else 2
        if field(record, s["TrialProtectionPhase"], "<h") != expected:
            raise ValueError("escort orientation/tick transition changed")
        cases += 1
    for wait in (0, 1, -1, 32767):
        state = initial(machines[0], objective=4)
        half(state, ACTOR + STRIDE + 218, wait)

        def escort_start(machine, name, index):
            if name == "ComputeActorCollisions" and index == 0:
                store(machine, s["TrialProtectionPhase"], 1, "<H")

        record = run_case(
            machines, state, callback=escort_start, stop=stop, result=stop
        )
        expected = s["IgnoreActorInput"] if wait == 0 else s["ThinkActorPatrol"]
        if (
            field(record, s["TrialProtectionPhase"], "<h") != 2
            or field(record, ACTOR + STRIDE + 224, "<I") != expected
        ):
            raise ValueError("escort patrol wait did not select its retained handler")
        cases += 1
    for tick, limit, loop in (
        (108000, 0, 0),
        (108001, 0, 0),
        (108001, 0, 1),
        (107999, 0, 1),
        (29, 1, 0),
        (30, 1, 0),
        (0, -1, 0),
        (32767 * 30 - 1, 32767, 0),
        (32767 * 30, 32767, 0),
    ):
        state = initial(machines[0])
        half(state, s["TrialMissionHeaderData"] + 0x20A, limit)
        half(state, ACTOR + 124, loop)

        def elapsed(machine, name, index):
            if name == "ComputeActorCollisions" and index == 0:
                store(machine, s["GameTick"], tick)

        record = run_case(machines, state, callback=elapsed, stop=stop, result=stop)
        failed = (tick > 108000 or limit != 0 and tick >= limit * 30) and (
            loop != 0 or limit != 0
        )
        if len(events(record, "StopTrialActorThinking")) != int(failed):
            raise ValueError("trial time limit/animation gate changed")
        cases += 1

    state = initial(machines[0])

    def counters(machine, name, index):
        if name == "ComputeActorCollisions" and index == 0:
            put(machine, STATS + 6, bytes([1, 1, 1, 1]))
            store(machine, s["GameTick"], 100)

    record = run_case(
        machines,
        state,
        callback=counters,
        stop=("ReadPadPorts", 4),
        result=("ReadPadPorts", 4),
    )
    if (
        events(record, "ShowTrialTimeNotice") != [(3,), (1,), (0,), (2,)]
        or field(record, s["TrialElapsedTicks"]) != 703
    ):
        raise ValueError("time-event priority or carried penalties/bonuses changed")
    cases += 1

    state = initial(machines[0])
    half(state, ACTOR + 8, 0)
    record = run_case(
        machines, state, stop=("ReadPadPorts", 4), result=("ReadPadPorts", 4)
    )
    if len(events(record, "StopTrialActorThinking")) != 3:
        raise ValueError("unfinished death animation lost repeated thinking suspension")
    cases += 1

    for pause, release in ((True, False), (False, False), (False, True)):
        state = initial(machines[0], objective=7 if pause else 4)
        pads = [8] if pause else []
        if release:
            pads += [9] * 59 + [0]
        pads += [9] * 60
        record = run_case(machines, state, pads=pads, result="LaunchExecutable")
        if events(record, "LaunchExecutable") != [(s["MenuExecutablePath"], 0)] or len(
            events(record, "ReadPadPorts")
        ) != len(pads):
            raise ValueError("held-reset threshold, release or executable path changed")
        if bool(events(record, "VSync")) != pause:
            raise ValueError("reset case used the wrong pause path")
        cases += 1

    state = initial(machines[0], objective=1, controls=1)
    half(state, ACTOR + STRIDE + 8, 0)
    record = run_case(machines, state, pads=(0x10008, 0, 8), result=0)
    check_cleanup(record, s, 0, 0)
    if events(record, "PlayActorSound") != [(0, 0), (0, 1)]:
        raise ValueError(
            "pause resume lost signed-short input narrowing or sound order"
        )
    cases += 1

    for objective in (0, 3, 4, 5):
        for altered in ("player", "rotation", "actors"):
            state = initial(machines[0], objective=objective)
            word(state, s["TrialItemCarriers"], ACTOR)

            def mutate(machine, name, index):
                if objective == 4 and name == "ComputeActorCollisions" and index == 0:
                    store(machine, s["TrialProtectionPhase"], 3, "<H")
                if name == "GetDirection" and index == 0:
                    if altered == "player":
                        store(machine, s["PlayerActor"], ACTOR + 3 * STRIDE)
                    elif altered == "rotation":
                        store(machine, ACTOR + STRIDE + 48, POSITION + 5 * 64 + 16)
                    else:
                        store(machine, s["Actors"] + 8, ACTOR + 4 * STRIDE)

            record = run_case(
                machines,
                state,
                callback=mutate,
                result=0,
                label=f"live direction {objective, altered}",
            )
            check_cleanup(record, s, 0, 0)
            cases += 1
    for objective, cause, delay in itertools.product(
        (3, 4), ("height", "health"), (0, 3)
    ):
        state = initial(machines[0], objective=objective)
        if cause == "height":
            word(state, POSITION + 68, 9001)
        else:
            half(state, ACTOR + STRIDE + 8, 0)

        def objective_lost(machine, name, index):
            if name == "ComputeActorCollisions":
                if index == 0 and objective == 4:
                    store(machine, s["TrialProtectionPhase"], 1, "<H")
                if index == delay:
                    store(machine, ACTOR + STRIDE + 124, -32768, "<H")

        record = run_case(
            machines,
            state,
            callback=objective_lost,
            result=1,
            label=f"objective lost {objective, cause, delay}",
        )
        check_cleanup(record, s, 1, 0)
        if events(record, "InitCamera") != [(ACTOR,), (ACTOR + STRIDE,)]:
            raise ValueError("objective failure did not retain its camera owner")
        cases += 1
    for success in (False, True):
        state = initial(machines[0], objective=1 if success else 7)
        half(state, ACTOR + STRIDE + 8 if success else ACTOR + 8, 0)
        half(state, ACTOR + 124, -32768)

        def busy_actor(machine, name, index):
            if name == "ComputeActorCollisions" and index in (1, 4):
                store(machine, ACTOR + 5, 9 if index == 1 else 0, "<B")

        record = run_case(
            machines, state, callback=busy_actor, result=0 if success else 1
        )
        check_cleanup(record, s, 0 if success else 1, 0)
        expected_frames = (290 if success else 100) + 1 + 32 + 3
        if len(events(record, "UpdateCamera")) != expected_frames:
            raise ValueError("actor state nine did not delay scene countdown")
        cases += 1
    for button in (0x2008, 0x4000, 0x2001):
        state = initial(machines[0], mode=1)
        half(state, ACTOR + 8, 0)
        half(state, ACTOR + 124, -32768)

        def prompt_buttons(machine, name, index):
            if name == "DrawTrialFailurePrompt" and index == 0:
                machine.pads = [button, 0, 0x2000]

        record = run_case(machines, state, callback=prompt_buttons, result=1)
        check_cleanup(record, s, 1, 1)
        if events(record, "PlaySoundEffect") != [(2, 127)]:
            raise ValueError("retry accepted combined or unassigned buttons")
        cases += 1
    for tick in (-1, 2147483640):
        state = initial(machines[0])

        def overflow(machine, name, index):
            if name == "ComputeActorCollisions" and index == 0:
                store(machine, s["GameTick"], tick)
                if tick > 0:
                    store(machine, STATS + 9, 1, "<B")

        record = run_case(machines, state, callback=overflow, stop=stop, result=stop)
        if field(record, s["GameTick"]) or field(record, s["TrialElapsedTicks"]):
            raise ValueError("negative/wrapped penalty tick did not clamp to zero")
        cases += 1
    return cases


def independent_sources():
    """Link complete mission/helper bodies for this and downstream fixtures."""
    helpers = compile_fixture(
        ROOT / "src/trial.exe/mission_actors.c",
        HELPERS,
        ("TrialRemainingEnemies",),
        target="trial.exe",
    )
    mission = compile_fixture(
        ROOT / "nonmatching/trial.exe/mission.c",
        CODE,
        GP,
        target="trial.exe",
        rodata_address=RODATA,
    )
    if len(helpers) != 480:
        raise ValueError("trial actor helper extent changed")
    return (
        (
            HELPERS,
            helpers,
            (
                ("FreeTrialActorPatrols", 0),
                ("CountTrialRemainingEnemies", 124),
                ("StopTrialActorThinking", 368),
            ),
        ),
        (CODE, mission, (("RunTrialMission", 0),)),
    )


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    symbols = bindings()
    sources = independent_sources()
    machines = [MissionMachine(image, symbols) for image in (original, rebuilt)]
    machines.append(MissionMachine(rebuilt, symbols, sources))
    helpers_count = helper_cases(machines)
    print(f"Trial mission actor helpers: {helpers_count} owned cases pass", flush=True)
    cases, frames = mission_cases(machines)
    print(
        f"Trial mission loop: {cases} complete cases / {frames} frames pass", flush=True
    )
    edges = edge_cases(machines)
    print(f"Trial mission boundaries/live handoffs: {edges} cases pass", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
