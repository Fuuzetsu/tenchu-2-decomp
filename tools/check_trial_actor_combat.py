#!/usr/bin/env python3
"""Execute complete trial attack-entry, attack and hurt drafts through return.

Retail, rebuilt and independent C run real arithmetic, RNG, action wrappers,
collision iteration and carrier clearing. Motion selection, posed coordinates,
equipment, projectile/effect creation and presentation are supplied boundaries.
Carried dispatch/drop checks are CPU integration evidence, not ordinary play.
"""

import hashlib
import itertools
import json

from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import read, write
from check_geometry import ROOT, SOURCE_ARENA, short, signed
from check_graphics import get, put
from check_trial_actor_controls import action_state, names, next_random
from check_trial_actor_states import (
    ACTOR,
    CLIP,
    MODEL,
    OTHER,
    POSITION,
    RESOURCE,
    ROTATION,
    StateMachine,
    pool_state,
    prepare_pool,
    setup as setup_states,
    state as state_states,
)
from check_trial_actors import STATS
from check_trial_engine import bindings, independent_sources, same

AUX, AUX_SIZE = 0x80170000, 0x4000
TARGET_POSITION, TARGET_ROTATION = AUX, AUX + 0x20
TARGET_MODEL, TARGET_CLIP = AUX + 0x100, AUX + 0x500
REGISTRY, EVENTS = AUX + 0x600, AUX + 0x800
ATTACKS, WEAPONS, TRAILS = AUX + 0x1000, AUX + 0x2500, AUX + 0x2800
ENTRIES = {
    "start": "StartCurrentActorAttack",
    "attack": "ControlCurrentActorAttack",
    "hurt": "ControlCurrentActorHurt",
}
EXTRA_LEAVES = {
    "SetActorWeapon": 2,
    "AlertActorDamage": 0,
    "ControlCurrentActorDeath": 0,
    "RecoverCurrentActor": 0,
    "GetDirection": 3,
    "FireActorGun": 3,
    "SpawnArrow": 2,
    "ThrowActorKunai": 2,
    "DrawScreenBlend": 4,
    "SpawnHitSparks": 2,
    "CreateWeaponTrail": 0,
    "UpdateWeaponTrail": 2,
}
# Compare values consumed at the boundary, not the address of a local VECTOR
# in the nonmatching attack draft's different stack frame. Arrow also reads pad.
VECTOR_ARGUMENTS = {
    "FireActorGun": ((2, "<3i"),),
    "ThrowActorKunai": ((1, "<3i"),),
    "SpawnArrow": ((0, "<4i"), (1, "<4i")),
    "SpawnHitSparks": ((0, "<3i"),),
    "SpawnHitBlood": ((0, "<3i"),),
    "SpawnWaterSplash": ((0, "<3i"),),
}


class CombatMachine(StateMachine):
    boundaries = StateMachine.boundaries | EXTRA_LEAVES

    def boundary(self, cpu, address, size, data):
        name = self.leaf_names[address]
        if name not in self.leaves:
            return
        vectors = {
            index: read(self, cpu.reg_read(mips.UC_MIPS_REG_A0 + index), fmt)
            for index, fmt in VECTOR_ARGUMENTS.get(name, ())
        }
        super().boundary(cpu, address, size, data)
        if vectors:
            name, args, state = self.events[-1]
            self.events[-1] = (
                name,
                tuple(vectors.get(index, arg) for index, arg in enumerate(args)),
                state,
            )


