#!/usr/bin/env python3
"""Verify trial swimming, transitions, item actions and death.

Retail, rebuilt and independently linked C execute state dispatch, movement,
RNG, recovery, collision ownership, trial drops and the actual disabled medicine/
floor entries. Terrain, poses, motion selection, equipment, projectile creation
and presentation are explicit supplied boundaries. This is not ordinary play.
"""

import hashlib
import itertools
import json

from check_actor_setup import read, write
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_trial_actor_controls import (
    ACTOR,
    CLIP,
    MODEL,
    NODE,
    OTHER,
    OUTPUT,
    POSITION,
    RESOURCE,
    ROTATION,
    ControlMachine,
    LEAVES,
    action_state,
    names,
    next_random,
    observed,
    setup as setup_controls,
)
from check_trial_engine import bindings, independent_sources, same

DIMENSIONS = RESOURCE + 0x230
PROJECTILE = RESOURCE + 0x180
EVENTS = RESOURCE + 0x200
WEAPON = RESOURCE + 0x80
POOL, STRIDE, CAPACITY = 0x80160000, 148, 32
EXTRA_LEAVES = {
    "GetModelDimensions": 1,
    "EquipCurrentActorWeapon": 1,
    "SwapCurrentActorWeapons": 3,
    "ShowHeldActorItem": 1,
    "HideHeldActorItem": 0,
    "LaunchActorGrapple": 2,
    "GetGrappleStatus": 0,
    "GetGrapplePosition": 0,
    "ReleaseGrapple": 0,
    "SpawnActorHealing": 2,
    "SpawnSmoke": 2,
    "SpawnHitBlood": 2,
    "SpawnWaterSplash": 2,
    "SpawnCorpseBloodPool": 1,
    "SpawnSpitProjectile": 2,
    "ThrowActorShuriken": 2,
    "PlaceActorColoredRice": 1,
    "SpawnActorCaltrops": 1,
    "DropHeldActorItem": 3,
    "DrawItem": 1,
}
ENTRIES = {
    "swim": "ControlCurrentActorSwimming",
    "transition": "ControlCurrentActorTransitions",
    "item": "ControlCurrentActorItem",
    "death": "ControlCurrentActorDeath",
}


class StateMachine(ControlMachine):
    boundaries = LEAVES | EXTRA_LEAVES


