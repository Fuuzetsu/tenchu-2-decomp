#!/usr/bin/env python3
"""Check coordinate hierarchy caching, aliases and carried model transforms.

Original, rebuilt and independent complete source execute with relocated SDK
state. Matrix math retains the bounded COP2 model; no projection, GTE flags,
timing, pixels or ordinary-play evidence is claimed.
"""

import itertools
import json
import struct

import unicorn

from check_geometry import ROOT, SOURCE_ARENA, memory_address
from check_graphics import get, put
import check_models as models
import check_sdk_coordinates as coordinates
import check_sdk_euler as euler
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import same

WORK, OUTPUT = 0x80180000, 0x80182000
STATE = {
    "PSDCNT": (SOURCE_ARENA + 0xF200, 4),
    "DSTACK": (SOURCE_ARENA + 0xF400, 128),
    "GsWSMATRIX": (SOURCE_ARENA + 0xF600, 32),
}
ENTRIES = (*coordinates.EXTRA_ENTRIES, "GsMulCoord3", "GsGetLw", "GsGetLs")
MATRIX_ENTRIES = (*coordinates.CALLEES, "MulMatrix")


class HierarchyMachine(coordinates.CoordinateMachine):
    def __init__(self, image, symbols, gp, sources=()):
        super().__init__(image, symbols, gp, sources)
        self.state = {
            name: address if sources else symbols[name]
            for name, (address, _) in STATE.items()
        }
        self.live_change = False
        at = self.redirects.get(symbols["MulMatrix"], symbols["MulMatrix"])
        if symbols["MulMatrix"] not in self.math_sources:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.matrix_cop2, begin=at, end=at + 264
            )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE, self.callee, "MulMatrix", begin=at, end=at
        )
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_state)
        self.poison = []
        if sources:
            for name, (_, size) in STATE.items():
                at = symbols[name]
                data = bytes((index * 31 + 0x59) & 255 for index in range(size))
                put(self, at, data)
                self.poison.append((at, data))

    def read_state(self, cpu, access, address, size, value, data):
        at = memory_address(address)
        for old, poison in self.poison:
            old = memory_address(old)
            if max(at, old) < min(at + size, old + len(poison)):
                raise ValueError("independent hierarchy read original SDK state")

    def callee(self, cpu, address, size, name):
        if self.live_change and name == "MulMatrix":
            put(self, self.state["PSDCNT"], struct.pack("<I", 0x87654321))
            # The input matrix was already selected. Cache publication must
            # reload the stack slot after the actual math call returns.
            put(self, self.state["DSTACK"], struct.pack("<I", WORK + 64 + 96 * 2))
            self.live_change = False
        super().callee(cpu, address, size, name)

    def reset_state(self, epoch=17, view=None):
        for name, (_, size) in STATE.items():
            put(self, self.state[name] - 32, b"\x69" * 32 + bytes(size) + b"\x96" * 32)
        put(self, self.state["PSDCNT"], struct.pack("<I", epoch))
        put(self, self.state["GsWSMATRIX"], view or coordinates.matrix(1))
        # In retail BSS the identity matrix immediately follows the view
        # matrix. It is live authored state, not a disposable output guard.
        put(self, self.identity, models.IDENTITY_MATRIX)
        self.gte_control[:] = [0] * 32
        self.gte_data[:] = [0] * 32

    def snapshot(self, *, wide_epoch=False):
        for at, poison in self.poison:
            if get(self, at, len(poison)) != poison:
                raise ValueError("independent hierarchy wrote original SDK state")
        for name, (_, size) in STATE.items():
            at = self.state[name]
            retained = 28 if name == "PSDCNT" and wide_epoch else 0
            after = (
                models.IDENTITY_MATRIX
                if at + size == self.identity
                else b"\x96" * (32 - retained)
            )
            if (
                get(self, at - 32, 32) != b"\x69" * 32
                or get(self, at + size + retained, 32 - retained) != after
            ):
                raise ValueError(f"hierarchy changed {name} guards")
        return (
            get(self, WORK, 0x2100),
            tuple(
                get(
                    self,
                    self.state[name],
                    size + (28 if name == "PSDCNT" and wide_epoch else 0),
                )
                for name, (_, size) in STATE.items()
            ),
            self.gte_control[:],
            self.gte_data[:],
            [event[0] for event in self.events],
        )


