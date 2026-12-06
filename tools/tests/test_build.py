from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import ROOT, build, compile_c, owned_bss, owned_spans, source_coverage


class CompilerProfileTest(unittest.TestCase):
    def test_original_object_profile_applies_to_fixed_source_paths_only(self):
        def fake_run(args, **kwargs):
            if args[0] == "cpp":
                Path(args[-1]).write_text("")

        with tempfile.TemporaryDirectory() as directory:
            for source, compiler in (
                ("src/sdk/gte_sine.c", "cc1-272"),
                (ROOT / "src/sdk/gte_cosine.c", "cc1-272"),
                ("src/sdk/gs_axis_matrix.c", "cc1-272"),
                ("src/sdk/gs_tim.c", "cc1-272"),
                ("src/sdk/gs_projection.c", "cc1-272"),
                ("src/sdk/gs_draw_ordering.c", "cc1-272"),
                ("src/sdk/gs_clear_ordering.c", "cc1-272"),
                ("src/sdk/gs_get_work.c", "cc1-281"),
                ("src/game.exe/move_speed.c", "cc1-281"),
                (Path(directory) / "gte_sine.c", "cc1-281"),
            ):
                with (
                    self.subTest(source=source),
                    patch("build.run", side_effect=fake_run) as run,
                ):
                    compile_c(source, Path(directory) / "fixture")
                    compilers = [
                        call.args[0][0]
                        for call in run.call_args_list
                        if call.args[0][0].startswith("cc1-")
                    ]
                    self.assertEqual(compilers, [compiler])

    def test_original_object_profile_rejects_partial_or_assembly_ownership(self):
        spec = {"header_size": 2048, "size": 8192}
        unit = {
            "source": "src/sdk/gte_sine.c",
            "start": "0x1000",
            "size": 204,
            "functions": ["rsin", "sin_1"],
        }
        self.assertEqual(owned_spans([unit], spec), [(0, ".text", 0x1000, 204)])
        for changed in (
            dict(unit, functions=["rsin"]),
            dict(unit, size=60),
            dict(unit, kind="asm"),
        ):
            with (
                self.subTest(unit=changed),
                self.assertRaisesRegex(ValueError, "complete original object"),
            ):
                owned_spans([changed], spec)

    def test_original_object_profile_requires_its_switch_table(self):
        spec = {"header_size": 2048, "size": 8192}
        text = {
            "source": "src/sdk/gs_axis_matrix.c",
            "start": "0x1000",
            "size": 200,
            "functions": ["Gssub_make_matrix"],
        }
        complete = dict(text, rodata={"start": "0x800", "size": 140})
        self.assertEqual(
            owned_spans([complete], spec),
            [(0, ".rodata", 2048, 140), (0, ".text", 4096, 200)],
        )
        for incomplete in (
            text,
            dict(text, rodata={"start": "0x800", "size": 136}),
            dict(text, data={"start": "0x800", "size": 140}),
        ):
            with (
                self.subTest(unit=incomplete),
                self.assertRaisesRegex(ValueError, "complete original object"),
            ):
                owned_spans([incomplete], spec)

    def test_compiler_and_translator_share_image_small_data_limit(self):
        def fake_run(args, **kwargs):
            if args[0] == "cpp":
                Path(args[-1]).write_text("")

        with tempfile.TemporaryDirectory() as directory:
            for limit in (0, 8):
                with (
                    self.subTest(limit=limit),
                    patch("build.run", side_effect=fake_run) as run,
                ):
                    compile_c(
                        "fixture.c", Path(directory) / "fixture", small_data_limit=limit
                    )
                    for tool in ("cc1-281", "maspsx"):
                        invocation = next(
                            call.args[0]
                            for call in run.call_args_list
                            if call.args[0][0] == tool
                        )
                        self.assertEqual(
                            [arg for arg in invocation if arg.startswith("-G")],
                            [f"-G{limit}"],
                        )

    def test_unsupported_or_conflicting_profiles_fail_before_compilation(self):
        for limit, gp in ((4, ()), ("0", ()), (False, ()), (0, ("Global",))):
            with self.subTest(limit=limit, gp=gp), patch("build.run") as run:
                with self.assertRaises(ValueError):
                    compile_c(
                        "fixture.c", Path("unused/fixture"), gp, small_data_limit=limit
                    )
                run.assert_not_called()


