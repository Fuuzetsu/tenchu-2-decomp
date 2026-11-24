#!/usr/bin/env python3
"""Check trial placements and packed patrol creation with owned actor records.

Scalar oracles cover placement decisions, command decoding and retained bytes.
The verified heap supplies allocation results; AI assignment, patrol consumption
and cleanup execute. Actor construction, motion changes, equipment and pickups
are supplied boundaries. Full mission cases keep the earlier device/resource
boundaries. These instruction fixtures do not establish ordinary play.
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
from check_graphics import get, put
from check_memory import chain
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings
from check_trial_mission import (
    ACTOR,
    POSITION,
    STRIDE,
    GP,
    SEED,
    MissionMachine,
    events,
    field,
    initial,
    read,
    run_case,
    store,
)
from check_water_effects import peek

SCRATCH, HEAP_BYTES, ACTORS = 0x1F800000, 0x40000, 20
PAD = 0xC0DECAFE
PLACEMENT_CALLS = {
    "ReadPadPorts",
    "CreateActor",
    "UpdateMotion",
    "SetActorWeapon",
    "SetupActorThinking",
    "SetupActorInventory",
    "PlaceItemPickup",
    "CreateTrialActorPatrol",
    "valloc",
    "vfree",
    "memset",
}


def payload(name, args, contents):
    if name == "PlaceItemPickup":
        return (name, contents(args[0], 16), args[1])
    if name == "CreateActor":
        return (name, short(args[0]), contents(args[1], 16) if args[1] else None)
    if name in ("UpdateMotion", "SetupActorThinking", "CreateTrialActorPatrol"):
        return (name, args[0], short(args[1]))
    return (name, *args)


class PlacementMachine(MissionMachine):
    calls = {
        **MissionMachine.calls,
        "CreateTrialActorPatrol": 2,
        "valloc": 1,
        "SetupActorThinking": 2,
        "UpdateMotion": 2,
        "SetActorWeapon": 2,
        "SetupActorInventory": 1,
        "PlaceItemPickup": 2,
        "GetActorPatrolInput": 1,
        "ChangeCurrentActorAction": 2,
    }
    execute = MissionMachine.execute | {
        "SetupTrialMissionActors",
        "CreateTrialActorPatrol",
        "valloc",
        "vfree",
        "SetupActorThinking",
        "SetupActorInventory",
        "GetActorPatrolInput",
    }

    def __init__(self, image, module, symbols, sources=()):
        super().__init__(image, symbols, sources)
        put(self, 0x800CC2C8, module)
        self.cpu.mem_map(SCRATCH, 0x1000)
        self.mutations, self.created_kinds, self.motion_result = {}, {}, -1

    def configure(self, state, callback=None, pads=(), prompt=0, stop=None):
        self.placement_events = []

        def boundary(machine, name, index):
            for at, data in self.mutations.get((name, index), ()):
                put(self, at, data)
            if callback:
                callback(machine, name, index)

        super().configure(state, boundary, pads, prompt, stop)

    def observe(self, cpu, address, size, data):
        name = self.names[address]
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(self.calls[name])
        )
        index = self.indices[name]
        if name == "SetupTrialMissionActors":
            # The pickup vector's fourth word is an explicit stack input.
            store(self, cpu.reg_read(mips.UC_MIPS_REG_SP) - 52, PAD)
        if name in PLACEMENT_CALLS:
            self.placement_events.append(
                payload(name, args, lambda at, size: get(self, at, size))
            )
        super().observe(cpu, address, size, data)
        if name in self.execute:
            return
        s = self.symbols
        if name == "CreateActor":
            if short(args[0]) < 0:
                store(self, s["ActorCount"], 0, "<H")
                return
            count = read(self, s["ActorCount"], "<h")
            if not 1 <= count < ACTORS:
                raise ValueError("supplied constructor exceeded owned actor records")
            actor = ACTOR + count * STRIDE
            store(self, actor + 4, self.created_kinds.get(index, args[0]), "<B")
            store(self, s["Actors"] + count * 4, actor)
            store(self, s["ActorCount"], count + 1, "<H")
            cpu.reg_write(mips.UC_MIPS_REG_V0, actor)
        elif name == "UpdateMotion":
            store(self, args[0], args[1], "<H")
            result = self.motion_result if short(args[1]) == 0x700 else 0
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)


def state_for(machine, objective=7):
    s = machine.symbols
    state = initial(machine, objective=objective)
    state[s["Actors"] - 8] = bytearray(b"\x69" * 8 + bytes(ACTORS * 4) + b"\x96" * 8)
    for i in range(ACTORS):
        actor, position = ACTOR + i * STRIDE, POSITION + i * 64
        state[actor - 8] = bytearray(b"\x69" * 8 + b"\x35" * 360 + b"\x96" * 8)
        state[position - 8] = bytearray(b"\x69" * 8 + bytes(24) + b"\x96" * 8)
        word(state, actor, 0xABC00018)
        patch(state, actor + 4, bytes((0x10, 0, 0, 0)))
        half(state, actor + 8, 42)
        half(state, actor + 10, 99)
        half(state, actor + 14, 1700)
        half(state, actor + 20, 60)
        word(state, actor + 44, position)
        word(state, actor + 48, position + 16)
        patch(state, actor + 120, bytes(8))
        patch(state, actor + 148, bytes(92))
        word(state, s["Actors"] + i * 4, actor)
    half(state, s["ActorCount"], 1)
    # Includes two adjacent records for signed-index decoder checks.
    state[s["TrialMapPlacements"] - 164] = bytearray(b"\xff" * (22 * 164))
    state[s["TrialMapLayout"] - 8] = bytearray(
        b"\x69" * 8 + bytes(32 * 32 * 12) + b"\x96" * 8
    )
    state[s["MemoryBase"] - 8] = bytearray(
        b"\x69" * 8 + b"\xa7" * HEAP_BYTES + b"\x96" * 8
    )
    state[SCRATCH] = bytearray(b"\x71" * 1024)
    state[s["TrialActorSpawnOrigin"]] = bytearray(
        get(machine, s["TrialActorSpawnOrigin"], 16)
    )
    state[s["TrialPlacementItems"]] = bytearray(
        get(machine, s["TrialPlacementItems"], 16)
    )
    state[s["ActorThinkingRegistrations"]] = bytearray(
        get(machine, s["ActorThinkingRegistrations"], 17 * 8)
    )
    word(state, s["MemoryBase"], 0)
    word(state, s["MemoryBase"] + 4, HEAP_BYTES // 4 - 2)
    word(state, s["LastAllocation"], s["MemoryBase"] + 8)
    placement(state, s, 0, 0xFF, 17, 13, (0,))
    return state


def placement(state, s, index, kind, column, row, route=()):
    patch(
        state,
        s["TrialMapPlacements"] + index * 164,
        bytes((kind, column, row, len(route))) + bytes(route) + bytes(160 - len(route)),
    )


class Expected:
    def __init__(self, machines, component, state):
        self.machines, self.component, self.s = machines, component, component.symbols
        self.state = {at: bytearray(data) for at, data in state.items()}
        self.events, self.indices = [], Counter()
        self.mutations, self.created_kinds, self.motion_result = {}, {}, -1

    def value(self, at, fmt="<i"):
        return struct.unpack(fmt, peek(self.state, at, struct.calcsize(fmt)))[0]

    def emit(self, name, *args):
        index = self.indices[name]
        self.indices[name] += 1
        self.events.append(
            payload(name, args, lambda at, size: peek(self.state, at, size))
        )
        for at, data in self.mutations.get((name, index), ()):
            patch(self.state, at, data)
        return index

    def allocate(self, size):
        # Reuse only the separately reviewed allocator as a component oracle.
        machine = self.component
        machine.mutations = self.mutations
        machine.configure(self.state)
        machine.indices = self.indices.copy()
        result = machine.checked_call(self.s["valloc"], size) & 0xFFFFFFFF
        for at, contents in self.state.items():
            contents[:] = get(machine, at, len(contents))
        self.events.extend(machine.placement_events)
        self.indices = machine.indices.copy()
        return result

    def patrol(self, actor, index):
        self.emit("CreateTrialActorPatrol", actor, index)
        entry = self.s["TrialMapPlacements"] + short(index) * 164
        count = self.value(entry + 3, "<B")
        if count < 2:
            word(self.state, actor + 220, 0)
            return 0
        points = self.allocate((count + 1) * 12)
        x, z = (self.value(entry + i, "<B") for i in (1, 2))
        i = 0
        while i < self.value(entry + 3, "<B"):
            self.emit("memset", SCRATCH, 0, 12)
            patch(self.state, SCRATCH, bytes(12))
            command = self.value(entry + 4 + i, "<B")
            if command < 128:
                direction, wait = command & 3, 0
                dx, dz = ((0, -1), (1, 0), (0, 1), (-1, 0))[direction]
                x, z = short(x + dx), short(z + dz)
            else:
                direction, wait = command >> 2 & 3, command >> 4 & 7
            point = struct.pack(
                "<iihh", x * 2000 - 31000, 31000 - z * 2000, direction, wait
            )
            patch(self.state, SCRATCH, point)
            patch(self.state, points + i * 12, point)
            i += 1
        half(self.state, points + self.value(entry + 3, "<B") * 12 + 10, -1)
        half(self.state, actor + 216, 0)
        half(self.state, actor + 218, 1)
        word(self.state, actor + 220, points)
        return points

    def assign(self, actor, code):
        self.emit("SetupActorThinking", actor + 148, code)
        table = self.s["ActorThinkingRegistrations"]
        registrations = dict(
            (self.value(table + i * 8, "<h"), self.value(table + i * 8 + 4, "<I"))
            for i in range(17)
        )
        for i in range(1 if code < 3 else 4):
            part = code if code < 3 else code & (15 << (4 * i))
            word(self.state, actor + 224 + i * 4, registrations[part])
        word(self.state, actor, self.value(actor, "<I") | (16 if code >= 3 else 0))

    def position(self, actor, entry, height):
        x, z, direction = (self.value(entry + i, "<B") for i in (1, 2, 4))
        vector = struct.pack(
            "<4i",
            x * 2000 - 31000,
            height,
            31000 - z * 2000,
            ((direction & 12) << 8) + 2048,
        )
        patch(self.state, self.value(actor + 44, "<I"), vector)
        half(
            self.state,
            self.value(actor + 48, "<I") + 2,
            struct.unpack_from("<i", vector, 12)[0],
        )
        patch(self.state, actor + 60, vector)

    def setup(self):
        s, state = self.s, self.state
        base = s["TrialMapPlacements"]

        def cell(entry):
            return (
                s["TrialMapLayout"]
                + (self.value(entry + 2, "<B") * 32 + self.value(entry + 1, "<B")) * 12
            )

        half(state, s["TrialRemainingEnemies"], 0)
        self.position(
            self.value(s["PlayerActor"], "<I"),
            base,
            -(self.value(cell(base) + 4, "<H") >> 8) * 1000,
        )
        objective = self.value(s["TrialMissionHeaderData"] + 0x206, "<H") & 15
        self.emit("ReadPadPorts")
        for i in range(1, 20):
            entry = base + i * 164
            kind = self.value(entry, "<B")
            if kind == 255:
                continue
            at = cell(entry)
            heights = self.value(at + 4, "<H")
            height = (
                (heights & 255) if self.value(at + 6, "<H") & 1024 else -(heights >> 8)
            ) * 1000
            if 0x90 <= kind <= 0x93:
                x, z = (self.value(entry + n, "<B") for n in (1, 2))
                vector = struct.pack(
                    "<3iI", x * 2000 - 31000, height, 31000 - z * 2000, PAD
                )
                item = self.value(s["TrialPlacementItems"] + (kind & 15) * 4, "<I")
                self.events.append(("PlaceItemPickup", vector, item))
                index = self.indices["PlaceItemPickup"]
                self.indices["PlaceItemPickup"] += 1
                for at, data in self.mutations.get(("PlaceItemPickup", index), ()):
                    patch(state, at, data)
                continue
            created = self.emit("CreateActor", kind, s["TrialActorSpawnOrigin"])
            count = self.value(s["ActorCount"], "<h")
            actor = ACTOR + count * STRIDE
            patch(state, actor + 4, bytes((self.created_kinds.get(created, kind),)))
            word(state, s["Actors"] + count * 4, actor)
            half(state, s["ActorCount"], count + 1)
            self.position(actor, entry, height)
            kind = self.value(actor + 4, "<B")
            if kind == 17:
                half(state, actor + 8, 50)
                half(state, actor + 10, 50)
            group = 0
            target = self.value(s["PlayerActor"], "<I")
            if kind >> 4 == 1 or (objective == 0 and kind == 0xED):
                group, target = 1, 0
                if kind == 0xED:
                    half(state, actor + 8, -1)
            elif kind >> 4 == 6:
                group = 2
            elif objective in (3, 4):
                target = self.value(s["Actors"] + 4, "<I")
            word(state, actor + 92, target)
            if group != 1:
                self.emit("UpdateMotion", actor + 120, 0x700)
                half(state, actor + 120, 0x700)
            action = 0x100 if group != 1 and short(self.motion_result) < 0 else 0
            self.emit("UpdateMotion", actor + 120, action)
            half(state, actor + 120, action)
            if action:
                patch(state, actor + 5, b"\x01")
                word(state, actor, self.value(actor, "<I") | 2)
                self.emit("SetActorWeapon", actor, 0)
            if self.value(entry + 3, "<B") >= 2 or self.value(actor + 4, "<B") == 17:
                policy = 0x1518 if group == 2 else 0x2118 if i % 2 else 0x2128
            elif group == 1:
                policy = 0
            elif group == 2:
                policy = 0x1513
            else:
                policy = (0x2110 if i % 2 else 0x2120) + (4 if height > 0 else 3)
            self.assign(actor, policy)
            kind = self.value(actor + 4, "<B")
            if objective == 4 and kind == 16:
                half(state, actor + 8, 50)
                half(state, actor + 10, 50)
                word(state, actor + 224, s["IgnoreActorInput"])
            if (objective == 4 and kind == 16) or (objective != 4 and kind == 17):
                word(state, actor, self.value(actor, "<I") & ~16)
                word(state, actor + 228, 0)
            half(state, actor + 216, 0)
            half(state, actor + 218, 0)
            if self.value(entry + 3, "<B") < 2:
                word(state, actor + 220, 0)
            else:
                self.patrol(actor, i)
            half(state, actor + 148, i)
            self.emit("SetupActorInventory", actor)
            if group == 0:
                half(
                    state,
                    s["TrialRemainingEnemies"],
                    self.value(s["TrialRemainingEnemies"], "<h") + 1,
                )

    def check(self, before, entry, *args, result=None):
        for machine in self.machines:
            machine.mutations = self.mutations
            machine.created_kinds, machine.motion_result = (
                self.created_kinds,
                self.motion_result,
            )
            machine.configure(before)
            value = machine.checked_call(self.s[entry], *args) & 0xFFFFFFFF
            if result is not None and value != result:
                raise ValueError(f"{entry}: return {value:#x} != {result:#x}")
            if machine.placement_events != self.events:
                difference = next(
                    (i, a, b)
                    for i, (a, b) in enumerate(
                        itertools.zip_longest(machine.placement_events, self.events)
                    )
                    if a != b
                )
                raise ValueError(f"{entry}: boundary differs {difference}")
        verify(self.machines, self.state)


def sources(symbols):
    units = json.loads((ROOT / "config/units.json").read_text())
    specs = json.loads((ROOT / "config/images.json").read_text())
    wanted = {
        "valloc",
        "GetDirection",
        "FreeTrialActorPatrols",
        "SetupActorThinking",
        "GetActorPatrolInput",
    }
    result, at = [], SOURCE_ARENA + 0x10000
    for target in ("trial.exe", "trial/datamng.bin"):
        base = int(specs[target]["load"], 0) - specs[target]["header_size"]
        for unit in units[target]:
            if not wanted.intersection(unit.get("functions", ())):
                continue
            code = compile_fixture(
                ROOT / unit["source"], at, unit.get("gp_externs", ()), target=target
            )
            if len(code) != unit["size"]:
                raise ValueError(f"reviewed component extent changed: {unit['source']}")
            retail = base + int(unit["start"], 0)
            result.append(
                (
                    at,
                    code,
                    [(name, symbols[name] - retail) for name in unit["functions"]],
                )
            )
            at = (at + len(code) + 15) & ~15
    for file, name, gp, rodata in (
        ("src/trial.exe/actor_inventory.c", "SetupActorInventory", (), None),
        (
            "nonmatching/trial.exe/mission_placements.c",
            "SetupTrialMissionActors",
            ("TrialRemainingEnemies",),
            None,
        ),
        ("src/trial.exe/mission_patrol.c", "CreateTrialActorPatrol", (), None),
        ("nonmatching/trial.exe/mission.c", "RunTrialMission", GP, at + 0xC000),
    ):
        code = compile_fixture(
            ROOT / file, at, gp, target="trial.exe", rodata_address=rodata
        )
        result.append((at, code, [(name, 0)]))
        at = (at + len(code) + 15) & ~15
    return result


def patrol_cases(machines, component):
    count = 0
    s = component.symbols
    routes = [(), (0,), tuple(range(160))]
    routes += [(command, 128 | (command & 127)) for command in range(256)]
    routes += [(3,) * 160, (0, 1, 2, 3), (1, 3, 1), (0x80, 0xFF)]
    for index, route in itertools.product((-1, 1, 19), routes):
        state = state_for(component)
        placement(state, s, index, 3, 0 if index < 0 else 255, 0, route)
        half(state, ACTOR + 216, -19)
        half(state, ACTOR + 218, -1)
        word(state, ACTOR + 220, 0x80176540)
        expected = Expected(machines, component, state)
        pointer = expected.patrol(ACTOR, index)
        expected.check(state, "CreateTrialActorPatrol", ACTOR, index, result=pointer)
        count += 1
    return count


def placement_cases(machines, component):
    s, count = component.symbols, 0
    # All kinds, all objective nibbles, both placement parities, both height paths.
    for objective, kinds in itertools.product(
        range(16),
        ((0x10, 0x11, 0x1F, 0x60, 0x6F, 0xED, 3, 0x90, 0x91, 0x92, 0x93, 0xFF),),
    ):
        for shift, route_count, high, motion in itertools.product(
            (0, 1), (0, 1, 2), (False, True), (-1, 0, 0x10000, 0x18000)
        ):
            state = state_for(component, objective)
            for i, kind in enumerate(kinds, 1 + shift):
                placement(state, s, i, kind, i, i, (0xA5, 3)[:route_count])
                cell = s["TrialMapLayout"] + i * 33 * 12
                half(state, cell + 4, 0xFF7F)
                half(state, cell + 6, 0x400 if high else 0)
            expected = Expected(machines, component, state)
            expected.motion_result = motion
            expected.setup()
            expected.check(state, "SetupTrialMissionActors")
            count += 1
    for kind in range(256):
        state = state_for(component, kind & 15)
        placement(state, s, 1, kind, 31, 0, (3, 0xFC))
        expected = Expected(machines, component, state)
        expected.created_kinds = {0: (kind * 13) & 255}
        expected.setup()
        expected.check(state, "SetupTrialMissionActors")
        count += 1
    return count


def mutation_cases(machines, component):
    s, count = component.symbols, 0
    entry, actor = s["TrialMapPlacements"] + 164, ACTOR + STRIDE
    changes = {
        "ReadPadPorts": (
            (s["TrialMissionHeaderData"] + 0x206, b"\x04\x00"),
            (s["PlayerActor"], struct.pack("<I", ACTOR + 19 * STRIDE)),
        ),
        "CreateActor": ((entry + 1, bytes((27, 29))), (entry + 4, b"\xfc")),
        "UpdateMotion": ((entry + 3, b"\x01"), (actor + 4, b"\x11")),
        "SetupActorThinking": (
            (actor + 4, b"\x10"),
            (actor, struct.pack("<I", 0xFEDC0020)),
        ),
        "valloc": ((entry + 1, bytes((0, 255, 0))),),
        "memset": ((entry + 3, b"\x01"), (entry + 4, b"\xf4")),
        "SetupActorInventory": ((s["TrialRemainingEnemies"], b"\xff\x7f"),),
        "PlaceItemPickup": ((entry + 2 * 164, b"\x60"),),
    }
    for objective, (name, writes) in itertools.product((0, 3, 4), changes.items()):
        state = state_for(component, objective)
        placement(state, s, 1, 3, 1, 2, (0, 1, 2, 3))
        placement(state, s, 2, 0x90, 3, 4)
        placement(state, s, 3, 0xED, 5, 6)
        expected = Expected(machines, component, state)
        expected.mutations = {(name, 0): writes}
        expected.setup()
        expected.check(state, "SetupTrialMissionActors")
        count += 1
    for boundary, size in itertools.product(("valloc", "memset"), (0, 1, 2, 3, 4)):
        state = state_for(component)
        placement(state, s, 1, 3, 0, 255, (1, 2, 3, 0))
        expected = Expected(machines, component, state)
        expected.mutations = {
            (boundary, 0): ((entry + 3, bytes((size,))), (entry + 1, b"\xff\x00"))
        }
        pointer = expected.patrol(actor, 1)
        expected.check(state, "CreateTrialActorPatrol", actor, 1, result=pointer)
        count += 1
    for index in (0xFFFF, 0x10001):
        state = state_for(component)
        placement(state, s, short(index), 3, 0, 255, (0xFC, 3))
        expected = Expected(machines, component, state)
        pointer = expected.patrol(actor, index)
        expected.check(state, "CreateTrialActorPatrol", actor, index, result=pointer)
        count += 1
    return count


def route_lifetimes(machines, component, *, routes=None, frames=80):
    s, ticks = component.symbols, 0
    actor = ACTOR + STRIDE
    if routes is None:
        routes = ((0, 1, 2, 3, 0), (1, 1, 1), (0x80, 1, 0xFC, 3), (0xB4, 0xD8))
    for route in routes:
        state = state_for(component)
        placement(state, s, 1, 3, 15, 15, route)
        half(state, s["ActorCount"], 2)
        half(state, actor + 8, 0)  # Suppresses the unrelated random idle action.
        half(state, actor + 240, 0x10)
        word(state, s["CurrentActor"], actor)
        state[s["CurrentActorThinking"]] = bytearray(struct.pack("<I", actor + 148))
        state[s["ActorThinkingFlags"]] = bytearray(4)
        expected = Expected(machines, component, state)
        pointer = expected.patrol(actor, 1)
        expected.check(state, "CreateTrialActorPatrol", actor, 1, result=pointer)
        state = expected.state
        for _ in range(frames):

            def value(at, fmt="<h"):
                return struct.unpack(fmt, peek(state, at, struct.calcsize(fmt)))[0]

            index = value(actor + 216)
            point = pointer + index * 12
            patch(state, POSITION + 64, peek(state, point, 4))
            patch(state, POSITION + 64 + 8, peek(state, point + 4, 4))
            angle = read(component, s["TrialPatrolAngles"] + value(point + 8) * 2, "<h")
            half(state, POSITION + 64 + 18, angle)
            half(state, actor + 124, 20)
            before = {at: bytearray(data) for at, data in state.items()}
            seed = (value(SEED, "<I") * 0x41C64E6D + 12345) & 0xFFFFFFFF
            word(state, SEED, seed)
            result = value(actor + 240)
            turn_ticks, pause_ticks = value(actor + 152, "<B"), value(actor + 153, "<B")
            if turn_ticks:
                patch(state, actor + 152, bytes((turn_ticks - 1,)))
                if turn_ticks == 1:
                    half(state, actor + 124, 0)
            elif pause_ticks:
                patch(state, actor + 153, b"\0")
                result = 0
            else:
                step = value(actor + 218)
                if step < 0 and index == 0:
                    half(state, actor + 218, 1)
                    next_index = 1
                elif value(point + 22) == -1:
                    closed = peek(state, pointer, 8) == peek(state, point, 8)
                    half(state, actor + 218, 1 if closed else -1)
                    next_index = 0 if closed else index - 1
                else:
                    next_index = index + step
                half(state, actor + 216, next_index)
                wait = value(point + 10)
                patch(state, actor + 152, bytes((1, wait)) if wait > 0 else bytes(2))
                if wait > 0:
                    half(state, actor + 124, 0)
                    result = 0x20
            for machine in machines:
                machine.mutations, machine.created_kinds = {}, {}
                machine.configure(before)
                actual = machine.checked_call(s["GetActorPatrolInput"], actor)
                if actual != result:
                    raise ValueError(f"generated patrol input {actual} != {result}")
            verify(machines, state)
            ticks += 1
        records = []
        for machine in machines:
            machine.configure(state)
            machine.checked_call(s["FreeTrialActorPatrols"])
            if any(words & 0x80000000 for _, words in chain(machine, s)):
                raise ValueError(
                    "generated patrol allocation remained live after cleanup"
                )
            if read(machine, actor + 220, "<I") != pointer:
                raise ValueError(
                    "cleanup cleared the deliberately retained patrol pointer"
                )
            records.append(
                (
                    machine.placement_events,
                    {at: get(machine, at, len(data)) for at, data in state.items()},
                )
            )
        if any(record != records[0] for record in records[1:]):
            raise ValueError("generated patrol cleanup differs")
    return len(routes), ticks


def mission_lifetimes(machines):
    s, cases, frames = machines[0].symbols, 0, 0
    for objective, failure in itertools.product(range(7), (False, True)):
        state = state_for(machines[0], objective)
        placement(
            state, s, 1, 0x10 if objective in (3, 4) else 3, 17, 13, (0, 1, 2, 3, 0)
        )
        placement(state, s, 2, 0x11, 17, 13, (0xA4, 0xD8))
        placement(state, s, 3, 0x60, 17, 13, (1, 3))
        placement(state, s, 4, 0x90, 17, 13)
        if failure:
            half(state, ACTOR + 8, 0)
            half(state, ACTOR + 124, -32768)
        for machine in machines:
            machine.mutations, machine.created_kinds, machine.motion_result = {}, {}, -1

        def simulate(machine, name, index):
            if name != "ComputeActorCollisions":
                return
            if objective in (1, 2):
                store(machine, ACTOR + STRIDE + 8, 0, "<H")
            if objective == 5:
                store(machine, s["TrialItemCarriers"], ACTOR)
            elif objective == 6:
                for i in (1, 2, 3):
                    store(machine, s["TrialItemCarriers"] + 4 * i, ACTOR)

        record = run_case(
            machines,
            state,
            callback=simulate,
            result=int(failure),
            label=f"placed mission {objective, failure}",
        )
        allocations, frees = events(record, "valloc"), events(record, "vfree")
        pointers = [field(record, ACTOR + i * STRIDE + 220, "<I") for i in (1, 2, 3)]
        if (
            allocations != [(72,), (36,), (36,)]
            or len(set(pointers)) != 3
            or frees != [(pointer,) for pointer in pointers]
        ):
            raise ValueError("mission did not own all three decoded patrol lifetimes")
        if any(words & 0x80000000 for _, words in chain(machines[0], s)):
            raise ValueError("mission retained a live patrol allocation")
        if field(record, s["LastAllocation"], "<I") != 0:
            raise ValueError("mission did not reset its allocator marker")
        frames += len(events(record, "UpdateCamera"))
        cases += 1
    return cases, frames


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
        PlacementMachine(original, module, symbols),
        PlacementMachine(rebuilt, rebuilt_module, symbols),
        PlacementMachine(rebuilt, rebuilt_module, symbols, pack),
    ]
    component = PlacementMachine(original, module, symbols)
    count = patrol_cases(machines, component)
    print(f"Trial packed patrol creation: {count} scalar cases pass", flush=True)
    count = placement_cases(machines, component)
    print(f"Trial actor placement: {count} scalar cases pass", flush=True)
    count = mutation_cases(machines, component)
    print(f"Trial placement/patrol live boundaries: {count} cases pass", flush=True)
    lifetimes, ticks = route_lifetimes(machines, component)
    print(
        f"Trial generated patrols: {lifetimes} lifetimes / {ticks} actual AI ticks pass",
        flush=True,
    )
    cases, frames = mission_lifetimes(machines)
    print(
        f"Trial placed missions: {cases} complete returns / {frames} frames pass",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