def setup(machine, **row):
    setup_states(machine, **(dict(action=0x900, flags=0x40) | row))
    s = machine.symbols
    put(machine, AUX - 8, b"\x69" * 8 + bytes(AUX_SIZE) + b"\x96" * 8)
    machine.leaves.update(dict.fromkeys(EXTRA_LEAVES, 0))
    for name in ("StartCurrentActorAttack", "GetDirection", "RecoverCurrentActor"):
        machine.leaves.pop(name, None)
    if "direction" in row:
        machine.leaves["GetDirection"] = row["direction"]
    if "recover" in row:
        machine.leaves["RecoverCurrentActor"] = 0
    machine.leaves["UpdateMotion"] = row.get("motion_reply", 7)
    machine.leaves["FindActor"] = OTHER if row.get("found", True) else 0
    write(machine, ACTOR + 0xA, "<h", row.get("maximum", 100))
    write(machine, ACTOR + 0x34, "<3h", *row.get("velocity", (31, -47, 59)))
    write(machine, ACTOR + 0x5C, "<I", OTHER if row.get("target", True) else 0)
    write(machine, ACTOR + 0x8C, "<I", REGISTRY)
    write(machine, ACTOR + 0x11C, "<I", WEAPONS)
    write(machine, CLIP + 6, "<h", row.get("blend", 4))
    write(
        machine,
        OTHER,
        "<IBB2xh",
        row.get("target_flags", 2),
        row.get("target_kind", 0x21),
        1,
        row.get("target_health", 100),
    )
    write(machine, OTHER + 0xC, "<2H", 400, 1800)
    write(machine, OTHER + 0x2C, "<2I", TARGET_POSITION, TARGET_ROTATION)
    write(
        machine,
        OTHER + 0x5C,
        "<2I",
        ACTOR if row.get("victim_target", True) else 0,
        TARGET_MODEL,
    )
    write(
        machine,
        OTHER + 0x78,
        "<4h5I",
        row.get("target_action", 0x100),
        2,
        0,
        4,
        0x12345678,
        TARGET_CLIP,
        TARGET_MODEL,
        REGISTRY,
        0,
    )
    write(
        machine,
        TARGET_POSITION,
        "<4i",
        *row.get("target_position", (2001, -2345, 6789)),
        5678,
    )
    write(machine, TARGET_ROTATION, "<4h", 13, row.get("target_yaw", 0), 37, -7)
    write(machine, TARGET_MODEL, "<I", RESOURCE)
    for index in range(4):
        write(machine, TARGET_MODEL + 0xB2 + index * 88, "<h", -1)
    write(machine, TARGET_CLIP, "<6h", 123, 30, 4, 4, 79, -13)
    write(machine, TARGET_CLIP + 16, "<I", RESOURCE + 0x220)
    actions = read(machine, s["StealthActions"], "<14h")
    for index, action in enumerate(actions[1::2]):
        write(machine, REGISTRY + index * 8, "<hhI", action, 123, TARGET_CLIP)
    write(machine, REGISTRY + 56, "<h", -1)
    for index in range(21):
        write(machine, s["StealthEventTables"] + index * 4, "<I", EVENTS + index * 8)
        write(
            machine, EVENTS + index * 8, "<hBBhBB", 1, row.get("effect", 1), 0, -1, 4, 0
        )
    write(machine, s["CurrentCharacter"], "<h", row.get("character", 0))
    write(machine, STATS + 8, "<B", row.get("detections", 1))
    write(machine, s["StoryDamage"], "<i", row.get("damage", 1234))
    write(
        machine,
        s["StealthAttackOrigin"],
        "<4i",
        *row.get("origin", (111, 222, 333, 444)),
    )
    write(machine, s["TrackedActor"], "<I", 0)
    write(machine, s["ModelCollisionCursor"], "<h", -1)
    put(machine, s["CurrentCollisionDistance"], bytes(16))
    write(machine, s["AttackDefinitions"], "<I", ATTACKS)
    definition = row.get("definition", (7, 20, 0, 12, 250, 251, 252, 253, 0))
    write(machine, ATTACKS, "<h7B3xI", *definition)
    write(machine, ATTACKS + 16, "<h", -1)
    write(machine, WEAPONS, "<h", 0)
    write(machine, WEAPONS + 36, "<h", -1)
    write(machine, ACTOR + 0x68, "<I", 0x12345678)
    write(machine, ACTOR + 0x70, "<I", 0x12345690)
    if "request" in row:
        write(machine, s["CurrentAction"], "<h", row["request"])
    machine.trail_count = 0

    def create(current, args):
        result = TRAILS + current.trail_count * 16
        current.trail_count += 1
        return result

    machine.leaves["CreateWeaponTrail"] = create


def state(machine):
    assert get(machine, AUX - 8, 8) == b"\x69" * 8
    assert get(machine, AUX + AUX_SIZE, 8) == b"\x96" * 8
    return (
        state_states(machine),
        get(machine, AUX, AUX_SIZE),
        tuple(
            get(machine, machine.symbols[name], size)
            for name, size in (
                ("StealthAttackOrigin", 16),
                ("CurrentCharacter", 2),
                ("StoryDamage", 4),
                ("TrackedActor", 4),
                ("StealthEventTables", 84),
                ("ModelCollisionCursor", 2),
                ("CurrentCollisionDistance", 16),
            )
        ),
        machine.trail_count,
    )


def run(machines, entry, row=None, *, prepare=None, check=None):
    values = []
    for machine in machines:
        setup(machine, **(row or {}))
        if prepare:
            prepare(machine)
        put(machine, 0x801FE000, b"\x39" * 0x1000)
        machine.call(ENTRIES.get(entry, entry))
        if check:
            check(machine)
        values.append(state(machine))
    same(values, (entry, row))


