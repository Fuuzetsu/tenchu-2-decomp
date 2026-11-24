#!/usr/bin/env python3
"""Check recovered audio catalogs and ambience through their actual consumers.

Retail, rebuilt and independent C run with relocated source tables and rejected
reads from the original spans. XA selection/update, CD-position arithmetic,
ambient RNG and sound arbitration execute. CD/SPU replies, introduction resources,
input and presentation remain supplied; this is not audible or ordinary play.
"""

import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
import check_audio as audio
from check_actor_setup import write
from check_effect_pool import patch, word
from check_geometry import ROOT, RETURN, SOURCE_ARENA, short
from check_graphics import get, put
import check_introduction as intro
from check_sprite_spawns import half
from check_trial_camera import verified_images
import check_xa as xa

OPEN, TRACK_DATA = 0x80160000, 0x80168000
AMBIENT_DATA, INTRO_DATA = audio.CODE + 0x8000, intro.CODE + 0x9000


def symbols_for(target):
    return {
        name: int(address, 16)
        for name, address in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / f"config/{target}.symbols.ld").read_text(),
        )
    }


def forbid_original(machine, start, size):
    put(machine, start, b"\xd3" * size)

    def reject(cpu, access, address, length, value, data):
        raise ValueError(f"source consumer read original audio table: {address:#x}")

    for at in (start, start & 0x1FFFFFFF):
        machine.cpu.hook_add(
            unicorn.UC_HOOK_MEM_READ, reject, begin=at, end=at + size - 1
        )


def compile_tables(target, payload):
    source = ROOT / ".build/fixtures/audio_catalog_source.c"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(
        '#include "audio.h"\n#include "introduction.h"\n'
        "void OpenAudioCatalog(int catalog, char *path) {\n"
        + (
            "    LoadXaArchive(path, catalog ? IntroductionTracks : MissionMusicTracks);\n"
            if target == "game.exe"
            else "    LoadXaArchive(path, MissionMusicTracks);\n"
        )
        + '}\n#include "../../src/game.exe/music_tracks.c"\n'
        + (
            '#include "../../src/game.exe/introduction_tracks.c"\n'
            if target == "game.exe"
            else ""
        )
    )
    code = compile_fixture(source, OPEN, target=target, data_address=TRACK_DATA)
    assert code[TRACK_DATA - OPEN :] == payload
    return code


def xa_sources(target, symbols):
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    selected = {
        "SetMasterVolume",
        "LoadXaArchive",
        "PlayXaTrack",
        "UpdateXaPlayback",
        "StopXaTrack",
    }
    result, address = [], SOURCE_ARENA
    for unit in units:
        if not selected.intersection(unit.get("functions", ())):
            continue
        rodata = address + unit["size"] if "rodata" in unit else None
        code = compile_fixture(
            ROOT / unit["source"],
            address,
            unit.get("gp_externs", ()),
            rodata_address=rodata,
            target=target,
        )
        assert len(code) == unit["size"] + unit.get("rodata", {}).get("size", 0)
        original = 0x80011800 + int(unit["start"], 0)
        result.append(
            (
                address,
                code,
                [
                    (symbols[name], symbols[name] - original)
                    for name in unit["functions"]
                ],
            )
        )
        address = (address + len(code) + 15) & ~15
    return result


