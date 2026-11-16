from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inventory import branch_targets, build_report, direct_calls, reconcile


class InventoryTest(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
