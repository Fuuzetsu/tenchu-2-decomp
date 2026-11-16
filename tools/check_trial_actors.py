#!/usr/bin/env python3
"""Check shared TRIAL actor controllers against retail and independent C.

Owned actor/model/clip records follow the existing action, recovery, jump,
wall and equipment fixtures. Selection, command, root-coordinate and external
action leaves are supplied. The executable's arithmetic, movement and collision
registration run normally. This is not trial gameplay or rendering validation.
"""

import hashlib
import itertools
import json

import unicorn
from unicorn import mips_const as mips

from check_actor_setup import model_header, read, write
from check_geometry import ROOT, short
from check_graphics import get, put
from check_motion import divide
from check_trial_engine import TrialMachine, bindings, independent_sources, same

ACTOR, OTHER, MODEL, RESOURCE = 0x80100000, 0x80100400, 0x80110000, 0x80120000
POSITION, ROTATION, STATS, OUTPUT = 0x80130000, 0x80130020, 0x80140000, 0x80150000
CLIP = RESOURCE + 0x100
REGIONS = (
    (ACTOR, 360),
    (OTHER, 360),
    (MODEL, 0x400),
    (RESOURCE, 0x300),
    (POSITION, 16),
    (ROTATION, 8),
    (STATS, 32),
    (OUTPUT, 32),
)
LEAVES = {
    "UpdateMotion": 2,
    "OverlayMotion": 3,
    "GetCommand": 1,
    "GetModelWorldPoint": 2,
    "ControlCurrentActorLedge": 0,
    "PlayActorVoice": 2,
    "SetPadVibration": 4,
    "SpawnCurrentActorSplash": 1,
    "SpawnActorCaltrops": 1,
    "ThrowActorGrenade": 2,
    "ThrowActorSleepingBomb": 2,
    "ThrowActorSmokeBomb": 1,
    "ThrowActorPoisonedRice": 1,
}


