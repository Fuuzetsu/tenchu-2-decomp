#!/usr/bin/env python3
"""Check colored-rice reservation, terrain placement and owner collection.

Uses actual item/collision ownership, notifications, selection refresh and SDK
trigonometry. Owned terrain replies and final drawing/action/audio are boundaries;
optional existing JP marker records execute actual terrain. Not ordinary play.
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
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_caltrops import ROTATION as ACTOR_ROTATION
from check_effect_pool import patch, run, word
from check_geometry import COS, ROOT, SIN, short
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_mine import ExpectedMine, MineMachine, prepare as mine_state
from check_item_pool import ACTOR, IDENTITY, MARKERS, POOL, TERRAIN, WORLD_RESULT
from check_map_models import owned
from check_pickup_control import (
    ACTION,
    ACTOR_B,
    ACTOR_MOTION,
    CAMERA,
    CURRENT,
    NOTIFICATIONS,
    NOTIFY,
    REFRESH,
    ROTATION,
    SELECT,
    ExpectedPickup,
)
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

PLACE, CONTROL, CODE = 0x80055528, 0x8005577C, 0x801A0000
MODELS, COLORS = 0x800C6978, 0x800C69F8


class RiceMachine(MineMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        if code is not None:
            put(self, CODE, code)
            for entry in (PLACE, CONTROL):
                target = CODE + entry - PLACE
                self.routes[entry] = target
                self.canonical[target] = entry
        for entry in (
            PLACE,
            CONTROL,
            REFRESH,
            SELECT,
            ACTION,
            NOTIFY,
            *self.routes.values(),
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (PLACE, CONTROL) or (entry == TERRAIN and self.real_motion):
            return
        if entry not in (REFRESH, SELECT, ACTION, NOTIFY):
            return super().boundary(cpu, address, size, data)
        a, b = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        event = {
            REFRESH: ("refresh", a),
            SELECT: ("select", a, short(b)),
            ACTION: ("action", short(a), short(b)),
            NOTIFY: ("notify", short(a)),
        }[entry]
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if entry in (SELECT, ACTION):
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedRice(ExpectedMine):
    notify = ExpectedPickup.notify
    refresh = ExpectedPickup.refresh

    def place(self):
        if all(self.read(MARKERS + i * 4, "<I") for i in range(5)):
            return 0
        slot = self.allocate()
        half(self.state, slot, 12)
        half(self.state, slot + 2, 8)
        self.register(slot)
        index = self.indices["world"]
        self.emit("world", self.read(ACTOR + 96, "<I") + 1060, 0)
        patch(
            self.state,
            WORLD_RESULT,
            struct.pack(
                "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
            ),
        )
        yaw = self.read(self.read(ACTOR + 48, "<I") + 2, "<h")
        self.emit("move", slot + 104, 1, 0, yaw)
        self.emit("sin", yaw)
        x = -self.math.call(SIN, yaw)
        self.emit("cos", yaw)
        z = -self.math.call(COS, yaw)
        patch(self.state, slot + 104, struct.pack("<3i", x, 0, z))
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        word(self.state, slot + 128, ACTOR)
        for axis in (0, 2):
            at = slot + 40 + axis * 4
            word(
                self.state, at, self.read(at) + (self.read(slot + 104 + axis * 4) >> 3)
            )
        height = self.terrain(slot, 0)
        if height == -2147483648 or self.wet():
            patch(
                self.state,
                ACTOR + 0x15C,
                bytes([(self.read(ACTOR + 0x15C, "<B") + 1) & 255]),
            )
            self.emit("sound", slot + 40, 6, peek(self.state, slot + 40, 16))
            self.remove(slot)
            return 0
        word(self.state, slot + 140, height)
        word(self.state, slot + 44, height)
        for i in range(5):
            if not self.read(MARKERS + 4 * i, "<I"):
                word(self.state, slot + 136, i)
                word(self.state, MARKERS + 4 * i, slot + 40)
                break
        half(self.state, slot + 102, -1)
        index = self.collision(slot + 16, 1)
        patch(
            self.state, COLLISIONS + 48 * index + 28, struct.pack("<3h", 200, 400, 200)
        )
        half(self.state, COLLISIONS + 48 * index + 26, 0x120C)
        return slot + 8

    def control_rice(self):
        height = self.terrain(POOL, -300)
        if height != -2147483648:
            word(self.state, POOL + 140, height)
            word(self.state, POOL + 44, height)
            if self.wet():
                self.collision(POOL + 16, 0)
                self.remove(POOL)
        word(
            self.state,
            MODELS + 12 * 4,
            self.read(COLORS + self.read(POOL + 136) * 4, "<I"),
        )
        self.emit("draw", peek(self.state, POOL, 148))
        own = COLLISIONS + self.read(POOL + 102, "<h") * 48
        if not self.read(own + 16):
            return
        self.query(True)
        while (index := self.query()) >= 0:
            contact = COLLISIONS + index * 48
            if not self.read(contact + 26, "<H") & 0x2000:
                continue
            actor = self.read(contact + 36, "<I")
            word(self.state, CURRENT, actor)
            if (
                actor != self.read(POOL + 128, "<I")
                or self.read(actor + 5, "<B") >= 6
                or self.read(actor + 120, "<h") == 0x513
            ):
                continue
            word(self.state, MARKERS + self.read(POOL + 136) * 4, 0)
            if self.read(actor) & 0xF00 or self.read(actor + 5, "<B") in (10, 11):
                continue
            word(self.state, ROTATION, self.read(actor + 48, "<I"))
            word(self.state, ACTOR_MOTION, actor + 120)
            if self.read(CAMERA) not in (17, 19) and not self.read(actor) & 0x7000:
                self.emit("action", 0x800, 1)
            actor = self.read(CURRENT, "<I")
            item = self.read(POOL, "<h")
            at = actor + 0x150 + item
            patch(self.state, at, bytes([(self.read(at, "<B") + 1) & 255]))
            self.notify(self.read(POOL, "<h"))
            self.refresh(self.read(CURRENT, "<I"))
            self.sound(7)
            self.collision(POOL + 16, 0)
            self.remove(POOL)


def prepare(
    machines,
    math,
    *,
    place=False,
    color=2,
    markers=None,
    actor_flags=0,
    actor_state=0,
    action=0,
    camera=0,
    amount=4,
    **settings,
):
    prior = mine_state((), math, place=place, amount=amount, **settings)
    state = prior.state
    state.update(
        owned(
            (),
            (
                (ACTOR_B - 8, 376),
                (CURRENT - 8, 40),
                (CAMERA - 8, 20),
                (MODELS - 8, 208),
            ),
        )
    )
    expected = ExpectedRice(state, math, settings.get("changes"))
    expected.height, expected.material = prior.height, prior.material
    for actor in (ACTOR, ACTOR_B):
        word(state, actor, actor_flags)
        patch(state, actor + 4, bytes([1, actor_state]))
        half(state, actor + 120, action)
        patch(state, actor + 26, bytes([12]))
        patch(state, actor + 0x150, bytes([amount]) * 21)
        word(state, actor + 48, ACTOR_ROTATION)
    word(state, CAMERA, camera)
    word(state, CURRENT, ACTOR_B)
    patch(state, NOTIFICATIONS, struct.pack("<8h", 3, 50, 4, 40, 5, 30, 6, 20))
    if markers is None:
        markers = [ACTOR if i < color else 0 for i in range(6)]
    patch(state, MARKERS, struct.pack("<6I", *markers))
    if not place:
        half(state, POOL, 12)
        half(state, POOL + 2, 8)
        word(state, POOL + 136, color)
        word(state, MARKERS + color * 4, POOL + 40)
        half(state, COLLISIONS + 48 + 26, 0x120C)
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


def step(machines, expected, entry):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
        machine.height, machine.material = expected.height, expected.material
    if entry == PLACE:
        result, args = expected.place(), (ACTOR,)
    else:
        expected.control_rice()
        result, args = None, (POOL,)
    run(machines, expected.state, entry, args, result, expected.events)


def checks(machines, math):
    count = [0, 0]
    for color, height, material, yaw, amount in itertools.product(
        range(6),
        (-2147483648, -10000, 0, 2147483647),
        (0, 0x200),
        (-32768, 1234, 32767),
        (0, 255),
    ):
        expected = prepare(
            machines,
            math,
            place=True,
            color=color,
            height=height,
            material=material,
            yaw=yaw,
            amount=amount,
        )
        step(machines, expected, PLACE)
        count[0] += 1
    for owner, flags, state, camera, amount in itertools.product(
        (ACTOR, ACTOR_B),
        (0, 0x100, 0x200, 0x400, 0x800, 0x1000, 0x2000, 0x4000),
        (0, 5, 6, 10, 11),
        (0, 17, 19),
        (0, 255),
    ):
        expected = prepare(
            machines,
            math,
            actor_flags=flags,
            actor_state=state,
            camera=camera,
            amount=amount,
            contacts=((0, 0x2000, owner),),
        )
        step(machines, expected, CONTROL)
        count[1] += 1
    for color, height, material, action in itertools.product(
        range(6), (-2147483648, -1234, 1234), (0, 0x200), (0, 0x513)
    ):
        expected = prepare(
            machines,
            math,
            color=color,
            height=height,
            material=material,
            action=action,
            contacts=((0, 0x4000, ACTOR), (2, 0x2000, ACTOR)),
        )
        step(machines, expected, CONTROL)
        count[1] += 1
    for entry, key, changes in (
        (
            PLACE,
            "move",
            [
                (MARKERS, bytes(24)),
                (WORLD_RESULT, struct.pack("<4i", 700, -800, 900, -1000)),
            ],
        ),
        (PLACE, "terrain", [(MARKERS, struct.pack("<6I", *([ACTOR] * 6)))]),
        (PLACE, "terrain", [(ACTOR + 0x15C, bytes([255]))]),
        (
            CONTROL,
            "action",
            [(CURRENT, struct.pack("<I", ACTOR_B)), (POOL, struct.pack("<h", 6))],
        ),
        (CONTROL, "notify", [(CURRENT, struct.pack("<I", ACTOR_B))]),
        (CONTROL, "draw", [(POOL + 136, struct.pack("<i", 4))]),
    ):
        expected = prepare(
            machines,
            math,
            place=entry == PLACE,
            changes={key: changes},
            contacts=((0, 0x2000, ACTOR),),
        )
        step(machines, expected, entry)
        count[int(entry == CONTROL)] += 1
    return count


def lifecycle(machines, math):
    expected = prepare(machines, math, place=True, color=0)
    for _ in range(6):
        step(machines, expected, PLACE)
    own = COLLISIONS + expected.read(POOL + 102, "<h") * 48
    word(expected.state, own + 16, 1, machines)
    patch(expected.state, own + 40, struct.pack("<Q", 1 << 6), machines)
    half(expected.state, COLLISIONS + 6 * 48 + 26, 0x2000, machines)
    word(expected.state, COLLISIONS + 6 * 48 + 36, ACTOR, machines)
    word(expected.state, ACTOR, 0x100, machines)
    step(machines, expected, CONTROL)
    step(machines, expected, PLACE)
    word(expected.state, ACTOR, 0, machines)
    step(machines, expected, CONTROL)
    step(machines, expected, PLACE)
    expected = prepare(machines, math, place=True, material=0x200, amount=255)
    step(machines, expected, PLACE)
    expected.material = 0
    step(machines, expected, PLACE)
    return 12


def marker_state(machine, color, valid=True):
    return {
        "owner": 0,
        "color": color,
        "position": dict(
            zip(("x", "y", "z"), read(machine, POOL + 40, "<3i"), strict=True)
        ),
        "floor": read(machine, POOL + 140, "<i")[0] if valid else None,
    }


def replay(machines, math, directory, volume):
    files = volume_files(File(volume))
    map_id, map_bytes, count = None, None, 0
    with (directory / "jp-marker-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare(
                machines, math, place=True, color=row["color"], yaw=row["yaw"], amount=2
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, COLLISIONS + 48, bytes(48), machines)
            half(state, COLLISION_COUNT, 1, machines)
            word(state, TERRAIN_STATE, MAP, machines)
            patch(state, TERRAIN_STATE + 4, bytes(28), machines)
            # The collision count shares the high half of the terrain flags word.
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
                    raise ValueError("marker map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            for entry in (PLACE, CONTROL) if row["valid"] else (PLACE,):
                snapshots, calls = None, None
                for machine in machines:
                    machine.real_motion = True
                    machine.attachments = (tuple(row["origin"]) + (0,),)
                    if entry == CONTROL:
                        before = row["before"]
                        put(
                            machine,
                            POOL + 40,
                            struct.pack(
                                "<3i",
                                *(before["position"][axis] for axis in ("x", "y", "z")),
                            ),
                        )
                        put(machine, COLLISIONS + 48 + 16, bytes(4))
                    machine.events.clear()
                    machine.indices.clear()
                    result = machine.checked_call(
                        entry, ACTOR if entry == PLACE else POOL
                    )
                    cues = [
                        ["sound", list(struct.unpack("<3i", event[3][:12])), event[2]]
                        for event in machine.events
                        if event[0] == "sound"
                    ]
                    if entry == PLACE:
                        valid = result != 0
                        actual = marker_state(machine, row["color"], valid)
                        if (
                            valid != row["valid"]
                            or actual != row["initial"]
                            or (read(machine, ACTOR + 0x15C, "<B")[0] == 3)
                            != row["refunded"]
                            or cues != row["cues"]
                            or read(machine, COLLISIONS + 48 + 26, "<H")[0]
                            != row["flags"]
                            or list(read(machine, COLLISIONS + 48 + 28, "<3h"))
                            != row["size"]
                        ):
                            raise ValueError(
                                f"saved JP marker placement {number} differs: {actual=}, {cues=}"
                            )
                    else:
                        actual = marker_state(machine, row["color"])
                        alive = ("remove", POOL) not in machine.events
                        marked = (
                            read(machine, MARKERS + row["color"] * 4, "<I")[0]
                            == POOL + 40
                        )
                        if (
                            actual != row["after"]
                            or alive != row["alive"]
                            or marked != row["marked"]
                        ):
                            raise ValueError(
                                f"saved JP marker update {number} differs: {actual=}, {alive=}, {marked=}"
                            )
                    current = {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    }
                    if snapshots is None:
                        snapshots, calls = current, list(machine.events)
                    elif snapshots != current or machine.events != calls:
                        raise ValueError(
                            f"marker record {number} changes owned state or callback order"
                        )
                    if get(machine, MAP, len(map_bytes)) != map_bytes:
                        raise ValueError("marker replay modified the terrain resource")
            count += 1
    if not count:
        raise ValueError("marker replay received no records")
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
        raise ValueError("run exact GAME.EXE build before colored-rice checks")
    code = compile_fixture(ROOT / "src/game.exe/item_colored_rice.c", CODE)
    machines = [
        RiceMachine(original),
        RiceMachine(rebuilt),
        RiceMachine(original, code),
    ]
    math = GrappleMath(original)
    places, controls = checks(machines, math)
    print(
        f"Colored rice: {places} placement cases, {controls} control cases and {lifecycle(machines, math)} lifecycle steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP marker records: {replay(machines, math, args.private, args.volume)} pass placement/update and complete owned state",
            flush=True,
        )


if __name__ == "__main__":
    main()
