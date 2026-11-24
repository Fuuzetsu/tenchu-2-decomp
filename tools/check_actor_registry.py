#!/usr/bin/env python3
"""Exercise the recovered campaign actor, cast and motion registration tables.

Original/rebuilt consumers also run with independently relocated C tables and
names. Authored clips supply every referenced ID; real registration, selection,
blending and spline playback run through the existing motion fixture. Matrix
publication remains supplied. These are instruction checks, not ordinary play.
"""

import hashlib
import json
import struct

from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import SAVED
from check_geometry import ROOT, SOURCE_ARENA
from check_motion import (
    CONTROLS,
    MANAGER,
    MODEL,
    PLAY,
    SELECT,
    MotionMachine,
    get,
    load_clip,
    put,
)
from check_motion_setup import COMMON, LIBRARY, REGISTER, clip_data, selected_state

MODULE = 0x800D0610
DEFINITIONS = 0x800D74E4
COMMON_ROWS = 0x800D2F68
CASTS = 0x800D82AC
WEAPONS = 0x80081E5C
CLIP_BASES = (0x80100000, 0x80180000)
LIBRARY_LIST = 0x80150000
HEADER = 0x80161000
MODEL_BYTES = 0x5C + 3 * 0x58
CONTROL_BYTES = 4 * 20


def checked_call(machine, entry, *args):
    saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
    for register, value in zip(SAVED, saved, strict=True):
        machine.cpu.reg_write(register, value)
    result = machine.call(entry, *args, instruction_limit=2000000)
    if (
        machine.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
        or machine.cpu.reg_read(mips.UC_MIPS_REG_GP) != machine.gp
        or [machine.cpu.reg_read(register) for register in SAVED] != saved
    ):
        raise ValueError(f"actor registry consumer changed ABI at {entry:#x}")
    return result


def registrations(machine, address):
    rows = []
    for index in range(512):
        row = struct.unpack("<hhI", get(machine, address + index * 8, 8))
        rows.append(row)
        if row[0] < 0:
            if row != (-1, -1, 0):
                raise ValueError("unexpected original motion registry sentinel")
            return rows
    raise ValueError("unterminated motion registry")


def independent_tables():
    units = json.loads((ROOT / "config/units.json").read_text())["game/datamng.bin"]
    paths = [
        unit["source"]
        for unit in units
        if unit["source"].startswith("src/game/datamng.bin/actor_")
    ]
    if len(paths) != 19 or any(
        unit.get("size") for unit in units if unit["source"] in paths
    ):
        raise ValueError("actor table fixture requires all nineteen data-only units")
    source = ROOT / ".build/fixtures/actor_registry_tables.c"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(
        "".join(f'#include "../../{path}"\n' for path in paths)
        + "\nvoid *FixtureActorTable(int which)\n{\n"
        + "    if (which == 0) return ActorDefinitions;\n"
        + "    if (which == 1) return CommonMotionRegistrations;\n"
        + "    return MapActorKinds;\n}\n"
    )
    return compile_fixture(
        source,
        SOURCE_ARENA,
        data_address=SOURCE_ARENA + 0x1000,
        target="game/datamng.bin",
    )


def inspect_tables(cases):
    original = cases[0]["machine"]
    actors = list(struct.iter_unpack("<hhII4hI", get(original, DEFINITIONS, 131 * 24)))
    if actors[-1] != (-1, *([0] * 8)) or len({row[0] for row in actors}) != 131:
        raise ValueError("actor definition count/kinds/sentinel differ")
    addresses = sorted({COMMON_ROWS, *(row[3] for row in actors[:-1])})
    rows = {at: registrations(original, at) for at in addresses}
    if len(rows) != 86 or sum(map(len, rows.values())) != 2063:
        raise ValueError("motion registry count differs")
    if any(row[2] for table in rows.values() for row in table):
        raise ValueError("motion cache initializer is not zero")
    weapons = {
        row[0]
        for row in struct.iter_unpack("<hhI12hI", get(original, WEAPONS, 153 * 36))
    }
    if any(row[4] not in weapons or row[-1] for row in actors[:-1]):
        raise ValueError("actor weapon reference/model initializer differs")
    cast = get(original, CASTS, 2304)
    kinds = {row[0] for row in actors[:-1]}
    entries = 0
    for group in struct.iter_unpack("<16h", cast):
        end = group.index(-1)
        if any(kind not in kinds for kind in group[:end]) or any(group[end + 1 :]):
            raise ValueError(
                "mission cast references an unknown actor or has a nonzero tail"
            )
        entries += end
    if entries != 252:
        raise ValueError("mission cast entry count differs")
    for case in cases:
        machine = case["machine"]
        actual = list(
            struct.iter_unpack("<hhII4hI", get(machine, case["actors"], 131 * 24))
        )
        mapping = {COMMON_ROWS: case["common"]}
        names = {}
        for expected, row in zip(actors, actual, strict=True):
            if (*expected[:2], *expected[4:]) != (*row[:2], *row[4:]):
                raise ValueError("actor definition scalar fields differ")
            if expected[0] < 0:
                if row[2] or row[3]:
                    raise ValueError("actor sentinel contains a pointer")
                continue
            for index, bindings in ((2, names), (3, mapping)):
                if bindings.setdefault(expected[index], row[index]) != row[index]:
                    raise ValueError("actor name or motion registry sharing changed")
            name = get(machine, row[2], 32).split(b"\0", 1)[0]
            if name != get(original, expected[2], 32).split(b"\0", 1)[0]:
                raise ValueError("actor model name differs")
        if (
            len(names) != 78
            or len(set(names.values())) != 78
            or len(set(mapping.values())) != 86
        ):
            raise ValueError("distinct actor names or registries were merged")
        if case["relocated"] and any(
            not SOURCE_ARENA <= at < SOURCE_ARENA + len(case["expected"])
            for at in (
                *names.values(),
                *mapping.values(),
                case["actors"],
                case["casts"],
            )
        ):
            raise ValueError("independent actor data retained an original pointer")
        for at, table in rows.items():
            if registrations(machine, mapping[at]) != table:
                raise ValueError("relocated action/clip/cache records differ")
        if get(machine, case["casts"], len(cast)) != cast:
            raise ValueError("mission casts differ")
        case["registries"] = mapping
    return rows


