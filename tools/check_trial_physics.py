#!/usr/bin/env python3
"""Execute the complete trial physics draft and connected damage/drop paths.

Owned cases supply terrain probes and precomputed contacts. Carried sequences
execute the real terrain height/probe code, collision iterator, physics, damage,
hurt/death and item dispatcher. Poses, motion selection/timing, equipment and
presentation remain supplied. This is CPU integration, not ordinary play.
"""

import hashlib
import itertools
import json

from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read, write
from check_geometry import ROOT, SOURCE_ARENA, short, signed
from check_graphics import get, put
from check_trial_actor_combat import CLIP, TARGET_POSITION
from check_trial_actor_states import pool_state, prepare_pool
from check_trial_damage_ledge import (
    ACTOR,
    MODEL,
    OTHER,
    POSITION,
    DamageLedgeMachine,
    action_state,
    names,
    setup as setup_damage,
    state as state_damage,
)
from check_trial_engine import bindings, independent_sources, same

EXTRA, EXTRA_SIZE = 0x80180000, 0x1000
MAP, NODE = EXTRA + 0x100, EXTRA + 0x200
ENTRY = "UpdateCurrentActorPhysics"
GP_EXTERNS = (
    "CurrentActor",
    "CurrentActorPosition",
    "CurrentActorMotion",
    "CurrentActorRotation",
    "CurrentActorVelocity",
    "CurrentWaterDepth",
    "CurrentWaterSurface",
    "CurrentWaterBottom",
)


class PhysicsMachine(DamageLedgeMachine):
    boundaries = DamageLedgeMachine.boundaries | {"ProbeTerrain": 5}

    def boundary(self, cpu, address, size, data):
        if self.leaf_names[address] != "ProbeTerrain":
            return super().boundary(cpu, address, size, data)
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        args.append(read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<I")[0])
        self.probes.append((*map(signed, args[:3]), short(args[3]), args[4]))
        if "ProbeTerrain" not in self.leaves:
            return
        index = len(self.probes) - 1
        fields = (
            self.rows[index]
            if index < len(self.rows)
            else (0, -signed(args[1]), 0, 0, 0)
        )
        target = args[4] or self.symbols["TerrainDefaultProbe"]
        write(self, target, "<iiHhI", *fields)
        write(self, self.symbols["TerrainMaterial"], "<H", fields[2])
        write(self, self.symbols["TerrainLastNode"], "<I", NODE)
        write(self, self.symbols["TerrainCurrentNode"], "<I", NODE)
        cpu.reg_write(mips.UC_MIPS_REG_V0, target)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machine, **row):
    setup_damage(machine, **(dict(position=(0, 0, 0), velocity=(0, 0, 0)) | row))
    s = machine.symbols
    put(machine, EXTRA - 8, b"\x69" * 8 + bytes(EXTRA_SIZE) + b"\x96" * 8)
    machine.probes, machine.rows = [], row.get("probes", [])
    machine.leaves["ProbeTerrain"] = 0
    machine.leaves["GetTerrainEffect"] = row.get("terrain_effect", -1)
    machine.leaves["GetTerrainHeight"] = row.get("bottom", 1000)
    if "direction" not in row:
        machine.leaves.pop("GetDirection", None)
    machine.leaves["GetModelWorldPoint"] = lambda current, args: POSITION
    write(machine, ACTOR + 0x1C, "<4i", *row.get("previous", (100, -50, 300)), 12345)
    write(machine, ACTOR + 0x80, "<I", 0xFFFFFFFF)
    write(machine, CLIP + 8, "<2h", row.get("forward", 79), row.get("side", -13))
    write(machine, s["TerrainAvoidWater"], "<h", row.get("avoid", 0))
    write(machine, s["TerrainOptions"], "<H", row.get("options", 0))
    put(machine, s["TerrainDefaultProbe"], bytes(16))
    write(
        machine,
        NODE,
        "<8h",
        row.get("ceiling", -100),
        0,
        -10000,
        -10000,
        10000,
        10000,
        0,
        -1,
    )
    put(machine, s["ActorCollisions"], bytes(64 * 48))
    write(machine, MODEL + 0xB2, "<h", 0)
    write(machine, MODEL + 0x10A, "<h", 0)
    write(machine, s["ActorCollisionCount"], "<h", 1)
    write(machine, s["ModelCollisionCursor"], "<h", -1)
    write(machine, s["ActorCollisions"] + 0x1A, "<H", 0x2000)


