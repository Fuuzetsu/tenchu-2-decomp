#!/usr/bin/env python3
"""Check complete editor camera/cursor controls with carried input and motion.

Actual clamp, rotations and SDK trigonometry run in original/rebuilt/independent
C. Sound and final SDK view publication are supplied, with live state mutations.
These checks do not establish interactive editor rendering or ordinary play.
"""

import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from check_effect_pool import patch
from check_geometry import ROOT, short, signed
from check_graphics import put
from check_map_models import owned
from check_trial_camera import verified_images
from check_trial_editor import MODULE, invoke, value, write
from check_trial_editor_navigation import NavigationMachine, rotated
from check_trial_engine import TrialMachine, bindings, independent_sources
from check_water_effects import peek


class EditorCameraMachine(NavigationMachine):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.events, self.mutations = [], {}
        at = self.symbols["PlaySoundEffect"]
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.sound, begin=at, end=at)
        at = self.symbols["ClampInt"]
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.clamp, begin=at, end=at)

    def apply(self, event):
        for address, data in self.mutations.get(event, ()):
            put(self, address, data)

    def sound(self, cpu, address, size, data):
        self.events.append(
            (
                "sound",
                *(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(2)),
            )
        )
        self.apply("sound")
        cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def clamp(self, cpu, address, size, data):
        self.events.append(
            (
                "clamp",
                *(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(3)),
            )
        )

    def publish_view(self, cpu, address, size, data):
        super().publish_view(cpu, address, size, data)
        self.events.append(("view", *self.views[-1]))
        self.apply("view")

    def call(self, address, *args, **kwargs):
        self.events.clear()
        return super().call(address, *args, **kwargs)


