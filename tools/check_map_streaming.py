#!/usr/bin/env python3
"""Check map-streaming audio and XA controls against retail instructions.

Reuses owned-memory and ABI instruction fixtures. The actual game-level XA
controls execute; SDK serial volume, VSync registration and CD commands are
supplied boundaries. This does not establish sound output or disc streaming.
"""

import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read
from check_effect_pool import patch, run, word
from check_geometry import ROOT, short
from check_graphics import put
from check_map_loading import SEQUENCE, STATS, STATS_POINTER
from check_map_models import MapModelMachine, owned
from check_sprite_spawns import half
from check_water_effects import peek

FADE_UPDATE, STOP, RESUME, VOLUME = 0x8004BCC0, 0x80016FEC, 0x80017040, 0x8001707C
SERIAL_VOLUME, VSYNC, CD_CONTROL, XA_UPDATE = (
    0x80077840,
    0x8006AD50,
    0x800696C0,
    0x80016DF8,
)
FADE, DELAY, TRACK, BUSY, AUDIO_STATE = (
    0x8008E954,
    0x8008E956,
    0x8008EB62,
    0x8008EB66,
    0x8008EB68,
)
PLAYING, XA_STATE, SAVED_VOLUME = 0x8008EA68, 0x8008EA70, 0x8001000B
SPECIAL_SEQUENCES = (30, 216, 179, 245)
OBSERVED = (
    (PLAYING, "<I"),
    (XA_STATE, "<h"),
    (FADE, "<h"),
    (DELAY, "<h"),
    (TRACK, "<h"),
    (BUSY, "<h"),
    (AUDIO_STATE, "<h"),
    (SEQUENCE, "<h"),
)


class StreamingMachine(MapModelMachine):
    def __init__(self, image):
        super().__init__(image)
        self.cd_replies = []
        self.mutations = {}
        for entry in (SERIAL_VOLUME, VSYNC, CD_CONTROL):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.audio_boundary, begin=entry, end=entry
            )

    def audio_boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        if address == SERIAL_VOLUME:
            event = ("volume", *(short(value) for value in args))
            result = 0
        elif address == VSYNC:
            event = ("vsync", args[0])
            result = 0
        else:
            event = ("cd", *args)
            result = self.cd_replies.pop(0)
        observed = tuple(read(self, target, fmt)[0] for target, fmt in OBSERVED)
        self.events.append((*event, observed))
        for target, fmt, value in self.mutations.pop(address, ()):
            put(self, target, struct.pack(fmt, value))
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def event(expected, kind, *args):
    observed = tuple(
        struct.unpack(fmt, peek(expected, target, struct.calcsize(fmt)))[0]
        for target, fmt in OBSERVED
    )
    return (kind, *args, observed)


def mutate(expected, changes):
    for target, fmt, value in changes:
        patch(expected, target, struct.pack(fmt, value))


def initial(
    machines,
    *,
    mode=0,
    sequence=30,
    level=127,
    delay=0,
    state=-1,
    playback=4,
    playing=0x80160008,
    saved_volume=73,
    replies=(0, 0, 1),
    mutations=None,
):
    expected = owned(
        (),
        (
            (STATS_POINTER - 8, 20),
            (STATS - 8, 40),
            (SEQUENCE - 8, 18),
            (FADE - 8, 20),
            (TRACK - 8, 24),
            (PLAYING - 8, 28),
            (SAVED_VOLUME - 8, 17),
        ),
    )
    word(expected, STATS_POINTER, STATS)
    patch(expected, STATS, bytes((mode,)))
    patch(expected, SAVED_VOLUME, bytes((saved_volume,)))
    for target, value in (
        (SEQUENCE, sequence),
        (FADE, level),
        (DELAY, delay),
        (AUDIO_STATE, state),
        (XA_STATE, playback),
        (TRACK, 29),
        (BUSY, -13),
    ):
        half(expected, target, value)
    word(expected, PLAYING, playing)
    for machine in machines:
        machine.cd_replies = list(replies)
        machine.mutations = dict(mutations or {})
        for target, data in expected.items():
            put(machine, target, bytes(data))
    return expected


def expect_stop(expected, replies, mutations=None):
    mutations = mutations or {}
    events = [event(expected, "volume", 0, 0, 0)]
    mutate(expected, mutations.get(SERIAL_VOLUME, ()))
    half(expected, XA_STATE, -1)
    events.append(event(expected, "vsync", 0))
    mutate(expected, mutations.get(VSYNC, ()))
    if struct.unpack("<I", peek(expected, PLAYING, 4))[0]:
        for reply in replies:
            events.append(event(expected, "cd", 9, 0, 0))
            if reply:
                break
        else:
            raise ValueError("XA stop fixture requires an eventual CD response")
    word(expected, PLAYING, 0)
    return events


