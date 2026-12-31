"""Helpers for locating a selected result without executing it."""

import os
import subprocess
from pathlib import Path
from tkinter import messagebox


def reveal(path):
    if not path.exists():
        messagebox.showwarning(
            "File unavailable", "This file has moved or is no longer accessible."
        )
        return
    try:
        # Windows Explorer expects a comma after /select. Keep the path a separate
        # argument so spaces and metacharacters aren't interpreted by a shell.
        subprocess.Popen(
            [
                str(Path(os.environ["SystemRoot"]) / "explorer.exe"),
                "/select,",
                str(path),
            ]
        )
    except OSError as exc:
        messagebox.showerror("Could not show file", str(exc))
