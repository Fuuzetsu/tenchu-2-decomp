#!/usr/bin/env python3
"""Check fire breath, child blasts, expansion and full item-list lifetimes.

Real item/collision ownership, child construction, alert publication and SDK math
execute. Owned terrain replies, world attachment and final explosion effects are
boundaries. Private replay also executes real MCD terrain; it is not play proof.
"""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_physics import MAP, TERRAIN as TERRAIN_STATE, load_map
from check_actor_setup import COLLISIONS, COLLISION_COUNT, read
from check_caltrops import ROTATION
from check_confusion_powder import PowderMachine, prepare as powder_inputs
from check_effect_pool import patch, run, word
from check_fire_arrows import ExpectedFireArrow
from check_geometry import COS, ROOT, SIN, short, signed
from check_graphics import get, put
from check_grapple_launch import GrappleMath
from check_item_mine import ExpectedMine
from check_item_motion import CURRENT, NODE
from check_item_pool import ACTOR, IDENTITY, LIST, POOL, POSITION, WORLD_RESULT
from check_map_models import owned
from check_map_object_contacts import DIFFICULTY
from check_sprite_spawns import half
from check_water_effects import peek
from disc import File, name_hash, volume_files

LAUNCH, CONTROL, BLAST, BLAST_CONTROL = 0x80059934, 0x80059A34, 0x800564F4, 0x80056638
CODE, STACK_PAD = 0x801A0000, 0x801FEFE4
ALT_ACTOR, ALT_ROTATION = 0x80170008, 0x80171008


class BreathMachine(PowderMachine):
    def __init__(self, image, codes=()):
        super().__init__(image)
        self.stub_blast = False
        for entry, target, code in codes:
            put(self, target, code)
            self.routes[entry] = target
            self.canonical[target] = entry
        for entry in (LAUNCH, CONTROL, BLAST, BLAST_CONTROL, *self.routes.values()):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry in (LAUNCH, CONTROL, BLAST_CONTROL):
            return
        if entry != BLAST:
            return super().boundary(cpu, address, size, data)
        owner, position = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        event = ("blast", owner, get(self, position, 16))
        index = self.indices["blast"]
        self.events.append(event)
        self.indices["blast"] += 1
        for target, contents in self.mutations.get(
            ("blast", index), self.mutations.get("blast", ())
        ):
            put(self, target, contents)
        if self.stub_blast:
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedBreath(ExpectedMine):
    alert = ExpectedFireArrow.alert

    def launch(self):
        slot = self.allocate()
        self.emit("world", self.read(ACTOR + 96, "<I") + 180, 0)
        patch(self.state, WORLD_RESULT, struct.pack("<4i", *self.attachments[0]))
        half(self.state, slot, 17)
        half(self.state, slot + 2, 12)
        self.register(slot)
        patch(self.state, slot + 40, peek(self.state, WORLD_RESULT, 16))
        word(self.state, slot + 128, ACTOR)
        xyz = struct.unpack("<3i", peek(self.state, slot + 40, 12))
        word(self.state, CURRENT, NODE)
        half(self.state, NODE + 12, self.material)
        self.emit("terrain", *xyz, 1)
        word(self.state, slot + 140, self.height)
        word(self.state, slot + 44, self.height)
        direction = self.move(self.read(self.read(ACTOR + 48, "<I") + 2, "<h"))
        for axis, value in enumerate(direction):
            at = slot + 40 + axis * 4
            word(self.state, at, self.read(at) + (value >> 3))
        return slot + 8

    def move(self, yaw):
        self.emit("move", 1, 0, yaw)
        self.emit("sin", yaw)
        x = -self.math.call(SIN, yaw)
        self.emit("cos", yaw)
        return x, 0, -self.math.call(COS, yaw)

    def blast(self, owner, source):
        position = peek(self.state, source, 16) if isinstance(source, int) else source
        self.emit("blast", owner, position)
        if self.stub_blast:
            return None
        slot = self.allocate()
        half(self.state, slot, 6)
        half(self.state, slot + 2, 23)
        self.register(slot)
        patch(self.state, slot + 20, peek(self.state, IDENTITY, 32))
        if isinstance(source, int):
            position = peek(self.state, source, 16)
        patch(self.state, slot + 40, position)
        word(self.state, slot + 128, owner)
        self.alert(2, slot + 40)
        self.emit("explosion", peek(self.state, slot + 40, 16), 2)
        half(self.state, slot + 102, -1)
        collision = COLLISIONS + self.collision(slot + 16, 1) * 48
        patch(self.state, collision + 28, struct.pack("<3h", 400, 400, 400))
        word(self.state, collision + 36, owner)
        half(self.state, collision + 26, 0x5106)
        return slot + 8

    def control(self, slot):
        age = self.read(slot + 8)
        ticks = signed(age + 1)
        word(self.state, slot + 8, ticks)
        if age >= 16:
            self.remove(slot)
            return
        if ticks & 3 != 3:
            return
        phase = ticks >> 2
        for offset in (0, -682, 682):
            owner = self.read(slot + 128, "<I")
            yaw = short(self.read(self.read(owner + 48, "<I") + 2, "<h") + offset)
            x, _, z = self.move(yaw)
            position = struct.pack(
                "<3iI",
                signed((x >> 1) + self.read(slot + 40)),
                signed(signed(phase * -1024) + 1024 + self.read(slot + 44)),
                signed((z >> 1) + self.read(slot + 48)),
                self.stack_pad,
            )
            self.blast(self.read(slot + 128, "<I"), position)
        if phase == 0:
            self.emit("sound", slot + 40, 51, peek(self.state, slot + 40, 16))

    def control_blast(self, slot):
        age = signed(self.read(slot + 8) + 1)
        word(self.state, slot + 8, age)
        size = short(age << 9)
        for axis in range(3):
            collision = COLLISIONS + self.read(slot + 102, "<h") * 48
            half(self.state, collision + 28 + axis * 2, size)
        if self.read(slot + 8) > 3:
            self.collision(slot + 16, 0)
            self.remove(slot)


