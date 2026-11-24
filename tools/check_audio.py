#!/usr/bin/env python3
"""Check actor audio, voice selection and rumble against retail instructions.

SPU key-on/off calls are supplied. SquareRoot0, ratan2 and RNG execute normally,
using the existing bounded leading-zero GTE model. Private replay reuses
audio-oracle.py's saved sequence, including the independently linked ambient
caller. No audio output, hardware vibration or ordinary play is established.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
import struct
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_actions import PLAYER
from check_actor_idle import next_random
from check_actor_setup import read, write
from check_geometry import ATAN, ROOT, SIN, SQRT, Machine, short, signed
from check_effect_pool import patch, verify
from check_map_models import owned
from check_graphics import get, put
from check_pad import PORTS, VIBRATION

PLAY, VOICE, SPATIAL, RUMBLE, AMBIENT = (
    0x80016A14,
    0x8001EC68,
    0x8001ECB4,
    0x8001FCBC,
    0x80066008,
)
KEY_ON, KEY_OFF = 0x80078610, 0x80077CC0
NOTE, NEXT, BANK, LEVEL = 0x8008E4CC, 0x8008E4CE, 0x8008EA50, 0x8008EA52
PROGRAM_TICKS, TICK, DEPTH, CAMERA = 0x80093580, 0x8008EAA4, 0x8008EA98, 0x8008EBD4
SEED, MAP_ID, INTERVALS = 0x800D05E0, 0x8008E9C2, 0x80085C78
VIBRATION_DISABLED, VIBRATION_TICKS = 0x8001000E, 0x8008E4B4
ACTOR, POSITION, ROTATION, SOURCE = 0x801C0000, 0x801C1000, 0x801C1020, 0x801C1100
CODE = 0x801A0000
GP = ("CurrentMap", "AmbientBaseVoice", "AmbientVariantVoice", "AmbientBaseTick")
SAVED = [mips.UC_MIPS_REG_S0 + i for i in range(8)] + [mips.UC_MIPS_REG_FP]


MAIN_PLAY_SYMBOLS = {
    "PlaySoundEffect": PLAY,
    "SsUtKeyOnV": KEY_ON,
    "SsUtAllKeyOff": KEY_OFF,
    "SoundEffectNote": NOTE,
    "NextSoundVoice": NEXT,
    "SoundEffectBank": BANK,
    "SoundEffectLevel": LEVEL,
    "SoundProgramTicks": PROGRAM_TICKS,
    "GameTick": TICK,
    "rsin": SIN,
}


class AudioMachine(Machine):
    def __init__(self, image, code=None, *, intervals=INTERVALS):
        super().__init__(image)
        self.intervals = intervals
        self.code = code
        if code:
            put(self, CODE, code)
        self.events = []
        self.sounds = []
        self.reply = 0
        self.spatial_stub = False
        self.last_atan_instruction = None
        for address in (AMBIENT, PLAY, SPATIAL, SQRT, ATAN, KEY_ON, KEY_OFF, VIBRATION):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.atan_instruction, begin=ATAN, end=0x80070CC0
        )

    def atan_instruction(self, cpu, address, size, data):
        self.last_atan_instruction = address

    def boundary(self, cpu, address, size, data):
        if address == AMBIENT:
            if self.code:
                cpu.reg_write(mips.UC_MIPS_REG_PC, CODE)
            return
        args = tuple(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(4))
        if address == KEY_ON:
            stack = cpu.reg_read(mips.UC_MIPS_REG_SP)
            args += read(self, stack + 16, "<4i")
            self.sounds.append(args)
        count = (
            1
            if address in (SQRT, KEY_OFF)
            else 2
            if address in (SPATIAL, PLAY, ATAN)
            else len(args)
        )
        self.events.append((address, *args[:count]))
        if address not in (KEY_ON, KEY_OFF) and not (
            address == SPATIAL and self.spatial_stub
        ):
            return
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.reply & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine):
    put(machine, ACTOR - 8, b"\x69" * 8 + bytes(0x1200) + b"\x96" * 8)
    write(machine, ACTOR + 0x2C, "<2I", POSITION, ROTATION)
    write(machine, CAMERA, "<I", ACTOR)
    write(machine, PLAYER, "<I", ACTOR)
    write(machine, NOTE, "<2h", 36, 0)
    write(machine, LEVEL, "<h", 128)
    put(machine, PROGRAM_TICKS, bytes(64))
    write(machine, 0x8008EA24, "<2hi", 0, 0, 0)
    machine.events.clear()
    machine.sounds.clear()
    machine.reply = 0
    machine.spatial_stub = False


def invoke(machine, entry, *arguments):
    machine.events.clear()
    machine.sounds.clear()
    saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
    for register, value in zip(SAVED, saved):
        machine.cpu.reg_write(register, value)
    result = machine.call(entry, *arguments)
    if (
        machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
        or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != machine.gp
        or [machine.cpu.reg_read(register) for register in SAVED] != saved
    ):
        raise ValueError("audio helper changed the stack or saved registers")
    return result


def state(machine):
    return dict(
        next_slot=read(machine, NEXT, "<h")[0],
        program_ticks=list(read(machine, PROGRAM_TICKS, "<16i")),
        last_base=read(machine, 0x8008EA28, "<i")[0],
        base_slot=read(machine, 0x8008EA24, "<h")[0],
        variant_slot=read(machine, 0x8008EA26, "<h")[0],
    )


def snapshot(machine):
    return (
        get(machine, ACTOR - 8, 0x1210),
        get(machine, NOTE - 4, 12),
        get(machine, BANK - 4, 12),
        get(machine, PROGRAM_TICKS - 8, 80),
        get(machine, 0x8008EA24, 12),
        get(machine, PORTS - 8, 168),
        get(machine, VIBRATION_TICKS - 4, 12),
        read(machine, SEED, "<I")[0],
        machine.events[:],
    )


def check_rumble(machines):
    cases = itertools.product(
        (-32768, -1, 0, 1, 2, 3, 520, 521, 32767, 65535, 65536),
        (-32768, -1, 0, 1, 6553, 6554, 32767, 65535),
        (0, 0x80),
        ((ACTOR, ACTOR), (ACTOR, ACTOR + 0x400), (0, 0)),
    )
    count = 0
    for strength, duration, disabled, (actor, player) in cases:
        amplitude, ticks = short(short(strength) * 63), short(short(duration) * 5)
        expected_ports = bytearray(b"\x5a" * 152)
        expected_ticks = (-2, 17)
        if actor == player and not disabled:
            expected_ports[36:38] = bytes((amplitude > 127, amplitude & 255))
            expected_ticks = (ticks, 17)
        for machine in machines:
            initialize(machine)
            write(machine, PLAYER, "<I", player)
            write(machine, VIBRATION_DISABLED, "<B", disabled)
            write(machine, VIBRATION_TICKS, "<2h", -2, 17)
            put(machine, PORTS - 8, b"\x69" * 8 + b"\x5a" * 152 + b"\x96" * 8)
            before = get(machine, ACTOR - 8, 0x1210)
            invoke(machine, RUMBLE, actor, strength, duration)
            if (
                get(machine, PORTS - 8, 168)
                != b"\x69" * 8 + expected_ports + b"\x96" * 8
                or read(machine, VIBRATION_TICKS, "<2h") != expected_ticks
                or get(machine, ACTOR - 8, 0x1210) != before
                or machine.events
                != (
                    [(VIBRATION, 0, int(amplitude > 127), amplitude, ticks)]
                    if actor == player
                    else []
                )
            ):
                raise ValueError(
                    "rumble identity, halfword scaling, byte motors or disabled state differs"
                )
        count += 1
    return count


def check_voice(machines):
    count = 0
    for voice, bank, position in itertools.product(
        (-32768, -1, 0, 15, 16, 31, 65535, 65536, 0x1000F, 0x1FFFF),
        (0, 1, 15, 16, 127, 255),
        (0, POSITION),
    ):
        expected = short(voice)
        if expected < 16:
            expected = short(expected | (bank << 4))
        for machine in machines:
            initialize(machine)
            machine.spatial_stub = True
            write(machine, ACTOR + 0x19, "<B", bank)
            write(machine, ACTOR + 0x2C, "<I", position)
            before = get(machine, ACTOR - 8, 0x1210)
            invoke(machine, VOICE, ACTOR, voice)
            if (
                machine.events != [(SPATIAL, signed(position), expected)]
                or get(machine, ACTOR - 8, 0x1210) != before
            ):
                raise ValueError(
                    "voice bank gate, signed ID or position forwarding differs"
                )
        count += 1
    return count


def check_play(machines, symbols=MAIN_PLAY_SYMBOLS):
    cases = [
        dict(sound=sound, age=age)
        for sound, age in itertools.product(range(256), (29, 30))
    ]
    cases += [
        dict(sound=sound) for sound in (-2147483648, -65536, -1, 0x10056, 0x7FFFFFFF)
    ]
    cases += [
        dict(parameters=(angle << 8) | 0xFF, level=level)
        for angle, level in itertools.product(
            (-8388608, -2048, -1, 0, 1024, 2048, 4095, 8388607),
            (-32768, -1, 0, 127, 128, 32767),
        )
    ]
    cases += [
        dict(slot=slot, reply=reply)
        for slot, reply in itertools.product(
            (-32768, -1, 0, 3, 23, 24, 32767), (-1, 0, 0x8000, 0x10000, 0x1FFFF)
        )
    ]
    cases += [
        dict(sound=0x56, tick=tick, age=age)
        for tick, age in itertools.product(
            (-2147483648, -1, 0, 0x7FFFFFFF), (-2147483648, -1, 0, 30, 0x7FFFFFFF)
        )
    ]
    for row in cases:
        sound, parameters, level = (
            row.get("sound", 0x42),
            row.get("parameters", 127),
            row.get("level", 128),
        )
        slot, reply, tick = (
            row.get("slot", 3),
            row.get("reply", 0),
            row.get("tick", 100),
        )
        program, tone = (sound >> 4) & 15, sound & 15
        ticks = [index * 71 for index in range(16)]
        ticks[program] = signed(tick - row.get("age", 30))
        allowed = sound >= 0 and not (
            program >= 5 and 6 <= tone < 10 and signed(tick - ticks[program]) < 30
        )
        sounds = []
        next_slot = slot
        if allowed:
            angle = signed(parameters) >> 8
            total = ((parameters & 127) * level) >> 7
            attenuation = abs(
                signed(machines[0].call(symbols["rsin"], angle) * total) >> 12
            )
            left, right = (
                (total, total - attenuation)
                if angle & 2048
                else (total - attenuation, total)
            )
            sounds = [(slot, -3, program, tone, 32767, 0, short(left), short(right))]
            ticks[program] = tick
            next_slot = short(slot + 1)
            if next_slot >= 24:
                next_slot = 4
        expected = owned(
            (),
            (
                (symbols["SoundEffectNote"] - 8, 20),
                (symbols["SoundEffectBank"] - 8, 20),
                (symbols["SoundProgramTicks"] - 8, 80),
                (symbols["GameTick"] - 8, 20),
            ),
        )
        patch(expected, symbols["SoundEffectBank"], struct.pack("<2h", -3, level))
        patch(expected, symbols["SoundEffectNote"], struct.pack("<2h", 32767, slot))
        patch(expected, symbols["GameTick"], struct.pack("<i", tick))
        before_ticks = [index * 71 for index in range(16)]
        before_ticks[program] = signed(tick - row.get("age", 30))
        patch(
            expected, symbols["SoundProgramTicks"], struct.pack("<16i", *before_ticks)
        )
        for machine in machines:
            for address, data in expected.items():
                put(machine, address, bytes(data))
        patch(expected, symbols["NextSoundVoice"], struct.pack("<h", next_slot))
        patch(expected, symbols["SoundProgramTicks"], struct.pack("<16i", *ticks))
        snapshots = []
        for machine in machines:
            machine.reply = reply
            result = invoke(machine, symbols["PlaySoundEffect"], sound, parameters)
            off = [
                event
                for event in machine.events
                if event[0] == symbols["SsUtAllKeyOff"]
            ]
            if (
                result != (short(reply) if allowed else -1)
                or machine.sounds != sounds
                or read(machine, symbols["SoundProgramTicks"], "<16i") != tuple(ticks)
                or read(machine, symbols["NextSoundVoice"], "<h")[0] != next_slot
                or off != ([(symbols["SsUtAllKeyOff"], 0)] if sound < 0 else [])
            ):
                raise ValueError(
                    f"sound cooldown, stereo level, SDK result or voice rotation differs: {row}"
                )
            snapshots.append((machine.events[:], machine.sounds[:]))
        verify(machines, expected)
        if any(value != snapshots[0] for value in snapshots[1:]):
            raise ValueError("audio builds differ in sound state or argument order")
    return len(cases)


def check_spatial(machines):
    cases = [dict(camera=False, pointer=pointer) for pointer in (0, POSITION, SOURCE)]
    cases += [
        dict(pointer=pointer, distance=distance, yaw=16)
        for pointer, distance in itertools.product((0, POSITION, SOURCE), (-1, 0, 1))
    ]
    for axis, bound in ((0, 32767), (1, 16383), (2, 32767)):
        for value in (-bound - 1, -bound, bound, bound + 1):
            delta = [0, 0, 0]
            delta[axis] = value
            cases.append(dict(delta=delta))
    cases += [
        dict(delta=[x, y, z], yaw=yaw, distance=distance)
        for (x, y, z), yaw, distance in itertools.product(
            ((0, 0, 0), (1600, 0, 0), (-1600, 100, 1600), (32767, 16383, 32767)),
            (-32768, -1, 0, 32767),
            (0, 100, 101, 200000),
        )
    ]
    cases += [
        dict(delta=[0, -2147483648, 0]),
        dict(listener=[0x7FFFFFFF, 0, -2147483648], delta=[1, 0, -1]),
    ]
    for row in cases:
        delta, listener = row.get("delta", [0, 0, 0]), row.get("listener", [0, 0, 0])
        pointer, camera = row.get("pointer", SOURCE), row.get("camera", True)
        distance, yaw = row.get("distance", 200000), row.get("yaw", 0)
        spatial, expected_math = None, []
        if camera:
            if pointer in (0, POSITION):
                spatial = 127
            elif all(
                signed(abs(value)) <= bound
                for value, bound in zip(delta, (32767, 16383, 32767))
            ):
                square = signed(sum(value * value for value in delta))
                length = machines[0].call(SQRT, square) >> 4
                expected_math.append((SQRT, square))
                if length < distance:
                    angle = machines[0].call(ATAN, signed(-delta[0]), signed(-delta[2]))
                    expected_math.append((ATAN, signed(-delta[0]), signed(-delta[2])))
                    # Retail SDK square roots here are nonnegative, so admitted
                    # cases also have a positive divisor.
                    spatial = signed(
                        (((angle - yaw) >> 4) << 8) | (127 - length * 127 // distance)
                    )
        snapshots = []
        for machine in machines:
            initialize(machine)
            write(machine, CAMERA, "<I", ACTOR if camera else 0)
            write(machine, POSITION, "<4i", *listener, -1234567)
            write(
                machine,
                SOURCE,
                "<4i",
                *(signed(a + b) for a, b in zip(listener, delta)),
                7654321,
            )
            write(machine, ROTATION, "<4h", 123, yaw, -321, -111)
            write(machine, DEPTH, "<i", distance)
            write(machine, TICK, "<i", 100)
            before = get(machine, ACTOR - 8, 0x1210)
            invoke(machine, SPATIAL, pointer, 0x10042)
            observed = [event for event in machine.events if event[0] == PLAY]
            math = [event for event in machine.events if event[0] in (SQRT, ATAN)]
            if (
                observed != ([(PLAY, 0x42, spatial)] if spatial is not None else [])
                or math != expected_math
                or get(machine, ACTOR - 8, 0x1210) != before
            ):
                raise ValueError(
                    f"positional sound identity, bounds, math or packed parameters differ: {row}; {observed}; {math}"
                )
            snapshots.append(snapshot(machine))
        if any(value != snapshots[0] for value in snapshots[1:]):
            raise ValueError("audio builds differ in positional state")
    for delta, exception in (
        ([-2147483648, 0, 0], 0x80070BE0),
        ([0, 0, -2147483648], 0x80070C68),
    ):
        for machine in machines:
            initialize(machine)
            write(machine, SOURCE, "<3i", *delta)
            write(machine, DEPTH, "<i", 200000)
            before = state(machine)
            try:
                invoke(machine, SPATIAL, SOURCE, 0x42)
            except unicorn.UcError as error:
                if (
                    error.errno != unicorn.UC_ERR_EXCEPTION
                    or machine.last_atan_instruction != exception
                    or machine.sounds
                    or state(machine) != before
                    or any(event[0] == PLAY for event in machine.events)
                ):
                    raise ValueError(
                        "unexpected INT_MIN positional sound exception"
                    ) from error
            else:
                raise ValueError("missing retail ratan2 divide-by-zero trap")
    return len(cases) + 2


def check_ambient(machines):
    # Rows specify interval, tick, previous base tick, seed, map, sound,
    # pitch decrease and RNG draws. Fixed seeds reach every variant branch.
    cases = [(0, 30, -99, 0, 0, None, 0, 0)]
    for interval, tick in itertools.product(
        (1, 30, 32767), (-2147483648, -1, 0, 2147483647)
    ):
        for elapsed in (
            -2147483648,
            -1,
            0,
            1,
            interval - 1,
            interval,
            interval + 1,
            2147483647,
        ):
            base = elapsed <= 0 or elapsed >= interval
            cases.append(
                (
                    interval,
                    tick,
                    signed(tick - elapsed),
                    1,
                    0,
                    42 if base else None,
                    0,
                    int(not base),
                )
            )
    for interval, tick in itertools.product(
        (-32768, -30, -1), (-2147483648, -60, -30, -1, 0, 1, 30, 60, 2147483647)
    ):
        cases.append((interval, tick, 123, 1, 0, None, 0, 2 if tick % 30 == 0 else 1))
    for seed, sound, pitch in (
        (0, 43, 0),
        (163, 44, 0),
        (342, 43, 2),
        (1516, 44, 2),
        (3016, 44, 3),
        (3195, 43, 1),
        (3918, 43, 3),
        (4369, 44, 1),
    ):
        for map_id in (-1, 0, 20, 22, 63):
            cases.append((30, 1, 0, seed, map_id, sound, pitch, 3))
    for map_id in (21, 23):
        for seed, sound, draws in ((0, 47, 2), (1516, 44, 3), (1679, 43, 3)):
            cases.append((30, 1, 0, seed, map_id, sound, 0, draws))
    cases += [
        (-1, 30, -99, 0, 0, 42, 0, 1),
        (-1, -30, -99, 0, 21, 42, 0, 1),
        (-1, 31, -99, 0, 0, 43, 0, 3),
        (-1, 30, -99, 80, 0, 43, 3, 4),
        (-1, 30, -99, 80, 21, 43, 0, 4),
        (-1, 30, -99, 80, 23, 43, 0, 4),
    ]
    slots = (
        (0, 0, 19, 36),
        (1, 1, 4, 36),
        (-32768, 32767, -32768, -32768),
        (32767, -32768, 32767, 32767),
        (-1, 2, -1, -1),
    )
    for row, (base, variant, saved, note) in itertools.product(cases, slots):
        interval, tick, previous, seed, map_id, sound, pitch, draws = row
        final_seed = seed
        for _ in range(draws):
            final_seed, _ = next_random(final_seed)
        base_after = short(1 - base) if sound == 42 else base
        variant_after = short(1 - variant) if sound not in (None, 42) else variant
        previous_after = tick if sound == 42 and interval > 0 else previous
        voice = base_after if sound == 42 else short(variant_after + 2)
        volume = 127 if sound == 42 else 63
        sounds = (
            []
            if sound is None
            else [(voice, -3, 2, sound & 15, short(note - pitch), 0, volume, volume)]
        )
        expected_ticks = [0] * 16
        if sound is not None:
            expected_ticks[2] = tick
        snapshots = []
        for machine in machines:
            initialize(machine)
            write(machine, BANK, "<h", -3)
            write(machine, NOTE, "<2h", note, saved)
            write(machine, 0x8008EA24, "<2hi", base, variant, previous)
            write(machine, TICK, "<i", tick)
            write(machine, SEED, "<I", seed)
            write(machine, MAP_ID, "<h", map_id)
            interval_at = machine.intervals + map_id * 2
            write(machine, interval_at, "<h", interval)
            untouched = [
                (at, get(machine, at, size))
                for at, size in (
                    (interval_at - 4, 10),
                    (MAP_ID - 4, 10),
                    (TICK - 4, 12),
                    (ACTOR - 8, 0x1210),
                )
            ]
            invoke(machine, AMBIENT)
            if (
                machine.sounds != sounds
                or [event for event in machine.events if event[0] == PLAY]
                != ([] if sound is None else [(PLAY, sound, volume)])
                or read(machine, NOTE, "<2h")
                != (36 if sound not in (None, 42) else note, saved)
                or read(machine, 0x8008EA24, "<2hi")
                != (base_after, variant_after, previous_after)
                or read(machine, PROGRAM_TICKS, "<16i") != tuple(expected_ticks)
                or read(machine, SEED, "<I")[0] != final_seed
                or any(get(machine, at, len(data)) != data for at, data in untouched)
            ):
                raise ValueError(
                    f"ambient timing, RNG, pitch or voice restoration differs: {row}; {machine.events}; {state(machine)}"
                )
            snapshots.append(snapshot(machine))
        if any(value != snapshots[0] for value in snapshots[1:]):
            raise ValueError("audio builds differ in ambient state or call order")
    return len(cases) * len(slots)


def replay_audio(machines, directory):
    counts = Counter()
    with (directory / "jp-audio-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            snapshots = []
            for machine in machines:
                if row["tick"] == 0:
                    initialize(machine)
                if state(machine) != row["before"]:
                    raise ValueError("saved audio sequence before-state differs")
                write(machine, TICK, "<i", row["tick"])
                write(machine, SEED, "<I", row["seed"])
                if row["kind"] == "play":
                    invoke(
                        machine,
                        PLAY,
                        row["id"],
                        (row["direction"] << 8) | row["volume"],
                    )
                elif row["kind"] == "spatial":
                    write(machine, POSITION, "<3i", *row["listener"])
                    write(machine, ROTATION + 2, "<h", row["yaw"])
                    write(machine, DEPTH, "<i", row["distance"])
                    if row["position"] is not None:
                        write(machine, SOURCE, "<3i", *row["position"])
                    invoke(
                        machine,
                        SPATIAL,
                        SOURCE if row["position"] is not None else 0,
                        row["id"],
                    )
                elif row["kind"] == "ambient":
                    write(machine, MAP_ID, "<h", row["map"])
                    write(machine, INTERVALS + row["map"] * 2, "<h", row["interval"])
                    invoke(machine, AMBIENT)
                else:
                    raise ValueError(f"unknown audio operation: {row['kind']}")
                sound = None
                if len(machine.sounds) > 1:
                    raise ValueError("audio oracle emitted more than one sound")
                if machine.sounds:
                    slot, _, program, tone, note, _, left, right = machine.sounds[0]
                    sound = dict(
                        slot=slot & 0xFFFFFFFF,
                        id=program * 16 + tone,
                        note=note & 0xFFFFFFFF,
                        volume=[left & 0xFFFFFFFF, right & 0xFFFFFFFF],
                    )
                if (
                    state(machine) != row["after"]
                    or sound != row["sound"]
                    or read(machine, SEED, "<I")[0] != row["seed_after"]
                ):
                    raise ValueError(
                        f"saved audio operation differs: {row}; {state(machine)}; {sound}"
                    )
                snapshots.append(snapshot(machine))
            if any(value != snapshots[0] for value in snapshots[1:]):
                raise ValueError("audio builds differ in state or call order")
            counts[row["kind"]] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before audio checks")
    code = compile_fixture(ROOT / "src/game.exe/audio_ambient.c", CODE, GP)
    machines = [
        AudioMachine(original),
        AudioMachine(rebuilt),
        AudioMachine(original, code),
    ]
    print(
        f"Actor feedback: {check_rumble(machines)} rumble and {check_voice(machines)} voice-bank cases pass original/rebuilt instructions",
        flush=True,
    )
    print(
        f"Audio: {check_play(machines)} playback and {check_spatial(machines)} positional cases pass original/rebuilt instructions",
        flush=True,
    )
    print(
        f"Ambient audio: {check_ambient(machines)} timing/RNG/voice cases pass original/rebuilt/independently linked C",
        flush=True,
    )
    if args.private:
        machines = [
            AudioMachine(original),
            AudioMachine(rebuilt),
            AudioMachine(original, code),
        ]
        counts = replay_audio(machines, args.private)
        print(
            f"Existing JP audio oracle: {dict(counts)} calls pass original/rebuilt/independently linked ambient C",
            flush=True,
        )


if __name__ == "__main__":
    main()
