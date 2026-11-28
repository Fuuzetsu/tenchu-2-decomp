from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_publication import audit, forbidden_path, text_blob


class PublicationTest(unittest.TestCase):
    def test_source_directories_named_after_images_are_allowed(self):
        self.assertFalse(forbidden_path("src/game.exe/main.c"))
        self.assertFalse(forbidden_path("config/game_movie.bin.symbols.ld"))
        for path in (
            "discs/jp/game.exe",
            "backup.ISO",
            ".build/listing.s",
            "private/notes.md",
            ".env.local",
        ):
            with self.subTest(path=path):
                self.assertTrue(forbidden_path(path))

    def test_disguised_binary_is_not_source_text(self):
        self.assertTrue(text_blob("/* 日本語 */\n".encode()))
        self.assertFalse(text_blob(b"PS-X EXE\0\0"))
        self.assertFalse(text_blob(b"\xff\xfe\x00"))

    def test_history_catches_a_deleted_disc_while_ignored_local_files_stay_local(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def run(*args):
                subprocess.run(
                    ["git", *args], cwd=root, check=True, capture_output=True
                )

            run("init", "-q")
            run("config", "user.name", "Publication test")
            run("config", "user.email", "test@example.invalid")
            run("config", "commit.gpgsign", "false")
            (root / "fixture.iso").write_bytes(b"synthetic\0input")
            run("add", "fixture.iso")
            run("commit", "-qm", "synthetic input")
            run("rm", "fixture.iso")
            (root / ".gitignore").write_text("/discs/\n")
            run("add", ".gitignore")
            run("commit", "-qm", "remove input")
            (root / "discs").mkdir()
            (root / "discs/local.iso").write_bytes(b"local\0fixture")
            self.assertEqual(audit(root)[1], [])
            _, errors = audit(root, history=True)
            self.assertTrue(any("fixture.iso" in error for error in errors))
            self.assertFalse(any("local.iso" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