class SourceOwnershipTest(unittest.TestCase):
    def setUp(self):
        self.spec = {"header_size": 2048, "size": 8192}
        self.unit = {
            "source": "fixture.c",
            "start": "0x1000",
            "size": 128,
            "rodata": {"start": "0x900", "size": 28},
        }

    def test_readonly_data_can_precede_its_code(self):
        self.assertEqual(
            owned_spans([self.unit], self.spec),
            [(0, ".rodata", 0x900, 28), (0, ".text", 0x1000, 128)],
        )

    def test_sections_cannot_overlap_each_other_or_another_unit(self):
        overlapping = dict(self.unit, rodata={"start": "0x1004", "size": 4})
        other = {"source": "other.c", "start": "0x918", "size": 8}
        for units in ([overlapping], [self.unit, other]):
            with self.assertRaisesRegex(ValueError, "overlapping source span"):
                owned_spans(units, self.spec)

    def test_readonly_data_must_fit_payload(self):
        for start, size in (
            (0x7FC, 4),
            (0x900, 0),
            (0x1FFC, 8),
        ):
            unit = dict(self.unit, rodata={"start": hex(start), "size": size})
            with self.assertRaises(ValueError):
                owned_spans([unit], self.spec)

    def test_data_can_start_on_byte_and_halfword_boundaries(self):
        for section in ("rodata", "sdata", "data"):
            for start, size in ((0x901, 1), (0x902, 2)):
                unit = {
                    "source": "scalar.c",
                    "functions": [],
                    section: {"start": hex(start), "size": size},
                }
                with self.subTest(section=section, start=start):
                    self.assertEqual(
                        owned_spans([unit], self.spec),
                        [(0, "." + section, start, size)],
                    )
                    overlapping = dict(self.unit, rodata={"start": "0x900", "size": 4})
                    with self.assertRaisesRegex(ValueError, "overlapping source span"):
                        owned_spans([overlapping, unit], self.spec)

    def test_instructions_still_require_word_boundaries(self):
        for start, size in ((0x1001, 4), (0x1002, 4), (0x1000, 2)):
            with self.subTest(start=start, size=size), self.assertRaises(ValueError):
                owned_spans([dict(self.unit, start=hex(start), size=size)], self.spec)

    def test_byte_arrays_keep_exact_length_without_owning_padding(self):
        unit = dict(self.unit, rodata={"start": "0x900", "size": 14})
        other = {"source": "next.c", "start": "0x910", "size": 4}
        spans = owned_spans([unit, other], self.spec)
        self.assertEqual(spans[:2], [(0, ".rodata", 0x900, 14), (1, ".text", 0x910, 4)])
        self.assertEqual(source_coverage([unit, other])["c_rodata_bytes"], 14)
        for invalid in (
            dict(unit, size=127),
            dict(unit, rodata={"start": "0x90c", "size": 5}),
        ):
            with self.assertRaises(ValueError):
                owned_spans([invalid, other], self.spec)

    def test_handwritten_assembly_is_not_c_coverage(self):
        assembly = {
            "source": "handwritten.s",
            "kind": "asm",
            "start": "0x1800",
            "size": 64,
            "rodata": {"start": "0x1900", "size": 8},
        }
        units = [self.unit, assembly]
        self.assertEqual(len(owned_spans(units, self.spec)), 4)
        self.assertEqual(
            source_coverage(units),
            {
                "c_text_bytes": 128,
                "c_units": 1,
                "c_rodata_bytes": 28,
                "c_sdata_bytes": 0,
                "c_data_bytes": 0,
                "c_data_units": 0,
                "c_bss_bytes": 0,
                "c_bss_units": 0,
                "asm_text_bytes": 64,
                "asm_units": 1,
                "asm_rodata_bytes": 8,
                "asm_sdata_bytes": 0,
                "asm_data_bytes": 0,
                "asm_data_units": 0,
                "asm_bss_bytes": 0,
                "asm_bss_units": 0,
            },
        )

    def test_small_data_keeps_exact_length_without_owning_padding(self):
        unit = dict(self.unit, sdata={"start": "0x940", "size": 6})
        spans = owned_spans([unit], self.spec)
        self.assertIn((0, ".sdata", 0x940, 6), spans)
        coverage = source_coverage([unit])
        self.assertEqual(coverage["c_sdata_bytes"], 6)
        self.assertEqual(coverage["c_text_bytes"], self.unit["size"])
        self.assertEqual(coverage["c_rodata_bytes"], 28)
        self.assertEqual(coverage["c_units"], 1)
        for sdata in (
            {"start": "0x918", "size": 4},
            {"start": "0x1ffc", "size": 5},
            {"start": "0x940", "size": 0},
        ):
            with self.assertRaises(ValueError):
                owned_spans([dict(self.unit, sdata=sdata)], self.spec)

    def test_unknown_source_kind_and_ignored_compiler_options_are_rejected(self):
        for options in ({"kind": "raw"}, {"kind": "asm", "gp_externs": ["Global"]}):
            with self.assertRaises(ValueError):
                owned_spans([dict(self.unit, **options)], self.spec)

    def test_initialized_data_is_owned_without_inflating_code_coverage(self):
        table = {
            "source": "dispatch.c",
            "functions": [],
            "data": {"start": "0x1800", "size": 48},
        }
        spans = owned_spans([self.unit, table], self.spec)
        self.assertIn((1, ".data", 0x1800, 48), spans)
        coverage = source_coverage([self.unit, table])
        self.assertEqual(coverage["c_text_bytes"], 128)
        self.assertEqual(coverage["c_units"], 1)
        self.assertEqual(coverage["c_data_bytes"], 48)
        self.assertEqual(coverage["c_data_units"], 1)
        for malformed in (
            dict(table, functions=["not_code"]),
            dict(table, start="0x1200"),
            dict(table, size=0),
            {"source": "empty.c"},
            dict(table, data={"start": "0x918", "size": 4}),
            dict(table, data={"start": "0x1ffc", "size": 8}),
        ):
            with self.subTest(unit=malformed), self.assertRaises(ValueError):
                owned_spans([self.unit, malformed], self.spec)

    def test_initialized_data_and_code_share_the_same_overlap_checks(self):
        unit = dict(self.unit, data={"start": "0x1800", "size": 3})
        self.assertIn((0, ".data", 0x1800, 3), owned_spans([unit], self.spec))
        self.assertEqual(source_coverage([unit])["c_data_units"], 0)
        for data in ({"start": "0x1000", "size": 4}, {"start": "0x1800", "size": 0}):
            with self.assertRaises(ValueError):
                owned_spans([dict(self.unit, data=data)], self.spec)


