"""Exercise the actual form and renewal button in a temporary library."""

import tkinter as tk
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from main import Subscriptions


def widgets(parent):
    for child in parent.winfo_children():
        yield child
        yield from widgets(child)


class WindowTest(TestCase):
    def test_create_and_mark_renewed(self):
        with (
            TemporaryDirectory() as folder,
            patch("main.data_directory", return_value=Path(folder)),
        ):
            ui = Subscriptions()
            try:
                ui.edit()
                fields = [w for w in widgets(ui.body) if isinstance(w, tk.Entry)]
                fields[0].insert(0, "Studio")
                fields[1].insert(0, "10.50")
                next(
                    w
                    for w in widgets(ui.body)
                    if isinstance(w, tk.Button) and w["text"] == "Save plan"
                ).invoke()
                ui.listing.selection_set("1")
                ui.update()
                with patch("main.messagebox.askyesno", return_value=True):
                    ui.renew_button.invoke()
                self.assertGreater(ui.plans[1].due, date.today().isoformat())
            finally:
                ui.close()