def catalog_case(machine, symbols, data, table, index, payload, track, base, source):
    expected = xa.initial([machine], symbols=symbols)
    guard = b"\x69" * 8 + payload + b"\x96" * 8
    expected[data - 8] = bytearray(guard)
    put(machine, data - 8, guard)
    machine.file_position = base
    word(expected, symbols["XaPlayingTrack"], 0)
    half(expected, symbols["XaPlaybackState"], -1)
    word(expected, symbols["XaTrackTable"], table)
    patch(expected, symbols["XaArchivePosition"], base)
    xa.run(
        [machine],
        expected,
        OPEN if source else symbols["LoadXaArchive"],
        (index, xa.PATH) if source else (xa.PATH, table),
        events=[
            ("cd_b", 14, b"\x80"),
            ("search", b"\\TENCHU2\\XA\\TEST.XA;1"),
            ("cd", 9, b""),
        ],
    )
    rows = list(
        itertools.takewhile(
            lambda row: row[4], struct.iter_unpack("<hBBHH", payload[table - data :])
        )
    )
    row_index = next((i for i, row in enumerate(rows) if row[0] == short(track)), None)
    valid = row_index is not None
    events = xa.stop_events(0)
    calls = 2
    if valid:
        _, repeat, channel, first, last = rows[row_index]
        first_pos, last_pos = (
            bytes((first >> 8, first & 255, 0, 0)),
            bytes((last >> 8, last & 255, 0, 0)),
        )
        start = xa.sector(base) + (xa.sector(first_pos) + 150) * 2
        end = xa.sector(base) + (xa.sector(last_pos) + 150) * 2 - 1
        word(expected, symbols["XaPlayingTrack"], table + row_index * 8)
        half(expected, symbols["XaPlaybackState"], 0)
        word(expected, symbols["XaStartSector"], start)
        word(expected, symbols["XaEndSector"], end)
        events += [
            ("pos_to_int", base),
            ("pos_to_int", first_pos),
            ("pos_to_int", last_pos),
            ("cd_b", 13, bytes((1, channel))),
            ("cd_b", 14, b"\xc8"),
            ("vsync", symbols["UpdateXaPlayback"]),
            ("volume", 0, 73, 73),
            ("master", 127, 127),
        ]
    xa.run([machine], expected, symbols["PlayXaTrack"], (track,), int(valid), events)
    if not valid:
        return calls, 0

    # Keep the selected source record live through seek, playback and end handling.
    position = xa.location(start, 0xAB)
    patch(expected, symbols["XaReadPosition"], position)
    half(expected, symbols["XaPlaybackState"], 2)
    word(expected, symbols["XaPlaybackOffset"], 0)
    xa.run(
        [machine],
        expected,
        symbols["UpdateXaPlayback"],
        events=[("int_to_pos", start), ("cd", 2, position), ("cd", 22, b"")],
    )
    half(expected, symbols["XaPlaybackState"], 3)
    word(expected, symbols["XaReadResetWord"], 0)
    xa.run(
        [machine],
        expected,
        symbols["UpdateXaPlayback"],
        events=[("sync", 1), ("cd", 27, b"")],
    )
    for at in (start + 1, end):
        position = xa.location(at, RETURN & 255)
        machine.reply = bytes(5) + position[:3]
        patch(expected, symbols["XaReadPosition"], position)
        events = [("sync", 1), ("last",), ("pos_to_int", position)]
        if at < end:
            half(expected, symbols["XaPlaybackState"], 4)
            word(expected, symbols["XaPlaybackOffset"], at - start)
            events += [("cd_f", 17, b"")]
        elif repeat:
            half(expected, symbols["XaPlaybackState"], 0)
        else:
            half(expected, symbols["XaPlaybackState"], -1)
            word(expected, symbols["XaPlayingTrack"], 0)
            events += xa.stop_events()
        xa.run([machine], expected, symbols["UpdateXaPlayback"], events=events)
    half(expected, symbols["XaPlaybackState"], -1)
    word(expected, symbols["XaPlayingTrack"], 0)
    xa.run(
        [machine],
        expected,
        symbols["StopXaTrack"],
        events=xa.stop_events(int(bool(repeat))),
    )
    return calls + 5, 4


def check_catalogs(target, specs):
    original, rebuilt = verified_images(target, specs)
    symbols = symbols_for(target)
    symbols["SavedMusicVolume"] = 0x8001000B
    at, size = symbols["MissionMusicTracks"], 448 if target == "game.exe" else 160
    payload = original[at - 0x80011800 : at - 0x80011800 + size]
    code = compile_tables(target, payload)
    sources = xa_sources(target, symbols)
    groups = []
    for image, source in ((original, False), (rebuilt, False), (rebuilt, True)):
        machine = xa.XaMachine(
            image,
            symbols=symbols,
            gp=int(specs[target]["gp"], 0),
            sources=sources if source else (),
        )
        if source:
            put(machine, OPEN, code)
            forbid_original(machine, at, size)
        groups.append((machine, TRACK_DATA if source else at, source))
    cases = calls = updates = 0
    for index, offset, count in (
        ((0, 0, 20), (1, 160, 36)) if target == "game.exe" else ((0, 0, 20),)
    ):
        rows = list(struct.iter_unpack("<hBBHH", payload[offset : offset + count * 8]))
        tracks = [*range(max(row[0] for row in rows) + 2), -32768, -1, 65537]
        for track, base in itertools.product(
            tracks,
            (
                bytes((0, 2, 0, 0xAA)),
                bytes((1, 2, 3, 0xAA)),
                bytes((0x12, 0x34, 0x56, 0xAA)),
            ),
        ):
            for machine, data, source in groups:
                n, ticks = catalog_case(
                    machine,
                    symbols,
                    data,
                    data + offset,
                    index,
                    payload,
                    track,
                    base,
                    source,
                )
            cases += 1
            calls += n
            updates += ticks
    return cases, calls, updates