def chain(flags):
    data = bytearray(b"\x59" * 0x2100)
    for index, flag in enumerate(flags):
        offset = 64 + index * 96
        data[offset : offset + 80] = (
            struct.pack("<I", flag)
            + coordinates.matrix(index)
            + coordinates.matrix(index + 2)
            + struct.pack(
                "<3I", 0xA55AA55A, WORK + offset - 96 if index else 0, 0x12345678
            )
        )
    return bytes(data)


def cache_cases(machines):
    count = 0
    for depth in range(1, 5):
        for epoch, choices, name, layout in itertools.product(
            (0, 17, 0xFFFFFFFF),
            itertools.product(range(3), repeat=depth),
            ("GsGetLw", "GsGetLs"),
            (
                "separate",
                "root-local",
                "root-cache",
                "leaf-local",
                "leaf-cache",
                "view",
                "epoch",
            ),
        ):
            flags = [(0, epoch, (epoch + 1) & 0xFFFFFFFF)[choice] for choice in choices]
            initial, leaf = chain(flags), WORK + 64 + (depth - 1) * 96
            states = []
            for machine in machines:
                machine.reset_state(epoch)
                put(machine, WORK, initial)
                output = {
                    "separate": OUTPUT,
                    "root-local": WORK + 68,
                    "root-cache": WORK + 100,
                    "leaf-local": leaf + 4,
                    "leaf-cache": leaf + 36,
                    "view": machine.state["GsWSMATRIX"],
                    "epoch": machine.state["PSDCNT"],
                }[layout]
                machine.call(name, leaf, output)
                states.append(machine.snapshot(wide_epoch=layout == "epoch"))
            same(states, (depth, epoch, choices, name, layout))
            count += 1
    return count


def overlap_cases(machines):
    count = 0
    for index, delta, name in itertools.product(
        range(5), (-28, -16, -4, 0, 4, 16, 28, 32), ("GsGetLw", "GsGetLs")
    ):
        states = []
        leaf = WORK + 160
        for machine in machines:
            machine.reset_state()
            put(machine, WORK, chain((3, 17)))
            put(machine, leaf + 36, coordinates.matrix(index))
            machine.call(name, leaf, leaf + 36 + delta)
            states.append(machine.snapshot())
        same(states, (index, delta, name, "cached overlap"))
        count += 1
    return count


def stamp_alias_cases(machines):
    count = 0
    for pattern, offset, name in itertools.product(
        range(5), range(0, 32, 4), ("GsGetLw", "GsGetLs")
    ):
        states = []
        for machine in machines:
            machine.reset_state()
            stamp = machine.state["PSDCNT"]
            coordinate = stamp - 36 - offset
            initial = bytearray(b"\x59" * 192)
            start = coordinate - (stamp - 96)
            initial[start : start + 80] = (
                struct.pack("<I", 0)
                + coordinates.matrix(pattern)
                + coordinates.matrix(pattern + 1)
                + bytes(12)
            )
            put(machine, stamp - 96, bytes(initial))
            put(machine, OUTPUT - 32, b"\x69" * 32 + bytes(32) + b"\x96" * 32)
            machine.call(name, coordinate, OUTPUT)
            expected = coordinates.matrix(pattern)[offset : offset + 4]
            if get(machine, coordinate, 4) != expected:
                raise ValueError(
                    "root cache stamp was not sampled after its matrix copy"
                )
            after = get(machine, stamp - 96, 192)
            if (
                after[:start] != initial[:start]
                or after[start + 80 :] != initial[start + 80 :]
            ):
                raise ValueError("stamp-overlap coordinate changed its guards")
            stack = struct.pack("<I", coordinate) + bytes(124)
            if get(machine, machine.state["DSTACK"], 128) != stack:
                raise ValueError("stamp-overlap coordinate stack differs")
            if (
                get(machine, OUTPUT - 32, 32) != b"\x69" * 32
                or get(machine, OUTPUT + 32, 32) != b"\x96" * 32
            ):
                raise ValueError("stamp-overlap output changed its guards")
            for at, poison in machine.poison:
                if get(machine, at, len(poison)) != poison:
                    raise ValueError("stamp-overlap source changed old SDK state")
            states.append((after, get(machine, OUTPUT - 32, 96)))
        same(states, (pattern, offset, name, "stamp overlap"))
        count += 1
    return count


