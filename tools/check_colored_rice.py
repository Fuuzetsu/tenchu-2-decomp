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
from check_actor_physics import MAP, load_map
from check_actor_setup import read
from check_blade_control import ExpectedFlight, FlightMachine, prepare as flight_state
from check_blade_control import MAIN_SYMBOLS as FLIGHT_SYMBOLS
from check_caltrops import ROTATION as ACTOR_ROTATION
from check_effect_pool import patch, run, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_motion import CURRENT as TERRAIN_NODE, NODE
from check_item_pool import ACTOR, POOL
from check_pickup_control import (
    ACTOR_B,
    ExpectedPickup,
)
from check_sprite_spawns import half
from check_trial_surfaces import extend_region
from check_water_effects import peek
from disc import File, name_hash, volume_files

PLACE, CONTROL, CODE = 0x80055528, 0x8005577C, 0x801A0000
MODELS, COLORS = 0x800C6978, 0x800C69F8
MAIN_SYMBOLS = {
    **FLIGHT_SYMBOLS,
    "PlaceActorColoredRice": PLACE,
    "ControlColoredRice": CONTROL,
    "ItemModels": MODELS,
    "ColoredRiceModels": COLORS,
    "TerrainCurrentNode": TERRAIN_NODE,
}


class RiceMachine(FlightMachine):
    def __init__(
        self, image, code=None, *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()
    ):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.height, self.material = 1000, 0
        if code is not None:
            put(self, CODE, code)
            for entry in (
                symbols["PlaceActorColoredRice"],
                symbols["ControlColoredRice"],
            ):
                target = CODE + entry - symbols["PlaceActorColoredRice"]
                self.routes[entry] = target
                self.canonical[target] = entry
        entries = set(self.routes.values())
        entries.update(
            self.redirects.get(symbols[name], symbols[name])
            for name in (
                "PlaceActorColoredRice",
                "ControlColoredRice",
                "RefreshActorItemSelection",
                "SelectActorItem",
                "ChangeCurrentActorAction",
                "NotifyItemPickup",
            )
        )
        for entry in entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        symbols = self.symbols
        if entry in (
            symbols["PlaceActorColoredRice"],
            symbols["ControlColoredRice"],
        ) or (entry == symbols["GetTerrainHeight"] and self.real_motion):
            return
        if entry not in (
            symbols["GetTerrainHeight"],
            symbols["RefreshActorItemSelection"],
            symbols["SelectActorItem"],
            symbols["ChangeCurrentActorAction"],
            symbols["NotifyItemPickup"],
        ):
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        a, b = args[:2]
        if entry == symbols["GetTerrainHeight"]:
            event = ("terrain", *map(signed, args))
            put(self, symbols["TerrainCurrentNode"], struct.pack("<I", NODE))
            put(self, NODE + 12, struct.pack("<H", self.material & 65535))
        else:
            event = {
                symbols["RefreshActorItemSelection"]: ("refresh", a),
                symbols["SelectActorItem"]: ("select", a, short(b)),
                symbols["ChangeCurrentActorAction"]: ("action", short(a), short(b)),
                symbols["NotifyItemPickup"]: ("notify", short(a)),
            }[entry]
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if entry in (
            symbols["GetTerrainHeight"],
            symbols["SelectActorItem"],
            symbols["ChangeCurrentActorAction"],
        ):
            cpu.reg_write(
                mips.UC_MIPS_REG_V0,
                self.height & 0xFFFFFFFF if entry == symbols["GetTerrainHeight"] else 0,
            )
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedRice(ExpectedFlight):
    notify = ExpectedPickup.notify
    refresh = ExpectedPickup.refresh

    def __init__(self, state, math, changes=None, symbols=MAIN_SYMBOLS):
        super().__init__(state, math, changes, symbols)

    def terrain(self, slot, offset):
        xyz = list(struct.unpack("<3i", peek(self.state, slot + 40, 12)))
        xyz[1] = signed(xyz[1] + offset)
        word(self.state, self.symbols["TerrainCurrentNode"], NODE)
        half(self.state, NODE + 12, self.material)
        self.emit("terrain", *xyz, 2)
        return self.height

    def wet(self):
        return (
            self.read(self.read(self.symbols["TerrainCurrentNode"], "<I") + 12, "<H")
            & 0x200
        )

    def place(self):
        if all(
            self.read(self.symbols["ItemMarkerPositions"] + i * 4, "<I")
            for i in range(5)
        ):
            return 0
        slot = self.allocate()
        half(self.state, slot, 12)
        half(self.state, slot + 2, 8)
        self.register(slot)
        index = self.indices["world"]
        self.emit("world", self.read(ACTOR + 96, "<I") + 1060, 0)
        patch(
            self.state,
            self.symbols["ModelWorldPoint"],
            struct.pack(
                "<4i", *self.attachments[min(index, len(self.attachments) - 1)]
            ),
        )
        yaw = self.read(self.read(ACTOR + 48, "<I") + 2, "<h")
        self.emit("move", slot + 104, 1, 0, yaw)
        self.emit("sin", yaw)
        x = -self.math.call(self.symbols["rsin"], yaw)
        self.emit("cos", yaw)
        z = -self.math.call(self.symbols["rcos"], yaw)
        patch(self.state, slot + 104, struct.pack("<3i", x, 0, z))
        patch(
            self.state, slot + 20, peek(self.state, self.symbols["IdentityMatrix"], 32)
        )
        patch(
            self.state, slot + 40, peek(self.state, self.symbols["ModelWorldPoint"], 16)
        )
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
            if not self.read(self.symbols["ItemMarkerPositions"] + 4 * i, "<I"):
                word(self.state, slot + 136, i)
                word(self.state, self.symbols["ItemMarkerPositions"] + 4 * i, slot + 40)
                break
        half(self.state, slot + 102, -1)
        index = self.collision(slot + 16, 1)
        patch(
            self.state,
            self.symbols["ActorCollisions"] + 48 * index + 28,
            struct.pack("<3h", 200, 400, 200),
        )
        half(self.state, self.symbols["ActorCollisions"] + 48 * index + 26, 0x120C)
        return slot + 8

    def control_rice(self, slot=POOL):
        height = self.terrain(slot, -300)
        if height != -2147483648:
            word(self.state, slot + 140, height)
            word(self.state, slot + 44, height)
            if self.wet():
                self.collision(slot + 16, 0)
                self.remove(slot)
        word(
            self.state,
            self.symbols["ItemModels"] + 12 * 4,
            self.read(
                self.symbols["ColoredRiceModels"] + self.read(slot + 136) * 4, "<I"
            ),
        )
        self.emit("draw", peek(self.state, slot, 148))
        own = self.symbols["ActorCollisions"] + self.read(slot + 102, "<h") * 48
        if not self.read(own + 16):
            return
        self.query(True, part=slot + 16)
        while (index := self.query(part=slot + 16)) >= 0:
            contact = self.symbols["ActorCollisions"] + index * 48
            if not self.read(contact + 26, "<H") & 0x2000:
                continue
            actor = self.read(contact + 36, "<I")
            word(self.state, self.symbols["CurrentActor"], actor)
            if (
                actor != self.read(slot + 128, "<I")
                or self.read(actor + 5, "<B") >= 6
                or self.read(actor + 120, "<h") == 0x513
            ):
                continue
            word(
                self.state,
                self.symbols["ItemMarkerPositions"] + self.read(slot + 136) * 4,
                0,
            )
            if self.read(actor) & 0xF00 or self.read(actor + 5, "<B") in (10, 11):
                continue
            word(
                self.state,
                self.symbols["CurrentActorRotation"],
                self.read(actor + 48, "<I"),
            )
            word(self.state, self.symbols["CurrentActorMotion"], actor + 120)
            if (
                self.read(self.symbols["CameraMode"]) not in (17, 19)
                and not self.read(actor) & 0x7000
            ):
                self.emit("action", 0x800, 1)
            actor = self.read(self.symbols["CurrentActor"], "<I")
            item = self.read(slot, "<h")
            at = actor + 0x150 + item
            patch(self.state, at, bytes([(self.read(at, "<B") + 1) & 255]))
            self.notify(self.read(slot, "<h"))
            self.refresh(self.read(self.symbols["CurrentActor"], "<I"))
            self.emit("sound", slot + 40, 7, peek(self.state, slot + 40, 16))
            self.collision(slot + 16, 0)
            self.remove(slot)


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
    height=1000,
    material=0,
    ticks=0,
    yaw=1234,
    changes=None,
    contacts=(),
    position=(111, -222, 333),
    symbols=MAIN_SYMBOLS,
):
    prior = flight_state(
        (), math, contacts=contacts, position=position, symbols=symbols
    )
    state = prior.state
    for address, size in (
        (NODE - 8, 32),
        (ACTOR_ROTATION - 8, 24),
        (ACTOR_B - 8, 376),
        (symbols["CurrentActor"] - 8, 40),
        (symbols["CameraMode"] - 8, 20),
        (symbols["ItemModels"] - 8, 208),
        (symbols["ColoredRiceModels"] - 8, 40),
        (symbols["ItemNotifications"] - 8, 48),
    ):
        extend_region((), state, address, size)
    expected = ExpectedRice(state, math, changes, symbols)
    expected.height, expected.material = height, material
    if place:
        expected.reset()
        half(state, symbols["ActorCollisionCount"], 0)
    else:
        word(state, POOL + 8, ticks)
    half(state, ACTOR_ROTATION + 2, yaw)
    expected.events.clear()
    expected.indices.clear()
    for actor in (ACTOR, ACTOR_B):
        word(state, actor, actor_flags)
        patch(state, actor + 4, bytes([1, actor_state]))
        half(state, actor + 120, action)
        patch(state, actor + 26, bytes([12]))
        patch(state, actor + 0x150, bytes([amount]) * 21)
        word(state, actor + 48, ACTOR_ROTATION)
    word(state, symbols["CameraMode"], camera)
    word(state, symbols["CurrentActor"], ACTOR_B)
    patch(
        state,
        symbols["ItemNotifications"],
        struct.pack("<8h", 3, 50, 4, 40, 5, 30, 6, 20),
    )
    if markers is None:
        markers = [ACTOR if i < color else 0 for i in range(6)]
    patch(state, symbols["ItemMarkerPositions"], struct.pack("<6I", *markers))
    if not place:
        half(state, POOL, 12)
        half(state, POOL + 2, 8)
        word(state, POOL + 136, color)
        word(state, symbols["ItemMarkerPositions"] + color * 4, POOL + 40)
        half(state, symbols["ActorCollisions"] + 48 + 26, 0x120C)
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.attachments, machine.mutations = (
            expected.attachments,
            changes or {},
        )
        machine.real_motion = False
        machine.indices.clear()
    return expected


