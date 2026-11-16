#!/usr/bin/env python3
"""Check TRIAL actor orchestration, distance culling and the module loader.

Uses the existing actor-tail records/layout and bounded arithmetic machine.
Physics, module input, dispatch, projection/pose, coordinates and terrain are
supplied leaves. Actual trial distance/square-root instructions run. These are
owned state checks, not module execution, rendering or ordinary play.
"""

import hashlib
import itertools
import json

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read, write
from check_actor_update import (
    ACTOR,
    POSITION,
    ROTATION,
    MODEL,
    TARGET,
    TARGET_POSITION,
    STATS,
    FOOT_RESULT,
    case,
)
from check_geometry import ROOT, Machine, signed
from check_graphics import get, put
from check_trial_engine import TrialMachine, bindings, same

CODE, LOADER, PATH = 0x801A0000, 0x801B0000, 0x801E3000
CONTEXT = (
    "CurrentActor",
    "CurrentActorPosition",
    "CurrentActorMotion",
    "CurrentActorRotation",
    "CurrentActorVelocity",
)
REGIONS = (
    (ACTOR, 360),
    (TARGET, 360),
    (MODEL, 0x800),
    (POSITION, 16),
    (ROTATION, 8),
    (TARGET_POSITION, 16),
    (STATS, 64),
    (FOOT_RESULT, 16),
)
CALLS = (
    "UpdateCurrentActorPhysics",
    "UpdateCurrentActorInput",
    "DispatchCurrentActorState",
    "UpdateModelPart",
    "ProjectModelPoint",
    "PlayMotion",
    "GetModelWorldPoint",
    "GetTerrainHeight",
    "GetHorizontalDistance",
    "GetDirection",
    "LoadFile",
)