class Expected:
    def __init__(self, state, symbols, component, mutations):
        self.state, self.s, self.component = state, symbols, component
        self.events, self.mutations = [], mutations

    def read(self, name, offset=0, fmt="<h"):
        return value(self.state, self.s[name] + offset, fmt)

    def set(self, name, number, offset=0, fmt="<h"):
        number = (
            short(number)
            if fmt == "<h"
            else signed(number)
            if fmt == "<i"
            else number & 65535
        )
        write(self.state, self.s[name] + offset, fmt, number)

    def emit(self, name, *args):
        self.events.append((name, *args))
        for address, data in self.mutations.get(name, ()):
            patch(self.state, address, data)

    def clamp(self, low, high, number):
        self.emit("clamp", low, high, number)
        return (
            low
            if signed(number - low) <= 0
            else high
            if signed(high - number) <= 0
            else number
        )

    def view(self):
        eye = struct.unpack("<3i", peek(self.state, self.s["TrialEditorEye"], 12))
        target = struct.unpack("<3i", peek(self.state, self.s["TrialEditorTarget"], 12))
        offset = tuple(signed(a - b) for a, b in zip(eye, target))
        offset = rotated(self.component, offset, self.read("TrialEditorRotation"), "X")
        offset = rotated(
            self.component, offset, self.read("TrialEditorRotation", 2), "Y"
        )
        view = self.s["CameraReferenceView"]
        patch(
            self.state,
            view,
            struct.pack(
                "<6i", *(signed(a + b) for a, b in zip(offset, target)), *target
            ),
        )
        self.emit("view", view, peek(self.state, view, 32))

    def camera(self, only_when_moving):
        if (
            self.read("TrialEditorRawInput", fmt="<H") & 0x400
            and self.read("TrialEditorRawPressedInput", fmt="<H") == 0x2000
        ):
            mode = self.read("TrialEditorTerrainView") + 1
            remainder = mode % 3 if mode >= 0 else -((-mode) % 3)
            self.set("TrialEditorTerrainView", remainder)
            self.emit("sound", 5, 127)
        if not any(
            self.read(name)
            for name in (
                "TrialEditorYawStep",
                "TrialEditorPitchStep",
                "TrialEditorZoomStep",
            )
        ):
            command = self.read("TrialEditorRawInput", fmt="<H")
            if command in (0x480, 0x420):
                turn = -1 if command == 0x480 else 1
                self.set("TrialEditorYawStep", turn * 64)
                self.set(
                    "TrialEditorTargetYaw",
                    (self.read("TrialEditorRotation", 2) + turn * 1024) & 4095,
                )
                self.set(
                    "TrialEditorViewDirection",
                    (self.read("TrialEditorViewDirection") + turn) & 3,
                )
            elif command in (0x440, 0x410):
                turn = -1 if command == 0x440 else 1
                pitch = self.clamp(
                    100, 1000, self.read("TrialEditorRotation") + turn * 225
                )
                self.set("TrialEditorTargetPitch", pitch)
                if short(pitch) != self.read("TrialEditorRotation"):
                    self.set("TrialEditorPitchStep", turn * 75)
                    self.set("TrialEditorTiltYawStep", turn * -40)
            elif command in (0x1400, 0x8400):
                turn = 1 if command == 0x1400 else -1
                zoom = self.clamp(0, 7500, self.read("TrialEditorZoom") + turn * 2500)
                self.set("TrialEditorTargetZoom", zoom)
                if short(zoom) != self.read("TrialEditorZoom"):
                    self.set("TrialEditorZoomStep", turn * 500)
            elif command == 0x4400:
                direction = self.read("TrialEditorViewDirection")
                if direction:
                    self.set("TrialEditorYawStep", 128 if direction == 3 else -128)
                    turn = 1024 if direction == 3 else -direction * 1024
                    self.set(
                        "TrialEditorTargetYaw",
                        (self.read("TrialEditorRotation", 2) + turn) & 4095,
                    )
                    self.set("TrialEditorViewDirection", 0)
        yaw_step, pitch_step, zoom_step = (
            self.read(name)
            for name in (
                "TrialEditorYawStep",
                "TrialEditorPitchStep",
                "TrialEditorZoomStep",
            )
        )
        self.set(
            "TrialEditorRotation",
            (
                self.read("TrialEditorRotation", 2)
                + yaw_step
                + self.read("TrialEditorTiltYawStep")
            )
            & 4095,
            2,
        )
        self.set(
            "TrialEditorRotation",
            (self.read("TrialEditorRotation") + pitch_step) & 4095,
        )
        self.set("TrialEditorZoom", self.read("TrialEditorZoom") + zoom_step)
        self.set(
            "TrialEditorEye", self.read("TrialEditorEye", 8, "<i") + zoom_step, 8, "<i"
        )
        if not short(only_when_moving) or yaw_step or pitch_step or zoom_step:
            self.view()
            if self.read("TrialEditorRotation", 2) == self.read("TrialEditorTargetYaw"):
                self.set("TrialEditorYawStep", 0)
            if self.read("TrialEditorRotation") == self.read("TrialEditorTargetPitch"):
                self.set("TrialEditorPitchStep", 0)
                self.set("TrialEditorTiltYawStep", 0)
            if self.read("TrialEditorZoom") == self.read("TrialEditorTargetZoom"):
                self.set("TrialEditorZoomStep", 0)

    def cursor(self):
        buttons = self.read("TrialEditorInput", fmt="<H") & 240
        held = self.read("TrialEditorHeldInput", fmt="<H") & 240
        self.set("TrialEditorCursorMoved", 0)
        directions = {
            128: (0, -1, 0, -1000),
            32: (0, 1, 31, 1000),
            16: (2, -1, 0, 1000),
            64: (2, 1, 31, -1000),
        }
        if buttons in directions:
            cursor_axis, step, edge, camera_step = directions[buttons]
            ready = self.read("TrialEditorPressedInput", fmt="<H") == buttons or (
                held == buttons
                and self.read("TrialEditorRepeatTicks") >= 11
                and not self.read("GameTick", fmt="<i") & 1
            )
            if ready and self.read("TrialEditorCursor", cursor_axis) != edge:
                self.set(
                    "TrialEditorCursor",
                    self.read("TrialEditorCursor", cursor_axis) + step,
                    cursor_axis,
                )
                self.set("TrialEditorCursorMoved", 1)
                self.set("TrialEditorCellEdited", 0)
                camera_axis = cursor_axis * 4
                for name in ("TrialEditorEye", "TrialEditorTarget"):
                    self.set(
                        name,
                        self.read(name, camera_axis, "<i") + camera_step,
                        camera_axis,
                        "<i",
                    )
                if not self.read("TrialEditorRawInput", fmt="<H") & 0x4000:
                    self.emit("sound", 18, 127)
            if held == buttons and self.read("TrialEditorMode") != 2:
                self.set(
                    "TrialEditorRepeatTicks", self.read("TrialEditorRepeatTicks") + 1
                )
        if not self.read("TrialEditorHeldInput", fmt="<H") & 240:
            self.set("TrialEditorRepeatTicks", 0)
        if self.read("TrialEditorCursorMoved"):
            self.view()