def step(machines, expected, entry):
    symbols = expected.symbols
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
        machine.height, machine.material = expected.height, expected.material
    if entry == symbols["PlaceActorColoredRice"]:
        result, args = expected.place(), (ACTOR,)
    else:
        expected.control_rice()
        result, args = None, (POOL,)
    run(machines, expected.state, entry, args, result, expected.events)


def checks(machines, math, symbols=MAIN_SYMBOLS):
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
            symbols=symbols,
            place=True,
            color=color,
            height=height,
            material=material,
            yaw=yaw,
            amount=amount,
        )
        step(machines, expected, symbols["PlaceActorColoredRice"])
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
            symbols=symbols,
            actor_flags=flags,
            actor_state=state,
            camera=camera,
            amount=amount,
            contacts=((0, 0x2000, owner),),
        )
        step(machines, expected, symbols["ControlColoredRice"])
        count[1] += 1
    for color, height, material, action in itertools.product(
        range(6), (-2147483648, -1234, 1234), (0, 0x200), (0, 0x513)
    ):
        expected = prepare(
            machines,
            math,
            symbols=symbols,
            color=color,
            height=height,
            material=material,
            action=action,
            contacts=((0, 0x4000, ACTOR), (2, 0x2000, ACTOR)),
        )
        step(machines, expected, symbols["ControlColoredRice"])
        count[1] += 1
    for entry, key, changes in (
        (
            symbols["PlaceActorColoredRice"],
            "move",
            [
                (symbols["ItemMarkerPositions"], bytes(24)),
                (symbols["ModelWorldPoint"], struct.pack("<4i", 700, -800, 900, -1000)),
            ],
        ),
        (
            symbols["PlaceActorColoredRice"],
            "terrain",
            [(symbols["ItemMarkerPositions"], struct.pack("<6I", *([ACTOR] * 6)))],
        ),
        (symbols["PlaceActorColoredRice"], "terrain", [(ACTOR + 0x15C, bytes([255]))]),
        (
            symbols["ControlColoredRice"],
            "action",
            [
                (symbols["CurrentActor"], struct.pack("<I", ACTOR_B)),
                (POOL, struct.pack("<h", 6)),
            ],
        ),
        (
            symbols["ControlColoredRice"],
            "notify",
            [(symbols["CurrentActor"], struct.pack("<I", ACTOR_B))],
        ),
        (symbols["ControlColoredRice"], "draw", [(POOL + 136, struct.pack("<i", 4))]),
    ):
        expected = prepare(
            machines,
            math,
            symbols=symbols,
            place=entry == symbols["PlaceActorColoredRice"],
            changes={key: changes},
            contacts=((0, 0x2000, ACTOR),),
        )
        step(machines, expected, entry)
        count[int(entry == symbols["ControlColoredRice"])] += 1
    return count


