#!/usr/bin/env python3
"""Check XA archive, track and callback state against retail and independent C.

Uses the existing guarded-memory, ABI and instruction fixtures. CD position
arithmetic and game stop/resume/volume controls execute. Drive commands/search,
SPU volume, decoded samples and VSync registration are supplied boundaries, not
hardware playback or DMA timing.
"""

import hashlib
import itertools
import json
import random
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read, write
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import RETURN, ROOT, short
from check_graphics import get, put
from check_map_models import owned
from check_map_streaming import (
    CD_CONTROL,
    PLAYING,
    RESUME,
    SAVED_VOLUME,
    SERIAL_VOLUME,
    STOP,
    VOLUME,
    VSYNC,
    XA_STATE,
)
from check_sprite_spawns import half

MASTER, ARCHIVE, PLAY, UPDATE = 0x8001674C, 0x80016B9C, 0x80016C68, 0x80016DF8
MASTER_VOLUME, SERIAL_ATTRIBUTE = 0x80076230, 0x80075DF0
SIGNAL_LEVEL, READ_DECODED, SAMPLES = 0x800170C0, 0x80074B60, 0x800935C0
CONTROL_B, CONTROL_F, SEARCH, SYNC, LAST = (
    0x80069930,
    0x800697FC,
    0x80066640,
    0x80069660,
    0x80069630,
)
INT_TO_POS, POS_TO_INT = 0x80069520, 0x800665C0
RESET, POSITION, START, END, OFFSET, TRACKS, BASE = (
    0x8008EA58,
    0x8008EA5C,
    0x8008EA60,
    0x8008EA64,
    0x8008EA6C,
    0x8008EA78,
    0x8008EA7C,
)
TABLE, PATH = 0x80170000, 0x80171000
SOURCES = (
    ("audio_volume", 0x80190000, {MASTER: 0}, None),
    ("xa_archive", 0x801A0000, {ARCHIVE: 0}, None),
    ("xa_play", 0x801B0000, {PLAY: 0}, None),
    ("xa_update", 0x801C0000, {UPDATE: 0}, 0x801C8000),
    ("xa_control", 0x801D0000, {STOP: 0, RESUME: 84, VOLUME: 144}, None),
    ("xa_level", 0x801E0000, {SIGNAL_LEVEL: 0}, None),
)


MAIN_SYMBOLS = {
    "SetMasterVolume": MASTER,
    "LoadXaArchive": ARCHIVE,
    "PlayXaTrack": PLAY,
    "UpdateXaPlayback": UPDATE,
    "SsSetMVol": MASTER_VOLUME,
    "SsSetSerialAttr": SERIAL_ATTRIBUTE,
    "GetXaSignalLevel": SIGNAL_LEVEL,
    "SpuReadDecodedData": READ_DECODED,
    "XaDecodedSamples": SAMPLES,
    "CdControlB": CONTROL_B,
    "CdControlF": CONTROL_F,
    "CdSearchFile": SEARCH,
    "CdSync": SYNC,
    "CdLastCom": LAST,
    "CdIntToPos": INT_TO_POS,
    "CdPosToInt": POS_TO_INT,
    "XaReadResetWord": RESET,
    "XaReadPosition": POSITION,
    "XaStartSector": START,
    "XaEndSector": END,
    "XaPlaybackOffset": OFFSET,
    "XaTrackTable": TRACKS,
    "XaArchivePosition": BASE,
    "StopXaTrack": STOP,
    "ResumeXaTrack": RESUME,
    "SetXaVolume": VOLUME,
    "XaPlayingTrack": PLAYING,
    "XaPlaybackState": XA_STATE,
    "SsSetSerialVol": SERIAL_VOLUME,
    "CdControl": CD_CONTROL,
    "VSyncCallback": VSYNC,
    "SavedMusicVolume": SAVED_VOLUME,
}


