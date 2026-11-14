from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from t1_candidates import candidate_offsets


def words(*values):
    return struct.pack("<" + "I" * len(values), *values)


class CandidateTest(unittest.TestCase):
    def test_only_relocated_operands_can_differ(self):
        original = words(0x24040028, 0x0C004000, 0x24840004, 0x03E00008)
        relocated = words(0x24040028, 0x0C008000, 0x24840004, 0x03E00008)
        changed_constant = words(0x24040029, 0x0C008000, 0x24840004, 0x03E00008)
        changed_field = words(0x24040028, 0x0C008000, 0x24840008, 0x03E00008)
        masks = {4: 0x03FFFFFF}
        self.assertEqual(candidate_offsets(original, relocated, masks), [0])
        self.assertEqual(candidate_offsets(original, changed_constant, masks), [])
        self.assertEqual(candidate_offsets(original, changed_field, masks), [])
        self.assertEqual(candidate_offsets(original, b"\0" + relocated, masks), [])

    def test_duplicate_matches_remain_ambiguous(self):
        original = words(0x24020001, 0x03E00008, 0)
        self.assertEqual(candidate_offsets(original, original * 2, {}), [0, 12])


if __name__ == "__main__":
    unittest.main()
