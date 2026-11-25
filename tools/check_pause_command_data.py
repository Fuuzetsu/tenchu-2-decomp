#!/usr/bin/env python3
"""Run complete GAME missions with relocated pause commands and TIM parser C.

Actual input-history matching, pause pixels, objective checks and cleanup execute.
The established mission fixture supplies actors, resources, pad and device calls;
these authored sessions do not establish ordinary play.
"""

import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch
from check_geometry import ROOT, memory_address
from check_graphics import get, put
import check_mission as mission
from check_map_objects import number
from check_sprite_spawns import half
from check_trial_camera import verified_images

TABLE, SIZE = 0x80085C2C, 76
RELOCATED, TIM_CODE, TIM = mission.CODE + 0x9000, mission.CODE + 0x10000, 0x80073DD0
HISTORY = 0x801FF000 - 0x140 + 0xA0


def source_image(payload):
    wrapper = ROOT / ".build/fixtures/pause_command_mission.c"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '#include "../../src/game.exe/pause_command_data.c"\n'
        '#include "../../src/game.exe/mission.c"\n'
    )
    code = compile_fixture(
        wrapper, mission.CODE, mission.GP, mission.RODATA, data_address=RELOCATED
    )
    if code[RELOCATED - mission.CODE :] != payload:
        raise ValueError("independent pause command data differs")
    tim = compile_fixture(ROOT / "src/sdk/gs_tim.c", TIM_CODE)
    if len(tim) != 228:
        raise ValueError("complete TIM parser source extent changed")
    return code, tim


class PauseMachine(mission.MissionMachine):
    def __init__(self, image, code=None, tim=None, *, witness, lane):
        self.table = RELOCATED if code else TABLE
        self.tim = tim
        self.witness, self.lane = witness, lane
        self.calls, self.seen, self.active = 0, set(), False
        self.reads, self.tim_calls, self.tim_entries = [], 0, 0
        super().__init__(image, code)
        if tim:
            put(self, TIM_CODE, tim)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.enter_tim, begin=TIM_CODE, end=TIM_CODE
            )
        for base in {TABLE, self.table}:
            for alias in (base, memory_address(base)):
                self.cpu.hook_add(
                    unicorn.UC_HOOK_MEM_READ,
                    self.table_read,
                    begin=alias,
                    end=alias + SIZE - 1,
                )

    def table_read(self, cpu, access, address, size, value, data):
        if not self.active:
            return
        at = memory_address(address) | 0x80000000
        if self.code and TABLE <= at < TABLE + SIZE:
            raise ValueError(f"mission read original pause command data: {at:#x}")
        offset = at - self.table
        self.seen.update(range(offset, offset + size))
        self.reads.append((offset, size, get(self, at, size)))

    def enter_tim(self, cpu, address, size, data):
        self.tim_entries += 1

    def configure(self, state, *, history=None, **options):
        super().configure(state, **options)
        self.reads = []
        if history is not None:
            put(self, HISTORY, struct.pack("<" + "h" * len(history), *history))
        self.history_tail = get(self, HISTORY + 60, 4)
        before = get(self, TABLE - 8, SIZE + 16)
        self.guards = before[:8], before[-8:]
        if self.code:
            put(self, RELOCATED - 8, before)
            put(self, TABLE, b"\xd3" * SIZE)
            self.changes = {
                key: [
                    (at + RELOCATED - TABLE if TABLE <= at < TABLE + SIZE else at, data)
                    for at, data in writes
                ]
                for key, writes in self.changes.items()
            }

    def call(self, *args, **kwargs):
        self.active = True
        try:
            return super().call(*args, **kwargs)
        finally:
            self.active = False

    def observe(self, cpu, address, size, data):
        super().observe(cpu, address, size, data)
        if address == TIM:
            self.tim_calls += 1
            if self.tim:
                cpu.reg_write(mips.UC_MIPS_REG_PC, TIM_CODE)

    def owned_memory(self, state):
        memory = super().owned_memory(state)
        if get(self, HISTORY + 60, 4) != self.history_tail:
            raise ValueError("mission changed the two unused history slots")
        if (
            get(self, self.table - 8, 8),
            get(self, self.table + SIZE, 8),
        ) != self.guards:
            raise ValueError("pause command guards changed")
        if self.code:
            if get(self, TABLE, SIZE) != b"\xd3" * SIZE:
                raise ValueError("mission wrote original pause command data")
            # Normalize only the data allocation for host-side comparison. The
            # CPU never sees this normalized copy or an address-remapping hook.
            for at, contents in memory.items():
                first, last = max(at, TABLE), min(at + len(contents), TABLE + SIZE)
                if first < last:
                    normalized = bytearray(contents)
                    normalized[first - at : last - at] = get(
                        self, RELOCATED + first - TABLE, last - first
                    )
                    memory[at] = bytes(normalized)
        trace = tuple(self.reads)
        if self.lane == 0:
            self.witness.append(trace)
        elif trace != self.witness[self.calls]:
            raise ValueError("pause command read order, width or value differs")
        self.calls += 1
        return memory