class XaMachine(ThinkingMachine):
    def __init__(
        self, image, source=False, *, symbols=MAIN_SYMBOLS, sources=(), gp=0x8008E464
    ):
        super().__init__(image, gp=gp)
        self.symbols = symbols
        self.events = []
        self.responses = {}
        self.mutations = {}
        self.search_results = []
        self.sync_status = 2
        self.last_command = 17
        self.reply = bytes(8)
        self.file_position = bytes((1, 2, 3, 0xAA))
        self.callback = 0
        self.decoded_samples, self.decoded_half, self.sample_reads = bytes(2048), 0, []
        self.cpu.hook_add(
            unicorn.UC_HOOK_MEM_READ,
            self.sample_read,
            begin=symbols["XaDecodedSamples"] & 0x1FFFFFFF,
            end=(symbols["XaDecodedSamples"] & 0x1FFFFFFF) + 2047,
        )
        self.redirects = (
            {
                entry: address + offset
                for _, address, entries, _ in SOURCES
                for entry, offset in entries.items()
            }
            if source
            else {}
        )
        for address, code, entries in sources:
            self.load_source(address, code, entries)
            self.redirects.update(
                (entry, address + offset) for entry, offset in entries
            )
        for entry in self.redirects:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.redirect, begin=entry, end=entry
            )
        for entry in (
            symbols["SsSetMVol"],
            symbols["SsSetSerialVol"],
            symbols["SsSetSerialAttr"],
            symbols["VSyncCallback"],
            symbols["CdControl"],
            symbols["CdControlB"],
            symbols["CdControlF"],
            symbols["CdSearchFile"],
            symbols["CdSync"],
            symbols["CdLastCom"],
            symbols["CdIntToPos"],
            symbols["CdPosToInt"],
            symbols["SpuReadDecodedData"],
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def sample_read(self, cpu, access, address, size, value, data):
        symbols = self.symbols
        self.sample_reads.append(
            ((address | 0x80000000) - symbols["XaDecodedSamples"], size)
        )

    def boundary(self, cpu, address, size, data):
        symbols = self.symbols
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        result = 0
        if address == symbols["SsSetMVol"]:
            event = ("master", short(args[0]), short(args[1]))
        elif address in (symbols["SsSetSerialVol"], symbols["SsSetSerialAttr"]):
            event = (
                "volume" if address == symbols["SsSetSerialVol"] else "serial",
                *(short(value) for value in args),
            )
        elif address == symbols["VSyncCallback"]:
            event = ("vsync", args[0])
            self.callback = args[0]
        elif address in (
            symbols["CdControl"],
            symbols["CdControlB"],
            symbols["CdControlF"],
        ):
            name = {
                symbols["CdControl"]: "cd",
                symbols["CdControlB"]: "cd_b",
                symbols["CdControlF"]: "cd_f",
            }[address]
            command = args[0] & 255
            lengths = {2: 4, 13: 2, 14: 1}
            parameter = get(self, args[1], lengths[command]) if args[1] else b""
            if address != symbols["CdControlF"] and args[2] != 0:
                raise ValueError("unexpected CD result pointer")
            event = (name, command, parameter)
            replies = self.responses.get((name, command), [])
            result = replies.pop(0) if replies else 1
        elif address == symbols["CdSearchFile"]:
            event = ("search", get(self, args[1], 80).split(b"\0", 1)[0])
            put(
                self,
                args[0],
                self.file_position + struct.pack("<I16s", 0x12345, b"TEST.XA"),
            )
            result = self.search_results.pop(0) if self.search_results else args[0]
        elif address == symbols["CdSync"]:
            event = ("sync", args[0])
            put(self, args[1], self.reply)
            result = self.sync_status
        elif address == symbols["CdLastCom"]:
            event = ("last",)
            result = self.last_command
        elif address == symbols["CdIntToPos"]:
            event = ("int_to_pos", args[0])
        elif address == symbols["SpuReadDecodedData"]:
            event = ("decode", *args[:2])
            put(self, args[0], self.decoded_samples)
            result = self.decoded_half
        else:
            event = ("pos_to_int", get(self, args[0], 4))
        observed = (
            read(self, symbols["XaPlayingTrack"], "<I")[0],
            read(self, symbols["XaPlaybackState"], "<h")[0],
            *read(self, symbols["XaStartSector"], "<2i"),
            read(self, symbols["XaPlaybackOffset"], "<i")[0],
            read(self, symbols["XaReadResetWord"], "<i")[0],
        )
        occurrence = sum(item[0][0] == event[0] for item in self.events)
        self.events.append((event, observed))
        for target, fmt, value in self.mutations.get((event[0], occurrence), ()):
            write(self, target, fmt, value)
        if address in (symbols["CdIntToPos"], symbols["CdPosToInt"]):
            return
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def bcd(value):
    return (value // 10) * 16 + value % 10


def location(sector, track=0):
    minute, rest = divmod(sector + 150, 4500)
    second, frame = divmod(rest, 75)
    return bytes((bcd(minute), bcd(second), bcd(frame), track))


def sector(position):
    values = [(value >> 4) * 10 + (value & 15) for value in position[:3]]
    return (values[0] * 60 + values[1]) * 75 + values[2] - 150


def initial(machines, *, symbols=MAIN_SYMBOLS, playing=TABLE, state=4, tracks=None):
    expected = owned(
        (),
        (
            (symbols["XaReadResetWord"] - 8, 56),
            (TABLE - 8, 144),
            (PATH - 8, 96),
            (symbols["SavedMusicVolume"] - 8, 17),
        ),
    )
    patch(expected, PATH, b"\\TENCHU2\\XA\\TEST.XA;1\0")
    patch(expected, symbols["SavedMusicVolume"], b"\x49")
    word(expected, symbols["XaReadResetWord"], 0x12345678)
    patch(expected, symbols["XaReadPosition"], bytes((0x12, 0x34, 0x56, 0xAB)))
    patch(expected, symbols["XaArchivePosition"], bytes((1, 2, 3, 0xCD)))
    word(expected, symbols["XaStartSector"], 1000)
    word(expected, symbols["XaEndSector"], 1100)
    word(expected, symbols["XaPlaybackOffset"], 77)
    word(expected, symbols["XaPlayingTrack"], playing)
    half(expected, symbols["XaPlaybackState"], state)
    word(expected, symbols["XaTrackTable"], TABLE)
    entries = (
        tracks if tracks is not None else [(7, 0, 3, 0x123, 0x234), (0, 0, 0, 0, 0)]
    )
    for index, entry in enumerate(entries):
        patch(
            expected,
            TABLE + index * 8,
            struct.pack(
                "<hBBhh", entry[0], entry[1], entry[2], short(entry[3]), short(entry[4])
            ),
        )
    for machine in machines:
        for address, data in expected.items():
            put(machine, address, bytes(data))
        machine.responses = {}
        machine.search_results = []
        machine.mutations = {}
        machine.callback = symbols["UpdateXaPlayback"]
        machine.sync_status = 2
        machine.last_command = 17
        machine.reply = b"\x39\x52\x67\x91\xb8" + location(1050)[:3]
    return expected


def run(machines, expected, entry, args=(), result=None, events=()):
    traces = []
    for machine in machines:
        machine.events.clear()
        actual = machine.checked_call(entry, *args)
        if result is not None and actual != result:
            raise ValueError(f"XA return differs at {entry:#x}: {actual} != {result}")
        if events is not None and [item[0] for item in machine.events] != list(events):
            raise ValueError(
                f"XA call order differs: {machine.events}; expected {events}"
            )
        traces.append((machine.events[:], machine.callback))
    verify(machines, expected)
    if any(trace != traces[0] for trace in traces[1:]):
        raise ValueError("XA boundary-time state or callback differs across machines")


def stop_events(replies=1):
    return [("volume", 0, 0, 0), ("vsync", 0)] + [("cd", 9, b"")] * replies


def check_archive(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for volume in (
        -65537,
        -32768,
        -1,
        0,
        1,
        127,
        128,
        32767,
        32768,
        65535,
        65536,
        65537,
    ):
        expected = initial(machines, symbols=symbols)
        value = max(short(volume), -1)
        value = 127 if value < 0 else value
        run(
            machines,
            expected,
            symbols["SetMasterVolume"],
            (volume,),
            events=[("master", value, value)],
        )
        count += 1
    for search_results, retries in itertools.product(
        ((), (-1,), (-1, -1), (0,), (-2,), (-1, 0)), (0, 2)
    ):
        expected = initial(machines, symbols=symbols)
        for machine in machines:
            machine.responses = {("cd_b", 14): [0] * retries + [1]}
            machine.search_results = list(search_results)
        half(expected, symbols["XaPlaybackState"], -1)
        word(expected, symbols["XaPlayingTrack"], 0)
        patch(expected, symbols["XaArchivePosition"], machines[0].file_position)
        word(expected, symbols["XaTrackTable"], TABLE + 8)
        searches = len(search_results) + (
            not search_results or search_results[-1] == -1
        )
        events = [("cd_b", 14, b"\x80")] * (retries + 1)
        events += [("search", b"\\TENCHU2\\XA\\TEST.XA;1")] * searches
        events += [("cd", 9, b"")]
        run(
            machines,
            expected,
            symbols["LoadXaArchive"],
            (PATH, TABLE + 8),
            events=events,
        )
        count += 1
    expected = initial(machines, symbols=symbols)
    half(expected, symbols["XaPlaybackState"], -1)
    word(expected, symbols["XaPlayingTrack"], 0)
    run(
        machines,
        expected,
        symbols["LoadXaArchive"],
        (0, TABLE + 8),
        events=[("volume", 0, 0, 0), ("serial", 0, 0, 1)],
    )
    count += 1
    return count


def check_play(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for track in (7, -32768, 32767, 65543, -1, 0, 99):
        for start, end in ((0, 1), (0x123, 0x234), (0x8000, 0xFFFF)):
            entries = [
                (7, 0, 3, start, end),
                (-32768, 1, 255, start, end),
                (32767, 2, 17, start, end),
                (7, 1, 99, start, end),
                (99, 1, 6, 0, 0),
            ]
            expected = initial(machines, tracks=entries, symbols=symbols)
            for machine in machines:
                machine.responses = {
                    ("cd", 9): [0, 1],
                    ("cd_b", 13): [0, 1],
                    ("cd_b", 14): [0, 0, 1],
                }
            events = stop_events(2)
            selected = next(
                (i for i, row in enumerate(entries[:-1]) if row[0] == short(track)),
                None,
            )
            if selected is None:
                word(expected, symbols["XaPlayingTrack"], 0)
                half(expected, symbols["XaPlaybackState"], -1)
                run(machines, expected, symbols["PlayXaTrack"], (track,), 0, events)
            else:
                word(expected, symbols["XaPlayingTrack"], TABLE + selected * 8)
                half(expected, symbols["XaPlaybackState"], 0)
                base = bytes((1, 2, 3, 0xCD))
                first = bytes((start >> 8, start & 255, 0, 0))
                last = bytes((end >> 8, end & 255, 0, 0))
                word(
                    expected,
                    symbols["XaStartSector"],
                    sector(base) + (sector(first) + 150) * 2,
                )
                word(
                    expected,
                    symbols["XaEndSector"],
                    sector(base) + (sector(last) + 150) * 2 - 1,
                )
                events += [
                    ("pos_to_int", base),
                    ("pos_to_int", first),
                    ("pos_to_int", last),
                ]
                events += [("cd_b", 13, bytes((1, entries[selected][2])))] * 2
                events += [("cd_b", 14, b"\xc8")] * 3
                events += [
                    ("vsync", symbols["UpdateXaPlayback"]),
                    ("volume", 0, 73, 73),
                    ("master", 127, 127),
                ]
                run(machines, expected, symbols["PlayXaTrack"], (track,), 1, events)
            count += 1
    expected = initial(machines, playing=0, tracks=[(7, 1, 4, 0, 0)], symbols=symbols)
    half(expected, symbols["XaPlaybackState"], -1)
    run(machines, expected, symbols["PlayXaTrack"], (7,), 0, stop_events(0))
    return count + 1


def check_updates(machines, symbols=MAIN_SYMBOLS):
    count = 0
    for state, playing in itertools.product(
        (-32768, -1, 0, 1, 2, 3, 4, 5, 32767), (0, TABLE)
    ):
        if playing and state in (2, 3, 4):
            continue
        expected = initial(machines, playing=playing, state=state, symbols=symbols)
        events = []
        if playing and state in (0, 1):
            position = (
                location(1000, 0xAB) if state == 0 else bytes((0x12, 0x34, 0x56, 0xAB))
            )
            if state == 0:
                patch(expected, symbols["XaReadPosition"], position)
                events.append(("int_to_pos", 1000))
            half(expected, symbols["XaPlaybackState"], 2)
            word(expected, symbols["XaPlaybackOffset"], 0)
            events += [("cd", 2, position), ("cd", 22, b"")]
        run(machines, expected, symbols["UpdateXaPlayback"], events=events)
        count += 1
    for status in (-1, 0, 1, 2, 3, 4, 5, 0x10002):
        expected = initial(machines, state=2, symbols=symbols)
        for machine in machines:
            machine.sync_status = status
        events = [("sync", 1)]
        if status == 2:
            half(expected, symbols["XaPlaybackState"], 3)
            word(expected, symbols["XaReadResetWord"], 0)
            events.append(("cd", 27, b""))
        elif status == 5:
            half(expected, symbols["XaPlaybackState"], 1)
        run(machines, expected, symbols["UpdateXaPlayback"], events=events)
        count += 1
    for state, repeat, command, status, at in itertools.product(
        (3, 4),
        (0, 1, 255),
        (9, 17, 27),
        (0, 2, 5, 0x10002),
        (999, 1000, 1099, 1100, 1101),
    ):
        expected = initial(
            machines,
            state=state,
            tracks=[(7, repeat, 3, 0x123, 0x234), (0, 0, 0, 0, 0)],
            symbols=symbols,
        )
        for machine in machines:
            machine.sync_status, machine.last_command = status, command
            machine.reply = bytes(5) + location(at)[:3]
        events = [("sync", 1)]
        if status in (2, 5):
            events.append(("last",))
            if status == 2:
                patch(expected, symbols["XaReadPosition"], location(at, RETURN & 255))
                if command == 17:
                    events.append(("pos_to_int", location(at, RETURN & 255)))
                    if at >= 1100:
                        half(
                            expected,
                            symbols["XaPlaybackState"],
                            -1 if state == 4 and not repeat else 0,
                        )
                        if state == 4 and not repeat:
                            word(expected, symbols["XaPlayingTrack"], 0)
                            events += stop_events()
                    elif at >= 1000:
                        half(expected, symbols["XaPlaybackState"], 4)
                        word(expected, symbols["XaPlaybackOffset"], at - 1000)
                if command != 17 or at < 1100:
                    events.append(("cd_f", 17, b""))
            elif command != 17:
                half(expected, symbols["XaPlaybackState"], 1)
            else:
                events.append(("cd_f", 17, b""))
        run(machines, expected, symbols["UpdateXaPlayback"], events=events)
        count += 1
    return count


def check_callbacks(machines, symbols=MAIN_SYMBOLS):
    expected = initial(machines, symbols=symbols)
    for machine in machines:
        machine.mutations = {
            ("cd_b", 0): (
                (symbols["XaPlayingTrack"], "<I", TABLE + 8),
                (symbols["XaPlaybackState"], "<h", 3),
            ),
            ("cd", 0): (
                (symbols["XaTrackTable"], "<I", 0),
                (symbols["XaArchivePosition"], "<I", 0xFFFFFFFF),
            ),
        }
    word(expected, symbols["XaPlayingTrack"], TABLE + 8)
    half(expected, symbols["XaPlaybackState"], 3)
    word(expected, symbols["XaTrackTable"], TABLE + 16)
    patch(expected, symbols["XaArchivePosition"], machines[0].file_position)
    run(machines, expected, symbols["LoadXaArchive"], (PATH, TABLE + 16), events=None)

    entries = [(7, 0, 3, 0x123, 0x234), (7, 1, 29, 1, 2), (0, 0, 0, 0, 0)]
    expected = initial(machines, tracks=entries, symbols=symbols)
    for machine in machines:
        machine.mutations = {
            ("vsync", 0): ((symbols["XaTrackTable"], "<I", TABLE + 8),)
        }
    word(expected, symbols["XaTrackTable"], TABLE + 8)
    word(expected, symbols["XaPlayingTrack"], TABLE + 8)
    word(expected, symbols["XaStartSector"], sector(bytes((1, 2, 3))) + 150)
    word(expected, symbols["XaEndSector"], sector(bytes((1, 2, 3))) + 299)
    half(expected, symbols["XaPlaybackState"], 0)
    run(machines, expected, symbols["PlayXaTrack"], (7,), 1, events=None)

    for mutation, value, state, offset, end in (
        (symbols["XaPlayingTrack"], TABLE + 8, 0, 77, 1100),
        (symbols["XaPlaybackState"], 3, 0, 77, 1100),
        (symbols["XaEndSector"], 1200, 4, 100, 1200),
    ):
        expected = initial(machines, tracks=entries, symbols=symbols)
        for machine in machines:
            machine.reply = bytes(5) + location(1100)[:3]
            machine.mutations = {
                ("last" if mutation == symbols["XaEndSector"] else "sync", 0): (
                    (
                        mutation,
                        "<h" if mutation == symbols["XaPlaybackState"] else "<I",
                        value,
                    ),
                )
            }
        if mutation == symbols["XaPlayingTrack"]:
            word(expected, symbols["XaPlayingTrack"], TABLE + 8)
        half(expected, symbols["XaPlaybackState"], state)
        word(expected, symbols["XaPlaybackOffset"], offset)
        word(expected, symbols["XaEndSector"], end)
        patch(expected, symbols["XaReadPosition"], location(1100, RETURN & 255))
        run(machines, expected, symbols["UpdateXaPlayback"], events=None)
    return 5


def check_lifecycle(machines, symbols=MAIN_SYMBOLS):
    expected = initial(machines, playing=0, symbols=symbols)
    half(expected, symbols["XaPlaybackState"], -1)
    patch(expected, symbols["XaArchivePosition"], machines[0].file_position)
    run(machines, expected, symbols["LoadXaArchive"], (PATH, TABLE), events=None)
    base = sector(machines[0].file_position)
    start, end = base + 83 * 150, base + 154 * 150 - 1
    word(expected, symbols["XaPlayingTrack"], TABLE)
    half(expected, symbols["XaPlaybackState"], 0)
    word(expected, symbols["XaStartSector"], start)
    word(expected, symbols["XaEndSector"], end)
    run(machines, expected, symbols["PlayXaTrack"], (7,), 1, events=None)
    count = 2

    # Carry one track through a seek error/retry, first-position gate, active
    # playback, resume from its last position, end-of-track stop and idle calls.
    steps = (
        (symbols["UpdateXaPlayback"], 2, 17, None, 2, 0),
        (symbols["UpdateXaPlayback"], 0, 17, None, 2, 0),
        (symbols["UpdateXaPlayback"], 5, 17, None, 1, 0),
        (symbols["UpdateXaPlayback"], 2, 17, None, 2, 0),
        (symbols["UpdateXaPlayback"], 2, 17, None, 3, 0),
        (symbols["UpdateXaPlayback"], 2, 27, start - 1, 3, 0),
        (symbols["UpdateXaPlayback"], 2, 17, start - 1, 3, 0),
        (symbols["UpdateXaPlayback"], 2, 17, start, 4, 0),
        (symbols["UpdateXaPlayback"], 2, 17, start + 75, 4, 75),
        (symbols["ResumeXaTrack"], 2, 17, None, 1, 75),
        (symbols["UpdateXaPlayback"], 2, 17, None, 2, 0),
        (symbols["UpdateXaPlayback"], 2, 17, None, 3, 0),
        (symbols["UpdateXaPlayback"], 2, 17, end - 1, 4, end - 1 - start),
        (symbols["UpdateXaPlayback"], 2, 17, end, -1, end - 1 - start),
        (symbols["UpdateXaPlayback"], 2, 17, None, -1, end - 1 - start),
        (symbols["ResumeXaTrack"], 2, 17, None, -1, end - 1 - start),
    )
    for entry, status, command, at, state, offset in steps:
        for machine in machines:
            machine.sync_status, machine.last_command = status, command
            machine.responses = {("cd", 9): [0, 0, 1]}
            if at is not None:
                machine.reply = bytes(5) + location(at)[:3]
        if count == 2:
            patch(expected, symbols["XaReadPosition"], location(start, 0xAB))
        if at is not None:
            patch(expected, symbols["XaReadPosition"], location(at, RETURN & 255))
        if state == 3:
            word(expected, symbols["XaReadResetWord"], 0)
        if state == -1:
            word(expected, symbols["XaPlayingTrack"], 0)
        half(expected, symbols["XaPlaybackState"], state)
        word(expected, symbols["XaPlaybackOffset"], offset)
        run(machines, expected, entry, events=None)
        count += 1
    if any(machine.callback != 0 for machine in machines):
        raise ValueError("completed XA lifecycle retained a VSync callback")
    run(
        machines,
        expected,
        symbols["LoadXaArchive"],
        (0, 0),
        events=[("volume", 0, 0, 0), ("serial", 0, 0, 1)],
    )
    return count + 1


def check_signal_level(machines, symbols=MAIN_SYMBOLS):
    rng = random.Random(0x170C0)
    count = 0

    def check(samples, decoded_half):
        nonlocal count
        expected = initial(machines, symbols=symbols)
        buffer = owned((), ((symbols["XaDecodedSamples"] - 8, 2064),))
        expected.update(buffer)
        for machine in machines:
            for address, data in buffer.items():
                put(machine, address, bytes(data))
            machine.decoded_samples = struct.pack("<1024h", *samples)
            machine.decoded_half = decoded_half
            machine.sample_reads = []
        patch(expected, symbols["XaDecodedSamples"], struct.pack("<1024h", *samples))
        indices = range((1 - decoded_half) * 256, (1 - decoded_half) * 256 + 64, 4)
        result = min(sum(abs(samples[index]) for index in indices) // 1024, 99)
        run(
            machines,
            expected,
            symbols["GetXaSignalLevel"],
            result=result,
            events=[("decode", symbols["XaDecodedSamples"], 5)],
        )
        reads = [(index * 2, 2) for index in indices]
        if any(machine.sample_reads != reads for machine in machines):
            raise ValueError("XA signal level read a different sample sequence")
        count += 1

    for decoded_half in (0, 1):
        for amplitude in (
            -32768,
            -6337,
            -6336,
            -6335,
            -65,
            -64,
            -63,
            -1,
            0,
            1,
            63,
            64,
            65,
            6335,
            6336,
            6337,
            32767,
        ):
            check([amplitude] * 1024, decoded_half)
        for total in (1023, 1024, 1025, 100351, 100352, 100353, 101375, 101376, 101377):
            samples = [32767] * 1024
            for index in range(16):
                share, remainder = divmod(total, 16)
                value = share + (index < remainder)
                samples[(1 - decoded_half) * 256 + index * 4] = (
                    -value if index & 1 else value
                )
            check(samples, decoded_half)
        for index in range(512):
            samples = [0] * 512 + [32767] * 512
            samples[index] = -1024
            check(samples, decoded_half)
        for _ in range(16):
            check([rng.randrange(-32768, 32768) for _ in range(1024)], decoded_half)
    return count


def main():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before XA checks")
    machines = [
        XaMachine(original),
        XaMachine(rebuilt),
        XaMachine(rebuilt, source=True),
    ]
    units = {
        unit["source"]: unit
        for unit in json.loads((ROOT / "config/units.json").read_text())["game.exe"]
    }
    for name, address, _, rodata in SOURCES:
        path = f"src/game.exe/{name}.c"
        code = compile_fixture(
            ROOT / path, address, units[path].get("gp_externs", ()), rodata
        )
        put(machines[2], address, code)
    for name, check in (
        ("volume/archive", check_archive),
        ("track selection", check_play),
        ("state transitions", check_updates),
        ("callback mutations", check_callbacks),
        ("persistent lifecycle", check_lifecycle),
        ("decoded signal level", check_signal_level),
    ):
        print(
            f"XA {name}: {check(machines)} cases pass retail/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
