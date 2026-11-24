#!/usr/bin/env python3
"""Check trial actor/model loading and construction with owned resources.

Actual heap, file wrappers, model/coordinate, TIM, motion, AI and collision code
execute. Disc find/read replies, GPU transport and terminal equipment changes
are supplied. Scalar field/upload checks complement full owned-state comparison
against retail and independently linked C. This is not ordinary-play evidence.
"""

import itertools
import json
import re
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_setup import dimensions, model_header, weapon_row
from check_effect_pool import patch, word
from check_geometry import ROOT, SOURCE_ARENA, short, signed
from check_graphics import get, make_tim, put
from check_map_object_loading import bundle
from check_memory import chain
from check_models import IDENTITY_MATRIX
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings
from check_trial_mission import GP, read, store
from check_trial_placements import PlacementMachine, placement, state_for
from check_water_effects import peek

ASSETS, ORIGIN = 0x80150000, 0x80154008
HEADER, WEAPON, NAMES = ASSETS + 0x100, ASSETS + 0x400, ASSETS + 0x800
REGISTRY, LIBRARY, KEYS = ASSETS + 0x900, ASSETS + 0xA00, ASSETS + 0xE00
CLIPS = tuple(ASSETS + 0xB00 + i * 0x80 for i in range(3))
PARTS = ((120, -600, 30, -1), (-80, -200, 70, 0), (400, -100, -50, 1))
DIRECTORY = b"o:\\cdimage\\game\\actor\\"


def string(machine, at):
    return get(machine, at, 128).split(b"\0", 1)[0]


def model_file(parts=PARTS):
    data = bytearray(model_header(parts))
    struct.pack_into("<h", data, 4, 0)
    struct.pack_into("<hI", data, 10, 3, len(data))
    for i in range(3):
        data += struct.pack(
            "<Hh8B8B4h",
            (0x7FFF, 0x8000, 0xFFFF)[i],
            short((0x9FE3, 0x07E3, 0x0123)[i]),
            *(j * 31 & 255 for j in range(8)),
            *range(8),
            0,
            8,
            16,
            -1,
        )
    return bytes(data)


def motion_file(parts=3):
    data = bytearray(0x200)
    struct.pack_into("<4I", data, 0, 0x20, 0x60, 0xA0, 0)
    for i, at in enumerate((0x20, 0x60, 0xA0)):
        struct.pack_into(
            "<6hI" + "I" * parts,
            data,
            at,
            5 + i,
            0,
            parts,
            3 + i,
            123,
            -45,
            0x100,
            *([0x108] * parts),
        )
    return bytes(data)


