#!/usr/bin/env python3
"""Check complete sprite packet construction, ordering links and HUD digits.

The three CPU lanes execute complete SDK and game consumers. Matrix rotation,
scaling, GTE publication/projection and diagnostic output are supplied boundaries.
These checks establish packet/control behavior, not pixels or ordinary play.
"""

from collections import Counter
import itertools
import json
import random
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_c, run
from check_geometry import ROOT, SOURCE_ARENA, memory_address, short, signed
from check_graphics import get, put
from check_models import IDENTITY_MATRIX
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import TrialMachine, same

CODE, STATE, WORK = SOURCE_ARENA + 0x40000, SOURCE_ARENA + 0x80000, 0x80180000
SIZE, SPRITE, OT, TAGS, PACKET = (
    0x10000,
    WORK + 0x100,
    WORK + 0x200,
    WORK + 0x400,
    WORK + 0x2000,
)
FIELDS = {
    "SdkWorkBase": (0, 4),
    "GsORGOFSX": (8, 2),
    "GsORGOFSY": (10, 2),
    "GsIDMATRIX": (16, 32),
    "CurrentOrderingTable": (48, 4),
    "HudDigit": (64, 36),
}
CHECKED = ("GsLinkPacket", "GsSortSprite", "DrawSprite", "DrawHudNumber")
BOUNDARIES = {
    "RotMatrix": 2,
    "ScaleMatrix": 2,
    "TransMatrix": 2,
    "SetRotMatrix": 1,
    "SetTransMatrix": 1,
    "GetGeomScreen": 0,
    "RotTransPers4": 10,
    "printf": 1,
}


def relocated_state(gp):
    locations = {name: STATE + offset for name, (offset, _) in FIELDS.items()}
    # The game wrapper addresses this pointer through GP; keep the relocated
    # allocation in its signed sixteen-bit reach without changing the code.
    locations["CurrentOrderingTable"] = gp + 0x7000
    return locations


def source_pack(target, symbols, spec):
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    selected = [
        u
        for u in units
        if {"DrawSprite", "DrawHudNumber"}.intersection(u.get("functions", ()))
    ]
    selected += [
        {"source": "nonmatching/sdk/gs_link_packet.c", "functions": ["GsLinkPacket"]},
        {"source": "nonmatching/sdk/gs_sort_sprite.c", "functions": ["GsSortSprite"]},
    ]
    work = ROOT / ".build/fixtures" / ("sdk_sprite_" + target)
    objects, entries = [], set()
    for index, unit in enumerate(selected):
        objects.append(
            compile_c(
                ROOT / unit["source"], work / str(index), unit.get("gp_externs", ())
            )
        )
        entries.update(unit["functions"])
    script, elf, binary = (work / ("pack." + suffix) for suffix in ("ld", "elf", "bin"))
    script.write_text(
        f"_gp = {spec['gp']};\n"
        f'INCLUDE "config/{target}.symbols.ld"\n'
        + "".join(
            f"{name} = {at:#x};\n"
            for name, at in relocated_state(int(spec["gp"], 0)).items()
        )
        + "\n".join(f'INPUT("{obj}")' for obj in objects)
        + f"\nSECTIONS {{ .text {CODE:#x} : SUBALIGN(4) {{ *(.text) }}\n"
        + ".unexpected : { *(.rodata .data .sdata .sbss .bss COMMON) }\n"
        + ".rel.dyn : { *(.rel.dyn) }\n"
        + "/DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) } }\n"
        + 'ASSERT(SIZEOF(.unexpected) == 0, "unowned sprite source section")\n'
        + 'ASSERT(SIZEOF(.rel.dyn) == 0, "unresolved sprite relocation")\n'
    )
    run([PREFIX + "ld", "-EL", "--orphan-handling=error", "-T", script, "-o", elf])
    run([PREFIX + "objcopy", "-O", "binary", "-j", ".text", elf, binary])
    names = {
        name: int(at, 16) & 0xFFFFFFFF
        for at, _, name in (
            line.split()
            for line in subprocess.check_output(
                [PREFIX + "nm", "--defined-only", elf], text=True
            ).splitlines()
        )
    }
    payload = binary.read_bytes()
    if len(payload) > 0x10000 or not set(CHECKED) <= entries:
        raise ValueError("incomplete or oversized sprite source pack")
    return [(CODE, payload, [(symbols[name], names[name] - CODE) for name in entries])]


