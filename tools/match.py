#!/usr/bin/env python3
"""Compile a source span and compare its linked instructions with retail."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs

from build import PREFIX, ROOT, compile_assembly, compile_c, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--address", required=True, type=lambda value: int(value, 0))
    parser.add_argument("--size", required=True, type=lambda value: int(value, 0))
    parser.add_argument("--target", default="game.exe")
    parser.add_argument("--kind", choices=("c", "asm"), default="c")
    parser.add_argument("--gp-extern", action="append", default=[])
    parser.add_argument("--rodata-address", type=lambda value: int(value, 0))
    parser.add_argument("--rodata-size", type=lambda value: int(value, 0))
    args = parser.parse_args()
    if args.kind == "asm" and args.gp_extern:
        parser.error("gp-extern is a C compiler option, not an assembly option")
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
    if (args.rodata_address is None) != (args.rodata_size is None):
        parser.error("rodata address and size must be specified together")
    rodata_start = None
    if args.rodata_address is not None:
        rodata_start = args.rodata_address - int(spec["load"], 0) + spec["header_size"]
        if (
            rodata_start < spec["header_size"]
            or rodata_start + args.rodata_size > len(original)
            or args.rodata_size <= 0
            or args.rodata_size % 4
            or args.rodata_address % 4
            or max(start, rodata_start)
            < min(start + args.size, rodata_start + args.rodata_size)
        ):
            raise ValueError("invalid/overlapping rodata comparison span")
    work = Path(".build/match") / args.source.stem
    obj = (
        compile_assembly(args.source, work)
        if args.kind == "asm"
        else compile_c(args.source, work, args.gp_extern)
    )
    script = work.with_suffix(".ld")
    symbols = Path("config") / (args.target.replace("/", "_") + ".symbols.ld")
    script.write_text(
        f"_gp = {spec['gp']};\n"
        + (f'INCLUDE "{symbols}"\n' if symbols.exists() else "")
        + f'SECTIONS {{ .text {args.address:#x} : SUBALIGN(4) {{ "{obj}"(.text) }}\n'
        + (
            f'  .rodata {args.rodata_address:#x} : SUBALIGN(4) {{ "{obj}"(.rodata) }}\n'
            if rodata_start is not None
            else ""
        )
        + "  .unexpected : { *(.data .rodata .sdata .sbss .bss COMMON) }\n"
        + "  /DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) }\n}\n"
        + 'ASSERT(SIZEOF(.unexpected) == 0, "unowned source data/BSS")\n'
    )
    elf, binary = work.with_suffix(".elf"), work.with_suffix(".bin")
    run([PREFIX + "ld", "-EL", "--orphan-handling=error", "-T", script, "-o", elf])
    run([PREFIX + "objcopy", "-O", "binary", "-j", ".text", elf, binary])
    expected, actual = original[start : start + args.size], binary.read_bytes()
    rodata_matches = True
    if rodata_start is not None:
        rodata = work.with_suffix(".rodata.bin")
        run([PREFIX + "objcopy", "-O", "binary", "-j", ".rodata", elf, rodata])
        expected_rodata = original[rodata_start : rodata_start + args.rodata_size]
        actual_rodata = rodata.read_bytes()
        rodata_matches = expected_rodata == actual_rodata
        print(
            f"{args.kind} rodata: expected {args.rodata_size} bytes; built {len(actual_rodata)}; {'exact' if rodata_matches else 'differs'}"
        )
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
    if expected == actual and rodata_matches:
        print(f"{args.source}: exact {args.size} text bytes at {args.address:#x}")
        return 0
    print(f"{args.source}: expected {len(expected)} text bytes; compiled {len(actual)}")
    print(f"Instruction listings: {work}.{{original,compiled}}.s")
    return 1


if __name__ == "__main__":
    sys.exit(main())