class ConstructorMachine(PlacementMachine):
    calls = {
        **PlacementMachine.calls,
        "LoadTrialActorModel": 2,
        "LoadTrialMenuMotion": 1,
        "SetupMotionRegist": 1,
        "SetupMotionManager": 3,
        "OverlayMotion": 3,
        "CreateModelInstance": 1,
        "FreeModelInstance": 1,
        "InitModelPart": 2,
        "GetModelDimensions": 1,
        "SetModelPartCollision": 2,
        "SetActorCollision": 2,
        "FindNearbyCollision": 2,
        "EquipCurrentActorWeapon": 1,
        "RelocatePointerBundle": 1,
        "FreePointerBundle": 1,
        "LoadTimImage": 1,
        "GetTPage": 4,
        "LoadImage": 2,
        "DrawSync": 1,
        "FindDiscFile": 1,
        "PollFileRead": 0,
        "VSyncCallback": 1,
        "strcmp": 2,
    }
    execute = PlacementMachine.execute | {
        "CreateActor",
        "UpdateMotion",
        "SetActorWeapon",
        "LoadTrialActorModel",
        "LoadTrialMenuMotion",
        "LoadMotion",
        "SetupMotionRegist",
        "SetupMotionManager",
        "OverlayMotion",
        "CreateModelInstance",
        "FreeModelInstance",
        "InitModelPart",
        "GetModelDimensions",
        "SetModelPartCollision",
        "SetActorCollision",
        "FindNearbyCollision",
        "RelocatePointerBundle",
        "FreePointerBundle",
        "LoadTimImage",
        "GetTPage",
        "LoadFile",
        "strcmp",
        "LoadMissionActors",
    }

    def configure(self, state, callback=None, pads=(), prompt=0, stop=None):
        self.uploads, self.file_reads, self.equips = [], [], []
        self.files = {
            DIRECTORY + b"fixture.mdl": model_file(),
            DIRECTORY + b"fixture.arc": bytes(
                bundle((make_tim(0, list(range(16)), height=1),), 0)[0]
            ),
            b"o:\\cdimage\\game\\weapon\\fixture.mdl": model_file(((0, 0, 0, -1),)),
            b"o:\\cdimage\\menu\\image\\demo.mot": motion_file(),
            b"o:\\cdimage\\game\\weapon\\weapon.arc": bytes(64),
        }
        self.files[DIRECTORY + b"different.mdl"] = model_file()
        self.files[DIRECTORY + b"different.arc"] = self.files[
            DIRECTORY + b"fixture.arc"
        ]
        super().configure(state, callback, pads, prompt, stop)

    def observe(self, cpu, address, size, data):
        name = self.names[address]
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(self.calls[name])
        )
        path = string(self, args[0]) if name == "FindDiscFile" else None
        if name == "LoadImage":
            rect = struct.unpack("<4h", get(self, args[0], 8))
            if not 0 <= rect[2] * rect[3] <= 256:
                raise ValueError("upload exceeds owned image bytes")
            self.uploads.append((rect, get(self, args[1], rect[2] * rect[3] * 2)))
        if name == "EquipCurrentActorWeapon":
            self.equips.append(
                (read(self, self.symbols["CurrentActor"], "<I"), short(args[0]))
            )
        super().observe(cpu, address, size, data)
        s = self.symbols
        if name == "CreateActor" and 0x801FE000 <= args[1] < 0x801FF000:
            # The reviewed initializer draft has a smaller stack frame.
            self.events[-1] = (
                name,
                (short(args[0]), get(self, args[1], 16)),
                self.events[-1][2],
            )
        elif name == "sprintf":
            conversions = string(self, args[1]).count(b"%")
            if not 1 <= conversions <= 3:
                raise ValueError("unreviewed fixture format")
            values = (
                *args[1:],
                read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<I"),
            )
            self.events[-1] = (name, values[: conversions + 1], self.events[-1][2])
        elif name in ("LoadFile", "FindDiscFile"):
            self.events[-1] = (name, (string(self, args[0]),), self.events[-1][2])
        elif name == "LoadImage":
            self.events[-1] = (name, (self.uploads[-1][0], args[1]), self.events[-1][2])
        if name == "FindDiscFile":
            if path.endswith(b".mot"):
                self.files[path] = motion_file()
            elif path not in self.files:
                # Only supplied mission HUD/resource leaves consume these bytes.
                if b"actor\\" in path or b"weapon\\" in path:
                    raise ValueError(f"unexpected actor resource {path!r}")
                self.files[path] = bytes(64)
            self.file_reads.append(path)
            cpu.reg_write(mips.UC_MIPS_REG_V0, len(self.files[path]))
        elif name == "PollFileRead":
            path = string(self, s["FileReadName"])
            pointer = read(self, s["FileReadBuffer"], "<I")
            put(self, pointer, self.files[path])
            store(self, s["FileReadState"], -1, "<H")
            cpu.reg_write(mips.UC_MIPS_REG_V0, pointer)