def setup(machine, **row):
    setup_controls(machine, **row)
    s = machine.symbols
    machine.leaves.update(dict.fromkeys(EXTRA_LEAVES, 0))
    machine.leaves.update(
        GetModelDimensions=DIMENSIONS,
        GetGrapplePosition=OUTPUT,
        GetGrappleStatus=row.get("grapple", 0),
        SpawnSpitProjectile=PROJECTILE,
    )
    write(machine, DIMENSIONS, "<4h", 100, row.get("model_height", 1800), 100, -77)
    write(machine, OUTPUT, "<4i", 1100, -2345, 6600, -777)
    write(machine, OUTPUT + 16, "<4i", 1001, -2345, 6789, 123)
    write(machine, OTHER + 0x2C, "<2I", OUTPUT + 16, RESOURCE + 0x250)
    write(machine, OTHER + 0x60, "<I", MODEL)
    write(machine, OTHER + 0x5C, "<I", ACTOR)
    write(machine, OTHER + 8, "<h", 100)
    write(machine, OTHER + 0x14, "<h", row.get("player_turn", 33))
    write(machine, RESOURCE + 0x250, "<4h", 0, row.get("player_yaw", 0), 0, -13)
    write(machine, ROTATION, "<h", row.get("pitch", 0))
    write(machine, ACTOR + 0x16, "<h", row.get("last_y", 0))
    write(machine, ACTOR + 7, "<B", row.get("breath", 73))
    write(machine, ACTOR + 0x1B, "<B", row.get("active", 4))
    write(machine, WEAPON + 4, "<I", 0x12345678 if row.get("named", True) else 0)
    write(machine, WEAPON + 14, "<h", 0)
    write(machine, s["CurrentWaterBottom"], "<i", row.get("bottom", 3000))
    write(machine, s["CurrentWaterSurface"], "<i", row.get("surface", 0))
    write(
        machine, s["CameraActor"], "<I", ACTOR if row.get("camera_actor", False) else 0
    )
    write(machine, s["CameraMode"], "<i", row.get("camera", 6))
    write(machine, s["PreviousCameraMode"], "<i", 23)
    write(machine, s["GameTick"], "<i", row.get("tick", 1))
    write(machine, s["GameDifficulty"], "<h", row.get("difficulty", 0))
    write(machine, s["ProjectionOrigin"], "<4h", 0, 0, 0, row.get("initial_mask", 0))
    write(machine, s["ItemAim"], "<4i", *row.get("aim", (101, -207, 303, 0)))
    write(machine, s["DamageFocusActor"], "<I", OTHER)
    write(machine, s["CurrentStealthEvent"], "<I", EVENTS)
    write(machine, EVENTS, "<hBB", -123, 0, 0)
    write(machine, PROJECTILE + 0x5E, "<h", 2)
    # Existing body/weapon slots make death cleanup exercise actual collision C.
    write(machine, MODEL + 0xB2, "<h", 0)
    write(machine, MODEL + 0x10A, "<h", 1)
    write(machine, s["ActorCollisionCount"], "<h", 3)
    write(machine, s["TrialItemCarriers"], "<4I", 0, 0, 0, 0)
    table = s["WeaponMotionFrames"]
    put(machine, table - 8, b"\x69" * 8 + bytes(16) + b"\x96" * 8)
    write(machine, table, "<8h", 7, 3, 99, -7, -1, 0, 0, 0)
    if "duration" in row:
        write(machine, CLIP + 2, "<h", row["duration"])
    if "motion_id" in row:
        write(machine, CLIP, "<h", row["motion_id"])
    if "blocked" in row:
        write(machine, ACTOR + 0x116, "<H", row["blocked"])


def state(machine):
    s = machine.symbols
    return (
        observed(machine),
        tuple(
            get(machine, s[name], size)
            for name, size in (
                ("CameraMode", 4),
                ("PreviousCameraMode", 4),
                ("ItemAim", 16),
                ("CurrentWaterBottom", 4),
                ("CurrentWaterSurface", 4),
                ("TerrainCurrentNode", 4),
                ("DamageFocusActor", 4),
                ("CurrentStealthEvent", 4),
                ("TrialItemCarriers", 16),
            )
        ),
        get(machine, s["WeaponMotionFrames"] - 8, 32),
    )


def run_case(machines, entry, row=None, *, prepare=None, check=None):
    values = []
    for machine in machines:
        setup(machine, **(row or {}))
        # ItemAim can receive a VECTOR pad that its producer leaves untouched.
        # Give that owned caller stack storage the same initial bytes in each
        # execution, rather than inheriting earlier relocated return addresses.
        put(machine, 0x801FE000, b"\x39" * 0x1000)
        if prepare:
            prepare(machine)
        result = machine.call(ENTRIES.get(entry, entry))
        if check:
            check(machine, result)
        values.append(state(machine))
    same(values, (entry, row))


def terrain(machine, samples):
    pending = iter(samples)

    def reply(current, args):
        height, material = next(pending)
        write(
            current,
            current.symbols["TerrainCurrentNode"],
            "<I",
            0 if material is None else NODE,
        )
        if material is not None:
            write(current, NODE + 12, "<H", material)
        return height

    machine.leaves["GetTerrainHeight"] = reply


def check_disabled(machines):
    count = 0
    for function in (
        "UseActorHealingPotion",
        "UseActorAntidote",
        "UseActorHealingRice",
        "RestoreActorBreath",
        "PlaceActorMine",
        "AlignCurrentActorToFloor",
    ):
        for health, flags, breath in (
            (-32768, 0xFFFFFFFF, 0),
            (0, 0x100, 1),
            (50, 0x20000, 73),
            (32767, 0, 255),
        ):
            for machine in machines:
                setup(machine, health=health, flags=flags, breath=breath)
                before = state(machine)
                result = machine.call(function, ACTOR)
                assert state(machine) == before
                if function != "AlignCurrentActorToFloor":
                    assert result == 0
            count += 1
    return count


