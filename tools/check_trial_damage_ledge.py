#!/usr/bin/env python3
"""Check trial damage, ledge entry and their carried controller handoffs.

Retail, rebuilt and independently linked C execute damage, contacts, arithmetic,
RNG, root commitment, action wrappers, revival entries and ledge selection.
Terrain samples, poses, motion selection/timing and presentation are supplied.
The carried damage/hurt/death/drop and ledge/trap checks are CPU integration
evidence, not ordinary play or physical navigation/rendering validation.
"""

import hashlib
import itertools
import json

from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read, write
from check_geometry import ROOT, SOURCE_ARENA, short
from check_graphics import get, put
from check_trial_actor_combat import (
    ACTOR,
    ATTACKS,
    AUX,
    MODEL,
    OTHER,
    POSITION,
    ROTATION,
    CombatMachine,
    action_state,
    names,
    setup as setup_combat,
    state as state_combat,
)
from check_trial_actor_states import pool_state, prepare_pool
from check_trial_engine import bindings, independent_sources, same

SAVE = 0x80010000
ROWS = AUX + 0x3000
NODES = AUX + 0x3200
MISSING = -2147483648
REAL_LEAVES = ("ResurrectActor", "SpawnActorHealing")


class DamageLedgeMachine(CombatMachine):
    boundaries = CombatMachine.boundaries | {
        "SpawnActorBurn": 2,
        "ResurrectActor": 2,
        "PlayMotion": 2,
        "TraceTerrainRay": 3,
    }

    def boundary(self, cpu, address, size, data):
        name = self.leaf_names[address]
        if name == "TraceTerrainRay":
            raise AssertionError("trial damage unexpectedly traced campaign terrain")
        if name in REAL_LEAVES and name not in self.leaves:
            args = tuple(
                cpu.reg_read(mips.UC_MIPS_REG_A0 + i)
                for i in range(self.boundaries[name])
            )
            self.events.append((name, args, action_state(self)))
            return
        if name == "GetTerrainEffect":
            probe = read(self, cpu.reg_read(mips.UC_MIPS_REG_A0), "<iiHhI")
            if name not in self.leaves:
                self.events.append((name, (probe,), action_state(self)))
                return
            super().boundary(cpu, address, size, data)
            self.events[-1] = (name, (probe,), self.events[-1][2])
            return
        super().boundary(cpu, address, size, data)


def setup(machine, **row):
    setup_combat(
        machine,
        **(dict(action=0x100, health=100, flags=0x40, yaw=0, direction=0) | row),
    )
    s = machine.symbols
    machine.leaves.update(SpawnActorBurn=0, PlayMotion=0, TraceTerrainRay=0)
    for name in REAL_LEAVES:
        machine.leaves.pop(name, None)
    write(machine, SAVE + 8, "<H", row.get("drain", 0))
    write(machine, SAVE + 0x7BE, "<B", row.get("armor", 0))
    write(machine, ACTOR + 6, "<B", 2)
    write(machine, ACTOR + 0x164, "<B", row.get("revivals", 0))
    write(machine, OTHER + 5, "<B", row.get("attacker_state", 9))
    write(machine, OTHER + 0x18, "<B", 0)
    write(machine, ATTACKS + 2, "<B", row.get("power", 15))
    write(machine, MODEL + 0xAE, "<h", row.get("root_yaw", 0))
    if not row.get("player", True):
        write(
            machine, s["PlayerActor"], "<I", OTHER if row.get("attacker_player") else 0
        )
    collision = s["ActorCollisions"]
    for index, position in enumerate(((10, -500, -20), (30, -500, 10), (20, -600, 30))):
        write(machine, collision + index * 48 + 4, "<4i", *position, 1)
        write(machine, collision + index * 48 + 0x1A, "<H", 0x2000)
    write(
        machine,
        collision + 96 + 0x1A,
        "<H",
        0x2000 if row.get("melee") else 0x1000 | row.get("object", 4),
    )
    write(
        machine,
        collision + 96 + 0x24,
        "<I",
        ACTOR if row.get("self_hit") else OTHER if row.get("owner", True) else 0,
    )
    machine.samples_used = 0
    for name, fmt, value in (
        ("TerrainEffectsDisabled", "<h", 0),
        ("MapObjectActionCount", "<h", 1),
        ("MapObjectActions", "<I", ROWS),
        ("TerrainMaterial", "<H", 0),
        ("TerrainLastNode", "<I", 0),
        ("TerrainNodeIndex", "<i", 0),
    ):
        write(machine, s[name], fmt, value)


