from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from progress import generate, image_report


class ProgressTest(unittest.TestCase):
    spec = {"load": "0x1000", "header_size": 0, "size": 64}
    region = {"text_start": "0x1000", "sdk_start": "0x1020"}

    def test_drafts_assembly_gaps_and_sdk_never_count_as_matching_c(self):
        manifest = [
            {
                "source": "src/matched.c",
                "start": "0x0",
                "size": 8,
                "functions": ["Matched"],
            },
            {
                "source": "src/hand.s",
                "start": "0x8",
                "size": 8,
                "kind": "asm",
                "functions": ["Handwritten"],
            },
            {
                "source": "src/sdk/library.c",
                "start": "0x20",
                "size": 8,
                "functions": ["Library"],
            },
        ]
        reviewed = [
            (0x1000, 8, "Matched"),
            (0x1008, 8, "Handwritten"),
            (0x1010, 8, "Draft"),
            (0x1020, 8, "Library"),
        ]
        units, counts, assembly = image_report(
            "image", self.spec, self.region, manifest, reviewed
        )
        self.assertEqual(counts, [32, 8, 3, 1, 4, 1])
        self.assertEqual(assembly, 1)
        self.assertFalse(units[-1]["functions"])
        self.assertFalse(units[1]["metadata"]["complete"])
        self.assertFalse(any("Library" in unit["name"] for unit in units))

    def test_false_source_ownership_and_overlapping_inventory_fail(self):
        unit = {
            "source": "src/matched.c",
            "start": "0x0",
            "size": 8,
            "functions": ["Wrong"],
        }
        with self.assertRaisesRegex(ValueError, "outside its source unit"):
            image_report(
                "image", self.spec, self.region, [unit], [(0x1008, 8, "Wrong")]
            )
        with self.assertRaisesRegex(ValueError, "overlapping"):
            image_report(
                "image",
                self.spec,
                self.region,
                [],
                [(0x1000, 12, "A"), (0x1008, 8, "B")],
            )

    def test_repository_report_totals_equal_the_sum_of_units_and_categories(self):
        report, _ = generate()
        self.assertEqual(report["version"], 2)
        for key in (
            "total_code",
            "matched_code",
            "total_functions",
            "matched_functions",
            "total_units",
            "complete_units",
        ):
            actual = int(report["measures"][key])
            self.assertEqual(
                actual, sum(int(unit["measures"][key]) for unit in report["units"])
            )
            self.assertEqual(
                actual,
                sum(
                    int(category["measures"][key]) for category in report["categories"]
                ),
            )
        self.assertTrue(
            all(
                not unit["metadata"].get("source_path", "").startswith("src/sdk/")
                for unit in report["units"]
            )
        )


if __name__ == "__main__":
    unittest.main()