def check_normal_entry(machines):
    count = 0
    for actor_state, action, flags, blocked, held, reply in itertools.product(
        (1, 2, 6),
        (0x100, 0x111, 0x112, 0x702),
        (0, 0x40, 0x1000, 0x1040),
        (0, 1),
        (0, 0x10, 0x50, 0x20, 0x80, 0xA0),
        (-1, 7),
    ):
        if not flags & 0x40:
            expected, speed = (action, 0) if flags & 0x1000 else (0x700, 1)
        elif flags & 0x1000 and blocked:
            expected, speed = action, 0
        else:
            expected = (
                0x911
                if actor_state == 6 or action == 0x702
                else 0x914
                if actor_state == 2
                else 0x910
                if action == 0x111
                else 0x913
                if action == 0x112
                else (0x915 if held & 0x40 else 0x900)
                if held & 0x10
                else 0x907
                if held & 0x20
                else 0x90A
                if held & 0x80
                else 0x900
            )
            if reply < 0:
                expected = action
            speed = 0

        def verify(machine):
            assert action_state(machine) == (expected, speed), (
                actor_state,
                action,
                flags,
                blocked,
                held,
                reply,
                action_state(machine),
            )
            assert not machine.random

        run(
            machines,
            "start",
            dict(
                state=actor_state,
                action=action,
                flags=flags,
                blocked=blocked,
                held=held,
                motion_reply=reply,
                player=False,
            ),
            check=verify,
        )
        count += 1
    return count


def verify_stealth(machine, style, row):
    s = machine.symbols
    actions = read(machine, s["StealthActions"] + style * 4, "<2h")
    assert action_state(machine) == (actions[0], 1)
    assert read(machine, OTHER + 8, "<h")[0] == 0
    assert read(machine, OTHER + 5, "<B")[0] == 11
    assert read(machine, OTHER + 0x78, "<h")[0] == actions[1]
    assert read(machine, ACTOR + 0x5C, "<I")[0] == OTHER
    position = read(machine, POSITION, "<4i")
    assert get(machine, s["StealthAttackOrigin"], 16) == get(machine, POSITION, 16)
    assert read(machine, TARGET_POSITION, "<4i") == (
        position[0],
        row.get("target_position", (2001, -2345, 6789))[1],
        position[2],
        5678,
    )
    assert read(machine, TARGET_ROTATION + 2, "<h") == read(machine, ROTATION + 2, "<h")
    assert read(machine, s["StoryDamage"], "<i")[0] == signed(
        row.get("damage", 1234) + (row.get("target_health", 100) + 100) * 10
    )
    skipped = not row.get("effect", 1) and row.get("target_flags", 2) & 3 == 2
    assert (
        read(machine, s["CurrentStealthEvent"], "<I")[0]
        == EVENTS + (row.get("character", 0) * 7 + style) * 8 + 4 * skipped
    )
    detections = row.get("detections", 1)
    penalty = style in (0, 1) and detections and row.get("flags", 0x40) & 2
    assert read(machine, STATS + 8, "<B")[0] == detections - bool(penalty)
    assert names(machine)[-1] == "RecordActorDefeat"


def check_stealth_entry(machines):
    count = 0
    for target_kind, actor_kind in itertools.product(range(256), (0, 2)):
        eligible = target_kind & 0xF0 not in (0, 0x10, 0x60, 0x70, 0xE0, 0xF0)
        row = dict(
            action=0x100, target_kind=target_kind, kind=actor_kind, direction=0, map=12
        )

        def verify(machine):
            if eligible:
                verify_stealth(machine, 3, row)
            else:
                assert action_state(machine) == (0x900, 0)
                assert read(machine, OTHER + 8, "<h")[0] == 100

        run(machines, "start", row, check=verify)
        count += 1
    styles = (
        (0, dict(target_action=0x700)),
        (1, dict(state=6, target_position=(2001, -2344, 6789))),
        (2, dict(state=2)),
        (3, dict(direction=511)),
        (3, dict(direction=-511)),
        (4, dict(direction=1537)),
        (4, dict(direction=-1537)),
        (5, dict(direction=512)),
        (5, dict(direction=1536)),
        (6, dict(direction=-512)),
        (6, dict(direction=-1536)),
    )
    for (
        style,
        changes,
    ), character, effect, target_flags, detections in itertools.product(
        styles, (0, 1, 2), (0, 1), (0, 2), (0, 1, 255)
    ):
        row = dict(
            action=0x100,
            kind=2,
            flags=0x42,
            map=12,
            character=character,
            effect=effect,
            target_flags=target_flags,
            detections=detections,
            damage=2147483640,
            **changes,
        )
        run(machines, "start", row, check=lambda m: verify_stealth(m, style, row))
        count += 1
    for changes in (
        dict(found=False),
        dict(player=False),
        dict(flags=0x2040),
        dict(target_health=0),
        dict(target_health=-1),
        dict(target_flags=0x40),
        dict(target_flags=0x2000),
        dict(target_action=0x70C),
        dict(target_action=0xA13),
        dict(blocked=1),
        dict(target_position=(2001, -2344, 6789)),
        dict(flags=0x1040),
    ):

        def verify(machine):
            assert action_state(machine) == (0x900, 0)
            assert "RecordActorDefeat" not in names(machine)

        run(machines, "start", dict(action=0x100, direction=0) | changes, check=verify)
        count += 1
    return count


