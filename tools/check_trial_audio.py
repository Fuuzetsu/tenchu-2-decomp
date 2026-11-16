#!/usr/bin/env python3
"""Check trial sound and XA with the existing main audio ownership fixtures.

Actual allocator, formatting, sine and CD-position arithmetic execute. File
contents, SPU/device operations, cleanup and VSync registration are supplied;
these checks do not establish audible playback or ordinary play.
"""

import hashlib
import json

import unicorn
from unicorn import mips_const as mips

import check_audio as audio
import check_audio_bank as bank
from check_actor_setup import read
from check_geometry import ROOT, signed
from check_trial_engine import TrialMachine, bindings, independent_sources
import check_xa as xa


class SoundMachine(TrialMachine):
    def __init__(self, image, symbols, gp, sources=()):
        super().__init__(image, symbols, gp, sources)
        self.events = []
        self.sounds = []
        self.reply = 0
        for name in ("SsUtKeyOnV", "SsUtAllKeyOff"):
            at = symbols[name]
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.boundary, begin=at, end=at)

    def boundary(self, cpu, address, size, data):
        count = 4 if address == self.symbols["SsUtKeyOnV"] else 1
        args = tuple(
            signed(cpu.reg_read(mips.UC_MIPS_REG_A0 + i)) for i in range(count)
        )
        if count == 4:
            args += read(self, cpu.reg_read(mips.UC_MIPS_REG_SP) + 16, "<4i")
            self.sounds.append(args)
        self.events.append((address, *args))
        cpu.reg_write(mips.UC_MIPS_REG_V0, self.reply & 0xFFFFFFFF)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def check():
    spec = json.loads((ROOT / "config/images.json").read_text())["trial.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/trial.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact TRIAL.EXE build before audio checks")
    symbols = bindings()
    symbols.update(
        MemoryBase=0x800DB000,
        OldSoundBuffer=0x800DB008,
        SoundFileBuffer=0x800DB110,
        SavedMonoSound=0x8001000A,
        SavedMusicVolume=0x8001000B,
        SavedSoundEffectVolume=0x8001000C,
        bank_directory="trial",
        reverb_depths={},
    )
    gp = int(spec["gp"], 0)
    sources = independent_sources(symbols)
    images = ((original, ()), (rebuilt, ()), (rebuilt, sources))
    sounds = [SoundMachine(image, symbols, gp, code) for image, code in images]
    banks = [
        bank.BankMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    streams = [
        xa.XaMachine(image, symbols=symbols, gp=gp, sources=code)
        for image, code in images
    ]
    total = 0
    for label, cases, machines in (
        ("sound cooldown/panning", audio.check_play, sounds),
        ("volume/reverb", bank.check_controls, banks),
        ("audio setup/shutdown", bank.check_setup, banks),
        ("bank loading", bank.check_loading, banks),
        ("bank callback mutations", bank.check_callbacks, banks),
        ("bank carried lifetime", bank.check_lifecycle, banks),
        ("XA volume/archive", xa.check_archive, streams),
        ("XA track selection", xa.check_play, streams),
        ("XA seek/retry/update", xa.check_updates, streams),
        ("XA callback mutations", xa.check_callbacks, streams),
        ("XA carried playback", xa.check_lifecycle, streams),
        ("XA decoded signal", xa.check_signal_level, streams),
    ):
        count = cases(machines, symbols)
        print(
            f"Trial {label}: {count} retail/rebuilt/independent C cases pass",
            flush=True,
        )
        total += count
    print(f"Trial audio: {total} owned cases pass", flush=True)


if __name__ == "__main__":
    check()
