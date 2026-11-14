#!/usr/bin/env python3
"""Check isolated pad transitions against original/rebuilt MIPS instructions.

Finite state fixtures stub the SDK transport, not a raw-input replay framework.
These checks cover port decoding, setup/reset, history/commands, analog direction
synthesis and vibration setters.
"""

from contextlib import contextmanager
import hashlib
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from check_geometry import ROOT, Machine
from check_memory import read, write

INIT = 0x80015BBC
STOP = 0x80015C94
READ_PORTS = 0x80015D38
RESET = 0x800161C0
GET_INPUT = 0x80016290
UPDATE_HISTORY = 0x80016390
GET_COMMAND = 0x80016458
SET_COMMAND = 0x80016534
VIBRATION = 0x80016634
RESET_ACTUATORS = 0x800166A4
PORTS = 0x800934E8
INPUT = 0x801C0000
COMMANDS = 0x801C1000
PAD_INIT = 0x8007CF90
PAD_START = 0x8007CE40
PAD_STOP = 0x8007CF0C
PAD_STATE = 0x8007CC70
PAD_ACT = 0x8007C960
PAD_ALIGN = 0x8007C9A0
PAD_MODE = 0x8007CB10
PAD_INFO = 0x8007CD40
VSYNC = 0x8006AA90


def put(machine, address, data):
    machine.cpu.mem_write(address & 0x1FFFFF, data)


def get(machine, address, count):
    return bytes(machine.cpu.mem_read(address & 0x1FFFFF, count))


def halfwords(*values):
    return struct.pack("<" + "H" * len(values), *(value & 0xFFFF for value in values))


def signed_short(value):
    value &= 0xFFFF
    return value if value < 32768 else value - 65536


def check_inputs(machines):
    count = 0
    edges = (0, 0x3F, 0x40, 0x7F, 0x80, 0xBF, 0xC0, 0xFF)
    for port, horizontal, vertical, buttons in itertools.product(
        (0, 1), edges, edges, (0, 0x100, 0x8000, 0xFFFF)
    ):
        axes = bytes((0x12, 0x34, horizontal, vertical))
        expected = buttons if buttons != 0xFFFF else 0
        if horizontal & 0x40:
            expected |= 0x80 if horizontal & 0x80 else 0x20
        if vertical & 0x40:
            expected |= 0x10 if vertical & 0x80 else 0x40
        for machine in machines:
            put(machine, INPUT, b"\xa5" * 26)
            put(machine, PORTS + port * 38 + 4, halfwords(buttons) + axes)
            assert machine.call(GET_INPUT, INPUT, port) == signed_short(expected)
            assert get(machine, PORTS + port * 38 + 4, 2) == halfwords(expected)
            assert get(machine, INPUT, 26) == b"\xa5" * 8 + axes + b"\xa5" * 14
        count += 1
    for port in (-1, 2, 32767, 32768, 65535):
        for machine in machines:
            put(machine, INPUT, b"\xa5" * 26)
            assert machine.call(GET_INPUT, INPUT, port) == 0
            assert get(machine, INPUT, 26) == b"\xa5" * 26
        count += 1
    return count