class UpdateMachine(Machine):
    call = TrialMachine.call

    def __init__(self, image, symbols, gp, sources=None):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols, self.aliases = symbols, {}
        self.published, self.events, self.feet = [], [], []
        self.row, self.pose = {}, None
        self.sources = sources
        if sources:
            put(self, CODE, sources[0])
            put(self, LOADER, sources[1])
        self.names = {
            symbols[name]: name for name in (*CALLS, "UpdateActor", "LoadModule")
        }
        for address in self.names:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def boundary(self, cpu, address, size, data):
        name = self.names[address]
        if name in ("UpdateActor", "LoadModule"):
            if self.sources:
                cpu.reg_write(
                    mips.UC_MIPS_REG_PC, CODE if name == "UpdateActor" else LOADER
                )
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        result = 0
        if name in CALLS[:3]:
            self.events.append(
                (name, read(self, self.symbols["TerrainAvoidWater"], "<h")[0])
            )
        elif name == "UpdateModelPart":
            self.events.append((name, args[0]))
        elif name == "ProjectModelPoint":
            self.events.append((name, *args[:2]))
            result = 0 if self.row["visible"] else -1
        elif name == "PlayMotion":
            self.events.append((name, *args[:2]))
            self.pose = not bool(args[1])
            if self.row.get("pose_current"):
                write(self, self.symbols["CurrentActor"], "<I", TARGET)
            if "pose_kind" in self.row:
                write(self, ACTOR + 4, "<B", self.row["pose_kind"])
        elif name == "GetModelWorldPoint":
            part = (args[0] - MODEL - 0x5C) // 0x58
            self.feet.append(part)
            self.events.append((name, part, args[1]))
            points = self.row.get("points")
            if points is None:
                result = POSITION
            else:
                result = FOOT_RESULT
                write(self, result, "<4i", *points[len(self.feet) - 1])
        elif name == "GetTerrainHeight":
            self.events.append((name, *(signed(value) for value in args)))
            result = -0x80000000 if signed(args[1]) >= 10 else 0
        elif name == "GetHorizontalDistance":
            self.events.append((name, *args[:2]))
            return
        elif name == "GetDirection":
            self.events.append((name, *(signed(value) for value in args[:3])))
            if "direction" not in self.row:
                return
            result = self.row["direction"]
        elif name == "LoadFile":
            self.events.append(
                (
                    name,
                    args[0],
                    read(self, self.symbols["FixedFileReadBuffer"], "<h")[0],
                    read(self, self.symbols["FileReadBuffer"], "<I")[0],
                )
            )
            result = self.load_result
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(machine, row):
    machine.row, machine.pose = row, None
    machine.events.clear()
    machine.feet.clear()
    for address, size in REGIONS:
        put(machine, address - 8, b"\x69" * 8 + bytes(size) + b"\x96" * 8)
    write(machine, ACTOR, "<I", row["flags"])
    write(machine, ACTOR + 4, "<2B", row["kind"], row["action"] >> 8)
    write(machine, ACTOR + 8, "<h", row["health"])
    write(machine, ACTOR + 0x2C, "<2I", POSITION, ROTATION)
    write(machine, ACTOR + 0x34, "<4h", *row["velocity"], -321)
    write(machine, ACTOR + 0x5C, "<2I", TARGET if row["target"] else 0, MODEL)
    write(machine, ACTOR + 0x78, "<h", row["action"])
    write(machine, ACTOR + 0x114, "<H", row["material"])
    write(machine, POSITION, "<4i", *row["position"], 1234)
    write(machine, ROTATION, "<4h", 234, row["yaw"], -234, 345)
    write(machine, TARGET_POSITION, "<4i", *row["target_position"], 5678)
    write(machine, TARGET, "<I", 0x100000 if row["target_visible"] else 0)
    write(machine, TARGET + 0x2C, "<I", TARGET_POSITION)
    write(machine, TARGET + 0x7C, "<h", -32768 if row["target_dead"] else 0)
    write(machine, MODEL + 0xAE, "<h", row["root_yaw"])
    write(machine, MODEL + 0x106, "<h", row["torso_yaw"])
    write(machine, MODEL + 0x15C, "<3h", *row["head"])
    for name in CONTEXT:
        write(machine, machine.symbols[name], "<I", 0x12345678)
    for name, value in (
        ("PlayerActor", ACTOR if row["player"] else TARGET),
        ("TrackedActor", TARGET if row["tracked"] else 0),
        ("PlayerTravel", row["travel"]),
        ("MissionStats", STATS),
        ("CurrentWaterBottom", row["water"]),
        ("ModelDepthLimit", row.get("depth", 2000)),
    ):
        write(machine, machine.symbols[name], "<I", value & 0xFFFFFFFF)
    write(machine, STATS + 10, "<H", row["effort"])
    write(
        machine,
        machine.symbols["CameraReferenceView"],
        "<8i",
        *row.get("eye", (0, 0, 0)),
        0,
        0,
        0,
        0,
        0,
    )
    for name, value in (
        ("VisibleActorCount", row["draw_count"]),
        ("CurrentMap", row["map"]),
        ("TerrainAvoidWater", row["incoming_water"]),
    ):
        write(machine, machine.symbols[name], "<h", value)
    put(
        machine,
        machine.symbols["VisibleActors"] - 8,
        b"\x69" * 8 + b"\x45" * 160 + b"\x96" * 8,
    )


def run(machines, row):
    results = []
    for machine in machines:
        initialize(machine, row)
        machine.call("UpdateActor", ACTOR)
        regions = REGIONS + ((machine.symbols["VisibleActors"], 160),)
        for address, size in regions:
            if (
                get(machine, address - 8, 8) != b"\x69" * 8
                or get(machine, address + size, 8) != b"\x96" * 8
            ):
                raise ValueError(f"TRIAL actor update changed a guard at {address:#x}")
        results.append(
            (
                tuple(get(machine, address, size) for address, size in regions),
                tuple(
                    read(machine, machine.symbols[name], "<I")[0] for name in CONTEXT
                ),
                read(machine, machine.symbols["VisibleActorCount"], "<h")[0],
                read(machine, machine.symbols["TerrainAvoidWater"], "<h")[0],
                read(machine, machine.symbols["PlayerTravel"], "<i")[0],
                read(machine, machine.symbols["TrackedActor"], "<I")[0],
                tuple(machine.events),
                machine.pose,
                tuple(machine.feet),
            )
        )
    same(results, row)
    return machines[0]


