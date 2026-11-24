#!/usr/bin/env python3
"""Check poison-dart launch, projected trails, range expiry and contact ownership.

Reuses item/effect pools, SDK normalization and the blade flight fixture. Saved
JP dart records run real terrain/motion; projection and world attachments remain
bounded inputs. This is instruction evidence, not ordinary-play validation.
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
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_blade_control import (
    CODE,
    PARTS,
    TRAIL,
    ExpectedFlight,
    FlightMachine,
    prepare as flight_state,
    projectile_state,
)
from check_blade_control import MAIN_SYMBOLS as FLIGHT_SYMBOLS
from check_blade_launch import BladeMachine
from check_blade_launch import MAIN_SYMBOLS as LAUNCH_SYMBOLS
from check_effect_pool import (
    CURSOR as EFFECT_CURSOR,
    SLOTS as EFFECT_SLOTS,
    patch,
    reset as effect_reset,
    seed_list,
    word,
)
from check_explosives import step as explosive_step, recorded_cues
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_grapple_launch import CONTROL_SEED, GrappleMath
from check_item_motion import MOTION, SCALED
from check_item_pool import (
    ACTOR,
    CURSOR,
    IDENTITY,
    MODEL,
    POOL,
    POSITION,
    SLOTS,
    WORLD_RESULT,
)
from check_map_models import owned
from check_pickup_control import ACTOR_B
from check_sprite_spawns import half
from check_water_effects import construct, peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL, LIMIT = 0x800566EC, 0x80056898, 0x8008EA98
EFFECT_POOL = 0x80180008


class DartMachine(FlightMachine, BladeMachine):
    def __init__(self, image, codes=()):
        super().__init__(image, codes, symbols={**LAUNCH_SYMBOLS, **FLIGHT_SYMBOLS})
        for entry in (LAUNCH, CONTROL, MOTION):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (LAUNCH, CONTROL):
            return
        return super().boundary(cpu, SCALED if entry == MOTION else address, size, data)


class ExpectedDart(ExpectedFlight):
    def launch(self):
        slot = self.allocate()
        self.emit("world", self.read(ACTOR + 96, "<I") + 1060, 0)
        patch(self.state, WORLD_RESULT, struct.pack("<4i", *self.attachments[0]))
        half(self.state, slot, 8)
        half(self.state, slot + 2, 10)
        self.register(slot)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        velocity = self.normal(struct.unpack("<3i", peek(self.state, self.source, 12)))
        patch(self.state, slot + 104, struct.pack("<3i", *velocity))
        word(self.state, slot + 136, 700)
        word(self.state, slot + 116, 0)
        word(self.state, slot + 128, ACTOR)
        for axis in range(3):
            at = slot + 104 + axis * 4
            word(self.state, at, signed(self.read(at) * 700) >> 12)
        self.emit("trail_create")
        events = []
        effect = construct(self.state, self.effects, 0, 0, events)
        for event in events:
            self.emit("effect_" + event[0], *event[1:])
        half(self.state, effect + 12 + 0xC2, 2)
        word(self.state, slot + 144, effect + 12)
        half(self.state, slot + 102, -1)
        collision = COLLISIONS + self.collision(slot + 16, 1) * 48
        patch(self.state, collision + 28, struct.pack("<3h", 400, 400, 400))
        word(self.state, collision + 36, ACTOR)
        half(self.state, collision + 26, 0x5008)
        return slot + 8

    def control(self, result):
        self.emit("motion", peek(self.state, POOL + 8, 140))
        if result < 0:
            self.collision(POOL + 16, 0)
            self.remove(POOL)
            return
        word(self.state, POOL + 8, self.read(POOL + 8) + 700)
        if (
            result
            or not self.read(POOL + 136)
            or self.read(POOL + 8) > signed(self.read(LIMIT) << 4)
        ):
            self.remove_blade()
            return
        word(self.state, POOL + 16, 0)
        if self.read(POOL + 136) and self.read(POOL + 144, "<I"):
            self.emit("transform", peek(self.state, POOL + 40, 16), 0)
            x, _, z = self.velocity()
            right = (short(z >> 4), 0, short(signed(-x) >> 4))
            left = (short(signed(-z) >> 4), 0, short(x >> 4))
            self.emit("project", left, right, right)
            if self.depth >> 2 < 1024:
                self.trail(
                    struct.pack("<4hi", *self.xy[2], *self.xy[0], self.depth >> 2)
                )
            else:
                self.trail(clear=True)
        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
        if self.read(own + 16):
            self.query(True)
            while (index := self.query()) >= 0:
                contact = COLLISIONS + index * 48
                if (
                    self.read(contact + 36, "<I") != self.read(POOL + 128, "<I")
                    and not self.read(contact + 26, "<H") & 0x200
                ):
                    self.remove_blade()


def prepare(
    machines,
    math,
    *,
    launch=False,
    direction=(1200, -2400, 3600),
    source=POSITION,
    effects=0,
    distance=0,
    limit=1500,
    **settings,
):
    prior = flight_state((), math, **settings)
    state = prior.state
    state.update(effect_reset((), EFFECT_POOL))
    state.update(owned((), ((LIMIT - 8, 20),)))
    active = seed_list((), state, EFFECT_POOL, [i % 5 for i in range(effects)])
    word(state, EFFECT_CURSOR, EFFECT_SLOTS + effects * 4)
    expected = ExpectedDart(state, math, settings.get("changes"))
    expected.effects, expected.source = active, source
    expected.height, expected.material = 1000, 0
    expected.depth, expected.xy = prior.depth, prior.xy
    if launch:
        expected.reset()
        half(state, COLLISION_COUNT, 0)
        patch(state, source, struct.pack("<4i", *direction, -7654))
    else:
        half(state, POOL, 8)
        half(state, POOL + 2, 10)
        word(state, POOL + 8, distance)
        half(state, COLLISIONS + 48 + 26, 0x5008)
        patch(state, COLLISIONS + 48 + 28, struct.pack("<3h", 400, 400, 400))
        half(state, TRAIL + 0xC2, 2)
    word(state, LIMIT, limit)
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.mutations, machine.attachments = (
            settings.get("changes") or {},
            expected.attachments,
        )
        machine.depth, machine.xy = expected.depth, expected.xy
        machine.gte_control[:] = CONTROL_SEED
        machine.real_motion = False
    return expected


def step(machines, expected, entry, result=0):
    return explosive_step(
        machines,
        expected,
        entry,
        result,
        launch_entry=LAUNCH,
        launch_args=(ACTOR, expected.source),
    )


def checks(machines, math):
    count, traps = [0, 0], 0
    for direction, effects in itertools.product(
        (
            (0, 0, 0),
            (0, 4096, 0),
            (0, -4096, 0),
            (1, -1, 1),
            (1200, -2400, 3600),
            (-32768, 0, -32768),
            (46340, 0, 0),
            (46341, 0, 0),
            (-2147483648, 2147483647, -1),
        ),
        (0, 61, 62),
    ):
        expected = prepare(
            machines, math, launch=True, direction=direction, effects=effects
        )
        traps += step(machines, expected, LAUNCH)
        count[0] += 1
    for source in (WORLD_RESULT, POOL + 40, POOL + 104):
        expected = prepare(machines, math, launch=True, source=source)
        traps += step(machines, expected, LAUNCH)
        count[0] += 1
    for distance, result, speed, trail in itertools.product(
        (-2147483648, -701, -700, -1, 0, 23299, 23300, 23301, 2147483647),
        (-1, 0, 1),
        (0, 1, 700, -1),
        (False, True),
    ):
        expected = prepare(machines, math, distance=distance, speed=speed, trail=trail)
        step(machines, expected, CONTROL, result)
        count[1] += 1
    for limit, distance in itertools.product(
        (-2147483648, -1, 0, 43, 44, 134217727, 134217728, 2147483647),
        (-2147483648, 0, 2147483647),
    ):
        expected = prepare(machines, math, limit=limit, distance=distance)
        step(machines, expected, CONTROL)
        count[1] += 1
    for depth, count_before, index in itertools.product(
        (-2147483648, -1, 0, 4095, 4096, 4097, 2147483647), (0, 14, 15), (0, 15)
    ):
        expected = prepare(
            machines, math, depth=depth, trail_count=count_before, trail_next=index
        )
        step(machines, expected, CONTROL)
        count[1] += 1
    for flags, owner in itertools.product(
        (0, 0x100, 0x200, 0x1200, 0x2000, 0x4000, 0x5044, 0xFFFF), (ACTOR, ACTOR_B)
    ):
        expected = prepare(
            machines,
            math,
            contacts=((0, 0x200, ACTOR_B), (2, flags, owner), (3, 0x2000, ACTOR_B)),
        )
        step(machines, expected, CONTROL)
        count[1] += 1
    for entry, key, changes in (
        (LAUNCH, "allocate", [(ACTOR + 96, struct.pack("<I", MODEL + 88))]),
        (LAUNCH, "world", [(POSITION, struct.pack("<3i", 0, -4096, 0))]),
        (LAUNCH, "register", [(WORLD_RESULT, struct.pack("<4i", 99, -88, 77, -66))]),
        (LAUNCH, "trail_create", [(POOL + 104, struct.pack("<3i", 1, -2, 3))]),
        (LAUNCH, "collision", [(COLLISION_COUNT, struct.pack("<h", 5))]),
        (CONTROL, "motion", [(POOL + 136, bytes(4))]),
        (CONTROL, "motion", [(POOL + 8, struct.pack("<i", 23300))]),
        (
            CONTROL,
            "transform",
            [(POOL + 104, struct.pack("<3i", -2147483648, -1, 2147483647))],
        ),
        (CONTROL, "project", [(POOL + 144, struct.pack("<I", TRAIL + 256))]),
        (CONTROL, "project", [(POOL + 136, bytes(4))]),
        (CONTROL, "trail", [(POOL + 128, struct.pack("<I", ACTOR_B))]),
    ):
        expected = prepare(
            machines,
            math,
            launch=entry == LAUNCH,
            changes={key: changes},
            contacts=((2, 0x2000, ACTOR_B),),
        )
        traps += step(machines, expected, entry)
        count[int(entry == CONTROL)] += 1
    return count, traps


def lifecycle(machines, math):
    expected = prepare(machines, math, launch=True)
    step(machines, expected, LAUNCH)
    for _ in range(35):
        step(machines, expected, CONTROL)
    if ("remove", POOL) not in expected.events:
        raise ValueError("dart did not expire beyond its 24000-unit range")
    expected = prepare(machines, math, launch=True)
    for _ in range(33):
        step(machines, expected, LAUNCH)
    if expected.read(CURSOR, "<I") != SLOTS + 30 * 4 or len(expected.effects) != 33:
        raise ValueError("dart recycling changed item or trail ownership")
    return 69


def dart_state(machine):
    flight = projectile_state(machine, "Dart")["flight"]
    return {
        "owner": 0,
        "flight": flight,
        "distance": read(machine, POOL + 8, "<i")[0],
        "trail": bool(read(machine, POOL + 144, "<I")[0]),
    }


def replay(machines, math, directory, volume):
    files = volume_files(File(volume))
    map_id, map_bytes, count = None, None, 0
    with (directory / "jp-dart-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare(
                machines,
                math,
                launch=True,
                direction=row["direction"],
                limit=row["distance"] >> 4,
                depth=row["depth"] * 4,
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, COLLISIONS + 48, bytes(48), machines)
            word(state, TERRAIN, MAP, machines)
            patch(state, TERRAIN + 4, bytes(28), machines)
            half(state, COLLISION_COUNT, 1, machines)
            if map_id != row["map"]:
                map_id = row["map"]
                resource = files[
                    (
                        name_hash(r"o:\cdimage\game\stage\map" + str(map_id)),
                        name_hash("map.mcd"),
                    )
                ]
                if MAP + resource.size >= POOL - 8:
                    raise ValueError("dart map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            for launching in (True, False):
                snapshots, calls = None, None
                for machine in machines:
                    machine.real_motion = True
                    machine.attachments = (tuple(row["origin"]) + (0,),)
                    if not launching:
                        before = row["before"]
                        put(machine, POOL + 8, struct.pack("<i", before["distance"]))
                        put(
                            machine,
                            POOL + 136,
                            struct.pack(
                                "<2i",
                                before["flight"]["speed"],
                                before["flight"]["floor"],
                            ),
                        )
                        other = row["other_index"]
                        contact, part = COLLISIONS + other * 48, PARTS + other * 88
                        put(machine, contact, struct.pack("<I", part))
                        put(
                            machine, contact + 26, struct.pack("<H", row["other_flags"])
                        )
                        put(
                            machine,
                            contact + 36,
                            struct.pack("<I", ACTOR_B if row["other_owner"] else ACTOR),
                        )
                        put(
                            machine,
                            part + 24,
                            struct.pack("<3i", *row["other_position"]),
                        )
                        put(
                            machine,
                            COLLISIONS + 48 + 16,
                            struct.pack("<I", int(bool(row["other_flags"]))),
                        )
                        put(
                            machine,
                            COLLISIONS + 48 + 40,
                            struct.pack("<Q", 1 << other if row["other_flags"] else 0),
                        )
                        if dart_state(machine) != before:
                            raise ValueError(
                                f"dart record {number} changed pre-control state"
                            )
                    machine.events.clear()
                    machine.indices.clear()
                    machine.checked_call(
                        LAUNCH if launching else CONTROL,
                        *((ACTOR, POSITION) if launching else (POOL,)),
                    )
                    actual = dart_state(machine)
                    if actual != row["launch" if launching else "after"]:
                        raise ValueError(
                            f"saved JP dart state {number} differs: {actual=}"
                        )
                    if not launching:
                        alive = ("remove", POOL) not in machine.events
                        cues = recorded_cues(machine.events)
                        if alive != row["alive"] or cues != row["cues"]:
                            raise ValueError(
                                f"saved JP dart update {number} differs: {alive=}, {cues=}"
                            )
                    current = {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    }
                    if snapshots is None:
                        snapshots, calls = current, list(machine.events)
                    elif snapshots != current or machine.events != calls:
                        raise ValueError(
                            f"dart record {number} changes full owned state or callbacks"
                        )
                    if get(machine, MAP, len(map_bytes)) != map_bytes:
                        raise ValueError("dart replay modified the terrain resource")
            count += 1
    if not count:
        raise ValueError("dart replay received no records")
    return count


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
        raise ValueError("run exact GAME.EXE build before poison-dart checks")
    codes = (
        (
            LAUNCH,
            CODE,
            compile_fixture(ROOT / "src/game.exe/poison_dart_launch.c", CODE),
        ),
        (
            CONTROL,
            CODE + 0x1000,
            compile_fixture(
                ROOT / "nonmatching/game.exe/poison_dart_control.c", CODE + 0x1000
            ),
        ),
    )
    machines = [
        DartMachine(original),
        DartMachine(rebuilt),
        DartMachine(original, codes),
    ]
    math = GrappleMath(original)
    (launches, controls), traps = checks(machines, math)
    print(
        f"Poison darts: {launches} launches ({traps} SDK traps), {controls} controls and {lifecycle(machines, math)} lifetime/recycling steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP poison-dart records: {replay(machines, math, args.private, args.volume)} pass launch/update, ownership and full guarded state",
            flush=True,
        )


if __name__ == "__main__":
    main()
