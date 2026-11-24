#!/usr/bin/env python3
"""Check authored button maps and command tables through actual input consumers.

Retail, rebuilt and independently linked C execute packet decoding, pad/history,
command recognition/injection and the ready controller's command selection.
SDK transport and the ready controller's status gate are supplied. These are
CPU/source-data checks, not device capture or ordinary-play evidence.
"""

import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_effect_pool import patch, verify
from check_geometry import ROOT, short
from check_graphics import put
from check_map_models import owned
from check_pad import transport
from check_trial_camera import verified_images
from check_trial_editor import value, write
from check_trial_engine import TrialMachine

CODE, DATA = 0x801A0000, 0x801A8000
ACTOR, POSITION = 0x80160000, 0x80161000
PAD = ACTOR + 0xF0
TABLE_BYTES = 240
OPERATIONS = (
    "ReadPadPorts",
    "GetPadInput",
    "UpdatePadHistory",
    "GetCommand",
    "SetCommand",
    "GetActorCommandInput",
    "ControlCurrentActorReady",
)
BODIES = (
    "pad_read",
    "pad_input",
    "pad_history",
    "actor_command_input",
    "actor_ready",
)


def source_image(payload):
    wrapper = ROOT / ".build/fixtures/input_table_source.c"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '#include "actor_ai.h"\n'
        "int InputTableCall(int op, PadInput *input, int value) {\n"
        "    switch (op) {\n"
        "    case 0: return ReadPadPorts();\n"
        "    case 1: return GetPadInput(input, value);\n"
        "    case 2: return UpdatePadHistory(input, value);\n"
        "    case 3: return GetCommand(input);\n"
        "    case 4: return SetCommand(input, value);\n"
        "    case 5: return GetActorCommandInput(value);\n"
        "    default: ControlCurrentActorReady(); return 0;\n"
        "    }\n}\n"
        + "".join(
            f'#include "../../src/game.exe/{stem}.c"\n'
            for stem in ("actor_command_data", "pad_button_data", *BODIES)
        )
    )
    units = json.loads((ROOT / "config/units.json").read_text())["game.exe"]
    gp = sorted(
        {
            name
            for unit in units
            if unit["source"] in {f"src/game.exe/{stem}.c" for stem in BODIES}
            for name in unit.get("gp_externs", ())
        }
    )
    code = compile_fixture(
        wrapper, CODE, gp, rodata_address=CODE + 0x7000, data_address=DATA
    )
    if code[DATA - CODE :] != payload:
        raise ValueError("independently linked input tables differ")
    return code


class InputMachine(TrialMachine):
    def __init__(self, image, symbols, gp, code=None):
        super().__init__(image, symbols, gp)
        self.source = code is not None
        self.status_calls = 0
        if code is not None:
            put(self, CODE, code)
        at = symbols["UpdateCurrentActorStatus"]
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.status, begin=at, end=at)

    def status(self, cpu, address, size, data):
        self.status_calls += 1
        cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def run(self, name, *args):
        if self.source:
            input_ = args[0] if args and name != "GetActorCommandInput" else 0
            number = (
                args[0]
                if name == "GetActorCommandInput"
                else args[1]
                if len(args) > 1
                else 0
            )
            return self.call(CODE, OPERATIONS.index(name), input_, number)
        result = self.call(name, *args)
        return 0 if name == "ControlCurrentActorReady" else result