def check_banks(machines):
    count = 0
    y = -2345
    for first, second in itertools.product(
        (
            (y - 1, 0x200),
            (y, 0x200),
            (y + 1, 0x300),
            (y + 1, 0),
            (y, None),
            (-2147483648, 0x200),
        ),
        repeat=2,
    ):
        blocked = any(
            material == 0 or height < y for height, material in (first, second)
        )

        def prepare(machine):
            terrain(machine, [first, second])

        def verify(machine, result):
            assert action_state(machine) == (0x512, 0)
            assert read(machine, machine.symbols["CurrentInput"], "<H")[0] == (
                0 if blocked else 0x40
            )
            assert read(machine, ACTOR + 0x34, "<4h") == (
                (0, -47, 0, -12345) if blocked else (0, -47, 30, -12345)
            )
            calls = [
                args for name, args, _ in machine.events if name == "GetTerrainHeight"
            ]
            assert len(calls) == 2
            assert all(signed(args[1]) == y - 750 and args[3] == 2 for args in calls)
            assert calls[0][0] < 1001 < calls[1][0]
            assert not machine.random

        run_case(
            machines,
            "swim",
            dict(action=0x512, held=0x40, yaw=0),
            prepare=prepare,
            check=verify,
        )
        count += 1
    for action, initial, added in itertools.product(
        (0x521, 0x522), range(16), range(16)
    ):
        samples = [(y - 1 if initial & 1 << i else y, 0x200) for i in range(4)]
        samples += [(0, 0 if added & 1 << i else 0x200) for i in range(4)]

        def prepare(machine):
            terrain(machine, samples)

        def verify(machine, result):
            # Trial keeps the 50-unit escape computed from the first mask.
            # The later one-thousand-unit probes only extend that mask.
            dx, dz = read(
                machine, machine.symbols["TerrainEscapeDirections"] + initial * 4, "<2h"
            )
            assert read(machine, POSITION, "<3i") == (
                1001 + short(dx * 50),
                y + (150 if action == 0x521 else 0),
                6789 + short(dz * 50),
            )
            assert names(machine).count("GetTerrainHeight") == 8

        run_case(
            machines,
            "swim",
            dict(action=action, water=2, frame=1),
            prepare=prepare,
            check=verify,
        )
        count += 1
    for mask in range(16):

        def verify(machine, result):
            assert read(machine, machine.symbols["CurrentInput"], "<H")[0] == (
                0 if mask else 0x40
            )
            assert names(machine).count("GetTerrainHeight") == (4 if mask else 6)

        # Supply the rear pair only when the initial border did not clear input.
        def prepare(machine):
            terrain(
                machine,
                [(y - 1 if mask & 1 << i else y, 0x200) for i in range(4)]
                + [(y, 0x200)] * 2,
            )

        run_case(
            machines,
            "swim",
            dict(action=0x512, water=2, held=0x40),
            prepare=prepare,
            check=verify,
        )
        count += 1
    return count


