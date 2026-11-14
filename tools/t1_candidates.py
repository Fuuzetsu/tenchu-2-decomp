#!/usr/bin/env python3
"""Propose T1 C-function identities, with optional broader instruction-shape search.

The sibling checkout and its existing build are read-only. No name is adopted
automatically. The default preserves constants, field offsets, branches and
registers. Shape search also masks I-type immediates and reports their changes;
it is weaker evidence and must never be mistaken for a relocation-only identity.
"""

import argparse
from collections import defaultdict
import hashlib
import importlib
import json
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent


def instruction_shape(word):
    """T1 xbuildnames.norm: preserve registers, R/COP operations and branches."""
    opcode = word >> 26
    if opcode in (0, 1, 4, 5, 6, 7, 0x10, 0x11, 0x12):
        return word
    if opcode in (2, 3):
        return opcode << 26
    return word & 0xFFFF0000


def shape_bytes(data):
    return b"".join(
        struct.pack("<I", instruction_shape(word))
        for (word,) in struct.iter_unpack("<I", data)
    )


def shape_offsets(original, target_shape):
    needle = shape_bytes(original)
    result, position = [], 0
    while (position := target_shape.find(needle, position)) >= 0:
        if position % 4 == 0:
            result.append(position)
        position += 1
    return result


def annotate_ambiguity(proposals):
    sources = defaultdict(set)
    for proposal in proposals:
        for match in proposal["matches"]:
            sources[match["address"]].add(proposal["name"])
    for proposal in proposals:
        for match in proposal["matches"]:
            match["source_candidates"] = sorted(sources[match["address"]])
        proposal["one_to_one"] = (
            len(proposal["matches"]) == 1
            and len(sources[proposal["matches"][0]["address"]]) == 1
        )


def candidate_offsets(original, target, masks):
    words = struct.unpack("<" + "I" * (len(original) // 4), original)
    runs, start = [], 0
    for offset in range(0, len(original) + 4, 4):
        if offset == len(original) or masks.get(offset, 0):
            if offset > start:
                runs.append((offset - start, start))
            start = offset + 4
    if not runs:
        return []
    length, anchor = max(runs)
    needle = original[anchor : anchor + length]
    result, position = [], 0
    while (position := target.find(needle, position)) >= 0:
        offset = position - anchor
        position += 1
        if offset < 0 or offset % 4 or offset + len(original) > len(target):
            continue
        if all(
            not (
                (word ^ struct.unpack_from("<I", target, offset + i * 4)[0])
                & (~masks.get(i * 4, 0) & 0xFFFFFFFF)
            )
            for i, word in enumerate(words)
        ):
            result.append(offset)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "reference", type=Path, help="T1 decomp checkout with an existing exact build"
    )
    parser.add_argument(
        "--output", type=Path, default=ROOT / ".build/t1-candidates.json"
    )
    parser.add_argument(
        "--instruction-shape",
        action="store_true",
        help="also allow immediate changes; proposals require separate semantic review",
    )
    parser.add_argument("--include-sdk", action="store_true")
    args = parser.parse_args()
    reference = args.reference.resolve()
    # Imported T1 utilities remain unmodified, including their bytecode caches.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(reference / "tools"))
    shared = importlib.import_module("shared_symbols")
    original = (reference / "disks/tenchu/main.exe").read_bytes()
    rebuilt = (reference / ".shake/build/tenchu/main.exe").read_bytes()
    if original != rebuilt:
        raise ValueError("T1 build is not byte-identical to its original")
    linked = shared.ElfObject(reference / ".shake/build/tenchu/main.exe.elf")
    symbols = shared.load_source_symbols("main.exe")
    target = (ROOT / "discs/jp/game.exe").read_bytes()
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    if hashlib.sha256(target).hexdigest() != spec["sha256"]:
        raise ValueError("wrong JP GAME.EXE")
    old_gp, new_gp = 0x80097698, int(spec["gp"], 0)
    target_base = int(spec["load"], 0) - 2048
    regions = json.loads((ROOT / "config/regions.json").read_text())["game.exe"]
    text_start = int(regions["text_start"], 0) - target_base
    text_end = (
        int(regions["text_end" if args.include_sdk else "sdk_start"], 0) - target_base
    )
    window = target[text_start:text_end]
    normalized = shape_bytes(window) if args.instruction_shape else None
    proposals = []
    for path in sorted((reference / ".shake/build/main.exe").glob("*.c.o")):
        obj = shared.ElfObject(path)
        relocations = (
            obj.relocations(".rel.text")
            if any(s.name == ".rel.text" for s in obj.sections)
            else []
        )
        for function in obj.symbols:
            if not function.size or function.size < 32 or function.size % 4:
                continue
            if (
                function.section_index >= len(obj.sections)
                or obj.sections[function.section_index].name != ".text"
            ):
                continue
            address = symbols.get(function.name)
            if address is None or address < 0x80016134:
                continue
            if not args.include_sdk and address >= 0x800601D4:
                continue
            body = shared.image_span(original, address, function.size)
            if linked.bytes_at_address(address, function.size) != body:
                raise ValueError(
                    f"T1 linked ELF disagrees with its image at {function.name}"
                )
            relocs = [
                shared.Relocation(r.offset - function.value, r.type, r.symbol)
                for r in relocations
                if function.value <= r.offset < function.value + function.size
            ]
            if any(r.type not in (4, 5, 6, 7, 10) for r in relocs):
                continue
            masks = {
                r.offset: 0x3FFFFFF if r.type == 4 else 0 if r.type == 10 else 0xFFFF
                for r in relocs
            }
            matches = []
            offsets = (
                shape_offsets(body, normalized)
                if args.instruction_shape
                else candidate_offsets(body, window, masks)
            )
            for offset in offsets:
                candidate = text_start + offset
                candidate_body = target[candidate : candidate + function.size]
                unexplained = [
                    index * 4
                    for index, (old, new) in enumerate(
                        zip(
                            struct.iter_unpack("<I", body),
                            struct.iter_unpack("<I", candidate_body),
                        )
                    )
                    if (old[0] ^ new[0]) & (~masks.get(index * 4, 0) & 0xFFFFFFFF)
                ]
                try:
                    names = shared.infer_symbols(
                        body,
                        candidate_body,
                        relocs,
                        symbols,
                        old_gp,
                        new_gp,
                    )
                except ValueError:
                    if not args.instruction_shape:
                        continue
                    names = {}
                matches.append(
                    {
                        "address": hex(target_base + candidate),
                        "symbols": {n: hex(v) for n, v in names.items()},
                        "nonrelocation_changes": [
                            hex(offset) for offset in unexplained
                        ],
                    }
                )
            if matches:
                proposals.append(
                    {
                        "name": function.name,
                        "source_object": str(path.relative_to(reference)),
                        "source_address": hex(address),
                        "size": function.size,
                        "matches": matches,
                    }
                )
    revision = subprocess.check_output(
        ["git", "-C", str(reference), "rev-parse", "HEAD"], text=True
    ).strip()
    annotate_ambiguity(proposals)
    report = {
        "reference_revision": revision,
        "target_sha256": spec["sha256"],
        "comparison": "instruction-shape"
        if args.instruction_shape
        else "relocation-only",
        "candidates": proposals,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    unique = [p for p in proposals if p["one_to_one"]]
    print(
        f"{len(proposals)} T1 functions have candidates; {len(unique)} one-to-one proposals "
        f"({sum(p['size'] for p in unique)} bytes)"
    )
    print(
        f"Proposals only, pending caller/data review and T2 compilation: {args.output}"
    )


if __name__ == "__main__":
    main()