class ActorMachine(TrialMachine):
    def __init__(self, image, symbols, gp, sources=None):
        self.leaves, self.events = {}, []
        super().__init__(image, symbols, gp, sources)
        self.leaf_names = {symbols[name]: name for name in LEAVES}
        for address in self.leaf_names:
            if address not in self.redirects:
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
                )

    def redirect(self, cpu, address, size, data):
        if self.leaf_names.get(address) in self.leaves:
            self.boundary(cpu, address, size, data)
        else:
            super().redirect(cpu, address, size, data)

    def boundary(self, cpu, address, size, data):
        name = self.leaf_names[address]
        if name not in self.leaves:
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(LEAVES[name]))
        self.events.append((name, args))
        replies = self.leaves[name]
        if isinstance(replies, list):
            if not replies:
                raise ValueError(f"unexpected extra TRIAL leaf: {name}")
            result = replies.pop(0)
        else:
            result = replies
        for register in [mips.UC_MIPS_REG_V1] + [
            mips.UC_MIPS_REG_T0 + i for i in range(8)
        ]:
            cpu.reg_write(register, 0xA5A50000 + register)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def initialize(
    machine,
    *,
    action=0x100,
    frame=0,
    loops=0,
    flags=0,
    health=100,
    height=1800,
    width=400,
    held=0,
    player=True,
):
    symbols = machine.symbols
    machine.leaves, machine.events = {}, []
    for address, size in REGIONS:
        put(machine, address - 8, b"\x69" * 8 + bytes(size) + b"\x96" * 8)
    write(
        machine,
        ACTOR,
        "<I4B2h2H",
        flags,
        0,
        (action >> 8) & 255,
        0,
        100,
        health,
        100,
        width,
        height,
    )
    write(machine, ACTOR + 0x2C, "<2I", POSITION, ROTATION)
    write(machine, ACTOR + 0x34, "<4h", 31, -47, 59, -12345)
    write(machine, ACTOR + 0x60, "<I", MODEL)
    write(
        machine,
        ACTOR + 0x78,
        "<4h5I",
        short(action),
        frame,
        loops,
        4,
        0x12345678,
        CLIP,
        MODEL,
        0,
        RESOURCE + 0x200,
    )
    write(machine, ACTOR + 0xF0, "<2H", held, 0)
    write(machine, ACTOR + 0x110, "<i", 0)
    write(machine, ACTOR + 0x11C, "<I", RESOURCE + 0x80)
    write(machine, MODEL, "<I", RESOURCE)
    put(machine, RESOURCE, model_header([(0, 0, 0, -1)] * 4))
    for index in range(4):
        write(machine, MODEL + 0x5C + index * 88 + 0x56, "<h", -1)
    write(machine, CLIP, "<6h", 7, 30, 4, 4, 79, -13)
    write(machine, POSITION, "<4i", 1001, -2345, 6789, 1234)
    write(machine, ROTATION, "<4h", -32768, 12345, 32767, -77)
    write(machine, OUTPUT, "<4i", -2147483648, 987654, 2147483647, -1)
    put(machine, symbols["CurrentActor"], bytes(48))
    for name, value in (
        ("CurrentActor", ACTOR),
        ("CurrentActorPosition", POSITION),
        ("CurrentActorMotion", ACTOR + 0x78),
        ("CurrentActorRotation", ROTATION),
        ("CurrentActorVelocity", ACTOR + 0x34),
        ("MissionStats", STATS),
        ("PlayerActor", ACTOR if player else OTHER),
        ("CameraActor", 0),
        ("CameraMode", 0),
        ("ConcealmentMode", 0),
        ("GameTick", 1),
        ("PadCommands", 0),
    ):
        write(machine, symbols[name], "<I", value)
    write(machine, symbols["CurrentInput"], "<H2h", held, short(action), -1234)
    write(machine, symbols["LedgeCheckResult"], "<h", 0)
    write(machine, symbols["ActorCollisionCount"], "<h", 0)
    put(
        machine,
        symbols["ActorCollisions"] - 8,
        b"\x69" * 8 + bytes(64 * 48) + b"\x96" * 8,
    )


def snapshot(machine):
    regions = REGIONS + ((machine.symbols["ActorCollisions"], 64 * 48),)
    for address, size in regions:
        if (
            get(machine, address - 8, 8) != b"\x69" * 8
            or get(machine, address + size, 8) != b"\x96" * 8
        ):
            raise ValueError(f"TRIAL actor changed a buffer guard at {address:#x}")
    return (
        tuple(get(machine, address, size) for address, size in regions),
        get(machine, machine.symbols["CurrentActor"], 48),
        get(machine, machine.symbols["ActorCollisionCount"], 2),
        get(machine, machine.symbols["PadCommands"], 4),
        get(machine, machine.symbols["LedgeCheckResult"], 2),
        tuple(machine.events),
        tuple(machine.published),
    )


def action_state(machine):
    return read(machine, machine.symbols["CurrentAction"], "<2h")