def command_case(
    machines,
    original,
    inputs,
    *,
    heal=False,
    power=False,
    hero=0,
    health=37,
    maximum=100,
    detections=0,
    flags=0,
    stack_byte=0,
    history=None,
    changes=None,
):
    state = mission.setup(original, hero=hero)
    half(state, mission.A + 8, health)
    half(state, mission.A + 10, maximum)
    half(state, mission.A + 0x7C, 1)
    patch(state, mission.STATS + 8, bytes((detections,)))
    changes = dict(changes or {})
    changes[("vsync", 0)] = [(mission.SAVE + 8, bytes((flags,)))]
    outcome, after, events = mission.case(
        machines,
        state,
        results={"pad": [8, *inputs, 0, 8]},
        stack_byte=stack_byte,
        history=history,
        changes=changes,
    )
    expected_health = maximum if heal else health
    expected_detection = (detections + bool(heal)) & 255
    expected_flags = flags | (128 if power else 0)
    if (
        outcome != ("return", 1 if expected_health else -1)
        or number(after, mission.A + 8, "<h") != expected_health
        or number(after, mission.STATS + 8, "<B") != expected_detection
        or number(after, mission.SAVE + 8, "<B") != expected_flags
    ):
        raise ValueError(
            "pause command health/penalty/power/mission outcome differs: "
            f"{outcome}, health={number(after, mission.A + 8, '<h')}, "
            f"detections={number(after, mission.STATS + 8, '<B')}, "
            f"flags={number(after, mission.SAVE + 8, '<B')}; inputs={inputs}"
        )
    return sum(event[0] == "present" for event in events)


def commands(payload):
    return (
        list(struct.unpack_from("<11h", payload)),
        list(struct.unpack_from("<26h", payload, 24)),
    )