def initial_state(machine, kind=3, cached=True, weapons=1, bank=0, parts=PARTS):
    s = machine.symbols
    state = state_for(machine)
    tail, end = 0x800D9948, 0x800D9AA0
    for at in list(state):
        if tail <= at and at + len(state[at]) <= end:
            del state[at]
    state[tail] = bytearray(get(machine, tail, end - tail))
    state[ASSETS - 8] = bytearray(b"\x69" * 8 + bytes(0x1000) + b"\x96" * 8)
    state[ORIGIN - 8] = bytearray(
        b"\x69" * 8
        + struct.pack("<4I", 0x7FFFFFFD, 0x80000003, 0xFFFE1DC0, 0x1234ABCD)
        + b"\x96" * 8
    )
    state[s["ActorDefinitions"] - 8] = bytearray(
        b"\x69" * 8 + bytes(5 * 24) + b"\x96" * 8
    )
    state[s["WeaponDefinitions"] - 8] = bytearray(
        b"\x69" * 8 + bytes(5 * 36) + b"\x96" * 8
    )
    state[s["MapActorKinds"]] = bytearray(struct.pack("<48h", *([-1] * 48)))
    state[s["ActorCollisions"] - 8] = bytearray(
        b"\x69" * 8 + b"\x5a" * (64 * 48) + b"\x96" * 8
    )
    state[s["FileReadName"]] = bytearray(80)
    state[s["SDKIdentityMatrix"]] = bytearray(IDENTITY_MATRIX)
    state[s["ModelColorTables"]] = bytearray(2048)
    state[s["CommonMotionRegistrations"]] = bytearray(
        struct.pack("<hhIhhI", 0, 5, 0, -1, 0, 0)
    )
    state[0] = bytearray(range(16))  # Reset retains its unconditional vector read.
    for name in (
        "ActorCount",
        "ActorCollisionCount",
        "CurrentCharacter",
        "CurrentMap",
        "CurrentSequence",
        "DeferImageSync",
    ):
        half(state, s[name], 0)
    for name in (
        "PackedFiles",
        "FixedFileReadBuffer",
        "FileVSyncCallback",
        "CommonMotionRegistry",
    ):
        word(state, s[name], 0)
    half(state, s["FileReadState"], -1)
    half(state, s["TrialActorTextureSlot"], 5)
    half(state, s["ActiveActorLimit"], 3)
    word(state, s["ModelDepthLimit"], 0x12348000)
    word(state, s["CurrentActor"], 0x8017C000)
    word(state, s["ProjectionOrigin"], 0)
    word(state, s["ProjectionOrigin"] + 4, 0)
    word(state, s["MotionLibrary"], LIBRARY)
    patch(state, HEADER, model_header(parts))
    patch(state, WEAPON, model_header(((0, 0, 0, -1),)))
    patch(state, NAMES, b"fixture\0fixture\0different\0")
    patch(state, LIBRARY, struct.pack("<4I", *CLIPS, 0))
    for i, clip in enumerate(CLIPS):
        patch(
            state,
            clip,
            struct.pack(
                "<6hI" + "I" * len(parts),
                i + 5,
                0,
                len(parts),
                3 + i,
                123,
                -45,
                KEYS,
                *([KEYS + 8] * len(parts)),
            ),
        )
    for i, action in enumerate((0, 0x100, 0x700, -1)):
        patch(state, REGISTRY + i * 8, struct.pack("<hhI", action, 5 + i, 0))
    for i, (k, name, model) in enumerate(
        (
            (0x3333, NAMES + 16, HEADER),
            (short(kind), NAMES, HEADER if cached else 0),
            (0x1234, NAMES + 8, 0),
            (0x1235, NAMES + 16, 0),
            (-1, 0, 0),
        )
    ):
        patch(
            state,
            s["ActorDefinitions"] + i * 24,
            struct.pack("<2hII4hI", k, 31, name, REGISTRY, 7, -321, 17, -222, model),
        )
    rows = weapon_row(2, 0, 0, 0, 0)
    rows += weapon_row(7, NAMES if weapons else 0, 0, 0, WEAPON if weapons == 2 else 0)
    rows += weapon_row(7, NAMES if weapons else 0, 1, 4, WEAPON)
    rows += weapon_row(-1, 0, 0, 0, 0x12345678)
    patch(state, s["WeaponDefinitions"], rows)
    if bank >= 0:
        patch(
            state,
            s["MapActorKinds"],
            struct.pack(
                "<16h", *([0x6666] * bank + [short(kind)] + [-1] * (15 - bank))
            ),
        )
    return state


def execute(machines, state, entry, *args, callback=None, pads=(), prompt=0):
    records = []
    for machine in machines:
        machine.mutations, machine.created_kinds = {}, {}
        machine.configure(state, callback, pads, prompt)
        result = machine.checked_call(machine.symbols[entry], *args)
        record = (
            result,
            machine.events[:],
            machine.uploads[:],
            machine.file_reads[:],
            machine.equips[:],
            {at: get(machine, at, len(data)) for at, data in state.items()},
        )
        for at, before in state.items():
            after = record[-1][at]
            if before[:8] == b"\x69" * 8 and before[-8:] == b"\x96" * 8:
                if after[:8] != before[:8] or after[-8:] != before[-8:]:
                    raise ValueError(f"{entry}: owned guard changed at {at:#x}")
        if records and record != records[0]:
            for a, b in itertools.zip_longest(record[1], records[0][1]):
                if a != b:
                    raise ValueError(f"{entry}: call/state differs: {a} != {b}")
            for at in state:
                if record[-1][at] != records[0][-1][at]:
                    offsets = [
                        hex(i)
                        for i, (a, b) in enumerate(
                            zip(record[-1][at], records[0][-1][at])
                        )
                        if a != b
                    ]
                    raise ValueError(
                        f"{entry}: memory differs at {at:#x}: {offsets[:20]}"
                    )
            raise ValueError(f"{entry}: result/upload/file/equip differs")
        records.append(record)
    return records[0]