def check_actions(machines):
    # Selection replies and expected fallback outcomes from check_actor_actions.
    scenarios = (
        (0x900, 0x900, (), False, 0x900),
        (0x900, 0x901, (7,), False, 0x901),
        (0x900, 0x901, (-1,), True, -1),
        (0x900, 0x110, (-1, 3), False, 0),
        (0x900, 0x110, (-1, -1), False, -1),
        (0x900, 0x110, (-1, 3), True, 0x100),
        (0x900, 0x110, (-1, -1), True, 0x100),
        (0, 0x8000, (3,), False, -32768),
    )
    checked = 0
    for row, mode, player, wrapper in itertools.product(
        scenarios, (-1, 0, 1), (False, True), (False, True)
    ):
        old, action, replies, drawn, expected = row
        results = []
        for machine in machines:
            initialize(machine, action=old, flags=0x40 if drawn else 0, player=player)
            machine.leaves = {"UpdateMotion": list(replies)}
            write(machine, STATS + 10, "<H", 65535)
            # Contact reset runs actual C, with no active weapon parts/trails.
            write(machine, machine.symbols["AttackDefinitions"], "<I", RESOURCE)
            if wrapper:
                result = machine.call("SetActorAction", ACTOR, action, mode)
            else:
                result = machine.call("ChangeCurrentActorAction", action, mode)
            if result != expected or machine.leaves["UpdateMotion"]:
                raise ValueError(f"TRIAL action selection/fallback differs: {row}")
            changed = short(action) != old and result != -1
            if read(machine, STATS + 10, "<H")[0] != (
                (65535 + (changed and player)) & 65535
            ):
                raise ValueError("TRIAL player effort counter/wrap differs")
            results.append(snapshot(machine))
        same(results, ("action", row, mode, player, wrapper))
        checked += 1
    for frame, action, reply in itertools.product(
        (-32768, -1, 3, 4, 32767), (0x901, -32768, 0x10901), (-1, 7)
    ):
        results = []
        for machine in machines:
            initialize(machine, action=0x900, frame=frame)
            machine.leaves = {"OverlayMotion": [reply] if frame < 4 else []}
            result = machine.call("OverlayCurrentActorAction", action)
            expected = short(action) if frame < 4 and reply >= 0 else -1
            if result != expected or machine.leaves["OverlayMotion"]:
                raise ValueError("TRIAL overlay frame gate or reply differs")
            results.append(snapshot(machine))
        same(results, ("overlay", frame, action, reply))
        checked += 1
    return checked


def check_recovery(machines):
    checked = 0
    for state, health, drawn, held in itertools.product(
        range(12), (0, 1), (False, True), (0, 0x800)
    ):
        results = []
        for machine in machines:
            initialize(
                machine,
                action=state << 8,
                health=health,
                flags=0x40 if drawn else 0,
                held=held,
            )
            machine.leaves = {"GetModelWorldPoint": OUTPUT}
            machine.call("RecoverCurrentActor")
            expected = (
                0xB00 if health == 0 else 0x200 if held else 0x100 if drawn else 0
            )
            if action_state(machine) != (expected, 1):
                raise ValueError("TRIAL recovery action priority differs")
            if read(machine, ROTATION, "<4h") != (0, 12345, 0, -77):
                raise ValueError("TRIAL recovery changed yaw or retained padding")
            rooted = state in (0, 1, 9)
            if read(machine, POSITION, "<4i") != (
                (-2147483648, -2345, 2147483647, 1234)
                if rooted
                else (1001, -2345, 6789, 1234)
            ):
                raise ValueError("TRIAL recovery root-coordinate gate differs")
            results.append(snapshot(machine))
        same(results, ("recovery", state, health, drawn, held))
        checked += 1
    return checked


def check_jump(machines):
    checked = 0
    for action, frame, loops, flags in itertools.product(
        (0x600, 0x606, 0x607),
        (-32768, -1, 0, 1, 2, 3, 32767),
        (-1, 0, 1),
        (0, 0x10000, 0x4000, 0x14000),
    ):
        results = []
        for machine in machines:
            initialize(machine, action=action, frame=frame, loops=loops, flags=flags)
            machine.call("ControlCurrentActorJump")
            results.append(snapshot(machine))
        same(results, ("jump", action, frame, loops, flags))
        checked += 1
    return checked


