#!/usr/bin/env python3
"""Reconcile function-boundary proposals without treating them as a completed audit.

Reviewed function spans override automatic extents. Other windows remain provisional;
conflicting extents, uncovered bytes and calls/pointers without entries are kept
in the report for review. Inputs/outputs contain metadata, never copied game code.
"""

import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent.parent


def game_text_ranges(region):
    """Keep authored code after CRT/SDK objects in explicit disjoint ranges."""
    start = int(region["text_start"], 0)
    ranges = [(start, int(region["sdk_start"], 0))]
    ranges += [
        (int(span["start"], 0), int(span["end"], 0))
        for span in region.get("extra_game_ranges", [])
    ]
    ranges.sort()
    end = int(region["text_end"], 0) if "text_end" in region else ranges[-1][1]
    for index, (low, high) in enumerate(ranges):
        if low % 4 or high % 4 or not start <= low < high <= end:
            raise ValueError("invalid game text range")
        if index and low < ranges[index - 1][1]:
            raise ValueError("overlapping game text ranges")
    return ranges


def tsv_rows(path):
    rows = []
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        address, size, name, *_ = line.split("\t")
        rows.append((int(address, 16), int(size), name))
    return rows


def reconcile(sources, reviewed, start, end):
    entries = defaultdict(list)
    for source, rows in sources.items():
        for address, size, name in rows:
            if not start <= address < end:
                continue
            if address % 4 or size < 4 or size % 4 or address + size > end:
                raise ValueError(f"invalid {source} function span at {address:#x}")
            entries[address].append({"source": source, "size": size, "name": name})
    known = {address: (size, name) for address, size, name in reviewed}
    for address, (size, name) in known.items():
        if address % 4 or size % 4 or not start <= address < address + size <= end:
            raise ValueError(f"invalid reviewed span at {address:#x}")
        entries[address].append({"source": "reviewed", "size": size, "name": name})
    internal = []
    for address in sorted(entries):
        owner = next(
            (base for base, (size, _) in known.items() if base < address < base + size),
            None,
        )
        if owner is not None:
            if address in known:
                raise ValueError("overlapping reviewed functions")
            internal.append(
                {
                    "address": hex(address),
                    "inside_reviewed": hex(owner),
                    "proposals": entries.pop(address),
                }
            )
    addresses = sorted(entries)
    result, gaps, cursor = [], [], start
    for index, address in enumerate(addresses):
        proposals = entries[address]
        next_address = addresses[index + 1] if index + 1 < len(addresses) else end
        size = (
            known[address][0]
            if address in known
            else min(next_address - address, max(p["size"] for p in proposals))
        )
        if address > cursor:
            gaps.append({"address": hex(cursor), "size": address - cursor})
        cursor = address + size
        sizes = sorted({p["size"] for p in proposals})
        agreement = len(proposals) > 1 and sizes == [size]
        result.append(
            {
                "address": hex(address),
                "size": size,
                "name": known[address][1] if address in known else None,
                "status": "reviewed"
                if address in known
                else "agreement"
                if agreement
                else "candidate",
                "extent_conflict": sizes != [size],
                "proposals": proposals,
            }
        )
    if cursor < end:
        gaps.append({"address": hex(cursor), "size": end - cursor})
    return result, gaps, internal


def direct_calls(data, address):
    calls = []
    for index, (word,) in enumerate(struct.iter_unpack("<I", data)):
        pc = address + index * 4
        if word >> 26 == 3:
            calls.append((pc, ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)))
    return calls


def branch_targets(data, address):
    branches = []
    for index, (word,) in enumerate(struct.iter_unpack("<I", data)):
        pc = address + index * 4
        opcode = word >> 26
        if opcode == 2:
            target = ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)
        elif opcode in (1, 4, 5, 6, 7):
            target = (pc + 4 + ((word & 0x7FFF) - (word & 0x8000)) * 4) & 0xFFFFFFFF
        else:
            continue
        branches.append((pc, target))
    return branches


