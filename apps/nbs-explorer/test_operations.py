from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from operations import child, perform, validate


class OperationTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.target = self.root / "target"
        self.target.mkdir()
        self.file = self.root / "Été & notes.txt"
        self.file.write_bytes(b"hello")

    def test_native_copy_and_move(self):
        self.assertTrue(perform("copy", [self.file], self.target))
        self.assertTrue(self.file.exists())
        copy = self.target / self.file.name
        self.assertEqual(copy.read_bytes(), b"hello")
        other = self.root / "second folder"
        other.mkdir()
        self.assertTrue(perform("move", [copy], other))
        self.assertFalse(copy.exists())
        self.assertEqual((other / copy.name).read_bytes(), b"hello")

    def test_collision_prevents_all_moves(self):
        original = self.target / self.file.name
        original.write_bytes(b"unrelated")
        with self.assertRaises(FileExistsError):
            perform("move", [self.file], self.target)
        self.assertEqual(original.read_bytes(), b"unrelated")
        self.assertTrue(self.file.exists())

    def test_block_recursive_copy(self):
        with self.assertRaises(ValueError):
            validate([self.root], self.target)

    def test_no_root_or_invalid_names(self):
        with self.assertRaises(ValueError):
            validate([Path(self.root.anchor)], None)
        for value in ("..", "NUL", "abc:old", "a/b", "a\\b", "aux.txt", "x."):
            with self.subTest(value=value), self.assertRaises(ValueError):
                child(self.root, value)

    def test_recycle_requests_warning(self):
        from operations import RECYCLE_ON_DELETE, WARN_PERMANENT

        with patch("operations.invoke") as call, patch("operations.interface"):
            perform("recycle", [self.file])
            flags = call.call_args_list[0].args[3]
            self.assertTrue(flags & RECYCLE_ON_DELETE)
            self.assertTrue(flags & WARN_PERMANENT)
        self.assertTrue(self.file.exists())
