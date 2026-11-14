import hashlib
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from disc import File, Span, Sectors, cue_track, iso_files, name_hash, volume_files
from extract import executable_info


def record(sector, size, name, directory=False):
    result = bytearray(33 + len(name) + (len(name) % 2 == 0))
    result[0] = len(result)
    struct.pack_into("<I", result, 2, sector)
    struct.pack_into(">I", result, 6, sector)
    struct.pack_into("<I", result, 10, size)
    struct.pack_into(">I", result, 14, size)
    result[25], result[32] = 2 if directory else 0, len(name)
    result[33 : 33 + len(name)] = name
    return result


class DiscTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "fixture.bin"

    def test_raw_sector_boundaries(self):
        sectors = [
            bytes([i]) * 24 + bytes([i + 5]) * 2048 + bytes(280) for i in range(3)
        ]
        self.path.write_bytes(b"".join(sectors))
        source = Sectors(self.path, 2352, 24)
        self.assertEqual(source.read(2046, 2052), b"\5" * 2 + b"\6" * 2048 + b"\7" * 2)
        self.assertEqual(source.read(source.size, 0), b"")
        for offset, size in [(-1, 1), (0, -1), (source.size, 1)]:
            with self.assertRaises(ValueError):
                source.read(offset, size)

    def test_span_rejects_parent_escape(self):
        self.path.write_bytes(bytes(20))
        source = Span(File(self.path), 4, 8)
        with self.assertRaises(ValueError):
            source.read(7, 2)
        with self.assertRaises(ValueError):
            Span(source, 5, 5)

    def test_cue_is_explicit_about_supported_layout(self):
        cue = 'FILE "Original disc.bin" BINARY\r\n TRACK 01 MODE2/2352\r\n INDEX 01 00:00:00\r\n'
        self.assertEqual(cue_track(cue), "Original disc.bin")
        for changed in [
            cue.replace("00:00:00", "00:02:00"),
            cue + " TRACK 02 AUDIO\n",
            cue + " PREGAP 00:02:00\n",
        ]:
            with self.assertRaises(ValueError):
                cue_track(changed)

    def test_iso_nested_extent_and_endian_validation(self):
        image = bytearray(24 * 2048)
        image[16 * 2048 : 16 * 2048 + 7] = b"\1CD001\1"
        struct.pack_into("<H", image, 16 * 2048 + 128, 2048)
        root = record(20, 2048, b"\0", True)
        image[16 * 2048 + 156 : 16 * 2048 + 156 + len(root)] = root
        directory = record(21, 2048, b"TENCHU2", True)
        image[20 * 2048 : 20 * 2048 + len(directory)] = directory
        file = record(22, 7, b"GAME.EXE;1")
        image[21 * 2048 : 21 * 2048 + len(file)] = file
        image[22 * 2048 : 22 * 2048 + 7] = b"fixture"
        self.path.write_bytes(image)
        files = iso_files(File(self.path))
        self.assertEqual(files["TENCHU2/GAME.EXE"].read(0, 7), b"fixture")
        image[21 * 2048 + 6] ^= 1
        self.path.write_bytes(image)
        with self.assertRaisesRegex(ValueError, "byte orders"):
            iso_files(File(self.path))

    def test_volume_index_and_hash(self):
        self.assertEqual(name_hash("a"), 0x01000001)
        self.assertEqual(name_hash("AaAa"), 0x0F00000F)
        self.assertEqual(name_hash("A" * 64), 0xF00000F0)
        image = bytearray(6144)
        struct.pack_into("<IIII", image, 0, 0xA0A28433, 0, 1, 2)
        key = name_hash("module"), name_hash("game.bin")
        struct.pack_into("<IIII", image, 2048, 2, 5, *key)
        image[4096:4101] = b"hello"
        self.path.write_bytes(image)
        self.assertEqual(volume_files(File(self.path))[key].read(0, 5), b"hello")
        struct.pack_into("<I", image, 8, 2)
        image[2064:2080] = image[2048:2064]
        self.path.write_bytes(image)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            volume_files(File(self.path))

    def test_psx_header_and_signed_gp(self):
        image = bytearray(4096)
        image[:8] = b"PS-X EXE"
        struct.pack_into("<IIII", image, 0x10, 0x80010000, 0, 0x80010000, 2048)
        struct.pack_into("<II", image, 2048, 0x3C1C8009, 0x279CE464)
        self.assertEqual(executable_info(image)["gp"], "0x8008e464")
        image.pop()
        with self.assertRaisesRegex(ValueError, "load size"):
            executable_info(image)

    def test_build_rejects_changed_original_before_compiling(self):
        from build import build

        self.path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "modified input"):
            build(
                "fixture",
                {
                    "path": str(self.path),
                    "size": 7,
                    "sha256": hashlib.sha256(b"correct").hexdigest(),
                },
            )


if __name__ == "__main__":
    unittest.main()
