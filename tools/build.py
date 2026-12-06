#!/usr/bin/env python3
"""Build fixed-address matching images; raw spans never count as recovered C."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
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


def original_object_profile(source):
    """Select only a recorded complete original object, never a function flag."""
    path = Path(source)
    if not path.is_absolute():
        path = ROOT / path
    try:
        relative = str(path.resolve().relative_to(ROOT))
    except ValueError:
        return None
    profiles = json.loads((ROOT / "config/compiler_profiles.json").read_text())
    profile = profiles.get(relative)
    if profile and profile["compiler"] not in ("cc1-281", "cc1-272"):
        raise ValueError("unsupported original-object compiler")
    return profile


def run(args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, **kwargs)


def compile_c(source, work, gp_externs=(), *, small_data_limit=8):
    if type(small_data_limit) is not int or small_data_limit not in (0, 8):
        raise ValueError("unsupported image small-data limit")
    if small_data_limit == 0 and gp_externs:
        raise ValueError("GP externs conflict with an image's zero small-data limit")
    profile = original_object_profile(source)
    compiler = profile["compiler"] if profile else "cc1-281"
    work.parent.mkdir(parents=True, exist_ok=True)
    preprocessed = work.with_suffix(".i")
    compiler_asm = work.with_suffix(".cc1.s")
    assembly = work.with_suffix(".s")
    obj = work.with_suffix(".o")
    run(["cpp", *CPPFLAGS, source, "-o", preprocessed])
    with preprocessed.open("rb") as stdin, compiler_asm.open("wb") as stdout:
        flags = [f"-G{small_data_limit}" if flag == "-G8" else flag for flag in CCFLAGS]
        run([compiler, *flags], stdin=stdin, stdout=stdout)
    with compiler_asm.open("rb") as stdin, assembly.open("wb") as stdout:
        options = [option for name in gp_externs for option in ("--gp-extern", name)]
        run(
            [
                "maspsx",
                "--aspsx-version=2.77",
                "--expand-div",
                f"-G{small_data_limit}",
                *options,
            ],
            stdin=stdin,
            stdout=stdout,
        )
    run([PREFIX + "as", *ASFLAGS, "-o", obj, assembly])
    return obj


def compile_assembly(source, work):
    """Assemble reviewed assembly source without compiler transformations."""
    work.parent.mkdir(parents=True, exist_ok=True)
    obj = work.with_suffix(".o")
    run([PREFIX + "as", *ASFLAGS, "-o", obj, source])
    return obj


def source_kind(unit):
    kind = unit.get("kind", "c")
    if kind not in ("c", "asm"):
        raise ValueError(f"unknown source kind: {kind}")
    if kind == "asm" and unit.get("gp_externs"):
        raise ValueError("gp_externs is a C compiler option, not an assembly option")
    return kind


def source_coverage(units):
    coverage = {
        f"{kind}_{metric}": 0
        for kind in ("c", "asm")
        for metric in (
            "text_bytes",
            "units",
            "rodata_bytes",
            "sdata_bytes",
            "data_bytes",
            "data_units",
            "bss_bytes",
            "bss_units",
        )
    }
    for unit in units:
        kind = source_kind(unit)
        coverage[f"{kind}_text_bytes"] += unit.get("size", 0)
        if "size" in unit:
            coverage[f"{kind}_units"] += 1
        elif any(section in unit for section in ("rodata", "sdata", "data")):
            coverage[f"{kind}_data_units"] += 1
        coverage[f"{kind}_rodata_bytes"] += unit.get("rodata", {}).get("size", 0)
        coverage[f"{kind}_sdata_bytes"] += unit.get("sdata", {}).get("size", 0)
        coverage[f"{kind}_data_bytes"] += unit.get("data", {}).get("size", 0)
        coverage[f"{kind}_bss_bytes"] += unit.get("bss", {}).get("size", 0)
        coverage[f"{kind}_bss_units"] += int("bss" in unit)
    return coverage


def compile_fixture(
    source,
    address,
    gp_externs=(),
    rodata_address=None,
    sdata_address=None,
    *,
    target="game.exe",
    data_address=None,
    kind="c",
):
    """Link standalone source into a bounded fixture RAM reservation."""
    kind = source_kind({"kind": kind, "gp_externs": gp_externs})
    data_sections = [
        (name, at)
        for name, at in (
            ("rodata", rodata_address),
            ("sdata", sdata_address),
            ("data", data_address),
        )
        if at is not None
    ]
    for name, at in data_sections:
        if not address <= at < address + 0x10000:
            raise ValueError(f"draft {name} is outside fixture RAM reservation")
    work = ROOT / ".build/fixtures" / source.stem
    spec = json.loads((ROOT / "config/images.json").read_text())[target]
    obj = (
        compile_assembly(source, work)
        if kind == "asm"
        else compile_c(
            source, work, gp_externs, small_data_limit=spec.get("small_data_limit", 8)
        )
    )
    symbols = ROOT / "config" / (target.replace("/", "_") + ".symbols.ld")
    script = work.with_suffix(".ld")
    script.write_text(
        f"_gp = {spec['gp']};\n"
        f'INCLUDE "{symbols}"\n'
        f'SECTIONS {{ .text {address:#x} : SUBALIGN(4) {{ "{obj}"(.text) }}\n'
        + "".join(
            f' .{name} {at:#x} : SUBALIGN(4) {{ "{obj}"(.{name}) }}\n'
            for name, at in data_sections
        )
        + " .unexpected : { *(.data .rodata .sdata .sbss .bss COMMON) }\n"
        " .rel.dyn : { *(.rel.dyn) }\n"
        " /DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) }\n}\n"
        'ASSERT(SIZEOF(.unexpected) == 0, "unowned draft data/BSS")\n'
        'ASSERT(SIZEOF(.rel.dyn) == 0, "unresolved dynamic relocations")\n'
    )
    elf, binary = work.with_suffix(".elf"), work.with_suffix(".bin")
    run([PREFIX + "ld", "-EL", "--orphan-handling=error", "-T", script, "-o", elf])
    sections = ["-j", ".text"]
    for name, _ in data_sections:
        sections += ["-j", "." + name]
    run([PREFIX + "objcopy", "-O", "binary", *sections, elf, binary])
    code = binary.read_bytes()
    if len(code) > 0x10000:
        raise ValueError("draft exceeds fixture RAM reservation")
    return code


def owned_bss(units, spec):
    """Validate uninitialized storage against the original startup clear range.

    Overlap with the file's zero-filled tail requires an exact annotation. The
    builder preserves those bytes independently of the source's BSS reservation.
    """
    spans = []
    for index, unit in enumerate(units):
        if "bss" not in unit:
            continue
        if "bss" not in spec:
            raise ValueError("BSS ownership requires a reviewed startup clear range")
        bounds, span = spec["bss"], unit["bss"]
        first, last = int(bounds["start"], 0), int(bounds["end"], 0)
        address, size = int(span["address"], 0), span["size"]
        payload_end = int(spec["load"], 0) - spec["header_size"] + spec["size"]
        symbol = span.get("symbol", "")
        if (
            first % 4
            or last % 4
            or first >= last
            or address % 4
            or type(size) is not int
            or size <= 0
            or address < max(first, int(spec["load"], 0))
            or address + size > last
            or not isinstance(symbol, str)
            or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", symbol)
        ):
            raise ValueError(f"invalid BSS span: {unit['source']}")
        overlap = min(size, max(0, payload_end - address))
        file_zero_size = span.get("file_zero_size", 0)
        if (
            type(file_zero_size) is not int
            or file_zero_size != overlap
            or ("file_zero_size" in span and file_zero_size <= 0)
        ):
            raise ValueError(f"invalid file-zero BSS overlap: {unit['source']}")
        spans.append((index, address, size))
    spans.sort(key=lambda span: span[1])
    for previous, current in zip(spans, spans[1:]):
        if current[1] < previous[1] + previous[2]:
            raise ValueError("overlapping BSS spans")
    return spans


def require_bss_symbol(obj, symbol):
    """An absolute linker fallback is not a source definition of storage."""
    output = run([PREFIX + "nm", "-P", obj], stdout=subprocess.PIPE, text=True).stdout
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[0] == symbol and fields[1] in ("B", "S", "C"):
            return
    raise ValueError(f"{obj}: missing source-owned BSS symbol {symbol}")


def owned_spans(units, spec):
    """Validate all source sections together, including data preceding its code."""
    spans = []
    sources = set()
    for index, unit in enumerate(units):
        source_kind(unit)
        profile = original_object_profile(unit["source"])
        if profile and (
            source_kind(unit) != "c"
            or unit.get("size") != profile["text_size"]
            or unit.get("functions") != profile["functions"]
            or any(
                unit.get(section, {}).get("size", 0) != profile[section + "_size"]
                for section in ("rodata", "sdata", "data")
                if section + "_size" in profile
            )
        ):
            raise ValueError("compiler profile must own the complete original object")
        if unit["source"] in sources:
            raise ValueError("duplicate source unit")
        sources.add(unit["source"])
        if ("start" in unit) != ("size" in unit):
            raise ValueError("text start and size must be specified together")
        sections = [(".text", unit)] if "start" in unit else []
        if not sections and unit.get("functions"):
            raise ValueError("data-only source cannot claim functions")
        sections += [
            ("." + name, unit[name])
            for name in ("rodata", "sdata", "data")
            if name in unit
        ]
        if not sections and "bss" not in unit:
            raise ValueError("source must own at least one section")
        for section, span in sections:
            start, size = int(span["start"], 0), span["size"]
            if (
                start < spec["header_size"]
                or size <= 0
                or (section == ".text" and (start % 4 or size % 4))
            ):
                raise ValueError(f"invalid source span: {unit['source']} {section}")
            if start + size > spec["size"]:
                raise ValueError("source span exceeds image")
            spans.append((index, section, start, size))
    spans.sort(key=lambda span: span[2])
    cursor = spec["header_size"]
    for index, section, start, size in spans:
        if start < cursor:
            raise ValueError(
                f"overlapping source span: {units[index]['source']} {section}"
            )
        cursor = start + size
    file_bss = [
        address
        for index, address, _ in owned_bss(units, spec)
        if "file_zero_size" in units[index]["bss"]
    ]
    if file_bss:
        base = int(spec["load"], 0) - spec["header_size"]
        if any(base + start + size > file_bss[0] for _, _, start, size in spans):
            raise ValueError("source span overlaps the file-backed BSS tail")
    return spans


def build(target, spec):
    original = Path(spec["path"])
    data = original.read_bytes()
    if len(data) != spec["size"] or hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError(f"unsupported or modified input: {original}")
    manifest = Path("config/units.json")
    units = (
        json.loads(manifest.read_text()).get(target, []) if manifest.exists() else []
    )
    spans = owned_spans(units, spec)
    bss_spans = owned_bss(units, spec)
    base = int(spec.get("load", "0"), 0) - spec["header_size"]
    file_bss = [
        (index, address, size)
        for index, address, size in bss_spans
        if "file_zero_size" in units[index]["bss"]
    ]
    image_size = file_bss[0][1] - base if file_bss else len(data)
    if any(data[image_size:]):
        raise ValueError("file-backed BSS tail contains nonzero bytes")
    work = Path(".build") / target
    work.mkdir(parents=True, exist_ok=True)
    raw_lines = [".set noreorder"]
    inputs = [work / "raw.o"]
    sections, assertions = [], []
    cursor, raw_count = 0, 0

    def raw(start, size):
        nonlocal raw_count
        if not size:
            return []
        section = f".raw{raw_count}"
        raw_lines.extend(
            [
                f'.section {section}, "a", @progbits',
                f'.incbin "{original}", {start}, {size}',
            ]
        )
        raw_count += 1
        return [f'    "{inputs[0]}"({section})']

    for index, unit in enumerate(units):
        if source_kind(unit) == "asm":
            obj = compile_assembly(unit["source"], work / f"unit{index}")
        else:
            obj = compile_c(
                unit["source"],
                work / f"unit{index}",
                unit.get("gp_externs", []),
                small_data_limit=spec.get("small_data_limit", 8),
            )
        inputs.append(obj)
    for index, section, start, size in spans:
        unit, obj = units[index], inputs[index + 1]
        sections.extend(raw(cursor, start - cursor))
        label = f"__unit{index}_{section[1:]}"
        sections.extend(
            [
                f"    {label}_start = .;",
                f'    "{obj}"({section})',
                f"    {label}_end = .;",
            ]
        )
        assertions.extend(
            [
                f'ASSERT({label}_start == {base + start:#x}, "{unit["source"]} {section}: shifted start")',
                f'ASSERT({label}_end - {label}_start == {size}, "{unit["source"]} {section}: wrong section size")',
            ]
        )
        cursor = start + size
    sections.extend(raw(cursor, image_size - cursor))
    reservations, file_storage = [], []
    for index, address, size in bss_spans:
        unit, obj = units[index], inputs[index + 1]
        require_bss_symbol(obj, unit["bss"]["symbol"])
        label = f"__unit{index}_bss"
        storage = [
            f"    {label}_start = .;",
            f'    "{obj}"(.bss .sbss COMMON)',
            f"    {label}_end = .;",
        ]
        if "file_zero_size" in unit["bss"]:
            file_storage.append(f"    . = {address - base - image_size:#x};")
            file_storage.extend(storage)
        else:
            reservations.extend(
                [
                    f"  .unit{index}_bss {address:#x} (NOLOAD) : SUBALIGN(1) {{",
                    *storage,
                    "  }",
                ]
            )
        assertions.extend(
            [
                f'ASSERT({label}_start == {address:#x}, "{unit["source"]}: shifted BSS start")',
                f'ASSERT({label}_end - {label}_start == {size}, "{unit["source"]}: wrong BSS size")',
                f'ASSERT({unit["bss"]["symbol"]} == {address:#x}, "{unit["source"]}: shifted BSS symbol")',
            ]
        )
    if file_storage:
        # These two views share a VMA intentionally: original file zeros and
        # ordinary uninitialized C storage, which may extend beyond the file.
        reservations[:0] = [
            f"  OVERLAY {base + image_size:#x} : AT({base + image_size:#x}) SUBALIGN(1) {{",
            "    .file_bss_zeroes {",
            *raw(image_size, len(data) - image_size),
            "    }",
            "    .file_bss_storage {",
            *file_storage,
            "    }",
            "  }",
        ]
        assertions.append(
            f'ASSERT(SIZEOF(.file_bss_zeroes) == {len(data) - image_size}, "wrong file-zero tail size")'
        )
    assembly = work / "raw.s"
    assembly.write_text("\n".join(raw_lines) + "\n")
    run([PREFIX + "as", *ASFLAGS, "-o", inputs[0], assembly])
    symbols = Path("config") / (target.replace("/", "_") + ".symbols.ld")
    linker = work / "image.ld"
    # Data and raw gaps can start between words; only instructions require words.
    linker.write_text(
        "OUTPUT_ARCH(mips)\n"
        + f"_gp = {spec.get('gp', '0')};\n"
        + (f'INCLUDE "{symbols}"\n' if symbols.exists() else "")
        + "\n".join(f'INPUT("{obj}")' for obj in inputs)
        + f"\nSECTIONS {{\n  .image {base:#x} : SUBALIGN(1) {{\n"
        + "\n".join(sections)
        + "\n  }\n"
        + "\n".join(reservations)
        + "\n  .unexpected : { *(.text .data .rodata .sdata .sbss .bss COMMON) }\n"
        + "  .rel.dyn : { *(.rel.dyn) }\n"
        + "  /DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) }\n}\n"
        + f'ASSERT(SIZEOF(.image) == {image_size}, "wrong image size")\n'
        + 'ASSERT(SIZEOF(.unexpected) == 0, "unowned source data/BSS; declare ownership before linking")\n'
        + 'ASSERT(SIZEOF(.rel.dyn) == 0, "unresolved dynamic relocations")\n'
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
    coverage = source_coverage(units)
    summary = f"{target:22} exact {len(data):7} bytes"
    for kind, label in (("c", "C"), ("asm", "reviewed asm")):
        if kind == "c" or coverage[f"{kind}_units"] or coverage[f"{kind}_data_units"]:
            summary += (
                f"; {label} text {coverage[f'{kind}_text_bytes']:6} bytes"
                f" / {coverage[f'{kind}_units']} units"
            )
            if coverage[f"{kind}_rodata_bytes"]:
                summary += f"; {label} rodata {coverage[f'{kind}_rodata_bytes']} bytes"
            if coverage[f"{kind}_sdata_bytes"]:
                summary += f"; {label} sdata {coverage[f'{kind}_sdata_bytes']} bytes"
            if coverage[f"{kind}_data_bytes"]:
                summary += f"; {label} data {coverage[f'{kind}_data_bytes']} bytes"
            if coverage[f"{kind}_data_units"]:
                summary += f" / {coverage[f'{kind}_data_units']} data-only units"
            if coverage[f"{kind}_bss_bytes"]:
                summary += (
                    f"; {label} BSS {coverage[f'{kind}_bss_bytes']} bytes"
                    f" / {coverage[f'{kind}_bss_units']} units"
                )
    print(
        summary,
        flush=True,
    )
    return {
        "target": target,
        "sha256": hashlib.sha256(rebuilt).hexdigest(),
        **coverage,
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