def check_wall_ledge(machines):
    checked = 0
    for action, loops, frame, item in itertools.product(
        (0x2FF, 0x300, 0x301, 0x302, 0x310, 0x311, 0x312),
        (-1, 0, 1),
        (0, 20),
        (5, 6, 10, 11, 18, 0),
    ):
        results = []
        for machine in machines:
            initialize(machine, action=action, loops=loops, frame=frame, held=0x800)
            write(machine, ACTOR + 0x1B, "<B", item)
            machine.leaves = {
                "GetCommand": -1,
                **{
                    name: 0
                    for name in LEAVES
                    if name.startswith(("ThrowActor", "SpawnActor"))
                },
            }
            machine.call("ControlCurrentActorWall")
            throws = [
                name
                for name, _ in machine.events
                if name.startswith(("ThrowActor", "SpawnActor"))
            ]
            expected = []
            if action in (0x310, 0x311) and loops <= 0 and frame == 20:
                expected = {
                    5: ["SpawnActorCaltrops"],
                    6: ["ThrowActorGrenade"],
                    10: ["ThrowActorSmokeBomb"],
                    11: ["ThrowActorPoisonedRice"],
                    18: ["ThrowActorSleepingBomb"],
                }.get(item, [])
            if throws != expected:
                raise ValueError(
                    "TRIAL wall switch table selected the wrong item helper"
                )
            results.append(snapshot(machine))
        same(results, ("wall", action, loops, frame, item))
        checked += 1
    for action, loops, frame, held in itertools.product(
        (0x3FF, 0x400, 0x401, 0x402, 0x403, 0x410, 0x411),
        (0, 1),
        (-1, 15, 40),
        (0, 0x10, 0x40),
    ):
        results = []
        for machine in machines:
            initialize(machine, action=action, loops=loops, frame=frame, held=held)
            machine.leaves = {
                "ControlCurrentActorLedge": 0,
                "PlayActorVoice": 0,
                "GetModelWorldPoint": OUTPUT,
            }
            machine.call("UpdateCurrentActorLedge")
            results.append(snapshot(machine))
        same(results, ("ledge", action, loops, frame, held))
        checked += 1
    return checked


def check_body_collision(machines):
    checked = 0
    for width, height, health in itertools.product(
        (0, 1, 399, 32768, 65535), (0, 1801, 32768, 65535), (0, 1)
    ):
        results = []
        for machine in machines:
            initialize(machine, width=width, height=height, health=health)
            pool = machine.symbols["ActorCollisions"]
            for _ in range(2):
                machine.call("SetActorCollision", ACTOR, 1)
            half_width, half_height = divide(short(width), 2), divide(short(height), 2)
            if health == 0:
                half_height = divide(half_height, 4)
            if read(machine, pool + 0x1C, "<3h") != (
                half_width,
                half_height,
                half_width,
            ):
                raise ValueError("TRIAL body collision lost signed-short dimensions")
            if (
                read(machine, pool + 0x24, "<I")[0] != ACTOR
                or read(machine, pool + 0x1A, "<H")[0] != 0x2000
            ):
                raise ValueError("TRIAL body collision owner or type differs")
            machine.call("SetActorCollision", ACTOR, 0)
            if (
                read(machine, pool + 0x1A, "<H")[0] != 0x2400
                or read(machine, MODEL + 0x5C + 0x56, "<h")[0] != -1
            ):
                raise ValueError("TRIAL body collision removal differs")
            results.append(snapshot(machine))
        same(results, ("body collision", width, height, health))
        checked += 1
    return checked


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before actor checks")
    symbols, gp = bindings(), int(spec["gp"], 0)
    sources = independent_sources(symbols)
    machines = [
        ActorMachine(original, symbols, gp),
        ActorMachine(rebuilt, symbols, gp),
        ActorMachine(original, symbols, gp, sources),
    ]
    counts = {
        "actions": check_actions(machines),
        "recovery": check_recovery(machines),
        "jump": check_jump(machines),
        "wall/ledge": check_wall_ledge(machines),
        "body collision": check_body_collision(machines),
    }
    print(
        f"TRIAL actors: {sum(counts.values())} owned cases pass retail/rebuilt/independent C; {counts}; returning ABI/guards"
    )


if __name__ == "__main__":
    main()
