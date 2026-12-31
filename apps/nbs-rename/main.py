"""Preview file names, confirm the batch and keep one in-memory undo."""

import argparse
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from batch import Rule, execute, plan
from desktop import Window, button, colors, entry, label, row, table


def selection(paths):
    files = list(dict.fromkeys(Path(path).absolute() for path in paths))
    if len({file.parent for file in files}) > 1:
        raise ValueError("Choose files from a single folder.")
    if any(file.is_symlink() or not file.is_file() for file in files):
        raise ValueError("Choose existing regular files.")
    return sorted(files, key=lambda path: path.name.casefold())


class Rename(Window):
    def __init__(self, files=()):
        super().__init__("Rename", "Batch file names", 860, 570)
        self.files = list(files)
        self.moves = []
        self.undo = []
        self.number = tk.BooleanVar()
        bar = row(self.body, pady=(0, 16))
        button(bar, "Choose files…", self.choose).pack(side="left")
        self.folder = label(bar, "Choose files from one folder.", color=colors.muted)
        self.folder.pack(side="left", padx=16)
        ttk.Checkbutton(
            bar, text="Add 001, 002, …", variable=self.number, command=self.refresh
        ).pack(side="right")
        fields = row(self.body, pady=(0, 20))
        self.values = []
        for index, title in enumerate(["Find", "Replace with", "Prefix", "Suffix"]):
            fields.columnconfigure(index, weight=1, uniform="field")
            gap = (0, 12) if index < 3 else 0
            label(fields, title, bold=True).grid(
                row=0, column=index, sticky="w", pady=(0, 6)
            )
            variable = tk.StringVar()
            self.values.append(variable)
            entry(fields, variable, 12).grid(
                row=1, column=index, sticky="ew", padx=gap, ipady=5
            )
            variable.trace_add("write", self.refresh)
        self.prefix = self.values[2]
        foot = row(self.body, side="bottom", pady=(16, 0))
        self.apply = button(foot, "Rename files", self.confirm, primary=True)
        self.apply.pack(side="right")
        self.revert = button(foot, "Undo batch", self.reverse)
        self.revert.pack(side="right", padx=8)
        self.status = label(
            foot, color=colors.muted, anchor="w", justify="left", wraplength=390
        )
        self.status.pack(side="left")
        self.tree = table(self.body, [("Current name", 380), ("New name", 380)])
        self.refresh()

    def choose(self):
        paths = filedialog.askopenfilenames(title="Choose files to rename")
        if paths:
            try:
                self.files = selection(paths)
            except (OSError, ValueError) as exc:
                return messagebox.showwarning("Check selection", str(exc))
            self.refresh()

    def refresh(self, *_):
        rule = Rule(*(v.get() for v in self.values), self.number.get())
        self.tree.delete(*self.tree.get_children())
        self.moves = []
        if self.files:
            self.folder.config(text=self.files[0].parent.name)
        for index, path in enumerate(self.files, 1):
            self.tree.insert("", "end", values=(path.name, rule.name(path, index)))
        try:
            self.moves = plan(self.files, rule)
            count = len(self.moves)
            info = (
                f"{count} of {len(self.files)} names will change."
                if self.files
                else "Extensions are preserved."
            )
            self.status.config(text=info, fg=colors.muted)
        except (ValueError, OSError) as exc:
            self.status.config(text=str(exc), fg=colors.error)
        self.apply.config(state="normal" if self.moves else "disabled")
        self.revert.config(state="normal" if self.undo else "disabled")

    def confirm(self):
        if not self.moves or not messagebox.askyesno(
            "Confirm batch", f"Rename {len(self.moves)} files as shown?"
        ):
            return
        try:
            self.undo = execute(self.moves)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Could not rename files", str(exc))
        else:
            changed = {move.source: move.target for move in self.moves}
            self.files = [changed.get(file, file) for file in self.files]
            self.number.set(False)
            for variable in self.values:
                variable.set("")
        self.refresh()

    def reverse(self):
        if not self.undo or not messagebox.askyesno(
            "Undo batch",
            f"Restore {len(self.undo)} names in {self.undo[0].source.parent}?",
        ):
            return
        try:
            execute(self.undo)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Could not restore file names", str(exc))
        else:
            self.files = [move.target for move in reversed(self.undo)]
            self.undo = []
        self.refresh()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--files",
        type=Path,
        nargs="+",
        default=[],
        help="Open a preview with these files selected",
    )
    parser.add_argument("--smoke-test", action="store_true", help=argparse.SUPPRESS)
    try:
        selected = selection(parser.parse_args().files)
    except (OSError, ValueError) as error:
        messagebox.showerror("NBS Rename", str(error))
    else:
        Rename(selected).run()
