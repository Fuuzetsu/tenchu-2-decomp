#!/usr/bin/env python3
"""Check the item controller and reuse the existing JP item-control records.

Movement, normalization, RNG, medicine, selection and recovery execute directly.
Item spawning, grapple status/position and presentation retain the existing
oracle's supplied boundaries. These are instruction checks, not ordinary play.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

import unicorn
from unicorn import mips_const as mips

from check_actor_actions import (
    CHANGE,
    COMMIT_ROOT,
    CURRENT,
    PLAYER,
    TANGENTS,
    load_actor_motions,
)
from check_actor_input import assert_record
from check_actor_ledge import (
    ACTOR,
    CAMERA,
    CAMERA_ACTOR,
    CLIPS,
    MODEL,
    POSITION,
    ROTATION,
    initialize,
)
from check_actor_recovery import ACTION, INPUT, RECOVER, SPEED
from check_actor_setup import read, write
from check_actor_thinking import DIFFICULTY, SEED, ThinkingMachine
from check_geometry import DIRECTION, MOVE_SPEED, ROOT, short, signed
from check_graphics import get, put
from check_terrain_height import HeightMachine

CONTROL, VOICE, SOUND, PUBLISH = 0x800290D4, 0x8001EC68, 0x8001ECB4, 0x80017FD0
HELD_ON, HELD_OFF, MEDICINE, HEALTH = 0x8005353C, 0x80053560, 0x8003F2C4, 0x80062264
LAUNCH, GRAPPLE, RELEASE, POINT = 0x80054404, 0x800547C0, 0x800547E4, 0x80054804
AIM, OLD_CAMERA, PITCH = 0x800C6440, 0x8008EBD8, CAMERA + 6
MAP_ID, STORY, NORMAL, ORIGIN = 0x8008E9C2, 0x8008E9C8, 0x8006FDF0, 0x8008E4E4
POINT_RESULT, TARGET, TARGET_POSITION = 0x801D2000, 0x801D3000, 0x801D4000
MEDICINES = {1: 0x800559EC, 2: 0x80055A00, 15: 0x80055A48}
USES = dict(
    zip(
        (
            0x8005356C,
            0x80055084,
            0x80055A8C,
            0x800560B0,
            0x800566EC,
            0x80056B10,
            0x80057444,
            0x80057B00,
            0x80055528,
            0x800583F4,
            0x80058918,
            0x800594DC,
            0x80059934,
            0x80059C3C,
        ),
        (4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18),
        strict=True,
    )
)
FIELDS = {
    "action": (ACTION, "<h"),
    "mode": (SPEED, "<h"),
    "input": (INPUT, "<H"),
    "health": (ACTOR + 8, "<h"),
    "max_health": (ACTOR + 10, "<h"),
    "flags": (ACTOR, "<I"),
    "position": (POSITION, "<3i"),
    "velocity": (ACTOR + 0x34, "<3h"),
    "rotation": (ROTATION, "<3h"),
    "root_rotation": (MODEL + 0xAC, "<3h"),
    "root_position": (MODEL + 0x74, "<3i"),
    "mask": (ACTOR + 0x80, "<I"),
    "motion": (ACTOR + 0x78, "<h"),
    "frame": (ACTOR + 0x7A, "<h"),
    "loops": (ACTOR + 0x7C, "<h"),
    "state": (ACTOR + 5, "<B"),
    "camera": (CAMERA, "<h"),
    "old_camera": (OLD_CAMERA, "<h"),
    "pitch": (PITCH, "<h"),
    "aim": (AIM, "<3i"),
    "seed": (SEED, "<I"),
    "camera_word": (CAMERA, "<I"),
    "old_camera_word": (OLD_CAMERA, "<I"),
    "aim_pad": (AIM + 12, "<i"),
    "position_pad": (POSITION + 12, "<i"),
    "velocity_pad": (ACTOR + 0x3A, "<h"),
}
CHANGES = FIELDS | {
    "active": (ACTOR + 0x1B, "<B"),
    "kind": (ACTOR + 4, "<B"),
    "height": (ACTOR + 14, "<H"),
    "difficulty": (DIFFICULTY, "<h"),
    "story": (STORY, "<h"),
    "map": (MAP_ID, "<h"),
}


class ItemMachine(ThinkingMachine):
    normal = HeightMachine.normal

    def __init__(self, image):
        super().__init__(image)
        self.row = {}
        self.calls = []
        self.events = []
        self.cpu.mem_map(0x1F800000, 0x1000)
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.normal, begin=NORMAL, end=NORMAL + 0x120
        )
        for address in (
            CHANGE,
            COMMIT_ROOT,
            TANGENTS,
            RECOVER,
            DIRECTION,
            MOVE_SPEED,
            VOICE,
            SOUND,
            PUBLISH,
            HELD_ON,
            HELD_OFF,
            MEDICINE,
            HEALTH,
            LAUNCH,
            GRAPPLE,
            RELEASE,
            POINT,
            *USES,
        ):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=address, end=address
            )

    def call(self, address, *arguments, instruction_limit=2000000):
        return super().call(address, *arguments, instruction_limit=instruction_limit)

    def mutate(self, event):
        for name, value in self.row.get("on_" + event, {}).items():
            location, fmt = CHANGES[name]
            write(self, location, fmt, *(value if isinstance(value, list) else [value]))

    def boundary(self, cpu, address, size, data):
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(4)]
        result, event = None, None
        if address == CHANGE:
            self.events.append(["change", short(args[0]), short(args[1])])
            if "change_reply" not in self.row:
                return
            result = self.row["change_reply"]
            write(self, ACTOR + 0x7A, "<h", 123)
        elif address == RECOVER:
            self.events.append(["recover"])
            return
        elif address == DIRECTION:
            self.events.append(["direction", *map(signed, args[:3])])
            if "turn_reply" not in self.row:
                return
            result = self.row["turn_reply"]
        elif address == MOVE_SPEED:
            self.events.append(["move", args[0], *(short(v) for v in args[1:])])
            return
        elif address == COMMIT_ROOT:
            self.calls.append(["root"])
        elif address == VOICE:
            if args[0] != ACTOR:
                raise ValueError("item voice used an unexpected actor")
            self.calls.append(["voice", args[1]])
            event = "voice"
        elif address == SOUND:
            self.calls.append(["sound", args[1], args[0] != 0])
            self.events.append(["sound_at", args[0]])
            event = "sound"
        elif address == PUBLISH:
            if args[0] != MODEL + 0x5C:
                raise ValueError("grapple published an unexpected model part")
            self.calls.append(["publish"])
            event = "publish"
        elif address == HELD_ON:
            self.calls.append(["held", args[0]])
            event = "held_on"
        elif address == HELD_OFF:
            self.calls.append(["held", None])
            event = "held_off"
        elif address in (LAUNCH, *USES):
            if args[0] != ACTOR:
                raise ValueError("item spawn used an unexpected actor")
            item = USES.get(address)
            direction = (
                list(read(self, args[1], "<3i"))
                if item in (4, 6, 8, 9, 18) or address == LAUNCH
                else None
            )
            self.calls.append(
                ["launch", direction] if address == LAUNCH else ["use", item, direction]
            )
            if direction is not None:
                self.events.append(
                    ["direction_pad", item, read(self, args[1] + 12, "<i")[0]]
                )
            event = "launch" if address == LAUNCH else "use"
        elif address == GRAPPLE:
            self.calls.append(["grapple"])
            result = self.row["grapple"]
            event = "grapple"
        elif address == RELEASE:
            self.calls.append(["release"])
            event = "release"
        elif address == POINT:
            self.calls.append(["point"])
            result = POINT_RESULT
            event = "point"
        elif address == MEDICINE:
            if args[0] != ACTOR:
                raise ValueError("medicine effect used an unexpected actor")
            self.calls.append(["medicine", args[1]])
            event = "medicine"
        elif address == HEALTH:
            if args[0] != ACTOR:
                raise ValueError("item health display used an unexpected actor")
            self.calls.append(["hp"])
        if event:
            self.mutate(event)
        if result is not None:
            cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        # The existing oracle's void stubs preserve V0.
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def prepare(machine, row, registry):
    initialize(machine)
    machine.row = row
    for sequence in (
        machine.calls,
        machine.events,
        machine.random,
        machine.sqrt_inputs,
    ):
        sequence.clear()
    write(
        machine,
        ACTOR,
        "<I2B2x2h",
        row["flags"],
        row["kind"],
        8,
        row["health"],
        row["max_health"],
    )
    write(machine, ACTOR + 14, "<H", row["height"] & 65535)
    write(machine, ACTOR + 0x1B, "<B", row["active"])
    put(machine, ACTOR + 0x150, b"\x03" * 256)
    write(machine, ACTOR + 0x150 + row["active"], "<B", row["count"])
    write(machine, ACTOR + 0x34, "<3h", *row["velocity"])
    write(machine, ACTOR + 0x5C, "<I", TARGET)
    write(machine, TARGET + 0x2C, "<I", TARGET_POSITION)
    write(machine, TARGET_POSITION, "<4i", *row["target"], 0)
    write(machine, ACTOR + 0x78, "<3h", row["action"], row["frame"], row["loops"])
    write(machine, ACTOR + 0x80, "<2I", 0x12345, CLIPS + row["clip"] * 128)
    write(machine, ACTOR + 0x8C, "<I", registry)
    write(machine, POSITION, "<3i", *row["position"])
    write(machine, ROTATION, "<3h", *row["rotation"])
    write(machine, MODEL + 0x74, "<3i", 111, 222, 333)
    write(machine, MODEL + 0xAC, "<3h", 10, 111, 20)
    write(
        machine,
        POINT_RESULT,
        "<4i",
        *row["grapple_position"],
        row.get("grapple_pad", 0),
    )
    write(machine, AIM, "<4i", *row["aim"], row.get("aim_pad", 0))
    write(machine, PLAYER, "<I", ACTOR if row["player"] else 0)
    write(machine, CAMERA_ACTOR, "<I", ACTOR if row["camera_actor"] else 0)
    write(machine, CAMERA, "<I", row["camera"] & 0xFFFFFFFF)
    write(machine, OLD_CAMERA, "<I", row["old_camera"] & 0xFFFFFFFF)
    write(machine, PITCH, "<h", row["pitch"])
    write(machine, INPUT, "<H2h", row["input"], row.get("request", row["action"]), 0)
    write(machine, MAP_ID, "<h", row["map"])
    write(machine, STORY, "<h", int(row["story"]))
    write(machine, DIFFICULTY, "<h", row["difficulty"])
    write(machine, SEED, "<I", row["seed"])
    write(machine, ORIGIN, "<4h", *row.get("origin", [0, 0, 0, 0]))
    put(machine, 0x801FEF00, b"\xa7" * 256)
    write(machine, 0x801FEFE4, "<i", 314159)
    if "duration" in row:
        put(machine, CLIPS + row["clip"] * 128, bytes(128))
        write(
            machine,
            CLIPS + row["clip"] * 128,
            "<6h",
            row["clip"],
            row["duration"],
            20,
            10,
            30,
            0,
        )


def run(machines, row, registry=0, entry=CONTROL):
    results = []
    for machine in machines:
        prepare(machine, row, registry)
        result = machine.checked_call(entry, *([] if entry == CONTROL else [ACTOR]))
        if entry != CONTROL and result != 0:
            raise ValueError("medicine helper changed its zero return")
        actual = {}
        for name, (location, fmt) in FIELDS.items():
            values = read(machine, location, fmt)
            actual[name] = values[0] if len(values) == 1 else list(values)
        actual.update(
            count=read(machine, ACTOR + 0x150 + row["active"], "<B")[0],
            counts=list(get(machine, ACTOR + 0x150, 256)),
            clip=read(machine, read(machine, ACTOR + 0x84, "<I")[0], "<h")[0],
            story=bool(read(machine, STORY, "<h")[0]),
            calls=machine.calls[:],
            random=len(machine.random),
        )
        snapshot = (
            get(machine, ACTOR - 8, 0x4010),
            get(machine, CURRENT, 48),
            get(machine, CAMERA, 24),
            get(machine, AIM, 16),
            get(machine, POINT_RESULT, 16),
            get(machine, TARGET_POSITION, 16),
            machine.events[:],
            machine.random[:],
            machine.sqrt_inputs[:],
            result,
        )
        results.append((actual, snapshot))
    if results[0] != results[1]:
        raise ValueError(f"retail/rebuilt item buffers, calls or state differ: {row}")
    return results[0][0]


def case(**changes):
    return (
        dict(
            kind=0x10,
            clip=70,
            action=0x800,
            frame=1,
            loops=0,
            flags=0,
            health=50,
            max_health=100,
            height=1600,
            count=3,
            active=0,
            velocity=[123, -456, 789],
            position=[1001, -2345, 6789],
            rotation=[17, 0, 29],
            player=True,
            camera_actor=True,
            camera=0,
            old_camera=2,
            pitch=123,
            input=0,
            map=1,
            story=False,
            difficulty=0,
            seed=1,
            duration=30,
            aim=[0, -1000, -4096],
            grapple=0,
            grapple_position=[1111, 2222, 3333],
            target=[9999, 8888, 7777],
            change_reply=-1,
        )
        | changes
    )


def owned(machines, row, entry=CONTROL, **expected):
    actual = run(machines, row, entry=entry)
    assert_record({key: actual[key] for key in expected}, expected, f"owned item {row}")
    return actual


def trunc_div(value, divisor):
    return (abs(value) // divisor) * (-1 if value < 0 else 1)


def check_medicine(machines):
    count = 0
    for item, health, maximum, flags in itertools.product(
        MEDICINES,
        (-32768, -21, -20, -1, 0, 99, 32747, 32748, 32767),
        (-32768, -1, 0, 100, 32767),
        (0, 0x100, 0xFFFFFFFF),
    ):
        owned(
            machines,
            case(health=health, max_health=maximum, flags=flags),
            entry=MEDICINES[item],
            health=maximum if item == 1 else min(short(health + 20), maximum),
            flags=flags & ~0x100 if item == 2 else flags,
            count=3,
            calls=[],
        )
        count += 1
    for item, duration, delta, player in itertools.product(
        (0, 1, 2, 15),
        (-32768, -3, -1, 0, 1, 2, 3, 30, 32767),
        (-1, 0, 1),
        (False, True),
    ):
        frame = trunc_div(duration * 2, 3) + delta
        calls = [["held", item]] if player and frame == 1 else []
        if delta == 0:
            calls.append(["sound", 54, True])
            if player:
                calls.append(["held", None])
            if item in MEDICINES:
                calls.append(["medicine", int(item == 2)])
            if not player:
                calls.append(["hp"])
        owned(
            machines,
            case(
                action=0x809,
                active=item,
                duration=duration,
                frame=frame,
                player=player,
                flags=0x1FF,
            ),
            calls=calls,
            health=(100 if item == 1 else 70)
            if delta == 0 and item in MEDICINES
            else 50,
            flags=0xFF if delta == 0 and item == 2 else 0x1FF,
        )
        count += 1
    return count


def check_timed_uses(machines):
    count = 0
    for (action, item), duration, delta, loops in itertools.product(
        (
            (0x805, 6),
            (0x805, 10),
            (0x805, 18),
            (0x805, 255),
            (0x806, 5),
            (0x806, 6),
            (0x807, 11),
            (0x807, 12),
            (0x808, 7),
            (0x808, 12),
            (0x808, 15),
        ),
        (-32768, -3, -1, 0, 1, 2, 3, 30, 32767),
        (-1, 0, 1),
        (-1, 0, 1),
    ):
        calls = []
        if delta == 0 and action in (0x805, 0x808):
            calls.append(["voice", 10 if action == 0x805 else 34])
        use = (
            delta == 0
            and (
                (action == 0x805 and item in (6, 10, 18))
                or (action == 0x806 and item == 5)
                or (action == 0x807 and item == 11)
            )
        ) or (action == 0x808 and loops > 0 and item in (7, 12))
        if use:
            calls.append(["use", item, [0, 0, -4096] if item in (6, 18) else None])
        owned(
            machines,
            case(
                action=action,
                active=item,
                duration=duration,
                frame=trunc_div(duration, 2) + delta,
                loops=loops,
            ),
            calls=calls,
        )
        count += 1
    for x, z, map_id, story, player in itertools.product(
        (30999, 31000, 31999, 32000),
        (-55000, -54999, -54000, -53999),
        (17, 18),
        (False, True),
        (False, True),
    ):
        trigger = (
            map_id == 18 and not story and 31000 <= x <= 31999 and -54999 <= z <= -54000
        )
        owned(
            machines,
            case(
                action=0x807,
                active=11,
                frame=15,
                position=[x, 0, z],
                map=map_id,
                story=story,
                player=player,
                flags=0x1FF,
            ),
            health=150 if trigger else 50,
            max_health=150 if trigger else 100,
            flags=0xFF if trigger else 0x1FF,
            story=story or trigger,
            calls=[["use", 11, None]]
            + ([["medicine", 0], ["sound", 1, False]] if trigger else []),
        )
        count += 1
    owned(
        machines,
        case(
            action=0x807,
            active=11,
            frame=15,
            on_use=dict(position=[31000, 0, -54000], map=18, story=0),
        ),
        health=150,
        max_health=150,
        story=True,
    )
    owned(
        machines,
        case(action=0x805, active=6, frame=15, on_voice=dict(active=10)),
        calls=[["voice", 10], ["use", 10, None]],
    )
    return count + 2


def check_hold_cancel(machines):
    count = 0
    for (
        action,
        item,
        frame,
        loops,
    ), camera, camera_actor, held, quantity in itertools.product(
        ((0x802, 4, 2, 1), (0x80B, 8, 14, 0), (0x80C, 9, 17, 0)),
        (0, 6, 20, 0x10014),
        (False, True),
        (0x1000, 0x9000),
        (0, 255),
    ):
        cancel = held == 0x9000
        owned(
            machines,
            case(
                action=action,
                active=item,
                frame=frame,
                loops=loops,
                camera=camera,
                camera_actor=camera_actor,
                input=held,
                count=quantity,
            ),
            action=0 if cancel else action,
            count=(quantity + 1) & 255 if cancel else quantity,
            loops=1 if cancel else -1,
            velocity=[0, -456, 0],
            camera_word=20 if camera_actor and not cancel else camera,
            old_camera_word=camera if camera_actor else 2,
            calls=[["sound", 6, True], ["held", None]] if cancel else [],
        )
        count += 1
    for action, item, frame in ((0x80B, 8, 15), (0x80C, 9, 18)):
        for held in (0, 0x8000):
            owned(
                machines,
                case(action=action, active=item, frame=frame, loops=-1, input=held),
                loops=0,
                count=3,
                action=action,
                calls=[],
            )
            count += 1
    for active, quantity in itertools.product(range(256), (0, 255)):
        owned(
            machines,
            case(
                action=-1,
                request=0x802,
                loops=-1,
                active=active,
                input=0x8000,
                count=quantity,
                camera=20,
            ),
            count=(quantity + 1) & 255,
            action=0,
            camera_word=2,
            calls=[["sound", 6, True], ["held", None]],
        )
        count += 1
    for request in (0x801, 0x803, 0x80A, 0x80D, -1):
        owned(
            machines,
            case(action=-1, request=request, loops=-1, input=0x8000),
            count=3,
            calls=[],
            action=request,
        )
        count += 1
    owned(
        machines,
        case(
            action=-1,
            request=0x80B,
            loops=-1,
            input=0x8000,
            camera=20,
            on_held_off=dict(camera_word=0x10014),
        ),
        camera_word=0x10014,
        count=4,
    )
    owned(machines, case(action=0x802, frame=1, input=0), action=0x803, calls=[])
    owned(
        machines,
        case(action=0x802, frame=1, loops=1, input=0x1000),
        action=0,
        loops=1,
        calls=[["voice", 32]],
        velocity=[123, -456, 789],
    )
    return count + 3


def check_aim(machines):
    count = 0
    for (action, item, frame, camera), turn in itertools.product(
        ((0x803, 4, 4, 20), (0x80B, 8, 16, 20), (0x80C, 9, 19, 20), (0x805, 6, 15, 6)),
        (-32768, -1501, -1, 0, 1500, 1501, 32767, 0x105DC, 0xFFFF),
    ):
        delta = short(turn)
        yaw = short(32760 + delta) if action == 0x805 or delta <= 1500 else 32760
        calls = [["voice", 10]] if action == 0x805 else []
        calls.append(["use", item, [0, -1000, -4096]])
        if action in (0x803, 0x80B):
            calls.append(["voice", 33 if action == 0x803 else 38])
        owned(
            machines,
            case(
                action=action,
                active=item,
                frame=frame,
                camera=camera,
                turn_reply=turn,
                rotation=[17, 32760, 29],
                aim_pad=12345,
            ),
            rotation=[17, yaw, 29],
            camera_word=6 if action == 0x805 else 2,
            pitch=0 if action == 0x805 else 123,
            calls=calls,
        )
        if [e for e in machines[0].events if e[0] == "direction_pad"] != [
            ["direction_pad", item, 12345]
        ]:
            raise ValueError("aimed item failed to preserve the vector padding")
        count += 1
    for action, item, frame, direction in (
        (0x803, 4, 4, [0, 0, -8192]),
        (0x80B, 8, 16, [0, 0, -4096]),
        (0x80C, 9, 19, [0, 0, -4096]),
    ):
        result = owned(
            machines,
            case(
                action=action,
                active=item,
                frame=frame,
                player=False,
                camera_actor=False,
                position=[0, 0, 0],
                target=[0, 0, -8192],
            ),
        )
        if [call for call in result["calls"] if call[0] == "use"] != [
            ["use", item, direction]
        ]:
            raise ValueError(
                "NPC item direction changed its raw/normalized distinction"
            )
        if action == 0x803 and result["aim"] != [0, 0, -4096]:
            raise ValueError("shuriken did not separately normalize the shared aim")
        if action == 0x80C and [
            e for e in machines[0].events if e[0] == "direction_pad"
        ] != [["direction_pad", 9, 0]]:
            raise ValueError(
                "forward fire arrow did not explicitly clear vector padding"
            )
        count += 1
    for seed, difficulty in itertools.product((0, 1), (0, 1, 3)):
        owned(
            machines,
            case(
                action=0x803,
                active=4,
                frame=4,
                kind=0x40,
                seed=seed,
                difficulty=difficulty,
            ),
            frame=0 if seed == 0 and difficulty == 1 else 4,
            random=1,
        )
        count += 1
    owned(
        machines,
        case(
            action=0x803,
            active=4,
            frame=4,
            seed=0,
            on_use=dict(kind=0x40, difficulty=1),
        ),
        frame=0,
        random=1,
    )
    return count + 1


def check_grapple(machines):
    count = 0
    for status, camera_actor in itertools.product(
        (-1, 0, 1, 2, 0x10000, 0x10001), (False, True)
    ):
        calls = [["launch", [0, -1000, -4096]], ["grapple"]] if camera_actor else []
        if camera_actor and status >= 0:
            calls.append(["voice", 33])
        owned(
            machines,
            case(
                action=0x803,
                frame=4,
                camera=20,
                grapple=status,
                camera_actor=camera_actor,
            ),
            action=0 if camera_actor and status < 0 else 0x803,
            camera_word=(2 if status < 0 else 19) if camera_actor else 20,
            calls=calls,
        )
        count += 1
    for status, loops in itertools.product((-1, 0, 1, 2, 0x10001), (-1, 0, 1)):
        result = owned(
            machines,
            case(
                action=0x803,
                frame=5,
                loops=loops,
                grapple=status,
                aim=[0, -1000, -1000],
            ),
            action=0x804 if status == 1 else 0x803 if status == 0 else 0,
            calls=[["grapple"]] + ([["publish"], ["voice", 22]] if status == 1 else []),
        )
        if status == 1 and (
            result["root_rotation"],
            result["root_position"],
            result["mask"],
        ) != ([511, 0, 0], [0, 0, 0], 0xFFFFFFFE):
            raise ValueError("grapple attachment lost its posed root or mask")
        count += 1
    for height, flags, loops in itertools.product(
        (-32768, -1001, -3, 0, 32767), (0, 0x40, 0x20000), (-1, 0, 1)
    ):
        owned(
            machines,
            case(
                action=0x804,
                grapple=1,
                height=height,
                flags=flags,
                loops=loops,
                grapple_pad=12345,
            ),
            position=[1111, 2222 + trunc_div(height, 4), 3333],
            position_pad=12345,
            action=0x804,
            loops=loops,
            aim=[0, 0, -4096],
            aim_pad=314159,
            calls=[["grapple"], ["point"]],
        )
        count += 1
    for aim, step, lift in (
        ([400, 400, 400], [400, 400, 400], False),
        ([400, 401, 400], [200, 200, 200], False),
        ([0, 401, 0], [0, 200, 0], True),
        ([-401, -802, 401], [-101, -201, 100], True),
        ([-2147483648, 0, 0], [-2147483648, 0, 0], False),
        ([0, -2147483648, 0], [0, -2147483648, 0], False),
    ):
        for flags in (0, 0x4000, 0x8000, 0x10000, 0x40000):
            owned(
                machines,
                case(
                    action=0x804,
                    grapple=1 if flags else 0,
                    flags=flags,
                    aim=aim,
                    origin=[11, 22, 33, 44],
                    position=[2147483647, 123, -2147483648],
                ),
                action=0x702,
                mode=0,
                frame=-10,
                mask=0xFFFFFFFF,
                position=[
                    signed(2147483647 - step[0]),
                    123,
                    signed(-2147483648 - step[2]),
                ],
                velocity=[11, -100 if lift else 22, 33],
                velocity_pad=44,
                calls=[["grapple"], ["release"]],
            )
            count += 1
    owned(
        machines,
        case(action=0x804, on_release=dict(aim=[0, -1001, 0])),
        velocity=[0, -100, 0],
        position=[1001, -2345, 6789],
        frame=-10,
    )
    return count + 1


def check_other(machines):
    count = 0
    for action, frame, loops in itertools.product(
        (0x800, 0x801, 0x70F, 0x80F, -1), (-1, 0, 1, 2), (-1, 0, 1)
    ):
        owned(
            machines,
            case(action=action, frame=frame, loops=loops),
            velocity=[0, -456, 0]
            if action in (0x800, 0x801) and frame == 1
            else [123, -456, 789],
            action=0 if loops > 0 else action,
            calls=[],
        )
        count += 1
    for action, item, frame, loops in itertools.product(
        (0x80D, 0x80E), (16, 17, 255), (1, 29, 30, 109, 110), (-1, 0, 1)
    ):
        calls = (
            [["use", 16, None], ["voice", 37]]
            if item == 16 and frame == 1
            else [["use", 17, None]]
            if item == 17 and frame == 30
            else []
        )
        owned(
            machines,
            case(action=action, active=item, frame=frame, loops=loops),
            calls=calls,
        )
        recoveries = sum(e == ["recover"] for e in machines[0].events)
        if recoveries != int(loops > 0) + int(item == 16 and frame >= 110):
            raise ValueError(
                "teleport lost its separate early and common recovery calls"
            )
        count += 1
    owned(
        machines,
        case(action=0x80A, active=13, on_voice=dict(active=255)),
        calls=[["voice", 36]],
    )
    owned(
        machines,
        case(action=0x80A, active=13),
        calls=[["voice", 36], ["use", 13, None]],
    )
    owned(
        machines,
        case(action=0x80B, active=14, frame=15, loops=-1, input=0x8000),
        calls=[["use", 14, None], ["voice", 38], ["sound", 6, True], ["held", None]],
        count=4,
    )
    return count + 3


def replay(machines, directory):
    registries = load_actor_motions(machines, directory, CLIPS)
    counts = Counter()
    with (directory / "jp-item-control-oracle.jsonl").open() as records:
        for line in records:
            row = json.loads(line)
            actual = run(machines, row, registries[row["kind"]])
            expected = row["expected"]
            assert_record(
                {key: actual[key] for key in expected},
                expected,
                f"JP item control {row['kind']}:{counts[row['kind']]}",
            )
            counts[row["kind"]] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before item checks")
    machines = [ItemMachine(original), ItemMachine(rebuilt)]
    for name, check in (
        ("medicine", check_medicine),
        ("timed uses", check_timed_uses),
        ("aim hold/cancel", check_hold_cancel),
        ("aim release", check_aim),
        ("grapple", check_grapple),
        ("other actions", check_other),
    ):
        print(
            f"Item {name}: {check(machines)} owned cases pass original/rebuilt instructions",
            flush=True,
        )
    if args.private:
        counts = replay(machines, args.private)
        print(
            f"Existing JP item-control oracle: {sum(counts.values())} records across {len(counts)} actor kinds pass",
            flush=True,
        )


if __name__ == "__main__":
    main()