def sources(symbols, extra_functions=()):
    wanted = {
        "CreateActor",
        "LoadMotion",
        "valloc",
        "FreeTrialActorPatrols",
        "CreateTrialActorPatrol",
        "SetupActorInventory",
        "GetDirection",
        "SetupActorThinking",
        "GetActorPatrolInput",
        "LoadFile",
        "LoadDiscFile",
        "FindPackedFile",
        "CreateModelInstance",
        "FreeModelInstance",
        "InitModelPart",
        "GetModelDimensions",
        "SetActorCollision",
        "SetModelPartCollision",
        "FindNearbyCollision",
        "SetActorWeapon",
        "LoadTimImage",
        "RelocatePointerBundle",
    } | set(extra_functions)
    units = json.loads((ROOT / "config/units.json").read_text())
    specs = json.loads((ROOT / "config/images.json").read_text())
    result, address = [], SOURCE_ARENA
    for target in ("trial.exe", "trial/datamng.bin"):
        base = int(specs[target]["load"], 0) - specs[target]["header_size"]
        for unit in units[target]:
            if not wanted.intersection(unit.get("functions", ())):
                continue
            code = compile_fixture(
                ROOT / unit["source"],
                address,
                unit.get("gp_externs", ()),
                target=target,
            )
            if len(code) != unit["size"]:
                raise ValueError(f"component extent changed: {unit['source']}")
            retail = base + int(unit["start"], 0)
            result.append(
                (
                    address,
                    code,
                    [(name, symbols[name] - retail) for name in unit["functions"]],
                )
            )
            address = (address + len(code) + 15) & ~15
    for file, name, gp, rodata in (
        ("actor_model", "LoadTrialActorModel", ("TrialActorTextureSlot",), None),
        (
            "mission_placements",
            "SetupTrialMissionActors",
            ("TrialRemainingEnemies",),
            None,
        ),
        ("mission", "RunTrialMission", GP, address + 0xC000),
    ):
        code = compile_fixture(
            ROOT / f"nonmatching/trial.exe/{file}.c",
            address,
            gp,
            target="trial.exe",
            rodata_address=rodata,
        )
        result.append((address, code, [(name, 0)]))
        address = (address + len(code) + 15) & ~15
    code = compile_fixture(
        ROOT / "nonmatching/trial/datamng.bin/mission_actors.c",
        address,
        target="trial/datamng.bin",
    )
    result.append((address, code, [("LoadMissionActors", 0)]))
    return result


def constructor_cases(machines):
    s, count = machines[0].symbols, 0
    kinds = (
        0,
        1,
        2,
        0x11,
        0x30,
        0x68,
        0x71,
        0x75,
        0x79,
        0x7A,
        0xE5,
        0xED,
        0xF6,
        0xF8,
        0xF9,
        0x100,
        0x168,
        -2,
    )
    for kind, cached, weapons, bank in itertools.product(
        kinds, (False, True), (0, 1, 2), (-1, 0, 11, 15)
    ):
        state = initial_state(machines[0], kind, cached, weapons, bank)
        record = execute(machines, state, "CreateActor", kind, ORIGIN)
        actor = record[0] & 0xFFFFFFFF
        machine = machines[0]
        if actor != s["MemoryBase"] + 8:
            raise ValueError("constructor did not allocate its actor first")
        shape = kind & 255
        size = dimensions(PARTS, (0, 0, 0, 0))
        if shape in (0x79, 0x7A):
            width, height = 200, 1000
        elif shape in (0x71, 0x75, 0xE5):
            width = height = (
                short((size[0] + size[2]) * 2) if shape == 0x71 else size[1]
            )
        else:
            shaped = shape in (0, 1, 2, 0x11, 0xED, 0xF6, 0xF8, 0xF9)
            width = 400 if shaped else min(short((size[0] + size[2]) * 2), 450)
            height = (
                1200
                if shape == 0x11
                else 2000
                if shape == 0xED
                else short(size[1] + 200)
            )
        ready = shape == 2
        expected_bank = 4 if bank < 0 else 8 if bank == 11 else bank + 5
        expected = bytearray(360)
        struct.pack_into(
            "<I4B2h2H4h4B",
            expected,
            0,
            2 if ready else 0,
            shape,
            int(ready),
            0,
            100,
            31,
            31,
            width & 65535,
            height & 65535,
            short((0x8000 - 17 * 125) * 16),
            -222,
            -321,
            0,
            0,
            expected_bank,
            0,
            0,
        )
        origin = struct.unpack("<4i", peek(state, ORIGIN, 16))
        vector = struct.pack(
            "<4i", origin[0], signed(origin[1] - 10), origin[2], origin[3]
        )
        for offset in (28, 60, 76):
            expected[offset : offset + 16] = vector
        # Pointers come from the separately verified model/heap/motion components.
        for offset, length in ((44, 8), (96, 24)):
            expected[offset : offset + length] = get(machine, actor + offset, length)
        model = read(machine, actor + 96, "<I")
        control = read(machine, actor + 144, "<I")
        struct.pack_into(
            "<4h5I",
            expected,
            120,
            0x100 if ready else 0,
            -4 if ready else -3,
            0,
            len(PARTS),
            0xFFFFFFFF,
            CLIPS[int(ready)],
            model,
            REGISTRY,
            control,
        )
        struct.pack_into(
            "<I",
            expected,
            224,
            read(machine, s["ActorThinkingRegistrations"] + 12, "<I"),
        )
        struct.pack_into("<I", expected, 284, s["WeaponDefinitions"] + 36)
        if get(machine, actor, 360) != expected:
            raise ValueError(
                f"constructor scalar fields differ for {kind, cached, weapons, bank}"
            )
        if read(machine, actor + 120, "<h") != (0x100 if ready else 0):
            raise ValueError("constructor chose the wrong initial motion")
        if get(machine, read(machine, actor + 44, "<I"), 16) != vector:
            raise ValueError("root position did not retain wrapped origin")
        if (
            read(machine, s["ActorCount"], "<h") != 1
            or read(machine, s["Actors"], "<I") != actor
        ):
            raise ValueError("constructor registry/count differs")
        if read(machine, s["ActorDefinitions"] + 26, "<h") != 31:
            raise ValueError("trial incorrectly applied main kind-68 health mutation")
        if record[4] != ([(actor, 0)] if ready else []):
            raise ValueError("constructor equipment handoff differs")
        if read(machine, s["CurrentActor"], "<I") != 0x8017C000:
            raise ValueError("equipment wrapper failed to restore the current actor")
        pointers = struct.unpack("<5I", get(machine, actor + 100, 20))
        if (
            any(pointers[i] for i in (1, 2, 3))
            or bool(pointers[0]) != bool(weapons)
            or bool(pointers[4]) != bool(weapons)
        ):
            raise ValueError("weapon slots differ")
        if weapons:
            for part, pointer in zip((0, 1), (pointers[0], pointers[4])):
                if read(machine, pointer + 76, "<I") != model + 92 + part * 88:
                    raise ValueError("weapon attachment parent differs")
        if read(machine, s["ActorCollisionCount"], "<h") != 1 + int(
            shape in (0x71, 0x75, 0xE5)
        ):
            raise ValueError("constructor collision registration count differs")
        if not cached:
            model = read(machine, s["ActorDefinitions"] + 24 + 20, "<I")
            if read(machine, s["ActorDefinitions"] + 48 + 20, "<I") != model or read(
                machine, s["ActorDefinitions"] + 72 + 20, "<I"
            ):
                raise ValueError("trial did not propagate only matching model names")
        count += 1
    return count


