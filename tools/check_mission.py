#!/usr/bin/env python3
"""Check the complete mission routine and reuse saved JP mission records.

Resource, actor, presentation and overlay calls are observed boundaries. SDK
formatting, TIM parsing, memory clearing, direction arithmetic and RNG execute.
These are instruction fixtures, not ordinary-play input recordings.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_campaign import (
    BoundaryStop,
    CHARACTER,
    CURRENT,
    MAP,
    TABLE,
    setup as campaign_setup,
)
from check_effect_pool import patch, word
from check_geometry import ROOT, signed
from check_graphics import get, make_tim, put
from check_map_models import owned
from check_map_objects import number
from check_sprite_spawns import half

RUN, CODE, RODATA = 0x80064A34, 0x801A0000, 0x801A8000
PLAYER, SPOTTER, COUNT, ACTORS = 0x8008E9C4, 0x8008E820, 0x8008E7D6, 0x800C2F58
TARGETS, STATS_POINTER, STATS = 0x800C6C38, 0x8008E46C, 0x801E0000
A, B, DATA = 0x801C0000, 0x801C0200, 0x801D0000
TICK, SEED, NOTE = 0x8008EAA4, 0x800D05E0, 0x8008E4CC
SAVE, CARRY, MAPPING = 0x80010000, 0x800107BE, 0x8008E4BC
GP = (
    "CurrentSequence",
    "CurrentCharacter",
    "CurrentMap",
    "PlayerActor",
    "StoryDamage",
    "StoryState",
    "MissionMusicRadar",
)
CALLS = {
    0x800646BC: ("prepare", 0),
    0x800627AC: ("loading", 1),
    0x8001524C: ("module", 1),
    0x80047FBC: ("textures", 1),
    0x80014F24: ("file", 1),
    0x8001779C: ("bundle", 1),
    0x80016834: ("sound_resources", 2),
    0x8001674C: ("volume", 1),
    0x80080710: ("format", 4),
    0x8001515C: ("pack", 1),
    0x800D0C60: ("equipment_init", 0),
    0x8003A44C: ("effects_init", 1),
    0x80052084: ("items_init", 0),
    0x80061AD0: ("hud_init", 0),
    0x8003AB60: ("map_effects_init", 1),
    0x8001A534: ("motions", 2),
    0x800D0C90: ("equipment_select", 0),
    0x8002D86C: ("terrain", 1),
    0x8001BED4: ("actor_resources", 0),
    0x8002F6F4: ("actors_load", 2),
    0x800482F4: ("map_load", 1),
    0x80016B9C: ("music_load", 2),
    0x800D1FA8: ("equipment_update", 1),
    0x8001A824: ("motion", 2),
    0x8001F728: ("weapon", 2),
    0x80061A1C: ("camera_init", 1),
    0x80051A94: ("selection", 1),
    0x8002F428: ("distance", 2),
    0x8001EB44: ("collision_enable", 2),
    0x8007FA10: ("clear", 3),
    0x800166A4: ("actuators", 0),
    0x80015D38: ("pad", 0),
    0x8006AA90: ("vsync", 1),
    0x80066008: ("ambient", 0),
    0x80060AD0: ("camera", 0),
    0x8001C8F0: ("actors", 0),
    0x8004C764: ("map_draw", 0),
    0x800529F4: ("items", 0),
    0x80061BD8: ("hud", 0),
    0x8003B134: ("effects", 0),
    0x80058AE0: ("map_screen", 1),
    0x80016A14: ("sound", 2),
    0x8001ECB4: ("actor_sound", 2),
    0x80016634: ("vibration", 4),
    0x80073DD0: ("tim", 2),
    0x8006C868: ("upload", 2),
    0x8006C5BC: ("sync", 1),
    0x800620DC: ("number", 4),
    0x80017280: ("present", 1),
    0x8001E318: ("activation", 0),
    0x8002E9E8: ("collisions", 0),
    0x80016C68: ("music", 1),
    0x8001FCBC: ("rumble", 3),
    0x8003BA58: ("fade", 4),
    0x80015394: ("poll", 0),
    0x800161C0: ("pad_reset", 0),
    0x8003B0DC: ("map_effects_clear", 1),
    0x8001B5AC: ("actor_reset", 2),
    0x8004CE34: ("map_free", 0),
    0x8003AB40: ("effects_reset", 1),
    0x80052608: ("items_free", 0),
    0x80016FEC: ("music_stop", 0),
}
EXECUTE = {"format", "clear", "tim", "distance"}


class MissionMachine(ThinkingMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.entry = CODE if code else RUN
        self.code = code
        if code:
            put(self, CODE, code)
        for at in CALLS:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def call(self, address, *arguments, instruction_limit=1000000):
        return super().call(address, *arguments, instruction_limit=instruction_limit)

    def read(self, address, fmt="<I"):
        return struct.unpack(fmt, get(self, address, struct.calcsize(fmt)))[0]

    def owned_memory(self, state):
        return {at: get(self, at, len(data)) for at, data in state.items()}

    def configure(
        self, state, results=None, changes=None, stops=(), callback=None, stack_byte=0
    ):
        for at, data in state.items():
            put(self, at, bytes(data))
        put(self, 0x801FE000, bytes([stack_byte]) * 0x1000)
        self.events, self.indices, self.random = [], {}, []
        self.results = {k: list(v) for k, v in (results or {}).items()}
        self.changes, self.stops = changes or {}, set(stops)
        self.callback = callback
        self.frame = -1

    def snapshot(self):
        actor, stats = self.read(PLAYER), self.read(STATS_POINTER)
        return (
            self.read(CURRENT, "<h"),
            self.read(CHARACTER, "<h"),
            self.read(MAP, "<h"),
            self.read(MAPPING),
            self.read(TICK),
            get(self, SAVE + 8, 8),
            get(self, CARRY, 35),
            get(self, stats, 16),
            actor,
            get(self, actor, 28),
            get(self, TARGETS, 12),
            self.read(NOTE, "<h"),
        )

    def observe(self, cpu, address, size, data):
        name, count = CALLS[address]
        index = self.indices.get(name, 0)
        self.indices[name] = index + 1
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        if self.callback:
            self.callback(self, name, index, args)
        if (name, index) in self.stops:
            raise BoundaryStop((name, index))
        for at, changed in self.changes.get((name, index), ()):
            put(self, at, changed)
        if name == "format":
            args = (*args[1:], self.read(cpu.reg_read(mips.UC_MIPS_REG_SP) + 16))
        elif name == "pack":
            args = (get(self, args[0], 128).split(b"\0", 1)[0],)
        elif name == "tim":
            args = args[:1]
        elif name == "upload":
            args = (get(self, args[0], 8), get(self, args[1], 2))
        self.events.append((name, args, self.snapshot()))
        if name in EXECUTE:
            return
        queue = self.results.get(name, [])
        value = queue.pop(0) if queue else DATA if name in ("file", "poll") else 0
        cpu.reg_write(mips.UC_MIPS_REG_V0, value & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(image, hero=0, map_id=3, kind=1):
    state = campaign_setup(image, sequence=0, hero=hero)
    # Keep the original initialized globals, then own every touched region.
    regions = (
        (0x8008E450, 0x7A0),
        (ACTORS - 8, 0x110),
        (TARGETS - 8, 28),
        (0x800C3C40, 32),
        (0x800D7400, 0x200),
        (SEED - 8, 20),
        (A - 8, 0x6200),
        (DATA - 8, 512),
        (STATS - 8, 32),
    )
    start, size = regions[0]
    state = {at: data for at, data in state.items() if not start <= at < start + size}
    state.update(owned((), regions))
    patch(state, start, image[start - 0x80011800 : start + size - 0x80011800])
    patch(state, 0x80085C2C, image[0x80085C2C - 0x80011800 : 0x80085C78 - 0x80011800])
    patch(state, STATS, bytes(16))
    word(state, STATS_POINTER, STATS)
    word(state, PLAYER, A)
    word(state, SPOTTER, B)
    half(state, COUNT, 2)
    half(state, CURRENT, 0)
    half(state, CHARACTER, hero)
    half(state, MAP, map_id)
    half(state, 0x8008E48C, -1)
    half(state, 0x8008EA94, 0)
    half(state, 0x8008EB66, 1)
    half(state, 0x8008EA70, -1)
    word(state, 0x8008E824, -1)
    word(state, 0x8008EA98, 1000)
    word(state, SEED, 0x12345678)
    half(state, NOTE, 36)
    patch(state, SAVE + 8, bytes(8))
    patch(state, CARRY, bytes([0x80, 0, 255]) + bytes(32))
    for i, at in enumerate((A, B)):
        word(state, ACTORS + i * 4, at)
        patch(state, at, bytes(0x200))
        word(state, at, 0x10)
        patch(state, at + 4, bytes([hero if i == 0 else 0x23]))
        half(state, at + 8, 100)
        half(state, at + 10, 100)
        word(state, at + 0x2C, at + 0x170)
        word(state, at + 0x30, at + 0x180)
    patch(state, TABLE, struct.pack("<8h", 0x30 | kind, 0, 1, 0, 0, 0, 0, 2))
    half(state, TABLE + 16, 0x40)
    patch(state, DATA, make_tim(0, list(range(16)), height=2))
    return state


def execute(machine):
    try:
        return "return", machine.checked_call(machine.entry)
    except BoundaryStop as stopped:
        return "stop", stopped.args[0]


def case(machines, state, runner=execute, **options):
    outcomes, memories, events = [], [], []
    for machine in machines:
        machine.configure(state, **options)
        outcomes.append(runner(machine))
        memories.append(machine.owned_memory(state))
        events.append(machine.events)
    for i in range(1, len(machines)):
        if outcomes[i] != outcomes[0]:
            raise ValueError(f"mission outcome differs: {outcomes}")
        if events[i] != events[0]:
            for at, (first, second) in enumerate(zip(events[0], events[i])):
                if first != second:
                    raise ValueError(f"mission boundary {at}: {first} != {second}")
            raise ValueError(
                f"mission event lengths differ: {len(events[0])}, {len(events[i])}"
            )
        for at, data in memories[0].items():
            if memories[i][at] != data:
                differences = [
                    j for j, (x, y) in enumerate(zip(data, memories[i][at])) if x != y
                ]
                raise ValueError(
                    f"mission guarded state differs at {at:#x} + {differences[:12]}"
                )
    return outcomes[0], memories[0], events[0]


def owned_checks(machines, image):
    count = 0
    for hero, map_id, flags, health in itertools.product(
        (0, 1, 2),
        (0, 1, 3, 11, 12, 13, 14, 23),
        (0x80, 0x81, 0x82, 0x84, 0x87),
        (0, 73),
    ):
        state = setup(image, hero, map_id)
        patch(state, CARRY, bytes([flags, health]))
        case(machines, state, stops=(("actuators", 0),))
        count += 1
    for result in (-32768, -1, 0, 1, 32767, 65535, 65536):
        state = setup(image)
        patch(state, CARRY + 2, b"\0")
        result_value, _, events = case(
            machines,
            state,
            results={"equipment_select": [result]},
            stops=(("actuators", 0),),
        )
        if result & 65535:
            if result_value != ("return", -3) or any(e[0] == "terrain" for e in events):
                raise ValueError(
                    "equipment cancellation did not use the early cleanup path"
                )
        count += 1
    for control, held, stack_byte in itertools.product(
        (0, 1, 2, 3, 4, 255), (0, 1, 0x401, 8, -1, 9), (0, 0x5B)
    ):
        state = setup(image)
        patch(state, SAVE + 13, bytes([control]))
        result, _, _ = case(
            machines, state, results={"pad": [held, 0, 8]}, stack_byte=stack_byte
        )
        if result != ("return", 1):
            raise ValueError(f"ordinary completion fixture returned {result}")
        count += 1
    # Reset holds reach the uninitialized finish-tick slot. Seed the same caller stack.
    for stack_byte in (0, 0x23, 0xAB):
        state = setup(image, kind=0)
        result, _, _ = case(
            machines, state, results={"pad": [9] * 60}, stack_byte=stack_byte
        )
        if result != ("return", -3):
            raise ValueError(f"reset hold returned {result}")
        count += 1
    for kind, expected in ((1, 1), (2, -2), (3, 2), (4, 3), (5, 4), (6, 5)):
        state = setup(image, kind=kind)
        if kind == 2:
            patch(state, STATS + 8, b"\1")
            half(state, TABLE + 8, 100)
        elif kind == 3:
            half(state, A + 8, 49)
        elif kind == 4:
            half(state, TABLE + 8, 0x23)
            half(state, B + 8, 0)
        elif kind == 5:
            half(state, TABLE + 8, 1)
            patch(state, STATS + 5, b"\1")
        elif kind == 6:
            patch(state, STATS + 5, b"\1")
        result, _, _ = case(machines, state)
        if result != ("return", expected):
            raise ValueError(f"objective {kind} complete exit differs: {result}")
        count += 1
    for failure, health, tick in itertools.product((0, 2), (0, 100), (178200, 178201)):
        state = setup(image, kind=0)
        half(state, TABLE + 6, failure)
        half(state, A + 8, health)
        half(state, A + 0x7C, 1)

        def set_tick(machine, name, index, args):
            if name == "collisions":
                put(machine, TICK, struct.pack("<i", tick))

        stops = (("pad", 1),) if health and tick == 178200 else ()
        result, _, _ = case(machines, state, callback=set_tick, stops=stops)
        if result != (("stop", ("pad", 1)) if stops else ("return", -1)):
            raise ValueError(f"death/timeout transition differs: {result}")
        count += 1
    for command, length, health in ((0x80085C2C, 11, 37), (0x80085C44, 26, 100)):
        state = setup(image)
        half(state, A + 8, health)
        inputs = list(
            struct.unpack_from("<" + "h" * length, image, command - 0x80011800)
        )
        result, after, _ = case(
            machines, state, results={"pad": [8, *reversed(inputs), 0, 8]}
        )
        if result != ("return", 1):
            raise ValueError(f"pause command exit differs: {result}")
        if length == 11:
            if (
                number(after, CARRY + 1, "<B") != 100
                or number(after, STATS + 8, "<B") != 1
            ):
                raise ValueError(
                    "pause healing failed to restore health and record penalty"
                )
        elif not number(after, SAVE + 8, "<B") & 0x80:
            raise ValueError("pause power command failed to enable its flag")
        count += 1
    state = setup(image)
    word(state, STATS_POINTER, SAVE + 0x7E0)
    patch(state, SAVE + 0x7E0, bytes(16))
    case(machines, state)
    count += 1
    for event, writes in (
        (
            ("volume", 0),
            [(MAP, struct.pack("<h", 12)), (CHARACTER, struct.pack("<h", 2))],
        ),
        (("motion", 0), [(PLAYER, struct.pack("<I", B))]),
        (("camera_init", 0), [(PLAYER, struct.pack("<I", B))]),
        (("collisions", 0), [(STATS_POINTER, struct.pack("<I", SAVE + 0x7E0))]),
        (("pad_reset", 0), [(MAP, struct.pack("<h", -1))]),
    ):
        state = setup(image)
        patch(state, CARRY, b"\x81\x49")
        patch(state, SAVE + 0x7E0, bytes([1]) + bytes(15))
        case(machines, state, changes={event: writes})
        count += 1
    # Deferred file completion and dead-player pause use different cleanup gates.
    state = setup(image)
    half(state, 0x8008E48C, 2)
    case(machines, state, results={"poll": [0, 0, DATA]})
    count += 1
    state = setup(image)
    half(state, A + 8, 0)
    half(state, A + 0x7C, 1)
    case(machines, state, results={"pad": [8, 0, 8]})
    return count + 1


def music_checks(machines, image):
    count = 0
    for kind, busy, playback, radar, tick, target_kind in itertools.product(
        (0, 3, 4),
        (0, 1),
        (-1, 0),
        (-2, -1, 0, 32767, 65535),
        (0, 30, 149, 150, -30),
        (0x23, 0xEF, 0xF2, 0xF9),
    ):
        state = setup(image, kind=kind)
        half(state, 0x8008EB66, busy)
        half(state, 0x8008EA70, playback)
        half(state, 0x8008EA22, 123)
        word(state, 0x8008E824, radar)
        patch(state, A + 4, bytes([target_kind]))

        def set_tick(machine, name, index, args):
            if name == "collisions":
                put(machine, TICK, struct.pack("<i", tick))

        _, after, events = case(machines, state, callback=set_tick, stops=(("pad", 1),))
        selected = [event[1][0] for event in events if event[0] == "music"]
        expected = []
        if busy == 0 and playback == -1:
            if kind in (3, 4):
                expected = [10 if target_kind in (0xEF, 0xF2, 0xF9) else 9]
            elif tick % 150 == 0:
                expected = {-2: [6], -1: [8]}.get(radar, [])
        if selected != expected:
            raise ValueError(
                f"mission music selection differs: {selected} != {expected}"
            )
        rumbles = [event[1] for event in events if event[0] == "rumble"]
        if rumbles != ([(A, 3, 1)] if tick % 30 == 0 and radar == 0 else []):
            raise ValueError("mission radar vibration cadence differs")
        if kind == 0 and not busy and playback == -1 and tick % 150 == 0:
            if number(after, 0x8008EA22, "<H") != radar & 65535:
                raise ValueError("mission music radar did not narrow to short")
        count += 1
    return count


def replay_population(machines, image, private):
    count = 0
    for line in (
        (private / "jp-mission-population-oracle.jsonl").read_text().splitlines()
    ):
        saved = json.loads(line)
        state = setup(image, hero=saved["hero"], kind=saved["kind"])
        half(state, COUNT, len(saved["actors"]))
        patch(state, TABLE + 8, struct.pack("<3h", *saved["targets"]))
        patch(state, STATS + 2, bytes(saved["before"]))
        ids = {0: None}
        for i, (kind, health) in enumerate(saved["actors"]):
            at = A + i * 0x200
            ids[at] = i
            patch(state, at, bytes(0x200))
            word(state, ACTORS + i * 4, at)
            patch(state, at + 4, bytes([kind]))
            half(state, at + 8, health)
            word(state, at + 0x2C, at + 0x170)
            word(state, at + 0x30, at + 0x180)
        _, after, _ = case(machines, state, stops=(("actuators", 0),))
        observed = [ids[number(after, TARGETS + i * 4, "<I")] for i in range(3)]
        population = [number(after, STATS + 2 + i, "<B") for i in range(3)]
        if observed != saved["selected"] or population != saved["population"]:
            raise ValueError(f"saved population case differs at {count}")
        count += 1
    if count != 240:
        raise ValueError(f"incomplete mission population records: {count}")
    return count


def mission_result(machine, finished):
    cpu = machine.cpu
    return dict(
        outcome=signed(cpu.reg_read(mips.UC_MIPS_REG_S2)),
        remaining=cpu.reg_read(mips.UC_MIPS_REG_S4),
        finished=finished,
        face=machine.observation["face"],
        fade=machine.observation["fade"],
        note=machine.observation["note"],
        seed=machine.read(SEED),
        yaw=machine.read(B + 0x182, "<h"),
        disabled=machine.read(A + 0xE0) == 0x800328C4,
        flags=[machine.read(A), machine.read(B)],
    )


def replay_conditions(machines, image, private):
    count = steps = 0
    for line in (private / "jp-mission-oracle.jsonl").read_text().splitlines():
        saved = json.loads(line)
        state = setup(image, kind=saved["kind"])
        patch(state, TABLE + 8, struct.pack("<4h", *saved["params"]))
        half(state, TABLE + 6, 2 if saved["failure"] else 0)
        half(state, TABLE + 16, 0x40 if saved["results"] else 0x10)
        word(state, SEED, saved["seed"])
        wanted = [saved["expected"], *(step["expected"] for step in saved["steps"])]

        def boundary(machine, name, index, args):
            if name == "collisions":
                machine.frame += 1
                frame = machine.frame
                machine.observation = dict(face=False, fade=None, note=None)
                if frame == 0:
                    # Same bounded initial state as mission-oracle.py, reached through
                    # the complete startup. S2/S4 are the reviewed retail/C locals.
                    machine.cpu.reg_write(
                        mips.UC_MIPS_REG_S2, saved["pending"] & 0xFFFFFFFF
                    )
                    machine.cpu.reg_write(mips.UC_MIPS_REG_S4, 0)
                    put(machine, TICK, struct.pack("<I", saved["tick"]))
                    put(
                        machine,
                        STATS,
                        struct.pack(
                            "<10B",
                            saved["kind"],
                            0,
                            *saved["population"],
                            saved["killed"],
                            0,
                            0,
                            saved["detected"],
                            0,
                        ),
                    )
                    put(machine, A + 5, bytes([saved["state"]]))
                    put(machine, A + 8, struct.pack("<h", saved["health"]))
                    put(machine, A + 0x7C, struct.pack("<h", saved["loops"]))
                    put(machine, A + 0x170, struct.pack("<3i", *saved["position"]))
                    put(machine, B + 0x170, struct.pack("<3i", 1000, 0, 2000))
                    put(machine, B + 0x182, struct.pack("<h", 300))
                    for i, target in enumerate(saved["targets"]):
                        at = A + 0x1400 + i * 0x200
                        put(
                            machine,
                            TARGETS + i * 4,
                            struct.pack("<I", at if target else 0),
                        )
                        if target:
                            put(machine, at + 8, struct.pack("<2h", *target))
                else:
                    put(
                        machine,
                        TICK,
                        struct.pack("<I", saved["steps"][frame - 1]["tick"]),
                    )
            elif machine.frame >= 0:
                if name in ("pad", "pad_reset"):
                    observed = mission_result(machine, name == "pad_reset")
                    expected = wanted[machine.frame]
                    if observed != expected:
                        raise ValueError(
                            f"saved mission {count}/{machine.frame}: {observed} != {expected}"
                        )
                    if machine.frame == len(wanted) - 1:
                        raise BoundaryStop(("record", machine.frame))
                elif name == "camera_init":
                    machine.observation["face"] = True
                elif name == "fade":
                    machine.observation["fade"] = args[0]
                elif name == "sound":
                    machine.observation["note"] = machine.read(NOTE, "<h")

        case(machines, state, callback=boundary)
        steps += len(wanted)
        count += 1
    if count != 1800:
        raise ValueError(f"incomplete mission objective records: {count}")
    return count, steps


def replay_exit(machines, image, private):
    entry = 0x80065E3C
    # Locate the unchanged exit arithmetic in independently linked text. This is
    # the recorder's existing slice, including the original SP+0x110 tick slot.
    prefix = image[entry - 0x80011800 : entry + 24 - 0x80011800]
    entries = []
    for machine in machines:
        if machine.code:
            if machine.code.count(prefix) != 1:
                raise ValueError(
                    "review mission exit adapter after code-generation changes"
                )
            entries.append(CODE + machine.code.index(prefix))
        else:
            entries.append(entry)
    count = 0
    for line in (private / "jp-campaign-exit-oracle.jsonl").read_text().splitlines():
        saved = json.loads(line)
        state = setup(image)
        word(state, SAVE + 4, saved["total"])
        word(state, STATS + 12, saved["time"])
        word(state, A, saved["flags"])
        half(state, A + 8, saved["health"])
        # The old private recorder calls actor+26 "breath"; it is selected item.
        patch(state, A + 26, bytes([saved["breath"]]))
        patch(state, CARRY, bytes([saved["oldflags"]]))
        patch(state, A + 0x150, bytes(saved["inventory"]))

        def run_slice(machine):
            cpu = machine.cpu
            cpu.reg_write(mips.UC_MIPS_REG_SP, 0x801FF000)
            cpu.reg_write(mips.UC_MIPS_REG_GP, 0x8008E464)
            cpu.reg_write(mips.UC_MIPS_REG_A2, A)
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0x88880000)
            put(machine, 0x801FF110, struct.pack("<i", saved["tick"]))
            try:
                cpu.emu_start(entries[machines.index(machine)], 0x80010000, count=1000)
            except BoundaryStop as stopped:
                return "stop", stopped.args[0]
            raise ValueError("campaign exit slice did not reach cleanup")

        _, after, _ = case(machines, state, runner=run_slice, stops=(("pad_reset", 0),))
        observed = dict(
            time=number(after, STATS + 12, "<i"),
            total=number(after, SAVE + 4, "<i"),
            health=number(after, CARRY + 1, "<B"),
            flags=number(after, CARRY, "<B"),
            breath=number(after, CARRY + 32, "<B"),
            inventory=[number(after, CARRY + 2 + i, "<B") for i in range(21)],
        )
        if observed != saved["expected"]:
            raise ValueError(
                f"saved mission exit {count}: {observed} != {saved['expected']}"
            )
        count += 1
    if count != 600:
        raise ValueError(f"incomplete mission exit records: {count}")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("build the exact GAME.EXE before mission checks")
    code = compile_fixture(ROOT / "src/game.exe/mission.c", CODE, GP, RODATA)
    machines = [
        MissionMachine(original),
        MissionMachine(rebuilt),
        MissionMachine(rebuilt, code),
    ]
    count = owned_checks(machines, original)
    print(
        f"Mission: {count} owned lifecycle/pause/reset cases pass retail/rebuilt/independent C",
        flush=True,
    )
    count = music_checks(machines, original)
    print(
        f"Mission: {count} music/radar scheduling cases pass with full boundary order/state",
        flush=True,
    )
    if args.private:
        count = replay_population(machines, original, args.private)
        print(f"Mission: all {count} saved JP population records pass", flush=True)
        count, steps = replay_conditions(machines, original, args.private)
        print(
            f"Mission: all {count} saved JP objective cases / {steps} condition-countdown steps pass",
            flush=True,
        )
        count = replay_exit(machines, original, args.private)
        print(
            f"Mission: all {count} saved JP carried-state/time exits pass", flush=True
        )


if __name__ == "__main__":
    main()