def check_history(machines):
    history = (1, 2, 3, 4, 5, 6, 7)
    cases = [
        (0x10, 0, 0x20, 0, (0x20, 1, 2, 3, 4, 5, 6)),
        (0x10, 6, 0x10, 7, history),
        (0x10, 7, 0x10, 8, (0,) * 7),
        (0x10, 8, 0x10, 9, history),
        (0x10, 7, 0, 8, (0,) * 7),
        (0x10, 0x7FFF, 0x10, 0x8000, history),
        (0x10, 0xFFFF, 0, 0, history),
        (0, 12, 0x8000, 0, (0x8000, 1, 2, 3, 4, 5, 6)),
    ]
    for old, age, buttons, next_age, next_history in cases:
        for machine in machines:
            put(
                machine,
                INPUT,
                halfwords(old, 0x4321, age, 0x2468) + b"abcd" + halfwords(*history),
            )
            assert machine.call(UPDATE_HISTORY, INPUT, buttons) == signed_short(buttons)
            assert get(machine, INPUT, 26) == halfwords(
                buttons, old, next_age, 0x2468
            ) + b"abcd" + halfwords(*next_history)

    patterns = [
        (11, (0x20, 0x10, 0x20, 0, 0, 0, 0)),
        (12, (1, 2, 3, 4, 5, 6, 7)),
        (13, (0, 0, 0, 0, 0, 0, 0)),
        (-1, (0, 0, 0, 0, 0, 0, 0)),
    ]
    for machine in machines:
        put(
            machine,
            COMMANDS,
            b"".join(halfwords(command, *buttons) for command, buttons in patterns),
        )
        write(machine, 0x8008EA48, COMMANDS)
        for command, expected in patterns[:3]:
            put(machine, INPUT, halfwords(0x100, 0, 0, 0) + b"abcd" + b"\0" * 14)
            result = machine.call(SET_COMMAND, INPUT, command)
            assert result == (expected[0] or 0x100)
            assert get(machine, INPUT + 12, 14) == halfwords(*expected)
            if command != 13:
                before = get(machine, INPUT, 26)
                assert machine.call(GET_COMMAND, INPUT) == command
                assert get(machine, INPUT, 26) == before[:12] + b"\0\0" + before[14:]
                assert machine.call(GET_COMMAND, INPUT) == -1
        put(machine, INPUT + 12, halfwords(0x1234, 6, 5, 4, 3, 2, 1))
        assert machine.call(GET_COMMAND, INPUT) == 13  # Empty pattern is a fallback.
        before = get(machine, INPUT, 26)
        assert machine.call(SET_COMMAND, INPUT, 999) == 0x100
        assert get(machine, INPUT, 26) == before
        # No match after the final sentinel, and no table access with empty history.
        write(machine, 0x8008EA48, COMMANDS + 3 * 16)
        put(machine, INPUT + 12, halfwords(1))
        assert machine.call(GET_COMMAND, INPUT) == -1
        write(machine, 0x8008EA48, 0)
        put(machine, INPUT + 12, halfwords(0))
        assert machine.call(GET_COMMAND, INPUT) == -1
    return len(cases)


def check_vibration(machines):
    count = 0
    for port, disabled, duration in itertools.product(
        (0, 1), (0, 1, 0x80), (-32768, -1, 0, 1, 32767)
    ):
        for machine in machines:
            put(machine, 0x8001000E, bytes([disabled]))
            put(machine, 0x8008E4B4, halfwords(0xFFFE, 17))
            put(machine, PORTS, b"\x5a" * 152)
            old_ticks = get(machine, 0x8008E4B4, 4)
            result = machine.call(VIBRATION, port, 3, 255, duration)
            if disabled:
                assert result == -1
                assert get(machine, 0x8008E4B4, 4) == old_ticks
                assert get(machine, PORTS, 152) == b"\x5a" * 152
            else:
                assert result == (-2 if port == 0 else 17)
                expected = bytearray(b"\x5a" * 152)
                expected[port * 38 + 36 : port * 38 + 38] = b"\3\xff"
                assert get(machine, PORTS, 152) == expected
                assert get(machine, 0x8008E4B4 + port * 2, 2) == halfwords(duration)
        count += 1
    for machine in machines:
        put(machine, 0x8008E4B8, b"\1\xff\xaa\xbb")
        assert machine.call(RESET_ACTUATORS) == 0
        assert get(machine, 0x8008E4B8, 4) == b"\0\0\xaa\xbb"
    return count + 1