def lifecycle(machines, math, symbols=MAIN_SYMBOLS):
    expected = prepare(machines, math, symbols=symbols, place=True, color=0)
    for _ in range(6):
        step(machines, expected, symbols["PlaceActorColoredRice"])
    own = symbols["ActorCollisions"] + expected.read(POOL + 102, "<h") * 48
    word(expected.state, own + 16, 1, machines)
    patch(expected.state, own + 40, struct.pack("<Q", 1 << 6), machines)
    half(expected.state, symbols["ActorCollisions"] + 6 * 48 + 26, 0x2000, machines)
    word(expected.state, symbols["ActorCollisions"] + 6 * 48 + 36, ACTOR, machines)
    word(expected.state, ACTOR, 0x100, machines)
    step(machines, expected, symbols["ControlColoredRice"])
    step(machines, expected, symbols["PlaceActorColoredRice"])
    word(expected.state, ACTOR, 0, machines)
    step(machines, expected, symbols["ControlColoredRice"])
    step(machines, expected, symbols["PlaceActorColoredRice"])
    expected = prepare(
        machines, math, symbols=symbols, place=True, material=0x200, amount=255
    )
    step(machines, expected, symbols["PlaceActorColoredRice"])
    expected.material = 0
    step(machines, expected, symbols["PlaceActorColoredRice"])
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