def register_clips(cases, rows, phase):
    identities = sorted({row[1] for table in rows.values() for row in table[:-1]})
    clips = {
        identity: clip_data(
            identity,
            identity % 4,
            duration=0 if identity % 8 == 0 else 12,
            blend=identity % 3,
        )
        for identity in identities
    }
    addresses = {
        identity: CLIP_BASES[phase] + index * 0x100
        for index, identity in enumerate(identities)
    }
    if len(identities) != 1210:
        raise ValueError("referenced motion clip count differs")
    for case in cases:
        machine = case["machine"]
        pointers = {
            identity: load_clip(machine, clip, addresses[identity])
            for identity, clip in clips.items()
        }
        library = struct.pack(f"<{len(identities) + 1}I", *addresses.values(), 0)
        put(machine, LIBRARY_LIST, library)
        put(machine, LIBRARY, struct.pack("<I", LIBRARY_LIST))
        put(machine, COMMON, struct.pack("<I", case["common"]))
        clip_bytes = get(machine, CLIP_BASES[phase], len(identities) * 0x100)
        for original_at, table in rows.items():
            at = case["registries"][original_at]
            if checked_call(machine, REGISTER, at) & 0xFFFFFFFF != at:
                raise ValueError("motion registration returned a different table")
            expected = b"".join(
                struct.pack(
                    "<hhI", action, identity, addresses[identity] if action >= 0 else 0
                )
                for action, identity, _ in table
            )
            if get(machine, at, len(expected)) != expected:
                raise ValueError("motion registration/cache replacement differs")
            offset = at - case["base"]
            case["expected"][offset : offset + len(expected)] = expected
        if (
            get(machine, LIBRARY_LIST, len(library)) != library
            or get(machine, CLIP_BASES[phase], len(clip_bytes)) != clip_bytes
        ):
            raise ValueError("registration changed the supplied library/clips")
        case["pointers"] = pointers
        case["clip_bytes"] = clip_bytes
    return clips, addresses


def select_case(case, original_at, action, identity, clips, addresses, model_bones):
    machine = case["machine"]
    model = bytearray(b"\xa5" * MODEL_BYTES)
    struct.pack_into("<I", model, 0, HEADER)
    struct.pack_into("<h", model, 0x5A, -640)
    struct.pack_into("<3i", model, 0x74, 379, -777, 93)
    for bone in range(3):
        struct.pack_into("<4h", model, 0xAC + bone * 0x58, -6145, 2049, 32767, 0x4321)
    state = bytearray(
        struct.pack(
            "<4h5I",
            0x900,
            11,
            2,
            3,
            0x15555,
            next(iter(addresses.values())),
            MODEL,
            case["registries"][original_at],
            CONTROLS,
        )
    )
    controls = bytearray(b"\x96" * CONTROL_BYTES)
    put(machine, HEADER, struct.pack("<I4hI", 0xA0000000, -32768, model_bones, 0, 0, 0))
    for at, data in ((MODEL, model), (MANAGER, state), (CONTROLS, controls)):
        put(machine, at - 8, b"\x69" * 8 + data + b"\x96" * 8)
    expected = -1
    if identity is not None:
        clip = clips[identity]
        expected = selected_state(
            clip,
            case["pointers"][identity],
            model,
            state,
            controls,
            model_bones,
            action,
            clip["bones"],
            None,
            clip_address=addresses[identity],
        )
    machine.published.clear()
    if checked_call(machine, SELECT, MANAGER, action) != expected or machine.published:
        raise ValueError(
            f"actor motion selection differs: {original_at:#x}, {action:#x}"
        )
    for at, data in ((MODEL, model), (MANAGER, state), (CONTROLS, controls)):
        if get(machine, at - 8, len(data) + 16) != b"\x69" * 8 + data + b"\x96" * 8:
            raise ValueError(f"actor motion selection state/guard differs at {at:#x}")


