from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inventory import (
    annotate_reference_owners,
    branch_targets,
    build_report,
    direct_calls,
    game_text_ranges,
    reconcile,
)


class InventoryTest(unittest.TestCase):
    def test_authored_entry_after_crt_has_its_own_game_scope(self):
        base = 0x80010000
        region = {
            "text_start": hex(base),
            "text_end": hex(base + 32),
            "sdk_start": hex(base + 8),
            "extra_game_ranges": [{"start": hex(base + 16), "end": hex(base + 24)}],
        }
        reviewed = [
            (base, 8, "Engine"),
            (base + 8, 8, "Crt"),
            (base + 16, 8, "main"),
            (base + 24, 8, "Library"),
        ]
        report = build_report(
            bytes(32),
            {"load": hex(base), "header_size": 0, "sha256": "fixture"},
            region,
            {},
            reviewed,
        )
        self.assertEqual(
            [(row["name"], row["scope"]) for row in report["functions"]],
            [("Engine", "game"), ("Crt", "sdk"), ("main", "game"), ("Library", "sdk")],
        )

    def test_extra_game_ranges_reject_overlap_and_outside_text(self):
        region = {"text_start": "0x1000", "sdk_start": "0x1020", "text_end": "0x1040"}
        for extra in [
            {"start": "0x1010", "end": "0x1030"},
            {"start": "0x1030", "end": "0x1050"},
        ]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                game_text_ranges({**region, "extra_game_ranges": [extra]})

    def test_reviewed_wrapper_splits_automatic_merged_span(self):
        sources = {
            "spim": [(0x1000, 64, "merged")],
            "prior": [(0x1000, 16, "wrapper"), (0x1010, 48, "menu")],
        }
        rows, gaps, internal = reconcile(
            sources, [(0x1000, 16, "Error")], 0x1000, 0x1040
        )
        self.assertEqual(
            [(row["address"], row["size"]) for row in rows],
            [("0x1000", 16), ("0x1010", 48)],
        )
        self.assertEqual(rows[0]["name"], "Error")
        self.assertTrue(rows[0]["extent_conflict"])
        self.assertIsNone(rows[1]["name"])
        self.assertEqual((gaps, internal), ([], []))

    def test_internal_labels_cannot_split_reviewed_c_and_gaps_remain_visible(self):
        sources = {"auto": [(0x1008, 8, "internal"), (0x1020, 8, "next")]}
        rows, gaps, internal = reconcile(
            sources, [(0x1000, 24, "Known")], 0x1000, 0x1030
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(internal[0]["inside_reviewed"], "0x1000")
        self.assertEqual(
            gaps, [{"address": "0x1018", "size": 8}, {"address": "0x1028", "size": 8}]
        )
        with self.assertRaisesRegex(ValueError, "overlapping reviewed"):
            reconcile(sources, [(0x1000, 24, "A"), (0x1008, 8, "B")], 0x1000, 0x1030)

    def test_direct_calls_and_backwards_branches_keep_distinct_evidence(self):
        code = struct.pack("<4I", 0x0C008000, 0, 0x1000FFFD, 0x08004000)
        self.assertEqual(direct_calls(code, 0x80010000), [(0x80010000, 0x80020000)])
        self.assertEqual(
            branch_targets(code, 0x80010000),
            [(0x80010008, 0x80010000), (0x8001000C, 0x80010000)],
        )

    def test_headerless_overlay_keeps_main_calls_and_data_pointers_distinct(self):
        base = 0x800D0610
        entry = base + 8
        external = 0x800140BC
        data = struct.pack(
            "<8I",
            entry,
            entry + 4,
            0x0C000000 | ((external >> 2) & 0x3FFFFFF),
            0,
            0x03E00008,
            0,
            entry,
            entry + 4,
        )
        report = build_report(
            data,
            {"load": hex(base), "header_size": 0, "sha256": "fixture"},
            {
                "text_start": hex(entry),
                "text_end": hex(base + 24),
                "sdk_start": hex(base + 24),
            },
            {"spim": [(entry, 16, "candidate")]},
            [(entry, 16, "OverlayEntry")],
        )
        self.assertEqual(report["gaps"], [])
        (row,) = report["functions"]
        self.assertEqual((row["scope"], row["status"]), ("game", "reviewed"))
        self.assertEqual(row["calls"], [{"from": hex(entry), "to": hex(external)}])
        self.assertEqual(row["data_pointer_words"], [hex(base), hex(base + 24)])
        self.assertEqual(
            report["calls_without_entry"],
            [{"address": hex(external), "callers": [hex(entry)], "inside_text": False}],
        )
        self.assertEqual(
            report["data_pointers_without_entry"],
            [{"address": hex(entry + 4), "words": [hex(base + 4), hex(base + 28)]}],
        )

    def test_ownership_annotations_do_not_turn_interior_targets_into_entries(self):
        spec = {"load": "0x80012000", "header_size": 0x800}
        body = {
            "address": "0x80012000",
            "size": 32,
            "name": "Reviewed",
            "scope": "game",
            "status": "reviewed",
        }
        report = {
            "functions": [body],
            "calls_without_entry": [
                {"address": "0x80012004", "callers": ["0x80013000"]},
                {"address": "0x800d0000", "callers": ["0x80013004"]},
            ],
            "data_pointers_without_entry": [
                {
                    "address": "0x80012004",
                    "words": ["0x80012800", "0x80012808", "0x8001280c", "0x80012810"],
                },
                {"address": "0x80012020", "words": ["0x80012800"]},
            ],
        }
        units = [
            {
                "start": "0x800",
                "size": 32,
                "source": "code.c",
                "rodata": {"start": "0x1000", "size": 8},
            },
            {
                "source": "table.c",
                "data": {"start": "0x1008", "size": 6},
            },
            {
                "start": "0x1800",
                "size": 32,
                "source": "other.c",
                "sdata": {"start": "0x1010", "size": 4},
            },
        ]
        annotate_reference_owners(report, spec, units)
        self.assertEqual(len(report["calls_without_entry"]), 2)
        self.assertEqual(report["calls_without_entry"][0]["containing_body"], body)
        self.assertIsNone(report["calls_without_entry"][1]["containing_body"])
        first, second = report["data_pointers_without_entry"]
        self.assertEqual(
            first["words"], ["0x80012800", "0x80012808", "0x8001280c", "0x80012810"]
        )
        self.assertEqual(first["containing_body"], body)
        self.assertEqual(
            [
                (row["word"], row["source"], row["same_text_unit"])
                for row in first["source_words"]
            ],
            [
                ("0x80012800", "code.c", True),
                ("0x80012808", "table.c", False),
                ("0x80012810", "other.c", False),
            ],
        )
        self.assertIsNone(second["containing_body"])
        self.assertFalse(second["source_words"][0]["same_text_unit"])


if __name__ == "__main__":
    unittest.main()
