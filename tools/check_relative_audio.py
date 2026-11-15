#!/usr/bin/env python3
"""Check explicit-reference voice distance, camera pan and sound dispatch.

Real SDK math and recovered playback execute; final SPU calls are bounded. The
existing audio sequence can also use the new entry wherever its camera-relative
input is equivalent. That adapted replay is not a capture of resurrection audio.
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
from check_actor_setup import read, write
from check_audio import (
    ACTOR,
    POSITION,
    ROTATION,
    SOURCE,
    CAMERA,
    DEPTH,
    TICK,
    PLAY,
    SPATIAL,
    AudioMachine,
    initialize,
    invoke,
    replay_audio,
    snapshot,
)
from check_geometry import ATAN, ROOT, SQRT, Machine, short, signed
from check_graphics import get, put

VOICE, RELATIVE, CODE = 0x8005D5EC, 0x8005D638, 0x801A0000
SPEAKER, OTHER_CAMERA, REFERENCE, OTHER_ROTATION = (
    ACTOR + 0x400,
    ACTOR + 0x800,
    ACTOR + 0x1140,
    ACTOR + 0x1180,
)


class RelativeAudioMachine(AudioMachine):
    def __init__(self, image, code=None):
        super().__init__(image)
        self.routes = {VOICE: CODE, RELATIVE: CODE + 76} if code else {}
        self.canonical = {value: key for key, value in self.routes.items()}
        self.relative_stub, self.adapt_spatial, self.adapted = False, False, 0
        self.mutations = {}
        if code:
            put(self, CODE, code)
        for entry in (VOICE, RELATIVE, *self.routes.values()):
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, begin=entry, end=entry
            )

    def boundary(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        entry = self.canonical.get(address, address)
        if entry == VOICE:
            return
        if entry == SPATIAL and self.adapt_spatial:
            source, sound = (cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(2))
            camera = read(self, CAMERA, "<I")[0]
            reference = read(self, camera + 44, "<I")[0] if camera else 0
            equivalent = not camera or source in (0, reference)
            if not equivalent:
                delta = [
                    signed(a - b)
                    for a, b in zip(
                        read(self, source, "<3i"),
                        read(self, reference, "<3i"),
                        strict=True,
                    )
                ]
                equivalent = all(
                    signed(abs(value)) <= bound
                    for value, bound in zip(delta, (32767, 16383, 32767), strict=True)
                )
            if equivalent:
                self.adapted += 1
                cpu.reg_write(mips.UC_MIPS_REG_A1, reference)
                cpu.reg_write(mips.UC_MIPS_REG_A2, sound)
                cpu.reg_write(mips.UC_MIPS_REG_PC, RELATIVE)
                return
        if entry == RELATIVE:
            self.events.append(
                (
                    RELATIVE,
                    *(signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(3)),
                )
            )
            if self.relative_stub:
                cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
        else:
            super().boundary(cpu, address, size, data)
        for target, contents in self.mutations.get(entry, ()):
            put(self, target, contents)


def setup(machine):
    initialize(machine)
    machine.relative_stub = False
    machine.mutations = {}
    write(machine, SPEAKER + 44, "<I", SOURCE)
    write(machine, OTHER_CAMERA + 48, "<I", OTHER_ROTATION)
    write(machine, OTHER_ROTATION + 2, "<h", -3456)
    write(machine, TICK, "<i", 100)


def full_snapshot(machine, *, callbacks=True):
    return (
        snapshot(machine)[:-1],
        get(machine, CAMERA - 8, 20),
        get(machine, DEPTH - 8, 20),
        get(machine, TICK - 8, 20),
        list(machine.events) if callbacks else [],
    )


def voice_checks(machines):
    count = 0
    for voice, bank, pointer in itertools.product(
        (-32768, -1, 0, 15, 16, 31, 65535, 65536, 0x1000F, 0x1FFFF),
        (0, 1, 15, 16, 127, 255),
        (0, POSITION, SOURCE),
    ):
        value = short(voice)
        if value < 16:
            value = short(value | bank << 4)
        for machine in machines:
            setup(machine)
            machine.relative_stub = True
            write(machine, SPEAKER + 25, "<B", bank)
            write(machine, SPEAKER + 44, "<I", pointer)
            before = get(machine, ACTOR - 8, 0x1210)
            invoke(machine, VOICE, SPEAKER, REFERENCE, voice)
            if (
                machine.events
                != [(RELATIVE, signed(pointer), signed(REFERENCE), value)]
                or get(machine, ACTOR - 8, 0x1210) != before
            ):
                raise ValueError(
                    "relative voice changed bank/position/reference forwarding"
                )
        count += 1
    return count


def spatial_checks(machines, math):
    cases = [
        dict(camera=camera, pointer=pointer, reference=0)
        for camera, pointer in itertools.product((False, True), (0, POSITION))
    ]
    cases += [dict(camera=False, reference=0)]
    cases += [
        dict(delta=delta, depth=depth, yaw=yaw)
        for delta, depth, yaw in itertools.product(
            (
                (0, 0, 0),
                (1600, 0, 0),
                (-1600, 100, 1600),
                (32768, 16384, -32768),
                (65536, 0, 0),
                (2147483647, -2147483647, 1),
            ),
            (-2147483648, -1, 0, 1, 100, 101, 200000),
            (-32768, -1, 0, 32767),
        )
    ]
    cases += [
        dict(pointer=REFERENCE),
        dict(listener=(2147483647, -2147483648, 0), delta=(17, -23, 31)),
    ]
    cases += [
        dict(voice=voice, bank=bank, delta=(160, -200, 320))
        for voice, bank in itertools.product((-1, 9, 15, 16, 0x1000F), (0, 1, 255))
    ]
    cases += [
        dict(delta=(1600, 100, -1600), after_sqrt_depth=1),
        dict(delta=(1600, 100, -1600), after_sqrt_depth=2000),
        dict(delta=(1600, 100, -1600), new_yaw=12345),
        dict(delta=(1600, 100, -1600), swap_camera=True),
        dict(delta=(1600, 100, -1600), change_position=True),
    ]
    for row in cases:
        camera, pointer, reference = (
            row.get("camera", True),
            row.get("pointer", SOURCE),
            row.get("reference", REFERENCE),
        )
        delta, listener = (
            row.get("delta", (0, 0, 0)),
            row.get("listener", (-5000, 24000, 9000)),
        )
        depth, yaw = row.get("depth", 200000), row.get("yaw", 0)
        sound = short(row.get("voice", 0x10042))
        if "voice" in row and sound < 16:
            sound = short(sound | row["bank"] << 4)
        expected_math, parameters = [], None
        if camera:
            if pointer in (0, POSITION):
                parameters = 127
            else:
                if pointer == REFERENCE:
                    delta = (0, 0, 0)
                square = signed(sum(value * value for value in delta))
                length = math.call(SQRT, square) >> 4
                expected_math.append((SQRT, square))
                final_depth = row.get("after_sqrt_depth", depth)
                if length < final_depth:
                    angle = math.call(ATAN, signed(-delta[0]), signed(-delta[2]))
                    expected_math.append((ATAN, signed(-delta[0]), signed(-delta[2])))
                    final_yaw = (
                        -3456 if row.get("swap_camera") else row.get("new_yaw", yaw)
                    )
                    parameters = signed(
                        (((angle - final_yaw) >> 4) << 8)
                        | (127 - length * 127 // final_depth)
                    )
        snapshots = []
        for machine in machines:
            setup(machine)
            write(machine, CAMERA, "<I", ACTOR if camera else 0)
            write(machine, POSITION, "<4i", 7123, -8123, 9123, -121)
            write(machine, REFERENCE, "<4i", *listener, -1111)
            write(
                machine,
                SOURCE,
                "<4i",
                *(signed(a + b) for a, b in zip(listener, delta, strict=True)),
                2222,
            )
            write(machine, ROTATION + 2, "<h", yaw)
            write(machine, DEPTH, "<i", depth)
            if "after_sqrt_depth" in row:
                machine.mutations[SQRT] = [
                    (DEPTH, struct.pack("<i", row["after_sqrt_depth"]))
                ]
            if "new_yaw" in row:
                machine.mutations[ATAN] = [
                    (ROTATION + 2, struct.pack("<h", row["new_yaw"]))
                ]
            if row.get("swap_camera"):
                machine.mutations[ATAN] = [(CAMERA, struct.pack("<I", OTHER_CAMERA))]
            if row.get("change_position"):
                machine.mutations[ATAN] = [
                    (SOURCE, struct.pack("<3i", -999, 888, -777))
                ]
            if "voice" in row:
                write(machine, SPEAKER + 25, "<B", row["bank"])
                write(machine, SPEAKER + 44, "<I", pointer)
                invoke(machine, VOICE, SPEAKER, reference, row["voice"])
            else:
                invoke(machine, RELATIVE, pointer, reference, 0x10042)
            observed = [
                event for event in machine.events if event[0] in (SQRT, ATAN, PLAY)
            ]
            wanted = expected_math + (
                [(PLAY, sound, parameters)] if parameters is not None else []
            )
            if observed != wanted:
                raise ValueError(
                    f"relative audio changed math/dispatch: {row}; {observed} != {wanted}"
                )
            snapshots.append(full_snapshot(machine))
        if any(value != snapshots[0] for value in snapshots[1:]):
            raise ValueError("relative audio changed complete guarded state/callbacks")
    traps = 0
    for delta, instruction in (
        ((-2147483648, 0, 0), 0x80070BE0),
        ((0, 0, -2147483648), 0x80070C68),
    ):
        for machine in machines:
            setup(machine)
            write(machine, REFERENCE, "<3i", 0, 0, 0)
            write(machine, SOURCE, "<3i", *delta)
            write(machine, DEPTH, "<i", 200000)
            before = full_snapshot(machine, callbacks=False)
            try:
                invoke(machine, RELATIVE, SOURCE, REFERENCE, 0x42)
            except unicorn.UcError as error:
                if (
                    error.errno != unicorn.UC_ERR_EXCEPTION
                    or machine.last_atan_instruction != instruction
                    or any(event[0] == PLAY for event in machine.events)
                ):
                    raise ValueError(
                        "relative audio changed its SDK atan trap"
                    ) from error
            else:
                raise ValueError("relative audio stopped trapping on INT_MIN")
            if full_snapshot(machine, callbacks=False) != before:
                raise ValueError("relative audio SDK trap changed guarded state")
        traps += 1
    return len(cases), traps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    original = (ROOT / "discs/jp/game.exe").read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run exact GAME.EXE build before relative-audio checks")
    code = compile_fixture(ROOT / "src/game.exe/actor_audio_relative.c", CODE)
    machines = [
        RelativeAudioMachine(original),
        RelativeAudioMachine(rebuilt),
        RelativeAudioMachine(original, code),
    ]
    voices = voice_checks(machines)
    cases, traps = spatial_checks(machines, Machine(original))
    print(
        f"Relative audio: {voices} voice forwards, {cases} spatial/dispatch cases and {traps} SDK traps pass retail/rebuilt/independent C",
        flush=True,
    )
    if args.private:
        for machine in machines:
            machine.relative_stub, machine.adapt_spatial, machine.mutations = (
                False,
                True,
                {},
            )
        counts = replay_audio(machines, args.private)
        print(
            f"Existing JP audio sequence: {dict(counts)} records pass, with {machines[0].adapted} equivalent spatial calls adapted to the explicit-reference entry",
            flush=True,
        )


if __name__ == "__main__":
    main()