def check_hurt(machines):
    count = 0
    values = (-32768, -5, -4, -3, -1, 0, 1, 3, 4, 5, 32767)
    for action, x, z in itertools.product(range(0xA00, 0xA04), values, values):

        def damp(value):
            return value + (-4 if value > 0 else 4) if value else 0

        def verify(machine):
            assert read(machine, ACTOR + 0x34, "<3h") == (damp(x), -47, damp(z))

        run(machines, "hurt", dict(action=action, velocity=(x, -47, z)), check=verify)
        count += 1
    for turn, held, yaw in itertools.product(
        (-32768, -41, -1, 0, 1, 41, 32767), (0x20, 0x80, 0xA0), (-32768, 0, 32767)
    ):
        amount = int(turn / 2)

        def verify(machine):
            assert read(machine, ROTATION + 2, "<h")[0] == short(
                yaw + (amount if held & 0x20 else -amount)
            )

        run(
            machines,
            "hurt",
            dict(action=0xA00, turn=turn, held=held, yaw=yaw),
            check=verify,
        )
        count += 1
    for kind, flags, health, maximum in itertools.product(
        (0, 0xDF, 0xE0, 0xFF),
        (0, 0x800),
        (-32768, -1, 1, 100, 32767),
        (-32768, -1, 100, 32767),
    ):
        delay = 0 if kind >= 0xE0 else -60 if flags else -int((maximum - health) / 2)
        for loops in {short(delay), short(delay + 1), -32768, 32767}:
            after = short(loops - 1)
            awake = after < delay

            def verify(machine):
                assert read(machine, ACTOR + 0x7C, "<h")[0] == after
                assert action_state(machine) == (0xA26 if awake else 0xA25, int(awake))
                assert read(machine, ACTOR, "<I")[0] == (0 if awake else flags)

            run(
                machines,
                "hurt",
                dict(
                    action=0xA25,
                    kind=kind,
                    flags=flags,
                    health=health,
                    maximum=maximum,
                    loops=loops,
                ),
                check=verify,
            )
            count += 1
    for frame, player in itertools.product((-1, 0, 1, 2), (False, True)):

        def verify(machine):
            if frame >= 0:
                assert read(machine, ACTOR + 5, "<B")[0] == 11
                assert read(machine, ACTOR + 0x7C, "<h")[0] == 1
                assert names(machine).count("HideHeldActorItem") == int(player) * (
                    1 + (frame == 1)
                )
                assert names(machine)[-2:] == [
                    "EquipCurrentActorWeapon",
                    "ControlCurrentActorDeath",
                ]
            else:
                assert not machine.events

        run(
            machines,
            "hurt",
            dict(action=0xA25, health=0, frame=frame, player=player),
            check=verify,
        )
        count += 1
    for action, frame, loops, seed in itertools.product(
        (0xA04, 0xA10, 0xA11, 0xA13, 0xA15, 0xA16, 0xA23, 0xA24),
        (0, 1, 2, 3, 5),
        (-32768, -201, -200, -1, 0, 1),
        (0, 1),
    ):

        def verify(machine):
            if action == 0xA13:
                after = (
                    loops
                    if frame == 1 or loops == 0
                    else -1
                    if loops > 0
                    else short(loops - 1)
                )
                awake = frame != 1 and loops < 0 and after < -200
                assert read(machine, ACTOR + 0x7C, "<h")[0] == after
                assert action_state(machine) == (0xA14 if awake else action, int(awake))
            if action == 0xA10 and frame == 1:
                assert not read(machine, ACTOR, "<I")[0] & 0x200

        run(
            machines,
            "hurt",
            dict(
                action=action,
                frame=frame,
                loops=loops,
                seed=seed,
                flags=0xA00,
                recover=0,
            ),
            check=verify,
        )
        count += 1
    return count


