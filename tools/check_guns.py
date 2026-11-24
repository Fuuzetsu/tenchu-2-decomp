#!/usr/bin/env python3
"""Check gun endpoint traces, delayed contacts and complete shot lifetimes.

Real SDK math, item/collision ownership and alerts execute. Owned traces/terrain
and world/audio/impact are supplied boundaries; existing private ranged records
also run actual terrain traversal. These are instruction checks, not play proof.
"""

import argparse
from functools import partial
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, load_map
from check_actor_setup import read
from check_blade_control import PARTS
from check_effect_pool import patch, word
from check_explosives import CODE, ROOT_POSITION, recorded_cues, step as explosive_step
from check_arrows import ArrowMachine, ExpectedArrow, prepare as arrow_inputs
from check_arrows import MAIN_SYMBOLS as ARROW_SYMBOLS
from check_fire_arrows import TARGET_POSITION, SCRATCH, DISTANCE
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_pool import ACTOR, POOL, POSITION
from check_item_motion import CURRENT, NODE
from check_trial_surfaces import extend_region
from check_pickup_control import ACTOR_B
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL = 0x8005D1D4, 0x8005D480
TRACE, TRAVERSE = 0x80052628, 0x8002E1D4
AIM_HIT, TRAVERSAL_HIT = 0x800C62E0, 0x800C3018


MAIN_SYMBOLS = {
    **ARROW_SYMBOLS,
    "FireActorGun": LAUNCH,
    "ControlGun": CONTROL,
    "TraceItemAim": TRACE,
    "TraverseTerrainRay": TRAVERSE,
    "ItemAimTracePosition": AIM_HIT,
    "TerrainTraversalPosition": TRAVERSAL_HIT,
    "TerrainCurrentNode": CURRENT,
    "GetHorizontalDistance": DISTANCE,
}


