#!/usr/bin/env python3
"""Check the complete trial input draft and its copied-actor sight transaction.

Reuses the main input rows and trial AI machine/layout. Sight, terrain sampling,
behavior callbacks, action and voice requests are supplied boundaries. Original
trial pad history, radar, alert, movement, RNG and integer distance code execute.
Owned cases and carried ticks do not establish ordinary play.
"""

from collections import Counter
import hashlib
import itertools
import json
import re

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_alert_programs import base as ai_base
from check_actor_input import base, owned_cases
from check_actor_idle import next_random
from check_actor_setup import read, write
from check_geometry import ROOT, short
from check_graphics import get, put
from check_trial_ai import (
    A,
    B,
    TARGET,
    MODULE,
    SEED,
    AIMachine,
    bindings,
    initialize as initialize_ai,
    snapshot as snapshot_ai,
)
from check_trial_engine import same

CODE, CALLBACK, OTHER = 0x80180000, 0x801F1000, 0x801D8000
DETECTIONS = 0x800107E8
BOUNDARIES = (
    "CheckActorSight",
    "SampleActorSurroundings",
    "NoticeCurrentActorCorpse",
    "ThinkActorVictory",
    "ThinkActorConfusion",
    "ThinkActorCorpse",
    "UpdatePadHistory",
)


class InputMachine(AIMachine):
    def __init__(self, image, module, symbols, gp, source=None):
        sources = (
            [(CODE, source, [(symbols["UpdateCurrentActorInput"], 0)])]
            if source
            else None
        )
        super().__init__(image, module, symbols, gp, sources)
        self.input_entries = {symbols[name]: name for name in BOUNDARIES}
        self.input_entries.update((CALLBACK + i * 16, f"behavior{i}") for i in range(4))
        self.row = {}
        for address in self.input_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.input_boundary, begin=address, end=address
            )

    def input_boundary(self, cpu, address, size, data):
        name = self.input_entries[address]
        first, second = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
        row, s = self.row, self.symbols
        result = 0
        if name == "UpdatePadHistory":
            self.events.append((name, first, short(second)))
            return
        if name == "CheckActorSight":
            current = read(self, s["CurrentActor"], "<I")[0]
            probe = first != current
            if probe:
                expected = bytearray(get(self, current, 360))
                expected[0x5C:0x60] = read(self, s["PlayerActor"], "<I")[0].to_bytes(
                    4, "little"
                )
                if get(self, first, 360) != expected:
                    raise ValueError(
                        "trial sight did not copy the complete live actor and replace its target"
                    )
            prefix = "probe_" if probe else "next_"
            write(self, first + 0x96, "<h", row[prefix + "angle"])
            write(self, first + 0xAC, "<i", row[prefix + "distance"])
            write(self, s["ActorFacingAngle"], "<i", row[prefix + "facing"])
            if probe:
                put(self, first + 0x165, b"\xa5\xb6\xc7")
                write(self, first + 0x4C, "<4i", 1111, 2222, 3333, 4444)
                if row["probe_current"]:
                    write(self, s["CurrentActor"], "<I", OTHER)
            self.events.append((name, "probe" if probe else "current"))
            result = row[prefix + "visibility"]
        elif name == "SampleActorSurroundings":
            self.events.append((name, first))
        elif name.startswith("behavior"):
            self.events.append((name,))
            if "callback_flags" in row:
                write(self, s["ActorThinkingFlags"], "<I", row["callback_flags"])
            result = short(row["routine_held"])
        else:
            self.events.append((name,))
            result = (
                0 if name == "NoticeCurrentActorCorpse" else short(row["routine_held"])
            )
        for i, register in enumerate(
            [mips.UC_MIPS_REG_V1, *range(mips.UC_MIPS_REG_T0, mips.UC_MIPS_REG_T7 + 1)]
        ):
            cpu.reg_write(register, 0x76540000 + i)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def case(**changes):
    return (
        base()
        | dict(
            next_facing=0,
            probe_visibility=0,
            probe_angle=123,
            probe_distance=2468,
            probe_facing=321,
            probe_current=False,
        )
        | changes
    )