def initial(machine, s, commands, mappings, scheme=0, table=0):
    command_at = DATA if machine.source else s["ActorCommandTables"]
    mapping_at = DATA + TABLE_BYTES if machine.source else s["GamePadButtonMapping"]
    state = owned(
        [],
        (
            (s["ActorCommandTables"] - 8, TABLE_BYTES + 16),
            (s["GamePadButtonMapping"] - 8, TABLE_BYTES + 16),
            (DATA - 8, TABLE_BYTES * 2 + 16),
            (s["PadPorts"] - 8, 152 + 16),
            (s["PadPortNumbers"] - 8, 40),
            (s["PadCommands"] - 8, 20),
            (s["CurrentActor"] - 8, 64),
            (ACTOR - 8, 0x168 + 16),
            (POSITION - 8, 32),
        ),
    )
    patch(state, s["ActorCommandTables"], b"\xff" * TABLE_BYTES)
    patch(state, s["GamePadButtonMapping"], bytes(TABLE_BYTES))
    patch(state, command_at, commands)
    patch(state, mapping_at, mappings)
    patch(state, ACTOR, bytes(0x168))
    patch(state, POSITION, bytes(16))
    patch(
        state, PAD, struct.pack("<4H4B7H", 0, 0x1234, 0, 0x2468, 1, 2, 3, 4, *([0] * 7))
    )
    write(state, s["CurrentActor"], "<I", ACTOR)
    write(state, s["CurrentActorPosition"], "<I", POSITION)
    write(state, s["CurrentActorMotion"], "<I", ACTOR + 0x78)
    patch(state, ACTOR + 0x78, struct.pack("<hh", 0x100, 2))
    write(state, s["CurrentAction"], "<h", 0x100)
    write(state, s["CurrentActionSpeed"], "<h", 3)
    write(state, s["CurrentInput"], "<H", 0)
    write(state, s["CurrentWaterDepth"], "<h", -1)
    write(state, s["PadCommands"], "<I", command_at + table * 80)
    write(state, s["PadButtonMapping"], "<I", mapping_at + scheme * 60)
    patch(state, s["PadPortNumbers"], struct.pack("<2h", 0, 16))
    patch(state, s["PadVibrationTicks"], bytes(4))
    patch(state, s["PadActuatorsAligned"], bytes(2))
    patch(state, s["PadPorts"], bytes(152))
    for at, contents in state.items():
        put(machine, at, bytes(contents))
    return state, command_at, mapping_at


def rows(payload, table):
    for row in struct.iter_unpack("<8H", payload[table * 80 : (table + 1) * 80]):
        if row[0] == 0xFFFF:
            break
        yield row[0], tuple(itertools.takewhile(bool, row[1:]))


def history(state, buttons):
    buttons &= 0xFFFF
    old = value(state, PAD, "<H")
    age = value(state, PAD + 4, "<H")
    if old != buttons and buttons:
        patch(state, PAD + 14, bytes_from(state, PAD + 12, 12))
        write(state, PAD + 12, "<H", buttons)
        age = 0
    else:
        age = (age + 1) & 0xFFFF
        if age == 8:
            patch(state, PAD + 12, bytes(14))
    write(state, PAD + 4, "<H", age)
    write(state, PAD + 2, "<H", old)
    write(state, PAD, "<H", buttons)
    return short(buttons)


def bytes_from(state, at, size):
    return bytes(value(state, at + i, "<B") for i in range(size))


def consume(state, commands, table):
    recent = struct.unpack("<7H", bytes_from(state, PAD + 12, 14))
    if recent[0]:
        for action, pattern in rows(commands, table):
            if recent[: len(pattern)] == pattern:
                write(state, PAD + 12, "<H", 0)
                return action
    return -1


def issue(state, commands, table, action):
    for identity, pattern in rows(commands, table):
        if identity == (action & 0xFFFF):
            for buttons in reversed(pattern):
                history(state, 0)
                history(state, buttons)
            break
    return value(state, PAD, "<h")


def execute(machine, state, name, args, result):
    actual = machine.run(name, *args)
    if actual != result:
        raise ValueError(f"{name} result differs: {args}: {actual} != {result}")
    verify([machine], state)


def mapping_rows(payload, scheme):
    return list(struct.iter_unpack("<2H", payload[scheme * 60 : scheme * 60 + 56]))


def mapped_buttons(mappings, scheme, physical):
    result = 0
    for button, logical in mapping_rows(mappings, scheme):
        if button & physical:
            result |= logical
    return result


def decoded_axes(axes, analog):
    return bytes(
        (axis - 128 if axis & 128 else (127 - axis) | 128) if analog else 0
        for axis in axes
    )


