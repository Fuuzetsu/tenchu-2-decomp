#!/usr/bin/env python3
"""Compile every declared source unit without retail inputs.

This checks the pinned compiler/assembler and source manifests in public CI.
It does not compare with retail; ./Build check-all does that locally.
"""

import json
from pathlib import Path
import os

from build import (
    ROOT,
    compile_assembly,
    compile_c,
    owned_spans,
    require_bss_symbol,
    source_kind,
)


def main():
    os.chdir(ROOT)
    images = json.loads(Path("config/images.json").read_text())
    manifests = json.loads(Path("config/units.json").read_text())
    if set(images) != set(manifests):
        raise ValueError("image/source manifest targets differ")
    total = 0
    for target, spec in images.items():
        units = manifests[target]
        owned_spans(units, spec)
        for index, unit in enumerate(units):
            work = Path(".build/source-check") / target / str(index)
            source = Path(unit["source"])
            if source_kind(unit) == "asm":
                obj = compile_assembly(source, work)
            else:
                obj = compile_c(
                    source,
                    work,
                    unit.get("gp_externs", ()),
                    small_data_limit=spec.get("small_data_limit", 8),
                )
            if "bss" in unit:
                require_bss_symbol(obj, unit["bss"]["symbol"])
        total += len(units)
        print(f"{target}: {len(units)} source units compile", flush=True)
    print(
        f"{total} source units compile across {len(images)} images; no retail comparison performed"
    )


if __name__ == "__main__":
    main()