def initialize(machine, row):
    initialize_ai(
        machine,
        ai_base(
            flags=row["flags"],
            kind=row["kind"],
            state=row["state"],
            health=row["health"],
            max_health=row["max_health"],
            action=row["action"],
            loops=row["loops"],
            held=row["held"],
            previous=row["previous"],
            padtime=row["padtime"],
            history=row["history"],
            position=row["position"],
            target_position=row["player_position"],
            selected=row["selected"],
            angle=row["angle"],
            distance=row["distance"],
            forced=row["forced"],
            seed=row["seed"],
            tick=row["tick"],
        ),
    )
    s = machine.symbols
    machine.row = row
    machine.leaf_value = -1
    put(machine, A + 0x94, get(machine, B, 92))
    write(machine, s["CurrentActorThinking"], "<I", A + 0x94)
    write(machine, A + 0x94, "<h", row["slot"])
    write(machine, A + 0x98, "<4B", *row["timers"])
    write(machine, A + 0x9C, "<h", row["elapsed"])
    write(machine, A + 0xC8, "<4i", *row["memory"], 0)
    write(machine, A + 0xB0, "<4i", row["floor"], row["rear_floor"], 0, 0)
    write(machine, A + 0xA4, "<4H", row["material"], row["rear_material"], 0, 0)
    write(machine, A + 0x10C, "<i", row["terrain_floor"])
    write(machine, A + 0x152, "<B", row["stock"])
    if row["flags"] & 0x10:
        write(machine, A + 0xE0, "<4I", *(CALLBACK + i * 16 for i in range(4)))
    else:
        write(
            machine,
            A + 0xE0,
            "<4I",
            CALLBACK,
            CALLBACK if row["has_suspicious"] else 0,
            0,
            0,
        )
    write(machine, A + 0x5C, "<I", (0, A, TARGET, OTHER)[row["target"]])
    write(machine, s["PlayerActor"], "<I", A if row["is_player"] else TARGET)
    write(machine, TARGET + 8, "<h", row["player_health"])
    put(
        machine, OTHER - 8, b"\x69" * 8 + get(machine, A, 360) + bytes(48) + b"\x96" * 8
    )
    write(machine, OTHER + 0x2C, "<I", OTHER + 0x170)
    write(machine, OTHER + 0x170, "<4i", 9000, 1000, 12000, -98)
    for name, fmt, value in (
        ("CurrentMap", "<h", row["map"]),
        ("ActorAlertTimer", "<h", row["alert"]),
        ("ActorRadarValue", "<i", row["radar"]),
        ("ActorPreviousRadarValue", "<i", row["previous_radar"]),
        ("ActorNearestDistance", "<i", row["nearest"]),
        ("ActorPlayerInput", "<H", row["player_held"]),
        ("ActorCombatPhase", "<h", row["phase"]),
        ("ActorVisibility", "<h", row["visibility"]),
        ("ConcealmentMode", "<i", row["script"]),
        ("CurrentSequence", "<h", row["sequence"]),
        ("PlayerSpotter", "<I", 0),
        ("ActorFacingAngle", "<i", row["facing"]),
        ("ActorSightRanges", "<i", 10000),
    ):
        write(machine, s[name], fmt, value)
    write(machine, s["ActorNoticePosition"], "<4i", *row["shared"], int(row["valid"]))
    write(machine, DETECTIONS, "<B", row["detections"])


def snapshot(machine):
    if (
        get(machine, OTHER - 8, 8) != b"\x69" * 8
        or get(machine, OTHER + 408, 8) != b"\x96" * 8
    ):
        raise ValueError("trial input crossed the alternate actor guard")
    return (
        snapshot_ai(machine),
        get(machine, OTHER - 8, 424),
        get(machine, DETECTIONS, 1),
        read(machine, machine.symbols["PlayerSpotter"], "<I"),
        read(machine, machine.symbols["CurrentActor"], "<I"),
    )


