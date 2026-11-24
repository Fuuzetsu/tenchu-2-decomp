#!/usr/bin/env python3
"""Check teleport selection, activation, relocation and complete lifetimes.

Actual item ownership, target selection and SDK math execute. Owned cases supply
terrain replies; private updates use real MCD terrain. World attachment and paper
emission remain boundaries. Instruction fixtures do not establish ordinary play.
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
from check_actor_physics import MAP, TERRAIN as TERRAIN_STATE, load_map
from check_actor_setup import ACTORS, COUNT, read
from check_caltrops import ROTATION
from check_confusion_powder import PowderMachine
from check_effect_pool import patch, run, word
from check_geometry import COS, ROOT, SIN, SQRT, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_mine import ExpectedMine, prepare as mine_inputs
from check_item_motion import CURRENT, NODE
from check_item_pool import ACTOR, IDENTITY, MODEL, POOL, POSITION, WORLD_RESULT
from check_map_models import owned
from check_map_object_contacts import PLAYER
from check_pickup_control import CAMERA
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, TARGET, CONTROL, PAPER = 0x800594DC, 0x800595F0, 0x800597C4, 0x80043FE8
CODE, QUERY_ACTORS = 0x801A0000, 0x80180008


def actor_address(index):
    return ACTOR if index == 0 else QUERY_ACTORS + (index - 1) * 512


def actor_position(index):
    return POSITION if index == 0 else actor_address(index) + 384


def actor_rotation(index):
    return ROTATION if index == 0 else actor_address(index) + 416


class TeleportMachine(PowderMachine):
    def __init__(self, image, codes=()):
        super().__init__(image)
        for entry, target, code in codes:
            put(self, target, code)
            self.routes[entry] = target
            self.canonical[target] = entry
        for entry in (LAUNCH, TARGET, CONTROL, PAPER, SQRT, *self.routes.values()):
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
        if entry not in (TARGET, PAPER, SQRT):
            return super().boundary(cpu, address, size, data)
        a, b = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        event = (
            ("sqrt", a)
            if entry == SQRT
            else ("find" if entry == TARGET else "paper", a, signed(b))
        )
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if entry == PAPER:
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedTeleport(ExpectedMine):
    def target(self, owner, radius):
        self.emit("find", owner, radius)
        nearest, best, index = 0, 2147483647, 0
        while index < self.read(COUNT, "<h"):
            actor = self.read(ACTORS + index * 4, "<I")
            if (
                actor != owner
                and self.read(actor) & 0x100008 == 0x100000
                and actor != self.read(PLAYER, "<I")
                and self.read(actor + 5, "<B") != 11
                and self.read(actor + 4, "<B") & 0xF0 not in (0, 0x10, 0x60)
            ):
                delta = tuple(
                    signed(
                        self.read(self.read(actor + 44, "<I") + axis * 4)
                        - self.read(self.read(owner + 44, "<I") + axis * 4)
                    )
                    for axis in range(3)
                )
                if signed(abs(delta[1])) <= 4000:
                    squared = sum(value * value for value in delta) & 0xFFFFFFFF
                    self.emit("sqrt", squared)
                    distance = self.math.call(SQRT, squared)
                    if distance < best:
                        best = distance
                        nearest = self.read(ACTORS + index * 4, "<I")
            index += 1
        return nearest if signed(abs(radius)) >= best else 0

    def launch(self):
        slot = self.allocate()
        half(self.state, slot, 16)
        half(self.state, slot + 2, 15)
        self.register(slot)
        self.emit("world", self.read(ACTOR + 96, "<I") + 180, 0)
        patch(self.state, WORLD_RESULT, struct.pack("<4i", *self.attachments[0]))
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        word(self.state, slot + 44, self.read(ACTOR + 0x124))
        word(self.state, slot + 128, ACTOR)
        target = self.target(ACTOR, 16000)
        word(self.state, slot + 132, target)
        self.emit("paper", self.read(PLAYER, "<I"), 2 if target else 3)
        if not target:
            word(self.state, slot + 132, 0)
        return slot + 8

    def control(self):
        target = self.read(POOL + 132, "<I")
        if target and not self.read(self.read(POOL + 128, "<I")) & 0x80000:
            age = signed(self.read(POOL + 8) + 1)
            word(self.state, POOL + 8, age)
            if age != 96:
                return
            yaw = self.read(self.read(target + 48, "<I") + 2, "<h")
            self.emit("move", 1, 0, yaw)
            self.emit("sin", yaw)
            x = -self.math.call(SIN, yaw)
            self.emit("cos", yaw)
            z = -self.math.call(COS, yaw)
            direction = (x >> 2, 0, z >> 2)
            root = self.read(self.read(POOL + 132, "<I") + 44, "<I")
            destination = tuple(
                signed(self.read(root + axis * 4) - offset)
                for axis, offset in enumerate(direction)
            )
            word(self.state, CURRENT, NODE)
            half(self.state, NODE + 12, self.material)
            self.emit("terrain", *destination, 1)
            if self.height != -2147483648:
                for axis, offset in enumerate(direction):
                    owner = self.read(POOL + 128, "<I")
                    target = self.read(POOL + 132, "<I")
                    word(
                        self.state,
                        self.read(owner + 44, "<I") + axis * 4,
                        self.read(self.read(target + 44, "<I") + axis * 4) - offset,
                    )
                target = self.read(POOL + 132, "<I")
                owner = self.read(POOL + 128, "<I")
                yaw = self.read(self.read(target + 48, "<I") + 2, "<h")
                word(self.state, CAMERA, 21)
                half(self.state, self.read(owner + 48, "<I") + 2, yaw)
        self.remove(POOL)


def prepare(
    machines,
    math,
    *,
    launch=False,
    actors=None,
    player=0,
    target=1,
    age=95,
    camera=15,
    foot=-2345,
    count=None,
    attachments=None,
    **settings,
):
    prior = mine_inputs((), math, place=launch, ticks=age, **settings)
    state = prior.state
    state.update(
        owned(
            (),
            (
                (COUNT - 8, 20),
                (ACTORS - 8, 176),
                (QUERY_ACTORS - 8, 15 * 512 + 16),
                (CAMERA - 8, 20),
            ),
        )
    )
    regions = sorted((address, address + len(data)) for address, data in state.items())
    if any(a[1] > b[0] for a, b in zip(regions, regions[1:])):
        raise ValueError("teleport fixture has overlapping owned regions")
    actors = actors or [
        {"position": (10000, -20000, 30000), "yaw": -1234},
        {"position": (9000, -18000, 27000), "yaw": 2345},
        {"position": (15000, -19000, 29000), "yaw": -3456},
    ]
    if len(actors) > 16:
        raise ValueError("teleport fixture actor table capacity exceeded")
    for index, actor in enumerate(actors):
        address, root, rotation = (
            actor_address(index),
            actor_position(index),
            actor_rotation(index),
        )
        word(state, ACTORS + index * 4, address)
        word(state, address, actor.get("flags", 0x100000))
        patch(
            state, address + 4, bytes((actor.get("kind", 0x20), actor.get("state", 0)))
        )
        half(state, address + 8, actor.get("health", 100))
        word(state, address + 44, root)
        word(state, address + 48, rotation)
        patch(state, root, struct.pack("<4i", *actor["position"], -8765))
        half(state, rotation + 2, actor.get("yaw", 0))
    half(state, COUNT, len(actors) if count is None else count)
    word(state, PLAYER, 0 if player is None else actor_address(player))
    word(state, CAMERA, camera)
    word(state, ACTOR + 0x124, foot)
    if not launch:
        half(state, POOL, 16)
        half(state, POOL + 2, 15)
        word(state, POOL + 132, 0 if target is None else actor_address(target))
    expected = ExpectedTeleport(state, math, settings.get("changes"))
    expected.height, expected.material = prior.height, prior.material
    expected.attachments = attachments or ((111, -222, 333, -444),)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.attachments, machine.mutations = (
            expected.attachments,
            settings.get("changes") or {},
        )
        machine.real_motion = False
        machine.indices.clear()
    return expected


def step(machines, expected, entry, owner=0, radius=16000):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
    if entry == TARGET:
        args = actor_address(owner), radius
        result = expected.target(*args)
    elif entry == LAUNCH:
        args, result = (ACTOR,), expected.launch()
    else:
        args, result = (POOL,), expected.control()
    run(machines, expected.state, entry, args, result, expected.events)
    return result


def target_checks(machines, math):
    cases = []
    for kind, state, flags in itertools.product(
        (0, 1, 0x10, 0x1F, 0x20, 0x25, 0x60, 0x6F, 0x70, 0xFF),
        (0, 10, 11),
        (0, 0x100000, 0x100008, 0x100001),
    ):
        cases.append(
            dict(
                actors=[
                    {"position": (0, 0, 0)},
                    dict(
                        position=(3, 0, 4),
                        kind=kind,
                        state=state,
                        flags=flags,
                        health=0,
                    ),
                ]
            )
        )
    for y, radius in itertools.product(
        (-2147483648, -4001, -4000, 0, 4000, 4001, 2147483647),
        (-2147483648, -4000, 0, 1, 3999, 4000, 4001, 16000),
    ):
        cases.append(
            dict(
                actors=[{"position": (0, 0, 0)}, {"position": (0, y, 0)}], radius=radius
            )
        )
    for x, z in ((32768, 32768), (65536, 0), (2147483647, -2147483648), (0, 0)):
        cases.append(
            dict(
                actors=[{"position": (0, 0, 0)}, {"position": (x, 0, z)}],
                radius=2147483647,
            )
        )
    for count in (-32768, -1, 0, 1, 2, 3):
        cases.append(dict(count=count))
    for owner, player in itertools.product((0, 1, 2), (None, 0, 1, 2)):
        cases.append(dict(owner=owner, player=player))
    cases.append(
        dict(
            actors=[
                {"position": (0, 0, 0)},
                {"position": (300, 0, 400)},
                {"position": (-300, 0, -400)},
            ]
        )
    )
    for changes in (
        {"sqrt": [(COUNT, struct.pack("<h", 0))]},
        {("sqrt", 0): [(ACTORS + 4, struct.pack("<I", actor_address(2)))]},
        {("sqrt", 0): [(PLAYER, struct.pack("<I", actor_address(2)))]},
        {"find": [(ACTOR + 44, struct.pack("<I", actor_position(1)))]},
    ):
        cases.append(dict(changes=changes))
    for case in cases:
        settings = dict(case)
        owner, radius = settings.pop("owner", 0), settings.pop("radius", 16000)
        expected = prepare(machines, math, launch=True, **settings)
        step(machines, expected, TARGET, owner, radius)
    return len(cases)


def item_checks(machines, math):
    counts = [0, 0]
    for count, player, foot in itertools.product(
        (0, 1, 2, 3), (0, 2), (-2147483648, -2345, 2147483647)
    ):
        expected = prepare(
            machines, math, launch=True, count=count, player=player, foot=foot
        )
        step(machines, expected, LAUNCH)
        counts[0] += 1
    for age, target, flags, height in itertools.product(
        (-2147483648, -1, 0, 94, 95, 96, 97, 2147483647),
        (None, 0, 1),
        (0, 0x80000, 0x100008),
        (-2147483648, -99999),
    ):
        expected = prepare(
            machines, math, age=age, target=target, height=height, camera=0x1234000F
        )
        word(expected.state, ACTOR, flags, machines)
        step(machines, expected, CONTROL)
        counts[1] += 1
    for alias in (actor_position(1), actor_position(1) + 4, actor_position(1) + 8):
        expected = prepare(machines, math)
        word(expected.state, ACTOR + 44, alias, machines)
        step(machines, expected, CONTROL)
        counts[1] += 1
    for entry, count, key, changes in (
        (LAUNCH, 3, "register", [(ACTOR + 96, struct.pack("<I", MODEL + 4))]),
        (LAUNCH, 3, "world", [(ACTOR + 0x124, struct.pack("<i", 123456))]),
        (LAUNCH, 3, "find", [(PLAYER, struct.pack("<I", actor_address(1)))]),
        (LAUNCH, 0, "paper", [(POOL + 132, struct.pack("<I", actor_address(2)))]),
        (LAUNCH, 3, "paper", [(POOL + 132, bytes(4))]),
        (CONTROL, 3, "move", [(POOL + 132, struct.pack("<I", actor_address(2)))]),
        (CONTROL, 3, "sin", [(actor_rotation(1) + 2, struct.pack("<h", -32768))]),
        (CONTROL, 3, "terrain", [(POOL + 128, struct.pack("<I", actor_address(2)))]),
        (CONTROL, 3, "terrain", [(POOL + 132, struct.pack("<I", actor_address(2)))]),
        (
            CONTROL,
            3,
            "terrain",
            [
                (
                    actor_position(1),
                    struct.pack("<4i", -2147483648, 2147483647, 2147483647, 17),
                )
            ],
        ),
        (CONTROL, 3, "terrain", [(actor_rotation(1) + 2, struct.pack("<h", 32767))]),
        (CONTROL, 3, "remove", [(POOL + 8, struct.pack("<i", 0))]),
    ):
        expected = prepare(
            machines, math, launch=entry == LAUNCH, count=count, changes={key: changes}
        )
        step(machines, expected, entry)
        counts[int(entry == CONTROL)] += 1
    return counts


def lifecycle(machines, math):
    count = 0
    for height, cancel in ((1000, None), (-2147483648, None), (1000, 1), (1000, 50)):
        expected = prepare(machines, math, launch=True, height=height)
        step(machines, expected, LAUNCH)
        count += 1
        for age in range(1, 97):
            if age == cancel:
                word(expected.state, ACTOR, 0x80000, machines)
            step(machines, expected, CONTROL)
            count += 1
            removed = ("remove", POOL) in expected.events
            if removed != (age == 96 or age == cancel):
                raise ValueError("teleport changed its complete lifetime")
            if removed:
                break
    expected = prepare(machines, math, launch=True, count=1)
    step(machines, expected, LAUNCH)
    step(machines, expected, CONTROL)
    if ("remove", POOL) not in expected.events or expected.read(POOL + 8) != 0:
        raise ValueError("targetless teleport did not expire without aging")
    count += 2
    expected = prepare(machines, math, launch=True)
    for _ in range(33):
        step(machines, expected, LAUNCH)
        count += 1
    return count


def replay_targets(machines, math, directory):
    count = 0
    with (directory / "jp-teleport-target-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare(
                machines, math, launch=True, actors=row["actors"], player=row["player"]
            )
            actual = step(machines, expected, TARGET, row["owner"], row["range"])
            target = 0 if row["target"] is None else actor_address(row["target"])
            if actual != target:
                raise ValueError(f"teleport target record {number} changed selection")
            count += 1
    if not count:
        raise ValueError("teleport target replay received no records")
    return count


def replay_updates(machines, math, directory, volume):
    files = volume_files(File(volume))
    map_id, map_bytes, count = None, None, 0
    with (directory / "jp-teleport-update-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            before = row["before"]
            expected = prepare(
                machines,
                math,
                age=before["age"],
                target=before["target"],
                camera=row["camera"],
                actors=[
                    dict(position=row["position"], yaw=row["yaw"], flags=row["flags"]),
                    dict(position=row["target_position"], yaw=row["target_yaw"]),
                ],
            )
            state = expected.state
            word(state, TERRAIN_STATE, MAP, machines)
            patch(state, TERRAIN_STATE + 4, bytes(28), machines)
            if map_id != row["map"]:
                map_id = row["map"]
                resource = files[
                    (
                        name_hash(r"o:\cdimage\game\stage\map" + str(map_id)),
                        name_hash("map.mcd"),
                    )
                ]
                if MAP + resource.size >= POOL - 8:
                    raise ValueError("teleport map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            snapshots, calls = None, None
            for machine in machines:
                machine.real_motion = True
                machine.events.clear()
                machine.indices.clear()
                machine.checked_call(CONTROL, POOL)
                if (
                    read(machine, POOL + 8, "<i")[0] != row["after"]["age"]
                    or read(machine, POOL + 128, "<I")[0] != ACTOR
                    or read(machine, POOL + 132, "<I")[0]
                    != (0 if before["target"] is None else actor_address(1))
                    or list(read(machine, POSITION, "<3i")) != row["after_position"]
                    or read(machine, ROTATION + 2, "<h")[0] != row["after_yaw"]
                    or read(machine, CAMERA, "<i")[0] != row["after_camera"]
                    or (("remove", POOL) not in machine.events) != row["alive"]
                ):
                    raise ValueError(f"teleport update record {number} changed state")
                current = {
                    address: get(machine, address, len(contents))
                    for address, contents in state.items()
                }
                if snapshots is None:
                    snapshots, calls = current, list(machine.events)
                elif snapshots != current or machine.events != calls:
                    raise ValueError(
                        f"teleport update record {number} changed guarded state or callbacks"
                    )
                if get(machine, MAP, len(map_bytes)) != map_bytes:
                    raise ValueError("teleport replay modified terrain")
            count += 1
    if not count:
        raise ValueError("teleport update replay received no records")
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
        raise ValueError("run exact GAME.EXE build before teleport checks")
    codes = tuple(
        (
            entry,
            CODE + i * 4096,
            compile_fixture(ROOT / ("src/game.exe/" + stem + ".c"), CODE + i * 4096),
        )
        for i, (entry, stem) in enumerate(
            (
                (LAUNCH, "teleport_launch"),
                (TARGET, "teleport_target"),
                (CONTROL, "teleport_control"),
            )
        )
    )
    machines = [
        TeleportMachine(original),
        TeleportMachine(rebuilt),
        TeleportMachine(original, codes),
    ]
    math = GrappleMath(original)
    targets = target_checks(machines, math)
    launches, controls = item_checks(machines, math)
    print(
        f"Teleport: {targets} target cases, {launches} launches, {controls} controls and {lifecycle(machines, math)} lifetime/recycling steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP teleport records: {replay_targets(machines, math, args.private)} targets and {replay_updates(machines, math, args.private, args.volume)} terrain updates pass captured and guarded state/callbacks",
            flush=True,
        )


if __name__ == "__main__":
    main()