class GunMachine(ArrowMachine):
    def __init__(
        self, image, codes=(), *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()
    ):
        super().__init__(image, codes, symbols=symbols, gp=gp, sources=sources)
        self.real_trace, self.trace_reply = False, 0
        for name in (
            "FireActorGun",
            "ControlGun",
            "TraceItemAim",
            "TraverseTerrainRay",
            "GetHorizontalDistance",
        ):
            entry = self.redirects.get(symbols[name], symbols[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def call(self, address, *arguments):
        # Full terrain traversal can exceed the small isolated-helper budget.
        # Match the existing ranged recorder's cap, still requiring a return.
        return super().call(address, *arguments, instruction_limit=2000000)

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        symbols = self.symbols
        if entry in (symbols["FireActorGun"], symbols["ControlGun"]):
            return
        distance = self.redirects.get(
            symbols["GetHorizontalDistance"], symbols["GetHorizontalDistance"]
        )
        if (
            entry == symbols["SquareRoot0"]
            and distance <= cpu.reg_read(mips.UC_MIPS_REG_RA) < distance + 132
        ):
            return
        if entry == symbols["GetTerrainHeight"] and self.real_motion:
            return
        if entry not in (
            symbols["TraceItemAim"],
            symbols["TraverseTerrainRay"],
            symbols["GetHorizontalDistance"],
            symbols["GetTerrainHeight"],
        ):
            return super().boundary(cpu, address, size, data)
        a, b, c, d = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        if entry == symbols["GetHorizontalDistance"]:
            event = ("distance", a, b, read(self, a, "<3i"), read(self, b, "<3i"))
        elif entry == symbols["GetTerrainHeight"]:
            put(self, symbols["TerrainCurrentNode"], struct.pack("<I", NODE))
            put(self, NODE + 12, struct.pack("<H", self.material & 65535))
            event = ("terrain", *map(signed, (a, b, c, d)))
        else:
            event = (
                "trace" if entry == symbols["TraceItemAim"] else "traverse",
                a,
                get(self, a, 16),
                read(self, b, "<3h"),
                short(c),
            )
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if entry == symbols["GetTerrainHeight"]:
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.height & 0xFFFFFFFF)
        elif entry == symbols["GetHorizontalDistance"] or self.real_trace:
            return
        else:
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.trace_reply)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedGun(ExpectedArrow):
    def distance(self, a, b):
        self.emit(
            "distance",
            a,
            b,
            struct.unpack("<3i", peek(self.state, a, 12)),
            struct.unpack("<3i", peek(self.state, b, 12)),
        )
        put(self.math, SCRATCH, peek(self.state, a, 16))
        put(self.math, SCRATCH + 16, peek(self.state, b, 16))
        return self.math.call(
            self.symbols["GetHorizontalDistance"], SCRATCH, SCRATCH + 16
        )

    def terrain(self, slot, offset, mode=2):
        xyz = list(struct.unpack("<3i", peek(self.state, slot + 40, 12)))
        xyz[1] = signed(xyz[1] + offset)
        word(self.state, self.symbols["TerrainCurrentNode"], NODE)
        half(self.state, NODE + 12, self.material)
        self.emit("terrain", *xyz, mode)
        return self.height

    def alert(self, cause, position=POOL + 40):
        self.emit("alert", cause, position, peek(self.state, position, 16))
        duration = self.read(
            self.symbols["ActorAlertDurations"]
            + (self.read(self.symbols["GameDifficulty"], "<h") - 1) * 2,
            "<h",
        )
        duration = (
            duration >> 1
            if cause == 1
            else duration * 3 >> 2
            if cause == 2
            else duration
        )
        half(self.state, self.symbols["ActorAlertTimer"], duration)
        patch(
            self.state,
            self.symbols["ActorNoticePosition"],
            peek(self.state, position, 12),
        )
        word(self.state, self.symbols["ActorNoticePosition"] + 12, 1)

    def launch(self):
        slot = self.allocate()
        self.emit("world", self.read(ACTOR + 96, "<I") + 1060, 0)
        patch(
            self.state,
            self.symbols["ModelWorldPoint"],
            struct.pack("<4i", *self.attachments[0]),
        )
        self.emit(
            "sound",
            self.symbols["ModelWorldPoint"],
            58,
            peek(self.state, self.symbols["ModelWorldPoint"], 16),
        )
        half(self.state, slot, 29)
        half(self.state, slot + 2, 22)
        self.register(slot)
        patch(
            self.state, slot + 20, peek(self.state, self.symbols["IdentityMatrix"], 32)
        )
        patch(
            self.state, slot + 40, peek(self.state, self.symbols["ModelWorldPoint"], 16)
        )
        direction = self.normal(struct.unpack("<3i", peek(self.state, self.source, 12)))
        patch(self.state, slot + 104, struct.pack("<3i", *direction))
        step = tuple(short(value >> 4) for value in direction)
        word(self.state, slot + 116, 0)
        word(self.state, slot + 128, ACTOR)
        word(self.state, slot + 8, 0)
        word(self.state, slot + 132, self.target)
        if self.target:
            owner = self.read(slot + 128, "<I")
            distance = signed(
                self.distance(
                    self.read(owner + 44, "<I"), self.read(self.target + 44, "<I")
                )
                - 600
            )
            word(self.state, slot + 136, max(0, distance))
            self.emit(
                "trace",
                slot + 40,
                peek(self.state, slot + 40, 16),
                step,
                short(signed(self.read(slot + 136) << 8) >> 16),
            )
        else:
            self.emit("traverse", slot + 40, peek(self.state, slot + 40, 16), step, -1)
            if not self.trace_reply:
                word(self.state, slot + 136, 16000)
        if self.trace_reply:
            patch(self.state, slot + 40, peek(self.state, self.trace_reply, 16))
            word(self.state, slot + 136, 0)
        distance = self.read(slot + 136)
        if distance:
            for axis in range(3):
                at = slot + 40 + axis * 4
                word(
                    self.state,
                    at,
                    self.read(at)
                    + (signed(distance * self.read(slot + 104 + axis * 4)) >> 12),
                )
        half(self.state, slot + 102, -1)
        own = self.symbols["ActorCollisions"] + self.collision(slot + 16, 1) * 48
        patch(self.state, own + 28, struct.pack("<3h", 800, 1200, 800))
        word(self.state, own + 36, ACTOR)
        half(self.state, own + 26, 0x501D)
        return slot + 8

    def control(self, result):
        word(self.state, POOL + 16, 0)
        age = self.read(POOL + 8)
        word(self.state, POOL + 8, age + 1)
        if age <= 1:
            return
        own = self.symbols["ActorCollisions"] + self.read(POOL + 102, "<h") * 48
        if self.read(own + 16):
            self.query(True)
            while (index := self.query()) >= 0:
                if (
                    self.read(self.symbols["ActorCollisions"] + index * 48 + 26, "<H")
                    & 0x2000
                ):
                    self.sound(50)
        else:
            if self.read(POOL + 136):
                height = self.terrain(POOL, 0, 1)
                if height != -2147483648:
                    word(self.state, POOL + 44, height)
            x, y, z = self.velocity()
            self.emit("impact", self.xyz(), (signed(-x), y, signed(-z)))
            self.sound(59)
            self.alert(1)
        self.collision(POOL + 16, 0)
        self.remove(POOL)