def observation(machine, result):
    s = machine.symbols
    return dict(
        result=result & 65535,
        flags=read(machine, A, "<I")[0],
        forced=read(machine, A + 0xC0, "<I")[0],
        seed=read(machine, SEED, "<I")[0],
        random=sum(event[0] == "rand" for event in machine.events),
        alert=read(machine, s["ActorAlertTimer"], "<h")[0],
        valid=bool(read(machine, s["ActorNoticePosition"] + 12, "<I")[0]),
        previous_radar=read(machine, s["ActorPreviousRadarValue"], "<i")[0],
        nearest=read(machine, s["ActorNearestDistance"], "<i")[0],
        player_held=read(machine, s["ActorPlayerInput"], "<H")[0],
        phase=read(machine, s["ActorCombatPhase"], "<h")[0],
        visibility=read(machine, s["ActorVisibility"], "<h")[0],
        detections=read(machine, DETECTIONS, "<B")[0],
        spotter=read(machine, s["PlayerSpotter"], "<I")[0],
        target=(0, A, TARGET, OTHER).index(read(machine, A + 0x5C, "<I")[0]),
        memory=list(read(machine, A + 0xC8, "<3i")),
    )


def run(machines, row):
    states = []
    for machine in machines:
        initialize(machine, row)
        result = machine.call("UpdateCurrentActorInput")
        actual = observation(machine, result)
        for name, wanted in row["wanted"].items():
            if actual[name] != wanted:
                raise ValueError(
                    f"trial input {name}: {actual[name]} != {wanted}; {row}"
                )
        if result != short(actual["result"]):
            raise ValueError("trial input return lost signed-halfword extension")
        states.append((result, snapshot(machine)))
    same(states, row)
    return observation(machines[0], states[0][0])


def check_shared(machines):
    checked = 0
    for values in owned_cases():
        # These groups exercise deliberate differences in the trial dispatcher.
        if "kind" in values:
            continue
        run(machines, case(**values))
        checked += 1
    return checked


def check_trial(machines):
    checked = 0
    for state, kind, angle in itertools.product(
        (10, 11), (0xF, 0x10, 0x11, 0x12), (-201, 0, 201)
    ):
        held = (
            0
            if state == 11 or kind in (0x10, 0x11)
            else 0xC0
            if angle < -200
            else 0x60
            if angle > 200
            else 0x40
        )
        run(
            machines,
            case(
                state=state,
                kind=kind,
                action=0xA00,
                next_angle=angle,
                wanted=dict(result=held),
            ),
        )
        checked += 1
    for flags, kind, visibility, live in itertools.product(
        (0x10, 0x11, 0x12, 0x13),
        (0x10, 0x30, 0x6A, 0xE0, 0xF0),
        (-2, -1, 0, 1, 2, 0x10001),
        (False, True),
    ):
        row = case(
            flags=flags,
            kind=kind,
            target=3,
            next_facing=77,
            probe_visibility=visibility,
            probe_current=live,
            script=3,
            detections=255,
        )
        run(machines, row)
        for machine in machines:
            output = OTHER if live else A
            accepted = short(visibility) == 1
            tail = get(machine, output + 0x165, 3)
            if (tail == b"\xa5\xb6\xc7") != accepted:
                raise ValueError(
                    "trial probe did not retain/discard the full actor copy"
                )
            if read(machine, machine.symbols["ActorFacingAngle"], "<i")[0] != (
                321 if accepted else 77
            ):
                raise ValueError("trial probe did not retain/restore the facing cache")
            if read(machine, DETECTIONS, "<B")[0] != (0 if accepted else 255):
                raise ValueError(
                    "trial probe detection did not wrap before concealment"
                )
            if read(machine, machine.symbols["PlayerSpotter"], "<I")[0] != (
                output if accepted else 0
            ):
                raise ValueError(
                    "trial probe lost the live actor when publishing detection"
                )
        checked += 1
    for held, ticks in itertools.product(
        (0x10, 0x20, 0x8000, 0xFFFF), (1, 2, 32768, 65535)
    ):
        row = case(
            is_player=True,
            flags=0,
            has_suspicious=False,
            forced=held << 16 | ticks,
            routine_held=0x1234,
            wanted=dict(result=held, player_held=held),
        )
        run(machines, row)
        checked += 1
    for flags, kind, script, sequence, map_id in itertools.product(
        (0x10, 0x11),
        (0, 0x10, 0x11, 0x30, 0x60, 0x6A, 0x6E, 0x70, 0xE0, 0xF0),
        (0, 1, 2, 3),
        (4, 200),
        (0, 1),
    ):
        local = kind & 0xF0 == 0x10
        visible = (
            1 if local or script < 2 or script == 2 and kind & 0xE0 == 0xE0 else -2
        )
        detected = (
            visible == 1
            and kind & 0xF0 not in (0, 0x10, 0x70)
            and not script
            and sequence != 200
        )
        run(
            machines,
            case(
                flags=flags,
                kind=kind,
                script=script,
                sequence=sequence,
                map=map_id,
                action=0x70C,
                next_visibility=1,
                detections=255,
                wanted=dict(
                    flags=0x12 if visible == 1 else 0x10,
                    visibility=visible,
                    detections=0 if detected else 255,
                    spotter=A if detected else 0,
                ),
            ),
        )
        checked += 1
    for kind, nearest, target in itertools.product(
        (0x10, 0x1F, 0x30, 0x6A), (-32768, -1, 0, 1), (2, 3)
    ):
        run(
            machines,
            case(
                kind=kind,
                nearest=nearest,
                target=target,
                wanted=dict(
                    nearest=nearest
                    if kind & 0xF0 == 0x10
                    else 0
                    if target == 2
                    else -32768
                    if nearest > 0
                    else nearest
                ),
            ),
        )
        checked += 1
    return checked