def initial(s, module, **fields):
    state = owned(
        [],
        (
            (s["TrialEditorPitchStep"] - 8, 64),
            (s["TrialEditorEye"] - 8, 48),
            (s["CameraReferenceView"] - 8, 48),
            (s["GameTick"] - 8, 20),
        ),
    )
    state[0x800CC2C8] = bytearray(module)
    for name in (
        "TrialEditorPitchStep",
        "TrialEditorYawStep",
        "TrialEditorTiltYawStep",
        "TrialEditorZoomStep",
        "TrialEditorZoom",
        "TrialEditorTargetZoom",
        "TrialEditorTargetPitch",
        "TrialEditorTargetYaw",
        "TrialEditorRawInput",
        "TrialEditorRawPressedInput",
        "TrialEditorInput",
        "TrialEditorHeldInput",
        "TrialEditorPressedInput",
        "TrialEditorCursorMoved",
        "TrialEditorRepeatTicks",
        "TrialEditorMode",
        "TrialEditorTerrainView",
        "TrialEditorCellEdited",
    ):
        write(state, s[name], "<h", 0)
    # The direction is separate from the contiguous camera-control state.
    state.update(owned([], ((s["TrialEditorViewDirection"] - 8, 18),)))
    write(state, s["TrialEditorViewDirection"], "<h", 0)
    patch(state, s["TrialEditorRotation"], struct.pack("<4h", 1000, 0, 0, 12345))
    patch(state, s["TrialEditorEye"], struct.pack("<3iI", 0, 0, 54000, 0x11223344))
    patch(state, s["TrialEditorTarget"], struct.pack("<3iI", 0, 0, 15500, 0x55667788))
    patch(state, s["TrialEditorCursor"], struct.pack("<2h", 16, 16))
    write(state, s["GameTick"], "<i", 0)
    for name, number in fields.items():
        write(state, s[name], "<h", short(number))
    return state


def run_case(
    machines, s, component, name, args, state, *, mutations=None, initialize=True
):
    changes = mutations or {}
    for machine in machines:
        machine.mutations = changes
    oracle = None

    def expect(memory):
        nonlocal oracle
        oracle = Expected(memory, s, component, changes)
        if name == "ControlTrialEditorCamera":
            oracle.camera(*args)
        else:
            oracle.cursor()

    state = invoke(machines, name, args, state, expect, initialize=initialize)
    if any(machine.events != oracle.events for machine in machines):
        raise ValueError(
            f"editor callbacks differ: {name}: {[m.events for m in machines]} != {oracle.events}"
        )
    return state, len(oracle.events)


def check_camera(machines, s, component, module):
    count = 0
    profiles = (
        (1000, 0, 0, 0),
        (100, 4095, 7500, 3),
        (550, 1024, 2500, 2),
        (110, -32768, 7450, -1),
        (-32768, 32767, -32768, 32767),
        (32767, -1, 32767, 4),
    )
    for command, profile, only in itertools.product(
        (
            0,
            0x400,
            0x480,
            0x420,
            0x440,
            0x410,
            0x1400,
            0x8400,
            0x4400,
            0x2400,
            0x2000,
            0x1480,
            0xFFFF,
        ),
        profiles,
        (0, 1, -1, 65536),
    ):
        pitch, yaw, zoom, direction = profile
        state = initial(
            s,
            module,
            TrialEditorRawInput=command,
            TrialEditorZoom=zoom,
            TrialEditorViewDirection=direction,
        )
        write(state, s["TrialEditorRotation"], "<h", pitch)
        write(state, s["TrialEditorRotation"] + 2, "<h", yaw)
        run_case(machines, s, component, "ControlTrialEditorCamera", (only,), state)
        count += 1
    for mode, pressed, held in itertools.product(
        (-32768, -2, -1, 0, 1, 2, 32767), (0, 0x2000, 0x2010), (0x400, 0x2400, 0x2000)
    ):
        state = initial(
            s,
            module,
            TrialEditorTerrainView=mode,
            TrialEditorRawPressedInput=pressed,
            TrialEditorRawInput=held,
        )
        run_case(machines, s, component, "ControlTrialEditorCamera", (1,), state)
        count += 1
    for yaw, pitch, zoom, tilt, only in itertools.product(
        (0, 64), (0, -75), (0, 500), (0, 40), (0, 1)
    ):
        state = initial(
            s,
            module,
            TrialEditorRawInput=0x480,
            TrialEditorYawStep=yaw,
            TrialEditorPitchStep=pitch,
            TrialEditorZoomStep=zoom,
            TrialEditorTiltYawStep=tilt,
        )
        run_case(machines, s, component, "ControlTrialEditorCamera", (only,), state)
        count += 1
    return count