def frame(
    machine, state, s, mappings, scheme, physical, *, axes=(128,) * 4, analog=False
):
    raw = (
        bytes((0, 0x73 if analog else 0x41))
        + struct.pack("<H", physical ^ 0xFFFF)
        + bytes(axes)
        + b"\xab" * 26
    )
    for port in range(2):
        patch(state, s["PadPorts"] + (port + 2) * 38 + 2, raw, [machine])
    logical = mapped_buttons(mappings, scheme, physical)
    sdk_state = 5 if analog else 2
    transformed = decoded_axes(axes, analog)
    for port in range(2):
        at = s["PadPorts"] + port * 38
        patch(state, at + 2, raw)
        if not analog:
            write(state, at, "<h", sdk_state)
        write(state, at + 4, "<H", logical)
        patch(state, at + 6, transformed)
    with transport(machine, [(0, sdk_state), (16, sdk_state)], symbols=s) as calls:
        execute(machine, state, "ReadPadPorts", (), short(logical))
    if calls != [(s["PadGetState"], sdk_state)] * 2:
        raise ValueError("unexpected input transport calls")
    patch(state, PAD + 8, transformed)
    for axis, low, high in ((transformed[2], 0x20, 0x80), (transformed[3], 0x40, 0x10)):
        if axis & 0x40:
            logical |= high if axis & 0x80 else low
    write(state, s["PadPorts"] + 4, "<H", logical)
    execute(machine, state, "GetPadInput", (PAD, 0), short(logical))
    expected = history(state, logical)
    execute(machine, state, "UpdatePadHistory", (PAD, logical), expected)
    return logical


def mapping_checks(machines, s, commands, mappings):
    # Every individual bit and all two-bit chords, plus all-held/all-released.
    buttons = [0, 0xFFFF, *[1 << bit for bit in range(16)]]
    buttons += [(1 << a) | (1 << b) for a, b in itertools.combinations(range(16), 2)]
    count = 0
    for scheme in range(4):
        for machine in machines:
            state, _, _ = initial(machine, s, commands, mappings, scheme)
            for physical in buttons:
                frame(machine, state, s, mappings, scheme, physical)
        count += len(buttons)
    for scheme, horizontal, vertical in itertools.product(
        range(4),
        (0, 63, 64, 127, 128, 191, 192, 255),
        (0, 63, 64, 127, 128, 191, 192, 255),
    ):
        for machine in machines:
            state, _, _ = initial(machine, s, commands, mappings, scheme)
            frame(
                machine,
                state,
                s,
                mappings,
                scheme,
                0x800C,
                axes=(12, 250, horizontal, vertical),
                analog=True,
            )
        count += 1
    return count


def command_checks(machines, s, commands, mappings):
    count = 0
    for table in range(3):
        for action, pattern in rows(commands, table):
            for changed in (-1, *range(len(pattern))):
                for machine in machines:
                    state, _, _ = initial(machine, s, commands, mappings, table=table)
                    inputs = list(pattern) + [0x1234] * (7 - len(pattern))
                    if changed >= 0:
                        inputs[changed] ^= 8
                    patch(state, PAD + 12, struct.pack("<7H", *inputs), [machine])
                    result = consume(state, commands, table)
                    execute(machine, state, "GetCommand", (PAD,), result)
                    # Recognition consumes only the newest word; a second call cannot repeat it.
                    execute(
                        machine,
                        state,
                        "GetCommand",
                        (PAD,),
                        consume(state, commands, table),
                    )
                count += 1
        for action, age in itertools.product(
            (*[a for a, _ in rows(commands, table)], -1, 0, 0x1234, 0x10910),
            (0, 7, 8, 32767, 65535),
        ):
            for machine in machines:
                state, _, _ = initial(machine, s, commands, mappings, table=table)
                write(state, PAD + 4, "<H", age)
                put(machine, PAD + 4, struct.pack("<H", age))
                result = issue(state, commands, table, action)
                execute(machine, state, "SetCommand", (PAD, action), result)
                result = consume(state, commands, table)
                execute(machine, state, "GetCommand", (PAD,), result)
            count += 1
    for action in (0x111, 0x112, 0x113, 0x114, 0x210, 0x607, 0x910, 0x10910, -1, 0):
        for machine in machines:
            state, command_at, _ = initial(machine, s, commands, mappings, table=1)
            table = 2 if short(action) == 0x910 else 0
            write(state, s["PadCommands"], "<I", command_at + table * 80)
            result = issue(state, commands, table, action)
            execute(machine, state, "GetActorCommandInput", (action,), result)
            execute(
                machine, state, "GetCommand", (PAD,), consume(state, commands, table)
            )
        count += 1
    return count