def prepare(
    machines,
    math,
    *,
    entry=CONTROL,
    age=2,
    difficulty=1,
    stack_pad=0x76543210,
    stub_blast=False,
    **settings,
):
    prior = powder_inputs(
        (), math, launch=entry in (LAUNCH, BLAST), ticks=age, **settings
    )
    state = prior.state
    state.update(owned((), ((ALT_ACTOR - 8, 376), (ALT_ROTATION - 8, 24))))
    word(state, ALT_ACTOR + 48, ALT_ROTATION)
    half(state, ALT_ROTATION + 2, -3456)
    half(state, DIFFICULTY, difficulty)
    if entry in (CONTROL, BLAST_CONTROL):
        half(state, COLLISION_COUNT, 2)
        half(state, POOL, 17 if entry == CONTROL else 6)
        half(state, POOL + 2, 12 if entry == CONTROL else 23)
        half(state, COLLISIONS + 48 + 26, 0x5106)
        patch(state, COLLISIONS + 48 + 28, struct.pack("<3h", 400, 400, 400))
    expected = ExpectedBreath(state, math, settings.get("changes"))
    expected.height, expected.material = prior.height, prior.material
    expected.attachments = prior.attachments
    expected.stack_pad, expected.stub_blast = stack_pad, stub_blast
    for machine in machines:
        for address, contents in state.items():
            put(machine, address, bytes(contents))
        machine.height, machine.material = expected.height, expected.material
        machine.attachments, machine.mutations = (
            expected.attachments,
            settings.get("changes") or {},
        )
        machine.real_motion, machine.stub_blast = False, stub_blast
        machine.indices.clear()
    return expected


def step(machines, expected, entry, *, slot=POOL, owner=ACTOR, source=POSITION):
    expected.events.clear()
    expected.indices.clear()
    for machine in machines:
        machine.indices.clear()
        put(machine, STACK_PAD, struct.pack("<I", expected.stack_pad))
    if entry == LAUNCH:
        args, result = (ACTOR,), expected.launch()
    elif entry == BLAST:
        args, result = (owner, source), expected.blast(owner, source)
    elif entry == CONTROL:
        args, result = (slot,), expected.control(slot)
    else:
        args, result = (slot,), expected.control_blast(slot)
    run(machines, expected.state, entry, args, result, expected.events)
    return result


