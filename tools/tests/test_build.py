from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import owned_spans, source_coverage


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

    def test_readonly_data_must_fit_payload_and_word_alignment(self):
        for start, size in (
            (0x7FC, 4),
            (0x900, 0),
            (0x901, 4),
            (0x900, 5),
            (0x1FFC, 8),
        ):
            unit = dict(self.unit, rodata={"start": hex(start), "size": size})
            with self.assertRaises(ValueError):
                owned_spans([unit], self.spec)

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
                "asm_text_bytes": 64,
                "asm_units": 1,
                "asm_rodata_bytes": 8,
            },
        )

    def test_unknown_source_kind_and_ignored_compiler_options_are_rejected(self):
        for options in ({"kind": "raw"}, {"kind": "asm", "gp_externs": ["Global"]}):
            with self.assertRaises(ValueError):
                owned_spans([dict(self.unit, **options)], self.spec)


if __name__ == "__main__":
    unittest.main()
