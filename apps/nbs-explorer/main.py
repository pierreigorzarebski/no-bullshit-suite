"""Tabbed Windows folder browser with optional NBS companion tools."""

import argparse
import os
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from companions import launch
from desktop import BASE, Window, button, colors, entry, label, row
from operations import child, perform
from pane import Pane


class Explorer(Window):
    def __init__(self, folder=None):
        super().__init__("Explorer", "File manager", 1080, 685)
        self.address = tk.StringVar()
        self.filter = tk.StringVar()
        self.note = tk.StringVar()
        self.last_path = None
        self.busy = False
        nav = row(self.body, pady=(0, 12))
        self.back = button(nav, "←", lambda: self.history(-1))
        self.back.pack(side="left")
        self.forward = button(nav, "→", lambda: self.history(1))
        self.forward.pack(side="left", padx=4)
        button(nav, "Up", lambda: self.pane.load(self.path.parent)).pack(side="left")
        button(nav, "Browse…", self.choose).pack(side="right")
        button(nav, "Go", self.go).pack(side="right", padx=(0, 6))
        self.location = entry(nav, self.address)
        self.location.pack(side="left", fill="x", expand=True, ipady=6, padx=10)
        self.location.bind("<Return>", self.go)

        bar = row(self.body, pady=(0, 16))
        button(bar, "+  Tab", self.add_tab).pack(side="left")
        button(bar, "Close tab", self.close_tab).pack(side="left", padx=6)
        button(bar, "Refresh", self.reload).pack(side="left")
        button(bar, "Search", lambda: self.companion("search"), primary=True).pack(
            side="right"
        )
        button(bar, "Disk", lambda: self.companion("disk")).pack(
            side="right", padx=(6, 8)
        )
        self.quick = entry(bar, self.filter, 17)
        self.quick.pack(side="right", ipady=5, padx=(8, 10))
        label(bar, "Filter", color=colors.muted).pack(side="right")
        self.filter.trace_add("write", self.filter_rows)

        status = row(self.body, side="bottom", pady=(14, 0))
        label(
            status,
            textvariable=self.note,
            anchor="w",
            justify="left",
            color=colors.muted,
            wraplength=800,
        ).pack(side="left")
        button(status, "Copy path", self.copy_path).pack(side="right")
        tools = row(self.body, side="bottom", pady=(12, 0))
        for title, command in [
            ("New folder", self.new_folder),
            ("Copy to…", lambda: self.operate("copy")),
            ("Move to…", lambda: self.operate("move")),
            ("Rename", self.rename),
            ("Batch rename", lambda: self.companion("rename")),
            ("Recycle…", lambda: self.operate("recycle")),
        ]:
            button(tools, title, command).pack(side="left", padx=(0, 6))
        self.tabs = ttk.Notebook(self.body)
        self.tabs.pack(expand=True, fill="both")
        self.tabs.bind("<<NotebookTabChanged>>", self.switched)
        self.bind("<<AppearanceChanged>>", self.style_tabs)
        self.style_tabs()
        self.add_tab(folder or Path.home())
        self.bind("<Control-t>", lambda _: self.add_tab())
        self.bind("<Control-w>", lambda _: self.close_tab())
        self.bind("<Control-l>", lambda _: self.focus_field(self.location))
        self.bind("<Control-f>", lambda _: self.focus_field(self.quick))
        self.bind("<Alt-Left>", lambda _: self.history(-1))
        self.bind("<Alt-Right>", lambda _: self.history(1))
        self.bind("<Alt-Up>", lambda _: self.pane.load(self.path.parent))
        self.bind("<F5>", lambda _: self.reload())
        self.bind("<F2>", lambda _: self.rename())
        self.bind("<Control-Shift-N>", lambda _: self.new_folder())

    def style_tabs(self, _=None):
        self.style.configure("TNotebook.Tab", padding=(14, 8), font=("Segoe UI", 10))
        self.style.map(
            "TNotebook.Tab", padding=[("selected", (14, 8)), ("!selected", (14, 8))]
        )
        self.style.map(
            "TNotebook.Tab",
            background=[
                ("selected", colors.surface),
                ("active", colors.hover),
                ("!selected", colors.control),
            ],
            foreground=[("selected", colors.text), ("!selected", colors.muted)],
        )

    @property
    def pane(self):
        return self.tabs.nametowidget(self.tabs.select())

    @property
    def path(self):
        return self.pane.history.path

    def add_tab(self, folder=None):
        folder = folder or self.path
        pane = Pane(self.tabs, folder, self.changed, self.open)
        self.tabs.add(pane, text=folder.name or str(folder))
        self.tabs.select(pane)
        pane.tree.bind("<Delete>", lambda _: self.operate("recycle"))
        pane.tree.bind("<BackSpace>", lambda _: self.history(-1))
        pane.load(folder)

    def close_tab(self):
        if len(self.tabs.tabs()) > 1:
            pane = self.pane
            self.tabs.forget(pane)
            pane.destroy()
        else:
            self.note.set("This is the last tab.")

    def switched(self, _):
        if self.tabs.select():
            self.last_path = None
            self.changed(self.pane)
            self.pane.tree.focus_set()

    def changed(self, pane):
        if not self.tabs.select() or pane is not self.pane:
            return
        if self.last_path != (pane, self.path):
            self.last_path = (pane, self.path)
            self.address.set(str(self.path))
            self.filter.set(pane.query)
            title = self.path.name or str(self.path)
            self.tabs.tab(pane, text=title if len(title) < 26 else title[:24] + "…")
        self.back.config(state="normal" if pane.history.previous else "disabled")
        self.forward.config(state="normal" if pane.history.upcoming else "disabled")
        info = f"{len(pane.rows):,} items    /    {len(pane.selected())} selected"
        if pane.skipped:
            info += f"    /    {pane.skipped} unavailable"
        self.note.set("Reading folder…" if pane.loading else pane.error or info)

    def focus_field(self, box):
        box.focus_set()
        box.select_range(0, "end")
        return "break"

    def filter_rows(self, *_):
        if self.tabs.select() and self.pane.query != self.filter.get():
            self.pane.query = self.filter.get()
            self.pane.draw()

    def history(self, step):
        items = self.pane.history.previous if step < 0 else self.pane.history.upcoming
        if items:
            self.pane.load(items[-1], step)

    def go(self, _=None):
        try:
            requested = Path(self.address.get().strip().strip('"')).expanduser()
            self.pane.load(Path(os.path.abspath(self.path / requested)))
        except (ValueError, RuntimeError, OSError) as exc:
            self.note.set(str(exc))

    def choose(self):
        path = filedialog.askdirectory(initialdir=self.path)
        if path:
            self.pane.load(Path(path))

    def reload(self):
        self.address.set(str(self.path))
        self.pane.load(self.path)

    def paths(self):
        if self.pane.loading:
            raise ValueError("Wait for this folder to finish loading.")
        if self.pane.error:
            raise ValueError("Refresh the folder after a navigation error.")
        items = self.pane.selected()
        if not items:
            raise ValueError("Select an item first.")
        for item in items:
            item.check()
        return [item.path for item in items]

    def open(self, event):
        if event.type == tk.EventType.ButtonPress and not self.pane.tree.identify_row(
            event.y
        ):
            return
        try:
            (path,) = self.paths()
            if path.is_dir():
                self.pane.load(path)
            else:
                os.startfile(path)
        except (OSError, ValueError) as exc:
            self.note.set(
                str(exc)
                if len(self.pane.selected()) <= 1
                else "Open one item at a time."
            )

    def new_folder(self):
        if self.pane.loading or self.pane.error:
            return
        name = simpledialog.askstring(
            "New folder", f"Create a folder in {self.path}", parent=self
        )
        if name:
            try:
                child(self.path, name).mkdir()
                self.reload()
            except (OSError, ValueError) as exc:
                messagebox.showwarning("Could not create folder", str(exc))

    def copy_path(self):
        files = self.pane.selected()
        text = "\n".join(str(f.path) for f in files) or str(self.path)
        self.clipboard_clear()
        self.clipboard_append(text)
        self.note.set(
            "Path copied." if len(files) <= 1 else f"Copied {len(files)} paths."
        )

    def rename(self):
        try:
            files = self.paths()
            if len(files) != 1:
                return self.companion("rename")
            file = files[0]
            name = simpledialog.askstring(
                "Rename", "New name", initialvalue=file.name, parent=self
            )
            if name and name != file.name:
                self.pane.selected()[0].check()
                file.rename(child(file.parent, name))
                self.reload()
        except (OSError, ValueError) as exc:
            messagebox.showwarning("Could not rename", str(exc))

    def operate(self, action):
        if self.busy:
            return
        self.busy = True
        try:
            paths = self.paths()
            destination = None
            if action == "recycle":
                preview = "\n".join(p.name for p in paths[:5])
                if len(paths) > 5:
                    preview += f"\n… and {len(paths) - 5} more"
                if not messagebox.askyesno(
                    "Confirm removal",
                    f"Send {len(paths)} items from {self.path} to the Recycle Bin?\n\n{preview}\n\nIf Windows cannot recycle these items, cancel any permanent deletion prompt.",
                    default="no",
                ):
                    return
            else:
                folder = filedialog.askdirectory(
                    title=f"{action.title()} {len(paths)} items to…",
                    initialdir=self.path,
                    mustexist=True,
                )
                if not folder:
                    return
                destination = Path(folder)
            if paths != self.paths():
                raise ValueError("Selection changed. Review it and try again.")
            complete = perform(action, paths, destination, self.winfo_id())
            self.reload()
            if not complete:
                messagebox.showinfo(
                    "Operation interrupted",
                    "Some items may already have changed. Check both folders before retrying.",
                )
        except (OSError, ValueError) as exc:
            messagebox.showwarning("Could not complete the operation", str(exc))
        finally:
            self.busy = False

    def companion(self, name):
        try:
            args = (
                ["--files", *self.paths()]
                if name == "rename"
                else ["--folder", self.path]
            )
            launch(BASE, "nbs-" + name, args)
            self.note.set("Press F5 to refresh after making changes.")
        except (OSError, ValueError) as exc:
            messagebox.showinfo("NBS companion", str(exc))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--smoke-test", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    initial = args.folder.absolute() if args.folder else None
    Explorer(Path.cwd() if args.smoke_test else initial).run()