def loader_cases(machines):
    s, count = machines[0].symbols, 0
    source = model_file()
    for kind, slot in itertools.product(
        (
            -2,
            -1,
            0,
            1,
            2,
            3,
            0x7F,
            0x80,
            0x81,
            0x82,
            0x83,
            0xF6,
            0xF8,
            0xF9,
            0xFA,
            0x10000,
            0x10080,
        ),
        (-1, 0, 1, 4, 5),
    ):
        state = initial_state(machines[0])
        table = s["ActorTexturePlacements"]
        state[table - 8] = bytearray(
            struct.pack("<4h", -32760, 32760, -32001, 32001)
            + get(machines[0], table, 6 * 8)
        )
        half(state, s["TrialActorTextureSlot"], slot)
        record = execute(machines, state, "LoadTrialActorModel", kind, NAMES)
        machine = machines[0]
        header = record[0] & 0xFFFFFFFF
        fixed = short(kind) in (0, 1, 2, 0x80, 0x81, 0x82, 0xF8, 0xF9)
        if read(machine, s["TrialActorTextureSlot"], "<h") != slot - int(not fixed):
            raise ValueError("model loader changed the wrong texture slot")
        rows = [DIRECTORY + b"fixture.arc"] if slot >= 0 else []
        if record[3] != rows + [DIRECTORY + b"fixture.mdl"]:
            raise ValueError("texture/archive acquisition order changed")
        if len(record[2]) != (2 if fixed else 4) * int(slot >= 0):
            raise ValueError("texture relocation upload count changed")
        px, py, cx, cy = struct.unpack("<4h", peek(state, table + slot * 8, 8))
        bx, by, bcx, bcy = struct.unpack("<4h", peek(state, table, 8))
        if slot >= 0 and not fixed:
            expected = (
                (short(px + 640 - bx), short(py + 96 - by), 5, 1),
                (short(cx + 640 - bcx), short(cy + 480 - bcy), 16, 1),
            )
            if tuple(rect for rect, _ in record[2][2:]) != expected:
                raise ValueError("relocated image/CLUT coordinates differ")
            if record[2][2][1] != record[2][0][1] or record[2][3][1] != record[2][1][1]:
                raise ValueError("relocated uploads changed pixel/palette bytes")
        faces = read(machine, header + 12, "<I")
        expected_faces = bytearray(source[16 + len(PARTS) * 16 :])
        if not fixed:
            page = ((px & 0x3FF) >> 6) | ((py & 0x100) >> 4) | ((py & 0x200) << 2)
            for i in range(3):
                at = i * 28
                palette, texture = struct.unpack_from("<Hh", expected_faces, at)
                x = short(cx - bcx + (palette & 63) * 16)
                y = short(cy - bcy + (short(palette) >> 6))
                struct.pack_into(
                    "<HH",
                    expected_faces,
                    at,
                    ((x >> 4) | (y << 6)) & 65535,
                    (page | (texture & ~31)) & 65535,
                )
                if slot & 1:
                    for vertex in range(4):
                        expected_faces[at + 5 + vertex * 2] ^= 128
        if get(machine, faces, len(expected_faces)) != expected_faces:
            raise ValueError(f"face relocation differs for {kind, slot}")
        # The archive and temporary model are freed; the returned MDL stays live.
        used = [(at, words) for at, words in chain(machine, s) if words & 0x80000000]
        if len(used) != 1 or used[0][0] + 8 != header:
            raise ValueError("model loader retained an archive/temporary allocation")
        count += 1
    return count