@contextmanager
def transport(machine, states, ids=(0x41, 0x41), modes=(), align=1):
    pending_states, pending_modes = list(states), list(modes)
    calls = []

    def hook(cpu, address, size, data):
        if address not in (
            PAD_INIT,
            PAD_START,
            PAD_STOP,
            PAD_STATE,
            PAD_ACT,
            PAD_ALIGN,
            PAD_MODE,
            PAD_INFO,
            VSYNC,
        ):
            return
        args = tuple(cpu.reg_read(mips.UC_MIPS_REG_A0 + index) for index in range(3))
        result = 1
        if address == PAD_STATE:
            assert pending_states, "unexpected PadGetState"
            port, result = pending_states.pop(0)
            assert args[0] == port
        elif address == VSYNC:
            assert args[0] == 0
            for port, identifier in enumerate(ids):
                packet = bytes((0, identifier)) + b"\xff\xff" + b"\x80" * 4 + b"\0" * 26
                put(machine, PORTS + (port + 2) * 38 + 2, packet)
        elif address == PAD_INIT:
            assert args[:2] == (PORTS + 78, PORTS + 116)
        elif address == PAD_ACT:
            assert args in ((0, PORTS + 36, 2), (16, PORTS + 74, 2))
        elif address == PAD_ALIGN:
            assert args[:2] in ((0, 0x8008E4C0), (16, 0x8008E4C0))
            result = align
        elif address == PAD_MODE:
            assert args == (0, 1, 0) and pending_modes
            result = pending_modes.pop(0)
        elif address == PAD_INFO:
            assert args == (0, 3, 0)
        calls.append((address, result))
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    handle = machine.cpu.hook_add(unicorn.UC_HOOK_CODE, hook)
    try:
        yield calls
        assert not pending_states and not pending_modes
    finally:
        machine.cpu.hook_del(handle)


def check_port_reads(machines):
    mapping = [(1, 0x100), (2, 0x200), (3, 0x400), (0x8000, 0x8000), (4, 0xFFFF)]
    cases = [
        (state, identifier, ticks, 0x7FFC, (0, 127, 128, 255), 1)
        for state, identifier, ticks in itertools.product(
            (-1, 0, 1, 2, 3, 4, 5, 6, 7, 0x10006), (0x41, 0x73), (-1, 0, 1, 2)
        )
    ]
    cases += [
        (6, 0x73, 2, 0xFFFE, (value, 255 - value, value, 255 - value), 1)
        for value in range(256)
    ]
    cases += [
        (6, 0x73, 1, raw_buttons, (128,) * 4, 0)
        for raw_buttons in (0, 0xFFFF, 0xFFFE, 0xFFFD, 0xFFFB, 0x7FFF)
    ]
    for sdk_state, identifier, ticks, raw_buttons, axes, aligned in cases:
        state = signed_short(sdk_state)
        logical = 0
        for physical, mask in mapping:
            if (~raw_buttons & 0xFFFF) & physical:
                logical |= mask
        if logical == 0xFFFF:
            logical = 0
        for machine in machines:
            put(
                machine,
                COMMANDS,
                b"".join(halfwords(*row) for row in mapping) + halfwords(0, 0),
            )
            write(machine, 0x8008E4BC, COMMANDS)
            write(machine, 0x8008E340, 1)
            put(machine, 0x8008E4B8, b"\1\1")
            put(machine, 0x8008E4B4, halfwords(ticks, ticks))
            packet = (
                bytes((0, identifier))
                + halfwords(raw_buttons)
                + bytes(axes)
                + b"\xab" * 26
            )
            initial = halfwords(0x1234) + b"\x5a" * 34 + b"\x81\xee"
            raw = halfwords(0x2468) + packet + b"\xcd\xef"
            put(machine, PORTS, initial * 2 + raw * 2)
            with transport(
                machine, [(0, sdk_state), (16, sdk_state)], align=aligned
            ) as calls:
                result = machine.call(READ_PORTS)
            expected = bytearray(initial)
            expected[2:36] = packet
            if ticks == 1:
                expected[36:38] = b"\0\0"
            expected_alignment = b"\0\0"
            if state == 1:
                expected = bytearray(halfwords(1) + b"\0" * 36)
            elif state == 0:
                expected[:2] = halfwords(0)
                expected[4:6] = halfwords(-1)
            elif state in (2, 4, 5, 6):
                expected_alignment = b"\1\1"
                if state in (2, 6):
                    expected[:2] = halfwords(state)
                expected[4:6] = halfwords(logical)
                expected[6:10] = (
                    bytes(
                        value - 128 if value >= 128 else 255 - value for value in axes
                    )
                    if identifier == 0x73 and state != 2
                    else bytes(4)
                )
                if state == 6:
                    expected_alignment = bytes((1, aligned))
            assert get(machine, PORTS, 152) == bytes(expected) * 2 + raw * 2
            assert get(machine, 0x8008E4B8, 2) == expected_alignment
            assert get(machine, 0x8008E4B4, 4) == halfwords(
                *([ticks - 1 if ticks > 0 else ticks] * 2)
            )
            assert result == struct.unpack_from("<h", expected, 4)[0]
            assert sum(address == PAD_ALIGN for address, value in calls) == int(
                state == 6
            )
            assert read(machine, 0x8008E340) == (0 if state == 6 else 1,)
    return len(cases)