def check_swimming(machines):
    count = 0
    for action, held, loops, water in itertools.product(
        (
            0x500,
            0x501,
            0x510,
            0x511,
            0x512,
            0x513,
            0x514,
            0x520,
            0x530,
            0x531,
            0x532,
            0x533,
            0x534,
            0x535,
            0x536,
            0x537,
        ),
        (0, 0x30, 0x80, 0x800, 0x1000, 0x4000, 0x8000),
        (0, 1),
        (-1, 3),
    ):
        run_case(
            machines,
            "swim",
            dict(
                action=action,
                held=held,
                loops=loops,
                water=water,
                frame=1,
                camera_actor=True,
                selected=3,
                stock=1,
            ),
        )
        count += 1
    for stock, frame, duration in itertools.product((0, 1, 255), (1, 2, 15), (2, 30)):

        def verify(machine, result):
            assert read(machine, ACTOR + 7, "<B")[0] == 73
            assert read(machine, ACTOR + 0x153, "<B")[0] == (
                (stock - 1) & 255 if frame == 1 else stock
            )
            assert names(machine) == (
                ["SpawnActorHealing"] if frame != 1 and frame == duration // 2 else []
            )

        run_case(
            machines,
            "swim",
            dict(action=0x537, water=3, stock=stock, frame=frame, duration=duration),
            check=verify,
        )
        count += 1
    for frame, loops, held in itertools.product(
        (1, 2), (-1, 0, 1), (0, 0x1000, 0x9000)
    ):

        def verify(machine, result):
            camera = 20 if frame == 1 else 23 if loops <= 0 and held == 0x9000 else 6
            assert read(machine, machine.symbols["CameraMode"], "<i")[0] == camera
            expected = (
                0x514
                if frame == 1 or loops > 0 or held == 0x1000
                else 0x512
                if held
                else 0x515
            )
            assert action_state(machine)[0] == expected

        run_case(
            machines,
            "swim",
            dict(action=0x514, water=3, frame=frame, loops=loops, held=held),
            check=verify,
        )
        count += 1
    return count


def check_falling(machines):
    count = 0
    for kind, difficulty, health, last_y in itertools.product(
        (0, 0x11, 0x20, 0x70, 0xE0), (0, 1, 3), (0, 5, 11, 32767), (99, 399, 400)
    ):
        eligible = health == 0 or (kind != 0xE0 and last_y >= 400)
        hurt = eligible and (health == 0 or difficulty != 3)
        after = (
            max(short(health - 10), 0)
            if hurt and (difficulty == 1 or kind == 0x11)
            else health
        )
        _, random = next_random(0)

        def verify(machine, result):
            expected = (
                0xB00
                if not after and kind == 0x70
                else (0xA23 if random & 1 else 0xA24)
            )
            assert action_state(machine) == ((expected, 1) if hurt else (0x703, 0))
            assert read(machine, ACTOR + 8, "<h")[0] == after
            assert read(machine, ACTOR + 0x7A, "<h")[0] == (-5 if hurt else 2)
            assert not any(name == "GetTerrainHeight" for name in names(machine))
            assert len(machine.random) == int(hurt and not (not after and kind == 0x70))

        run_case(
            machines,
            "transition",
            dict(
                action=0x702,
                loops=1,
                kind=kind,
                difficulty=difficulty,
                health=health,
                last_y=last_y,
                player=False,
            ),
            check=verify,
        )
        count += 1
    for action, flags, frame, named, loops in itertools.product(
        (0x700, 0x701), (0, 0x40), (2, 3, 4), (False, True), (0, 1)
    ):
        changed = frame == 3 and bool(flags & 0x40) == (action == 0x701)

        def verify(machine, result):
            expected = (
                ["EquipCurrentActorWeapon"] + (["PlayActorVoice"] if named else [])
                if changed
                else []
            )
            assert names(machine) == expected
            assert action_state(machine) == (
                (0x100 if action == 0x700 else 0, 1) if loops else (action, 0)
            )

        run_case(
            machines,
            "transition",
            dict(action=action, flags=flags, frame=frame, named=named, loops=loops),
            check=verify,
        )
        count += 1
    for blocked, frame, loops, water in itertools.product(
        range(16), (1, 2), (0, 1), (-1, 3)
    ):
        run_case(
            machines,
            "transition",
            dict(action=0x703, blocked=blocked, frame=frame, loops=loops, water=water),
        )
        count += 1
    for action, frame, loops in itertools.product(
        (0x707, 0x708, 0x709, 0x70A, 0x70C, 0x70D, 0x70F), (1, 2, 20), (-1, 0, 1)
    ):
        run_case(
            machines,
            "transition",
            dict(action=action, frame=frame, loops=loops, motion_id=0x121, held=0x10),
        )
        count += 1
    return count