def state(machine):
    s = machine.symbols
    return (
        state_combat(machine),
        get(machine, SAVE + 8, 2),
        get(machine, SAVE + 0x7BE, 1),
        tuple(
            get(machine, s[name], size)
            for name, size in (
                ("TerrainMaterial", 2),
                ("TerrainLastNode", 4),
                ("TerrainNodeIndex", 4),
                ("TerrainEffectsDisabled", 2),
                ("MapObjectActions", 4),
                ("MapObjectActionCount", 2),
            )
        ),
        machine.samples_used,
    )


def run(machines, entry, row=None, *, prepare=None, check=None):
    states = []
    for machine in machines:
        setup(machine, **(row or {}))
        if prepare:
            prepare(machine)
        put(machine, 0x801FE000, b"\x39" * 0x1000)
        result = machine.call(entry)
        if check:
            check(machine, result)
        states.append(
            (result if entry == "ControlCurrentActorLedge" else None, state(machine))
        )
    same(states, (entry, row))


def health(machine):
    return read(machine, ACTOR + 8, "<h")[0]


def check_damage_gates(machines):
    count = 0
    for action, life, player, enabled in itertools.product(
        (0x100, 0xA22, 0xA23, 0xA25, 0xA26, 0xA27),
        (-32768, 0, 100, 32767),
        (False, True),
        (False, True),
    ):
        blocked = (
            life <= 0
            or life == 32767
            or 0xA23 <= action < 0xA26
            or action == 0xA26
            and player
            or player
            and not enabled
        )

        def verify(machine, result):
            if blocked:
                assert health(machine) == life
                assert not machine.events
                assert action_state(machine) == (action, 0)

        run(
            machines,
            "ControlCurrentActorDamage",
            dict(
                action=action,
                health=life,
                player=player,
                enabled=enabled,
            ),
            check=verify,
        )
        count += 1
    for kind, player_hit in itertools.product(range(256), (False, True)):

        def verify(machine, result):
            if kind == 0x11 and player_hit:
                assert health(machine) == 100
                assert (
                    read(machine, machine.symbols["DamageFocusActor"], "<I")[0] == ACTOR
                )
                assert not names(machine)
                assert (
                    not read(machine, machine.symbols["ActorCollisions"] + 122, "<H")[0]
                    & 0x8000
                )

        run(
            machines,
            "ControlCurrentActorDamage",
            dict(
                melee=True,
                kind=kind,
                player=False,
                attacker_player=player_hit,
                motion_reply=-1,
                difficulty=3,
            ),
            check=verify,
        )
        count += 1
    return count


def check_objects(machines):
    count = 0
    for item, player, skill, flags in itertools.product(
        range(64),
        (False, True),
        (0, 7),
        (0x40, 0x100040),
    ):
        run(
            machines,
            "ControlCurrentActorDamage",
            dict(
                object=item,
                player=player,
                skill=skill,
                flags=flags,
                owner=False,
            ),
        )
        count += 1
    for item, expected in (
        (4, 15),
        (5, 3),
        (6, 30),
        (7, 35),
        (9, 25),
        (22, 5),
        (24, 10),
        (29, 20),
    ):
        for map_id in (0, 1, 12, 19, 23):

            def verify(machine, result):
                assert health(machine) == 100 - expected
                assert get(machine, ACTOR + 0x150, 20) == bytes([255]) * 20
                assert "PlayActorSound" not in names(machine)
                assert names(machine).count("SpawnHitBlood") == (0 if item == 5 else 2)

            run(
                machines,
                "ControlCurrentActorDamage",
                dict(
                    object=item,
                    map=map_id,
                    stock=255,
                    kind=0x11,
                    position=(-24000, -2345, -29000),
                ),
                check=verify,
            )
            count += 1
    for action, frame, duration in itertools.product(
        (0x809, 0x536, 0x80B),
        (0, 19, 20, 21),
        (0, 30, -30),
    ):

        def verify(machine, result):
            assert names(machine).count("HideHeldActorItem") == 1
            assert names(machine).count("DropHeldActorItem") == (
                action == 0x809 and frame < int(duration * 2 / 3)
            )

        run(
            machines,
            "ControlCurrentActorDamage",
            dict(
                action=action,
                frame=frame,
                duration=duration,
            ),
            check=verify,
        )
        count += 1
    return count