def checks(machines, math):
    counts = [0, 0, 0, 0]
    entries = (LAUNCH, CONTROL, BLAST, BLAST_CONTROL)
    for height, material, yaw in itertools.product(
        (-2147483648, -1000, 0, 2147483647), (0, 0x200), (-32768, 0, 1234, 32767)
    ):
        expected = prepare(
            machines, math, entry=LAUNCH, height=height, material=material, yaw=yaw
        )
        step(machines, expected, LAUNCH)
        counts[0] += 1
    for age, yaw, pad in itertools.product(
        (-2147483648, -2, -1, 0, 1, 2, 6, 10, 14, 15, 16, 17, 2147483647),
        (-32768, 0, 32767),
        (0, 0xA5A5A5A5),
    ):
        expected = prepare(machines, math, age=age, yaw=yaw, stack_pad=pad)
        step(machines, expected, CONTROL)
        counts[1] += 1
    for source, owner, difficulty in itertools.product(
        (POSITION, POOL + 40, POOL + 20), (0, ACTOR, ALT_ACTOR), (1, 2, 3, 4)
    ):
        expected = prepare(machines, math, entry=BLAST, difficulty=difficulty)
        step(machines, expected, BLAST, source=source, owner=owner)
        counts[2] += 1
    for age, index in itertools.product(
        (-2147483648, -1, 0, 1, 2, 3, 4, 31, 63, 64, 32767, 2147483647), (-1, 0, 1, 63)
    ):
        expected = prepare(machines, math, entry=BLAST_CONTROL, age=age)
        half(expected.state, POOL + 102, index, machines)
        step(machines, expected, BLAST_CONTROL)
        counts[3] += 1
    for entry, key, changes in (
        (
            LAUNCH,
            "register",
            [(WORLD_RESULT, struct.pack("<4i", 1111, -2222, 3333, -4444))],
        ),
        (LAUNCH, "terrain", [(ROTATION + 2, struct.pack("<h", -2345))]),
        (
            LAUNCH,
            "move",
            [(POOL + 40, struct.pack("<4i", 2147483647, -123, -2147483648, 456))],
        ),
        (CONTROL, ("move", 0), [(POOL + 8, struct.pack("<i", 99))]),
        (CONTROL, ("blast", 0), [(ROTATION + 2, struct.pack("<h", 32767))]),
        (CONTROL, ("blast", 0), [(POOL + 128, struct.pack("<I", ALT_ACTOR))]),
        (
            CONTROL,
            ("blast", 1),
            [
                (
                    POOL + 40,
                    struct.pack("<4i", 2147483647, -2147483648, -2147483648, 5678),
                )
            ],
        ),
        (CONTROL, ("blast", 2), [(POOL + 8, struct.pack("<i", 4))]),
        (BLAST, "allocate", [(POSITION, struct.pack("<4i", 1001, -2002, 3003, -4004))]),
        (BLAST, "register", [(POSITION, struct.pack("<4i", 4004, -3003, 2002, -1001))]),
        (BLAST, "alert", [(POOL + 40, struct.pack("<4i", 7, -8, 9, -10))]),
        (BLAST, "explosion", [(POOL + 128, struct.pack("<I", ALT_ACTOR))]),
        (BLAST_CONTROL, "collision", [(POOL + 8, struct.pack("<i", -1))]),
        (BLAST_CONTROL, "remove", [(POOL + 8, struct.pack("<i", 0))]),
    ):
        expected = prepare(
            machines,
            math,
            entry=entry,
            age=3 if entry == BLAST_CONTROL else 2,
            changes={key: changes},
        )
        step(machines, expected, entry)
        counts[entries.index(entry)] += 1
    return counts