def state(machine):
    assert get(machine, EXTRA - 8, 8) == b"\x69" * 8
    assert get(machine, EXTRA + EXTRA_SIZE, 8) == b"\x96" * 8
    s = machine.symbols
    return (
        state_damage(machine),
        get(machine, EXTRA, EXTRA_SIZE),
        tuple(machine.probes),
        tuple(
            get(machine, s[name], size)
            for name, size in (
                ("TerrainDefaultProbe", 16),
                ("CurrentTerrain", 4),
                ("TerrainAvoidWater", 2),
                ("TerrainOptions", 2),
            )
        ),
    )


def run(machines, row=None, *, prepare=None, check=None):
    values = []
    for machine in machines:
        setup(machine, **(row or {}))
        if prepare:
            prepare(machine)
        machine.call(ENTRY)
        if check:
            check(machine)
        values.append(state(machine))
    same(values, row)


def check_recovery(machines):
    count = 0
    for blocked, width in itertools.product(range(1, 16), (0, 400, 32768, 65535)):
        dx, dz = read(
            machines[0],
            machines[0].symbols["TerrainEscapeDirections"] + blocked * 4,
            "<2h",
        )

        def verify(machine):
            assert read(machine, POSITION, "<4i") == (
                100 + dx * 16,
                -50,
                300 + dz * 16,
                12345,
            )
            assert len(machine.probes) == 3
            assert machine.probes[2][3] == 200

        run(
            machines,
            dict(
                player=False,
                state=3,
                width=width,
                probes=[
                    (0, 1800, 0, 1, 0),
                    (-2147483648, 0, 0, 1, 0),
                    (0, 1800, 0, blocked, 0),
                ],
            ),
            check=verify,
        )
        count += 1
    for blocked, effect, clearance in itertools.product(
        range(1, 16), (-1, 19), (1800, 20000)
    ):
        dx, dz = read(
            machines[0],
            machines[0].symbols["TerrainEscapeDirections"] + blocked * 4,
            "<2h",
        )

        def prepare(machine):
            write(
                machine,
                machine.symbols["TrialItemCarriers"],
                "<4I",
                ACTOR,
                OTHER,
                ACTOR,
                0,
            )

        def verify(machine):
            skipped = effect == 19
            assert read(machine, POSITION, "<3i")[::2] == (
                (0, 0) if skipped else (dx * 64, dz * 64)
            )
            assert len(machine.probes) == (2 if skipped else 5)
            assert names(machine).count("DropHeldActorItem") == (
                2 if effect == 19 and clearance < 20000 else 0
            )

        run(
            machines,
            dict(
                player=False,
                state=3,
                terrain_effect=effect,
                probes=[
                    (0, 1800, 0, 0, 0),
                    (0, clearance, 0x400, 1, 0),
                    (0, 1800, 0, blocked, 0),
                    (0, 1800, 0, blocked, 0),
                ],
            ),
            prepare=prepare,
            check=verify,
        )
        count += 1
    for action, player, blocked, width in itertools.product(
        (0, 1, 0x100, 0x101, 0x1FF, 0x200, 0x201, 0x204, 0x205),
        (False, True),
        (0, 1, 15),
        (400, 32768, 65535),
    ):
        eligible = player and (action in (0, 0x100) or 0x200 <= action <= 0x204)
        dx, dz = read(
            machines[0],
            machines[0].symbols["TerrainEscapeDirections"] + blocked * 4,
            "<2h",
        )

        def verify(machine):
            assert len(machine.probes) == (3 if eligible else 2)
            if eligible:
                assert machine.probes[-1][1:4:2] == (-490, short(width + 30))
            assert read(machine, POSITION, "<3i")[::2] == (
                (dx * 64, dz * 64) if eligible and blocked else (0, 0)
            )
            assert not read(machine, ACTOR, "<I")[0] & 0x8000

        run(
            machines,
            dict(
                action=action,
                player=player,
                width=width,
                probes=[
                    (0, 1800, 0, 0, 0),
                    (0, 1800, 0, 0, 0),
                    (0, 490, 0, blocked, 0),
                ],
            ),
            check=verify,
        )
        count += 1
    return count