def carried_checks(machines, s, commands, mappings):
    runs = ticks = 0
    for scheme, table in itertools.product(range(4), range(3)):
        for action, pattern in rows(commands, table):
            # Intervening release frames must remain below the equality-only age-8 expiry.
            for gap in (0, 1, 7, 8, 9):
                sequence = []
                for buttons in reversed(pattern):
                    if sequence:
                        sequence.extend([0] * gap)
                    sequence.append(buttons)
                for machine in machines:
                    state, _, _ = initial(machine, s, commands, mappings, scheme, table)
                    for logical in sequence:
                        physical = sum(
                            button
                            for button, mask in mapping_rows(mappings, scheme)
                            if logical & mask
                        )
                        if (
                            frame(machine, state, s, mappings, scheme, physical)
                            != logical
                        ):
                            raise ValueError(
                                "inverse button mapping did not reproduce the command"
                            )
                    result = consume(state, commands, table)
                    # Equal consecutive presses need a release; different nonzero values do not.
                    valid = gap < 8 and (
                        gap > 0 or all(a != b for a, b in itertools.pairwise(pattern))
                    )
                    if result != (action if valid else -1):
                        raise ValueError(
                            f"command timing oracle disagrees: {action:#x}/{gap}"
                        )
                    execute(machine, state, "GetCommand", (PAD,), result)
                    for _ in range(10):
                        frame(machine, state, s, mappings, scheme, 0)
                    execute(
                        machine,
                        state,
                        "GetCommand",
                        (PAD,),
                        consume(state, commands, table),
                    )
                runs += 1
                ticks += len(sequence) + 10
    return runs, ticks


def ready_checks(machines, s, commands, mappings):
    count = 0
    for table in range(3):
        for action, pattern in rows(commands, table):
            for mismatch in (False, True):
                for machine in machines:
                    state, command_at, _ = initial(machine, s, commands, mappings)
                    inputs = list(pattern) + [0] * (7 - len(pattern))
                    if mismatch:
                        inputs[0] ^= 8
                    patch(state, PAD + 12, struct.pack("<7H", *inputs), [machine])
                    selected = consume(state, commands, 0)
                    selected_table = 0
                    if selected == -1:
                        selected_table = 2
                        selected = consume(state, commands, 2)
                        if selected != 0x910:
                            selected = -1
                    write(
                        state, s["PadCommands"], "<I", command_at + selected_table * 80
                    )
                    if selected != -1:
                        write(state, s["CurrentAction"], "<h", selected)
                        write(state, s["CurrentActionSpeed"], "<h", 1)
                    before = machine.status_calls
                    execute(machine, state, "ControlCurrentActorReady", (), 0)
                    if machine.status_calls != before + 1:
                        raise ValueError(
                            "ready controller did not execute its status gate"
                        )
                count += 1
    return count


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("game.exe", specs)
    s = {
        name: int(at, 16)
        for name, at in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / "config/game.exe.symbols.ld").read_text(),
        )
    }
    base = int(specs["game.exe"]["load"], 0) - specs["game.exe"]["header_size"]
    commands = original[
        s["ActorCommandTables"] - base : s["ActorCommandTables"] - base + TABLE_BYTES
    ]
    mappings = original[
        s["GamePadButtonMapping"] - base : s["GamePadButtonMapping"]
        - base
        + TABLE_BYTES
    ]
    code = source_image(commands + mappings)
    gp = int(specs["game.exe"]["gp"], 0)
    machines = [
        InputMachine(original, s, gp),
        InputMachine(rebuilt, s, gp),
        InputMachine(original, s, gp, code),
    ]
    print(
        f"Input tables: {mapping_checks(machines, s, commands, mappings)} mapping/analog cases pass",
        flush=True,
    )
    print(
        f"Input tables: {command_checks(machines, s, commands, mappings)} recognition/injection cases pass",
        flush=True,
    )
    runs, ticks = carried_checks(machines, s, commands, mappings)
    print(
        f"Input tables: {runs} carried sequences / {ticks} input ticks pass", flush=True
    )
    print(
        f"Input tables: {ready_checks(machines, s, commands, mappings)} actual ready-controller cases pass",
        flush=True,
    )


if __name__ == "__main__":
    main()