def check_knockback(machines):
    count = 0
    for action, frame, map_id, seed, loops, ground in itertools.product(
        (0xA21, 0xA22), (1, 2, 5, 10), (0, 12), (0, 1, 3), (0, 1), (1800, 20001)
    ):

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
            assert read(machine, machine.symbols["TrialItemCarriers"], "<4I") == (
                (0, OTHER, 0, 0) if frame == 1 else (ACTOR, OTHER, ACTOR, 0)
            )
            assert names(machine).count("DropHeldActorItem") == (2 if frame == 1 else 0)
            random = []
            value = seed
            if frame % 5 == 0:
                random.append(value)
                value, number = next_random(value)
                if number % 5 == 0:
                    random.append(value)
                    value, _ = next_random(value)
            assert machine.random == random
            assert ("SpawnHitBlood" in names(machine)) == (len(random) == 2)
            if loops == 0:
                assert read(machine, ACTOR + 0x36, "<h")[0] == (frame - 15) * 10

        run(
            machines,
            "hurt",
            dict(
                action=action,
                frame=frame,
                map=map_id,
                seed=seed,
                loops=loops,
                ground=ground,
                player=False,
            ),
            prepare=prepare,
            check=verify,
        )
        count += 1
    for requested, height, ground, duration in itertools.product(
        (0xA21, 0xA22, 0x702),
        (1600, 32768, 65535),
        (-1, 0, 1599, 1600, 20001),
        (-32768, -1, 0, 31, 32767),
    ):
        landing = ground < short(height)

        def verify(machine):
            assert action_state(machine) == (
                (0xA23 if requested == 0xA21 else 0xA24, 1)
                if landing
                else (requested, 0)
            )
            assert read(machine, ACTOR + 0x36, "<h")[0] == short(
                (2 - (duration >> 1)) * 10
            )

        run(
            machines,
            "hurt",
            dict(
                action=0xA21,
                request=requested,
                frame=2,
                height=height,
                ground=ground,
                duration=duration,
            ),
            check=verify,
        )
        count += 1
    return count


def check_combos(machines):
    count = 0
    for action, held, previous, frame in itertools.product(
        (0x900, 0x901, 0x902, 0x903, 0x904, 0x905, 0x907, 0x90A),
        (0, 0x8000, 0x8020, 0x8080, 0x80A0),
        (0, 0x8000),
        (8, 9, 12, 15, 16),
    ):
        expected = action
        if abs(frame - 12) < 4 and held & ~previous & 0x8000:
            if action == 0x900:
                expected = 0x902 if held & 0x20 else 0x903 if held & 0x80 else 0x901
            elif action in (0x901, 0x902, 0x903):
                expected = 0x904
            elif action in (0x904, 0x905):
                expected = action + 1
            elif action == 0x907:
                expected = 0x908 if held & 0x20 else 0x909 if held & 0x80 else action
            elif action == 0x90A:
                expected = 0x90B if held & 0x80 else 0x90C if held & 0x20 else action
        run(
            machines,
            "attack",
            dict(
                action=action, held=held, previous=previous, frame=frame, player=False
            ),
            check=lambda m: same(
                [action_state(m), (expected, int(expected != action))], "combo request"
            ),
        )
        count += 1
    for turn, direction in itertools.product(
        (-32768, -32, 0, 32, 32767), (-32768, -33, -32, 0, 32, 33, 32767, 65536)
    ):
        angle = short(direction)
        expected = short(
            32760 + (turn if angle > turn else -turn if angle < -turn else 0)
        )

        def verify(machine):
            assert read(machine, ROTATION + 2, "<h")[0] == expected

        run(
            machines,
            "attack",
            dict(
                turn=turn,
                direction=direction,
                definition=(7, 20, 30, 12, 250, 251, 252, 253, 0),
            ),
            check=verify,
        )
        count += 1
    for action, loops in itertools.product(
        (0x900, 0x911, 0x916), (-32768, -5, -2, -1, 0, 1, 32767)
    ):
        expected = (
            -1
            if action == 0x911 and loops > 0
            else loops
            if action == 0x911 or loops == 0
            else short(loops + 1)
        )
        run(
            machines,
            "attack",
            dict(action=action, loops=loops, ground=3000, recover=0),
            check=lambda m: same(
                [read(m, ACTOR + 0x7C, "<h")[0], expected], "attack loop"
            ),
        )
        count += 1
    return count