def check_items(machines):
    count = 0
    for item, frame, loops, player in itertools.product(
        (1, 2, 15, 20), (1, 19, 20, 21), (0, 1), (False, True)
    ):

        def verify(machine, result):
            assert read(machine, ACTOR + 8, "<h")[0] == 50
            assert read(machine, ACTOR, "<I")[0] == 0x100
            expected = ["ShowHeldActorItem"] if player and frame == 1 else []
            if frame == 20:
                expected += ["PlayActorSound"]
                if player:
                    expected += ["HideHeldActorItem"]
                if item in (1, 2, 15):
                    expected += ["SpawnActorHealing"]
                if not player:
                    expected += ["ShowActorHealth"]
            assert names(machine) == expected
            assert action_state(machine) == ((0, 1) if loops else (0x809, 0))

        run_case(
            machines,
            "item",
            dict(
                action=0x809,
                active=item,
                flags=0x100,
                frame=frame,
                loops=loops,
                player=player,
            ),
            check=verify,
        )
        count += 1
    for action, item, frame, loops in itertools.product(
        (0x805, 0x807, 0x808, 0x806, 0x80A, 0x80B, 0x80C, 0x80D, 0x80E),
        (5, 7, 12),
        (1, 15),
        (0, 1),
    ):

        def verify(machine, result):
            calls = ["PlayActorVoice"] if action == 0x808 and frame == 15 else []
            if action == 0x808 and loops and item == 12:
                calls += ["PlaceActorColoredRice"]
            elif action == 0x806 and frame == 15 and item == 5:
                calls += ["SpawnActorCaltrops"]
            assert names(machine) == calls
            assert action_state(machine) == ((0, 1) if loops else (action, 0))

        run_case(
            machines,
            "item",
            dict(action=action, active=item, frame=frame, loops=loops),
            check=verify,
        )
        count += 1
    for action, item, stock, camera in itertools.product(
        (0x802, 0x80B, 0x80C), (0, 4, 20), (0, 255), (6, 20)
    ):

        def verify(machine, result):
            assert read(machine, ACTOR + 0x150 + item, "<B")[0] == (stock + 1) & 255
            assert action_state(machine) == (0, 1)
            assert names(machine) == ["PlayActorSound", "HideHeldActorItem"]
            assert read(machine, machine.symbols["CameraMode"], "<i")[0] == (
                23 if camera == 20 else camera
            )

        run_case(
            machines,
            "item",
            dict(
                action=action,
                active=item,
                stock=stock,
                loops=-1,
                frame=2,
                held=0x9000,
                camera_actor=True,
                camera=camera,
            ),
            check=verify,
        )
        count += 1
    for entry, action, frame, loops, grapple in itertools.product(
        ("item", "swim"),
        (0, 1),
        (1, 4, 5),
        (-1, 0, 1),
        (-1, 0, 1, 2, 65537),
    ):
        # The two aim/launch paths share helpers but preserve distinct return,
        # camera and motion behavior. Callback status is a full word.
        actual = (
            (0x803 if action == 0 else 0x804)
            if entry == "item"
            else (0x515 if action == 0 else 0x514)
        )
        run_case(
            machines,
            entry,
            dict(
                action=actual,
                active=0,
                frame=frame,
                loops=loops,
                grapple=grapple,
                water=3,
                camera_actor=True,
                camera=20,
                held=0x1000,
            ),
        )
        count += 1
    for direction, height in itertools.product(
        ((0, -801, 0, 7), (1000, -900, -1400, -3), (-2147483648, 0, 2147483647, 9)),
        (0, 1800, 32768, 65535),
    ):

        def verify(machine, result):
            delta = list(direction[:3])
            while max(map(abs, delta)) > 400:
                delta = [v >> 1 for v in delta]
            assert read(machine, POSITION, "<3i") == (
                signed(1001 - delta[0]),
                -2345,
                signed(6789 - delta[2]),
            )
            assert action_state(machine) == (0x702, 0)
            assert read(machine, ACTOR + 0x7A, "<h")[0] == -10
            assert read(machine, ACTOR + 0x80, "<I")[0] == 0xFFFFFFFF
            assert read(machine, ACTOR + 0x34, "<4h") == (
                0,
                -100 if abs(delta[1]) > max(abs(delta[0]), abs(delta[2])) else 0,
                0,
                0,
            )

        run_case(
            machines,
            "item",
            dict(action=0x804, grapple=-1, aim=direction, height=height),
            check=verify,
        )
        count += 1
    return count