def prepare(
    machines,
    math,
    *,
    launch=False,
    target=0,
    reply=0,
    source=POSITION,
    distance=16000,
    target_position=(9000, -5000, 7000),
    symbols=MAIN_SYMBOLS,
    **settings,
):
    prior = arrow_inputs(
        (), math, launch=launch, source=source, symbols=symbols, **settings
    )
    state = prior.state
    for address, size in (
        (symbols["ItemAimTracePosition"] - 8, 32),
        (symbols["TerrainTraversalPosition"] - 8, 32),
        (symbols["TerrainCurrentNode"] - 8, 20),
        (NODE - 8, 48),
        (ROOT_POSITION - 8, 32),
        (ACTOR_B - 8, 376),
        (TARGET_POSITION - 8, 32),
    ):
        extend_region((), state, address, size)
    expected = ExpectedGun(state, math, settings.get("changes"), symbols)
    expected.height, expected.material = prior.height, prior.material
    expected.source, expected.target, expected.trace_reply = source, target, reply
    word(state, ACTOR + 44, ROOT_POSITION)
    patch(state, ROOT_POSITION, struct.pack("<4i", -123, 456, -789, 1357))
    word(state, ACTOR_B + 44, TARGET_POSITION)
    patch(state, TARGET_POSITION, struct.pack("<4i", *target_position, -1111))
    for hit in (symbols["ItemAimTracePosition"], symbols["TerrainTraversalPosition"]):
        patch(state, hit, struct.pack("<4i", 987, -234, 567, -891))
    if not launch:
        half(state, POOL, 29)
        half(state, POOL + 2, 22)
        word(state, POOL + 136, distance)
        word(state, POOL + 116, 0)
        word(state, POOL + 128, ACTOR)
        half(state, symbols["ActorCollisions"] + 48 + 26, 0x501D)
        patch(
            state,
            symbols["ActorCollisions"] + 48 + 28,
            struct.pack("<3h", 800, 1200, 800),
        )
        word(state, symbols["ActorCollisions"] + 48 + 36, ACTOR)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.terrain_replies = ((expected.height, expected.material),)
        machine.mutations = settings.get("changes") or {}
        machine.attachments = expected.attachments
        machine.real_motion = machine.real_trace = machine.capture_removal = False
        machine.trace_reply = reply
        machine.indices.clear()
    return expected


def step(machines, expected, entry):
    return explosive_step(
        machines,
        expected,
        entry,
        launch_entry=expected.symbols["FireActorGun"],
        launch_args=(ACTOR, expected.target, expected.source),
    )