def lifecycle(machines, math):
    expected = prepare(machines, math, entry=LAUNCH)
    step(machines, expected, LAUNCH)
    count, blasts, sounds = 1, 0, 0
    for tick in range(1, 19):
        slot = LIST
        while slot := expected.read(slot + 4, "<I"):
            handler = expected.read(slot + 2, "<h")
            if handler not in (12, 23):
                raise ValueError("fire lifetime encountered an unexpected item handler")
            step(
                machines,
                expected,
                CONTROL if handler == 12 else BLAST_CONTROL,
                slot=slot,
            )
            count += 1
            blasts += sum(event[0] == "blast" for event in expected.events)
            sounds += sum(event[0] == "sound" for event in expected.events)
        if (expected.read(LIST + 4, "<I") == 0) != (tick == 18):
            raise ValueError("fire breath and children changed their complete lifetime")
    if (blasts, sounds) != (12, 1):
        raise ValueError("fire breath changed its twelve blasts or opening sound")
    for entry in (LAUNCH, BLAST):
        expected = prepare(machines, math, entry=entry)
        for _ in range(33):
            step(machines, expected, entry)
            count += 1
    expected = prepare(machines, math, entry=LAUNCH)
    step(machines, expected, LAUNCH)
    for _ in range(29):
        step(machines, expected, BLAST)
    word(expected.state, POOL + 8, 2, machines)
    step(machines, expected, CONTROL)
    if (
        expected.read(POOL + 2, "<h") != 23
        or expected.read(POOL + 8) != 0
        or ("remove", POOL) not in expected.events
        or sum(event[0] == "blast" for event in expected.events) != 3
        or sum(event[0] == "sound" for event in expected.events) != 1
    ):
        raise ValueError("full-pool fire breath changed its self-recycling emission")
    count += 31
    return count


def breath_state(machine):
    return {
        "owner": 0,
        "position": dict(
            zip(("x", "y", "z"), read(machine, POOL + 40, "<3i"), strict=True)
        ),
        "floor": read(machine, POOL + 140, "<i")[0],
        "age": read(machine, POOL + 8, "<i")[0],
    }