def check_projectiles(machines):
    count = 0
    rows = (
        (0x900, 0x205, (8, 9, 10, 48, 49, 50)),
        (0x900, 0x2BC, (5, 6, 7, 39, 40, 41)),
        (0x900, 0x418, (21, 22, 23)),
        (0x915, 0x177, (15, 16, 17)),
        (0x915, 0x48F, (9, 10, 23, 40, 41)),
        (0x907, 0x510, (14, 15, 16)),
        (0x90A, 0x176, (14, 15, 16)),
    )
    for (action, clip, frames), yaw in itertools.product(rows, (-32768, 0, 32767)):
        for frame in frames:
            gun = (clip, frame) in ((0x418, 22), (0x48F, 23))
            arrow = (clip, frame) in ((0x205, 49), (0x2BC, 40))
            kunai = (
                4
                if (clip, frame) == (0x177, 16)
                else int((clip, frame) in ((0x510, 15), (0x176, 15)))
            )

            def verify(machine):
                called = names(machine)
                assert called.count("FireActorGun") == gun
                assert called.count("SpawnArrow") == arrow
                assert called.count("ThrowActorKunai") == kunai
                assert not machine.random
                if arrow:
                    vector = next(
                        args[1]
                        for name, args, _ in machine.events
                        if name == "SpawnArrow"
                    )
                    assert vector[3] == 999

            run(
                machines,
                "attack",
                dict(action=action, motion_id=clip, frame=frame, yaw=yaw, player=False),
                check=verify,
            )
            count += 1
    for map_id, kind, seed in itertools.product(
        (0, 4, 5, 6, 12, 17, 21), (0x40, 0x4F, 0x50), (0, 1, 0xFFFFFFFF)
    ):

        def verify(machine):
            assert names(machine) == [
                "PlayActorVoice",
                "GetModelWorldPoint",
                "SpawnArrow",
            ]
            assert not machine.random

        run(
            machines,
            "attack",
            dict(
                action=0x900,
                motion_id=0x205,
                frame=49,
                map=map_id,
                kind=kind,
                seed=seed,
                player=False,
            ),
            check=verify,
        )
        count += 1
    for action, clip, hold, release, first, spare in (
        (0x900, 0x10C, 9, 27, 0, 3),
        (0x915, 0x110, 12, 47, 0, 3),
        (0x907, 0x10D, 5, 34, 0, 3),
        (0x907, 0x4E2, 9, 12, 0, 3),
        (0x90A, 0xBC, 5, 31, 0, 3),
        (0x90A, 0x10E, 12, 37, 0, 3),
        (0x90A, 0x4E3, 10, 14, 0, 3),
        (0x910, 0xBD, 2, 30, 0, 3),
        (0x910, 0x10F, 10, 50, 0, 3),
        (0x910, 0x4E4, 11, 16, 0, 3),
    ):
        for frame in (hold - 1, hold, release, release + 1):

            def verify(machine):
                calls = [
                    args
                    for name, args, _ in machine.events
                    if name == "SwapCurrentActorWeapons"
                ]
                assert calls == (
                    [(first, spare, 2 if frame == hold else 1)]
                    if frame in (hold, release)
                    else []
                )

            run(
                machines,
                "attack",
                dict(action=action, motion_id=clip, frame=frame, player=False),
                check=verify,
            )
            count += 1
    return count


def check_contacts(machines):
    count = 0
    for own_flags, other_flags, positions in itertools.product(
        (0x4000, 0x4001, 0xC000),
        (0x4000, 0x4001, 0x2000, 0xC000),
        (((0, -1, 0), (-1, -2, 1)), ((2147483647, -2147483648, 100), (1, -1, -101))),
    ):
        hit = own_flags == other_flags == 0x4000

        def prepare(machine):
            s = machine.symbols
            write(machine, MODEL + 0xB2, "<h", 0)
            for index, flags, position, owner in (
                (0, own_flags, positions[0], ACTOR),
                (1, other_flags, positions[1], OTHER),
            ):
                slot = s["ActorCollisions"] + index * 48
                write(machine, slot + 4, "<4i", *position, 1)
                write(machine, slot + 0x1A, "<H", flags)
                write(machine, slot + 0x24, "<I", owner)
            write(machine, s["ActorCollisions"] + 0x28, "<B", 2)

        def verify(machine):
            s = machine.symbols
            assert read(machine, ACTOR + 0x7C, "<h")[0] == (-5 if hit else 0)
            assert read(machine, OTHER + 0x7C, "<h")[0] == (-5 if hit else 0)
            for index, flags in enumerate((own_flags, other_flags)):
                assert read(machine, s["ActorCollisions"] + index * 48 + 0x1A, "<H")[
                    0
                ] == flags | (0x8000 if hit else 0)
            sparks = [
                args[0] for name, args, _ in machine.events if name == "SpawnHitSparks"
            ]
            midpoint = tuple(int(signed(a + b) / 2) for a, b in zip(*positions))
            assert sparks == ([midpoint] if hit else [])

        run(
            machines,
            "attack",
            dict(frame=6, player=False, definition=(7, 20, 0, 12, 5, 9, 252, 253, 0)),
            prepare=prepare,
            check=verify,
        )
        count += 1
    for mask, radii in itertools.product(
        (0, 1, 0x80000000, 0xFFFFFFFF), ((0, 1, -1, 1, 1), (1, 1, 1, 1, 1))
    ):
        parts = (0, 31, 32, -1, 4)
        qualifying = sum(
            bool(radius and mask & (1 << (part & 31)))
            for part, radius in zip(parts, radii)
        )

        def prepare(machine):
            for index, (part, radius) in enumerate(zip(parts, radii)):
                write(machine, WEAPONS + index * 36, "<h", 0)
                write(machine, WEAPONS + index * 36 + 14, "<h", part)
                write(machine, WEAPONS + index * 36 + 30, "<h", radius)
            write(machine, WEAPONS + 180, "<h", -1)

        def verify(machine):
            assert machine.trail_count == qualifying
            for index in range(qualifying):
                assert (
                    read(machine, ACTOR + 0x140 + index * 4, "<I")[0]
                    == TRAILS + index * 16
                )

        run(
            machines,
            "attack",
            dict(frame=6, player=False, definition=(7, 20, 0, 12, 5, 9, 6, 10, mask)),
            prepare=prepare,
            check=verify,
        )
        count += 1
    return count