def checks(machines, math, symbols=MAIN_SYMBOLS):
    prepare_image = partial(prepare, symbols=symbols)
    counts, traps = [0, 0], 0
    for target, reply, direction in itertools.product(
        (0, ACTOR, ACTOR_B),
        (
            0,
            symbols["ItemAimTracePosition"],
            symbols["TerrainTraversalPosition"],
            POOL + 40,
            POOL + 104,
        ),
        ((0, 0, 0), (0, -4096, 0), (1200, -2400, 3600), (-32768, 0, -32768)),
    ):
        expected = prepare_image(
            machines, math, launch=True, target=target, reply=reply, direction=direction
        )
        traps += step(machines, expected, symbols["FireActorGun"])
        counts[0] += 1
    for offset in (
        -2147483648,
        -1,
        0,
        599,
        600,
        601,
        855,
        856,
        15999,
        32766,
        32767,
        2147483647,
    ):
        expected = prepare_image(
            machines,
            math,
            launch=True,
            target=ACTOR_B,
            target_position=(signed(-123 + offset), -9999, -789),
        )
        traps += step(machines, expected, symbols["FireActorGun"])
        counts[0] += 1
    for source in (symbols["ModelWorldPoint"], POOL + 40, POOL + 104):
        expected = prepare_image(
            machines, math, launch=True, target=ACTOR_B, source=source
        )
        traps += step(machines, expected, symbols["FireActorGun"])
        counts[0] += 1
    for age, distance, height in itertools.product(
        (-2147483648, -1, 0, 1, 2, 3, 2147483647),
        (-2147483648, -1, 0, 16000, 2147483647),
        (-2147483648, -10000, 1000),
    ):
        expected = prepare_image(
            machines, math, ticks=age, distance=distance, height=height
        )
        step(machines, expected, symbols["ControlGun"])
        counts[1] += 1
    for flags in (0, 0x40, 0x200, 0x1000, 0x1200, 0x2000, 0x4000, 0x6000, 0xFFFF):
        expected = prepare_image(
            machines,
            math,
            ticks=2,
            contacts=((0, flags, ACTOR), (2, 0x2000, ACTOR_B), (3, 0x2000, ACTOR)),
        )
        step(machines, expected, symbols["ControlGun"])
        counts[1] += 1
    for counter, mask in ((0, 1 << 2), (1, 0), (-1, 0)):
        expected = prepare_image(
            machines, math, ticks=2, contacts=((2, 0x2000, ACTOR_B),)
        )
        word(expected.state, symbols["ActorCollisions"] + 48 + 16, counter, machines)
        patch(
            expected.state,
            symbols["ActorCollisions"] + 48 + 40,
            struct.pack("<Q", mask),
            machines,
        )
        step(machines, expected, symbols["ControlGun"])
        counts[1] += 1
    for velocity, difficulty in itertools.product(
        ((-2147483648, 2147483647, -2147483648), (0, -4096, 0), (4096, 4096, 4096)),
        (1, 2, 3, 4),
    ):
        expected = prepare_image(machines, math, ticks=2, velocity=velocity)
        half(expected.state, symbols["GameDifficulty"], difficulty, machines)
        patch(
            expected.state,
            symbols["ActorAlertDurations"],
            struct.pack("<4h", -32768, -1, 0, 32767),
            machines,
        )
        step(machines, expected, symbols["ControlGun"])
        counts[1] += 1
    for entry, target, reply, key, changes in (
        (
            symbols["FireActorGun"],
            0,
            0,
            "sound",
            [
                (
                    symbols["ModelWorldPoint"],
                    struct.pack("<4i", -12345, 23456, -34567, 45678),
                )
            ],
        ),
        (
            symbols["FireActorGun"],
            ACTOR_B,
            0,
            "register",
            [(TARGET_POSITION, struct.pack("<4i", -123, 456, -789, 0))],
        ),
        (
            symbols["FireActorGun"],
            ACTOR_B,
            0,
            "distance",
            [(TARGET_POSITION, struct.pack("<4i", 10000, -2000, -3000, 0))],
        ),
        (
            symbols["FireActorGun"],
            ACTOR_B,
            0,
            "trace",
            [
                (POOL + 136, struct.pack("<i", 2147483647)),
                (POOL + 104, struct.pack("<3i", -2147483648, 1234567, -7654321)),
            ],
        ),
        (
            symbols["FireActorGun"],
            ACTOR_B,
            symbols["ItemAimTracePosition"],
            "trace",
            [
                (
                    symbols["ItemAimTracePosition"],
                    struct.pack("<4i", 2147483647, -2147483648, -1, 123),
                )
            ],
        ),
        (
            symbols["FireActorGun"],
            0,
            0,
            "traverse",
            [(POOL + 136, struct.pack("<i", 3))],
        ),
        (
            symbols["FireActorGun"],
            0,
            symbols["TerrainTraversalPosition"],
            "traverse",
            [(POOL + 128, struct.pack("<I", ACTOR_B))],
        ),
        (
            symbols["ControlGun"],
            0,
            0,
            "terrain",
            [
                (POOL + 44, struct.pack("<i", -99999)),
                (POOL + 104, struct.pack("<3i", 111, -222, 333)),
            ],
        ),
        (
            symbols["ControlGun"],
            0,
            0,
            "impact",
            [(POOL + 44, struct.pack("<i", 12345))],
        ),
        (
            symbols["ControlGun"],
            0,
            0,
            "sound",
            [(POOL + 48, struct.pack("<i", -12345))],
        ),
        (
            symbols["ControlGun"],
            0,
            0,
            "alert",
            [(symbols["GameDifficulty"], struct.pack("<h", 3))],
        ),
    ):
        expected = prepare_image(
            machines,
            math,
            launch=entry == symbols["FireActorGun"],
            target=target,
            reply=reply,
            ticks=2,
            changes={key: changes},
        )
        traps += step(machines, expected, entry)
        counts[int(entry == symbols["ControlGun"])] += 1
    return counts, traps