def check_water_order(machines):
    checked = 0
    for (
        suspended,
        player,
        health,
        map_id,
        action,
        material,
        incoming,
    ) in itertools.product(
        (False, True),
        (False, True),
        (0, -1),
        (0, 1, 9, 16, 18),
        (0x600, 0x606),
        (0, 0x200),
        (0, -1),
    ):
        machine = run(
            machines,
            case(
                flags=8 if suspended else 0,
                player=player,
                health=health,
                map=map_id,
                action=action,
                material=material,
                incoming_water=incoming,
            ),
        )
        water = (
            1
            if not player and health and action != 0x606 and not material
            else incoming
        )
        if suspended:
            if machine.events or machine.pose is not None:
                raise ValueError("suspended trial actor updated subsystems")
        elif machine.events[:4] != [
            (CALLS[0], water),
            (CALLS[1], 0),
            (CALLS[2], 0),
            (CALLS[3], MODEL + 4),
        ]:
            raise ValueError(
                "trial water rule or physics/input/control/root order differs"
            )
        expected = (ACTOR,) + (
            (0x12345678,) * 4
            if suspended
            else (POSITION, ACTOR + 0x78, ROTATION, ACTOR + 0x34)
        )
        if (
            tuple(read(machine, machine.symbols[name], "<I")[0] for name in CONTEXT)
            != expected
        ):
            raise ValueError("trial suspended context retention differs")
        checked += 1
    return checked


def check_distance_gate(machines):
    checked = 0
    for kind, x, player, visible, state in itertools.product(
        (0, 1, 0x10, 0x1F, 0x20, 0x70),
        (15, 16, 17, 18, -17, -18),
        (False, True),
        (False, True),
        (1, 7, 9, 10, 11),
    ):
        row = case(
            kind=kind,
            position=[x, 0, 0],
            player=player,
            visible=visible,
            action=state << 8,
            depth=1,
            flags=0x100042,
            health=0,
            draw_count=39,
        )
        machine = run(machines, row)
        selected = (kind & 0xF0) <= 0x10
        # The retail square-root table maps 17 units to 16 at this scale.
        distance = 16 if abs(x) == 17 else abs(x)
        drawn = (player or visible) and not (selected and distance > 16)
        if bool(read(machine, ACTOR, "<I")[0] & 0x100000) != drawn:
            raise ValueError("trial strict distance/category visibility gate differs")
        if read(machine, machine.symbols["VisibleActorCount"], "<h")[0] != 39 + drawn:
            raise ValueError("trial distance rejection changed visible-list insertion")
        if machine.pose != (player or visible or state in (7, 9, 10, 11)):
            raise ValueError("trial distance gate incorrectly skipped the earlier pose")
        names = [event[0] for event in machine.events]
        if ("GetHorizontalDistance" in names) != selected:
            raise ValueError("trial queried distance for the wrong actor category")
        if selected and names.index("PlayMotion") >= names.index(
            "GetHorizontalDistance"
        ):
            raise ValueError("trial distance query moved before pose evaluation")
        checked += 1
    # PlayMotion can mutate the argument actor and current-actor context. The
    # category is read from the former; the distance position comes from the latter.
    for original_kind, live_kind, switched in itertools.product(
        (0, 0x20), (0, 0x20), (False, True)
    ):
        machine = run(
            machines,
            case(
                kind=original_kind,
                pose_kind=live_kind,
                pose_current=switched,
                health=0,
                position=[18, 0, 0],
                target_position=[0, 0, 0],
                depth=1,
                flags=0x100042,
            ),
        )
        events = [
            event for event in machine.events if event[0] == "GetHorizontalDistance"
        ]
        expected = (
            [
                (
                    "GetHorizontalDistance",
                    TARGET_POSITION if switched else POSITION,
                    machine.symbols["CameraReferenceView"],
                )
            ]
            if live_kind == 0
            else []
        )
        if events != expected:
            raise ValueError("trial culling lost live kind/current-actor reads")
        checked += 1
    return checked


