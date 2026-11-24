#!/usr/bin/env python3
"""Check campaign dispatch and reuse the existing JP campaign-route records.

Phase handlers, pack loading and executable handoff are supplied boundaries.
This verifies routing, state publication and returned-call ABI, not mission play.
"""

import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_graphics import get, put
from check_map_models import owned
from check_map_objects import number
from check_sprite_spawns import half

RUN, CODE = 0x80062310, 0x801A0000
EVENT, EVENT_CODE, EVENT_PATH = 0x8006340C, CODE + 0x1000, 0x800131C4
TABLE, STARTS = 0x80084B2C, 0x80085B5C
CURRENT, CHARACTER, RESOURCE, MAP = 0x8008E9BC, 0x8008E9BE, 0x8008E9C0, 0x8008E9C2
PREVIOUS_MAP, PREVIOUS_CHARACTER, RESIDENT = 0x8008EBE0, 0x8008EBE2, 0x8008E938
MAPPING, GAME_MAPPING = 0x8008E4BC, 0x80081454
SAVE, MISSION, FLAGS, ENABLED = 0x80010000, 0x800107BD, 0x80010008, 0x8001000F
SAVE_PATH = 0x800130A0
BOUNDARIES = {
    0x8001515C: ("pack", 1),
    0x80062B90: ("introduction", 0),
    0x8006320C: ("movie", 0),
    0x8006340C: ("event", 0),
    0x8006343C: ("results", 1),
    0x80064494: ("failure", 0),
    0x80064A34: ("mission", 0),
    0x80014870: ("launch", 2),
    0x8001524C: ("module", 1),
    0x800D12CC: ("event_module", 0),
}
HANDLERS = {
    0: "introduction",
    0x10: "event",
    0x20: "movie",
    0x30: "mission",
    0x40: "results",
}
GP = (
    "CurrentSequence",
    "CurrentCharacter",
    "CurrentResource",
    "CurrentMap",
    "PreviousMissionArea",
)


class BoundaryStop(Exception):
    pass


class Boundaries:
    def configure(self, results=None, changes=None, stops=(), default=0):
        self.results = {key: list(values) for key, values in (results or {}).items()}
        self.changes, self.stops = changes or {}, set(stops)
        self.default, self.events, self.indices = default, [], Counter()

    def boundary(self, name, *args):
        index = self.indices[name]
        self.indices[name] += 1
        snapshot = tuple(
            self.read(at, fmt)
            for at, fmt in (
                (CURRENT, "<h"),
                (CHARACTER, "<h"),
                (RESOURCE, "<h"),
                (MAP, "<h"),
                (PREVIOUS_MAP, "<h"),
                (PREVIOUS_CHARACTER, "<h"),
                (RESIDENT, "<h"),
                (MAPPING, "<I"),
                (MISSION, "<B"),
                (FLAGS, "<B"),
                (ENABLED, "<B"),
            )
        )
        self.events.append((name, args, snapshot))
        if (name, index) in self.stops:
            raise BoundaryStop(
                ("sequence", snapshot[0])
                if name == "pack"
                else ("failed" if name == "failure" else name, None)
            )
        for at, data in self.changes.get((name, index), ()):
            self.write(at, data)
        if name in ("pack", "launch"):
            return 0
        values = self.results.get(name)
        return values.pop(0) if values else self.default


class CampaignMachine(ThinkingMachine, Boundaries):
    def __init__(self, image, code=None, event_code=None):
        super().__init__(image)
        self.code, self.event_code, self.execute_event = code, event_code, False
        if code:
            put(self, CODE, code)
        if event_code:
            put(self, EVENT_CODE, event_code)
        for at in (RUN, *BOUNDARIES):
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def read(self, at, fmt):
        return struct.unpack(fmt, get(self, at, struct.calcsize(fmt)))[0]

    def write(self, at, data):
        put(self, at, data)

    def observe(self, cpu, address, size, data):
        if address == RUN:
            if self.code:
                cpu.reg_write(mips.UC_MIPS_REG_PC, CODE)
            return
        if address == EVENT and self.execute_event:
            if self.event_code:
                cpu.reg_write(mips.UC_MIPS_REG_PC, EVENT_CODE)
            return
        name, count = BOUNDARIES[address]
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(count))
        result = self.boundary(name, *args)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