def check_cursor(machines, s, component, module):
    count = 0
    for buttons, held_kind, pressed_kind, repeat, mode, tick in itertools.product(
        (0, 16, 32, 64, 128, 48, 80, 240),
        range(4),
        range(3),
        (-32768, -1, 0, 10, 11, 12, 32767),
        (0, 2),
        (0, 1),
    ):
        held = (0, buttons, buttons ^ 240, buttons | 16)[held_kind]
        pressed = (0, buttons, buttons | 256)[pressed_kind]
        state = initial(
            s,
            module,
            TrialEditorInput=buttons,
            TrialEditorHeldInput=held,
            TrialEditorPressedInput=pressed,
            TrialEditorRepeatTicks=repeat,
            TrialEditorMode=mode,
        )
        write(state, s["GameTick"], "<i", tick)
        run_case(machines, s, component, "MoveTrialEditorCursor", (), state)
        count += 1
    for buttons, coordinate, mute in itertools.product(
        (16, 32, 64, 128), (-32768, -1, 0, 31, 32, 32767), (0, 0x4000)
    ):
        state = initial(
            s,
            module,
            TrialEditorInput=buttons,
            TrialEditorHeldInput=buttons,
            TrialEditorPressedInput=buttons,
            TrialEditorRawInput=mute,
        )
        patch(state, s["TrialEditorCursor"], struct.pack("<2h", coordinate, coordinate))
        patch(
            state, s["TrialEditorEye"], struct.pack("<3i", -2147483648, 0, 2147483647)
        )
        run_case(machines, s, component, "MoveTrialEditorCursor", (), state)
        count += 1
    return count


def check_mutations(machines, s, component, module):
    def half(name, number, offset=0):
        return s[name] + offset, struct.pack("<h", short(number))

    cases = (
        (
            "ControlTrialEditorCamera",
            (1,),
            {"TrialEditorRawInput": 0x2400, "TrialEditorRawPressedInput": 0x2000},
            {
                "sound": [
                    half("TrialEditorRawInput", 0x420),
                    half("TrialEditorViewDirection", 3),
                    half("TrialEditorRotation", 1024, 2),
                ]
            },
        ),
        (
            "ControlTrialEditorCamera",
            (1,),
            {"TrialEditorRawInput": 0x440},
            {
                "view": [
                    half("TrialEditorRotation", 0),
                    half("TrialEditorRotation", 0, 2),
                    half("TrialEditorTargetPitch", 0),
                    half("TrialEditorTargetYaw", 0),
                    half("TrialEditorZoomStep", 123),
                ]
            },
        ),
        (
            "MoveTrialEditorCursor",
            (),
            {
                "TrialEditorInput": 128,
                "TrialEditorHeldInput": 128,
                "TrialEditorPressedInput": 128,
            },
            {
                "sound": [
                    half("TrialEditorHeldInput", 0),
                    half("TrialEditorCursorMoved", 0),
                    half("TrialEditorRepeatTicks", 32767),
                ]
            },
        ),
        (
            "MoveTrialEditorCursor",
            (),
            {
                "TrialEditorInput": 32,
                "TrialEditorHeldInput": 32,
                "TrialEditorPressedInput": 32,
            },
            {
                "sound": [
                    half("TrialEditorMode", 2),
                    half("TrialEditorInput", 16),
                    half("TrialEditorPressedInput", 16),
                ]
            },
        ),
    )
    for name, args, fields, changes in cases:
        run_case(
            machines,
            s,
            component,
            name,
            args,
            initial(s, module, **fields),
            mutations=changes,
        )
    return len(cases)


