#!/usr/bin/env python3
"""Compile a source span and compare its linked code or data with retail."""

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
    parser.add_argument(
        "--section", choices=("text", "rodata", "sdata", "data"), default="text"
    )
    parser.add_argument("--gp-extern", action="append", default=[])
    parser.add_argument("--rodata-address", type=lambda value: int(value, 0))
    parser.add_argument("--rodata-size", type=lambda value: int(value, 0))
    parser.add_argument("--sdata-address", type=lambda value: int(value, 0))
    parser.add_argument("--sdata-size", type=lambda value: int(value, 0))
    parser.add_argument("--data-address", type=lambda value: int(value, 0))
    parser.add_argument("--data-size", type=lambda value: int(value, 0))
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
        or (args.section == "text" and (args.size % 4 or args.address % 4))
    ):
        raise ValueError("invalid comparison span in executable payload")
    data_sections = []
    spans = [(start, start + args.size)]
    for section in ("rodata", "sdata", "data"):
        address = getattr(args, section + "_address")
        size = getattr(args, section + "_size")
        if (address is None) != (size is None):
            parser.error(f"{section} address and size must be specified together")
        if address is None:
            continue
        if section == args.section:
            parser.error("primary section cannot also have a secondary span")
        data_start = address - int(spec["load"], 0) + spec["header_size"]
        if (
            data_start < spec["header_size"]
            or data_start + size > len(original)
            or size <= 0
            or any(
                max(data_start, first) < min(data_start + size, last)
                for first, last in spans
            )
        ):
            raise ValueError(f"invalid/overlapping {section} comparison span")
        spans.append((data_start, data_start + size))
        data_sections.append((section, address, size, data_start))
    work = Path(".build/match") / args.source.stem
    obj = (
        compile_assembly(args.source, work)
        if args.kind == "asm"
        else compile_c(
            args.source,
            work,
            args.gp_extern,
            small_data_limit=spec.get("small_data_limit", 8),
        )
    )
    script = work.with_suffix(".ld")
    symbols = Path("config") / (args.target.replace("/", "_") + ".symbols.ld")
    script.write_text(
        f"_gp = {spec['gp']};\n"
        + (f'INCLUDE "{symbols}"\n' if symbols.exists() else "")
        + f'SECTIONS {{ .{args.section} {args.address:#x} : SUBALIGN({4 if args.section == "text" else 1}) {{ "{obj}"(.{args.section}) }}\n'
        + "".join(
            f'  .{section} {address:#x} : SUBALIGN(1) {{ "{obj}"(.{section}) }}\n'
            for section, address, _, _ in data_sections
        )
        + "  .unexpected : { *(.text .data .rodata .sdata .sbss .bss COMMON) }\n"
        + "  .rel.dyn : { *(.rel.dyn) }\n"
        + "  /DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) }\n}\n"
        + 'ASSERT(SIZEOF(.unexpected) == 0, "unowned source data/BSS")\n'
        + 'ASSERT(SIZEOF(.rel.dyn) == 0, "unresolved dynamic relocations")\n'
    )
    elf, binary = work.with_suffix(".elf"), work.with_suffix(".bin")
    run([PREFIX + "ld", "-EL", "--orphan-handling=error", "-T", script, "-o", elf])
    run([PREFIX + "objcopy", "-O", "binary", "-j", "." + args.section, elf, binary])
    expected, actual = original[start : start + args.size], binary.read_bytes()
    data_matches = True
    for section, _, size, data_start in data_sections:
        section_file = work.with_suffix(f".{section}.bin")
        run(
            [PREFIX + "objcopy", "-O", "binary", "-j", "." + section, elf, section_file]
        )
        expected_data = original[data_start : data_start + size]
        actual_data = section_file.read_bytes()
        matches = expected_data == actual_data
        data_matches &= matches
        print(
            f"{args.kind} {section}: expected {size} bytes; built {len(actual_data)}; {'exact' if matches else 'differs'}"
        )
    if args.section != "text":
        matches = expected == actual and data_matches
        print(
            f"{args.source}: expected {args.size} {args.section} bytes; built {len(actual)}; {'exact' if matches else 'differs'}"
        )
        return 0 if matches else 1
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
    if expected == actual and data_matches:
        print(f"{args.source}: exact {args.size} text bytes at {args.address:#x}")
        return 0
    print(f"{args.source}: expected {len(expected)} text bytes; compiled {len(actual)}")
    print(f"Instruction listings: {work}.{{original,compiled}}.s")
    return 1


if __name__ == "__main__":
    sys.exit(main())
