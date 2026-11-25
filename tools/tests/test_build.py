from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import ROOT, compile_c, owned_spans, source_coverage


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

    def test_readonly_data_must_fit_payload_and_start_alignment(self):
        for start, size in (
            (0x7FC, 4),
            (0x900, 0),
            (0x901, 4),
            (0x1FFC, 8),
        ):
            unit = dict(self.unit, rodata={"start": hex(start), "size": size})
            with self.assertRaises(ValueError):
                owned_spans([unit], self.spec)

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
                "asm_text_bytes": 64,
                "asm_units": 1,
                "asm_rodata_bytes": 8,
                "asm_sdata_bytes": 0,
                "asm_data_bytes": 0,
                "asm_data_units": 0,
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
            {"start": "0x942", "size": 6},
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
            dict(table, data={"start": "0x1801", "size": 4}),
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


if __name__ == "__main__":
    unittest.main()
