#!/usr/bin/env python3
"""Rank provisional T2 functions against exact T1 C using weaker sequence evidence.

Mnemonic four-grams follow the T1 findsimilar tool. Sequence comparison permits
insertions and register/constant differences; shared named callees are reported
separately. Scores are resemblance measures, never identities or confidence.
"""

import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
import struct

from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs

from inventory import ROOT, direct_calls
from t1_reference import load_reference


def tokens(data, address=0):
    decoder = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    result = []
    for offset in range(0, len(data), 4):
        word = struct.unpack_from("<I", data, offset)[0]
        # Preserve the whole GTE operation; mnemonics alone hide mode differences.
        if word >> 26 == 0x12 and word & (1 << 25):
            token = f"gte:{word:08x}"
        else:
            decoded = list(
                decoder.disasm(data[offset : offset + 4], address + offset, count=1)
            )
            token = decoded[0].mnemonic if decoded else f"unknown:{word:08x}"
        result.append(token)
    return tuple(result)


def grams(sequence):
    return {sequence[index : index + 4] for index in range(len(sequence) - 3)}


def jaccard(first, second):
    return len(first & second) / len(first | second) if first or second else 0.0


def named_calls(data, address, names):
    return Counter(
        name for _, target in direct_calls(data, address) if (name := names.get(target))
    )


def reference_calls(reference, names):
    relocations = {
        relocation.offset: relocation.symbol
        for relocation in reference["relocations"]
        if relocation.type == 4 and relocation.symbol
    }
    return Counter(
        name
        for caller, target in direct_calls(reference["body"], reference["address"])
        if (name := relocations.get(caller - reference["address"], names.get(target)))
    )


def name_map(symbols, functions):
    by_address = defaultdict(set)
    for name, address in symbols.items():
        by_address[address].add(name)
    # Function names disambiguate aliases in the general symbol map.
    for row in functions:
        by_address[row["address"]] = {row["name"]}
    return {
        address: next(iter(names))
        for address, names in by_address.items()
        if len(names) == 1
    }


def rank(sequence, size, calls, references, top):
    target_grams = grams(sequence)
    shortlist = []
    for reference in references:
        if min(size, reference["size"]) / max(size, reference["size"]) < 0.5:
            continue
        overlap = jaccard(target_grams, reference["grams"])
        shortlist.append((overlap, reference))
    shortlist.sort(key=lambda item: (-item[0], item[1]["name"]))
    candidates = []
    # Bound quadratic sequence work while preserving more than just the winner.
    for overlap, reference in shortlist[:20]:
        similarity = SequenceMatcher(
            None, sequence, reference["tokens"], autojunk=False
        ).ratio()
        shared = sorted((calls & reference["calls"]).elements())
        candidates.append(
            {
                "name": reference["name"],
                "source_address": hex(reference["address"]),
                "source_object": reference["source_object"],
                "source_size": reference["size"],
                "sequence_similarity": round(similarity, 6),
                "four_gram_jaccard": round(overlap, 6),
                "shared_named_calls": shared,
                "source_only_named_calls": sorted(
                    (reference["calls"] - calls).elements()
                ),
                "target_only_named_calls": sorted(
                    (calls - reference["calls"]).elements()
                ),
            }
        )
    candidates.sort(
        key=lambda row: (
            -row["sequence_similarity"],
            -row["four_gram_jaccard"],
            -len(row["shared_named_calls"]),
            row["name"],
        )
    )
    return candidates[:top]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument(
        "--inventory", type=Path, default=ROOT / ".build/game-inventory.json"
    )
    parser.add_argument("--output", type=Path, default=ROOT / ".build/t1-similar.json")
    parser.add_argument("--include-sdk", action="store_true")
    parser.add_argument("--min-size", type=int, default=64)
    parser.add_argument("--top", type=int, default=3)
    args = parser.parse_args()
    if args.top < 1 or args.min_size < 4:
        parser.error("top and minimum size must be positive")
    _, old_symbols, references, revision = load_reference(
        args.reference.resolve(), args.include_sdk
    )
    old_names = name_map(old_symbols, references)
    for reference in references:
        reference["tokens"] = tokens(reference["body"], reference["address"])
        reference["grams"] = grams(reference["tokens"])
        reference["calls"] = reference_calls(reference, old_names)
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    inventory = json.loads(args.inventory.read_text())
    image = (ROOT / spec["path"]).read_bytes()
    if (
        hashlib.sha256(image).hexdigest() != spec["sha256"]
        or inventory["target_sha256"] != spec["sha256"]
    ):
        raise ValueError("input/inventory does not describe this JP GAME.EXE")
    base = int(spec["load"], 0) - spec["header_size"]
    target_names = {}
    for row in inventory["functions"]:
        hints = {
            p["name"]
            for p in row["proposals"]
            if not p["name"].startswith(("FUN_", "func_"))
        }
        if len(hints) == 1:
            target_names[int(row["address"], 0)] = next(iter(hints))
    for name, address in re.findall(
        r"PROVIDE\((\w+) = (0x[0-9a-f]+)\)",
        (ROOT / "config/game.exe.symbols.ld").read_text(),
    ):
        target_names[int(address, 0)] = name
    proposals = []
    for row in inventory["functions"]:
        if row["size"] < args.min_size or (
            row["scope"] == "sdk" and not args.include_sdk
        ):
            continue
        address, size = int(row["address"], 0), row["size"]
        body = image[address - base : address - base + size]
        candidates = rank(
            tokens(body, address),
            size,
            named_calls(body, address, target_names),
            references,
            args.top,
        )
        proposals.append(
            {
                "address": row["address"],
                "size": size,
                "reviewed_name": row["name"],
                "boundary_status": row["status"],
                "extent_conflict": row["extent_conflict"],
                "candidates": candidates,
            }
        )
    report = {
        "reference_revision": revision,
        "target_sha256": spec["sha256"],
        "inventory_sha256": hashlib.sha256(args.inventory.read_bytes()).hexdigest(),
        "comparison": "mnemonic sequences and four-grams; operands ignored, GTE command words preserved",
        "search_limits": {
            "minimum_target_size": args.min_size,
            "minimum_size_ratio": 0.5,
            "sequence_shortlist_by_four_grams": 20,
            "alternatives_retained": args.top,
            "include_sdk": args.include_sdk,
        },
        "callee_names": "reviewed T2 symbols plus prior SDK analysis hints; no names adopted from this search",
        "candidates": proposals,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    ranked = sorted(
        (row for row in proposals if row["candidates"] and not row["reviewed_name"]),
        key=lambda row: (-row["candidates"][0]["sequence_similarity"], -row["size"]),
    )
    print(
        f"{len(proposals)} target windows compared with {len(references)} exact T1 C functions; proposals only"
    )
    for row in ranked[:20]:
        match = row["candidates"][0]
        print(
            f"{row['address']} {row['size']:5} bytes: {match['name']} sequence={match['sequence_similarity']:.3f} grams={match['four_gram_jaccard']:.3f} shared_distinct_callees={len(set(match['shared_named_calls']))}"
        )
    print(f"All candidates, including alternatives and boundary status: {args.output}")


if __name__ == "__main__":
    main()
