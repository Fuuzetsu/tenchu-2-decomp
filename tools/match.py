#!/usr/bin/env python3
"""Compile a source span and compare its linked instructions with retail."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs

from build import PREFIX, ROOT, compile_c, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--address", required=True, type=lambda value: int(value, 0))
    parser.add_argument("--size", required=True, type=lambda value: int(value, 0))
    parser.add_argument("--target", default="game.exe")
    parser.add_argument("--gp-extern", action="append", default=[])
    args = parser.parse_args()
    os.chdir(ROOT)
    spec = json.loads(Path("config/images.json").read_text())[args.target]
    original = Path(spec["path"]).read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"]:
        raise ValueError("wrong input revision")
    start = args.address - int(spec["load"], 0) + spec["header_size"]
    if (
        start < spec["header_size"]
        or start + args.size > len(original)
        or args.size <= 0
        or args.size % 4
        or args.address % 4
    ):
        raise ValueError("comparison span outside executable text")
    work = Path(".build/match") / args.source.stem
    obj = compile_c(args.source, work, args.gp_extern)
    script = work.with_suffix(".ld")
    symbols = Path("config") / (args.target.replace("/", "_") + ".symbols.ld")
    script.write_text(
        f"_gp = {spec['gp']};\n"
        + (f'INCLUDE "{symbols}"\n' if symbols.exists() else "")
        + f'SECTIONS {{ .text {args.address:#x} : SUBALIGN(4) {{ "{obj}"(.text) }}\n'
        + "  .unexpected : { *(.data .rodata .sdata .sbss .bss COMMON) }\n"
        + "  /DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) }\n}\n"
        + 'ASSERT(SIZEOF(.unexpected) == 0, "unowned source data/BSS")\n'
    )
    elf, binary = work.with_suffix(".elf"), work.with_suffix(".bin")
    run([PREFIX + "ld", "-EL", "--orphan-handling=error", "-T", script, "-o", elf])
    run([PREFIX + "objcopy", "-O", "binary", "-j", ".text", elf, binary])
    expected, actual = original[start : start + args.size], binary.read_bytes()
    if expected == actual:
        print(f"{args.source}: exact {args.size} bytes at {args.address:#x}")
        return 0
    print(f"{args.source}: expected {len(expected)} bytes; compiled {len(actual)}")
    disassembler = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)

    def instructions(data):
        result = []
        for offset in range(0, len(data), 4):
            code = data[offset : offset + 4]
            decoded = list(disassembler.disasm(code, args.address + offset, count=1))
            text = (
                f"{decoded[0].mnemonic} {decoded[0].op_str}" if decoded else code.hex()
            )
            result.append(f"{args.address + offset:08x}: {text}")
        return result

    for kind, data in [("original", expected), ("compiled", actual)]:
        work.with_suffix(f".{kind}.s").write_text("\n".join(instructions(data)) + "\n")
    print(f"Instruction listings: {work}.{{original,compiled}}.s")
    return 1


if __name__ == "__main__":
    sys.exit(main())