def motion_state(case):
    machine = case["machine"]
    state = bytearray(get(machine, MANAGER - 8, 28 + 16))
    # Only this pointer differs between retail and independently relocated data.
    struct.pack_into("<I", state, 8 + 20, 0)
    return (
        get(machine, MODEL - 8, MODEL_BYTES + 16),
        bytes(state),
        get(machine, CONTROLS - 8, CONTROL_BYTES + 16),
        tuple(machine.published),
    )


def check_consumers(cases, rows, clips, addresses, *, all_actions):
    common = {action: identity for action, identity, _ in rows[COMMON_ROWS][:-1]}
    checked, frames = 0, 0
    for index, (at, table) in enumerate(rows.items()):
        own = {action: identity for action, identity, _ in table[:-1]}
        requests = list(own) if all_actions else list(own)[:1]
        fallback = next((action for action in common if action not in own), None)
        if fallback is not None:
            requests.append(fallback)
        requests.append(0x7FFF)
        if 0x7FFF in own or 0x7FFF in common:
            raise ValueError("missing-action fixture collides with a registered action")
        for action in requests:
            identity = own.get(action, common.get(action))
            for case in cases:
                select_case(case, at, action, identity, clips, addresses, index % 3 + 1)
            checked += 1
            if action != requests[0] or identity is None:
                continue
            clip = clips[identity]
            for _ in range(clip["duration"] + clip["blend"] + 3):
                outputs = []
                for case in cases:
                    case["machine"].published.clear()
                    result = checked_call(case["machine"], PLAY, MANAGER, 0)
                    outputs.append((result, motion_state(case)))
                if any(output != outputs[0] for output in outputs[1:]):
                    raise ValueError(
                        f"actor motion playback differs: {at:#x}, {action:#x}"
                    )
                frames += 1
    return checked, frames


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    images = []
    for target in ("game.exe", "game/datamng.bin"):
        original = (ROOT / specs[target]["path"]).read_bytes()
        rebuilt = (ROOT / ".build" / target / "image.bin").read_bytes()
        if (
            hashlib.sha256(original).hexdigest() != specs[target]["sha256"]
            or rebuilt != original
        ):
            raise ValueError(
                f"run the exact {target} build before actor registry checks"
            )
        images.append((original, rebuilt))
    source = independent_tables()
    cases = []
    for index in range(3):
        machine = MotionMachine(images[0][min(index, 1)])
        module = images[1][min(index, 1)]
        put(machine, MODULE, module)
        relocated = index == 2
        if relocated:
            machine.load_source(SOURCE_ARENA, source)
            actors, common, casts = (
                checked_call(machine, SOURCE_ARENA, which) & 0xFFFFFFFF
                for which in range(3)
            )
        else:
            actors, common, casts = DEFINITIONS, COMMON_ROWS, CASTS
        cases.append(
            dict(
                machine=machine,
                actors=actors,
                common=common,
                casts=casts,
                relocated=relocated,
                base=SOURCE_ARENA if relocated else MODULE,
                expected=bytearray(source if relocated else module),
            )
        )
    rows = inspect_tables(cases)
    selections, frames = 0, 0
    for phase in range(2):
        clips, addresses = register_clips(cases, rows, phase)
        count, ticks = check_consumers(
            cases, rows, clips, addresses, all_actions=phase == 0
        )
        selections += count
        frames += ticks
        for case in cases:
            machine = case["machine"]
            if get(machine, case["base"], len(case["expected"])) != case["expected"]:
                raise ValueError("registration/selection changed unrelated source data")
            if (
                get(machine, CLIP_BASES[phase], len(case["clip_bytes"]))
                != case["clip_bytes"]
            ):
                raise ValueError("motion selection/playback changed the supplied clips")
            if (
                case["relocated"]
                and get(machine, MODULE, len(images[1][1])) != images[1][1]
            ):
                raise ValueError(
                    "independent table consumer changed original module data"
                )
    print(
        "Actor registry: 130 actors / 78 names / 72 casts (252 entries) retain fields and sharing"
    )
    print(
        f"Motion tables: 86 registries / 1,977 mappings / 1,210 clips pass two cache bindings, "
        f"{selections} selections and {frames} carried frames in original/rebuilt/relocated C data"
    )


if __name__ == "__main__":
    main()