def reset_cases(machines):
    s, count = machines[0].symbols, 0
    for cached, weapons in itertools.product((False, True), (0, 1, 2)):
        state = initial_state(machines[0], 3, cached, weapons)
        record = execute(machines, state, "CreateActor", 3, ORIGIN)
        state = {at: bytearray(data) for at, data in record[-1].items()}
        heap_before = bytes(state[s["MemoryBase"] - 8])
        actors_before = bytes(state[s["Actors"] - 8])
        result = execute(machines, state, "CreateActor", -1, 0)
        machine = machines[0]
        if (
            result[0] != 0
            or result[-1][s["MemoryBase"] - 8] != heap_before
            or result[-1][s["Actors"] - 8] != actors_before
        ):
            raise ValueError("actor reset unexpectedly freed or erased retained actors")
        if (
            read(machine, s["ActorCount"], "<h")
            or read(machine, s["TrackedActor"], "<I")
            or read(machine, s["TrialActorTextureSlot"], "<h") != 5
        ):
            raise ValueError("actor reset globals differ")
        for i in range(3):
            if read(machine, s["WeaponDefinitions"] + i * 36 + 32, "<I"):
                raise ValueError("reset retained a weapon header cache")
        if read(machine, s["WeaponDefinitions"] + 3 * 36 + 32, "<I") != 0x12345678:
            raise ValueError("reset changed the weapon sentinel")
        if any(
            name in ("valloc", "vfree", "FreeModelInstance") for name, _, _ in result[1]
        ):
            raise ValueError("reset reached an allocation/release boundary")
        count += 1
    return count


def boundary_cases(machines):
    s, count = machines[0].symbols, 0
    # The original copies the input vector before allocating, but reloads its
    # pad separately for home and again for root rotation after model creation.
    state = initial_state(machines[0], 3, True, 0)

    def origin_changes(machine, name, index):
        if name == "valloc" and index == 0:
            put(machine, ORIGIN, struct.pack("<4i", 11, 22, 33, 0x43216789))
        if name == "CreateModelInstance" and index == 0:
            store(machine, ORIGIN + 12, 0x12349876)
        if name == "SetActorCollision":
            store(machine, s["ActorCount"], 19, "<H")

    record = execute(machines, state, "CreateActor", 3, ORIGIN, callback=origin_changes)
    actor = record[0] & 0xFFFFFFFF
    for machine in machines:
        position = read(machine, actor + 44, "<I")
        rotation = read(machine, actor + 48, "<I")
        if (
            read(machine, actor + 72, "<I") != 0x43216789
            or read(machine, rotation + 2, "<H") != 0x9876
        ):
            raise ValueError("constructor lost the separate live pad reads")
        if (
            read(machine, position + 12, "<I") != 0x1234ABCD
            or read(machine, position) != 0x7FFFFFFD
        ):
            raise ValueError("constructor reloaded the cached origin vector")
        if (
            read(machine, s["ActorCount"], "<h") != 20
            or read(machine, s["Actors"] + 19 * 4, "<I") != actor
        ):
            raise ValueError("constructor did not reload the registry count")
    count += 1
    for new_kind, sequence in itertools.product(
        (0, 2, 0x11, 0xED), (-32768, 93, 94, 32767)
    ):
        state = initial_state(machines[0], 3, True, 0)
        half(state, s["CurrentSequence"], sequence)

        def definition_changes(machine, name, index):
            if name == "memset" and index == 0:
                store(machine, s["ActorDefinitions"] + 24, new_kind, "<H")
                store(machine, s["ActorDefinitions"] + 26, -17, "<H")

        record = execute(
            machines, state, "CreateActor", 3, ORIGIN, callback=definition_changes
        )
        actor = record[0] & 0xFFFFFFFF
        ready = new_kind == 2 or new_kind == 0 and sequence > 93
        for machine in machines:
            if (
                read(machine, actor + 4, "<B") != new_kind
                or read(machine, actor + 8, "<h") != -17
            ):
                raise ValueError("constructor cached definition fields before clearing")
            if read(machine, actor + 5, "<B") != int(ready):
                raise ValueError("constructor readiness lost kind/sequence gates")
        count += 1
    # Relocated textures read the current slot separately after uploads and
    # after GetTPage. All changing slots remain inside the owned table.
    for boundary in ("LoadImage", "GetTPage", "FreeModelInstance"):
        state = initial_state(machines[0])

        def change_slot(machine, name, index):
            if name == boundary and index == 0:
                store(machine, s["TrialActorTextureSlot"], 2, "<H")

        execute(machines, state, "LoadTrialActorModel", 3, NAMES, callback=change_slot)
        if any(
            read(machine, s["TrialActorTextureSlot"], "<h") != 1 for machine in machines
        ):
            raise ValueError("loader did not decrement the live texture slot")
        count += 1
    return count


