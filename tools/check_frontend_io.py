#!/usr/bin/env python3
"""Check shared MENU/SAVE/boot game I/O at each image's addresses and GP.

Reuses the existing pad, hash, pack, cleanup and allocator cases with retail,
rebuilt and independently linked game C. Controller transport, the SDK update
latch and RNG seeding are supplied dependencies. This does not recover library
source or establish ordinary menu/controller play, device I/O or rendered output.
"""

from collections import Counter
import hashlib
import json
import re

import unicorn
from unicorn import mips_const as mips

from check_files import check_cleanup, check_hashes, check_packs
from check_geometry import ROOT, Machine
from check_memory import check_cases, read, write
import check_pad as pad
from check_trial_engine import independent_sources

TARGETS = ("menu.exe", "save.exe", "slps_030.40")
SAVED = [mips.UC_MIPS_REG_S0 + index for index in range(8)] + [mips.UC_MIPS_REG_FP]
# Fixture-owned observations of supplied SDK calls, not recovered library state.
SEED_OBSERVATION = 0x801F2040
UPDATE_LATCH = 0x801F2044


class FrontendMachine(Machine):
    def __init__(self, image, spec, symbols, sources=()):
        # The existing main-game fixture loads at 0x12000. These executables
        # have different load addresses, so use its CPU/ABI setup without payload.
        super().__init__(image[:2048], gp=int(spec["gp"], 0))
        self.cpu.mem_write(int(spec["load"], 0) & 0x1FFFFF, image[2048:])
        self.symbols = symbols
        self.redirects = {}
        self.source_calls = Counter()
        for address, code, entries in sources:
            self.load_source(address, code)
            for original, offset in entries:
                self.redirects[original] = address + offset
                self.cpu.hook_add(
                    unicorn.UC_HOOK_CODE, self.redirect, begin=original, end=original
                )
        for name in ("srand", "PadConsumeUpdateFlag"):
            entry = symbols[name]
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.library_call, begin=entry, end=entry
            )

    def redirect(self, cpu, address, size, data):
        self.source_calls[address] += 1
        cpu.reg_write(mips.UC_MIPS_REG_PC, self.redirects[address])

    def library_call(self, cpu, address, size, data):
        if address == self.symbols["srand"]:
            write(self, SEED_OBSERVATION, cpu.reg_read(mips.UC_MIPS_REG_A0))
            result = 0
        else:
            result = read(self, UPDATE_LATCH)[0]
            write(self, UPDATE_LATCH, 0)
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def call(self, address, *arguments, instruction_limit=100000):
        saved = [0x12340000 + index * 17 for index in range(len(SAVED))]
        for register, value in zip(SAVED, saved):
            self.cpu.reg_write(register, value)
        result = super().call(address, *arguments, instruction_limit=instruction_limit)
        if (
            self.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
            or self.cpu.reg_read(mips.UC_MIPS_REG_GP) != self.gp
            or [self.cpu.reg_read(register) for register in SAVED] != saved
        ):
            raise ValueError(f"frontend returning ABI differs at {address:#x}")
        return result


def check_target(target, spec):
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build" / target / "image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError(f"run the exact {target} build before frontend checks")
    symbols = {
        name: int(value, 16)
        for name, value in re.findall(
            r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
            (ROOT / "config" / f"{target}.symbols.ld").read_text(),
        )
    }
    symbols.update(RandomSeed=SEED_OBSERVATION, PadUpdateFlag=UPDATE_LATCH)
    # DiscFile is the game's VolumeFile record, with size after its sector word.
    symbols["DiscFileSize"] = symbols["DiscFile"] + 4
    sources = independent_sources(symbols, target)
    machines = [
        FrontendMachine(original, spec, symbols),
        FrontendMachine(rebuilt, spec, symbols),
        FrontendMachine(rebuilt, spec, symbols, sources),
    ]
    inputs = pad.check_inputs(machines, symbols)
    history = pad.check_history(machines, symbols)
    vibration = pad.check_vibration(machines, symbols)
    ports = pad.check_port_reads(machines, symbols)
    hashes = check_hashes(machines, symbols)
    check_packs(machines, symbols)
    check_cleanup(machines, symbols)
    for image, source in ((original, ()), (rebuilt, ()), (rebuilt, sources)):
        pad.check_lifecycle(
            (image,),
            symbols,
            factory=lambda payload: FrontendMachine(payload, spec, symbols, source),
        )
    if target == "slps_030.40":
        symbols.update(MemoryBase=0x80141000, MemoryCapacity=0x2EBFE)
        check_cases(machines, symbols)
    expected = {
        "GetPadInput",
        "UpdatePadHistory",
        "GetCommand",
        "SetCommand",
        "SetPadVibration",
        "ResetPadActuators",
        "ReadPadPorts",
        "HashFileName",
        "FindPackedFile",
        "RegisterCleanupCallback",
    }
    if not all(machines[2].source_calls[symbols[name]] for name in expected):
        raise ValueError("frontend cases did not execute their independent game C")
    print(
        f"{target}: {inputs} input, {history} history, {vibration} vibration, "
        f"{ports} port and {hashes} hash cases; pack/cleanup and seven pad "
        f"lifecycle cases pass retail/rebuilt/independent C; "
        f"{len(sources)} linked units, {len(machines[2].source_calls)} exercised entries"
        + ("; allocator cases pass" if target == "slps_030.40" else ""),
        flush=True,
    )


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in TARGETS:
        check_target(target, specs[target])


if __name__ == "__main__":
    main()