def replay_breath(machines, math, directory, volume):
    files = volume_files(File(volume))
    map_id, map_bytes, count = None, None, 0
    with (directory / "jp-fire-breath-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare(machines, math, entry=LAUNCH, yaw=row["yaw"])
            state = expected.state
            patch(state, POOL, bytes(148), machines)
            word(state, TERRAIN_STATE, MAP, machines)
            patch(state, TERRAIN_STATE + 4, bytes(28), machines)
            if map_id != row["map"]:
                map_id = row["map"]
                resource = files[
                    (
                        name_hash(r"o:\cdimage\game\stage\map" + str(map_id)),
                        name_hash("map.mcd"),
                    )
                ]
                if MAP + resource.size >= POOL - 8:
                    raise ValueError("fire-breath map overlaps owned items")
                load_map(machines, files, map_id)
                map_bytes = get(machines[0], MAP, resource.size)
            launched = None
            for stage in ("launch", "captured", "actual"):
                snapshots, calls = None, None
                for machine in machines:
                    machine.real_motion = True
                    machine.stub_blast = stage == "captured"
                    machine.attachments = (tuple(row["origin"]) + (0,),)
                    if stage != "launch":
                        for address, contents in launched.items():
                            put(machine, address, contents)
                        put(machine, POOL + 8, struct.pack("<i", row["before"]["age"]))
                        put(machine, ROTATION + 2, struct.pack("<h", row["after_yaw"]))
                        if breath_state(machine) != row["before"]:
                            raise ValueError(
                                f"fire-breath record {number} changed input"
                            )
                    put(machine, STACK_PAD, struct.pack("<I", expected.stack_pad))
                    machine.events.clear()
                    machine.indices.clear()
                    value = machine.checked_call(
                        LAUNCH if stage == "launch" else CONTROL,
                        ACTOR if stage == "launch" else POOL,
                    )
                    if stage == "launch":
                        if (
                            value & 0xFFFFFFFF != POOL + 8
                            or breath_state(machine) != row["launch"]
                        ):
                            raise ValueError(
                                f"fire-breath record {number} changed launch"
                            )
                    else:
                        cues = []
                        for event in machine.events:
                            if event[0] == "blast":
                                cues.append(
                                    ["blast", list(struct.unpack("<3i", event[2][:12]))]
                                )
                            elif event[0] == "sound":
                                cues.append(
                                    [
                                        "sound",
                                        list(struct.unpack("<3i", event[3][:12])),
                                        event[2],
                                    ]
                                )
                        if (
                            breath_state(machine) != row["after"]
                            or (("remove", POOL) not in machine.events) != row["alive"]
                            or cues != row["cues"]
                        ):
                            raise ValueError(
                                f"fire-breath record {number} changed update/cues"
                            )
                    current = {
                        address: get(machine, address, len(contents))
                        for address, contents in state.items()
                    }
                    if snapshots is None:
                        snapshots, calls = current, list(machine.events)
                    elif snapshots != current or machine.events != calls:
                        raise ValueError(
                            f"fire-breath record {number} changed guarded state/callbacks"
                        )
                    if get(machine, MAP, len(map_bytes)) != map_bytes:
                        raise ValueError("fire-breath replay modified terrain")
                if stage == "launch":
                    launched = snapshots
            count += 1
    if not count:
        raise ValueError("fire-breath replay received no records")
    return count


def replay_blasts(machines, math, directory):
    count = 0
    with (directory / "jp-fire-blast-oracle.jsonl").open() as records:
        for number, line in enumerate(records):
            row = json.loads(line)
            expected = prepare(machines, math, entry=BLAST)
            patch(expected.state, POOL, bytes(148), machines)
            half(expected.state, COLLISION_COUNT, 1, machines)
            patch(
                expected.state,
                POSITION,
                struct.pack("<4i", *row["initial"]["position"], 0),
                machines,
            )
            step(machines, expected, BLAST)
            for machine in machines:
                initial = {
                    "size": list(read(machine, COLLISIONS + 48 + 28, "<3h")),
                    "flags": read(machine, COLLISIONS + 48 + 26, "<H")[0],
                    "owner": 0,
                    "position": list(read(machine, POOL + 40, "<3i")),
                    "age": read(machine, POOL + 8, "<i")[0],
                }
                if (
                    initial != row["initial"]
                    or read(machine, COLLISIONS + 48 + 36, "<I")[0] != ACTOR
                ):
                    raise ValueError(f"fire-blast record {number} changed launch")
            word(expected.state, POOL + 8, row["age"], machines)
            step(machines, expected, BLAST_CONTROL)
            for machine in machines:
                if (
                    read(machine, POOL + 8, "<i")[0] != row["after_age"]
                    or list(read(machine, COLLISIONS + 48 + 28, "<3h")) != row["size"]
                    or (("remove", POOL) not in machine.events) != row["alive"]
                ):
                    raise ValueError(
                        f"fire-blast record {number} changed expansion/expiry"
                    )
            count += 1
    if not count:
        raise ValueError("fire-blast replay received no records")
    return count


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
        raise ValueError("run exact GAME.EXE build before fire-breath checks")
    breath = compile_fixture(ROOT / "src/game.exe/fire_breath.c", CODE)
    blast = compile_fixture(ROOT / "src/game.exe/fire_blast.c", CODE + 4096)
    codes = (
        (LAUNCH, CODE, breath),
        (CONTROL, CODE + 256, b""),
        (BLAST, CODE + 4096, blast),
        (BLAST_CONTROL, CODE + 4096 + 324, b""),
    )
    machines = [
        BreathMachine(original),
        BreathMachine(rebuilt),
        BreathMachine(original, codes),
    ]
    math = GrappleMath(original)
    launches, controls, blasts, growth = checks(machines, math)
    print(
        f"Fire breath: {launches} launches, {controls} controls, {blasts} blast spawns, {growth} growth cases and {lifecycle(machines, math)} lifetime/recycling steps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        print(
            f"Existing JP fire records: {replay_breath(machines, math, args.private, args.volume)} breath and {replay_blasts(machines, math, args.private)} blast cases pass captured/real-child state, cues and guarded callbacks",
            flush=True,
        )


if __name__ == "__main__":
    main()
