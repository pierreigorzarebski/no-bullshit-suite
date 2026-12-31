import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import schedule
from vault import indices, read, recover, safe_relative, snapshot


class BackupTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        # Windows runners may expose TEMP through the 8.3 alias RUNNER~1.
        # Compare the same canonical spelling that snapshot() returns.
        self.root = Path(temp.name).resolve()
        self.source = self.root / "project"
        self.drive = self.root / "drive"
        self.drive.mkdir()
        (self.source / "empty").mkdir(parents=True)
        self.file = self.source / "日本語.txt"
        self.file.write_bytes(b"first version")

    def snapshot(self):
        return snapshot(self.source, self.drive)

    def test_roundtrip(self):
        old = self.snapshot()
        self.file.write_bytes(b"second version")
        new = self.snapshot()
        self.file.unlink()
        self.assertEqual(indices(self.drive), [new, old])
        self.assertEqual(recover(old), 1)
        for i, index, data in [(1, old, b"first version"), (2, new, b"second version")]:
            output = self.root / str(i)
            self.assertEqual(recover(index, output), 1)
            self.assertTrue((output / "empty").is_dir())
            self.assertEqual((output / self.file.name).read_bytes(), data)
            with self.assertRaises(FileExistsError):
                recover(index, output)

    def test_deduplicate(self):
        index = self.snapshot()
        (self.source / "extra").write_bytes(self.file.read_bytes())
        self.snapshot()
        self.assertEqual(len(list((index.parent.parent / "objects").iterdir())), 1)

    def test_corruption(self):
        index = self.snapshot()
        obj = next((index.parent.parent / "objects").iterdir())
        obj.write_bytes(b"wrong")
        with self.assertRaises(ValueError):
            recover(index)
        with self.assertRaises(ValueError):
            recover(index, self.root / "out")
        self.assertFalse((self.root / "out").exists())
        with self.assertRaises(ValueError):
            self.snapshot()
        self.assertEqual(indices(self.drive), [index])

    def test_overlapping(self):
        with self.assertRaises(ValueError):
            snapshot(self.source, self.source / "empty")

    def test_malicious_index(self):
        index = self.snapshot()
        data = read(index)
        data["entries"][0]["path"] = "../../evil"
        index.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            recover(index, self.root / "restore")
        self.assertFalse((self.root / "evil").exists())

    def test_unsafe_windows_paths(self):
        for value in (
            "../oops",
            "C:/temp/file",
            "\\server\\file",
            "NUL.data",
            "test./x",
            "folder/COM1",
            "x:secret",
            "/file",
            ".../a",
            "d//x",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                safe_relative(value)

    @patch("schedule.task")
    def test_schedule(self, task):
        with self.assertRaises(ValueError):
            schedule.register(self.root, self.source, self.drive, "29:01")
        task.assert_not_called()
        schedule.register(self.root, self.source, self.drive, "09:30")
        job = schedule.load_job(self.root)
        self.assertIn("/IT", task.call_args.args)
        self.assertIn("--scheduled", task.call_args.args[-1])
        self.assertEqual(schedule.run_job(self.root), 0)
        self.assertEqual(recover(indices(self.drive)[0]), 1)
        schedule.unregister(self.root)
        task.assert_called_with("/Delete", "/TN", job["name"], "/F")
        self.assertIsNone(schedule.load_job(self.root))

    @patch("schedule.task", side_effect=OSError("denied"))
    def test_scheduler_rejection(self, task):
        with self.assertRaises(OSError):
            schedule.register(self.root, self.source, self.drive, "09:30")
        self.assertIsNone(schedule.load_job(self.root))

    def test_failed_write(self):
        with (
            patch("vault.stream", side_effect=OSError("disk full")),
            self.assertRaises(OSError),
        ):
            self.snapshot()
        self.assertFalse(indices(self.drive))