class ExpectedCampaign(Boundaries):
    def __init__(self, state, *, table=TABLE, starts=STARTS, sequence_limit=64):
        self.state = state
        self.table, self.starts = table, starts
        self.sequence_limit = sequence_limit

    def read(self, at, fmt="<h"):
        return number(self.state, at, fmt)

    def write(self, at, data):
        patch(self.state, at, data)

    def kind(self, sequence):
        return self.read(self.table + short(sequence) * 16, "<H") & 0xF0

    def mission(self, sequence):
        row = self.starts + self.read(CHARACTER) * 22
        return next((i for i in range(11) if self.read(row + i * 2) == sequence), None)

    def run(self):
        following = self.read(CURRENT)
        for at in (PREVIOUS_CHARACTER, PREVIOUS_MAP):
            half(self.state, at, -1)
        for _ in range(self.sequence_limit):
            result = 0
            half(self.state, CURRENT, following)
            record = self.table + following * 16
            following = self.read(record + 4)
            resource = self.read(record + 2)
            half(self.state, MAP, resource)
            half(self.state, RESOURCE, resource)
            self.boundary("pack", 0xFFFFFFFF)
            word(self.state, MAPPING, GAME_MAPPING)
            mission = self.mission(self.read(CURRENT))
            if mission is not None:
                self.write(MISSION, bytes((mission,)))
            kind = self.kind(self.read(CURRENT))
            if kind in HANDLERS:
                args = (0,) if kind == 0x40 else ()
                result = short(self.boundary(HANDLERS[kind], *args))
            if kind == 0x20:
                if following == 0 and self.kind(self.read(CURRENT)) == 0x20:
                    result = -2
            elif kind == 0x10:
                if result == 1 and following:
                    for _ in range(512):
                        if self.kind(following) not in (0x10, 0x20):
                            break
                        following = self.read(self.table + following * 16 + 4)
                    else:
                        raise ValueError("cyclic supplied story links")
                if result != -3:
                    result = short(self.boundary("failure")) if not following else 1
            elif kind == 0x30 and result < 0 and result != -3:
                following = self.read(self.table + self.read(CURRENT) * 16 + 6)
                result = short(self.boundary("failure")) if not following else 1
            if result <= 0:
                if result == -3:
                    following = 0
                elif self.read(ENABLED, "<B") and result != -1:
                    save = result != 0
                    if not result:
                        mission = self.mission(following)
                        if mission is not None:
                            self.write(MISSION, bytes((mission,)))
                            save = True
                    if save:
                        flags = self.read(FLAGS, "<B")
                        flags = (
                            flags | 8
                            if result == -2
                            else (flags & 0xE7) | (16 if result == -1 else 0)
                        )
                        self.write(FLAGS, bytes((flags,)))
                        self.boundary("launch", SAVE_PATH, 0)
                elif result == -2:
                    following = 0
                elif result == -1:
                    for at in (PREVIOUS_CHARACTER, PREVIOUS_MAP, RESIDENT):
                        half(self.state, at, -1)
                    following = self.read(
                        self.starts
                        + self.read(CHARACTER) * 22
                        + self.read(MISSION, "<B") * 2
                    )
                    for _ in range(65536):
                        if self.kind(following) == 0x30:
                            break
                        following = short(following + 1)
                    else:
                        raise ValueError("supplied retry scan has no gameplay row")
            if not following:
                return result if result < -1 else 0
        raise ValueError("supplied campaign did not reach a stopping boundary")


def setup(image, sequence=1, hero=0, mission=0, enabled=0):
    state = owned(
        (),
        (
            (SAVE - 8, 0x838),
            (TABLE - 64, 0x1300),
            (MAPPING - 8, 20),
            (RESIDENT - 8, 18),
            (CURRENT - 8, 24),
            (PREVIOUS_MAP - 8, 20),
            (TABLE + 32767 * 16 - 8, 32),
            (TABLE - 32768 * 16 - 8, 32),
        ),
    )
    patch(state, TABLE, image[TABLE - 0x80011800 : STARTS + 66 - 0x80011800])
    half(state, CURRENT, sequence)
    half(state, CHARACTER, hero)
    patch(state, MISSION, bytes((mission,)))
    patch(state, ENABLED, bytes((enabled,)))
    return state