def check_lifecycle(images):
    snapshots = []
    for image in images:
        results = []
        for ids, expected in [
            ((0x41, 0x41), 0),
            ((0x73, 0x41), 1),
            ((0x41, 0x73), 16),
            ((0x73, 0x73), 17),
        ]:
            machine = Machine(image)
            put(machine, PORTS, b"\xa5" * 152)
            with transport(machine, [(0, 6), (16, 6)] * 2, ids) as calls:
                assert machine.call(RESET) == expected
            assert sum(address == VSYNC for address, result in calls) == 2
            results.append((calls, get(machine, PORTS, 152)))

        machine = Machine(image)
        put(machine, 0x800107DF, b"\1")
        write(machine, 0x80010004, 0x12345678)
        reset_states = [(0, 1), (16, 6), (0, 6), (16, 6), (0, 6), (16, 6)]
        wait_states = [(0, state) for state in (1, 4, 5, 6, 6)]
        with transport(machine, reset_states + wait_states, modes=(0, 1)) as calls:
            machine.call(INIT)
        assert calls[0][0] == PAD_INIT
        assert read(machine, 0x8008EC50) == (STOP,)
        assert get(machine, 0x8008E468, 2) == halfwords(1)
        assert read(machine, 0x800D05E0) == (0x12345678,)
        results.append((calls, get(machine, PORTS, 152)))

        for terminal in (6, 0):
            put(machine, 0x800107DF, b"\0")
            states = [(0, state) for state in (1, 4, 5, terminal)] + [
                (0, 6),
                (16, 6),
            ] * 2
            with transport(machine, states) as calls:
                machine.call(STOP)
            assert calls[-1][0] == PAD_STOP
            assert get(machine, 0x800107DF, 1) == bytes([int(terminal == 6)])
            results.append((calls, get(machine, PORTS, 152)))
        snapshots.append(results)
    assert snapshots[0] == snapshots[1]
    return 7


def check():
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or original != rebuilt:
        raise ValueError("run the exact GAME.EXE build before pad checks")
    machines = [Machine(image) for image in (original, rebuilt)]
    inputs = check_inputs(machines)
    histories = check_history(machines)
    vibrations = check_vibration(machines)
    ports = check_port_reads(machines)
    lifecycle = check_lifecycle((original, rebuilt))
    print(
        f"Pad: {ports} port-decoder cases, {inputs} input cases, {histories} history edges, command recognition/injection, {vibrations} vibration cases and {lifecycle} lifecycle cases pass original/rebuilt instructions"
    )


if __name__ == "__main__":
    check()
