"""A local file finder with incremental results and explicit cancellation."""

import argparse
import tkinter as tk
from pathlib import Path
from queue import Empty
from tkinter import ttk

from desktop import Window, button, colors, entry, label, row, table
from query import Query, search
from reveal import reveal
from scan import Scan, size_text

PAGE = 250


class Search(Window):
    def __init__(self, folder=None):
        super().__init__("Search", "Files and text", 960, 665)
        self.job = None
        self.results = []
        self.page = 0
        self.folder = tk.StringVar(value=str(folder or Path.home()))
        self.pattern = tk.StringVar()
        self.contains = tk.StringVar()
        self.recursive = tk.BooleanVar(value=True)
        self.case = tk.BooleanVar()
        self.status = tk.StringVar(
            value="Enter a filename, a pattern such as *.txt, or some text."
        )
        bar = row(self.body, pady=(0, 12))
        label(bar, "Folder", bold=True).pack(side="left", padx=(0, 12))
        location = entry(bar, self.folder)
        location.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 10))
        button(bar, "Browse…", self.choose).pack(side="right")
        fields = row(self.body)
        fields.columnconfigure((0, 1), weight=1, uniform="field")
        for i, (name, var) in enumerate(
            [
                ("File name or pattern", self.pattern),
                ("Text inside the file", self.contains),
            ]
        ):
            label(fields, name, bold=True).grid(
                row=0, column=i, sticky="w", pady=(0, 6)
            )
            box = entry(fields, var)
            box.grid(row=1, column=i, sticky="ew", padx=(0, 12), ipady=6)
            box.bind("<Return>", lambda _: self.start())
            if i == 0:
                self.query_box = box
        self.go = button(fields, "Search", self.start, primary=True)
        self.go.grid(row=1, column=2)
        choices = row(self.body, pady=(12, 16))
        ttk.Checkbutton(
            choices, text="Include subfolders", variable=self.recursive
        ).pack(side="left")
        ttk.Checkbutton(choices, text="Match case", variable=self.case).pack(
            side="left", padx=14
        )
        self.count = label(choices, "0 matches", bold=True)
        self.count.pack(side="right")
        foot = row(self.body, side="bottom", pady=(12, 0))
        button(foot, "Show in folder", self.show_file).pack(side="right")
        button(foot, "Copy path", self.copy).pack(side="right", padx=8)
        label(
            foot,
            textvariable=self.status,
            wraplength=460,
            justify="left",
            color=colors.muted,
        ).pack(side="left")
        self.pager = row(self.body, side="bottom")
        self.prev = button(self.pager, "Previous", lambda: self.change_page(-1))
        self.next = button(self.pager, "Next", lambda: self.change_page(1))
        self.page_number = label(self.pager)
        self.tree = table(
            self.body, [("File", 315), ("Folder", 300), ("Line", 80), ("Size", 110)]
        )
        self.tree.bind("<Double-1>", self.show_file)
        self.tree.bind("<Return>", self.show_file)
        self.bind("<Escape>", lambda _: self.cancel())
        self.bind("<Control-l>", lambda _: location.focus_set())
        self.bind("<Control-f>", lambda _: self.query_box.focus_set())
        self.query_box.focus_set()
        self.protocol("WM_DELETE_WINDOW", self.close)

    def choose(self):
        from tkinter import filedialog

        path = filedialog.askdirectory(initialdir=self.folder.get())
        if path:
            self.folder.set(path)

    def start(self):
        if self.job:
            self.cancel()
            return
        if not self.folder.get().strip() or not (
            self.pattern.get() or self.contains.get()
        ):
            self.status.set("Choose a folder and enter a filter. Use * for all files.")
            return
        query = Query(
            self.pattern.get(),
            self.contains.get(),
            self.case.get(),
            self.recursive.get(),
        )
        try:
            self.root_path = Path(self.folder.get()).expanduser().absolute()
        except (OSError, RuntimeError) as exc:
            self.status.set(str(exc))
            return
        self.results = []
        self.page = 0
        self.render()
        self.status.set("Searching…")
        self.go.config(text="Cancel")
        job = self.job = Scan()
        job.start(search, self.root_path, query)
        self.after(30, lambda: self.poll(job))

    def poll(self, job):
        # A previous scan may have outstanding callbacks after Cancel and Search.
        if self.job is not job:
            return
        changed = False
        try:
            for _ in range(10):
                kind, value = job.events.get_nowait()
                if kind == "rows":
                    self.results.extend(value)
                    changed = True
                else:
                    self.status.set(value)
                    if kind in ("done", "error"):
                        self.go.config(text="Search")
                        self.job = None
                        break
        except Empty:
            pass
        if changed:
            self.render()
        if self.job:
            self.after(40, lambda: self.poll(job))

    def cancel(self):
        if self.job:
            self.job.stop.set()
            self.job = None
            self.status.set("Cancelled. Partial results are still available.")
            self.go.config(text="Search")

    def close(self):
        self.cancel()
        self.destroy()

    def change_page(self, step):
        self.page += step
        self.tree.delete(*self.tree.get_children())
        self.render()

    def render(self):
        count = len(self.results)
        self.count.config(text="1 match" if count == 1 else f"{count:,} matches")
        start = self.page * PAGE
        if not count:
            self.tree.delete(*self.tree.get_children())
        for i in range(start + len(self.tree.get_children()), min(start + PAGE, count)):
            file, line = self.results[i]
            parent = file.path.parent.relative_to(self.root_path)
            self.tree.insert(
                "",
                "end",
                iid=str(i),
                values=(file.path.name, str(parent), line or "—", size_text(file.size)),
            )
        if count > PAGE:
            self.prev.pack(side="left", pady=(8, 0))
            self.page_number.pack(side="left", padx=8)
            self.next.pack(side="left", pady=(8, 0))
            self.prev.config(state="normal" if start else "disabled")
            self.next.config(state="normal" if start + PAGE < count else "disabled")
            self.page_number.config(
                text=f"{self.page + 1} / {(count + PAGE - 1) // PAGE}"
            )
        else:
            for widget in self.pager.winfo_children():
                widget.pack_forget()

    def selected(self):
        if self.tree.selection():
            return self.results[int(self.tree.selection()[0])][0].path
        self.status.set("Select a result first.")

    def show_file(self, event=None):
        if path := self.selected():
            reveal(path)

    def copy(self):
        if path := self.selected():
            self.clipboard_clear()
            self.clipboard_append(str(path))
            self.status.set("Path copied.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--smoke-test", action="store_true", help=argparse.SUPPRESS)
    Search(parser.parse_args().folder).run()
