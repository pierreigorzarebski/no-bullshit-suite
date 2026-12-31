import tempfile
from pathlib import Path
from unittest import TestCase

from main import Rename, selection


class SelectionTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.files = [self.root / "z.txt", self.root / "A B.txt"]
        for file in self.files:
            file.touch()

    def test_preview_only(self):
        ui = Rename(selection([*self.files, self.files[0]]))
        self.addCleanup(ui.destroy)
        self.assertEqual(ui.files, self.files[::-1])
        self.assertEqual(ui.moves, [])
        self.assertEqual(len(ui.tree.get_children()), 2)
        self.assertTrue(all(path.is_file() for path in self.files))

    def test_reject_invalid_selection(self):
        sub = self.root / "sub"
        sub.mkdir()
        (sub / "other").touch()
        for item in [sub, sub / "missing", sub / "other"]:
            with self.assertRaises(ValueError):
                selection([*self.files, item])