def check_water_and_effects(machines):
    count = 0
    for bottom, height, material, vy in itertools.product(
        (-2147483648, 1000, 1500, 1501, 2000, 2001, 33768, 66537),
        (1800, 1801),
        (0x200, 0x300),
        (-20, 0, 399, 400),
    ):

        def verify(machine):
            depth = read(machine, machine.symbols["CurrentWaterDepth"], "<i")[0]
            if material == 0x300:
                assert depth == 3
            elif height > 1800:
                assert depth == -1
            else:
                value = 0 if bottom == -2147483648 else short(bottom - 1000)
                assert depth == (0 if value <= 500 else 1 if value <= 1000 else 2)

        run(
            machines,
            dict(
                player=False,
                position=(0, 1000, 0),
                velocity=(0, vy, 0),
                bottom=bottom,
                probes=[(1000, 1800, 0, 0, 0), (1000, height, material, 0, 0)],
            ),
            check=verify,
        )
        count += 1
    for effect, life, player, clearance in itertools.product(
        (-1, 0, 18, 19, 65555),
        (-1, 0, 30),
        (False, True),
        (19999, 20000),
    ):
        death = short(effect) == 19 and life != 0 and clearance < 20000

        def verify(machine):
            assert read(machine, ACTOR + 8, "<h")[0] == (0 if death else life)
            assert names(machine).count("RecordActorDefeat") == death
            assert names(machine).count("LoadXaArchive") == (death and player)
            assert names(machine).count("DropHeldActorItem") == 0

        run(
            machines,
            dict(
                player=player,
                health=life,
                terrain_effect=effect,
                probes=[(0, 1800, 0, 0, 0), (1234, clearance, 0x400, 0, 0)],
            ),
            check=verify,
        )
        count += 1
    for clearance, vy in itertools.product(
        (24999, 25000, 25999, 26000), (379, 380, 400)
    ):

        def verify(machine):
            assert read(machine, ACTOR + 8, "<h")[0] == 100
            assert "RecordActorDefeat" not in names(machine)

        run(
            machines,
            dict(
                action=0x702,
                velocity=(0, vy, 0),
                probes=[(0, 1800, 0, 0, 0), (25000, clearance, 0, 0, 0)],
            ),
            check=verify,
        )
        count += 1
    for material, flags, clearance, vy, steps in itertools.product(
        (0, 0x100, 0x300),
        (0, 4),
        (1799, 1800, 1801),
        (-32768, -1, 0, 399, 400, 32767),
        (0, 0x80000001),
    ):
        run(
            machines,
            dict(
                player=False,
                flags=flags,
                velocity=(31, vy, -47),
                probes=[(0, 1800, 0, 0, 0), (0, clearance, material, 0, steps)],
            ),
        )
        count += 1
    return count


def contacts(machine, rows):
    s = machine.symbols
    collision = s["ActorCollisions"]
    write(machine, collision, "<I4i", MODEL + 0x5C, 0, 0, 0, len(rows))
    write(machine, collision + 0x28, "<Q", (1 << (len(rows) + 1)) - 2)
    write(machine, s["ActorCollisionCount"], "<h", len(rows) + 1)
    for i, row in enumerate(rows, 1):
        at = collision + i * 48
        write(machine, at + 4, "<4i", *row.get("position", (0, 0, 0)), 1)
        write(
            machine,
            at + 0x1A,
            "<H3h",
            row["flags"],
            *row.get("size", (1000, 1000, 1000)),
        )
        write(machine, at + 0x24, "<I", OTHER if row["flags"] & 0x2000 else 0)
        if row["flags"] & 0x2000:
            write(machine, OTHER + 0x78, "<h", row.get("action", 0x100))
            write(
                machine,
                TARGET_POSITION,
                "<3i",
                *row.get("other_position", (0, 0, -1000)),
            )