def deep_and_live_cases(machines):
    count = 0
    for depth, style, name in itertools.product(
        (2, 6, 16, 32), range(3), ("GsGetLw", "GsGetLs")
    ):
        flags = [0 if style == 0 else 3] * depth
        if style == 2:
            flags[depth // 2] = 17
        states = []
        for machine in machines:
            machine.reset_state()
            put(machine, WORK, chain(flags))
            machine.call(name, WORK + 64 + (depth - 1) * 96, OUTPUT)
            if style < 2 and get(
                machine, machine.state["DSTACK"], depth * 4
            ) != struct.pack(
                f"<{depth}I",
                *(WORK + 64 + index * 96 for index in reversed(range(depth))),
            ):
                raise ValueError("deep hierarchy did not traverse every authored node")
            states.append(machine.snapshot())
        same(states, (depth, style, name, "deep"))
        count += 1
    for name in ("GsGetLw", "GsGetLs"):
        states = []
        for machine in machines:
            machine.reset_state()
            put(machine, WORK, chain((0, 0, 3)))
            machine.live_change = True
            machine.call(name, WORK + 160, OUTPUT)
            if machine.live_change:
                raise ValueError("live stack/epoch change was not exercised")
            states.append(machine.snapshot())
        same(states, (name, "live stack/epoch"))
        count += 1
    return count


def model_frame(machines, model, cycle, frame):
    epoch = (0xFFFFFFF0 + cycle * 64 + frame) & 0xFFFFFFFF
    for machine in machines:
        put(machine, machine.state["PSDCNT"], struct.pack("<I", epoch))
        put(machine, machine.state["GsWSMATRIX"], coordinates.matrix(frame))
    for part in (0, 3, 1, 2, 3):
        for name in ("GsGetLw", "GsGetLs"):
            states = []
            for machine in machines:
                machine.call(name, model + 4 + 88 * part, OUTPUT)
                if name == "GsGetLs":
                    machine.call("GsSetLsMatrix", OUTPUT)
                states.append((get(machine, model, 356), machine.snapshot()))
            same(states, (cycle, frame, part, name, "carried hierarchy"))


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols = dict(models.MAIN_SYMBOLS) | bindings(target)
        if target == "trial.exe":
            symbols.update(MemoryBase=0x800DB000, MemoryCapacity=0x483FE)
        spec = specs[target]
        offset = symbols["SdkRotationTrig"] - int(spec["load"], 0) + spec["header_size"]
        sources = euler.source_pack(
            target,
            original[offset : offset + euler.TABLE_BYTES],
            False,
            extra_entries=(*ENTRIES, *MATRIX_ENTRIES),
            extra_units=tuple(
                {"source": f"nonmatching/sdk/{file}.c", "functions": [name]}
                for file, name in (
                    ("gs_coordinate", "GsInitCoordinate2"),
                    ("gs_get_lw", "GsGetLw"),
                    ("gs_get_ls", "GsGetLs"),
                )
            ),
            extra_symbols={"GsIDMATRIX": coordinates.IDENTITY}
            | {name: address for name, (address, _) in STATE.items()},
        )
        machines = [
            HierarchyMachine(image, symbols, int(spec["gp"], 0), source)
            for image, source in ((original, ()), (rebuilt, ()), (original, sources))
        ]
        composition = coordinates.composition_cases(machines, function="GsMulCoord3")
        cache = cache_cases(machines)
        overlap = overlap_cases(machines)
        stamp_aliases = stamp_alias_cases(machines)
        live = deep_and_live_cases(machines)
        for machine in machines:
            machine.reset_state()
            put(machine, WORK, bytes(0x2100))
            put(machine, machine.identity, models.IDENTITY_MATRIX)
        lifetime = euler.model_lifetime(
            machines, symbols, initialize_identity=False, frame_observer=model_frame
        )
        if any(
            not machines[2].entries[symbols[name]]
            for name in (*euler.ENTRIES, *ENTRIES, *MATRIX_ENTRIES)
        ):
            raise ValueError("independent hierarchy/model source was not executed")
        print(
            f"{target}: {composition} parent compositions / {cache} cache cases / "
            f"{overlap} cached overlaps / {stamp_aliases} stamp overlaps / "
            f"{live} deep-live cases; {lifetime} model "
            "updates and 2,560 hierarchy queries over 256 carried frames pass "
            "original, rebuilt and independent source; bounded matrix COP2",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