class AmbientMachine(audio.AudioMachine):
    def __init__(self, image, code=None, play=None):
        self.play = play
        super().__init__(
            image, code, intervals=AMBIENT_DATA if code else audio.INTERVALS
        )
        if play:
            self.load_source(SOURCE_ARENA, play)
            forbid_original(self, audio.INTERVALS, 48)

    def boundary(self, cpu, address, size, data):
        super().boundary(cpu, address, size, data)
        if address == audio.PLAY and self.play:
            cpu.reg_write(mips.UC_MIPS_REG_PC, SOURCE_ARENA)


def check_ambience(specs):
    original, rebuilt = verified_images("game.exe", specs)
    payload = original[audio.INTERVALS - 0x80011800 : audio.INTERVALS - 0x80011800 + 48]
    source = ROOT / ".build/fixtures/ambient_data_source.c"
    source.write_text(
        '#include "../../src/game.exe/audio_ambient_data.c"\n'
        '#include "../../src/game.exe/audio_ambient.c"\n'
    )
    code = compile_fixture(source, audio.CODE, audio.GP, data_address=AMBIENT_DATA)
    assert code[AMBIENT_DATA - audio.CODE :] == payload
    play = compile_fixture(ROOT / "src/game.exe/audio_play.c", SOURCE_ARENA)
    machines = [
        AmbientMachine(original),
        AmbientMachine(rebuilt),
        AmbientMachine(rebuilt, code, play),
    ]
    cases = audio.check_ambient(machines)
    ticks = submissions = 0
    for map_id in range(24):
        for machine in machines:
            audio.initialize(machine)
            put(machine, machine.intervals - 8, b"\x69" * 8 + payload + b"\x96" * 8)
            write(machine, audio.MAP_ID, "<h", map_id)
            write(machine, audio.SEED, "<I", 0x12345 + map_id)
            write(machine, audio.BANK, "<h", 7)
        for tick in range(320):
            outputs = []
            for machine in machines:
                write(machine, audio.TICK, "<i", tick)
                audio.invoke(machine, audio.AMBIENT)
                assert (
                    get(machine, machine.intervals - 8, 64)
                    == b"\x69" * 8 + payload + b"\x96" * 8
                )
                outputs.append((audio.snapshot(machine), machine.sounds[:]))
            assert outputs[1:] == outputs[:1] * 2, (map_id, tick)
            if struct.unpack_from("<h", payload, map_id * 2)[0] == 0:
                assert not machines[0].sounds
            ticks += 1
            submissions += len(machines[0].sounds)
    return cases, ticks, submissions


def check_introductions(specs):
    original, rebuilt = verified_images("game.exe", specs)
    payload = original[
        intro.TRACKS - 0x80011800 : intro.TRACKS - 0x80011800 + intro.TRACK_BYTES
    ]
    source = ROOT / ".build/fixtures/introduction_data_source.c"
    source.write_text(
        '#include "../../src/game.exe/introduction_tracks.c"\n'
        '#include "../../src/game.exe/introduction.c"\n'
    )
    code = compile_fixture(
        source,
        intro.CODE,
        ("CurrentResource",),
        rodata_address=intro.RODATA,
        data_address=INTRO_DATA,
    )
    assert code[INTRO_DATA - intro.CODE :] == payload
    groups = [
        (intro.IntroductionMachine(original), intro.TRACKS),
        (intro.IntroductionMachine(rebuilt), intro.TRACKS),
        (intro.IntroductionMachine(rebuilt, code), INTRO_DATA),
    ]
    forbid_original(groups[-1][0], intro.TRACKS, intro.TRACK_BYTES)
    frames = 0
    for resource in (2, 3, 4, 8, 9, 10, 11):
        results = [
            intro.check_case(
                [machine],
                original,
                resource=resource,
                audio_end=40,
                ready_after=2,
                table=table,
                table_data=payload,
            )
            for machine, table in groups
        ]
        assert results[1:] == results[:1] * 2
        frames += results[0]
    return 7, frames


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        cases, calls, updates = check_catalogs(target, specs)
        print(
            f"{target} audio catalogs: {cases} selections / {calls} carried calls / {updates} XA updates pass",
            flush=True,
        )
    cases, ticks, submissions = check_ambience(specs)
    print(
        f"Ambient tables: {cases} edge cases / {ticks} carried ticks / {submissions} supplied key-ons pass",
        flush=True,
    )
    cases, frames = check_introductions(specs)
    print(
        f"Introduction table: {cases} complete presentations / {frames} supplied frames pass",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