def truncdiv(value, divisor):
    return (1 if value >= 0 else -1) * (abs(value) // divisor)


def check_melee(machines):
    count = 0
    for kind, power, skill, role, difficulty in itertools.product(
        (0, 0x11, 0x21),
        (0, 1, 3, 20, 21, 85, 255),
        (-32768, -1, 0, 4, 7, 32767),
        ("victim", "attacker", "neither"),
        (0, 3),
    ):
        damage = power
        if difficulty != 3:
            remainder = skill - truncdiv(skill, 5) * 5
            damage -= truncdiv(power * remainder, 10)
        if role == "neither":
            damage = truncdiv(damage, 3)
        if kind == 0x11:
            damage *= 3
        expected = 2000 if kind == 0x11 and role == "attacker" else 2000 - damage

        def verify(machine, result):
            assert health(machine) == expected, (
                kind,
                power,
                skill,
                role,
                difficulty,
                health(machine),
                expected,
            )

        run(
            machines,
            "ControlCurrentActorDamage",
            dict(
                melee=True,
                kind=kind,
                power=power,
                skill=skill,
                health=2000,
                player=role == "victim",
                attacker_player=role == "attacker",
                difficulty=difficulty,
                motion_reply=-1,
            ),
            check=verify,
        )
        count += 1
    for armor, power, map_id in itertools.product(
        (0, 2, 255), (1, 15, 20, 21, 255), (0, 1, 2, 12)
    ):

        def verify(machine, result):
            assert health(machine) == 1000 - (power // 3 if armor & 2 else power)

        run(
            machines,
            "ControlCurrentActorDamage",
            dict(
                melee=True,
                health=1000,
                armor=armor,
                power=power,
                map=map_id,
                difficulty=3,
            ),
            check=verify,
        )
        count += 1
    for angle, player, reply in itertools.product(
        (-32768, -1793, -1280, -1279, -768, -767, 0, 767, 768, 1279, 1280, 1793, 32767),
        (False, True),
        (-1, 7),
    ):

        def verify(machine, result):
            # Seed one's first NPC draw does not cancel the requested guard.
            guarded = abs(angle) < (1280 if player else 768) and reply >= 0
            assert (action_state(machine)[0] == 0x916) == guarded
            assert health(machine) == (100 if guarded else 85 if player else 95)

        run(
            machines,
            "ControlCurrentActorDamage",
            dict(
                melee=True,
                action=0x100,
                request=0x916,
                direction=angle,
                player=player,
                motion_reply=reply,
                seed=1,
                difficulty=3,
            ),
            check=verify,
        )
        count += 1
    return count


def check_revive_and_death(machines):
    count = 0
    for item, water, player in itertools.product((4, 7), (-1, 0, 500), (False, True)):

        def verify(machine, result):
            assert health(machine) == (0 if water == -1 else 123)
            assert read(machine, ACTOR + 0x164, "<B")[0] == 1
            assert names(machine).count("RecordActorDefeat") == 1
            assert names(machine).count("ResurrectActor") == (water == -1)
            assert names(machine).count("SpawnActorHealing") == (water != -1)
            assert not {"LoadXaArchive", "SpawnHitBlood"}.intersection(names(machine))

        run(
            machines,
            "ControlCurrentActorDamage",
            dict(
                object=item,
                health=1,
                maximum=123,
                revivals=2,
                water=water,
                player=player,
            ),
            check=verify,
        )
        count += 1
    for kind, item, map_id in itertools.product(
        (0, 1, 2, 0x11, 0x75), (4, 7, 8), (0, 12)
    ):

        def verify(machine, result):
            dead = health(machine) == 0
            assert names(machine).count("LoadXaArchive") == dead
            tracks = [
                args[0] for name, args, _ in machine.events if name == "PlayXaTrack"
            ]
            assert tracks == ([kind * 2 + 14] if dead else [])

        run(
            machines,
            "ControlCurrentActorDamage",
            dict(
                kind=kind,
                object=item,
                health=1,
                map=map_id,
            ),
            check=verify,
        )
        count += 1
    for action, flags, frame, motion_action in itertools.product(
        (0x100, 0xA12, 0xA13, 0x70C),
        (0, 0x40, 0x800),
        (0, 3, 4),
        (0x510, 0x520),
    ):
        for item in (5, 8, 10, 14, 18, 28):

            def prepare(machine):
                write(machine, ACTOR + 0x78, "<h", motion_action)

            run(
                machines,
                "ControlCurrentActorDamage",
                dict(
                    action=action,
                    flags=flags,
                    frame=frame,
                    object=item,
                    state=5 if action == 0x100 else action >> 8,
                ),
                prepare=prepare,
            )
            count += 1
    return count


def samples(machine, rows):
    def height(current, args):
        index = current.samples_used
        if index >= len(rows):
            raise AssertionError(("extra ledge sample", index, args))
        current.samples_used += 1
        floor, material, node = rows[index]
        s = current.symbols
        write(
            current,
            s["TerrainLastNode"],
            "<I",
            read(current, s["TerrainCurrentNode"], "<I")[0],
        )
        node_address = NODES + index * 16
        write(current, s["TerrainCurrentNode"], "<I", node_address if node else 0)
        write(current, s["TerrainMaterial"], "<H", material)
        write(
            current,
            node_address,
            "<8h",
            0,
            0,
            -1000,
            -1000,
            1000,
            1000,
            short(material),
            -1,
        )
        write(current, s["TerrainNodeIndex"], "<i", index)
        return floor

    machine.leaves.pop("ControlCurrentActorLedge", None)
    machine.leaves["GetTerrainHeight"] = height


def check_ledge_fans(machines):
    count = 0
    for category, origin, destination, orientation, yaw in itertools.product(
        range(16),
        range(4),
        range(4),
        range(4),
        (0, 1024),
    ):
        material = category * 256 + destination * 4096 + orientation * 16384
        table = get(machines[0], machines[0].symbols["TerrainLedgeTransitions"], 16)
        allowed = category in (0, 4) and not table[origin * 4 + destination]
        allowed &= not (
            orientation == 2 and yaw == 0 or orientation == 3 and yaw == 1024
        )

        def prepare(machine):
            samples(
                machine,
                [(100, 0, False)]
                + [(-2000, material, True)] * 3
                + [(-2000, 0, False), (-2001, 0, False)],
            )

        def verify(machine, result):
            assert result == int(allowed), (
                category,
                origin,
                destination,
                orientation,
                yaw,
                result,
            )
            assert machine.samples_used == (6 if allowed else 4)
            assert action_state(machine)[0] == (0x400 if allowed else 0x100)

        run(
            machines,
            "ControlCurrentActorLedge",
            dict(
                position=(0, 0, 0),
                yaw=yaw,
                material=origin * 4096,
            ),
            prepare=prepare,
            check=verify,
        )
        count += 1
    for yaw, width, step, far in itertools.product(
        (0, 511, 512, 1535, 1536, 32767, -32768),
        (0, 3, 400, 32768, 65535),
        (0, 5, 14),
        (MISSING, -2001, -2000, -1999),
    ):

        def prepare(machine):
            samples(
                machine,
                [(100, 0, False)]
                + [(-2000, 0, False)] * 3
                + [(100, 0, False)] * step
                + [(-2000, 0, False), (far, 0, False)],
            )

        def verify(machine, result):
            allowed = far != MISSING and far <= -2000
            assert result == int(allowed)
            assert machine.samples_used == step + 6
            if allowed:
                assert read(machine, ROTATION + 2, "<h")[0] == (yaw + 512) & 0xC00
                assert read(machine, POSITION + 4, "<i")[0] == -200

        run(
            machines,
            "ControlCurrentActorLedge",
            dict(
                position=(0, 0, 0),
                yaw=yaw,
                width=width,
            ),
            prepare=prepare,
            check=verify,
        )
        count += 1
    return count


def check_existing_hangs(machines):
    count = 0
    for effect, floor, material, height in itertools.product(
        (-32768, -1, 0, 19, 32767, 65535),
        (MISSING, -2401, -2400, -2000, -1600, -1599),
        (0, 0x200, 0x400),
        (1599, 1600, 1800),
    ):
        reach = 1800 if height < 1600 else 2000
        allowed = (
            floor != MISSING and abs(floor + reach) <= 400 and material in (0, 0x400)
        )

        def prepare(machine):
            samples(machine, [(100, 0, False), (floor, material, False)])
            machine.leaves["GetTerrainEffect"] = effect

        def verify(machine, result):
            assert result == ((2 if short(effect) >= 0 else 1) if allowed else 0)
            calls = [
                args for name, args, _ in machine.events if name == "GetTerrainEffect"
            ]
            assert calls == (
                [] if floor == MISSING else [((0, height, material, 0, 0),)]
            )
            assert read(machine, POSITION + 4, "<i")[0] == (
                floor + height if allowed else 0
            )
            assert action_state(machine) == (0x400, 0)

        run(
            machines,
            "ControlCurrentActorLedge",
            dict(
                action=0x400,
                position=(0, 0, 0),
                height=height,
            ),
            prepare=prepare,
            check=verify,
        )
        count += 1
    return count


def check_ledge_traps(machines):
    count = 0
    for kind, floor in itertools.product((12, 13, 19), (-2401, -2000)):
        for machine in machines:
            setup(machine, action=0x400, position=(0, 0, 0), camera_actor=True)
            samples(machine, [(100, 0, False), (floor, 0x400, False)] * 3)
            machine.leaves.pop("GetTerrainEffect")
            write(machine, ROWS + 88, "<4i", 1000, 0, 1000, 64)
            write(machine, ROWS + 104, "<4h", kind, 0, 0, -123)
        for tick in range(3):
            values = []
            for machine in machines:
                # Restore the caller's Y; retain the trap's state across checks.
                write(machine, POSITION + 4, "<i", 0)
                machine.events.clear()
                result = machine.call("ControlCurrentActorLedge")
                expected = 0 if floor == -2401 else 2 if kind == 19 or tick == 0 else 1
                assert result == expected
                assert names(machine).count("SpawnArrow") == (kind != 19 and tick == 0)
                assert read(machine, ROWS + 108, "<H")[0] == (
                    0 if kind == 19 else 0x8000
                )
                values.append((result, state(machine)))
            same(
                values, ("ledge trap activation before eligibility", kind, floor, tick)
            )
            count += 1
    return count


def check_carried_damage(machines):
    drawings = 0
    for machine in machines:
        setup(machine, object=7, health=30, player=False, ground=1700)
        prepare_pool(machine)
        machine.leaves.pop("ControlCurrentActorDeath")
        write(
            machine,
            machine.symbols["TrialItemCarriers"],
            "<4I",
            ACTOR,
            ACTOR,
            ACTOR,
            ACTOR,
        )

        def motion(current, args):
            write(current, args[0], "<3h", short(args[1]), 0, 0)
            return 7

        machine.leaves["UpdateMotion"] = motion
        machine.call("ControlCurrentActorDamage")
        assert health(machine) == 0
        assert action_state(machine) == (0xA21, 0)
    same(
        [(state(machine), pool_state(machine)) for machine in machines],
        "damage handoff",
    )
    for tick in range(64):
        values = []
        for machine in machines:
            machine.events.clear()
            frame, loops = read(machine, ACTOR + 0x7A, "<2h")
            if loops != -32768:
                frame += 1
                if frame >= 8:
                    frame, loops = 0, short(loops + 1)
                write(machine, ACTOR + 0x7A, "<2h", frame, loops)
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
            assert (
                read(machine, machine.symbols["ItemFreeCursor"], "<I")[0]
                == machine.symbols["ItemFreeSlots"] + 16
            )
            values.append((state(machine), pool_state(machine)))
        same(values, ("damage/hurt/death/pickup dispatch", tick))
    for machine in machines:
        assert read(machine, ACTOR + 5, "<B")[0] == 11
        assert read(machine, ACTOR + 0x7C, "<h")[0] == -32768
        first = read(machine, machine.symbols["ItemStorage"], "<I")[0]
        kinds = read(machine, machine.symbols["TrialCarrierItemKinds"], "<4h")
        for index, kind in enumerate(kinds):
            assert read(machine, first + index * 148, "<2h") == (kind, 24)
    return dict(actor_ticks=64, item_ticks=64, drops=4, drawings=drawings)


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before damage/ledge checks")
    symbols, gp = bindings(), int(spec["gp"], 0)
    sources = independent_sources(symbols)
    address = SOURCE_ARENA + 0xC0000
    if any(first <= address < first + len(code) for first, code, _ in sources):
        raise ValueError("hurt draft overlaps independent source")
    code = compile_fixture(
        ROOT / "nonmatching/trial.exe/actor_hurt.c",
        address,
        ["CurrentAction", "CurrentActionSpeed", "CurrentInput"],
        address + 0x8000,
        target="trial.exe",
    )
    sources.append((address, code, [(symbols["ControlCurrentActorHurt"], 0)]))
    machines = [
        DamageLedgeMachine(original, symbols, gp),
        DamageLedgeMachine(rebuilt, symbols, gp),
        DamageLedgeMachine(original, symbols, gp, sources),
    ]
    for label, check in (
        ("damage gates", check_damage_gates),
        ("object damage", check_objects),
        ("melee scaling/guards", check_melee),
        ("revival/death/status", check_revive_and_death),
        ("ledge fans/search", check_ledge_fans),
        ("existing hangs", check_existing_hangs),
        ("actual ledge traps", check_ledge_traps),
    ):
        print(
            f"Trial {label}: {check(machines)} cases pass retail/rebuilt/independent C; guards/returning ABI",
            flush=True,
        )
    print(
        f"Carried damage/hurt/death/items: {check_carried_damage(machines)} pass",
        flush=True,
    )


if __name__ == "__main__":
    main()
