import tempfile
import unittest
import zipfile
from pathlib import Path

from language import detokenize, install


class Packs(unittest.TestCase):
    def test_words(self):
        self.assertEqual(
            detokenize(["▁The", "▁card", "s", "▁are", "▁ready", "."]),
            "The cards are ready.",
        )

    def test_require_checksum_before_parsing(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pack"
            path.write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "checksum"):
                install(path, Path(temp), "0" * 64)

    def test_incomplete_pack_leaves_no_files(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pack"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("a/metadata.json", '{"from_name":"A","to_name":"B"}')
                archive.writestr("a/../../escape", b"unsafe")
            with self.assertRaises(ValueError):
                install(path, Path(temp) / "models")
            self.assertEqual([f for f in Path(temp).rglob("*") if f.is_file()], [path])