def command_checks(machines, original, payload):
    count = frames = 0
    for kind, command in enumerate(commands(payload)):
        inputs = list(reversed(command))
        for hero, stack_byte, repeats in itertools.product(
            range(3), (0, 0x23, 0xAB), (1, 3)
        ):
            frames += command_case(
                machines,
                original,
                [key for key in inputs for _ in range(repeats)],
                heal=kind == 0,
                power=kind == 1,
                hero=hero,
                stack_byte=stack_byte,
            )
            count += 1
        frames += command_case(
            machines,
            original,
            [-1 if key == 0 else key for key in inputs],
            heal=kind == 0,
            power=kind == 1,
        )
        count += 1
        for index in range(len(inputs)):
            corrupted = inputs[:]
            corrupted[index] ^= 0x2000
            for omitted, sequence in enumerate(
                (corrupted, inputs[:index] + inputs[index + 1 :])
            ):
                # The release supplied for manual exit completes a sequence
                # whose only omitted sample was its final release.
                completed = omitted == 1 and index == len(inputs) - 1
                frames += command_case(
                    machines,
                    original,
                    sequence,
                    heal=completed and kind == 0,
                    power=completed and kind == 1,
                )
                count += 1
        for length in (1, 2, len(command) // 2, len(command)):
            # The untouched caller-stack prefix supplies the older entries.
            frames += command_case(
                machines,
                original,
                list(reversed(command[:length])),
                heal=kind == 0,
                power=kind == 1,
                history=command[length:],
                stack_byte=0x5B,
            )
            count += 1
    healing, power = commands(payload)
    for health, detections, flags in itertools.product(
        (-32768, -1, 0, 1, 100, 32767), (0, 254, 255), (0, 128)
    ):
        frames += command_case(
            machines,
            original,
            list(reversed(healing)),
            health=health,
            detections=detections,
            flags=flags,
            heal=health != 0 and flags == 0,
        )
        count += 1
    for health, flags in itertools.product((-1, 0, 100), (0, 128)):
        frames += command_case(
            machines,
            original,
            list(reversed(power)),
            health=health,
            flags=flags,
            power=health != 0,
        )
        count += 1
    return count, frames


def live_checks(machines, original, payload):
    count = frames = 0
    for kind, command in enumerate(commands(payload)):
        changed = command[:]
        changed[2] ^= 0x2000
        for poll in (1, len(command)):
            frames += command_case(
                machines,
                original,
                list(reversed(changed)),
                heal=kind == 0,
                power=kind == 1,
                changes={
                    ("pad", poll): [
                        (TABLE + kind * 24 + 4, struct.pack("<h", changed[2]))
                    ]
                },
            )
            count += 1
    power = commands(payload)[1]
    for flags in (0, 128):
        frames += command_case(
            machines,
            original,
            list(reversed(power)),
            heal=flags == 0,
            power=True,
            flags=flags,
            changes={("pad", 1): [(TABLE, struct.pack("<11h", *power[:11]))]},
        )
        count += 1
    return count, frames


def carried_checks(machines, original, payload):
    count = frames = 0
    healing, power = commands(payload)
    for route, penalties, flag in (
        ((healing, healing), 2, 0),
        ((power, healing), 0, 128),
        ((healing, power, healing), 1, 128),
    ):
        state = mission.setup(original)
        half(state, mission.A + 8, 37)
        half(state, mission.TABLE + 8, 100)
        pads = []
        for index, command in enumerate(route):
            if index:
                pads.append(0)
            pads += [8, *reversed(command)]
            if command == healing and power in route[:index]:
                # A disabled healing command needs a manual pause exit; the
                # successful commands already resume through their own branch.
                pads += [0, 8]

        def advance(machine, name, index, args):
            if name == "collisions":
                if index == (len(route) - 1) * 2:
                    put(machine, mission.TABLE + 8, bytes(2))
                elif index % 2 == 0:
                    put(machine, mission.A + 8, struct.pack("<h", 37))

        outcome, after, events = mission.case(
            machines, state, results={"pad": pads}, callback=advance
        )
        if (
            outcome != ("return", 1)
            or number(after, mission.STATS + 8, "<B") != penalties
            or number(after, mission.SAVE + 8, "<B") != flag
        ):
            raise ValueError("carried pause command state differs")
        frames += sum(event[0] == "present" for event in events)
        count += 1
    return count, frames


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("game.exe", specs)
    offset = TABLE - 0x80011800
    payload = original[offset : offset + SIZE]
    code, tim = source_image(payload)
    witness = []
    machines = [
        PauseMachine(original, witness=witness, lane=0),
        PauseMachine(rebuilt, witness=witness, lane=1),
        PauseMachine(original, code, tim, witness=witness, lane=2),
    ]
    count = mission.owned_checks(machines, original)
    print(
        f"Pause command data: {count} existing mission lifecycle cases pass", flush=True
    )
    for name, check in (
        ("command", command_checks),
        ("live table", live_checks),
        ("carried", carried_checks),
    ):
        count, frames = check(machines, original, payload)
        print(
            f"Pause command data: {count} complete {name} sessions / {frames} frames pass",
            flush=True,
        )
    if not (set(range(22)) | set(range(24, 76))) <= machines[-1].seen:
        raise ValueError("not every pause command halfword executed")
    if (
        machines[-1].tim_calls != machines[0].tim_calls
        or not machines[-1].tim_calls
        or machines[-1].tim_entries != machines[-1].tim_calls
    ):
        raise ValueError("independent complete TIM parser was not exercised equally")


if __name__ == "__main__":
    main()