def check_controls(machines):
    checked = 0
    for requested, saved in itertools.product(
        (-65537, -32768, -1, 0, 1, 127, 128, 255, 32767, 65535, 65536, 65559),
        (0, 127, 255),
    ):
        expected = initial(machines, saved_volume=saved)
        volume = short(requested)
        if volume < 0:
            volume = saved
        run(
            machines,
            expected,
            VOLUME,
            (requested,),
            events=[event(expected, "volume", 0, volume, volume)],
        )
        checked += 1
    for playing, playback, replies in itertools.product(
        (0, 0x80160008, 0xFFFFFFFF), (-1, 0, 4), ((1,), (0, 0, 1), (0, -1))
    ):
        expected = initial(
            machines, playing=playing, playback=playback, replies=replies
        )
        events = expect_stop(expected, replies)
        run(machines, expected, STOP, events=events)
        checked += 1
    for playing, playback, saved in itertools.product(
        (0, 0x80160008), (-1, 0, 4), (0, 127, 255)
    ):
        expected = initial(
            machines, playing=playing, playback=playback, saved_volume=saved
        )
        events = []
        if playing:
            events.append(event(expected, "volume", 0, saved, saved))
            half(expected, XA_STATE, 1)
            events.append(event(expected, "vsync", XA_UPDATE))
        run(machines, expected, RESUME, events=events)
        checked += 1
    # The stop samples the track after unregistering VSync. Resume has already
    # chosen its branch before volume application can change the pointer/state.
    for playing, replacement in ((0, 0x80160008), (0x80160008, 0)):
        mutations = {VSYNC: ((PLAYING, "<I", replacement), (XA_STATE, "<h", 7))}
        expected = initial(machines, playing=playing, mutations=mutations)
        events = expect_stop(expected, (0, 0, 1), mutations)
        run(machines, expected, STOP, events=events)
        checked += 1
    mutations = {SERIAL_VOLUME: ((PLAYING, "<I", 0), (XA_STATE, "<h", 9))}
    expected = initial(machines, mutations=mutations)
    events = [event(expected, "volume", 0, 73, 73)]
    mutate(expected, mutations[SERIAL_VOLUME])
    half(expected, XA_STATE, 1)
    events.append(event(expected, "vsync", XA_UPDATE))
    run(machines, expected, RESUME, events=events)
    return checked + 1


def fade_case(machines, **case):
    expected = initial(machines, **case)
    sequence = case.get("sequence", 30)
    level, delay = case.get("level", 127), case.get("delay", 0)
    state, playback = case.get("state", -1), case.get("playback", 4)
    mutations = case.get("mutations", {})
    events = []
    if case.get("mode", 0) not in (3, 4):
        if state == 1:
            if playback == -1:
                half(expected, AUDIO_STATE, 0)
                half(expected, TRACK, -1)
        elif state:
            level = short(level - 4)
            half(expected, FADE, level)
            if level > 0:
                events.append(event(expected, "volume", 0, level, level))
                mutate(expected, mutations.get(SERIAL_VOLUME, ()))
            else:
                if sequence in SPECIAL_SEQUENCES:
                    half(expected, DELAY, short(delay + 1))
                events += expect_stop(
                    expected, case.get("replies", (0, 0, 1)), mutations
                )
                half(expected, FADE, 127)
                half(expected, AUDIO_STATE, 0)
                half(expected, TRACK, -1)
        # SDK callbacks may have changed the sequence or timer since the fade.
        sequence = struct.unpack("<h", peek(expected, SEQUENCE, 2))[0]
        delay = struct.unpack("<h", peek(expected, DELAY, 2))[0]
        if sequence in SPECIAL_SEQUENCES and delay > 0:
            delay = short(delay + 1)
            half(expected, DELAY, delay if delay & 255 else 0)
            half(expected, BUSY, 1)
    run(machines, expected, FADE_UPDATE, events=events)


def check_fades(machines):
    sequences = (29, 30, 31, 178, 179, 180, 215, 216, 217, 244, 245, 246)
    delays = (-32768, -1, 0, 1, 254, 255, 256, 511, 32767)
    checked = 0
    for mode, state, playback, level in itertools.product(
        (0, 2, 3, 4, 5, 255),
        (-32768, -1, 0, 1, 2, 32767),
        (-1, 0, 4),
        (-32768, -32765, -1, 0, 3, 4, 5, 127, 32767),
    ):
        fade_case(
            machines,
            mode=mode,
            state=state,
            playback=playback,
            level=level,
            sequence=sequences[checked % len(sequences)],
            delay=delays[(checked // len(sequences)) % len(delays)],
            playing=0x80160008 if checked & 1 else 0,
        )
        checked += 1
    for sequence, delay in itertools.product(sequences, delays):
        fade_case(machines, sequence=sequence, delay=delay, level=4)
        checked += 1
    for level, sequence, replacement in itertools.product((4, 127), (0, 30), (0, 245)):
        fade_case(
            machines,
            level=level,
            sequence=sequence,
            delay=254,
            mutations={
                SERIAL_VOLUME: (
                    (SEQUENCE, "<h", replacement),
                    (DELAY, "<h", 255),
                    (AUDIO_STATE, "<h", 7),
                    (FADE, "<h", -13),
                )
            },
        )
        checked += 1
    # A complete fade and the following 254 delay ticks preserve the original
    # busy flag even on the wrap tick and the subsequent idle tick.
    expected = initial(machines, level=127, delay=0, state=-1, sequence=30)
    for tick in range(287):
        events = []
        if tick < 31:
            half(expected, FADE, 123 - tick * 4)
            events.append(event(expected, "volume", 0, 123 - tick * 4, 123 - tick * 4))
        elif tick == 31:
            half(expected, FADE, -1)
            half(expected, DELAY, 1)
            events += expect_stop(expected, (0, 0, 1))
            half(expected, FADE, 127)
            half(expected, AUDIO_STATE, 0)
            half(expected, TRACK, -1)
            half(expected, DELAY, 2)
            half(expected, BUSY, 1)
        elif tick < 285:
            half(expected, DELAY, tick - 29)
        elif tick == 285:
            half(expected, DELAY, 0)
        run(machines, expected, FADE_UPDATE, events=events)
        checked += 1
    return checked


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before streaming checks")
    machines = [StreamingMachine(original), StreamingMachine(rebuilt)]
    print(f"XA controls: {check_controls(machines)} volume/stop/resume cases pass")
    print(f"Map-streaming audio: {check_fades(machines)} fade/delay operations pass")


if __name__ == "__main__":
    main()
