#!/usr/bin/env python3
"""Check blade controllers and replay the existing private JP projectile records.

Owned cases supply motion/projection replies; private replay executes real terrain
and scaled motion. Collision iteration/removal, trails, alert publication and SDK
math execute. Final graphics, impact and sound are boundaries, not play evidence.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, TERRAIN, load_map
from check_actor_setup import read
from check_effect_pool import patch, run, verify, word
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_grapple_launch import ExpectedGrapple, GrappleMachine, GrappleMath
from check_grapple_launch import MAIN_SYMBOLS as GRAPPLE_SYMBOLS
from check_item_motion import RIPPLE, SCALED, SPLASH
from check_item_pool import ACTOR, POOL, initial
from check_pickup_control import ACTOR_B, ExpectedPickup
from check_pickup_control import MAIN_SYMBOLS as PICKUP_SYMBOLS
from check_point_effects import PROJECT, TRANSFORM
from check_sprite_spawns import half
from check_trial_surfaces import extend_region
from check_water_effects import peek
from disc import File, name_hash, volume_files

SHURIKEN, KUNAI = 0x80053770, 0x80053F6C
IMPACT, TRAIL_UPDATE = 0x80041AE4, 0x8003C888
CODE, TRAIL, PARTS = 0x801A0000, 0x80160008, 0x80161008
MAIN_SYMBOLS = {
    **PICKUP_SYMBOLS,
    **GRAPPLE_SYMBOLS,
    "ControlShuriken": SHURIKEN,
    "ControlKunai": KUNAI,
    "UpdateItemScaledMotion": SCALED,
    "CurrentTerrain": TERRAIN,
    "SetEffectTransform": TRANSFORM,
    "RotTransPers3": PROJECT,
    "SpawnImpactParticles": IMPACT,
    "UpdateWeaponTrail": TRAIL_UPDATE,
    "SpawnWaterRipple": RIPPLE,
    "SpawnWaterSplash": SPLASH,
}


class FlightMachine(GrappleMachine):
    def __init__(
        self, image, codes=(), *, symbols=MAIN_SYMBOLS, gp=0x8008E464, sources=()
    ):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.motion_result, self.real_motion = 0, False
        self.depth, self.xy = 400, ((123, -456), (-789, 1023), (2345, -3456))
        for entry, target, code in codes:
            self.routes[entry] = target
            self.canonical[target] = entry
            put(self, target, code)
        entries = set(self.routes.values())
        entries.update(
            self.redirects.get(symbols[name], symbols[name])
            for name in (
                "ControlShuriken",
                "ControlKunai",
                "UpdateItemScaledMotion",
                "DrawItem",
                "NextModelCollision",
                "SetActorAlertPosition",
                "SetEffectTransform",
                "RotTransPers3",
                "SpawnImpactParticles",
                "UpdateWeaponTrail",
                "SpawnWaterRipple",
                "SpawnWaterSplash",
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
        if entry in (self.symbols["ControlShuriken"], self.symbols["ControlKunai"]) or (
            self.real_motion and entry == self.symbols["GetTerrainHeight"]
        ):
            return
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        if entry == self.symbols["UpdateItemScaledMotion"]:
            event = ("motion", get(self, args[0], 140))
        elif entry == self.symbols["DrawItem"]:
            event = ("draw", get(self, args[0], 148))
        elif entry == self.symbols["NextModelCollision"]:
            event = ("query", args[0], short(args[1]))
        elif entry == self.symbols["SetActorAlertPosition"]:
            event = ("alert", short(args[0]), args[1], get(self, args[1], 16))
        elif entry == self.symbols["SetEffectTransform"]:
            event = ("transform", get(self, args[0], 16), args[1])
        elif entry == self.symbols["RotTransPers3"]:
            event = ("project", *(read(self, p, "<3h") for p in args[:3]))
        elif entry == self.symbols["SpawnImpactParticles"]:
            event = ("impact", read(self, args[0], "<3i"), read(self, args[1], "<3i"))
        elif entry == self.symbols["UpdateWeaponTrail"]:
            event = ("trail", args[0], get(self, args[1], 12) if args[1] else None)
        elif entry in (
            self.symbols["SpawnWaterRipple"],
            self.symbols["SpawnWaterSplash"],
        ):
            event = (
                "ripple" if entry == self.symbols["SpawnWaterRipple"] else "splash",
                read(self, args[0], "<3i"),
                signed(args[1]),
            )
        else:
            return super().boundary(cpu, address, size, data)
        index = self.indices[event[0]]
        self.events.append(event)
        self.indices[event[0]] += 1
        for target, contents in self.mutations.get(
            (event[0], index), self.mutations.get(event[0], ())
        ):
            put(self, target, contents)
        if entry == self.symbols["RotTransPers3"]:
            extra = read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<4I")
            if extra[2:] != (0, 0):
                raise ValueError("blade projection changed its optional outputs")
            for target, xy in zip((args[3], *extra[:2]), self.xy, strict=True):
                put(self, target, struct.pack("<2h", *xy))
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.depth & 0xFFFFFFFF)
        elif entry == self.symbols["UpdateItemScaledMotion"]:
            if self.real_motion:
                return
            cpu.reg_write(mips.UC_MIPS_REG_V0, self.motion_result & 0xFFFFFFFF)
        if entry not in (
            self.symbols["NextModelCollision"],
            self.symbols["SetActorAlertPosition"],
            self.symbols["UpdateWeaponTrail"],
        ):
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedFlight(ExpectedGrapple):
    read = ExpectedPickup.read
    query = ExpectedPickup.query

    def __init__(self, state, math, changes=None, symbols=MAIN_SYMBOLS):
        super().__init__(state, math, changes, symbols)
        self.depth, self.xy = 400, ((123, -456), (-789, 1023), (2345, -3456))

    def velocity(self):
        return struct.unpack("<3i", peek(self.state, POOL + 104, 12))

    def xyz(self):
        return struct.unpack("<3i", peek(self.state, POOL + 40, 12))

    def sound(self, sound):
        self.emit("sound", POOL + 40, sound, peek(self.state, POOL + 40, 16))

    def alert(self):
        if self.read(POOL + 128, "<I") != self.read(self.symbols["PlayerActor"], "<I"):
            return
        self.emit("alert", 1, POOL + 40, peek(self.state, POOL + 40, 16))
        difficulty = self.read(self.symbols["GameDifficulty"], "<h")
        half(
            self.state,
            self.symbols["ActorAlertTimer"],
            self.read(self.symbols["ActorAlertDurations"] + 2 * (difficulty - 1), "<h")
            >> 1,
        )
        patch(
            self.state,
            self.symbols["ActorNoticePosition"],
            peek(self.state, POOL + 40, 12),
        )
        word(self.state, self.symbols["ActorNoticePosition"] + 12, 1)

    def trail(self, point=None, clear=False):
        trail = self.read(POOL + 144, "<I")
        self.emit("trail", trail, point)
        if point is None:
            half(self.state, trail + 0xC2, 0)
        else:
            index = self.read(trail + 0xC6, "<h")
            patch(self.state, trail + index * 12, point)
            half(self.state, trail + 0xC6, (index + 1) & 15)
            count = self.read(trail + 0xCA, "<h")
            if count < 15:
                half(self.state, trail + 0xCA, count + 1)
            else:
                half(self.state, trail + 0xC4, (self.read(trail + 0xC4, "<h") + 1) & 15)
        if clear:
            word(self.state, POOL + 144, 0)

    def stop_trail(self, clear=True):
        if self.read(POOL + 144, "<I"):
            self.trail(clear=clear)

    def remove_blade(self):
        self.collision(POOL + 16, 0)
        self.stop_trail(False)
        self.remove(POOL)

    def control_blade(self, entry, result):
        if entry == self.symbols["ControlShuriken"]:
            half(self.state, POOL + 122, self.read(POOL + 122, "<h") + 227)
        speed = self.read(POOL + 136)
        reverse = tuple(signed(-n) for n in self.velocity())
        self.emit("motion", peek(self.state, POOL + 8, 140))
        if result < 0:
            self.collision(POOL + 16, 0)
            self.remove(POOL)
            return
        current = self.read(POOL + 136)
        if current <= (250 if entry == self.symbols["ControlShuriken"] else 150):
            word(self.state, POOL + 116, self.read(POOL + 116) + (2 if current else 16))
        if current:
            word(self.state, POOL + 136, current - 1)
        if self.read(POOL + 136) and self.read(POOL + 144, "<I"):
            self.emit("transform", peek(self.state, POOL + 40, 16), 0)
            x, _, z = self.velocity()
            shift = 5 if entry == self.symbols["ControlShuriken"] else 6
            right = (short(z >> shift), 0, short(signed(-x) >> shift))
            left = (short(signed(-z) >> shift), 0, short(x >> shift))
            self.emit("project", left, right, right)
            if self.depth >> 2 < 1024:
                self.trail(
                    struct.pack("<4hi", *self.xy[2], *self.xy[0], self.depth >> 2)
                )
            elif entry == self.symbols["ControlShuriken"] or self.read(
                POOL + 144, "<I"
            ):
                self.trail(clear=True)
        if not self.read(POOL + 136) and speed:
            self.emit("impact", self.xyz(), reverse)
            self.sound(48)
            self.alert()
            self.stop_trail()
        if result:
            if entry == self.symbols["ControlKunai"]:
                self.collision(POOL + 16, 0)
                self.stop_trail()
                self.remove(POOL)
                return
            half(self.state, POOL + 2, 24)
            word(self.state, POOL + 8, 0)
            half(self.state, POOL + 124, 0)
            velocity = self.velocity()
            up = (
                (0, 0, signed(-velocity[1]))
                if velocity[0] == velocity[2] == 0
                else (0, 4096, 0)
            )
            along = self.normal(self.cross(up, velocity))
            up = self.normal(self.cross(self.velocity(), along))
            for column, vector in enumerate((along, up, self.velocity())):
                for row, value in enumerate(vector):
                    half(
                        self.state,
                        POOL + 20 + 2 * (3 * row + column),
                        value if column == 1 else -value,
                    )
            slot = self.read(POOL + 102, "<h")
            word(self.state, self.symbols["ActorCollisions"] + 48 * slot + 16, 0)
            half(
                self.state,
                self.symbols["ActorCollisions"] + 48 * slot + 26,
                self.read(self.symbols["ActorCollisions"] + 48 * slot + 26, "<H")
                & ~0x4040,
            )
            word(self.state, self.symbols["ActorCollisions"] + 48 * slot + 36, 0)
            self.stop_trail()
        word(self.state, POOL + 16, 0)
        self.emit("draw", peek(self.state, POOL, 148))
        own = self.read(POOL + 102, "<h")
        if not self.read(self.symbols["ActorCollisions"] + own * 48 + 16):
            return
        self.query(True)
        while (index := self.query()) >= 0:
            contact = self.symbols["ActorCollisions"] + 48 * index
            flags = self.read(contact + 26, "<H")
            if flags & 0x2000:
                if self.read(contact + 36, "<I") != self.read(POOL + 128, "<I"):
                    self.sound(50)
                    self.remove_blade()
            elif flags & 0x4000:
                if (
                    flags & 0x40 and self.read(POOL + 102, "<h") < index
                ) or not flags & 0x1000:
                    other = self.read(contact, "<I")
                    midpoint = tuple(
                        signed(a + self.read(other + 24 + 4 * i)) >> 1
                        for i, a in enumerate(self.xyz())
                    )
                    self.emit("impact", midpoint, self.velocity())
                    self.alert()
                    self.sound(31)
                self.remove_blade()
            elif flags & 0x1000 and not flags & 0x200:
                if self.read(POOL + 136):
                    self.emit("impact", self.xyz(), self.velocity())
                    self.alert()
                    self.sound(48)
                word(self.state, POOL + 136, 0)


def prepare(
    machines,
    math,
    *,
    entry=None,
    speed=300,
    gravity=16,
    result=0,
    trail=True,
    depth=400,
    contacts=(),
    slot=1,
    owner=ACTOR,
    velocity=(1200, -2400, 3600),
    position=(111, -222, 333),
    changes=None,
    trail_count=3,
    trail_next=3,
    symbols=MAIN_SYMBOLS,
):
    entry = symbols["ControlShuriken"] if entry is None else entry
    state = initial((), symbols=symbols)
    del state[symbols["ActorCollisionCount"] - 8]
    for address, size in (
        (symbols["ModelCollisionCursor"] - 8, 36),
        (symbols["PlayerActor"] - 8, 20),
        (symbols["ActorNoticePosition"] - 8, 32),
        (symbols["ActorAlertTimer"] - 8, 40),
        (TRAIL - 16, 512),
        (PARTS - 8, 64 * 88 + 16),
        (symbols["CurrentTerrain"], 32),
    ):
        extend_region((), state, address, size)
    expected = ExpectedFlight(state, math, changes, symbols)
    expected.reset()
    expected.events.clear()
    expected.indices.clear()
    word(state, symbols["ItemFreeCursor"], symbols["ItemFreeSlots"] + 4)
    word(state, symbols["ItemList"] + 4, POOL)
    word(state, POOL + 4, 0)
    half(state, POOL, 4 if entry == symbols["ControlShuriken"] else 30)
    half(state, POOL + 2, 0 if entry == symbols["ControlShuriken"] else 1)
    word(state, POOL + 8, 0)
    patch(state, POOL + 40, struct.pack("<4i", *position, -6543))
    patch(state, POOL + 104, struct.pack("<4i", *velocity, gravity))
    patch(state, POOL + 120, struct.pack("<4h", 32760, 32760, -32760, 37))
    word(state, POOL + 128, owner)
    word(state, POOL + 136, speed)
    word(state, POOL + 144, TRAIL if trail else 0)
    half(state, POOL + 102, slot)
    word(state, symbols["PlayerActor"], ACTOR)
    half(state, symbols["GameDifficulty"], 1)
    patch(state, symbols["ActorAlertDurations"], struct.pack("<4h", 111, 222, 333, 444))
    for at in (TRAIL, TRAIL + 256):
        patch(state, at + 0xC0, struct.pack("<6h", 0, 4, 2, trail_next, 0, trail_count))
    mask = 0
    for index, flags, other_owner in contacts:
        at = symbols["ActorCollisions"] + index * 48
        word(state, at, PARTS + index * 88)
        patch(
            state,
            at + 4,
            struct.pack("<4i", 1001 + index * 37, -3007, 2003 - index * 19, 0),
        )
        patch(
            state,
            PARTS + index * 88 + 24,
            struct.pack("<3i", 901 - index * 37, 501 + index * 19, -777),
        )
        half(state, at + 26, flags)
        word(state, at + 36, other_owner)
        mask |= 1 << index
    own = symbols["ActorCollisions"] + slot * 48
    word(state, own, POOL + 16)
    patch(state, own + 4, struct.pack("<4i", *position, len(contacts)))
    half(state, own + 26, 0x5044)
    word(state, own + 36, owner)
    patch(state, own + 40, struct.pack("<Q", mask))
    expected.depth = depth
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.depth, machine.xy = depth, expected.xy
        machine.motion_result, machine.mutations, machine.real_motion = (
            result,
            changes or {},
            False,
        )
        machine.indices.clear()
        machine.normal_address = None
    return expected


def step(machines, expected, entry, result=0, *, dispatch=False):
    call_entry = expected.symbols["UpdateItems"] if dispatch else entry
    args = () if dispatch else (POOL,)
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
        machine.normal_address = None
        machine.motion_result = result
    try:
        expected.control_blade(entry, result)
    except unicorn.UcError as fault:
        if fault.errno != unicorn.UC_ERR_EXCEPTION:
            raise
        for machine in machines:
            machine.events.clear()
            try:
                machine.checked_call(call_entry, *args)
            except unicorn.UcError as actual:
                if (
                    actual.errno != fault.errno
                    or machine.normal_address != expected.math.normal_address
                ):
                    raise ValueError(
                        "blade landing changed SDK normalization trap"
                    ) from actual
            else:
                raise ValueError("blade landing stopped trapping SDK overflow")
            if machine.events != expected.events:
                raise ValueError("trapping blade landing changed callback order")
        verify(machines, expected.state)
        return True
    if dispatch:
        word(expected.state, expected.symbols["ItemAimTicks"], 0)
    run(machines, expected.state, call_entry, args, events=expected.events)
    return False


def cases(machines, math, symbols=MAIN_SYMBOLS):
    settings = [
        dict(speed=speed, result=result, trail=trail, owner=owner)
        for speed, result, trail, owner in itertools.product(
            (-2147483648, -1, 0, 1, 2, 149, 150, 151, 250, 251, 2147483647),
            (-1, 0, 1),
            (False, True),
            (ACTOR, ACTOR_B),
        )
    ]
    settings += [
        dict(depth=d, trail_count=count, trail_next=index)
        for d, count, index in itertools.product(
            (-2147483648, -1, 0, 4095, 4096, 4097, 2147483647), (0, 14, 15), (0, 15)
        )
    ]
    settings += [
        dict(contacts=((index, flags, owner),))
        for index, flags, owner in itertools.product(
            (0, 2),
            (
                0,
                0x200,
                0x1000,
                0x1200,
                0x2000,
                0x3000,
                0x4000,
                0x5000,
                0x5040,
                0x6040,
                0xFFFF,
            ),
            (ACTOR, ACTOR_B),
        )
    ]
    settings += [
        dict(
            contacts=((0, 0x1000, ACTOR_B), (2, 0x2000, ACTOR_B), (3, 0x4000, ACTOR_B))
        )
    ]
    settings += [
        dict(result=1, velocity=v)
        for v in (
            (0, 0, 0),
            (0, -4096, 0),
            (0, 4096, 0),
            (-32768, -32768, 32767),
            (-32768, 0, -32768),
        )
    ]
    settings += [
        dict(changes={event: changes})
        for event, changes in (
            ("motion", [(POOL + 136, struct.pack("<i", 0))]),
            ("motion", [(POOL + 104, struct.pack("<3i", -3000, -2000, 1000))]),
            (
                "transform",
                [(POOL + 104, struct.pack("<3i", -2147483648, -1, 2147483647))],
            ),
            ("project", [(POOL + 144, struct.pack("<I", TRAIL + 256))]),
            ("project", [(POOL + 136, struct.pack("<i", 0))]),
            (("trail", 0), [(POOL + 136, struct.pack("<i", 0))]),
            ("draw", [(POOL + 102, struct.pack("<h", -1))]),
        )
    ]
    count = trapped = 0
    for entry, setting in itertools.product(
        (symbols["ControlShuriken"], symbols["ControlKunai"]), settings
    ):
        try:
            expected = prepare(machines, math, entry=entry, symbols=symbols, **setting)
            trapped += step(machines, expected, entry, setting.get("result", 0))
        except Exception as error:
            raise ValueError(
                f"blade control case failed: {entry:#x}, {setting}"
            ) from error
        count += 1
    return count, trapped


def sequences(machines, math, symbols=MAIN_SYMBOLS, *, dispatch=False):
    count = 0
    for entry in (symbols["ControlShuriken"], symbols["ControlKunai"]):
        expected = prepare(machines, math, entry=entry, speed=4, symbols=symbols)
        if dispatch:
            for name in ("HeldItemModel", "CameraMode", "ItemAimTicks"):
                extend_region(machines, expected.state, symbols[name] - 8, 20)
                word(expected.state, symbols[name], 0, machines)
        for result in (0, 0, 0, 0, 0, 1):
            step(machines, expected, entry, result, dispatch=dispatch)
            count += 1
        if entry == symbols["ControlShuriken"]:
            if (
                expected.read(POOL + 2, "<h") != 24
                or expected.read(symbols["ItemList"] + 4, "<I") != POOL
            ):
                raise ValueError("landed shuriken lost its pickup ownership")
        elif expected.read(symbols["ItemList"] + 4, "<I"):
            raise ValueError("landed kunai retained its item ownership")
        elif dispatch:
            for _ in range(2):
                run(machines, expected.state, symbols["UpdateItems"])
                count += 1
    return count


def projectile_state(machine, kind):
    def vector(address):
        return dict(zip(("x", "y", "z"), read(machine, address, "<3i"), strict=True))

    position = vector(POOL + 40)
    return {
        "kind": kind,
        "owner": 0,
        "flight": {
            "position": position,
            "velocity": vector(POOL + 104),
            "gravity": read(machine, POOL + 116, "<i")[0],
            "speed": read(machine, POOL + 136, "<i")[0],
            "floor": read(machine, POOL + 140, "<i")[0],
            "submerged": bool(read(machine, POOL + 12, "<I")[0] & 1),
        },
        "transform": {
            "rotation": [
                list(read(machine, POOL + 20 + i * 6, "<3h")) for i in range(3)
            ],
            "translation": position,
        },
        "rotation": list(read(machine, POOL + 120, "<3h")),
        "phase": "Resting" if read(machine, POOL + 2, "<h")[0] == 24 else "Flying",
        "trail": bool(read(machine, POOL + 144, "<I")[0]),
    }


def replay(machines, math, directory, volume, symbols=MAIN_SYMBOLS):
    def xyz(vector):
        return tuple(vector[axis] for axis in ("x", "y", "z"))

    files = volume_files(File(volume))
    counts, map_id, map_bytes = Counter(), None, None
    with (directory / "jp-projectile-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            before, kind = row["before"], row["before"]["kind"]
            entry = (
                symbols["ControlShuriken"]
                if kind == "Shuriken"
                else symbols["ControlKunai"]
            )
            flight = before["flight"]
            other = row["other_index"]
            contacts = (
                ((other, row["other_flags"], ACTOR_B),) if row["other_flags"] else ()
            )
            expected = prepare(
                machines,
                math,
                entry=entry,
                speed=flight["speed"],
                gravity=flight["gravity"],
                position=xyz(flight["position"]),
                velocity=xyz(flight["velocity"]),
                contacts=contacts,
                trail=before["trail"],
                trail_count=0,
                trail_next=0,
                symbols=symbols,
            )
            state = expected.state
            word(state, POOL + 12, int(flight["submerged"]), machines)
            word(state, POOL + 140, flight["floor"], machines)
            patch(state, POOL + 120, struct.pack("<3h", *before["rotation"]), machines)
            patch(
                state,
                POOL + 20,
                struct.pack("<9h", *sum(before["transform"]["rotation"], [])),
                machines,
            )
            patch(
                state,
                PARTS + other * 88 + 24,
                struct.pack("<3i", *row["other_position"]),
                machines,
            )
            word(state, symbols["CurrentTerrain"], MAP, machines)
            patch(state, symbols["CurrentTerrain"] + 4, bytes(28), machines)
            if map_id != row["map"]:
                map_id = row["map"]
                source = files[
                    (
                        name_hash(r"o:\cdimage\game\stage\map" + str(map_id)),
                        name_hash("map.mcd"),
                    )
                ]
                if MAP + source.size >= POOL - 8:
                    raise ValueError("projectile replay map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, source.size)
            snapshots, calls = None, None
            for machine in machines:
                machine.real_motion = True
                machine.events.clear()
                machine.indices.clear()
                machine.checked_call(entry, POOL)
                after = projectile_state(machine, kind)
                cues = []
                for event in machine.events:
                    if event[0] == "impact":
                        cues.append(["impact", list(event[1]), list(event[2])])
                    elif event[0] == "sound":
                        cues.append(
                            [
                                "sound",
                                list(struct.unpack("<3i", event[3][:12])),
                                event[2],
                            ]
                        )
                    elif event[0] == "alert":
                        cues.append(
                            ["alert", list(struct.unpack("<3i", event[3][:12]))]
                        )
                    elif event[0] == "splash":
                        cues.append(["splash", list(event[1])])
                alive = ("remove", POOL) not in machine.events
                flags = (
                    read(machine, symbols["ActorCollisions"] + 48 + 26, "<H")[0]
                    & ~0x400
                )
                owner = (
                    None
                    if read(machine, symbols["ActorCollisions"] + 48 + 36, "<I")[0] == 0
                    else 0
                )
                if (
                    after != row["after"]
                    or cues != row["cues"]
                    or alive != row["alive"]
                    or flags != row["flags"]
                    or owner != row["owner"]
                ):
                    raise ValueError(
                        f"saved JP projectile record {number} differs: {after=}, {cues=}, {alive=}, {flags=}, {owner=}"
                    )
                current = {
                    address: get(machine, address, len(contents))
                    for address, contents in state.items()
                }
                if snapshots is None:
                    snapshots, calls = current, list(machine.events)
                elif current != snapshots or machine.events != calls:
                    raise ValueError(
                        f"projectile record {number} changes complete owned state or callback order"
                    )
                if get(machine, MAP, len(map_bytes)) != map_bytes:
                    raise ValueError("projectile replay modified the terrain resource")
            counts[kind] += 1
    if not counts:
        raise ValueError("projectile replay received no records")
    return counts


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
        raise ValueError("run exact GAME.EXE build before blade control checks")
    codes = tuple(
        (
            entry,
            CODE + i * 0x1000,
            compile_fixture(
                ROOT / f"nonmatching/game.exe/{name}_control.c", CODE + i * 0x1000
            ),
        )
        for i, (entry, name) in enumerate(((SHURIKEN, "shuriken"), (KUNAI, "kunai")))
    )
    machines = [
        FlightMachine(original),
        FlightMachine(rebuilt),
        FlightMachine(original, codes),
    ]
    math = GrappleMath(original)
    count, trapped = cases(machines, math)
    print(
        f"Blade control drafts: {count} cases ({trapped} normalization traps) pass retail/rebuilt/independent C",
        flush=True,
    )
    print(
        f"Blade transitions: {sequences(machines, math)} steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP projectile records: {dict(replay(machines, math, args.private, args.volume))} pass retail/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