def check_contacts(machines):
    count = 0
    for flags, hit in (
        ([0x4000, 0x5000], 1),
        ([0x5000, 0x4000], 2),
        ([0x4000, 0x4000, 0x5000], 2),
        ([0x200], 255),
    ):
        for life in (-1, 0, 100):

            def prepare(machine):
                contacts(machine, [dict(flags=value) for value in flags])

            def verify(machine):
                assert read(machine, ACTOR + 6, "<B")[0] == (255 if life < 0 else hit)

            run(
                machines, dict(health=life, player=False), prepare=prepare, check=verify
            )
            count += 1
    landing = dict(flags=0, position=(0, 500, 0))
    side = dict(flags=0, position=(1000, 0, 1000), size=(10, 10, 10))
    for rows, expected in (
        ([side], (0, 0, 0)),
        ([landing, side], (-56, -300, -56)),
        ([landing, side | dict(flags=0x200)], (0, -300, 0)),
    ):

        def prepare(machine):
            contacts(machine, rows)

        def verify(machine):
            assert read(machine, POSITION, "<3i") == expected

        run(machines, dict(player=False, width=450), prepare=prepare, check=verify)
        count += 1
    for width, turn, life, yaw in itertools.product(
        (32768, 65529, 0, 7, 451, 32767),
        (-32768, -1, 0, 32767),
        (0, 3, 5, 32767),
        (0, 2048),
    ):

        def prepare(machine):
            contacts(
                machine,
                [
                    landing,
                    dict(flags=0x2000, position=(-500, 0, 500), action=0xA21),
                    side,
                ],
            )

        run(
            machines,
            dict(player=False, width=width, turn=turn, health=life, yaw=yaw),
            prepare=prepare,
        )
        count += 1
    for kind, action, frame, clearance, depth in itertools.product(
        (0, 0x71, 0x75, 0xE5),
        (0x100, 0x600, 0x804, 0xB09),
        (5, 6),
        (1800, 32768),
        (0, 1, 900, 901),
    ):

        def prepare(machine):
            contacts(machine, [landing | dict(position=(0, depth, 0)), side])

        run(
            machines,
            dict(player=False, kind=kind, action=action, frame=frame, height=clearance),
            prepare=prepare,
        )
        count += 1
    return count


def flat_map(machine, material=0):
    s = machine.symbols
    write(machine, MAP, "<I6h", 0, -10000, -10000, 1, 1, 20000, 1)
    write(machine, MAP + 16, "<6hI", -32768, 32767, 1, 0, 0, 0, NODE)
    write(machine, NODE, "<8h", 0, 0, -10000, -10000, 10000, 10000, material, -1)
    write(machine, s["CurrentTerrain"], "<I", MAP)
    for name in ("TerrainCurrentNode", "TerrainLastNode"):
        write(machine, s[name], "<I", 0)
    machine.leaves.pop("ProbeTerrain", None)
    machine.leaves.pop("GetTerrainHeight", None)


