import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from batch import Rule, execute, plan, validate


class BatchTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.files = [Path(directory.name) / name for name in ("img1.jpg", "img2.jpg")]
        for file in self.files:
            file.write_text(file.stem)

    def test_preview_undo(self):
        moves = plan(self.files, Rule("img", "trip", prefix="été_", number=True))
        self.assertEqual(moves[0].target.name, "été_001_trip1.jpg")
        self.assertTrue(self.files[0].exists())
        inverse = execute(moves)
        self.assertFalse(self.files[0].exists())
        execute(inverse)
        self.assertEqual(self.files[0].read_text(), "img1")

    def test_reject_paths_and_devices(self):
        for name in (
            "../a",
            "x:y",
            "aux.txt",
            "con",
            "foo.",
            "NUL.txt",
            "",
            "LPT1.csv",
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate(name)

    def test_duplicate_target(self):
        third = self.files[0].with_name("img11.jpg")
        third.touch()
        with self.assertRaises(ValueError):
            plan([self.files[0], third], Rule("1", ""))

    def test_existing_file(self):
        with self.assertRaises(FileExistsError):
            plan(self.files, Rule("1", "2"))

    def test_modified_file_aborts_batch(self):
        moves = plan(self.files, Rule(prefix="a"))
        self.files[1].write_text("different")
        with self.assertRaises(ValueError):
            execute(moves)
        self.assertTrue(self.files[0].exists())

    def test_rollback(self):
        original = Path.rename

        def fail_second(file, target):
            if file == self.files[1]:
                raise PermissionError
            return original(file, target)

        with (
            patch.object(Path, "rename", fail_second),
            self.assertRaises(PermissionError),
        ):
            execute(plan(self.files, Rule(prefix="a")))
        self.assertTrue(all(path.exists() for path in self.files))

    def test_undo_refuses_occupied_path(self):
        inverse = execute(plan(self.files, Rule(prefix="new-")))
        self.files[0].write_text("unrelated")
        with self.assertRaises(FileExistsError):
            execute(inverse)
        self.assertEqual(self.files[0].read_text(), "unrelated")