def build_report(image, spec, region, sources, reviewed):
    start, end = (int(region[name], 0) for name in ("text_start", "text_end"))
    game_ranges = game_text_ranges(region)
    base = int(spec["load"], 0) - spec["header_size"]
    functions, gaps, internal = reconcile(sources, reviewed, start, end)
    by_address = {int(row["address"], 0): row for row in functions}
    calls = defaultdict(list)
    for caller, target in direct_calls(image[start - base : end - base], start):
        calls[target].append(hex(caller))
    branches = branch_targets(image[start - base : end - base], start)
    pointers = defaultdict(list)
    for low, high in ((spec["header_size"], start - base), (end - base, len(image))):
        for offset in range(low, high - 3, 4):
            target = struct.unpack_from("<I", image, offset)[0]
            if start <= target < end and target % 4 == 0:
                pointers[target].append(hex(base + offset))
    for address, row in by_address.items():
        limit = address + row["size"]
        row["scope"] = (
            "game" if any(low <= address < high for low, high in game_ranges) else "sdk"
        )
        row["incoming_calls"] = calls.get(address, [])
        row["data_pointer_words"] = pointers.get(address, [])
        row["branches_into_window"] = [
            {"from": hex(caller), "to": hex(target)}
            for caller, target in branches
            if address <= target < limit and not address <= caller < limit
        ]
        row["calls"] = [
            {"from": hex(caller), "to": hex(target)}
            for caller, target in direct_calls(
                image[address - base : limit - base], address
            )
        ]
    return {
        "target_sha256": spec["sha256"],
        "status": "provisional inventory, not a completion denominator",
        "functions": functions,
        "gaps": gaps,
        "entries_inside_reviewed_functions": internal,
        "calls_without_entry": [
            {
                "address": hex(address),
                "callers": callers,
                "inside_text": start <= address < end,
            }
            for address, callers in sorted(calls.items())
            if address not in by_address
        ],
        "data_pointers_without_entry": [
            {"address": hex(address), "words": words}
            for address, words in sorted(pointers.items())
            if address not in by_address
        ],
    }


def annotate_reference_owners(report, spec, units):
    """Keep unresolved entries visible while identifying their containing spans.

    A declared source span is not a function-entry proof or a fresh byte match.
    In particular, a pointer into another unit must not be called a local label.
    """
    base = int(spec["load"], 0) - spec["header_size"]

    def body_at(address):
        for row in report["functions"]:
            if int(row["address"], 0) <= address < int(row["address"], 0) + row["size"]:
                return {
                    key: row[key]
                    for key in ("address", "size", "name", "scope", "status")
                }
        return None

    for row in report["calls_without_entry"]:
        row["containing_body"] = body_at(int(row["address"], 0))
    for row in report["data_pointers_without_entry"]:
        target = int(row["address"], 0)
        row["containing_body"] = body_at(target)
        row["source_words"] = []
        for word in row["words"]:
            address = int(word, 0)
            for unit in units:
                for section in ("rodata", "sdata", "data"):
                    if section not in unit:
                        continue
                    span = unit[section]
                    start = base + int(span["start"], 0)
                    if not start <= address <= start + span["size"] - 4:
                        continue
                    same_text = bool(unit.get("size")) and (
                        base + int(unit["start"], 0)
                        <= target
                        < base + int(unit["start"], 0) + unit["size"]
                    )
                    row["source_words"].append(
                        {
                            "word": word,
                            "source": unit["source"],
                            "kind": unit.get("kind", "c"),
                            "section": section,
                            "same_text_unit": same_text,
                        }
                    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    regions = json.loads((ROOT / "config/regions.json").read_text())
    parser.add_argument("--target", choices=regions, default="game.exe")
    parser.add_argument("--ghidra", type=Path, action="append", default=[])
    parser.add_argument("--spim", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    stem = str(Path(args.target).with_suffix("")).replace("/", "-")
    spim_path = args.spim or ROOT / ".build/disasm" / args.target / "functions.csv"
    reviewed_path = args.reference or ROOT / f"reference/{stem}-functions.tsv"
    output = args.output or ROOT / f".build/{stem}-inventory.json"
    spec = json.loads((ROOT / "config/images.json").read_text())[args.target]
    region = regions[args.target]
    image = (ROOT / spec["path"]).read_bytes()
    if hashlib.sha256(image).hexdigest() != spec["sha256"]:
        raise ValueError(f"wrong JP {args.target} revision")
    with spim_path.open() as stream:
        spim = [
            (int(row["address"], 0), int(row["length"], 0), row["name"])
            for row in csv.DictReader(stream)
        ]
    sources = {"spim": spim}
    sources.update({str(path): tsv_rows(path) for path in args.ghidra})
    report = build_report(image, spec, region, sources, tsv_rows(reviewed_path))
    units_path = ROOT / "config/units.json"
    units = json.loads(units_path.read_text()).get(args.target, [])
    annotate_reference_owners(report, spec, units)
    report["target"] = args.target
    report["metadata_inputs"] = {
        str(path): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (spim_path, *args.ghidra, reviewed_path, units_path)
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    for scope in ("game", "sdk"):
        rows = [row for row in report["functions"] if row["scope"] == scope]
        print(
            f"{scope}: {len(rows)} provisional entries, {sum(row['status'] == 'reviewed' for row in rows)} reviewed, {sum(row['extent_conflict'] for row in rows)} conflicting extents"
        )
    print(
        f"{len(report['gaps'])} gaps; {len(report['calls_without_entry'])} call targets and {len(report['data_pointers_without_entry'])} data pointer targets without entries (may include overlays or internal labels)"
    )
    print(f"Review report: {output}")


if __name__ == "__main__":
    main()