class SpriteMachine(TrialMachine):
    def __init__(self, image, symbols, gp, sources=()):
        super().__init__(image, symbols, gp, sources)
        self.fields = (
            relocated_state(gp) if sources else {name: symbols[name] for name in FIELDS}
        )
        self.poison = (
            [(symbols[name], b"\xd3" * size) for name, (_, size) in FIELDS.items()]
            if sources
            else []
        )
        self.events, self.visits, self.active = [], Counter(), False
        self.action = None
        self.projection = 320
        self.xy = (0x12345678, 0x80007FFF, 0xFFFF0000, 0x76543210)
        for name in BOUNDARIES:
            at = symbols[name]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.boundary, name, begin=at, end=at
            )
        for name in CHECKED:
            at = self.redirects.get(symbols[name], symbols[name])
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.enter, name, begin=at, end=at)
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_memory)

    def enter(self, cpu, address, size, name):
        self.visits[name] += 1

    def read_memory(self, cpu, access, address, size, value, data):
        if self.active and any(
            memory_address(at)
            <= memory_address(address)
            < memory_address(at) + len(poison)
            for at, poison in self.poison
        ):
            raise ValueError(
                f"source sprite read original shared state at {address:#x}"
            )

    def boundary(self, cpu, address, size, name):
        stack = cpu.reg_read(mips.UC_MIPS_REG_SP)
        args = tuple(
            cpu.reg_read(mips.UC_MIPS_REG_A0 + i)
            if i < 4
            else struct.unpack("<I", get(self, stack + 4 * i, 4))[0]
            for i in range(BOUNDARIES[name])
        )
        if name == "RotMatrix":
            event = (name, get(self, args[0], 6))
        elif name in ("ScaleMatrix", "TransMatrix"):
            event = (name, get(self, args[0], 32), get(self, args[1], 12))
        elif name == "SetRotMatrix":
            event = (name, get(self, args[0], 18))
        elif name == "SetTransMatrix":
            event = (name, get(self, args[0] + 20, 12))
        elif name == "RotTransPers4":
            event = (name, tuple(get(self, at, 6) for at in args[:4]))
        elif name == "printf":
            event = (name, get(self, args[0], 64).split(b"\0", 1)[0])
        else:
            event = (name,)
        self.events.append(event)
        if self.action:
            self.action(self, name)
        result = 0
        if name == "RotMatrix":
            angle = struct.unpack("<3h", event[1])[2]
            put(
                self,
                args[1],
                struct.pack(
                    "<10h3i",
                    4096,
                    angle,
                    11,
                    short(-angle),
                    4096,
                    13,
                    17,
                    19,
                    4096,
                    0x5B5B,
                    23,
                    29,
                    31,
                ),
            )
            result = args[1]
        elif name == "ScaleMatrix":
            scale = struct.unpack("<3i", event[2])
            values = struct.unpack("<9h", event[1][:18])
            put(
                self,
                args[0],
                struct.pack(
                    "<9h",
                    *(
                        short(signed(value * scale[i % 3]) >> 12)
                        for i, value in enumerate(values)
                    ),
                ),
            )
            result = args[0]
        elif name == "TransMatrix":
            # This complete, integer-only original callee executes normally.
            return
        elif name == "GetGeomScreen":
            result = self.projection
        elif name == "RotTransPers4":
            for at, value in zip(args[4:], (*self.xy, 0x13579BDF, 0x80004000)):
                put(self, at, struct.pack("<I", value))
        cpu.reg_write(mips.UC_MIPS_REG_V0, result & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def reset(self, sprite, *, packet=PACKET, priority=7, offset=None):
        put(self, WORK, b"\x69" * SIZE)
        put(self, 0x801FE000, b"\x5b" * 4096)
        for at, poison in self.poison:
            put(self, at, poison)
        put(self, SPRITE, sprite)
        put(
            self,
            OT,
            struct.pack(
                "<5I",
                5,
                TAGS,
                priority & 65535 if offset is None else offset & 0xFFFFFFFF,
                0x33333333,
                0x44444444,
            ),
        )
        put(self, self.fields["SdkWorkBase"], struct.pack("<I", packet))
        put(self, self.fields["GsORGOFSX"], struct.pack("<h", -117))
        put(self, self.fields["GsORGOFSY"], struct.pack("<h", 79))
        put(self, self.fields["GsIDMATRIX"], IDENTITY_MATRIX)
        put(self, self.fields["CurrentOrderingTable"], struct.pack("<I", OT))
        put(self, self.fields["HudDigit"], sprite)
        self.events.clear()
        self.action = None
        self.projection = 320

    def snapshot(self):
        for at, poison in self.poison:
            if get(self, at, len(poison)) != poison:
                raise ValueError("source sprite changed original shared state")
        return (
            get(self, WORK, SIZE),
            tuple(
                get(self, self.fields[name], size) for name, (_, size) in FIELDS.items()
            ),
            tuple(self.events),
        )

    def call(self, *args, **kwargs):
        self.active = True
        try:
            return super().call(*args, **kwargs)
        finally:
            self.active = False


def sprite_bytes(
    attribute=0, *, x=-13, y=29, w=37, h=19, sx=4096, sy=4096, rotate=0, mx=17, my=11
):
    return struct.pack(
        "<I2h3H2B2h4B4hi",
        attribute & 0xFFFFFFFF,
        short(x),
        short(y),
        w & 65535,
        h & 65535,
        0x9AB7,
        251,
        247,
        -17,
        513,
        31,
        127,
        239,
        0x57,
        short(mx),
        short(my),
        short(sx),
        short(sy),
        signed(rotate),
    )


def sprite_case(
    machines, sprite, *, packet=PACKET, priority=7, action=None, consumer="GsSortSprite"
):
    states = []
    for machine in machines:
        machine.reset(sprite, packet=packet, priority=priority)
        machine.action = action
        args = (
            (SPRITE, OT, priority) if consumer == "GsSortSprite" else (SPRITE, priority)
        )
        machine.call(consumer, *args)
        states.append(machine.snapshot())
    same(states, ("sprite", sprite.hex(), packet, priority, consumer))


def sprite_cases(machines):
    attributes = sorted(
        {0, 0xC00000, 0x50000040, 0xFFFFFFFF} | {1 << bit for bit in range(32)}
    )
    shapes = (
        {},
        {"w": 0},
        {"h": 0},
        {"w": 256, "h": 65535},
        {"sx": 0},
        {"sy": -4096},
        {"sx": 32767, "sy": -32768},
        {"rotate": 1},
        {"rotate": -360},
        {"rotate": -2147483648},
        {"mx": -32768, "my": 32767, "w": 65535, "h": 32768},
        {"x": -32768, "y": 32767, "rotate": 2147483647},
    )
    count = 0
    for attribute, shape in itertools.product(attributes, shapes):
        sprite_case(machines, sprite_bytes(attribute, **shape))
        count += 1
    rng = random.Random(0xD5F0)
    for _ in range(96):
        sprite_case(
            machines,
            sprite_bytes(
                rng.getrandbits(31),
                **dict(
                    zip(
                        ("x", "y", "w", "h", "sx", "sy", "rotate", "mx", "my"),
                        (rng.getrandbits(32) for _ in range(9)),
                    )
                ),
            ),
            priority=rng.getrandbits(32),
        )
        count += 1
    return count


def overlap_cases(machines):
    count = 0
    for attribute, rotate, delta in itertools.product(
        (0, 0x8000000, 0xC00000, 0x50000040), (0, -361), range(-40, 44, 4)
    ):
        sprite_case(
            machines, sprite_bytes(attribute, rotate=rotate), packet=SPRITE + delta
        )
        count += 1
    return count


def live_cases(machines):
    count = 0
    for boundary, destination in itertools.product(
        (
            "RotMatrix",
            "ScaleMatrix",
            "GetGeomScreen",
            "SetTransMatrix",
            "RotTransPers4",
        ),
        ("sprite", "work", "identity", "origin"),
    ):

        def change(machine, name):
            if name != boundary:
                return
            if destination == "sprite":
                put(
                    machine,
                    SPRITE,
                    sprite_bytes(
                        0xFFFFFFFF,
                        x=57,
                        y=-71,
                        w=256,
                        h=257,
                        sx=-8192,
                        sy=17,
                        rotate=-731,
                        mx=-32768,
                        my=32767,
                    ),
                )
            elif destination == "work":
                put(
                    machine,
                    machine.fields["SdkWorkBase"],
                    struct.pack("<I", PACKET + 256),
                )
            elif destination == "identity":
                put(machine, machine.fields["GsIDMATRIX"], b"\x17" * 32)
            else:
                put(
                    machine,
                    machine.fields["GsORGOFSX"],
                    struct.pack("<2h", 32767, -32768),
                )

        sprite_case(
            machines, sprite_bytes(0x50000040, sx=8192, rotate=730), action=change
        )
        count += 1
    return count


def packet_cases(machines):
    count = 0
    pairs = (
        (0, 0),
        (65535, 0),
        (0, 65535),
        (0, 0x80000000),
        (0, 0xFFFFFFFF),
        (0x12340017, 24),
        (0xFFFF0020, 15),
    )
    for (priority, offset), length, delta, change in itertools.product(
        pairs,
        (0, 1, 5, 9, 255, 256, 0x12345678, 0xFFFFFFFF),
        (None, -4, 0, 4, 12),
        (False, True),
    ):
        index = signed((priority & 65535) - offset)
        destination = TAGS + (64 if change and index < 0 else 0)
        packet = PACKET if delta is None else TAGS + delta
        snapshots = []
        for machine in machines:
            machine.reset(
                sprite_bytes(), packet=packet, priority=priority, offset=offset
            )
            put(machine, OT + 4, struct.pack("<I", (TAGS - index * 4) & 0xFFFFFFFF))
            if change:

                def mutate(machine, name):
                    if name == "printf":
                        put(
                            machine,
                            OT + 4,
                            struct.pack(
                                "<2I", (TAGS + 64 - index * 4) & 0xFFFFFFFF, 0x76543210
                            ),
                        )

                machine.action = mutate
            expected = bytearray(get(machine, WORK, SIZE))
            if change and index < 0:
                struct.pack_into(
                    "<2I",
                    expected,
                    OT + 4 - WORK,
                    (TAGS + 64 - index * 4) & 0xFFFFFFFF,
                    0x76543210,
                )
            expected[packet - WORK : packet - WORK + 4] = expected[
                destination - WORK : destination - WORK + 4
            ]
            expected[packet - WORK + 3] = length & 255
            struct.pack_into("<I", expected, destination - WORK, packet)
            expected[destination - WORK + 3] = 0
            result = machine.call("GsLinkPacket", packet, OT, priority, length)
            if (
                result & 0xFFFFFFFF != packet + ((length & 255) + 1) * 4
                or get(machine, WORK, SIZE) != expected
            ):
                raise ValueError(
                    f"packet tag/index/length/alias behavior differs: {priority, offset, length, delta, change}"
                )
            if len(machine.events) != (index < 0):
                raise ValueError("packet priority warning condition differs")
            snapshots.append(machine.snapshot())
        same(snapshots, ("packet", priority, offset, length, delta, change))
        count += 1
    return count


def consumers(machines):
    count = 0
    for priority, attribute, rotate in itertools.product(
        (0, 7, 0xFFFF, 0xFFFF0007), (0, 0x50000040, 0xC00000), (0, 721)
    ):
        sprite_case(
            machines,
            sprite_bytes(attribute, rotate=rotate),
            priority=priority,
            consumer="DrawSprite",
        )
        count += 1
    for value, rotate in itertools.product(
        (0, 1, -1, 10, 99, -987654321, -2147483648, 2147483647), (0, -721)
    ):
        states = []
        for machine in machines:
            machine.reset(sprite_bytes(0x50000040, w=4, h=8, mx=0, my=0, rotate=rotate))
            result = machine.call("DrawHudNumber", value, -32768, 32767, 7)
            states.append((result, machine.snapshot()))
        same(states, ("HUD digits", value, rotate))
        count += 1
    for machine in machines:
        machine.reset(sprite_bytes(w=4, h=8, mx=0, my=0))
    for frame in range(128):
        states = []
        for machine in machines:
            put(machine, machine.fields["SdkWorkBase"], struct.pack("<I", PACKET))
            put(machine, TAGS, b"\xff\xff\xff\0" * 32)
            machine.events.clear()
            result = machine.call(
                "DrawHudNumber", 1234567 - frame * 9999, 130 - frame, -96 + frame, 7
            )
            states.append((result, machine.snapshot()))
        same(states, ("carried HUD frame", frame))
    return count, 128


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols, gp = bindings(target), int(specs[target]["gp"], 0)
        sources = source_pack(target, symbols, specs[target])
        machines = [
            SpriteMachine(original, symbols, gp),
            SpriteMachine(rebuilt, symbols, gp),
            SpriteMachine(original, symbols, gp, sources),
        ]
        for name, check in (
            ("packet", packet_cases),
            ("sprite", sprite_cases),
            ("overlap", overlap_cases),
            ("live", live_cases),
        ):
            count = check(machines)
            print(
                f"{target}: {count} complete SDK sprite {name} cases pass", flush=True
            )
        count, frames = consumers(machines)
        print(
            f"{target}: {count} complete sprite/HUD consumers and {frames} carried HUD frames pass",
            flush=True,
        )
        if not all(machines[-1].visits[name] for name in CHECKED) or any(
            machine.visits != machines[0].visits for machine in machines[1:]
        ):
            raise ValueError(
                "complete sprite source entries were not exercised equally"
            )


if __name__ == "__main__":
    main()
