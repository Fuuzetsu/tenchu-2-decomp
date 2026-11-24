#!/usr/bin/env python3
"""Check trial standing/crouching, status, stealth and item initiation.

Retail, rebuilt and independently linked source execute the actual RNG, command
recognition, velocity, recovery, item consumption and action-selection wrappers.
Terrain/ledge replies, motion selection, attack/jump/carry requests, posed roots
and presentation are supplied. Carried controller calls are CPU/source fixtures,
not ordinary play or navigation-physics evidence.
"""

import hashlib
import itertools
import json

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import read, write
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_trial_actors import (
    ACTOR,
    CLIP,
    MODEL,
    OTHER,
    OUTPUT,
    POSITION,
    RESOURCE,
    ROTATION,
    action_state,
    initialize,
    snapshot,
)
from check_trial_engine import TrialMachine, bindings, independent_sources, same

SEED = 0x800CBE38
NODE = RESOURCE + 0x280
LEAVES = {
    "UpdateCurrentActorStatus": 0,
    "GetCommand": 1,
    "ControlCurrentActorLedge": 0,
    "GetTerrainEffect": 1,
    "GetTerrainHeight": 4,
    "TryEnterCurrentActorWall": 0,
    "GetModelWorldPoint": 2,
    "UpdateMotion": 2,
    "OverlayMotion": 3,
    "StartCurrentActorAttack": 0,
    "StartCurrentActorJump": 0,
    "StartCurrentActorCarry": 0,
    "StartCurrentActorItem": 0,
    "PlayActorVoice": 2,
    "PlayActorSound": 2,
    "PlaySoundEffect": 2,
    "SetActorAlertPosition": 2,
    "SpawnCurrentActorSplash": 1,
    "SpawnMovementTrail": 3,
    "RumbleActor": 3,
    "RecordActorDefeat": 2,
    "LoadXaArchive": 2,
    "PlayXaTrack": 1,
    "ShowActorHealth": 1,
    "FindActor": 2,
    "NotifyItemPickup": 1,
}
PRESENTATION = (
    "PlayActorVoice",
    "PlayActorSound",
    "PlaySoundEffect",
    "SetActorAlertPosition",
    "SpawnCurrentActorSplash",
    "SpawnMovementTrail",
    "RumbleActor",
    "RecordActorDefeat",
    "LoadXaArchive",
    "PlayXaTrack",
    "ShowActorHealth",
)