def lifecycle(machines, math, symbols=MAIN_SYMBOLS):
    prepare_image = partial(prepare, symbols=symbols)
    count = 0
    for target, reply, contact in itertools.product(
        (0, ACTOR_B), (0, symbols["ItemAimTracePosition"]), (False, True)
    ):
        expected = prepare_image(
            machines, math, launch=True, target=target, reply=reply
        )
        step(machines, expected, symbols["FireActorGun"])
        count += 1
        for _ in range(2):
            step(machines, expected, symbols["ControlGun"])
            if expected.events:
                raise ValueError("gun resolved before its contact delay expired")
            count += 1
        if contact:
            own = symbols["ActorCollisions"] + expected.read(POOL + 102, "<h") * 48
            word(
                expected.state,
                symbols["ActorCollisions"] + 2 * 48,
                PARTS + 2 * 88,
                machines,
            )
            half(
                expected.state,
                symbols["ActorCollisions"] + 2 * 48 + 26,
                0x2000,
                machines,
            )
            word(expected.state, own + 16, 1, machines)
            patch(expected.state, own + 40, struct.pack("<Q", 1 << 2), machines)
        step(machines, expected, symbols["ControlGun"])
        count += 1
        if ("remove", POOL) not in expected.events:
            raise ValueError("gun retained its expired shot")
    expected = prepare_image(machines, math, launch=True)
    for _ in range(33):
        step(machines, expected, symbols["FireActorGun"])
        count += 1
    return count


def gun_state(machine):
    def vector(address):
        return dict(zip(("x", "y", "z"), read(machine, address, "<3i"), strict=True))

    return {
        "owner": 0,
        "position": vector(POOL + 40),
        "direction": vector(POOL + 104),
        "distance": read(machine, POOL + 136, "<i")[0],
        "age": read(machine, POOL + 8, "<i")[0],
    }


