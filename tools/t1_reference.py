"""Read the existing exact T1 build and C-object metadata without modifying it."""

import importlib
import subprocess
import sys


def load_reference(reference, include_sdk=False):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(reference / "tools"))
    shared = importlib.import_module("shared_symbols")
    original = (reference / "disks/tenchu/main.exe").read_bytes()
    rebuilt = (reference / ".shake/build/tenchu/main.exe").read_bytes()
    if original != rebuilt:
        raise ValueError("T1 build is not byte-identical to its original")
    linked = shared.ElfObject(reference / ".shake/build/tenchu/main.exe.elf")
    symbols = shared.load_source_symbols("main.exe")
    functions = []
    for path in sorted((reference / ".shake/build/main.exe").glob("*.c.o")):
        obj = shared.ElfObject(path)
        relocations = (
            obj.relocations(".rel.text")
            if any(s.name == ".rel.text" for s in obj.sections)
            else []
        )
        for function in obj.symbols:
            if function.size < 32 or function.size % 4:
                continue
            if (
                function.section_index >= len(obj.sections)
                or obj.sections[function.section_index].name != ".text"
            ):
                continue
            address = symbols.get(function.name)
            if address is None or address < 0x80016134:
                continue
            if not include_sdk and address >= 0x800601D4:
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
            functions.append(
                {
                    "name": function.name,
                    "source_object": str(path.relative_to(reference)),
                    "address": address,
                    "size": function.size,
                    "body": body,
                    "relocations": relocs,
                }
            )
    revision = subprocess.check_output(
        ["git", "-C", str(reference), "rev-parse", "HEAD"], text=True
    ).strip()
    return shared, symbols, functions, revision