class ExternalStorageTest(unittest.TestCase):
    def setUp(self):
        self.spec = {
            "load": "0x80010000",
            "header_size": 2048,
            "size": 8192,
            "bss": {"start": "0x80011700", "end": "0x80012000"},
        }
        self.unit = {
            "source": "workspace.c",
            "functions": [],
            "bss": {"address": "0x80011800", "size": 152, "symbol": "Workspace"},
        }

    def test_external_storage_has_no_code_or_file_byte_credit(self):
        self.assertEqual(owned_spans([self.unit], self.spec), [])
        self.assertEqual(owned_bss([self.unit], self.spec), [(0, 0x80011800, 152)])
        coverage = source_coverage([self.unit])
        self.assertEqual(coverage["c_bss_bytes"], 152)
        self.assertEqual(coverage["c_bss_units"], 1)
        self.assertEqual(coverage["c_text_bytes"], 0)
        self.assertEqual(coverage["c_units"], 0)
        self.assertEqual(coverage["c_data_bytes"], 0)
        self.assertEqual(coverage["c_data_units"], 0)

    def test_reservations_cannot_hide_payload_or_escape_startup_clear(self):
        for address, size in (
            (0x80011700, 16),
            (0x800117FC, 16),
            (0x80011801, 16),
            (0x80011800, 0),
            (0x80011800, True),
            (0x80011FFC, 8),
        ):
            span = dict(self.unit["bss"], address=hex(address), size=size)
            with self.subTest(span=span), self.assertRaises(ValueError):
                owned_spans([dict(self.unit, bss=span)], self.spec)
        unreviewed = {key: value for key, value in self.spec.items() if key != "bss"}
        with self.assertRaisesRegex(ValueError, "reviewed startup"):
            owned_spans([self.unit], unreviewed)

    def test_storage_owners_require_a_symbol_and_cannot_overlap(self):
        for symbol in (None, "", "Workspace; . = 0", "Workspace+4"):
            span = dict(self.unit["bss"], symbol=symbol)
            with self.subTest(symbol=symbol), self.assertRaises(ValueError):
                owned_spans([dict(self.unit, bss=span)], self.spec)
        other = {
            "source": "other.c",
            "bss": {"address": "0x80011804", "size": 16, "symbol": "Other"},
        }
        with self.assertRaisesRegex(ValueError, "overlapping BSS"):
            owned_spans([self.unit, other], self.spec)
        with self.assertRaisesRegex(ValueError, "claim functions"):
            owned_spans([dict(self.unit, functions=["not_code"])], self.spec)

    def test_file_zero_overlap_needs_an_exact_annotation(self):
        span = dict(self.unit["bss"], address="0x800117f0", size=32, file_zero_size=16)
        unit = dict(self.unit, bss=span)
        self.assertEqual(owned_spans([unit], self.spec), [])
        self.assertEqual(owned_bss([unit], self.spec), [(0, 0x800117F0, 32)])
        coverage = source_coverage([unit])
        self.assertEqual(coverage["c_bss_bytes"], 32)
        self.assertEqual(coverage["c_data_bytes"], 0)
        self.assertEqual(coverage["c_units"], 0)
        for annotation in (None, True, "16", -1, 0, 15, 17, 32):
            with (
                self.subTest(annotation=annotation),
                self.assertRaisesRegex(ValueError, "file-zero BSS overlap"),
            ):
                owned_spans(
                    [dict(unit, bss=dict(span, file_zero_size=annotation))], self.spec
                )
        for annotation in (0, 1):
            with self.assertRaisesRegex(ValueError, "file-zero BSS overlap"):
                owned_spans(
                    [
                        dict(
                            self.unit,
                            bss=dict(self.unit["bss"], file_zero_size=annotation),
                        )
                    ],
                    self.spec,
                )

    def test_file_zero_storage_cannot_cover_or_precede_source_sections(self):
        unit = dict(
            self.unit,
            bss=dict(
                self.unit["bss"], address="0x80011700", size=16, file_zero_size=16
            ),
        )
        for start, size in ((0x1F00, 4), (0x1EFC, 8), (0x1F80, 4)):
            other = {"source": "other.c", "data": {"start": hex(start), "size": size}}
            with (
                self.subTest(start=start, size=size),
                self.assertRaisesRegex(
                    ValueError, "source span overlaps the file-backed BSS tail"
                ),
            ):
                owned_spans([unit, other], self.spec)
        other = {"source": "other.c", "data": {"start": "0x1efc", "size": 4}}
        self.assertEqual(
            owned_spans([unit, other], self.spec), [(1, ".data", 0x1EFC, 4)]
        )

    def link_storage(
        self,
        assembly,
        size=12,
        fallback=False,
        *,
        file_tail=b"",
        address=0x80010020,
        file_zero_size=None,
        extra_units=(),
    ):
        """Exercise GNU ld/objcopy on synthetic tool input, never game code."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "storage.s"
            source.write_text(assembly)
            original = root / "original.bin"
            original.write_bytes(b"synthetic-input!" + file_tail)
            spec = {
                "path": str(original),
                "load": "0x80010000",
                "header_size": 0,
                "size": original.stat().st_size,
                "sha256": hashlib.sha256(original.read_bytes()).hexdigest(),
                "bss": {"start": "0x80010010", "end": "0x80010100"},
            }
            unit = {
                "source": str(source),
                "kind": "asm",
                "functions": [],
                "bss": {"address": hex(address), "size": size, "symbol": "Workspace"},
            }
            if file_zero_size is not None:
                unit["bss"]["file_zero_size"] = file_zero_size
            units = [unit]
            for index, (assembly, span) in enumerate(extra_units):
                source = root / f"other{index}.s"
                source.write_text(assembly)
                units.append({"source": str(source), "kind": "asm", "bss": span})
            (root / "config").mkdir()
            (root / "config/units.json").write_text(json.dumps({"synthetic": units}))
            if fallback:
                (root / "config/synthetic.symbols.ld").write_text(
                    "PROVIDE(Workspace = 0x80010020);\n"
                )

            def quiet_run(args, **kwargs):
                kwargs.setdefault("stdout", subprocess.PIPE)
                kwargs.setdefault("stderr", subprocess.PIPE)
                return subprocess.run(
                    [str(arg) for arg in args],
                    check=True,
                    **kwargs,
                )

            previous = Path.cwd()
            try:
                os.chdir(root)
                with (
                    patch("build.run", side_effect=quiet_run),
                    redirect_stdout(io.StringIO()),
                ):
                    build("synthetic", spec)
                self.assertEqual(
                    (root / ".build/synthetic/image.bin").read_bytes(),
                    original.read_bytes(),
                )
                output = quiet_run(
                    ["mipsel-unknown-linux-gnu-nm", "-P", ".build/synthetic/image.elf"],
                    text=True,
                ).stdout
                symbols = {
                    fields[0]: (fields[1], int(fields[2], 16) & 0xFFFFFFFF)
                    for line in output.splitlines()
                    if len(fields := line.split()) >= 3
                }
                for unit in units:
                    span = unit["bss"]
                    self.assertEqual(
                        symbols[span["symbol"]], ("B", int(span["address"], 0))
                    )
            finally:
                os.chdir(previous)

    def test_common_storage_links_without_extending_the_image(self):
        self.link_storage(".comm Workspace,12,4\n")

    def test_storage_within_and_across_file_tail_links_as_bss(self):
        self.link_storage(
            ".comm Workspace,12,4\n",
            file_tail=bytes(64),
            file_zero_size=12,
        )
        self.link_storage(
            ".comm Workspace,32,4\n",
            32,
            file_tail=bytes(32),
            file_zero_size=16,
        )
        # Assembler section/COMMON alignment can exceed the original
        # word-aligned address, as in boot/TRIAL's directory arrays.
        for assembly in (
            ".comm Workspace,32,16\n",
            ".bss\n.balign 16\n.globl Workspace\nWorkspace: .space 32\n",
        ):
            self.link_storage(
                assembly,
                32,
                file_tail=bytes(32),
                address=0x80010018,
                file_zero_size=24,
            )

    def test_file_tail_supports_separate_storage_objects_and_gaps(self):
        self.link_storage(
            ".comm Workspace,12,4\n",
            file_tail=bytes(48),
            file_zero_size=12,
            extra_units=(
                (
                    ".comm Other,32,4\n",
                    {
                        "address": "0x80010030",
                        "size": 32,
                        "symbol": "Other",
                        "file_zero_size": 16,
                    },
                ),
                (
                    ".comm External,16,4\n",
                    {"address": "0x80010050", "size": 16, "symbol": "External"},
                ),
            ),
        )

    def test_nonzero_tail_cannot_be_used_for_file_backed_bss(self):
        for tail in (b"\x01" + bytes(31), bytes(31) + b"\x01"):
            with (
                self.subTest(tail=tail),
                self.assertRaisesRegex(ValueError, "tail contains nonzero"),
            ):
                self.link_storage(
                    ".comm Workspace,12,4\n",
                    file_tail=tail,
                    address=0x80010010,
                    file_zero_size=12,
                )

    def test_link_rejects_initializer_and_wrong_extent(self):
        for assembly, size, diagnostic in (
            (".comm Workspace,12,4\n.data\n.word 1\n", 12, b"unowned source"),
            (".comm Workspace,12,4\n", 16, b"wrong BSS size"),
        ):
            with self.subTest(assembly=assembly, size=size):
                with self.assertRaises(subprocess.CalledProcessError) as error:
                    self.link_storage(assembly, size)
                self.assertIn(diagnostic, error.exception.stderr)

    def test_absolute_fallback_cannot_replace_a_storage_definition(self):
        for assembly in (
            ".comm Other,12,4\n",
            ".globl Workspace\nWorkspace = 0x80010020\n.bss\n.space 12\n",
            ".data\n.globl Workspace\nWorkspace: .space 12\n",
        ):
            with self.subTest(assembly=assembly):
                with self.assertRaisesRegex(ValueError, "source-owned BSS symbol"):
                    self.link_storage(assembly, fallback=True)

    def test_file_tail_does_not_relax_storage_definition_checks(self):
        with self.assertRaisesRegex(ValueError, "source-owned BSS symbol"):
            self.link_storage(
                ".comm Other,12,4\n",
                fallback=True,
                file_tail=bytes(32),
                file_zero_size=12,
            )
        with self.assertRaises(subprocess.CalledProcessError) as error:
            self.link_storage(
                ".comm Workspace,16,4\n", file_tail=bytes(32), file_zero_size=12
            )
        self.assertIn(b"wrong BSS size", error.exception.stderr)


if __name__ == "__main__":
    unittest.main()