def check_death(machines):
    count = 0
    for width, height, action, map_id in itertools.product(
        (0, 501, 32768, 65535),
        (7, 1603, 32768, 65529),
        (0xB00, 0xB01, 0xB05, 0xB06),
        (0, 2, 12),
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

        def verify(machine, result):
            w, h = short(width), short(height)
            w = abs(w) // 2 * (-1 if w < 0 else 1)
            h = abs(h) // 8 * (-1 if h < 0 else 1)
            assert read(machine, ACTOR + 0xC, "<2h") == (w, h)
            assert read(machine, ACTOR + 0x7C, "<h")[0] == -32768
            assert read(machine, machine.symbols["DamageFocusActor"], "<I")[0] == 0
            assert read(machine, machine.symbols["ActorCollisions"] + 0x1C, "<3h") == (
                w,
                h,
                w,
            )
            assert read(machine, machine.symbols["TrialItemCarriers"], "<4I") == (
                0,
                OTHER,
                0,
                0,
            )
            assert names(machine) == ["DropHeldActorItem"] * 2, (
                bool(machine.redirects),
                machine.events,
            )
            kinds = read(machine, machine.symbols["TrialCarrierItemKinds"], "<4h")
            assert [args for _, args, _ in machine.events] == [
                (ACTOR, 0, kinds[0]),
                (ACTOR, 0, kinds[2]),
            ]
            assert not machine.random

        run_case(
            machines,
            "death",
            dict(
                action=action,
                width=width,
                height=height,
                loops=1,
                frame=2,
                map=map_id,
                player=False,
                health=0,
            ),
            prepare=prepare,
            check=verify,
        )
        count += 1
    for kind, map_id in itertools.product(range(256), (0, 2, 12)):

        def verify(machine, result):
            assert len(machine.random) == int(
                kind & 0xF0 not in (0, 0x10, 0x60, 0x70, 0xE0, 0xF0)
            )
            assert names(machine) == ["EquipCurrentActorWeapon"]

        run_case(
            machines,
            "death",
            dict(action=0xB00, frame=1, kind=kind, map=map_id, player=False, health=0),
            check=verify,
        )
        count += 1
    for effect, parameter in itertools.product(
        (0, 1, 2, 3, 4, 255), (0, 1, 2, 3, 4, 5, 11, 12, 13, 14, 15, 0xC2, 255)
    ):

        def prepare(machine):
            write(machine, EVENTS, "<hBB", 6, effect, parameter)

        def verify(machine, result):
            expected = []
            if effect == 0:
                expected = ["PlayActorVoice"]
            elif effect == 1:
                expected = ["PlayActorVoice", "GetModelWorldPoint", "SpawnHitBlood"]
            elif effect == 2:
                expected = ["PlayActorVoice" if parameter < 12 else "PlayActorSound"]
                if parameter in (12, 13, 14, 15):
                    expected += ["RumbleActor"]
            elif effect == 4:
                if parameter & 15 in (1, 2):
                    expected = ["SwapCurrentActorWeapons"]
                if parameter & 15 == 3:
                    assert read(machine, ACTOR + 0x80, "<I")[0] == 0xFFFFFFFE
                    assert read(machine, ACTOR + 0x34, "<3h") == (0, -47, 0)
                if parameter & 15 == 4:
                    assert read(machine, ACTOR + 0x7C, "<h")[0] == 1
                if parameter & 15 == 5:
                    assert (
                        read(machine, machine.symbols["DamageFocusActor"], "<I")[0]
                        == ACTOR
                    )
            assert names(machine) == expected
            assert (
                read(machine, machine.symbols["CurrentStealthEvent"], "<I")[0]
                == EVENTS + 4
            )
            assert read(machine, machine.symbols["CurrentActor"], "<I")[0] == ACTOR

        run_case(
            machines,
            "death",
            dict(action=0xB10, frame=6, player=False, health=0),
            prepare=prepare,
            check=verify,
        )
        count += 1
    for action, loops in itertools.product(range(0xB10, 0xB17), (1, 32767)):

        def prepare(machine):
            write(
                machine,
                machine.symbols["TrialItemCarriers"],
                "<4I",
                ACTOR,
                ACTOR,
                ACTOR,
                ACTOR,
            )

        def verify(machine, result):
            assert names(machine) == ["DropHeldActorItem"] * 4
            assert read(machine, machine.symbols["TrialItemCarriers"], "<4I") == (
                0,
                0,
                0,
                0,
            )
            assert read(machine, ACTOR + 0x7C, "<h")[0] == -32768
            assert read(machine, ACTOR + 0x80, "<I")[0] == 0xFFFFFFFF

        run_case(
            machines,
            "death",
            dict(action=action, loops=loops, player=False, health=0),
            prepare=prepare,
            check=verify,
        )
        count += 1
    for action, water, frame, loops, seed in itertools.product(
        (0xB07, 0xB08, 0xB0A), (-1, 2, 3), (0, 1, 3, 5), (0, -32768), (0, 1)
    ):
        run_case(
            machines,
            "death",
            dict(
                action=action,
                water=water,
                frame=frame,
                loops=loops,
                seed=seed,
                health=0,
                player=False,
            ),
        )
        count += 1
    for yaw, carried, dy in itertools.product(
        (-32768, -2049, -1, 0, 32767), (0, 0x120), (500, 501)
    ):

        def prepare(machine):
            write(machine, OUTPUT + 20, "<i", -2345 + dy)

        def verify(machine, result):
            retained = carried == 0x120 and dy == 500
            assert action_state(machine) == ((0xB09, 0) if retained else (0xA25, 1))
            assert read(machine, ACTOR + 0x7A, "<h")[0] == (2 if retained else -10)
            assert "GetTerrainHeight" not in names(machine)
            if not retained:
                turned = yaw + 2048
                remainder = (
                    turned - (abs(turned) // 4096 * (-1 if turned < 0 else 1)) * 4096
                )
                assert read(machine, ROTATION + 2, "<h")[0] == remainder
                assert not read(machine, ACTOR, "<I")[0] & 0x80

        run_case(
            machines,
            "death",
            dict(
                action=0xB09,
                yaw=yaw,
                carried=carried,
                flags=0x80,
                health=0,
                player=False,
            ),
            prepare=prepare,
            check=verify,
        )
        count += 1
    return count


def prepare_pool(machine):
    s = machine.symbols
    put(machine, POOL - 8, b"\x69" * 8 + b"\x39" * (STRIDE * CAPACITY) + b"\x96" * 8)
    put(machine, s["ItemList"], bytes(STRIDE))
    put(machine, s["ItemFreeSlots"], bytes(CAPACITY * 4))
    write(machine, s["ItemStorage"], "<I", POOL)
    write(machine, s["HeldItemModel"], "<I", 0)
    write(machine, s["CameraMode"], "<i", 0)
    machine.call("ResetItems")
    machine.leaves.pop("DropHeldActorItem")


def pool_state(machine):
    assert get(machine, POOL - 8, 8) == b"\x69" * 8
    assert get(machine, POOL + STRIDE * CAPACITY, 8) == b"\x96" * 8
    s = machine.symbols
    return get(machine, POOL, STRIDE * CAPACITY), tuple(
        get(machine, s[name], size)
        for name, size in (
            ("ItemList", STRIDE),
            ("ItemFreeSlots", CAPACITY * 4),
            ("ItemFreeCursor", 4),
            ("ItemResetPending", 2),
            ("ItemMarkerPositions", 24),
            ("ItemAimTicks", 4),
        )
    )


def check_carried(machines):
    def motion(machine, args):
        write(machine, args[0], "<3h", short(args[1]), 0, 0)
        return 7

    actor_ticks = item_ticks = drops = drawings = 0
    for initial in (0x512, 0x700, 0x802, 0xB01, 0xB10):
        dying = initial >= 0xB00
        for machine in machines:
            setup(
                machine,
                action=initial,
                health=0 if dying else 50,
                player=not dying,
                water=2 if initial == 0x512 else -1,
                breath=100,
                active=4,
                camera_actor=initial == 0x802,
                camera=20 if initial == 0x802 else 0,
            )
            machine.leaves["UpdateMotion"] = motion
            machine.leaves.pop("GetCommand")
            if initial == 0x512:
                terrain(machine, itertools.repeat((-2345, 0x200)))
            if dying:
                prepare_pool(machine)
                write(
                    machine,
                    machine.symbols["TrialItemCarriers"],
                    "<4I",
                    ACTOR,
                    ACTOR,
                    ACTOR,
                    ACTOR,
                )
        for tick in range(64):
            states, item_states = [], []
            for machine in machines:
                machine.events.clear()
                frame, loops = read(machine, ACTOR + 0x7A, "<2h")
                if loops != -32768:
                    frame += 1
                    if frame >= 8:
                        frame = 0
                        loops = short(loops + 1)
                    write(machine, ACTOR + 0x7A, "<2h", frame, loops)
                if initial == 0x512:
                    held = (0x10, 0x30, 0, 0x40, 0x800, 0, 0x1000, 0)[tick // 8]
                elif initial == 0x802:
                    held = 0x1000 if tick < 4 else 0
                else:
                    held = 0
                write(machine, machine.symbols["GameTick"], "<i", tick + 1)
                machine.call("UpdatePadHistory", ACTOR + 0xF0, held)
                put(machine, 0x801FE000, b"\x39" * 0x1000)
                assert machine.call("DispatchCurrentActorState") == 0
                states.append(state(machine))
                if dying:
                    machine.call("UpdateItems")
                    item_states.append((state(machine), pool_state(machine)))
                    if tick >= 5:
                        assert read(
                            machine, machine.symbols["TrialItemCarriers"], "<4I"
                        ) == (0, 0, 0, 0)
                        assert (
                            read(machine, machine.symbols["ItemFreeCursor"], "<I")[0]
                            == machine.symbols["ItemFreeSlots"] + 16
                        )
                    if machine is machines[0]:
                        drawings += names(machine).count("DrawItem")
            same(states, ("carried actor state", initial, tick))
            actor_ticks += 1
            if dying:
                same(item_states, ("death to trial item dispatch", initial, tick))
                item_ticks += 1
        if dying:
            for machine in machines:
                s = machine.symbols
                assert len(machine.random) == 4
                assert read(machine, s["ItemList"] + 4, "<I")[0] == POOL
                kinds = read(machine, s["TrialCarrierItemKinds"], "<4h")
                for index, kind in enumerate(kinds):
                    slot = POOL + index * STRIDE
                    assert read(machine, slot, "<2h") == (kind, 24)
                    assert read(machine, slot + 4, "<I")[0] == (
                        slot + STRIDE if index < 3 else 0
                    )
                    assert read(machine, slot + 8 + 120, "<I")[0] == ACTOR
                    collision = read(machine, slot + 8 + 0x5E, "<h")[0]
                    assert (
                        read(
                            machine, s["ActorCollisions"] + collision * 48 + 0x24, "<I"
                        )[0]
                        == 0
                    )
                assert read(machine, ACTOR + 0x7C, "<h")[0] == -32768
            drops += 4
    return dict(
        actor_ticks=actor_ticks, item_ticks=item_ticks, drops=drops, drawings=drawings
    )


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before state checks")
    symbols, gp = bindings(), int(spec["gp"], 0)
    sources = independent_sources(symbols)
    machines = [
        StateMachine(original, symbols, gp),
        StateMachine(rebuilt, symbols, gp),
        StateMachine(original, symbols, gp, sources),
    ]
    counts = {
        "disabled entries": check_disabled(machines),
        "banks": check_banks(machines),
        "swimming": check_swimming(machines),
        "transitions": check_falling(machines),
        "items": check_items(machines),
        "death": check_death(machines),
    }
    print(
        f"TRIAL actor states: {sum(counts.values())} cases pass retail/rebuilt/independent C; {counts}; guards/returning ABI"
    )
    print(f"Carried trial actor/item dispatch: {check_carried(machines)}")


if __name__ == "__main__":
    main()
