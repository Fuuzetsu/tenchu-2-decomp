#!/usr/bin/env python3
"""Generate an objdiff v2 matching-C report from committed metadata, without discs.

Only manifest-owned C counts as matched. SDK bodies, nonmatching drafts and
preserved bytes get no game-C credit. Handwritten game assembly is reported
separately in the Markdown summary. This is not a fresh byte comparison or a
humanisation score; inventories and game/SDK boundaries remain provisional.
"""

import argparse
import json
from pathlib import Path

from build import ROOT, owned_spans
from inventory import game_text_ranges, tsv_rows

REFERENCES = {
    "game.exe": "game",
    "trial.exe": "trial",
    "menu.exe": "menu",
    "save.exe": "save",
    "slps_030.40": "boot",
    "game/event.bin": "game-event",
    "game/datamng.bin": "game-datamng",
    "game/movie.bin": "game-movie",
    "trial/datamng.bin": "trial-datamng",
    "trial/mapmake.bin": "trial-mapmake",
    "trial/menulay.bin": "trial-menulay",
    "menu/movie.bin": "menu-movie",
    "open/movie.bin": "open-movie",
}


def measures(code, matched, functions, matched_functions, units, complete_units):
    percentage = 100.0 * matched / code if code else 0.0
    return {
        "total_code": str(code),
        "matched_code": str(matched),
        "complete_code": str(matched),
        "matched_code_percent": percentage,
        "complete_code_percent": percentage,
        "fuzzy_match_percent": percentage,
        "total_functions": functions,
        "matched_functions": matched_functions,
        "matched_functions_percent": 100.0 * matched_functions / functions
        if functions
        else 0.0,
        "total_units": units,
        "complete_units": complete_units,
    }


def image_report(target, spec, region, manifest, reviewed):
    ranges = game_text_ranges(region)
    rows = sorted(
        row for row in reviewed if any(low <= row[0] < high for low, high in ranges)
    )
    named = {name: (address, size) for address, size, name in rows}
    if len(named) != len(rows):
        raise ValueError(f"{target}: duplicate function names")
    owners = {}
    owned_spans(manifest, spec)
    for unit in manifest:
        if "size" not in unit or unit["source"].startswith("src/sdk/"):
            continue
        base = int(spec["load"], 0) + int(unit["start"], 0) - spec["header_size"]
        for name in unit["functions"]:
            if name in owners or name not in named:
                raise ValueError(
                    f"{target}: duplicate or unreviewed source function {name}"
                )
            address, size = named[name]
            if not base <= address < address + size <= base + unit["size"]:
                raise ValueError(f"{target}: {name} outside its source unit")
            owners[name] = unit
    units = []
    counts = [0, 0, 0, 0, 0, 0]
    assembly = 0

    def add(address, size, name, owner=None, function=True):
        complete = owner is not None and owner.get("kind", "c") == "c"
        values = [
            size,
            size if complete else 0,
            int(function),
            int(function and complete),
            1,
            int(complete),
        ]
        for index, value in enumerate(values):
            counts[index] += value
        metadata = {
            "complete": complete,
            "progress_categories": [target],
            "auto_generated": False,
        }
        if owner is not None:
            metadata["source_path"] = owner["source"]
        units.append(
            {
                "name": f"{target}/{name}",
                "measures": measures(*values),
                "metadata": metadata,
                "sections": [],
                "functions": [
                    {
                        "name": name,
                        "size": str(size),
                        "address": str(address),
                        "fuzzy_match_percent": 100.0 if complete else 0.0,
                    }
                ]
                if function
                else [],
            }
        )

    for start, end in ranges:
        cursor = start
        for address, size, name in rows:
            if not start <= address < end:
                continue
            if size <= 0 or address < cursor or address + size > end:
                raise ValueError(f"{target}: overlapping/invalid reviewed span {name}")
            if address > cursor:
                add(
                    cursor,
                    address - cursor,
                    f"unclassified_{cursor:08x}",
                    function=False,
                )
            owner = owners.get(name)
            assembly += int(owner is not None and owner.get("kind", "c") == "asm")
            add(address, size, name, owner)
            cursor = address + size
        if cursor < end:
            add(cursor, end - cursor, f"unclassified_{cursor:08x}", function=False)
    return units, counts, assembly


def generate(root=ROOT):
    images = json.loads((root / "config/images.json").read_text())
    regions = json.loads((root / "config/regions.json").read_text())
    manifests = json.loads((root / "config/units.json").read_text())
    if not set(images) == set(regions) == set(manifests) == set(REFERENCES):
        raise ValueError("report inputs do not cover the same targets")
    all_units, categories, rows = [], [], []
    totals = [0] * 6
    for target, reference in REFERENCES.items():
        reviewed = tsv_rows(root / f"reference/{reference}-functions.tsv")
        units, counts, assembly = image_report(
            target, images[target], regions[target], manifests[target], reviewed
        )
        all_units.extend(units)
        categories.append({"id": target, "name": target, "measures": measures(*counts)})
        totals = [a + b for a, b in zip(totals, counts)]
        rows.append(
            (
                target,
                counts[3],
                assembly,
                counts[2] - counts[3] - assembly,
                counts[1],
                counts[0],
            )
        )
    report = {
        "version": 2,
        "measures": measures(*totals),
        "categories": categories,
        "units": all_units,
    }
    summary = [
        "# Tenchu 2 JP source matching",
        "",
        "Committed manifest coverage; shared functions count once per image. SDK code is excluded.",
        "",
        "| Image | Matching C functions | Handwritten assembly | Unmatched functions | C text / game region bytes |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for target, matched, assembly, remaining, code, total in rows:
        summary.append(
            f"| {target} | {matched} | {assembly} | {remaining} | {code:,} / {total:,} |"
        )
    summary += [
        "",
        f"**{totals[3]:,} matching C functions out of {totals[2]:,} reviewed game functions.**",
        "",
        "This report does not run a retail byte comparison or measure humanisation/data ownership.",
        "Unknown gaps remain unmatched; provisional boundaries are recorded in config/regions.json.",
        "Use ./dev.sh ./Build check-all with your own JP disc for exact image verification.",
        "",
    ]
    return report, "\n".join(summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=ROOT / ".build/progress/report.json"
    )
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args()
    report, summary = generate()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    if args.summary:
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        args.summary.write_text(summary)
    print(summary)


if __name__ == "__main__":
    main()