def motion_cases(machines):
    s, cases = machines[0].symbols, 0
    for mode in (-32768, -1, 0, 1, 32767, 65535, 65536):
        state = initial_state(machines[0])
        for entry, args in (
            ("LoadMotion", (0, 7)),
            ("LoadTrialMenuMotion", (mode,)),
            ("LoadTrialMenuMotion", (-1,)),
        ):
            record = execute(machines, state, entry, *args)
            machine = machines[0]
            pointer = read(machine, s["MotionLibrary"], "<I")
            if entry == "LoadMotion" or short(args[0]) >= 0:
                if not pointer:
                    raise ValueError("motion load returned no library")
                for i, offset in enumerate((0x20, 0x60, 0xA0)):
                    if read(machine, pointer + i * 4, "<I") != pointer + offset:
                        raise ValueError("motion library pointer relocation differs")
                    if struct.unpack(
                        "<4I", get(machine, pointer + offset + 12, 16)
                    ) != (pointer + 0x100, *([pointer + 0x108] * 3)):
                        raise ValueError("motion position/rotation keys differ")
            elif pointer:
                raise ValueError("negative menu-motion mode did not clear the library")
            if entry == "LoadMotion":
                if (
                    read(machine, s["CommonMotionRegistry"], "<I")
                    != s["CommonMotionRegistrations"]
                ):
                    raise ValueError("main motion load did not register common motions")
            state = {at: bytearray(data) for at, data in record[-1].items()}
            cases += 1
    for mask in (0, 1, 2, 4, 8, 0xFFFFFFFF):
        state = initial_state(machines[0], 3, True, 0)
        record = execute(machines, state, "CreateActor", 3, ORIGIN)
        actor = record[0] & 0xFFFFFFFF
        state = {at: bytearray(data) for at, data in record[-1].items()}
        control = read(machines[0], actor + 144, "<I")
        before_manager = peek(state, actor + 120, 28)
        before_controls = peek(state, control, 4 * 20)
        patch(
            state, CLIPS[1] + 12, struct.pack("<4I", KEYS + 0x40, *([KEYS + 0x48] * 3))
        )
        expected_controls = bytearray(before_controls)
        for i in range(4):
            replace = i == 3 or bool(mask & (1 if i == 0 else 1 << (i - 1)))
            if replace:
                struct.pack_into(
                    "<I", expected_controls, i * 20, KEYS + (0x40 if i == 0 else 0x48)
                )
        record = execute(machines, state, "OverlayMotion", actor + 120, 0x100, mask)
        if record[0] != 6:
            raise ValueError("motion overlay returned the wrong motion id")
        for machine in machines:
            if get(machine, actor + 120, 28) != before_manager:
                raise ValueError("overlay did not restore base motion counters/pointer")
            # The last bone is deliberately not restored, even with mask zero.
            if get(machine, control, 80) != expected_controls:
                raise ValueError(
                    "overlay root/bone masks or retained final bone differ"
                )
        cases += 1
    return cases


