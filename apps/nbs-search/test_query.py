import tempfile
import time
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from query import Query, first_line, search
from scan import Cancelled, Scan


class QueryTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "résumé.txt"
        self.path.write_bytes("first\nsecond\nStraße 😀 café".encode())

    def test_patterns(self):
        self.assertTrue(Query("*.TXT").matches(self.path.name))
        self.assertFalse(Query("*.TXT", case=True).matches(self.path.name))
        self.assertTrue(Query("sum").matches(self.path.name))

    def test_multibyte_boundary(self):
        for size in (1, 2, 7, 10, 1024):
            with patch("query.CHUNK", size):
                self.assertEqual(
                    first_line(Scan(), self.path, Query(text="STRASSE 😀 café")), 3
                )
                self.assertIsNone(
                    first_line(Scan(), self.path, Query(text="strasse", case=True))
                )

    def test_utf16(self):
        self.path.write_bytes("a\n東京".encode("utf-16"))
        self.assertEqual(first_line(Scan(), self.path, Query(text="東京")), 2)

    def test_binary_skipped(self):
        self.path.write_bytes(b"abc\x00")
        job = Scan()
        search(job, self.root, Query(text="abc"))
        self.assertEqual(job.skipped, 1)

    def test_no_content_read_for_name_only(self):
        with patch.object(Path, "open", side_effect=AssertionError):
            self.assertEqual(first_line(Scan(), self.path, Query()), 0)

    def test_recursive_option(self):
        (self.root / "sub").mkdir()
        (self.root / "sub" / "another").touch()
        self.assertEqual(len(list(Scan().files(self.root, False))), 1)
        self.assertEqual(len(list(Scan().files(self.root))), 2)

    def test_cancel_inside_file(self):
        job = Scan()
        job.stop.set()
        with self.assertRaises(Cancelled):
            first_line(job, self.path, Query(text="café"))

    def test_window_pagination_and_restart(self):
        from main import Search

        for i in range(260):
            (self.root / f"{i}.txt").touch()
        ui = Search(self.root)
        self.addCleanup(ui.close)
        ui.pattern.set("*")
        ui.start()
        ui.cancel()
        ui.start()
        deadline = time.monotonic() + 5
        while ui.job and time.monotonic() < deadline:
            ui.update()
            time.sleep(0.01)
        self.assertIsNone(ui.job)
        self.assertEqual(len(ui.results), 261)
        ui.next.invoke()
        self.assertEqual(len(ui.tree.get_children()), 11)