def record(state, index, kind, following=0, failure=0, resource=0xFEDC):
    patch(
        state,
        TABLE + index * 16,
        struct.pack("<4H", kind, resource, following & 65535, failure & 65535),
    )


def synthetic(image, **options):
    state = setup(image, **options)
    for index, (kind, following, failure) in enumerate(
        (
            (0, 0, 0),
            (0x10, 2, 0),
            (0x20, 3, 0),
            (0x33, 4, 5),
            (0x40, 0, 0),
            (0x34, 0, 0),
            (0x50, 0, 0),
            (0, 0, 0),
        )
    ):
        record(state, index, kind, following, failure)
    record(state, -1, 0x50)
    for hero in range(3):
        patch(state, STARTS + hero * 22, struct.pack("<11h", 1, 4, 7, *([-1] * 8)))
    return state


def outcome(call):
    try:
        return ("return", call())
    except BoundaryStop as stopped:
        return stopped.args[0]


def check_case(machines, state, **config):
    for machine in machines:
        machine.configure(**config)
        for at, data in state.items():
            put(machine, at, bytes(data))
    expected = ExpectedCampaign(state)
    expected.configure(**config)
    wanted = outcome(expected.run)
    for machine in machines:
        actual = outcome(lambda: machine.checked_call(RUN))
        if actual != wanted:
            raise ValueError(f"campaign outcome differs: {actual} != {wanted}")
        if machine.events != expected.events:
            raise ValueError(
                f"campaign boundary/state order differs: {machine.events} != {expected.events}"
            )
    verify(machines, state)
    return wanted


def owned_checks(machines, image):
    count = 0
    for kind, status, following, enabled in itertools.product(
        (0, 0x10, 0x20, 0x33, 0x40, 0x50, 0xF3),
        (-32768, -4, -3, -2, -1, 0, 1, 2, 32767, 65535, 65536, 65537),
        (0, 3),
        (0, 1),
    ):
        state = synthetic(image, enabled=enabled)
        record(state, 1, kind, following, 5)
        check_case(machines, state, default=status, stops=(("pack", 1),))
        count += 1
    for hero, mission, enabled in itertools.product(
        (-1, 0, 1, 2, 3), (0, 1, 10, 11, 255), (0, 1)
    ):
        state = synthetic(
            image, hero=hero, mission=mission, enabled=enabled, sequence=7
        )
        patch(state, STARTS + hero * 22, struct.pack("<11h", *([-1] * 11)))
        half(state, STARTS + hero * 22 + mission * 2, 2)
        record(state, 7, 0x40)
        check_case(machines, state, default=-1, stops=(("pack", 1),))
        count += 1
    mutations = (
        (
            1,
            0,
            ("pack", 0),
            [(CURRENT, struct.pack("<h", 4)), (CHARACTER, struct.pack("<h", 2))],
        ),
        (
            1,
            1,
            ("event", 0),
            [
                (TABLE + 2 * 16 + 4, struct.pack("<h", 5)),
                (CURRENT, struct.pack("<h", 7)),
            ],
        ),
        (2, -3, ("movie", 0), [(CURRENT, struct.pack("<h", 4))]),
        (
            3,
            -1,
            ("mission", 0),
            [
                (CURRENT, struct.pack("<h", 5)),
                (TABLE + 5 * 16 + 6, struct.pack("<h", -1)),
            ],
        ),
        (
            4,
            -1,
            ("results", 0),
            [(CHARACTER, struct.pack("<h", 2)), (MISSION, bytes((255,)))],
        ),
        (4, -2, ("launch", 0), [(FLAGS, b"\x81"), (CURRENT, struct.pack("<h", 7))]),
    )
    for sequence, status, event, writes in mutations:
        state = synthetic(image, sequence=sequence, enabled=1)
        half(state, STARTS + 2 * 22 + 255 * 2, 3)
        if sequence == 2:
            record(state, 2, 0x20)
        check_case(
            machines,
            state,
            default=status,
            changes={event: writes},
            stops=(("pack", 1),),
        )
        count += 1
    for kind in (0x10, 0x20, 0x33, 0x40):
        state = synthetic(image)
        record(state, -32768, 0x50)
        record(state, 32767, 0x10, -32768)
        record(state, 1, kind, 32767, -32768)
        check_case(
            machines,
            state,
            default=1 if kind == 0x10 else -1,
            stops=(("pack", 1), ("failure", 0)),
        )
        count += 1
    for status in (-2, 0):
        state = synthetic(image, enabled=1)
        record(state, 1, 0, 4)
        check_case(machines, state, default=status, stops=(("launch", 0),))
        count += 1
    state = synthetic(image, sequence=0)
    record(state, 0, 0, 1)
    check_case(machines, state, results={"event": [1], "mission": [0], "results": [0]})
    return count + 1


