"""Exercise the actual Tk form without reading or writing a personal library."""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

import desktop
from main import Learn


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class AppearanceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name)
        prefs = patch.multiple(desktop, BASE=base, PREFERENCE=base / "appearance.txt")
        prefs.start()
        self.addCleanup(prefs.stop)
        self.window = Learn()
        self.addCleanup(self.window.destroy)
        self.addCleanup(self.window.library.db.close)
        self.window.update()

    def test_theme_switch_preserves_edit(self):
        window = self.window
        window.edit()
        field = next(w for w in descendants(window) if isinstance(w, tk.Text))
        field.insert("1.0", "Draft")
        old = field["bg"]
        window.switch_theme()
        self.assertNotEqual(field["bg"], old)
        self.assertEqual(field.get("1.0", "end-1c"), "Draft")
        window.switch_theme()
        self.assertEqual(field["bg"], old)

    def test_rate_after_switch(self):
        window = self.window
        window.library.save("World", "Capital of Peru?", "Lima")
        window.study(window.library.cards()[0])

        def click(text):
            btn = next(
                w
                for w in descendants(window)
                if isinstance(w, tk.Button) and w["text"].startswith(text)
            )
            btn.invoke()

        window.update()
        click("Show answer")
        window.switch_theme()
        click("Good")
        self.assertEqual(window.library.cards()[0]["interval"], 2880)
        window.switch_theme()
