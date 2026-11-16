#!/usr/bin/env python3
"""Check trial effect resources, screen packets and retained template use.

Actual allocation, TIM parsing, texture builders, pool reset, screen routines
and SDK packet helpers execute. File acquisition, GPU upload and synchronization
are supplied; these owned cases do not establish rendered pixels or play.
"""

import hashlib
import json
import struct

import unicorn

import check_effect_resources as resources
from check_effect_pool import patch, word
from check_geometry import ROOT
import check_gpu_packets as packets
import check_screen_effects as screen
from check_trial_engine import bindings, independent_sources


class ResourceScreenMachine(resources.ResourceMachine):
    def __init__(self, image, *, symbols, gp, sources=()):
        super().__init__(image, symbols=symbols, gp=gp, sources=sources)
        self.cpu.mem_map(screen.SCRATCH, 0x1000)
        self.packet_symbols = symbols
        for name in ("GsGetWorkBase", "GsSetWorkBase"):
            entry = symbols[name]
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.packet, begin=entry, end=entry)
        self.screen_entries = {
            self.redirects.get(symbols[name], symbols[name]): name
            for name in ("PrepareScreenBlend", "MargePrim", "SetDrawStp")
        }
        for entry in self.screen_entries:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.screen, begin=entry, end=entry)

    packet = packets.PacketMachine.observe
    screen = screen.ScreenMachine.observe_screen


def initialized_draws(machines, expected, symbols):
    expected.update(packets.setup(machines, symbols=symbols))
    scratch = bytes((i * 17 + 53) & 255 for i in range(1024))
    for machine in machines:
        machine.cpu.mem_write(screen.SCRATCH, scratch)
    for page in (0, 1):
        patch(expected, symbols["DrawingPage"], struct.pack("<h", page), machines)
        word(expected, symbols["GameTick"], page + 1, machines)
        word(expected, symbols["ScreenBlendTick"], page, machines)
        events = screen.color_blend(expected, 0xFF998877, -1, 3, symbols)
        screen.run(
            machines,
            expected,
            scratch,
            symbols["DrawColorScreenBlend"],
            (0xFF998877, 0x76543210, -1, 3),
            events,
        )
        events = screen.framebuffer_blend(expected, 64, page, 3, symbols)
        screen.run(
            machines,
            expected,
            scratch,
            symbols["DrawScreenBlend"],
            (64, 0x12345678, page, 3),
            events,
        )
    return 4


def check():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before screen/resource checks")
    symbols = bindings()
    symbols.update(
        MemoryBase=0x800DB000, MemoryCapacity=0x483FE, SDKWorkBase=0x800CA848
    )
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (rebuilt, sources))
    machines = [
        screen.ScreenMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts = {}
    for label, cases in (
        ("pattern initialization", screen.check_patterns),
        ("patterned overlays", screen.check_patterned),
        ("color overlays", screen.check_colors),
        ("mask/framebuffer", screen.check_framebuffer),
    ):
        counts[label] = cases(machines, symbols)
        print(f"Trial screen {label}: {counts[label]} cases pass", flush=True)
    machines = [
        ResourceScreenMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    counts["texture templates"] = resources.check_templates(machines, symbols)
    counts["initialized screen submissions"] = 0

    def after_init(machines, expected, symbols):
        counts["initialized screen submissions"] += initialized_draws(
            machines, expected, symbols
        )

    counts["resource sequences"] = resources.check_initialization(
        machines, symbols, after_init
    )
    print(
        f"Trial screen/resources: {sum(counts.values())} retail/rebuilt/independent cases pass; {counts}",
        flush=True,
    )


if __name__ == "__main__":
    check()
