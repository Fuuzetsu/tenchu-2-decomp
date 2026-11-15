#!/usr/bin/env python3
"""Check caltrop scatter/settling and reuse the existing private JP records.

Real item/collision ownership, RNG and SDK math execute. Owned control cases
supply motion; private replay executes actual terrain/motion. World attachment,
final drawing, effects and audio are explicit boundaries, not ordinary play.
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
from check_actor_idle import next_random
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import COLLISIONS, read
from check_actor_thinking import SEED
from check_blade_control import FlightMachine, ExpectedFlight, prepare as flight_state
from check_effect_pool import patch, run, verify, word
from check_geometry import ROOT, SIN, COS, short, signed
from check_graphics import get, put
from check_grapple_launch import ExpectedGrapple, GrappleMath
from check_item_motion import MOTION, SCALED
from check_item_pool import (
    ACTOR,
    IDENTITY,
    LIST,
    MODEL,
    POOL,
    POSITION,
    STRIDE,
    WORLD_RESULT,
    initial,
)
from check_map_models import owned
from check_pickup_control import ACTOR_B
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

SPAWN, CONTROL, CODE, VIEW, ROTATION = (
    0x80055084,
    0x800553D0,
    0x801A0000,
    0x80094608,
    0x80153008,
)


class CaltropMachine(FlightMachine):
    def __init__(self, image, codes=()):
        super().__init__(image, codes)
        for entry in (SPAWN, CONTROL, MOTION):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (SPAWN, CONTROL):
            return
        # The shared fixture supplies/observes both motion helpers identically.
        return super().boundary(cpu, SCALED if entry == MOTION else address, size, data)


class ExpectedCaltrop(ExpectedFlight):
    def control_caltrop(self, result):
        if self.read(POOL + 8) == 0:
            self.emit("motion", peek(self.state, POOL + 8, 140))
            if result < 0:
                self.collision(POOL + 16, 0)
                self.remove(POOL)
                return
            if result:
                self.sound(53)
                own = COLLISIONS + self.read(POOL + 102, "<h") * 48
                word(self.state, own + 36, 0)
                word(self.state, POOL + 128, 0)
                word(self.state, POOL + 8, 1)
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))
        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
        if self.read(own + 16):
            self.query(True)
            while (index := self.query()) >= 0:
                flags = self.read(COLLISIONS + index * 48 + 26, "<H")
                if flags & 0x2000:
                    self.collision(POOL + 16, 0)
                    self.remove(POOL)
                elif not flags & 0x200:
                    word(self.state, POOL + 136, 0)


class ExpectedScatter(ExpectedGrapple):
    def scatter(self):
        direction = [
            signed(self.value(VIEW + 12 + i * 4, "<i") - self.value(VIEW + i * 4, "<i"))
            for i in (0, 2)
        ]
        for i in range(4):
            slot = self.allocate()
            half(self.state, slot, 5)
            half(self.state, slot + 2, 2)
            self.register(slot)
            patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
            action = self.value(ACTOR + 120, "<H")
            special = action in (0x310, 0x311)
            part = 5 if action == 0x310 else 11
            index = self.indices["world"]
            self.emit("world", self.value(ACTOR + 96) + 92 + part * 88, 0)
            patch(
                self.state,
                WORLD_RESULT,
                struct.pack(
                    "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
                ),
            )
            if special:
                sign = -1 if action == 0x310 else 1
                x = signed(direction[0] + sign * signed((direction[1] >> 2) * i))
                z = signed(direction[1] - sign * signed((direction[0] >> 2) * i))
                word(self.state, slot + 104, x)
                word(self.state, slot + 112, z)
                patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
                for axis in (0, 2):
                    root = self.value(ACTOR + 44)
                    at = slot + 40 + axis * 4
                    word(
                        self.state,
                        at,
                        self.value(at, "<i")
                        + signed(
                            self.value(WORLD_RESULT + axis * 4, "<i")
                            - self.value(root + axis * 4, "<i")
                        ),
                    )
                word(self.state, slot + 108, 0)
                velocity = self.normal((x, 0, z))
                patch(self.state, slot + 104, struct.pack("<3i", *velocity))
                word(self.state, slot + 108, 0)
            else:
                patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
                yaw = short(
                    self.value(self.value(ACTOR + 48) + 2, "<h") + i * 256 - 512
                )
                self.emit("move", slot + 104, -1, 0, yaw)
                self.emit("sin", yaw)
                x = self.math.call(SIN, yaw)
                self.emit("cos", yaw)
                z = self.math.call(COS, yaw)
                patch(self.state, slot + 104, struct.pack("<3i", x, 0, z))
            self.emit("random", self.value(SEED))
            seed, random = next_random(self.value(SEED))
            word(self.state, SEED, seed)
            speed = (random & 255) + 52
            word(self.state, slot + 136, speed)
            for axis in range(3):
                at = slot + 104 + 4 * axis
                word(self.state, at, signed(self.value(at, "<i") * speed) >> 12)
            word(self.state, slot + 128, ACTOR)
            word(self.state, slot + 116, 16)
            half(self.state, slot + 102, -1)
            index = self.collision(slot + 16, 1)
            patch(
                self.state,
                COLLISIONS + index * 48 + 28,
                struct.pack("<3h", 400, 400, 400),
            )
            half(self.state, COLLISIONS + index * 48 + 26, 0x5005)
            word(self.state, COLLISIONS + index * 48 + 36, ACTOR)
        return slot + 8


def spawn_state(
    machines,
    math,
    *,
    action=0x806,
    yaw=1234,
    direction=(1000, -2000, 3000),
    seed=0,
    changes=None,
    alias=False,
    attachments=None,
):
    state = initial(())
    state.update(owned((), ((VIEW - 8, 48), (ROTATION - 8, 24))))
    expected = ExpectedScatter(state, math, changes)
    if attachments is not None:
        expected.attachments = attachments
    expected.reset()
    expected.events.clear()
    expected.indices.clear()
    half(state, ACTOR + 120, action)
    word(state, ACTOR + 44, WORLD_RESULT if alias else POSITION)
    word(state, ACTOR + 48, ROTATION)
    half(state, ROTATION + 2, yaw)
    patch(state, VIEW, struct.pack("<6i", 0, 0, 0, *direction))
    word(state, SEED, seed)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.mutations, machine.attachments = changes or {}, expected.attachments
        machine.indices.clear()
        machine.normal_address = None
    return expected


def scatter(machines, expected):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
        machine.normal_address = None
    try:
        result = expected.scatter()
    except unicorn.UcError as fault:
        if fault.errno != unicorn.UC_ERR_EXCEPTION:
            raise
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(SPAWN, ACTOR)
            except unicorn.UcError as actual:
                if (
                    actual.errno != fault.errno
                    or machine.normal_address != expected.math.normal_address
                ):
                    raise ValueError(
                        "caltrop scatter changed SDK normalization trap"
                    ) from actual
            else:
                raise ValueError("caltrop scatter stopped trapping SDK overflow")
            if machine.events != expected.events:
                raise ValueError("trapping caltrop scatter changed callback order")
        verify(machines, expected.state)
        return True
    run(machines, expected.state, SPAWN, (ACTOR,), result, expected.events)
    return False


def control_state(machines, math, *, ticks=0, changes=None, **settings):
    prior = flight_state(machines, math, changes=changes, **settings)
    expected = ExpectedCaltrop(prior.state, math, changes)
    half(expected.state, POOL, 5, machines)
    half(expected.state, POOL + 2, 2, machines)
    word(expected.state, POOL + 8, ticks, machines)
    own = COLLISIONS + expected.read(POOL + 102, "<h") * 48
    half(expected.state, own + 26, 0x5005, machines)
    return expected


def control(machines, expected, result=0):
    expected.events.clear()
    expected.indices.clear()
    expected.control_caltrop(result)
    for machine in machines:
        machine.motion_result = result
        machine.indices.clear()
    run(machines, expected.state, CONTROL, (POOL,), events=expected.events)


def checks(machines, math):
    settings = [
        dict(action=a, yaw=y, seed=s)
        for a, y, s in itertools.product(
            (-32768, 0x30F, 0x310, 0x311, 0x312, 0x806),
            (-32768, 0, 32767),
            (0, 123456789, 0xFFFFFFFF),
        )
    ]
    settings += [
        dict(action=a, direction=d)
        for a, d in itertools.product(
            (0x310, 0x311),
            ((0, 0, 0), (1, 0, -1), (-32768, 0, -32768), (2147483647, 0, -2147483648)),
        )
    ]
    settings += [dict(action=0x310, alias=True)]
    settings += [
        dict(action=0x310, changes={key: changes})
        for key, changes in (
            (("world", 0), [(VIEW + 12, struct.pack("<3i", -9999, 0, 3333))]),
            (("world", 1), [(ACTOR + 120, struct.pack("<h", 0x806))]),
            ("register", [(ACTOR + 96, struct.pack("<I", MODEL + 88))]),
            ("random", [(SEED, struct.pack("<I", 0xFFFFFFFF))]),
        )
    ]
    trapped = 0
    for setting in settings:
        try:
            trapped += scatter(machines, spawn_state(machines, math, **setting))
        except Exception as error:
            raise ValueError(f"caltrop spawn case failed: {setting}") from error
    controllers = 0
    for ticks, result, flags in itertools.product(
        (-1, 0, 1, 2147483647),
        (-1, 0, 1),
        (0, 0x200, 0x1000, 0x1200, 0x2000, 0x4000, 0x5005),
    ):
        expected = control_state(
            machines, math, ticks=ticks, contacts=((0, flags, ACTOR_B),)
        )
        control(machines, expected, result)
        controllers += 1
    for key, changes in (
        ("motion", [(POOL + 8, struct.pack("<i", -1))]),
        ("sound", [(POOL + 102, struct.pack("<h", 3))]),
        ("draw", [(COLLISIONS + 48 + 40, struct.pack("<Q", 0))]),
    ):
        expected = control_state(
            machines, math, changes={key: changes}, contacts=((0, 0x2000, ACTOR_B),)
        )
        control(machines, expected, 1)
        controllers += 1
    return len(settings), trapped, controllers


def sequences(machines, math):
    expected = spawn_state(machines, math)
    for _ in range(8):
        scatter(machines, expected)
    expected = control_state(machines, math)
    for result in (0, 0, 1, -1):
        control(machines, expected, result)
    word(expected.state, COLLISIONS + 48 + 16, 1, machines)
    patch(expected.state, COLLISIONS + 48 + 40, struct.pack("<Q", 1), machines)
    half(expected.state, COLLISIONS + 26, 0x2000, machines)
    control(machines, expected)
    if expected.read(LIST + 4, "<I"):
        raise ValueError("settled caltrop remained linked after body contact")
    return 13


def caltrop_state(machine, slot=POOL):
    def vector(address):
        return dict(zip(("x", "y", "z"), read(machine, address, "<3i"), strict=True))

    return {
        "owner": 0 if read(machine, slot + 128, "<I")[0] else None,
        "settled": bool(read(machine, slot + 8, "<I")[0]),
        "flight": {
            "position": vector(slot + 40),
            "velocity": vector(slot + 104),
            "gravity": read(machine, slot + 116, "<i")[0],
            "speed": read(machine, slot + 136, "<i")[0],
            "floor": read(machine, slot + 140, "<i")[0],
            "submerged": bool(read(machine, slot + 12, "<I")[0] & 1),
        },
    }


def replay(machines, math, directory, volume):
    def xyz(vector):
        return tuple(vector[axis] for axis in ("x", "y", "z"))

    files = volume_files(File(volume))
    map_id, map_bytes, count = None, None, 0
    with (directory / "jp-caltrop-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = spawn_state(
                machines,
                math,
                action=row["action"],
                yaw=row["yaw"],
                direction=tuple(row["direction"]),
                seed=row["seed"],
                attachments=(tuple(row["origin"]) + (0,),),
            )
            patch(expected.state, POOL, bytes(STRIDE * 4), machines)
            patch(
                expected.state, POSITION, struct.pack("<4i", *row["actor"], 0), machines
            )
            scatter(machines, expected)
            for machine in machines:
                launched = [caltrop_state(machine, POOL + i * STRIDE) for i in range(4)]
                if (
                    launched != row["launch"]
                    or read(machine, SEED, "<I")[0] != row["after_seed"]
                ):
                    raise ValueError(
                        f"saved caltrop launch/RNG record {number} differs"
                    )

            before, flight = row["before"], row["before"]["flight"]
            contacts = (
                ((row["other_index"], row["other_flags"], ACTOR_B),)
                if row["other_flags"]
                else ()
            )
            expected = control_state(
                machines,
                math,
                ticks=int(before["settled"]),
                speed=flight["speed"],
                gravity=flight["gravity"],
                velocity=xyz(flight["velocity"]),
                position=xyz(flight["position"]),
                owner=ACTOR if before["owner"] is not None else 0,
                contacts=contacts,
            )
            state = expected.state
            word(state, POOL + 12, int(flight["submerged"]), machines)
            word(state, POOL + 140, flight["floor"], machines)
            word(state, TERRAIN, MAP, machines)
            patch(state, TERRAIN + 4, bytes(28), machines)
            if map_id != row["map"]:
                map_id = row["map"]
                source = files[
                    (
                        name_hash(r"o:\cdimage\game\stage\map" + str(map_id)),
                        name_hash("map.mcd"),
                    )
                ]
                if MAP + source.size >= POOL - 8:
                    raise ValueError("caltrop replay map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, source.size)
            snapshots, calls = None, None
            for machine in machines:
                machine.real_motion = True
                machine.events.clear()
                machine.indices.clear()
                machine.checked_call(CONTROL, POOL)
                after = caltrop_state(machine)
                cues = []
                for event in machine.events:
                    if event[0] == "sound":
                        cues.append(
                            [
                                "sound",
                                list(struct.unpack("<3i", event[3][:12])),
                                event[2],
                            ]
                        )
                    elif event[0] == "splash":
                        cues.append(["splash", list(event[1])])
                alive = ("remove", POOL) not in machine.events
                flags = read(machine, COLLISIONS + 48 + 26, "<H")[0]
                owner = None if read(machine, COLLISIONS + 48 + 36, "<I")[0] == 0 else 0
                if (
                    after != row["after"]
                    or cues != row["cues"]
                    or alive != row["alive"]
                    or flags != row["flags"]
                    or owner != row["owner"]
                ):
                    raise ValueError(
                        f"saved caltrop control record {number} differs: {after=}, {cues=}, {alive=}, {flags=}, {owner=}"
                    )
                current = {
                    address: get(machine, address, len(contents))
                    for address, contents in state.items()
                }
                if snapshots is None:
                    snapshots, calls = current, list(machine.events)
                elif current != snapshots or machine.events != calls:
                    raise ValueError(
                        f"caltrop record {number} changes complete owned state or callback order"
                    )
                if get(machine, MAP, len(map_bytes)) != map_bytes:
                    raise ValueError("caltrop replay modified the terrain resource")
            count += 1
    if not count:
        raise ValueError("caltrop replay received no records")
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
        raise ValueError("run exact GAME.EXE build before caltrop checks")
    codes = (
        (
            SPAWN,
            CODE,
            compile_fixture(ROOT / "nonmatching/game.exe/caltrop_spawn.c", CODE),
        ),
        (
            CONTROL,
            CODE + 0x1000,
            compile_fixture(ROOT / "src/game.exe/caltrop_control.c", CODE + 0x1000),
        ),
    )
    machines = [
        CaltropMachine(original),
        CaltropMachine(rebuilt),
        CaltropMachine(original, codes),
    ]
    math = GrappleMath(original)
    spawns, trapped, controllers = checks(machines, math)
    print(
        f"Caltrops: {spawns} spawn draft cases ({trapped} normalization traps), {controllers} control cases and {sequences(machines, math)} lifecycle steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP caltrop records: {replay(machines, math, args.private, args.volume)} four-item constructions and updates pass retail/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
