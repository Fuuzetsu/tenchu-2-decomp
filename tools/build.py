#!/usr/bin/env python3
"""Build fixed-address matching images; raw spans never count as recovered C."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
PREFIX = "mipsel-unknown-linux-gnu-"
ASFLAGS = [
    "-EL",
    "-Iinclude",
    "-march=r3000",
    "-mtune=r3000",
    "-no-pad-sections",
    "-O1",
    "-G0",
]
CCFLAGS = [
    "-mcpu=3000",
    "-quiet",
    "-fno-builtin",
    "-G8",
    "-O2",
    "-funsigned-char",
    "-fpeephole",
    "-ffunction-cse",
    "-fpcc-struct-return",
    "-fcommon",
    "-fverbose-asm",
    "-fgnu-linker",
    "-mgas",
    "-msoft-float",
]
CPPFLAGS = [
    "-Iinclude",
    "-undef",
    "-nostdinc",
    "-Wall",
    "-Werror",
    "-std=gnu90",
    "-D__GNUC__=2",
    "-D__OPTIMIZE__",
    "-D__mips__",
    "-D_MIPSEL",
    "-D_PSYQ",
]


def run(args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, **kwargs)


def compile_c(source, work, gp_externs=()):
    work.parent.mkdir(parents=True, exist_ok=True)
    preprocessed = work.with_suffix(".i")
    compiler_asm = work.with_suffix(".cc1.s")
    assembly = work.with_suffix(".s")
    obj = work.with_suffix(".o")
    run(["cpp", *CPPFLAGS, source, "-o", preprocessed])
    with preprocessed.open("rb") as stdin, compiler_asm.open("wb") as stdout:
        run(["cc1-281", *CCFLAGS], stdin=stdin, stdout=stdout)
    with compiler_asm.open("rb") as stdin, assembly.open("wb") as stdout:
        options = [option for name in gp_externs for option in ("--gp-extern", name)]
        run(
            ["maspsx", "--aspsx-version=2.77", "-G8", *options],
            stdin=stdin,
            stdout=stdout,
        )
    run([PREFIX + "as", *ASFLAGS, "-o", obj, assembly])
    return obj


def units_for(target, spec):
    path = Path("config/units.json")
    units = json.loads(path.read_text()).get(target, []) if path.exists() else []
    cursor = spec["header_size"]
    sources = set()
    for unit in units:
        start = int(unit["start"], 0)
        if start < cursor or start % 4 or unit["size"] <= 0 or unit["size"] % 4:
            raise ValueError(f"invalid/overlapping source span: {unit}")
        if unit["source"] in sources:
            raise ValueError("duplicate source unit")
        sources.add(unit["source"])
        cursor = start + unit["size"]
        if cursor > spec["size"]:
            raise ValueError("source span exceeds image")
    return units


def build(target, spec):
    original = Path(spec["path"])
    data = original.read_bytes()
    if len(data) != spec["size"] or hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError(f"unsupported or modified input: {original}")
    units = units_for(target, spec)
    work = Path(".build") / target
    work.mkdir(parents=True, exist_ok=True)
    base = int(spec.get("load", "0"), 0) - spec["header_size"]
    raw_lines = [".set noreorder"]
    inputs = [work / "raw.o"]
    sections, assertions = [], []
    cursor, raw_count = 0, 0

    def raw(start, size):
        nonlocal raw_count
        if not size:
            return
        section = f".raw{raw_count}"
        raw_lines.extend(
            [
                f'.section {section}, "a", @progbits',
                f'.incbin "{original}", {start}, {size}',
            ]
        )
        sections.append(f'    "{inputs[0]}"({section})')
        raw_count += 1

    for index, unit in enumerate(units):
        start = int(unit["start"], 0)
        raw(cursor, start - cursor)
        obj = compile_c(
            unit["source"], work / f"unit{index}", unit.get("gp_externs", [])
        )
        inputs.append(obj)
        sections.extend(
            [
                f"    __unit{index}_start = .;",
                f'    "{obj}"(.text)',
                f"    __unit{index}_end = .;",
            ]
        )
        assertions.extend(
            [
                f'ASSERT(__unit{index}_start == {base + start:#x}, "{unit["source"]}: shifted start")',
                f'ASSERT(__unit{index}_end - __unit{index}_start == {unit["size"]}, "{unit["source"]}: wrong text size")',
            ]
        )
        cursor = start + unit["size"]
    raw(cursor, len(data) - cursor)
    assembly = work / "raw.s"
    assembly.write_text("\n".join(raw_lines) + "\n")
    run([PREFIX + "as", *ASFLAGS, "-o", inputs[0], assembly])
    symbols = Path("config") / (target.replace("/", "_") + ".symbols.ld")
    linker = work / "image.ld"
    linker.write_text(
        "OUTPUT_ARCH(mips)\n"
        + f"_gp = {spec.get('gp', '0')};\n"
        + (f'INCLUDE "{symbols}"\n' if symbols.exists() else "")
        + "\n".join(f'INPUT("{obj}")' for obj in inputs)
        + f"\nSECTIONS {{\n  .image {base:#x} : SUBALIGN(4) {{\n"
        + "\n".join(sections)
        + "\n  }\n  .unexpected : { *(.text .data .rodata .sdata .sbss .bss COMMON) }\n"
        + "  /DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) }\n}\n"
        + f'ASSERT(SIZEOF(.image) == {len(data)}, "wrong image size")\n'
        + 'ASSERT(SIZEOF(.unexpected) == 0, "unowned source data/BSS; declare ownership before linking")\n'
        + "\n".join(assertions)
        + "\n"
    )
    elf, output = work / "image.elf", work / "image.bin"
    run(
        [
            PREFIX + "ld",
            "-EL",
            "--orphan-handling=error",
            "-T",
            linker,
            "-Map",
            work / "image.map",
            "-o",
            elf,
        ]
    )
    run([PREFIX + "objcopy", "-O", "binary", elf, output])
    rebuilt = output.read_bytes()
    if rebuilt != data:
        mismatches = [i for i, (a, b) in enumerate(zip(data, rebuilt)) if a != b]
        first = mismatches[0] if mismatches else min(len(data), len(rebuilt))
        raise ValueError(
            f"{target}: byte mismatch at file {first:#x}; {len(mismatches)} differing bytes"
        )
    c_bytes = sum(unit["size"] for unit in units)
    print(
        f"{target:22} exact {len(data):7} bytes; C text {c_bytes:6} bytes / {len(units)} units",
        flush=True,
    )
    return {
        "target": target,
        "sha256": hashlib.sha256(rebuilt).hexdigest(),
        "c_text_bytes": c_bytes,
        "c_units": len(units),
    }


def main():
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        nargs="?",
        default="check",
        help="check, check-all, test or check-TARGET",
    )
    args = parser.parse_args()
    if args.command == "test":
        run([sys.executable, "-m", "unittest", "discover", "-s", "tools/tests", "-v"])
        run(["ruff", "check", "tools"])
        run(["ruff", "format", "--check", "tools"])
        return
    images = json.loads(Path("config/images.json").read_text())
    if args.command == "check-all":
        targets = ["game.exe"] + [name for name in images if name != "game.exe"]
    elif args.command == "check":
        targets = ["game.exe"]
    elif args.command.startswith("check-") and args.command[6:] in images:
        targets = [args.command[6:]]
    else:
        parser.error(f"unknown command: {args.command}")
    results = [build(target, images[target]) for target in targets]
    Path(".build/verification.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"build: {error}")
