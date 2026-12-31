import hashlib
import tempfile
import time
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from companions import COMPANIONS, command
from main import Explorer


class BrowserTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.nested = self.root / "folder"
        self.nested.mkdir()
        (self.root / "first.md").write_text("first")
        (self.root / "second.txt").write_text("second")
        self.ui = Explorer(self.root)
        self.addCleanup(self.ui.destroy)
        self.wait()

    def wait(self):
        deadline = time.monotonic() + 5
        self.ui.update()
        while self.ui.pane.loading and time.monotonic() < deadline:
            self.ui.update()
            time.sleep(0.02)
        self.assertFalse(self.ui.pane.loading)

    def test_tab_histories(self):
        self.ui.pane.load(self.nested)
        self.wait()
        self.ui.add_tab()
        self.wait()
        self.assertFalse(self.ui.pane.history.previous)
        self.ui.close_tab()
        self.wait()
        self.ui.history(-1)
        self.wait()
        self.assertEqual(self.ui.path, self.root)
        self.ui.history(1)
        self.wait()
        self.assertEqual(self.ui.path, self.nested)

    def test_failed_navigation_preserves_view(self):
        self.ui.pane.load(self.root / "missing")
        self.wait()
        self.assertEqual(self.ui.path, self.root)
        self.assertFalse(self.ui.pane.history.previous)
        self.assertTrue(self.ui.pane.error)

    def test_later_request_wins(self):
        self.ui.pane.load(self.nested)
        self.ui.pane.load(self.root)
        self.wait()
        self.assertEqual(len(self.ui.pane.rows), 3)

    def test_replaced_selection(self):
        self.ui.filter.set("first")
        self.ui.pane.tree.selection_set("0")
        (self.root / "first.md").rename(self.root / "previous.md")
        (self.root / "first.md").touch()
        with self.assertRaises(ValueError):
            self.ui.paths()

    def test_cancel_recycle(self):
        self.ui.pane.tree.selection_set("0")
        with (
            patch("main.messagebox.askyesno", return_value=False),
            patch("main.perform") as perform,
        ):
            self.ui.operate("recycle")
            perform.assert_not_called()
        self.assertTrue(self.nested.exists())

    def test_sorted_filter(self):
        self.ui.pane.order("Size")
        self.ui.pane.order("Size")
        self.assertTrue(self.ui.pane.rows[0].folder)
        self.assertEqual(self.ui.pane.rows[1].size, 6)
        self.ui.filter.set(".MD")
        self.assertEqual(len(self.ui.pane.rows), 1)

    def test_new_folder(self):
        with patch("main.simpledialog.askstring", return_value="New"):
            self.ui.new_folder()
        self.wait()
        self.assertTrue((self.root / "New").is_dir())

    def test_companion_arguments(self):
        from desktop import BASE

        self.ui.filter.set(".md")
        self.ui.pane.tree.selection_set("0")
        with patch("main.launch") as run:
            self.ui.companion("rename")
            run.assert_called_with(
                BASE, "nbs-rename", ["--files", self.root / "first.md"]
            )
            for slug in ("disk", "search"):
                self.ui.companion(slug)
                run.assert_called_with(BASE, "nbs-" + slug, ["--folder", self.root])

    def test_verify_companion(self):
        slug = "nbs-rename"
        for frozen in (True, False):
            mode = "exe" if frozen else "pyz"
            where = (
                self.root / "apps" / slug
                if frozen
                else self.root / "source" / slug / COMPANIONS[slug]["version"]
            )
            where.mkdir(parents=True)
            file = where / f"{slug}.{mode}"
            file.write_bytes(b"fixture")
            with self.assertRaises(ValueError):
                command(self.root, slug, [], frozen)
            with patch.dict(
                COMPANIONS[slug], {mode: hashlib.sha256(b"fixture").hexdigest()}
            ):
                cmd = command(self.root, slug, ["--files", "a b"], frozen)
                self.assertEqual(cmd[-3:], [str(file), "--files", "a b"])
                if not frozen:
                    self.assertIn("-I", cmd)