def check_attack_boundaries(machines):
    count = 0
    for index in (0, 1, 255, 256, 257, 298):

        def prepare(machine):
            for slot in range(index):
                write(machine, ATTACKS + slot * 16, "<h", 0)
            write(machine, ATTACKS + index * 16, "<h", 7)
            write(machine, ATTACKS + (index + 1) * 16, "<h", -1)

        def verify(machine):
            assert read(machine, ACTOR + 0x18, "<B")[0] == index & 255
            assert read(machine, ACTOR + 0x5C, "<I")[0] == 0
            assert read(machine, machine.symbols["TrackedActor"], "<I")[0] == 0
            assert names(machine).count("FindActor") == 1

        run(
            machines,
            "attack",
            dict(frame=1, blend=0, found=False),
            prepare=prepare,
            check=verify,
        )
        count += 1
    for action, seed, reply in itertools.product(
        (0x900, 0x916), (0, 1, 3), (0, -1, 1, 65536)
    ):
        _, random = next_random(seed)
        requested = action != 0x916 and bool(random & 1)
        stopped = requested and short(reply) != 0

        def prepare(machine):
            machine.leaves["UpdateCurrentActorStatus"] = reply

        def verify(machine):
            assert names(machine).count("UpdateCurrentActorStatus") == requested
            assert names(machine).count("FindActor") == (not stopped)
            assert len(machine.random) == (action != 0x916)

        run(
            machines,
            "attack",
            dict(action=action, flags=0x140, frame=1, blend=0, seed=seed, found=False),
            prepare=prepare,
            check=verify,
        )
        count += 1

    def prepare_weapon_change(machine):
        write(machine, WEAPONS + 14, "<h", 0)
        write(machine, WEAPONS + 30, "<h", 1)

        def voice(current, args):
            write(current, ACTOR + 0x11C, "<I", WEAPONS + 36)
            return 0

        machine.leaves["PlayActorVoice"] = voice

    def verify_cached_weapon(machine):
        assert names(machine).count("PlayActorVoice") >= 1
        assert read(machine, ACTOR + 0x11C, "<I")[0] == WEAPONS + 36
        assert machine.trail_count == 0

    run(
        machines,
        "attack",
        dict(frame=5, definition=(7, 20, 0, 12, 5, 9, 5, 10, 0xFFFFFFFF)),
        prepare=prepare_weapon_change,
        check=verify_cached_weapon,
    )
    count += 1
    for action in (0x900, 0x911):

        def prepare(machine):
            write(machine, ACTOR + 0x140, "<4I", TRAILS, 0, TRAILS + 32, TRAILS + 48)

        def verify(machine):
            expected = (
                (TRAILS, 0, TRAILS + 32, TRAILS + 48)
                if action == 0x911
                else (0, 0, 0, 0)
            )
            assert read(machine, ACTOR + 0x140, "<4I") == expected
            assert names(machine).count("UpdateWeaponTrail") == (
                0 if action == 0x911 else 3
            )

        run(
            machines,
            "attack",
            dict(
                action=action,
                frame=10,
                ground=3000,
                definition=(7, 20, 0, 12, 5, 9, 6, 10, 0),
            ),
            prepare=prepare,
            check=verify,
        )
        count += 1
    return count