def replay(machines, math, directory, volume, symbols=MAIN_SYMBOLS):
    files = volume_files(File(volume))
    map_id, map_bytes, count = None, None, 0
    with (directory / "jp-marker-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare(
                machines,
                math,
                symbols=symbols,
                place=True,
                color=row["color"],
                yaw=row["yaw"],
                amount=2,
            )
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            patch(state, symbols["ActorCollisions"] + 48, bytes(48), machines)
            half(state, symbols["ActorCollisionCount"], 1, machines)
            word(state, symbols["CurrentTerrain"], MAP, machines)
            patch(state, symbols["CurrentTerrain"] + 4, bytes(28), machines)
            # The collision count shares the high half of the terrain flags word.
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
                    raise ValueError("marker map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            for entry in (
                (symbols["PlaceActorColoredRice"], symbols["ControlColoredRice"])
                if row["valid"]
                else (symbols["PlaceActorColoredRice"],)
            ):
                snapshots, calls = None, None
                for machine in machines:
                    machine.real_motion = True
                    machine.attachments = (tuple(row["origin"]) + (0,),)
                    if entry == symbols["ControlColoredRice"]:
                        before = row["before"]
                        put(
                            machine,
                            POOL + 40,
                            struct.pack(
                                "<3i",
                                *(before["position"][axis] for axis in ("x", "y", "z")),
                            ),
                        )
                        put(machine, symbols["ActorCollisions"] + 48 + 16, bytes(4))
                    machine.events.clear()
                    machine.indices.clear()
                    result = machine.checked_call(
                        entry,
                        ACTOR if entry == symbols["PlaceActorColoredRice"] else POOL,
                    )
                    cues = [
                        ["sound", list(struct.unpack("<3i", event[3][:12])), event[2]]
                        for event in machine.events
                        if event[0] == "sound"
                    ]
                    if entry == symbols["PlaceActorColoredRice"]:
                        valid = result != 0
                        actual = marker_state(machine, row["color"], valid)
                        if (
                            valid != row["valid"]
                            or actual != row["initial"]
                            or (read(machine, ACTOR + 0x15C, "<B")[0] == 3)
                            != row["refunded"]
                            or cues != row["cues"]
                            or read(
                                machine, symbols["ActorCollisions"] + 48 + 26, "<H"
                            )[0]
                            != row["flags"]
                            or list(
                                read(
                                    machine, symbols["ActorCollisions"] + 48 + 28, "<3h"
                                )
                            )
                            != row["size"]
                        ):
                            raise ValueError(
                                f"saved JP marker placement {number} differs: {actual=}, {cues=}"
                            )
                    else:
                        actual = marker_state(machine, row["color"])
                        alive = ("remove", POOL) not in machine.events
                        marked = (
                            read(
                                machine,
                                symbols["ItemMarkerPositions"] + row["color"] * 4,
                                "<I",
                            )[0]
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
