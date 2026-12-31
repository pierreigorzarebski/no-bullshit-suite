import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from inventory import duplicates, inventory
from scan import Cancelled, Scan


class StorageTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "nested").mkdir()
        for filename, content in [
            ("a", b"1234"),
            ("b", b"4321"),
            ("nested/c", b"1234"),
            ("empty", b""),
            ("other", b""),
        ]:
            (self.root / filename).write_bytes(content)
        self.data = inventory(Scan(), self.root)

    def test_map(self):
        self.assertEqual(self.data.sizes[self.root], 12)
        self.assertEqual(self.data.counts[self.root], 5)
        self.assertEqual(self.data.sizes[self.root / "nested"], 4)
        self.assertEqual(sum(f.size for f in self.data.children(self.root)), 12)

    def test_byte_comparison_even_if_digest_is_identical(self):
        with patch("inventory.digest", return_value=b"same"):
            groups = duplicates(Scan(), self.data.files)
        self.assertEqual(len(groups), 1)
        self.assertEqual({f.path.name for f in groups[0]}, {"a", "c"})

    def test_ignore_changed(self):
        (self.root / "a").write_bytes(b"edited")
        job = Scan()
        self.assertEqual(duplicates(job, self.data.files), [])
        self.assertEqual(job.skipped, 1)

    def test_distinct_hard_links(self):
        os.link(self.root / "a", self.root / "alias")
        job = Scan()
        data = inventory(job, self.root)
        self.assertEqual(data.sizes[self.root], 12)
        self.assertEqual(job.skipped, 1)
        self.assertEqual(len(duplicates(Scan(), data.files)[0]), 2)

    def test_cancellation(self):
        job = Scan()
        job.stop.set()
        with self.assertRaises(Cancelled):
            duplicates(job, self.data.files)

    def test_avoid_unique_sizes(self):
        (self.root / "larger").write_bytes(b"x" * 400)
        data = inventory(Scan(), self.root)
        job = Scan()
        duplicates(job, data.files)
        self.assertEqual(job.seen, 3)

    def test_map_navigation_and_duplicates(self):
        from main import Disk

        ui = Disk(self.root)
        self.addCleanup(ui.close)
        ui.data = self.data
        ui.current = self.root
        ui.view("Storage")
        ui.open_index(next(i for i, item in enumerate(ui.locations) if item.directory))
        self.assertEqual(ui.current, self.root / "nested")
        ui.parent()
        ui.groups = duplicates(Scan(), self.data.files)
        ui.view("Duplicates")
        self.assertEqual(len(ui.locations), 2)
        ui.view("Largest files")
        self.assertEqual(len(ui.locations), 5)
