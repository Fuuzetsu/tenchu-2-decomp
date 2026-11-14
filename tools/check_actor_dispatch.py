#!/usr/bin/env python3
"""Check state dispatch and reuse the existing JP dispatch-oracle records.

Owned cases isolate priority, breathing, camera gates and action boundaries.
Private replay executes the falling/water helpers with the old oracle's
state, damage, motion, ledge, recovery, dimensions, item and audio boundaries.
These are instruction checks, not ordinary-play input replay.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from check_actor_actions import CHANGE, CURRENT, PLAYER
from check_actor_setup import read, write
from check_actor_update import ACTOR, MODEL, POSITION, ROTATION, CONTEXT
from check_geometry import ROOT, Machine, short, signed
from check_graphics import get, put

DISPATCH = 0x8001EE58
DAMAGE, FALLING, WATER = 0x800202BC, 0x80021DE8, 0x80022998
LEDGE, RECOVER, SPLASH = 0x80021F5C, 0x8001F628, 0x8002D63C
VOICE, SOUND, VIBRATION = 0x8001EC68, 0x8001ECB4, 0x80016634
NEXT_ITEM, DIMENSIONS = 0x800518CC, 0x8002F11C
STATE_TABLE = 0x80083500
INPUT, ACTION, SPEED = 0x8008EAD8, 0x8008EADA, 0x8008EADC
TICK, SCRIPT, CAMERA, CAMERA_ACTOR = 0x8008EAA4, 0x8008E974, 0x8008EBC8, 0x8008EBD4
DIMENSION_RESULT, CLIP = 0x801E1000, 0x80160000


class DispatchMachine(Machine):
    def __init__(self, image):
        super().__init__(image)
        self.states = read(self, STATE_TABLE, "<12I")
        self.row = {}
        self.calls = []
        self.arguments = []
        self.stub_environment = True
        for address in set(self.states) | {
            CHANGE,
            DAMAGE,
            FALLING,
            WATER,
            LEDGE,
            RECOVER,
            SPLASH,
            VOICE,
            SOUND,
            VIBRATION,
            NEXT_ITEM,
            DIMENSIONS,
        }:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def request(self, action, speed):
        write(self, ACTION, "<2h", short(action), short(speed))

    def boundary(self, cpu, address, size, data):
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4))
        result = 0
        if address in (FALLING, WATER):
            if not self.stub_environment:
                return
            self.calls.append(["fall" if address == FALLING else "water"])
            self.request(0x702 if address == FALLING else 0x510, 1)
            result = self.row.get("water_reply", 0)
        elif address in self.states:
            self.calls.append(["state", read(self, ACTOR + 5, "<B")[0]])
            if "request" in self.row:
                self.request(*self.row["request"])
            elif read(self, INPUT, "<H")[0] & 0x8000:
                self.request(0x900, 1)
        elif address == CHANGE:
            self.calls.append(["motion", args[0] & 65535, short(args[1])])
            if self.row.get("apply_motion"):
                write(self, ACTOR + 0x78, "<h", short(args[0]))
                write(self, ACTOR + 5, "<B", (args[0] >> 8) & 255)
        elif address == DAMAGE:
            self.calls.append(["damage"])
            self.request(0xA01, 1)
        elif address == LEDGE:
            self.calls.append(["ledge"])
        elif address == RECOVER:
            self.calls.append(["recover"])
            self.request(0x100, 1)
        elif address == SPLASH:
            self.calls.append(["splash", args[0]])
        elif address == VOICE:
            self.calls.append(["voice", args[1]])
        elif address == SOUND:
            self.calls.append(["sound", args[1]])
        elif address == VIBRATION:
            self.calls.append(["rumble", signed(args[2])])
        elif address == NEXT_ITEM:
            self.calls.append(["item", args[1]])
        elif address == DIMENSIONS:
            result = DIMENSION_RESULT
        self.arguments.append((address, args))
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def case(**changes):
    row = dict(
        action=0x100,
        kind=0,
        flags=0,
        health=100,
        max_health=100,
        breath=100,
        tick=0,
        position=[1000, -1000, 2000],
        rotation=[111, 222, 333],
        velocity=[12, -34, 56],
        loops=0,
        height=1800,
        ground=0,
        model_height=1700,
        water=0,
        player=True,
        camera_actor=True,
        camera=0,
        script=0,
        input=0,
        previous=0,
        frame=7,
        clip_duration=31,
    )
    row.update(changes)
    return row


def initialize(machine, row):
    machine.row = row
    machine.calls.clear()
    machine.arguments.clear()
    put(machine, ACTOR, b"\x35" * 376)
    put(machine, MODEL, b"\x51" * 0x800)
    put(machine, CLIP, bytes(128))
    write(machine, CLIP + 2, "<h", row.get("clip_duration", 31))
    write(machine, ACTOR, "<I", row["flags"])
    write(machine, ACTOR + 4, "<2B", row["kind"], row.get("state", row["action"] >> 8))
    write(machine, ACTOR + 7, "<B", row["breath"])
    write(machine, ACTOR + 8, "<2h", row["health"], row.get("max_health", 100))
    write(machine, ACTOR + 0xE, "<h", row["height"])
    write(machine, ACTOR + 0x2C, "<2I", POSITION, ROTATION)
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, ACTOR + 0x60, "<I", MODEL)
    write(
        machine,
        ACTOR + 0x78,
        "<4h5I",
        row["action"],
        row["frame"],
        row["loops"],
        20,
        0x12345,
        CLIP,
        MODEL,
        0,
        MODEL + 0x1800,
    )
    write(machine, ACTOR + 0xF0, "<2h", short(row["input"]), short(row["previous"]))
    write(machine, ACTOR + 0x110, "<i", row["ground"])
    write(machine, POSITION, "<4i", *row["position"], 1234)
    write(machine, ROTATION, "<4h", *row["rotation"], -1234)
    for address, pointer in zip(
        CONTEXT, (ACTOR, POSITION, ACTOR + 0x78, ROTATION, ACTOR + 0x34)
    ):
        write(machine, address, "<I", pointer)
    write(machine, CURRENT + 4, "<2i", 1000, -1000)
    write(machine, CURRENT + 0x1C, "<i", row["water"])
    write(machine, INPUT, "<3H", 0x5555, 0xAAAA, 0x5555)
    write(machine, DIMENSION_RESULT, "<4h", 111, row["model_height"], 333, 444)
    for address, value in (
        (PLAYER, ACTOR if row["player"] else 0),
        (CAMERA_ACTOR, ACTOR if row["camera_actor"] else 0),
        (CAMERA, row["camera"]),
        (TICK, row["tick"]),
        (SCRIPT, row["script"]),
    ):
        write(machine, address, "<I", value & 0xFFFFFFFF)


def run(machines, row, entry=DISPATCH):
    snapshots = []
    for machine in machines:
        initialize(machine, row)
        if entry != DISPATCH:
            write(machine, INPUT, "<H", row["input"])
            write(machine, ACTION, "<2h", row["action"], -1234)
        returned = machine.call(entry)
        if entry == DISPATCH and returned != 0:
            raise ValueError("dispatch did not return zero")
        observation = dict(
            action=read(machine, ACTION, "<h")[0],
            mode=read(machine, SPEED, "<h")[0],
            input=read(machine, INPUT, "<H")[0],
            health=read(machine, ACTOR + 8, "<h")[0],
            breath=read(machine, ACTOR + 7, "<B")[0],
            height=read(machine, ACTOR + 0xE, "<h")[0],
            position=list(read(machine, POSITION, "<3i")),
            rotation=list(read(machine, ROTATION, "<3h")),
            velocity=list(read(machine, ACTOR + 0x34, "<3h")),
            frame=read(machine, ACTOR + 0x7A, "<h")[0],
            mask=read(machine, ACTOR + 0x80, "<I")[0],
            camera=read(machine, CAMERA, "<i")[0],
            calls=list(machine.calls),
        )
        if entry == WATER:
            observation["returned"] = returned
        snapshots.append(
            (
                observation,
                list(machine.arguments),
                get(machine, ACTOR, 376),
                get(machine, POSITION, 40),
                get(machine, MODEL, 0x800),
                get(machine, CURRENT, 48),
            )
        )
    if snapshots[0] != snapshots[1]:
        raise ValueError(
            f"original/rebuilt dispatch buffers or call sequence differs: {row}"
        )
    return snapshots[0][0]


def check_priority(machines):
    count = 0
    for flags, reply in itertools.product(
        (0, 0x1000, 0x2000, 0x3000, 0x80000, 0x81000, 0x82000, 0x83000),
        (0, 1, -1, 32768, 65536),
    ):
        result = run(machines, case(flags=flags, water_reply=reply, input=0x8000))
        first = (
            "damage"
            if flags & 0x80000
            else "fall"
            if flags & 0x1000
            else "water"
            if flags & 0x2000
            else None
        )
        expected = [[first]] if first else []
        early = first == "water" and short(reply) != 0
        if not early:
            expected += [["state", 1], ["motion", 0x900, 1]]
        if result["calls"] != expected:
            raise ValueError(
                "damage/fall/water priority or signed-short early return differs"
            )
        count += 1
    for requested, speed in itertools.product(
        (0x100, 0x900, -32768), (-32768, -1, 0, 1, 32767)
    ):
        result = run(machines, case(request=(requested, speed)))
        expected = [["state", 1]]
        if requested != 0x100 or speed != 0:
            expected.append(["motion", requested & 65535, speed])
        if result["calls"] != expected:
            raise ValueError("state handler action/speed commit gate differs")
        count += 1
    return count


def check_breathing(machines):
    count = 0
    for action, breath, tick, health in itertools.product(
        (0x100, 0x500, 0x530, 0x534, 0x535, 0x536, 0xA04, 0xA16, 0xB08),
        (0, 1, 2, 99, 100, 255),
        (-0x80000000, -30, -3, 0, 1, 6, 10, 30),
        (-32768, 0, 1, 100),
    ):
        row = case(
            action=action,
            breath=breath,
            tick=tick,
            health=health,
            max_health=-32768,
            model_height=32760,
        )
        result = run(machines, row)
        expected_breath, expected_health = breath, health
        rumble = None
        drowned = False
        if action >> 8 == 5 or breath != 100:
            if action in (0x530, 0x534, 0x535, 0xA04, 0xA16):
                drains = int(action in (0xA04, 0xA16)) + int(
                    tick % (6 if action == 0x534 else 10) == 0
                )
                expected_breath = max(0, breath - drains)
                if expected_breath == 0 and tick % 3 == 0:
                    rumble = short((-32768 - health) * 2)
                    expected_health = short(health - 1)
                    drowned = expected_health <= 0
                    if drowned:
                        expected_health = 0
            elif action != 0xB08 and tick % 3 == 0:
                expected_breath = min((breath + 1) & 255, 100)
        if (result["breath"], result["health"], result["height"]) != (
            expected_breath,
            expected_health,
            short(32760 + 200) if drowned else row["height"],
        ):
            raise ValueError(
                f"breath/health narrowing, periodic drain or death sizing differs: {row}"
            )
        expected_calls = []
        if rumble is not None:
            expected_calls.append(["rumble", rumble])
            for machine in machines:
                args = [a for at, a in machine.arguments if at == VIBRATION]
                if args != [(0, 1, rumble & 0xFFFFFFFF, 5)]:
                    raise ValueError(
                        "drowning rumble arguments differ before motor-byte narrowing"
                    )
        if drowned:
            expected_calls.append(["motion", 0xB08, 1])
        expected_calls.append(["state", action >> 8])
        if drowned:
            expected_calls.append(["motion", 0xB08, 1])
        if result["calls"] != expected_calls:
            raise ValueError(
                "breathing, immediate death action and final action ordering differs"
            )
        count += 1
    for player, apply_motion in itertools.product((False, True), (False, True)):
        result = run(
            machines,
            case(
                action=0x530,
                health=1,
                breath=0,
                player=player,
                apply_motion=apply_motion,
            ),
        )
        expected = [["state", 5]]
        if player:
            expected = [
                ["rumble", 198],
                ["motion", 0xB08, 1],
                ["state", 11 if apply_motion else 5],
                ["motion", 0xB08, 1],
            ]
        if result["calls"] != expected:
            raise ValueError(
                "player-only breathing or nonzero speed action recommit differs"
            )
        count += 1
    return count


def check_camera(machines):
    count = 0
    for camera_actor, camera, script, held, previous in itertools.product(
        (False, True),
        (0, 6, 20, 65542),
        (0, 3, 65539),
        (0xF0, 0x1F0, 0x2F0, 0x3F0, 0xFFFF),
        (0, 0x100, 0x200, 0x300),
    ):
        result = run(
            machines,
            case(
                camera_actor=camera_actor,
                camera=camera,
                script=script,
                input=held,
                previous=previous,
            ),
        )
        filtered = held
        if camera_actor:
            if script == 3:
                filtered = 0
            if camera in (6, 20):
                filtered &= ~0xF0
        expected = []
        if camera_actor and filtered & ~previous & 0x300:
            expected = [["item", 0 if filtered & 0x100 else 1], ["sound", 5]]
        expected += [["state", 1]]
        if filtered & 0x8000:
            expected.append(["motion", 0x900, 1])
        if result["input"] != filtered or result["calls"] != expected:
            raise ValueError(
                "camera/script word-width, input filtering or item edge/direction differs"
            )
        for machine in machines:
            if any(
                a[:2] != (ACTOR, expected[0][1])
                for at, a in machine.arguments
                if at == NEXT_ITEM
            ):
                raise ValueError("item selection used the wrong actor")
            if any(a[:2] != (0, 5) for at, a in machine.arguments if at == SOUND):
                raise ValueError("item sound actor/id differs")
        count += 1
    for action in (0x100, 0x500, 0x514, 0x600, 0x800, 0x900, 0xA00, 0xB00):
        result = run(machines, case(action=action, input=0x100))
        expected_item = action >> 8 not in (8, 10, 11) and action != 0x514
        if any(c[0] == "item" for c in result["calls"]) != expected_item:
            raise ValueError("item selection action/state exclusion differs")
        count += 1
    return count


def check_falling(machines):
    for machine in machines:
        machine.stub_environment = False
    count = 0
    for state, loops, action, edges in itertools.product(
        (1, 2, 3, 4, 6),
        (-1, 0, 1),
        (0x100, 0x607, 0x702, 0x804, 0x911, 0xA21, 0xA22, 0xA23),
        (
            (1800, 3600, 100),
            (1800, 3601, 100),
            (-32768, -1, 0),
            (-100, 100, 0),
            (-100, 101, 0),
            (0, 1, -1),
        ),
    ):
        height, ground, health = edges
        row = case(
            state=state,
            loops=loops,
            action=action,
            height=height,
            ground=ground,
            health=health,
            apply_motion=True,
        )
        result = run(machines, row, FALLING)
        ledge = state != 4 and (
            (state == 2 and loops == 0)
            or (state == 6 and action != 0x607)
            or (state != 6 and action == 0x702)
        )
        falling = (
            not ledge
            and state != 4
            and not (state == 6 and action == 0x607)
            and action not in (0x804, 0x911, 0xA21, 0xA22)
            and ground > height * 2
        )
        stopped = falling and health == 0 and ground < 101
        changed = falling and not stopped
        expected_calls = (
            [["ledge"]] if ledge else [["motion", 0x702, 0]] if changed else []
        )
        expected_velocity = list(row["velocity"])
        if stopped:
            expected_velocity[1] = 0
        if result["calls"] != expected_calls or result["velocity"] != expected_velocity:
            raise ValueError(
                f"falling ledge/exclusion/height/health gate differs: {row}"
            )
        if (result["action"], result["mode"], result["frame"], result["mask"]) != (
            0x702 if changed else action,
            0 if changed else -1234,
            -5 if changed and state == 3 else 7,
            0xFFFFFFFF if changed and state == 3 else 0x12345,
        ):
            raise ValueError(
                "falling action commit or pre-transition wall pose differs"
            )
        count += 1
    return count


def check_water(machines):
    # depth, action, state, held, resulting action, recovery, voice, lunge
    scenarios = [
        (-1, 0x100, 1, 0, 0x100, False, False, False),
        (0, 0x500, 5, 0, 0x100, True, False, False),
        (0, 0x100, 5, 0, 0x100, True, False, False),
        (0, 0x100, 1, 0, 0x100, False, False, False),
        (1, 3, 0, 0, 0x500, False, False, False),
        (1, 4, 0, 0, 0x501, False, False, False),
        (1, 0x103, 1, 0, 0x500, False, False, False),
        (1, 0x104, 1, 0, 0x501, False, False, False),
        (1, 0x513, 5, 0, 0x513, False, False, False),
        (2, 0x500, 5, 0, 0x512, False, False, False),
        (2, 0x200, 2, 0, 0x536, False, True, False),
        (2, 0x100, 1, 0, 0x522, False, False, True),
        (2, 0x533, 5, 0, 0x510, False, False, False),
        (2, 0x533, 5, 0x800, 0x536, False, False, False),
        (2, 0x534, 5, 0, 0x513, False, False, False),
        (2, 0x534, 5, 0x800, 0x536, False, False, False),
        (3, 0x536, 5, 0, 0x530, False, False, False),
        (3, 0x600, 6, 0, 0x530, False, False, False),
    ]
    scenarios += [
        (1, action, 5, 0, 0x100, True, False, False)
        for action in (0x510, 0x511, 0x512, *range(0x530, 0x538))
    ]
    scenarios += [
        (2, action, 5, 0, 0x510, False, False, False)
        for action in (0x530, 0x531, 0x532, 0x535, 0x537)
    ]
    scenarios += [
        (2, action, action >> 8, 0, action, False, False, False)
        for action in (
            *range(0x510, 0x516),
            *range(0x520, 0x523),
            0x536,
            0x606,
            0x804,
            0xA16,
        )
    ]
    scenarios += [
        (3, action, action >> 8, 0, action, False, False, False)
        for action in (*range(0x530, 0x536), 0x537, 0x521, 0xA04)
    ]
    for machine in machines:
        machine.stub_environment = False
    count = 0
    for player, scenario in itertools.product((False, True), scenarios):
        depth, action, state, held, target, recover, voice, lunge = scenario
        row = case(
            water=depth,
            action=action,
            state=state,
            input=held,
            health=-1,
            player=player,
            camera=20,
            apply_motion=True,
            position=[0x7FFFFFFF, -789, -0x80000000],
            velocity=[32767, 123, -32768],
            model_height=32760,
        )
        result = run(machines, row, WATER)
        changed = action != target
        expected_calls = [["recover"]] if recover else [["voice", 26]] if voice else []
        if changed:
            expected_calls.append(["motion", target, 1])
        position, rotation, velocity = (
            list(row["position"]),
            list(row["rotation"]),
            list(row["velocity"]),
        )
        if recover:
            position[1] = 1000
        if depth == 1 and action in range(0x530, 0x538):
            rotation[0] = 0
        if depth == 2:
            position[1] = -1000
            velocity[1] = 0
            if lunge:
                position[0] = signed(position[0] + velocity[0] * 2)
                position[2] = signed(position[2] + velocity[2] * 2)
            if action in (0x533, 0x534) and held & 0x800:
                rotation[0] = 0
        reset_frame = changed and (recover or (depth == 2 and action == 0x500))
        expected = (
            expected_calls,
            target,
            1 if recover else -1234,
            int(changed),
            position,
            rotation,
            velocity,
            0 if reset_frame else 7,
            short(32760 + 200) if changed else row["height"],
            0 if player and lunge else 20,
        )
        actual = tuple(
            result[k]
            for k in (
                "calls",
                "action",
                "mode",
                "returned",
                "position",
                "rotation",
                "velocity",
                "frame",
                "height",
                "camera",
            )
        )
        if actual != expected:
            raise ValueError(
                f"water transition, surface snap, restart or retained request differs: {scenario}: {actual} != {expected}"
            )
        count += 1
    for kind, action, duration in itertools.product(
        (0, 0x70, 0x75), (0x100, 0xB08, 0xB0A), (-32768, 0, 31)
    ):
        row = case(
            kind=kind,
            action=action,
            health=0,
            water=2,
            clip_duration=duration,
            apply_motion=True,
        )
        result = run(machines, row, WATER)
        changed = kind != 0x75 and action not in (0xB08, 0xB0A)
        target = 0xB0A if kind == 0x70 else 0xB08
        expected_calls = [["motion", target, 1], ["splash", 1]] if changed else []
        if (
            result["calls"],
            result["returned"],
            result["frame"],
            result["action"],
            result["mode"],
        ) != (
            expected_calls,
            int(changed),
            short(duration - 1) if changed else 7,
            target if changed else action,
            1 if changed else -1234,
        ):
            raise ValueError(
                "water corpse/kind gate, clip-end narrowing or splash order differs"
            )
        if (
            result["position"] != row["position"]
            or result["velocity"] != row["velocity"]
        ):
            raise ValueError("dead or excluded water actor was surface-snapped")
        count += 1
    return count


def replay(machines, directory):
    clips = json.loads((directory / "jp-motion-library.json").read_text())
    for machine in machines:
        machine.stub_environment = False
    count = 0
    with (directory / "jp-dispatch-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            row["clip_duration"] = clips[str(row["clip"])]["duration"]
            observation = run(machines, row)
            if observation != row["expected"]:
                raise ValueError(
                    f"saved JP dispatch record {count} differs: {observation} != {row['expected']}"
                )
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before dispatch checks")
    machines = [DispatchMachine(original), DispatchMachine(rebuilt)]
    priority, breathing, camera = (
        check_priority(machines),
        check_breathing(machines),
        check_camera(machines),
    )
    print(
        f"Actor dispatch: {priority} priority/action, {breathing} breathing and {camera} camera/item cases pass original/rebuilt instructions"
    )
    falling, water = check_falling(machines), check_water(machines)
    print(
        f"Actor environment control: {falling} falling and {water} water cases pass original/rebuilt instructions"
    )
    if args.private:
        print(
            f"Existing JP dispatch oracle: {replay(machines, args.private)} cases pass original/rebuilt instructions"
        )


if __name__ == "__main__":
    main()
