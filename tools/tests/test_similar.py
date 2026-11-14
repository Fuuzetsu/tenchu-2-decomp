from collections import Counter
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from t1_similar import grams, rank, reference_calls, tokens


def words(*values):
    return struct.pack("<" + "I" * len(values), *values)


class SimilarityTest(unittest.TestCase):
    def test_weaker_tokens_ignore_registers_but_preserve_gte_command_modes(self):
        first = words(0x24840004, 0x0C004000, 0x03E00008, 0)
        renamed = words(0x25080008, 0x0C008000, 0x03E00008, 0)
        self.assertEqual(tokens(first), tokens(renamed))
        self.assertNotEqual(tokens(words(0x4A180001)), tokens(words(0x4A080001)))

    def test_tied_shapes_keep_alternatives_and_different_calls_visible(self):
        sequence = tokens(words(0x24840004, 0x0C004000, 0, 0x03E00008, 0))
        references = [
            {
                "name": name,
                "address": address,
                "source_object": "fixture.o",
                "size": 20,
                "tokens": sequence,
                "grams": grams(sequence),
                "calls": Counter([callee]),
            }
            for name, address, callee in (
                ("Release", 0x1000, "vfree"),
                ("Shutdown", 0x2000, "PadStopCom"),
            )
        ]
        matches = rank(sequence, 20, Counter(["vfree"]), references, 2)
        self.assertEqual([row["name"] for row in matches], ["Release", "Shutdown"])
        self.assertEqual([row["sequence_similarity"] for row in matches], [1.0, 1.0])
        self.assertEqual(matches[1]["source_only_named_calls"], ["PadStopCom"])
        self.assertEqual(matches[1]["target_only_named_calls"], ["vfree"])

    def test_reference_call_relocations_disambiguate_sdk_aliases(self):
        reference = {
            "address": 0x80010000,
            "body": words(0x0C008000, 0, 0x08008000, 0),
            "relocations": [
                SimpleNamespace(offset=0, type=4, symbol="rsin"),
                SimpleNamespace(offset=8, type=4, symbol="tail_label"),
            ],
        }
        self.assertEqual(reference_calls(reference, {}), Counter(["rsin"]))


if __name__ == "__main__":
    unittest.main()