def check_carried(machines):
    states = []
    for machine in machines:
        initialize(
            machine,
            case(
                is_player=True,
                flags=0,
                has_suspicious=False,
                forced=0x200001,
                routine_held=0x1234,
                alert=3,
            ),
        )
        trace = []
        for tick in range(120):
            result = machine.call("UpdateCurrentActorInput")
            trace.append((result, observation(machine, result), snapshot(machine)))
            write(machine, machine.symbols["GameTick"], "<I", tick + 1)
        states.append(trace)
    same(states, "carried player forced turn/walk and pad history")
    seed, random = next_random(0)
    first, last = states[0][0][1], states[0][-1][1]
    if (
        first["result"] != 0x20
        or first["forced"] != 0x100000 | (random % 3 + 1) * 30
        or first["seed"] != seed
        or last["random"] != 1
        or last["forced"]
        or last["result"] != 0x1234
        or last["player_held"] != 0x1234
        or last["alert"]
    ):
        raise ValueError(
            "trial carried forced-input expiry or player publication differs"
        )
    return 120


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    images = {}
    for target in ("trial.exe", MODULE):
        original = (ROOT / specs[target]["path"]).read_bytes()
        rebuilt = (ROOT / ".build" / target / "image.bin").read_bytes()
        if (
            hashlib.sha256(original).hexdigest() != specs[target]["sha256"]
            or original != rebuilt
        ):
            raise ValueError(f"rebuild verified {target} before checking input")
        images[target] = original, rebuilt
    symbols = bindings()
    for name, value in re.findall(
        r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
        (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
    ):
        address = int(value, 16)
        if symbols.setdefault(name, address) != address:
            raise ValueError(f"conflicting overlay binding: {name}")
    source = compile_fixture(
        ROOT / "nonmatching/trial/datamng.bin/actor_input.c", CODE, target=MODULE
    )
    if len(source) != 6276:
        raise ValueError("review changed trial input draft extent")
    gp = int(specs[MODULE]["gp"], 0)
    machines = [
        InputMachine(images["trial.exe"][i], images[MODULE][i], symbols, gp)
        for i in range(2)
    ]
    machines.append(
        InputMachine(images["trial.exe"][0], images[MODULE][0], symbols, gp, source)
    )
    counts = Counter(
        shared=check_shared(machines),
        trial=check_trial(machines),
        carried=check_carried(machines),
    )
    print(
        f"trial input: {sum(counts.values())} retail/rebuilt/independent-draft cases; {dict(counts)}"
    )


if __name__ == "__main__":
    main()
