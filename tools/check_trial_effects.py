#!/usr/bin/env python3
"""Check trial effect ownership, dispatch and texture packets with existing cases.

Actual pool, scratchpad dispatch, texture code and SDK packet helpers execute.
Mutable-list/weather callbacks are supplied in the dispatch cases; carried
texture sequences use the retail handler table. No GPU pixels or play follow.
"""

import hashlib
import json
import struct

import unicorn
from unicorn import mips_const as mips

import check_effect_pool as pool
from check_geometry import ROOT
from check_graphics import get, put
import check_gpu_packets as packets
import check_map_effects as dispatch
import check_texture_effects as textures
from check_trial_engine import bindings, independent_sources


class EffectMachine(textures.TextureMachine):
    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.cpu.mem_map(dispatch.SCRATCH, 0x1000)
        self.pool_entries = {
            self.redirects.get(symbols[name], symbols[name]): name
            for name in ("AllocateEffect", "RegisterEffect", "RemoveEffect", "memset")
        }
        for entry in self.pool_entries:
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.observe_pool, begin=entry, end=entry
            )
        for name in ("DrawTextureAnimationEffect", "InitTextureScrollEffect"):
            entry = self.redirects.get(symbols[name], symbols[name])
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.handler_stack, begin=entry, end=entry
            )

    def observe_pool(self, cpu, address, size, data):
        pool.PoolMachine.observe(self, cpu, address, size, data)

    def handler_stack(self, cpu, address, size, data):
        if cpu.reg_read(mips.UC_MIPS_REG_SP) != dispatch.SCRATCH + 0x3E4:
            raise ValueError("trial texture dispatch did not use the scratchpad stack")


def check_carried(machines, symbols):
    table = get(machines[0], symbols["EffectDrawFunctions"], 15 * 4)
    handlers = {
        4: symbols["DrawTextureAnimationEffect"],
        5: symbols["InitTextureScrollEffect"],
        6: symbols["DrawTextureScrollEffect"],
        14: symbols["DrawEmptyEffect"],
    }
    for index, entry in handlers.items():
        if struct.unpack_from("<I", table, index * 4)[0] != entry:
            raise ValueError("retail trial texture handler table changed")
    count = 0
    for interval in (0, 1, 255):
        expected = pool.reset(machines, dispatch.POOL, symbols=symbols)
        expected.update(packets.setup(machines, symbols=symbols))
        for base, size in (
            (symbols["FlameSprites"] - 8, 196),
            (symbols["EffectDrawFunctions"] - 8, 76),
        ):
            expected[base] = bytearray((i * 31 + 79) & 255 for i in range(size))
            for machine in machines:
                put(machine, base, bytes(expected[base]))
        pool.patch(expected, symbols["EffectDrawFunctions"], table, machines)
        for index, kind in enumerate((1, 2)):
            events = dispatch.construct(expected, index, kind, symbols)
            pool.run(
                machines,
                expected,
                symbols[
                    "CreateTextureAnimationEffect"
                    if kind == 1
                    else "CreateTextureScrollEffect"
                ],
                result=dispatch.POOL + index * pool.STRIDE + 12,
                events=events,
            )
            count += 1
        animation, scroll = dispatch.POOL, dispatch.POOL + pool.STRIDE
        pool.patch(
            expected,
            animation + 12,
            struct.pack("<20h", *range(8), *range(8, 16), 16, 64, 900, 256)
            + bytes((0, 1, 255, 0, 0, 0, 0, 0, 3, 197, 0, 0)),
            machines,
        )
        pool.patch(
            expected,
            scroll + 12,
            textures.scroll_payload(
                (960, 256, 16, 64), (960, 256), (-4, -12), interval, 0
            ),
            machines,
        )
        for tick in range(270):
            pool.word(expected, symbols["GameTick"], 0x7FFFFFFE + tick, machines)
            pool.word(expected, symbols["SDKWorkBase"], packets.PACKET, machines)
            events = []
            for effect in (animation, scroll):
                entry = handlers[packets.integer(expected, effect + 4)]
                calls, trap = textures.update(expected, entry, effect, symbols)
                if trap is not None:
                    raise ValueError(
                        "unexpected texture trap in carried trial sequence"
                    )
                events += calls
            flame = symbols["FlameSprites"]
            pool.patch(
                expected,
                flame + 4 * 36 + 14,
                packets.sample(expected, flame + ((tick + 2) & 3) * 36 + 14, 2),
            )
            for machine in machines:
                machine.cpu.mem_write(dispatch.SCRATCH, b"\xad" * 1024)
            pool.run(machines, expected, symbols["DrawEffects"], events=events)
            for machine in machines:
                if (
                    machine.cpu.mem_read(dispatch.SCRATCH, 512) != b"\xad" * 512
                    or struct.unpack(
                        "<I", machine.cpu.mem_read(dispatch.SCRATCH + 0x3FC, 4)
                    )[0]
                    != 0x801FEFE0
                ):
                    raise ValueError(
                        "trial texture dispatch damaged its scratchpad guards"
                    )
            count += 1
    return count


def check():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before effect checks")
    symbols = bindings()
    symbols["SDKWorkBase"] = 0x800CA848
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (rebuilt, sources))
    machines = [
        dispatch.MapMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts = {}
    for address in (0x80100000, 0x80160004):
        for salt in (0, 19, 255):
            pool.reset(machines, address, salt, symbols)
    counts["pool resets"] = 6
    for label, cases in (
        ("pool lifecycle", pool.check_lifecycle),
        ("pool exhaustion", pool.check_exhaustion),
        ("duplicate registration", pool.check_duplicate_registration),
        ("texture construction", dispatch.check_constructors),
        ("texture removal", dispatch.check_removal),
    ):
        counts[label] = cases(machines, symbols)
        print(f"Trial {label}: {counts[label]} cases pass", flush=True)
    counts["dispatch callbacks"] = dispatch.check_dispatch(
        machines, symbols, campaign=False
    )
    print(f"Trial dispatch: {counts['dispatch callbacks']} cases pass", flush=True)
    machines = [
        textures.TextureMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    for label, cases in (
        ("animation", textures.check_animation),
        ("scroll", textures.check_scroll),
    ):
        counts[label], counts[label + " traps"] = cases(machines, symbols)
        print(
            f"Trial {label}: {counts[label]} cases / {counts[label + ' traps']} traps pass",
            flush=True,
        )
    counts["carried texture dispatch"] = check_carried(
        [
            EffectMachine(image, symbols=symbols, gp=gp, sources=code)
            for image, code in images
        ],
        symbols,
    )
    print(
        f"Trial effects: {sum(counts.values())} retail/rebuilt/independent cases pass; {counts}",
        flush=True,
    )


if __name__ == "__main__":
    check()