def wrapper_checks(machines, image):
    statuses = (-32768, -4, -3, -2, -1, 0, 1, 32767, 65535, 65536, 65537, 0x12348000)
    cases = [
        (status, loaded, {})
        for status, loaded in itertools.product(statuses, (0, -1, 0x800D0610))
    ]
    cases.append(
        (
            -2,
            0,
            {
                ("module", 0): [
                    (CURRENT, struct.pack("<h", 32767)),
                    (MAPPING, struct.pack("<I", 0x12345678)),
                ],
                ("event_module", 0): [
                    (MISSION, b"\xff"),
                    (PREVIOUS_MAP, struct.pack("<2h", -32768, 32767)),
                ],
            },
        )
    )
    for status, loaded, changes in cases:
        state = synthetic(image)
        config = dict(
            results={"module": [loaded], "event_module": [status]}, changes=changes
        )
        for machine in machines:
            machine.configure(**config)
            machine.execute_event = True
            for at, data in state.items():
                put(machine, at, bytes(data))
        expected = ExpectedCampaign(state)
        expected.configure(**config)
        expected.boundary("module", EVENT_PATH)
        result = short(expected.boundary("event_module"))
        for machine in machines:
            if (
                machine.checked_call(EVENT) != result
                or machine.events != expected.events
            ):
                raise ValueError("event-module wrapper result or call order differs")
        verify(machines, state)
    for machine in machines:
        machine.execute_event = False
    return len(cases)


def replay(machines, image, private):
    count = 0
    for line in (private / "jp-campaign-route-oracle.jsonl").read_text().splitlines():
        saved = json.loads(line)
        state = setup(image, saved["sequence"], saved["hero"], saved["mission"])
        status = {"next": 0, "skip": 1, "retry": -1, "failure": -1}[saved["mode"]]
        actual = check_case(
            machines, state, default=status, stops=(("pack", 1), ("failure", 0))
        )
        destination = ("complete", None) if actual[0] == "return" else actual
        if destination != tuple(saved["expected"]):
            raise ValueError(
                f"saved campaign route differs at {count}: {destination} != {saved}"
            )
        count += 1
    if count != 483:
        raise ValueError(f"incomplete campaign route records: {count}")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("run the exact GAME.EXE build before campaign checks")
    code = compile_fixture(ROOT / "src/game.exe/campaign.c", CODE, GP)
    event_code = compile_fixture(ROOT / "src/game.exe/event_sequence.c", EVENT_CODE)
    machines = [
        CampaignMachine(original),
        CampaignMachine(rebuilt),
        CampaignMachine(rebuilt, code, event_code),
    ]
    count = owned_checks(machines, original)
    print(
        f"Campaign: {count} owned transitions pass retail/rebuilt/independent C; guarded state, boundary order and returned-call ABI",
        flush=True,
    )
    count = wrapper_checks(machines, original)
    print(
        f"Campaign: {count} event-module wrapper cases pass load/entry order, signed results, state and ABI",
        flush=True,
    )
    if args.private:
        count = replay(machines, original, args.private)
        print(
            f"Campaign: all {count} saved JP routes pass with the recorder's phase/pack/handoff boundaries"
        )


if __name__ == "__main__":
    main()