def check_feet_travel(machines):
    checked = 0
    points = ((11, 987, 33, 444), (-55, -678, -77, -888))
    for state, kind, material in itertools.product(
        (1, 5, 9), (0x20, 0x1A, 0x70), (0, 0x200, 0x300)
    ):
        machine = run(
            machines,
            case(
                action=state << 8,
                kind=kind,
                material=material,
                water=1234,
                points=points,
            ),
        )
        if machine.feet != (
            [] if kind == 0x70 else [8, 11 if state == 5 or kind == 0x1A else 14]
        ):
            raise ValueError("trial foot-part selection differs")
        if kind != 0x70:
            expected = []
            for x, y, z, _ in points:
                y = 834 if material == 0x200 else y if material == 0x300 else y - 500
                expected.extend((x, y, z, -0x80000000 if y >= 10 else 0))
            if read(machine, ACTOR + 0x120, "<8i") != tuple(expected):
                raise ValueError("trial foot/water/height state differs")
        checked += 1
    for velocity, travel in itertools.product(
        ((0, 0, 0), (0, 1, 0), (3000, 4000, 0), (-32768, 32767, -32768)),
        (1999, 2000, 2001, 0x7FFFFFFF),
    ):
        distance = machines[0].call("SquareRoot0", signed(sum(v * v for v in velocity)))
        total = signed(travel + distance)
        machine = run(
            machines,
            case(
                player=True,
                kind=0,
                position=[18, 0, 0],
                depth=1,
                velocity=velocity,
                travel=travel,
                effort=65535,
            ),
        )
        if (
            read(machine, machine.symbols["PlayerTravel"], "<i")[0],
            read(machine, STATS + 10, "<H")[0],
        ) != (total % 2000 if total > 2000 else total, 0 if total > 2000 else 65535):
            raise ValueError(
                "trial distance rejection suppressed travel/effort updates"
            )
        if read(machine, ACTOR, "<I")[0] & 0x100000:
            raise ValueError(
                "travel fixture did not reach the trial distance rejection"
            )
        checked += 1
    return checked


def check_loader(machines):
    checked = 0
    for previous, result in itertools.product(
        (-1, 0, 1, 32767), (0, 0x800CC2C8, 0x80100000)
    ):
        states = []
        for machine in machines:
            machine.events.clear()
            machine.load_result = result
            write(machine, machine.symbols["FixedFileReadBuffer"], "<h", previous)
            write(machine, machine.symbols["FileReadBuffer"], "<I", 0x12345678)
            actual = machine.call("LoadModule", PATH)
            if actual != signed(result) or machine.events != [
                ("LoadFile", PATH, 1, 0x800CC2C8)
            ]:
                raise ValueError(
                    "trial module destination/fixed-buffer handoff differs"
                )
            states.append(
                (
                    read(machine, machine.symbols["FileReadBuffer"], "<I"),
                    read(machine, machine.symbols["FixedFileReadBuffer"], "<h"),
                )
            )
        same(states, ("module", previous, result))
        checked += 1
    return checked


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before actor-update checks")
    units = {
        unit["source"]: unit
        for unit in json.loads((ROOT / "config/units.json").read_text())["trial.exe"]
    }
    sources = tuple(
        compile_fixture(
            ROOT / source,
            address,
            units[source].get("gp_externs", ()),
            target="trial.exe",
        )
        for source, address in (
            ("src/trial.exe/actor_update.c", CODE),
            ("src/game.exe/file_begin.c", LOADER),
        )
    )
    symbols, gp = bindings(), int(spec["gp"], 0)
    machines = [
        UpdateMachine(original, symbols, gp),
        UpdateMachine(rebuilt, symbols, gp),
        UpdateMachine(original, symbols, gp, sources),
    ]
    counts = {
        "water/order": check_water_order(machines),
        "distance gate": check_distance_gate(machines),
        "feet/travel": check_feet_travel(machines),
        "module handoff": check_loader(machines),
    }
    print(
        f"TRIAL actor update: {sum(counts.values())} owned cases pass retail/rebuilt/independent C; {counts}; returning ABI/guards"
    )


if __name__ == "__main__":
    main()
