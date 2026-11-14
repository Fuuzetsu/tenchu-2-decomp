#!/usr/bin/env python3
"""Generate local PS1 disassembly and function candidates from verified inputs."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", default="game.exe")
    args = parser.parse_args()
    images = json.loads((ROOT / "config/images.json").read_text())
    regions = json.loads((ROOT / "config/regions.json").read_text())
    spec, region = images[args.target], regions[args.target]
    original = ROOT / spec["path"]
    if hashlib.sha256(original.read_bytes()).hexdigest() != spec["sha256"]:
        raise ValueError("input revision differs")
    start, end = int(region["text_start"], 0), int(region["text_end"], 0)
    base = int(spec["load"], 0) - spec["header_size"]
    work = ROOT / ".build/disasm" / args.target
    work.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "spimdisasm",
            "singleFileDisasm",
            str(original),
            str(work / "whole"),
            "--start",
            hex(start - base),
            "--end",
            hex(end - base),
            "--vram",
            hex(start),
            "--endian",
            "little",
            "--compiler",
            "PSYQ",
            "--arch-level",
            "MIPS1",
            "--instr-category",
            "r3000gte",
            "--gp",
            spec["gp"],
            "--no-libultra-syms",
            "--no-hardware-regs",
            "--no-default-banned",
            "--quiet",
            "--function-info",
            str(work / "functions.csv"),
            "--split-functions",
            str(work / "functions"),
            "--save-context",
            str(work / "context.csv"),
        ],
        check=True,
    )
    print(f"Disassembly and candidate boundaries: {work}")
    print(
        "Automatic function splits require review; they are not a completion denominator."
    )


if __name__ == "__main__":
    main()