def mission_state(machine, objective):
    s = machine.symbols
    state = initial_state(machine, 0, True, 0)
    half(state, s["TrialMissionHeaderData"] + 0x206, objective)
    patch(
        state,
        s["ActorDefinitions"],
        struct.pack("<2hII4hI", 0, 31, NAMES, REGISTRY, 7, 60, 17, -222, 0),
    )
    kinds = (0x10 if objective in (3, 4) else 3, 0x11, 0x60)
    for i, kind in enumerate(kinds, 1):
        patch(
            state,
            s["ActorDefinitions"] + i * 24,
            struct.pack(
                "<2hII4hI",
                kind,
                31,
                NAMES + (16 if i & 1 else 0),
                REGISTRY,
                7,
                60,
                17,
                -222,
                0,
            ),
        )
        placement(
            state, s, i, kind, 17, 13, (0, 1, 2, 3, 0) if i == 1 else (0xA4, 0xD8)
        )
    placement(state, s, 4, 0x90, 17, 13)
    return state, kinds


def mission_cases(machines):
    s, cases, frames = machines[0].symbols, 0, 0
    for objective, failure in itertools.product(range(7), (False, True)):
        state, kinds = mission_state(machines[0], objective)

        def simulate(machine, name, index):
            if name != "ComputeActorCollisions":
                return
            player = read(machine, s["PlayerActor"], "<I")
            if failure:
                store(machine, player + 8, 0, "<H")
                store(machine, player + 124, -32768, "<H")
            if objective in (1, 2):
                actor = read(machine, s["Actors"] + 4, "<I")
                store(machine, actor + 8, 0, "<H")
            if objective == 5:
                store(machine, s["TrialItemCarriers"], player)
            if objective == 6:
                for i in (1, 2, 3):
                    store(machine, s["TrialItemCarriers"] + 4 * i, player)

        record = execute(machines, state, "RunTrialMission", callback=simulate)
        created = [
            short(args[0]) for name, args, _ in record[1] if name == "CreateActor"
        ]
        if created != [0, *kinds, -1]:
            raise ValueError(
                "mission did not create the player and all three placements before reset"
            )
        if record[0] != int(failure):
            raise ValueError(
                f"constructed mission returned {record[0]} for {objective, failure}"
            )
        machine = machines[0]
        if read(machine, s["ActorCount"], "<h") or read(
            machine, s["LastAllocation"], "<I"
        ):
            raise ValueError("mission did not reset actor count/allocation marker")
        freed = {args[0] for name, args, _ in record[1] if name == "vfree"}
        blocks = dict(chain(machine, s))
        for i in (1, 2, 3):
            actor = read(machine, s["Actors"] + i * 4, "<I")
            patrol = read(machine, actor + 220, "<I")
            if patrol not in freed or blocks.get(actor - 8, 0) & 0x80000000 == 0:
                raise ValueError(
                    "mission changed the patrol-free/retained-actor distinction"
                )
        frames += sum(name == "UpdateCamera" for name, _, _ in record[1])
        # The next allocation performs the retail arena reset; no destructor is
        # invented for the actor/model allocations deliberately left in RAM.
        state = {at: bytearray(data) for at, data in record[-1].items()}
        record = execute(machines, state, "valloc", 32)
        if record[0] & 0xFFFFFFFF != s["MemoryBase"] + 8:
            raise ValueError("next allocation did not reclaim the actor arena")
        if chain(machines[0], s) != [
            (s["MemoryBase"], 0x80000008),
            (s["MemoryBase"] + 40, 0x483FE - 10),
        ]:
            raise ValueError("arena reset did not restore the retail capacity")
        cases += 1
    return cases, frames


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    images = verified_images("trial.exe", specs)
    modules = verified_images("trial/datamng.bin", specs)
    symbols = bindings()
    symbols.update(
        {
            name: int(at, 16)
            for name, at in re.findall(
                r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
                (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
            )
        }
    )
    symbols.update(MemoryBase=0x800DB000, SDKIdentityMatrix=0x800CA770)
    pack = sources(symbols)
    machines = [
        ConstructorMachine(images[0], modules[0], symbols),
        ConstructorMachine(images[1], modules[1], symbols),
        ConstructorMachine(images[1], modules[1], symbols, pack),
    ]
    count = constructor_cases(machines)
    print(f"Trial actor construction: {count} cases pass", flush=True)
    count = loader_cases(machines)
    print(f"Trial actor textures/models: {count} scalar cases pass", flush=True)
    count = reset_cases(machines)
    print(f"Trial actor reset: {count} retained-heap cases pass", flush=True)
    count = boundary_cases(machines)
    print(f"Trial actor/resource live boundaries: {count} cases pass", flush=True)
    count = motion_cases(machines)
    print(f"Trial motion load/release: {count} transitions pass", flush=True)
    count, frames = mission_cases(machines)
    print(
        f"Trial constructed missions: {count} complete returns / {frames} frames and arena reclamations pass",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