def replay(machines, math, directory, volume, symbols=MAIN_SYMBOLS):
    prepare_image = partial(prepare, symbols=symbols)
    files = volume_files(File(volume))
    map_id, map_bytes, count = None, None, 0
    phases = Counter()
    with (directory / "jp-ranged-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            if row["kind"] != "Gun":
                continue
            target = ACTOR_B if row["target"] is not None else 0
            expected = prepare_image(
                machines,
                math,
                launch=True,
                target=target,
                target_position=row["target"] or (0, 0, 0),
                direction=row["direction"],
                seed=row["seed"],
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, symbols["ActorCollisions"] + 48, bytes(48), machines)
            patch(state, ROOT_POSITION, struct.pack("<4i", *row["origin"], 0), machines)
            word(state, symbols["CurrentTerrain"], MAP, machines)
            patch(state, symbols["CurrentTerrain"] + 4, bytes(28), machines)
            half(state, symbols["ActorCollisionCount"], 1, machines)
            if map_id != row["map"]:
                map_id = row["map"]
                resource = files[
                    (
                        name_hash(r"o:\cdimage\game\stage\map" + str(map_id)),
                        name_hash("map.mcd"),
                    )
                ]
                if MAP + resource.size >= POOL - 8:
                    raise ValueError("gun map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            for launching in (True, False):
                snapshots, calls = None, None
                for machine in machines:
                    machine.real_motion = machine.real_trace = True
                    machine.attachments = (tuple(row["origin"]) + (0,),)
                    if not launching:
                        put(machine, POOL + 8, struct.pack("<i", row["before"]["age"]))
                        other = row["other_index"]
                        contact, part = (
                            symbols["ActorCollisions"] + other * 48,
                            PARTS + other * 88,
                        )
                        put(machine, contact, struct.pack("<I", part))
                        put(
                            machine, contact + 26, struct.pack("<H", row["other_flags"])
                        )
                        put(machine, contact + 36, struct.pack("<I", ACTOR_B))
                        put(
                            machine,
                            part + 24,
                            struct.pack("<3i", *row["other_position"]),
                        )
                        put(
                            machine,
                            symbols["ActorCollisions"] + 48 + 16,
                            struct.pack("<I", int(bool(row["other_flags"]))),
                        )
                        put(
                            machine,
                            symbols["ActorCollisions"] + 48 + 40,
                            struct.pack("<Q", 1 << other if row["other_flags"] else 0),
                        )
                        if gun_state(machine) != row["before"]:
                            raise ValueError(
                                f"gun record {number} changed pre-control state"
                            )
                    machine.events.clear()
                    machine.indices.clear()
                    machine.checked_call(
                        symbols["FireActorGun"] if launching else symbols["ControlGun"],
                        *((ACTOR, target, POSITION) if launching else (POOL,)),
                    )
                    actual, cues = gun_state(machine), recorded_cues(machine.events)
                    if (
                        actual != row["launch" if launching else "after"]
                        or cues != row["launch_cues" if launching else "cues"]
                    ):
                        raise ValueError(
                            f"saved JP gun record {number} differs: {actual=}, {cues=}"
                        )
                    if launching:
                        if (
                            read(machine, symbols["RandomSeed"], "<I")[0]
                            != row["launch_seed"]
                        ):
                            raise ValueError(f"gun record {number} changed launch RNG")
                    else:
                        collision = (
                            ("remove", POOL) not in machine.events,
                            read(machine, symbols["ActorCollisions"] + 48 + 26, "<H")[
                                0
                            ],
                            list(
                                read(
                                    machine, symbols["ActorCollisions"] + 48 + 28, "<3h"
                                )
                            ),
                            0
                            if read(
                                machine, symbols["ActorCollisions"] + 48 + 36, "<I"
                            )[0]
                            else None,
                        )
                        if collision != (
                            row["alive"],
                            row["flags"],
                            row["size"],
                            row["owner"],
                        ):
                            raise ValueError(
                                f"gun record {number} changed collision/removal"
                            )
                    current = {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    }
                    if snapshots is None:
                        snapshots, calls = current, list(machine.events)
                    elif snapshots != current or machine.events != calls:
                        raise ValueError(
                            f"gun record {number} changes guarded state/callbacks"
                        )
                    if get(machine, MAP, len(map_bytes)) != map_bytes:
                        raise ValueError("gun replay modified terrain")
                if launching:
                    phases[(bool(target), row["launch"]["distance"] == 0)] += 1
            count += 1
    if not count:
        raise ValueError("gun replay received no records")
    return count, phases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--volume", type=Path)
    args = parser.parse_args()
    if bool(args.private) != bool(args.volume):
        parser.error("private replay requires both --private and --volume")
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before gun checks")
    codes = tuple(
        (
            entry,
            CODE + i * 0x1000,
            compile_fixture(ROOT / ("src/game.exe/" + stem + ".c"), CODE + i * 0x1000),
        )
        for i, (entry, stem) in enumerate(
            ((LAUNCH, "gun_launch"), (CONTROL, "gun_control"))
        )
    )
    machines = [GunMachine(original), GunMachine(rebuilt), GunMachine(original, codes)]
    math = GrappleMath(original)
    (launches, controls), traps = checks(machines, math)
    print(
        f"Guns: {launches} launches, {controls} controls ({traps} SDK traps) and {lifecycle(machines, math)} lifetime/recycling steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        count, phases = replay(machines, math, args.private, args.volume)
        print(
            f"Existing JP gun records: {count} pass launch/update, RNG, cues and full owned state; (target, zero distance) cases: {dict(phases)}",
            flush=True,
        )


if __name__ == "__main__":
    main()