def check_carried(machines, s, component, module):
    state = initial(s, module)
    calls = events = 0
    initialize = True
    # Quarter-turns, full pitch/zoom travel, limit requests and yaw reset.
    for command in (
        0x480,
        0x420,
        0x440,
        0x440,
        0x440,
        0x440,
        0x440,
        0x410,
        0x410,
        0x410,
        0x410,
        0x1400,
        0x1400,
        0x1400,
        0x1400,
        0x8400,
        0x8400,
        0x8400,
        0x480,
        0x480,
        0x4400,
    ):
        for frame in range(40):
            patch(
                state,
                s["TrialEditorRawInput"],
                struct.pack("<H", command if frame == 0 else 0),
                machines if not initialize else (),
            )
            state, emitted = run_case(
                machines,
                s,
                component,
                "ControlTrialEditorCamera",
                (1,),
                state,
                initialize=initialize,
            )
            initialize = False
            calls += 1
            events += emitted
            if not any(
                value(state, s[name], "<h")
                for name in (
                    "TrialEditorYawStep",
                    "TrialEditorPitchStep",
                    "TrialEditorZoomStep",
                )
            ):
                break
        else:
            raise ValueError("ordinary editor camera command did not reach its target")
    # Seed an off-step pitch: equality-only completion must not silently snap.
    for name, number in (("TrialEditorRotation", 110), ("TrialEditorRawInput", 0x440)):
        patch(state, s[name], struct.pack("<h", number), machines)
    for frame in range(64):
        if frame:
            patch(state, s["TrialEditorRawInput"], bytes(2), machines)
        state, emitted = run_case(
            machines,
            s,
            component,
            "ControlTrialEditorCamera",
            (1,),
            state,
            initialize=False,
        )
        calls += 1
        events += emitted
    if value(state, s["TrialEditorPitchStep"], "<h") != -75:
        raise ValueError("off-step pitch was clamped or completed early")
    # A separate retained cursor run exercises repeat delay, edge stops and release.
    state = initial(s, module)
    initialize = True
    previous = 0
    for mode, command, frames in (
        (0, 128, 60),
        (0, 0, 1),
        (0, 32, 80),
        (2, 16, 20),
        (2, 0, 1),
        (2, 64, 20),
        (0, 240, 3),
    ):
        for frame in range(frames):
            fields = {
                "TrialEditorInput": command,
                "TrialEditorHeldInput": previous & command,
                "TrialEditorPressedInput": (previous ^ command) & command,
                "TrialEditorRawInput": command,
                "TrialEditorMode": mode,
            }
            for name, number in fields.items():
                patch(
                    state,
                    s[name],
                    struct.pack("<H", number),
                    machines if not initialize else (),
                )
            patch(
                state,
                s["GameTick"],
                struct.pack("<i", frame),
                machines if not initialize else (),
            )
            state, emitted = run_case(
                machines,
                s,
                component,
                "MoveTrialEditorCursor",
                (),
                state,
                initialize=initialize,
            )
            initialize = False
            previous = command
            calls += 1
            events += emitted
    return calls, events


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    main_images, modules = (
        verified_images("trial.exe", specs),
        verified_images(MODULE, specs),
    )
    s = bindings()
    s.update(
        {
            name: int(at, 16)
            for name, at in re.findall(
                r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
                (ROOT / "config/trial_mapmake.bin.symbols.ld").read_text(),
            )
        }
    )
    sources = independent_sources(s, MODULE)
    gp = int(specs[MODULE]["gp"], 0)
    machines = [
        EditorCameraMachine(main_images[0], s, gp),
        EditorCameraMachine(main_images[1], s, gp),
        EditorCameraMachine(main_images[0], s, gp, sources),
    ]
    for machine, module in zip(machines, (*modules, modules[0]), strict=True):
        put(machine, int(specs[MODULE]["load"], 0), module)
    component = TrialMachine(main_images[0], s, gp)
    for name, check in (
        ("camera", check_camera),
        ("cursor", check_cursor),
        ("live callbacks", check_mutations),
        ("carried calls/events", check_carried),
    ):
        print(
            f"Trial editor controls {name}: {check(machines, s, component, modules[0])} pass original/rebuilt/independent C",
            flush=True,
        )


if __name__ == "__main__":
    main()