def check_carried_physics(machines):
    ticks = 0
    for material, y, vy in ((0, -3000, 0), (0x300, 0, 20)):
        for machine in machines:
            setup(
                machine,
                player=False,
                action=0x702,
                position=(0, y, 0),
                velocity=(0, vy, 0),
            )
            flat_map(machine, material)
        for tick in range(48):
            values = []
            for machine in machines:
                machine.events.clear()
                machine.probes.clear()
                machine.call(ENTRY)
                values.append(state(machine))
            same(values, ("real terrain carried physics", material, tick))
            ticks += 1
        for machine in machines:
            assert read(machine, ACTOR + 0x36, "<h")[0] == 0
            assert read(machine, POSITION + 4, "<i")[0] == (
                0 if material == 0 else -1800
            )
    drawings = 0
    for machine in machines:
        setup(machine, player=False, health=30, forward=0, side=0)
        # The supplied motion timeline and its authored duration must agree:
        # hurt derives the launch arc from this duration's half-time.
        write(machine, CLIP + 2, "<h", 8)
        flat_map(machine)
        prepare_pool(machine)
        contacts(machine, [dict(flags=0x5007, position=(0, 0, -1000))])
        write(
            machine,
            machine.symbols["TrialItemCarriers"],
            "<4I",
            ACTOR,
            ACTOR,
            ACTOR,
            ACTOR,
        )
        machine.leaves.pop("ControlCurrentActorDeath")

        def motion(current, args):
            write(current, args[0], "<3h", short(args[1]), 0, 0)
            return 7

        machine.leaves["UpdateMotion"] = motion
        machine.call(ENTRY)
        assert read(machine, ACTOR + 6, "<B")[0] == 1
        machine.call("ControlCurrentActorDamage")
        assert read(machine, ACTOR + 8, "<h")[0] == 0
        assert action_state(machine) == (0xA21, 0)
        # The next frame's supplied contacts are empty; collision generation is
        # a boundary here, while the iterator and all responses execute normally.
        write(machine, machine.symbols["ActorCollisions"] + 0x28, "<Q", 0)
    same([(state(m), pool_state(m)) for m in machines], "physics to lethal damage")
    for tick in range(64):
        values = []
        for machine in machines:
            machine.events.clear()
            machine.probes.clear()
            frame, loops = read(machine, ACTOR + 0x7A, "<2h")
            if loops != -32768:
                frame += 1
                if frame >= 8:
                    frame, loops = 0, short(loops + 1)
                write(machine, ACTOR + 0x7A, "<2h", frame, loops)
            machine.call(ENTRY)
            machine.call("UpdatePadHistory", ACTOR + 0xF0, 0)
            put(machine, 0x801FE000, b"\x39" * 0x1000)
            machine.call("DispatchCurrentActorState")
            machine.call("UpdateItems")
            if machine is machines[0]:
                drawings += names(machine).count("DrawItem")
            assert read(machine, machine.symbols["TrialItemCarriers"], "<4I") == (
                0,
                0,
                0,
                0,
            )
            values.append((state(machine), pool_state(machine)))
        same(values, ("carried physics/damage/hurt/death/items", tick))
    for machine in machines:
        assert read(machine, ACTOR + 5, "<B")[0] == 11
        assert read(machine, ACTOR + 0x7C, "<h")[0] == -32768
        assert (
            read(machine, machine.symbols["ItemFreeCursor"], "<I")[0]
            == machine.symbols["ItemFreeSlots"] + 16
        )
        first = read(machine, machine.symbols["ItemStorage"], "<I")[0]
        for index in range(4):
            assert read(machine, first + index * 148 + 2, "<h")[0] == 24
    return dict(
        terrain_ticks=ticks,
        combat_physics_ticks=65,
        actor_ticks=64,
        item_ticks=64,
        drops=4,
        drawings=drawings,
    )


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact trial build before physics checks")
    symbols, gp = bindings(), int(spec["gp"], 0)
    sources = independent_sources(symbols)
    for i, (file, entry, imports, table) in enumerate(
        (
            ("actor_physics", ENTRY, GP_EXTERNS, False),
            (
                "actor_hurt",
                "ControlCurrentActorHurt",
                ("CurrentAction", "CurrentActionSpeed", "CurrentInput"),
                True,
            ),
        )
    ):
        address = SOURCE_ARENA + 0xC0000 + i * 0x10000
        if any(first <= address < first + len(code) for first, code, _ in sources):
            raise ValueError("physics draft overlaps independent source")
        code = compile_fixture(
            ROOT / f"nonmatching/trial.exe/{file}.c",
            address,
            imports,
            address + 0x8000 if table else None,
            target="trial.exe",
        )
        sources.append((address, code, [(symbols[entry], 0)]))
    machines = [
        PhysicsMachine(original, symbols, gp),
        PhysicsMachine(rebuilt, symbols, gp),
        PhysicsMachine(original, symbols, gp, sources),
    ]
    for label, check in (
        ("recovery/low probe", check_recovery),
        ("water/effects/falling", check_water_and_effects),
        ("ordered contacts", check_contacts),
    ):
        print(
            f"Trial physics {label}: {check(machines)} cases pass retail/rebuilt/independent C draft; buffers/ABI",
            flush=True,
        )
    print(f"Carried trial physics: {check_carried_physics(machines)} pass", flush=True)


if __name__ == "__main__":
    main()