def check_stealth_playback(machines):
    count = 0
    for action, frame, loops, flags, y, victim_target in itertools.product(
        (0x920, 0x924, 0x926),
        (0, 1, 2, 19, 20, 29),
        (0, 1),
        (0, 0x1000, 0x2000),
        (-2345, 0),
        (False, True),
    ):
        aborted = (
            (y != -2345 and action != 0x924)
            or not victim_target
            or flags & (0x2E000 if action == 0x924 else 0x2F000)
        )
        finished = frame == 29 or loops > 0

        def verify(machine):
            assert read(machine, ACTOR + 0x5C, "<I")[0] == (0 if aborted else OTHER)
            assert names(machine).count("SwapCurrentActorWeapons") == bool(aborted)
            assert names(machine).count("DrawScreenBlend") == (
                not finished and frame >= 2
            )
            if aborted:
                assert read(machine, POSITION, "<4i") == (
                    (1100, 222, 6600, 444) if finished else (111, 222, 333, 444)
                )
            if finished:
                assert read(machine, ACTOR + 0x7A, "<h")[0] == 0
                assert read(machine, MODEL + 0x74, "<3i")[::2] == (0, 0)

        run(
            machines,
            "attack",
            dict(
                action=action,
                frame=frame,
                loops=loops,
                flags=flags,
                target_position=(2001, y, 6789),
                victim_target=victim_target,
                kind=2,
                motion_reply=-1,
                recover=0,
            ),
            check=verify,
        )
        count += 1
    return count


def check_carried_hurt(machines):
    ticks = drawings = 0
    for machine in machines:
        setup(machine, action=0xA21, frame=0, player=False, ground=1700)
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
            if tick == 16:
                write(machine, ACTOR + 8, "<h", 0)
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
        same(values, ("hurt to death and pickup dispatch", tick))
        ticks += 1
    for machine in machines:
        assert read(machine, ACTOR + 5, "<B")[0] == 11
        assert read(machine, ACTOR + 0x7C, "<h")[0] == -32768
        first = read(machine, machine.symbols["ItemStorage"], "<I")[0]
        kinds = read(machine, machine.symbols["TrialCarrierItemKinds"], "<4h")
        for index, kind in enumerate(kinds):
            slot = first + index * 148
            assert read(machine, slot, "<2h") == (kind, 24)
            collision = read(machine, slot + 8 + 0x5E, "<h")[0]
            assert (
                read(
                    machine,
                    machine.symbols["ActorCollisions"] + collision * 48 + 0x24,
                    "<I",
                )[0]
                == 0
            )
    return dict(actor_ticks=ticks, item_ticks=ticks, drops=4, drawings=drawings)


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before combat checks")
    symbols, gp = bindings(), int(spec["gp"], 0)
    sources = independent_sources(symbols)
    drafts = (
        ("actor_attack_start", "StartCurrentActorAttack", False),
        ("actor_attack", "ControlCurrentActorAttack", True),
        ("actor_hurt", "ControlCurrentActorHurt", True),
    )
    for index, (file, function, table) in enumerate(drafts):
        address = SOURCE_ARENA + 0xC0000 + index * 0x10000
        if any(first <= address < first + len(code) for first, code, _ in sources):
            raise ValueError("combat draft overlaps independent source")
        gp_externs = ["CurrentAction", "CurrentActionSpeed", "CurrentInput"]
        if function == "StartCurrentActorAttack":
            gp_externs.append("CurrentStealthEvent")
        code = compile_fixture(
            ROOT / f"nonmatching/trial.exe/{file}.c",
            address,
            gp_externs,
            address + 0x8000 if table else None,
            target="trial.exe",
        )
        sources.append((address, code, [(symbols[function], 0)]))
    machines = [
        CombatMachine(original, symbols, gp),
        CombatMachine(rebuilt, symbols, gp),
        CombatMachine(original, symbols, gp, sources),
    ]
    for label, check in (
        ("normal entry", check_normal_entry),
        ("stealth entry", check_stealth_entry),
        ("hurt", check_hurt),
        ("knockback", check_knockback),
        ("combos/steering", check_combos),
        ("projectiles/grips", check_projectiles),
        ("contacts/trails", check_contacts),
        ("entry/callback boundaries", check_attack_boundaries),
        ("stealth playback", check_stealth_playback),
    ):
        print(
            f"Trial combat {label}: {check(machines)} cases pass retail/rebuilt/independent C drafts; guards/returning ABI",
            flush=True,
        )
    print(
        f"Carried hurt/death/item dispatch: {check_carried_hurt(machines)} pass",
        flush=True,
    )


if __name__ == "__main__":
    main()