class ControlMachine(TrialMachine):
    boundaries = LEAVES

    def __init__(self, image, symbols, gp, sources=None):
        self.leaves, self.events, self.random = {}, [], []
        self.leaf_names = {symbols[name]: name for name in self.boundaries}
        super().__init__(image, symbols, gp, sources)
        # Calls between functions in one linked unit can target the relocated
        # entry directly. Apply supplied boundaries there as well as at retail
        # addresses, so the source run uses the same external contract.
        self.leaf_names.update(
            {
                self.redirects[address]: name
                for address, name in self.leaf_names.items()
                if address in self.redirects
            }
        )
        for address in self.leaf_names:
            if address not in self.redirects:
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
                )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE,
            self.on_random,
            begin=symbols["rand"],
            end=symbols["rand"],
        )

    def on_random(self, cpu, address, size, data):
        self.random.append(read(self, SEED, "<I")[0])

    def redirect(self, cpu, address, size, data):
        if self.leaf_names.get(address) in self.leaves:
            self.boundary(cpu, address, size, data)
        else:
            super().redirect(cpu, address, size, data)

    def boundary(self, cpu, address, size, data):
        name = self.leaf_names[address]
        if name not in self.leaves:
            return
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(self.boundaries[name])
        )
        self.events.append((name, args, action_state(self)))
        reply = self.leaves[name]
        if isinstance(reply, list):
            if not reply:
                raise ValueError(f"unexpected extra trial controller call: {name}")
            reply = reply.pop(0)
        if callable(reply):
            reply = reply(self, args)
        for register in [mips.UC_MIPS_REG_V1] + [
            mips.UC_MIPS_REG_T0 + i for i in range(8)
        ]:
            cpu.reg_write(register, 0xA5A50000 + register)
        cpu.reg_write(mips.UC_MIPS_REG_V0, reply & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(machine, **row):
    initialize(
        machine,
        action=row.get("action", 0),
        frame=row.get("frame", 2),
        loops=row.get("loops", 0),
        flags=row.get("flags", 0),
        health=row.get("health", 50),
        height=row.get("height", 1800),
        width=row.get("width", 400),
        held=row.get("held", 0),
        player=row.get("player", True),
    )
    s = machine.symbols
    machine.leaves = {
        **dict.fromkeys(PRESENTATION, 0),
        "GetCommand": -1,
        "GetModelWorldPoint": OUTPUT,
        "ControlCurrentActorLedge": 0,
        "TryEnterCurrentActorWall": 0,
        "GetTerrainEffect": 0,
        "GetTerrainHeight": row.get("height_reply", -2345),
        "UpdateMotion": 7,
        "OverlayMotion": 7,
        "StartCurrentActorAttack": 0,
        "StartCurrentActorJump": 0,
        "StartCurrentActorCarry": 0,
        "StartCurrentActorItem": 0,
        "FindActor": OTHER,
        "NotifyItemPickup": 0,
    }
    machine.random.clear()
    write(machine, s["CurrentActionSpeed"], "<h", 0)
    write(machine, s["CurrentWaterDepth"], "<i", row.get("water", -1))
    write(machine, s["ConcealmentMode"], "<i", row.get("concealed", 0))
    write(machine, s["CurrentMap"], "<h", row.get("map", 0))
    write(machine, s["CurrentSequence"], "<h", row.get("sequence", 0))
    write(machine, s["ModelDepthLimit"], "<i", 0x12345678)
    write(machine, s["TerrainCurrentNode"], "<I", NODE)
    write(machine, s["AttackDefinitions"], "<I", RESOURCE + 0x240)
    write(machine, RESOURCE + 0x240, "<h", -1)
    write(
        machine,
        NODE,
        "<8h",
        0,
        0,
        -1000,
        -1000,
        1000,
        1000,
        row.get("next_material", 0),
        0,
    )
    position = row.get("position", (1001, -2345, 6789))
    write(machine, POSITION, "<3i", *position)
    write(machine, ACTOR + 0x20, "<i", signed(position[1] + row.get("dy", 0)))
    write(
        machine, ACTOR + 0x110, "<iH", row.get("ground", 1800), row.get("material", 0)
    )
    write(machine, ACTOR + 0x12, "<2h", row.get("skill", 0), row.get("turn", 33))
    write(machine, ACTOR + 4, "<B", row.get("kind", 0))
    write(machine, ACTOR + 0xF2, "<H", row.get("previous", 0))
    write(
        machine,
        ACTOR + 0xFC,
        "<7H",
        *(value & 65535 for value in row.get("history", [0] * 7)),
    )
    write(machine, CLIP + 16, "<I", RESOURCE + 0x220)
    write(machine, RESOURCE + 0x220, "<4h", 13, -123, 47, 8)
    write(
        machine,
        ACTOR + 0xE0,
        "<I",
        s["IgnoreActorInput"] + (4 if row.get("enabled", True) else 0),
    )
    write(machine, ACTOR + 0x5C, "<I", OTHER)
    write(machine, OTHER + 0x78, "<h", row.get("carried", 0))
    write(machine, ROTATION + 2, "<h", row.get("yaw", 32760))
    write(machine, ACTOR + 0x1A, "<2B", row.get("selected", 0), 77)
    put(machine, ACTOR + 0x150, bytes([row.get("stock", 0)]) * 21)
    if "state" in row:
        write(machine, ACTOR + 5, "<B", row["state"])
    machine.call("srand", row.get("seed", 0))


def observed(machine):
    return (
        snapshot(machine),
        read(machine, SEED, "<I"),
        tuple(machine.random),
        get(machine, machine.symbols["CurrentMap"], 2),
        get(machine, machine.symbols["CurrentSequence"], 2),
        get(machine, machine.symbols["ModelDepthLimit"], 4),
    )


def names(machine):
    return [name for name, _, _ in machine.events]


def run_case(machines, entry, row=None, *, leaves=None, check=None, args=()):
    results = []
    for machine in machines:
        setup(machine, **(row or {}))
        for name, reply in (leaves or {}).items():
            if reply is None:
                machine.leaves.pop(name, None)
            else:
                machine.leaves[name] = (
                    reply.copy() if isinstance(reply, list) else reply
                )
        result = machine.call(entry, *args)
        if check:
            check(machine, result)
        # Void controllers have no defined return value. Integer-returning
        # entries have explicit scalar assertions in their checks below.
        results.append(observed(machine))
    same(results, (entry, row))


def next_random(seed):
    seed = (seed * 0x41C64E6D + 12345) & 0xFFFFFFFF
    return seed, (seed >> 16) & 32767


def check_stealth(machines):
    count = 0
    for kind, health, flags in itertools.product(
        range(256), (-1, 0, 1, 32767), (0, 0x40)
    ):
        expected = int(kind & 0xF0 not in (0, 0x10, 0x60) and health > 0 and not flags)

        def verify(machine, result):
            assert result == expected, (kind, health, flags)
            assert not machine.events and not machine.random

        run_case(
            machines,
            "IsActorStealthVulnerable",
            dict(kind=kind, health=health, flags=flags),
            check=verify,
            args=(ACTOR,),
        )
        count += 1
    return count


def check_status(machines):
    count = 0
    for kind, health, material, previous in itertools.product(
        range(256), (0, 1), (0, 0x200), (0, 0xA10)
    ):
        expected_action = 0xA10
        expected_flags = 0xA5000F00
        changed = previous != 0xA10
        if changed:
            if kind & 0xF0 in (0x70, 0xE0, 0xF0) or kind == 0x1A:
                expected_flags &= ~0xF00
            if kind & 0xF0 == 0x70 or kind in (0x1A, 0xE5):
                expected_action = 0xA00 if health else 0xB0A if material else 0xB00

        def verify(machine, result):
            assert result == 1
            assert action_state(machine) == (expected_action, 1)
            assert read(machine, ACTOR, "<I")[0] == expected_flags
            assert names(machine) == (["RumbleActor"] if changed else [])
            assert not machine.random

        run_case(
            machines,
            "UpdateCurrentActorStatus",
            dict(
                kind=kind,
                health=health,
                material=material,
                action=previous,
                flags=0xA5000F00,
                player=False,
            ),
            check=verify,
        )
        count += 1
    for health, skill, player, seed in itertools.product(
        (-32768, -1, 0, 4, 5, 6, 32767), (-1, 0, 9), (False, True), (0, 1)
    ):
        after = short(health - 5)
        next_seed, roll = next_random(seed)
        calls = []
        if after <= 0:
            calls += ["RecordActorDefeat"]
            calls += ["LoadXaArchive", "PlayXaTrack"] if player else ["PlayActorVoice"]
        if not player:
            calls += ["ShowActorHealth"]
        calls += ["RumbleActor"]

        def verify(machine, result):
            assert result == 2
            assert read(machine, ACTOR + 8, "<h")[0] == max(after, 0)
            assert read(machine, ACTOR, "<I")[0] == (0 if roll % 10 <= skill else 0x100)
            assert action_state(machine) == (0xB07 if after <= 0 else 0xA11, 1)
            assert names(machine) == calls
            assert read(machine, SEED, "<I")[0] == next_seed
            assert machine.random == [seed]

        run_case(
            machines,
            "UpdateCurrentActorStatus",
            dict(
                health=health,
                skill=skill,
                player=player,
                seed=seed,
                flags=0x100,
                frame=1,
                loops=1,
                kind=0 if player else 0x20,
            ),
            check=verify,
        )
        count += 1
    for seed, previous in itertools.product(range(32), (0, 0xA15)):
        next_seed, roll = next_random(seed)
        triggered = roll % 3 == 0
        result = 0
        flags = 0x400
        seeds = [seed]
        if triggered:
            seeds.append(next_seed)
            next_seed, choice = next_random(next_seed)
            result = 3 if choice & 1 else 0
            flags = 0x400 if result else 0

        def verify(machine, actual):
            assert actual == result
            assert read(machine, ACTOR, "<I")[0] == flags
            assert action_state(machine) == ((0xA15, 1) if triggered else (previous, 0))
            assert names(machine) == (
                ["RumbleActor"] if triggered and previous != 0xA15 else []
            )
            assert read(machine, SEED, "<I")[0] == next_seed
            assert machine.random == seeds

        run_case(
            machines,
            "UpdateCurrentActorStatus",
            dict(seed=seed, action=previous, flags=0x400),
            check=verify,
        )
        count += 1
    for flags, frame, loops, disabled in itertools.product(
        (0x100, 0x200, 0x400, 0xF00), (0, 1), (-1, 0, 1), (False, True)
    ):
        if not disabled and not (flags == 0x100 and (frame != 1 or loops < 1)):
            continue

        def verify(machine, result):
            assert result == 0 and action_state(machine) == (0, 0)
            assert not machine.random and not machine.events

        run_case(
            machines,
            "UpdateCurrentActorStatus",
            dict(flags=flags, frame=frame, loops=loops, enabled=not disabled),
            check=verify,
        )
        count += 1
    return count


def check_items(machines):
    count = 0
    accepted = {0: 0x802, 4: 0x802, 5: 0x806, 12: 0x808}
    for item, stock, concealed, buttons, player in itertools.product(
        (*range(21), 128, 255),
        (0, 1, 255),
        (0, 1),
        ((0, 0), (0x1000, 0), (0x1000, 0x1000)),
        (False, True),
    ):
        held, previous = buttons
        fresh = bool(held & ~previous)
        consumed = fresh and not (concealed and item) and item < 128 and stock > 0
        selected = consumed and item in accepted
        sound = fresh and (
            (concealed and item) or (item < 128 and not stock and player)
        )
        expected = bytearray([stock] * 21)
        if selected and item:
            expected[item] -= 1

        def verify(machine, result):
            assert get(machine, ACTOR + 0x150, 21) == expected
            assert read(machine, ACTOR + 0x1B, "<B")[0] == (item if consumed else 77)
            assert action_state(machine) == (
                (accepted[item], 1) if selected else (0, 0)
            )
            assert names(machine) == (
                ["PlayActorSound"] if sound else ["UpdateMotion"] if selected else []
            )
            assert not machine.random

        run_case(
            machines,
            "StartCurrentActorItem",
            dict(
                selected=item,
                stock=stock,
                concealed=concealed,
                held=held,
                previous=previous,
                player=player,
            ),
            leaves={"StartCurrentActorItem": None},
            check=verify,
        )
        count += 1
    for action, item, frame, reply, held, concealed in itertools.product(
        (3, 0x103),
        (4, 5),
        (-1, 3, 4),
        (-1, 7),
        (0, 0x1000),
        (0, 1),
    ):
        overlaid = not concealed and frame < 4 and reply >= 0
        selected = 0x803 if item == 4 else 0x806

        def verify(machine, result):
            assert read(machine, ACTOR + 0x150 + item, "<B")[0] == (
                1 if overlaid else 2
            )
            assert read(machine, ACTOR + 0x1B, "<B")[0] == (item if overlaid else 77)
            assert action_state(machine) == (selected if overlaid else action, 0)
            expected = (
                ["PlayActorSound"]
                if concealed and held
                else ["OverlayMotion"]
                if not concealed and frame < 4
                else []
            )
            assert names(machine) == expected

        run_case(
            machines,
            "StartCurrentActorItem",
            dict(
                action=action,
                selected=item,
                stock=2,
                frame=frame,
                held=held,
                concealed=concealed,
            ),
            leaves={"StartCurrentActorItem": None, "OverlayMotion": reply},
            check=verify,
        )
        count += 1
    for item in accepted:
        # A failed motion selection still consumes the item and leaves the
        # requested action/mode set, while retaining the actor's old state.
        def verify(machine, result):
            assert action_state(machine) == (accepted[item], 1)
            assert read(machine, ACTOR + 5, "<B")[0] == 0
            assert read(machine, ACTOR + 0x150 + item, "<B")[0] == (
                2 if item == 0 else 1
            )
            assert names(machine) == ["UpdateMotion"]

        run_case(
            machines,
            "StartCurrentActorItem",
            dict(selected=item, stock=2, held=0x1000),
            leaves={"StartCurrentActorItem": None, "UpdateMotion": -1},
            check=verify,
        )
        count += 1
    return count


def check_commands(machines):
    count = 0
    for entry, action, table in (
        ("ControlCurrentActorNormal", 0, 0),
        ("ControlCurrentActorReady", 0x100, 0),
        ("ControlCurrentActorCrouch", 0x200, 1),
        ("ControlCurrentActorReady", 0x100, 2),
    ):
        address = machines[0].symbols["ActorCommandTables"] + table * 80
        for index in range(5):
            command, *history = read(machines[0], address + index * 16, "<8h")
            if command == -1:
                break

            def verify(machine, result):
                accepted = table != 2 or command == 0x910
                assert action_state(machine) == (
                    (command, 1) if accepted else (action, 0)
                )
                assert read(machine, ACTOR + 0xFC, "<H")[0] == 0
                assert not names(machine) and not machine.random

            run_case(
                machines,
                entry,
                dict(action=action, held=0x800 if table == 1 else 0, history=history),
                leaves={"GetCommand": None},
                check=verify,
            )
            count += 1
    return count


def check_turning(machines):
    count = 0
    for entry, base, actions in (
        ("ControlCurrentActorNormal", 0, (1, 2, 3, 4)),
        ("ControlCurrentActorReady", 0x100, (1, 2, 3, 4)),
        ("ControlCurrentActorCrouch", 0x200, (1, 2)),
    ):
        for action, turn, yaw, direction, player in itertools.product(
            actions,
            (-32768, -33, -1, 0, 1, 33, 32767),
            (-32768, 0, 32767),
            (0x20, 0x80),
            (False, True),
        ):
            moving = base == 0x200 or action >= 3
            forward = action == (1 if base == 0x200 else 3)
            held = (
                direction
                | ((0x10 if forward else 0x40) if moving else 0)
                | (0x800 if base == 0x200 else 0)
            )
            turning = moving or direction == (0x20 if action == 1 else 0x80)
            delta = turn
            if base == 0x200 or (action == 3 and (base == 0x100 or player)):
                delta = abs(turn) // 2 * (-1 if turn < 0 else 1)
            elif action == 4:
                delta *= 2
            expected_yaw = (
                short(yaw + (delta if direction == 0x20 else -delta))
                if turning
                else yaw
            )

            def verify(machine, result):
                assert read(machine, ROTATION + 2, "<h")[0] == expected_yaw
                assert action_state(machine) == (
                    (base + action, 1)
                    if moving
                    else (base + action, 0)
                    if turning
                    else (base, 1)
                )
                velocity = read(machine, ACTOR + 0x34, "<4h")
                assert velocity[1::2] == (-47, -12345)
                if moving:
                    sine = -machine.call("rsin", expected_yaw)
                    cosine = -machine.call("rcos", expected_yaw)
                    assert velocity[::2] == (
                        short((sine * 79 + cosine * 13) >> 12),
                        short((cosine * 79 - sine * 13) >> 12),
                    )
                else:
                    assert velocity == (31, -47, 59, -12345)
                assert not machine.random

            run_case(
                machines,
                entry,
                dict(
                    action=base + action, turn=turn, yaw=yaw, held=held, player=player
                ),
                check=verify,
            )
            count += 1
    return count


def check_priority(machines):
    count = 0
    bits = (0x8000, 0x2000, 0x800, 0x4000, 0x1000, 0x10, 0x40)
    for entry, base in (
        ("ControlCurrentActorNormal", 0),
        ("ControlCurrentActorReady", 0x100),
    ):
        for mask, previous in itertools.product(range(128), (0, 0xD000)):
            held = sum(bit for index, bit in enumerate(bits) if mask & (1 << index))
            request = None
            expected = (base, 0)
            if held & ~previous & 0x8000:
                request = "StartCurrentActorAttack"
            elif held & 0x2000:
                expected = (0x110, 1)
            elif held & 0x800:
                expected = (0x200, 1)
            elif held & ~previous & 0x4000:
                request = "StartCurrentActorJump"
            elif held & 0x1000:
                request = "StartCurrentActorItem"
            elif held & 0x10:
                expected = (base + 3, 1)
            elif held & 0x40:
                expected = (base + 4, 1)

            def verify(machine, result):
                assert action_state(machine) == expected
                assert names(machine) == ["GetCommand"] * (2 if base else 1) + (
                    [request] if request else []
                )

            run_case(
                machines,
                entry,
                dict(action=base, held=held, previous=previous),
                check=verify,
            )
            count += 1
        for status in (-32768, -1, 1, 32767, 65536, 65537):

            def verify(machine, result):
                assert action_state(machine) == (base, 0)
                assert names(machine) == ["UpdateCurrentActorStatus"] + (
                    ["GetCommand"] * (2 if base else 1) if short(status) == 0 else []
                )

            run_case(
                machines,
                entry,
                dict(action=base),
                leaves={"UpdateCurrentActorStatus": status},
                check=verify,
            )
            count += 1
        for dy in (-2147483648, -1, 1000, 1001, 2147483647):

            def verify(machine, result):
                assert action_state(machine) == ((0x703, 0) if dy > 1000 else (base, 0))
                assert names(machine) == (
                    [] if dy > 1000 else ["GetCommand"] * (2 if base else 1)
                )

            run_case(machines, entry, dict(action=base, dy=dy), check=verify)
            count += 1
    return count


def check_contacts(machines):
    count = 0
    for entry, base in (
        ("ControlCurrentActorNormal", 0),
        ("ControlCurrentActorReady", 0x100),
    ):
        for reply in (0, 1, -1):

            def ledge(machine, args):
                assert read(machine, POSITION + 4, "<i")[0] == -2346
                assert read(machine, ACTOR + 0x110, "<i")[0] == -32768
                write(machine, POSITION + 4, "<i", 12345)
                write(machine, ACTOR + 0x110, "<i", 67890)
                return reply

            def verify(machine, result):
                assert read(machine, POSITION + 4, "<i")[0] == (
                    12345 if reply else -2345
                )
                assert read(machine, ACTOR + 0x110, "<i")[0] == (
                    67890 if reply else 99999
                )
                assert names(machine) == ["ControlCurrentActorLedge"]
                assert action_state(machine) == (base + 3, 0 if reply else 1)

            run_case(
                machines,
                entry,
                dict(
                    action=base + 3, held=0x10, height=32768, ground=99999, flags=0x8000
                ),
                leaves={"ControlCurrentActorLedge": ledge},
                check=verify,
            )
            count += 1
        for material, ground, frame, player, effect, map_id in itertools.product(
            (0, 0x200, 0x400),
            (1800, 1801, 2101),
            (0, 15, 16),
            (False, True),
            (0, 18),
            (6, 8),
        ):
            calls = []
            if ground <= 2100 and frame != 16:
                if material == 0x200 and ground <= 1800:
                    calls = ["SpawnCurrentActorSplash"]
                elif material in (0x200, 0x400):
                    if player:
                        calls = ["GetTerrainEffect"] + (
                            ["SetActorAlertPosition", "PlayActorSound"]
                            if effect == 18
                            else ["PlaySoundEffect"]
                        )
                else:
                    calls = ["PlaySoundEffect" if player else "PlayActorVoice"]

            def verify(machine, result):
                assert names(machine) == calls
                assert not machine.random
                if calls == ["PlayActorVoice"]:
                    assert machine.events[0][1] == (ACTOR, 0x12 if base else 0x11)

            run_case(
                machines,
                entry,
                dict(
                    action=base + 3,
                    held=0x10,
                    flags=1,
                    material=material,
                    ground=ground,
                    frame=frame,
                    player=player,
                    map=map_id,
                ),
                leaves={"GetTerrainEffect": effect},
                check=verify,
            )
            count += 1

    # The main map-eight secret is absent even at its exact coordinate/loop.
    def verify(machine, result):
        assert read(machine, machine.symbols["ModelDepthLimit"], "<i")[0] == 0x12345678
        assert names(machine) == ["GetCommand"]

    run_case(
        machines,
        "ControlCurrentActorNormal",
        dict(position=(34000, -15000, 23000), loops=5, map=8),
        check=verify,
    )
    return count + 1


def check_ready(machines):
    count = 0
    for held in (0, 0x2000, 0x2800, 0x20F0, 0x20E0, 0x20A0, 0x2080):
        expected = {
            0: 0,
            0x2000: 0x110,
            0x2800: 0x200,
            0x20F0: 0x111,
            0x20E0: 0x112,
            0x20A0: 0x113,
            0x2080: 0x114,
        }[held]

        def verify(machine, result):
            assert action_state(machine) == (expected, 0 if held == 0x2000 else 1)
            assert names(machine) == (["GetModelWorldPoint"] if not held else [])

        run_case(
            machines,
            "ControlCurrentActorReady",
            dict(action=0x110, held=held),
            check=verify,
        )
        count += 1
    for action, loops, water, flags, held in itertools.product(
        range(0x111, 0x115),
        (0, 1),
        (-1, 50),
        (0, 0x40),
        (0, 0x2000, 0xC000),
    ):
        calls = ["StartCurrentActorJump"] if action < 0x113 and held & 0x4000 else []
        if loops and not held & 0x2000:
            calls += ["GetModelWorldPoint"]
        calls += (
            ["SpawnCurrentActorSplash"] * 2
            if water != -1
            else ["SpawnMovementTrail", "PlayActorVoice"]
        )
        if flags and held & 0x8000:
            calls += ["StartCurrentActorAttack"]

        def verify(machine, result):
            expected = 0x110 if held & 0x2000 else 0x100 if flags else 0
            assert action_state(machine) == ((expected, 1) if loops else (action, 0))
            assert names(machine) == calls

        run_case(
            machines,
            "ControlCurrentActorReady",
            dict(
                action=action, loops=loops, water=water, flags=flags, held=held, frame=1
            ),
            check=verify,
        )
        count += 1
    for frame, loops, held, carried in itertools.product(
        (-1, 0), (-1, 0), (0, 0x2000, 0x2030, 0x2080), (0, 0xB09)
    ):

        def verify(machine, result):
            returned = frame < 0 or (held & 0x2000 and carried == 0xB09)
            assert action_state(machine) == ((0x120, 0) if returned else (0, 1))
            assert names(machine) == ([] if returned else ["GetModelWorldPoint"])
            if frame >= 0:
                assert read(machine, ACTOR + 0x7C, "<h")[0] == (
                    0 if held & 0xB0 else -1
                )
            assert not machine.random

        run_case(
            machines,
            "ControlCurrentActorReady",
            dict(
                action=0x120,
                frame=frame,
                loops=loops,
                held=held,
                carried=carried,
                map=12,
                position=(-16000, -2345, 78000),
            ),
            check=verify,
        )
        count += 1
    for kind, sequence in itertools.product((0, 1, 2), (93, 94, 32767)):

        def verify(machine, result):
            assert action_state(machine) == ((0x100, 0) if kind == 2 else (0x701, 1))

        run_case(
            machines,
            "ControlCurrentActorReady",
            dict(
                action=0x100,
                held=0x2000,
                flags=0x40,
                history=[0x2000, 0x2000, 0, 0, 0, 0, 0],
                kind=kind,
                sequence=sequence,
            ),
            check=verify,
        )
        count += 1
    return count


def check_crouch(machines):
    count = 0
    bits = (0x8000, 0x2000, 0x800, 0x1000, 0x10, 0x40, 0x20, 0x80)
    for mask, previous in itertools.product(range(256), (0, 0xA000)):
        held = sum(bit for index, bit in enumerate(bits) if mask & (1 << index))
        calls = ["GetTerrainHeight"]
        expected = (0x205, 0)
        if not held & 0x800:
            expected = (0, 1)
        elif held & ~previous & 0x8000:
            calls += ["StartCurrentActorAttack"]
        elif held & 0x2000 and not previous & 0x2000:
            calls += ["StartCurrentActorCarry"]
        elif held & 0x2000 and held & 0xF0:
            expected = (
                next(
                    action
                    for bit, action in (
                        (0x10, 0x210),
                        (0x40, 0x211),
                        (0x20, 0x212),
                        (0x80, 0x213),
                    )
                    if held & bit
                ),
                1,
            )
        else:
            calls += ["TryEnterCurrentActorWall"]
            if held & 0x1000:
                calls += ["StartCurrentActorItem"]
            elif held & 0x10:
                expected = (0x201, 1)
            elif held & 0x40:
                expected = (0x202, 1)

        def verify(machine, result):
            assert action_state(machine) == expected
            assert names(machine) == calls

        run_case(
            machines,
            "ControlCurrentActorCrouch",
            dict(action=0x205, held=held, previous=previous),
            check=verify,
        )
        count += 1
    for width, offset, next_material, held in itertools.product(
        (0, 400, 32768, 65535), (-1, 0, 1), (0, 0x200), (0x810, 0x2810)
    ):
        stop = bool((offset > 0 or next_material) and not held & 0x2000)

        def verify(machine, result):
            assert read(machine, machine.symbols["CurrentInput"], "<H")[0] == (
                held & ~0x50 if stop else held
            )
            assert read(machine, ACTOR + 0x34, "<4h") == (
                (0, -47, 0, -12345) if stop else (31, -47, 59, -12345)
            )
            assert action_state(machine) == (
                (0x210, 1) if held & 0x2000 else (0x205, 0) if stop else (0x201, 1)
            )

        run_case(
            machines,
            "ControlCurrentActorCrouch",
            dict(
                action=0x205,
                held=held,
                previous=0x2000,
                width=width,
                height_reply=-2345 + short(width) + offset,
                next_material=next_material,
            ),
            check=verify,
        )
        count += 1
    for action, loops, armed, water in itertools.product(
        (0x210, 0x211, 0x212, 0x213, 0x220), (-1, 0, 1), (False, True), (-1, 50)
    ):

        def verify(machine, result):
            root = action == 0x220 and loops > 0
            calls = ["GetModelWorldPoint"] if root else []
            if loops > 0 and armed:
                calls += ["StartCurrentActorAttack"]
            calls += ["SpawnCurrentActorSplash" if water != -1 else "PlayActorVoice"]
            assert names(machine) == calls
            assert action_state(machine) == (
                (0x200, 1) if loops > 0 and not armed else (action, 0)
            )
            assert read(machine, ROTATION + 2, "<h")[0] == (
                short(32760 + 2048) if root else 32760
            )
            if root:
                assert read(machine, POSITION, "<3i") == (
                    -2147483648,
                    -2345,
                    2147483647,
                )
                assert read(machine, MODEL + 0x5C + 0x52, "<h")[0] == -123
            assert read(machine, ACTOR + 0x34, "<4h") == (31, -47, 59, -12345)

        run_case(
            machines,
            "ControlCurrentActorCrouch",
            dict(
                action=action,
                loops=loops,
                flags=0x20000 | (0x40 if armed else 0),
                held=0x8800,
                previous=0x8000,
                ground=1799,
                water=water,
                frame=1,
            ),
            check=verify,
        )
        count += 1
    # Trial never runs the campaign corpse search at the blend-start frame.
    run_case(
        machines,
        "ControlCurrentActorCrouch",
        dict(action=0x200, frame=-3, held=0x800),
        check=lambda machine, result: assert_no_loot(machine),
    )
    return count + 1


def assert_no_loot(machine):
    assert names(machine) == [
        "GetCommand",
        "GetTerrainHeight",
        "TryEnterCurrentActorWall",
    ]


def check_carried(machines):
    # Animation timing, root poses and collision-free positions are supplied
    # between ticks. Actual pad history, the retail handler table, controllers,
    # recovery, action wrappers, velocity and final item consumption execute.
    def motion(machine, args):
        write(machine, args[0], "<3h", short(args[1]), 0, 0)
        return 7

    def root(machine, args):
        x, y, z = read(machine, POSITION, "<3i")
        write(machine, OUTPUT, "<3i", signed(x + 3), y, signed(z - 4))
        return OUTPUT

    pattern = (
        0x10,
        0x30,
        0x10,
        0,
        0x810,
        0x830,
        0x800,
        0,
        0x2000,
        0x2010,
        0x2000,
        0,
        0x8000,
        0x4000,
        0,
        0,
    )
    count, visited = 0, set()
    for initial in (0, 0x100, 0x200):
        for machine in machines:
            setup(machine, action=initial, selected=4, stock=4)
            machine.leaves.pop("GetCommand")
            machine.leaves.pop("StartCurrentActorItem")
            machine.leaves["UpdateMotion"] = motion
            machine.leaves["GetModelWorldPoint"] = root
        for tick in range(64):
            states = []
            for machine in machines:
                machine.events.clear()
                frame, loop = read(machine, ACTOR + 0x7A, "<2h")
                frame += 1
                if frame >= 8:
                    frame = 0
                    loop = short(loop + 1)
                write(machine, ACTOR + 0x7A, "<2h", frame, loop)
                vx, _, vz = read(machine, ACTOR + 0x34, "<3h")
                x, y, z = read(machine, POSITION, "<3i")
                write(machine, POSITION, "<3i", signed(x + vx), y, signed(z + vz))
                machine.call("UpdatePadHistory", ACTOR + 0xF0, pattern[tick // 4])
                visited.add(read(machine, ACTOR + 5, "<B")[0])
                assert machine.call("DispatchCurrentActorState") == 0
                assert read(machine, ACTOR + 5, "<B")[0] in (0, 1, 2)
                assert read(machine, ACTOR + 8, "<h")[0] == 50
                assert not machine.random
                states.append(observed(machine))
            same(states, ("carried trial controls", initial, tick))
            count += 1
        states = []
        for machine in machines:
            machine.events.clear()
            machine.call("ChangeCurrentActorAction", 0, 1)
            machine.call("UpdatePadHistory", ACTOR + 0xF0, 0)
            machine.call("UpdatePadHistory", ACTOR + 0xF0, 0x1000)
            assert machine.call("DispatchCurrentActorState") == 0
            assert action_state(machine) == (0x802, 1)
            assert read(machine, ACTOR + 5, "<B")[0] == 8
            assert read(machine, ACTOR + 0x154, "<B")[0] == 3
            states.append(observed(machine))
        same(states, ("carried trial item entry", initial))
        count += 1
    assert visited == {0, 1, 2}
    return count


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before controller checks")
    symbols, gp = bindings(), int(spec["gp"], 0)
    sources = independent_sources(symbols)
    machines = [
        ControlMachine(original, symbols, gp),
        ControlMachine(rebuilt, symbols, gp),
        ControlMachine(original, symbols, gp, sources),
    ]
    counts = {
        "stealth": check_stealth(machines),
        "status": check_status(machines),
        "items": check_items(machines),
        "commands": check_commands(machines),
        "turning": check_turning(machines),
        "standing priority": check_priority(machines),
        "contacts": check_contacts(machines),
        "ready states": check_ready(machines),
        "crouch states": check_crouch(machines),
        "carried dispatch ticks": check_carried(machines),
    }
    print(
        f"TRIAL actor controls: {sum(counts.values())} cases pass retail/rebuilt/independent C; {counts}; returning ABI/guards"
    )


if __name__ == "__main__":
    main()
