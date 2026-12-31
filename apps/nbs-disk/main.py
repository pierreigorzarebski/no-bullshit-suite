"""A navigable map of logical file sizes. Reading file contents is opt-in."""

import argparse
import tkinter as tk
from pathlib import Path
from queue import Empty
from tkinter import filedialog

from desktop import Window, brand, button, colors, entry, label, row, table
from inventory import duplicates, inventory
from reveal import reveal
from scan import Scan, size_text

PAGE = 200


class Disk(Window):
    def __init__(self, folder=None):
        super().__init__("Disk", "Storage analysis", 990, 680)
        self.folder = tk.StringVar(value=str(folder or Path.home()))
        self.status = tk.StringVar(
            value="Choose a folder to map its contents. No files are modified."
        )
        self.job = self.data = self.groups = None
        self.mode = "Storage"
        self.locations = []
        self.page = 0
        bar = row(self.body, pady=(0, 14))
        self.go = button(bar, "Scan folder", self.start, primary=True)
        self.go.pack(side="right")
        button(bar, "Browse…", self.choose).pack(side="right", padx=8)
        box = entry(bar, self.folder)
        box.pack(side="left", fill="x", expand=True, ipady=6)
        box.bind("<Return>", lambda _: self.start())
        controls = row(self.body, pady=(0, 14))
        self.views = []
        for title in ("Storage", "Largest files", "Duplicates"):
            b = button(controls, title, lambda t=title: self.view(t))
            b.pack(side="left", padx=(0, 6))
            self.views.append(b)
        self.total = label(controls, "No scan yet", 14, bold=True)
        self.total.pack(side="right")
        self.chart = tk.Canvas(
            self.body, highlightthickness=0, height=68, bg=colors.surface
        )
        self.chart.pack(fill="x")
        self.chart.bind("<Configure>", lambda _: self.paint())
        self.bind("<<AppearanceChanged>>", lambda _: self.paint())
        path_bar = row(self.body, pady=(12, 10))
        self.up = button(path_bar, "Up", self.parent)
        self.up.pack(side="left", padx=(0, 10))
        self.location = label(path_bar, "Storage", bold=True, anchor="w")
        self.location.pack(side="left", fill="x", expand=True)
        footer = row(self.body, side="bottom", pady=(12, 0))
        button(footer, "Show in folder", self.open_row).pack(side="right")
        self.next = button(footer, "Next", lambda: self.change_page(1))
        self.next.pack(side="right", padx=8)
        self.prev = button(footer, "Previous", lambda: self.change_page(-1))
        self.prev.pack(side="right")
        label(
            footer,
            textvariable=self.status,
            color=colors.muted,
            wraplength=460,
            justify="left",
        ).pack(side="left")
        self.tree = table(
            self.body, [("Name", 340), ("Size", 130), ("Files", 100), ("Details", 290)]
        )
        self.tree.bind("<Double-1>", self.open_row)
        self.tree.bind("<Return>", self.open_row)
        self.bind("<Escape>", lambda _: self.cancel())
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.controls()

    def choose(self):
        path = filedialog.askdirectory(initialdir=self.folder.get())
        if path:
            self.folder.set(path)

    def controls(self):
        self.go.config(text="Cancel" if self.job else "Scan folder")
        for btn in self.views:
            btn.config(state="disabled" if self.job or not self.data else "normal")
        self.views[2].config(
            text="Check duplicates" if self.groups is None else "Duplicates"
        )
        self.up.config(
            state="normal"
            if self.data and self.mode == "Storage" and self.current != self.data.root
            else "disabled"
        )
        self.prev.config(state="normal" if self.page else "disabled")
        self.next.config(
            state="normal"
            if (self.page + 1) * PAGE < len(self.locations)
            else "disabled"
        )

    def start(self):
        if self.job:
            self.cancel()
            return
        try:
            if not self.folder.get().strip():
                raise ValueError("Choose a folder.")
            path = Path(self.folder.get()).expanduser().absolute()
        except (ValueError, RuntimeError, OSError) as exc:
            self.status.set(str(exc))
            return
        self.run_scan(inventory, path)

    def run_scan(self, target, value):
        self.status.set(
            "Checking file contents…" if target is duplicates else "Reading sizes…"
        )
        self.job = job = Scan()
        self.controls()
        job.start(target, value)
        self.after(40, lambda: self.poll(job, target))

    def poll(self, job, target):
        if job is not self.job:
            return
        try:
            while True:
                event, value = job.events.get_nowait()
                if event == "progress":
                    self.status.set(value)
                    continue
                self.job = None
                if event == "error":
                    self.status.set(value)
                elif target is inventory:
                    self.groups = None
                    self.data = value
                    self.current = value.root
                    self.status.set(
                        f"{len(value.files):,} files · {job.skipped:,} skipped · Logical sizes"
                    )
                    self.view("Storage")
                else:
                    self.groups = value
                    self.status.set(
                        f"{len(value):,} verified groups · {job.skipped:,} unreadable or changed"
                    )
                    self.view("Duplicates")
                self.controls()
                return
        except Empty:
            self.after(40, lambda: self.poll(job, target))

    def cancel(self):
        if self.job:
            self.job.stop.set()
            self.job = None
            self.status.set("Cancelled. The last completed scan is unchanged.")
            self.controls()

    def close(self):
        self.cancel()
        self.destroy()

    def view(self, mode):
        if mode == "Duplicates" and self.groups is None:
            self.run_scan(duplicates, self.data.files)
            return
        self.mode = mode
        self.page = 0
        if mode == "Storage":
            self.locations = self.data.children(self.current)
            self.location.config(text=f"Storage   /   {self.current}")
            self.total.config(text=size_text(self.data.sizes[self.current]))
        elif mode == "Largest files":
            self.locations = self.data.files
            self.location.config(text=f"Largest files   /   {self.data.root}")
            self.total.config(text=f"{len(self.locations):,} files")
        else:
            self.locations = [(i, f) for i, g in enumerate(self.groups, 1) for f in g]
            size = sum((len(g) - 1) * g[0].size for g in self.groups)
            self.total.config(text=f"{size_text(size)} repeated")
            self.location.config(
                text=f"Duplicates   /   {len(self.groups):,} verified groups"
            )
        self.change_page(0)

    def change_page(self, step):
        self.page += step
        self.tree.delete(*self.tree.get_children())
        self.tree.heading(
            "Files",
            text={"Storage": "Files", "Largest files": "Rank", "Duplicates": "Group"}[
                self.mode
            ],
        )
        start = self.page * PAGE
        for i, item in enumerate(self.locations[start : start + PAGE], start):
            if self.mode == "Storage":
                file = item
                count = f"{file.count:,}"
                share = file.size / max(self.data.sizes[self.current], 1)
                detail = f"{share:.1%}   ·   " + (
                    "Folder" if item.directory else "File"
                )
            else:
                number, file = item if self.mode == "Duplicates" else (i + 1, item)
                count = f"#{number}"
                detail = str(file.path.parent.relative_to(self.data.root))
            self.tree.insert(
                "",
                "end",
                iid=str(i),
                values=(file.path.name, size_text(file.size), count, detail),
            )
        self.controls()
        self.paint()

    def paint(self):
        chart = self.chart
        chart.delete("all")
        width = chart.winfo_width()
        if not self.data or not self.locations:
            chart.create_text(
                18,
                34,
                anchor="w",
                fill=colors.muted,
                text="No entries in this view."
                if self.data
                else "Scan a folder to compare its largest entries.",
            )
            return
        if self.mode != "Storage":
            text = (
                "Files ordered by size across the entire scan."
                if self.mode == "Largest files"
                else "Group numbers identify byte-for-byte copies. Hard links and empty files are excluded."
            )
            chart.create_text(
                18, 34, anchor="w", fill=colors.text, text=text, width=width - 36
            )
            return
        total = self.data.sizes[self.current]
        if not total:
            return
        # The final segment groups the long tail. Individual rows remain available.
        blocks = [(i, f.path.name, f.size) for i, f in enumerate(self.locations[:7])]
        remainder = total - sum(size for _, _, size in blocks)
        if remainder:
            blocks.append((None, "Other", remainder))
        x = 0
        for index, name, size in blocks:
            w = width * size / total
            bg = (
                (brand.signal, colors.control, colors.border, colors.surface)[
                    (index or 0) % 4
                ]
                if index is not None
                else colors.control
            )
            fg = brand.graphite if bg == brand.signal else colors.text
            if w > 1:
                tag = f"segment{index}"
                chart.create_rectangle(
                    x, 0, x + w - 1, 68, fill=bg, outline="", tags=tag
                )
                if w > 86:
                    limit = max(4, int((w - 23) / (9 * self.scale)))
                    title = name if len(name) <= limit else name[: limit - 1] + "…"
                    chart.create_text(
                        x + 10,
                        22,
                        anchor="w",
                        text=title,
                        font=("Segoe UI", 10, "bold"),
                        fill=fg,
                        tags=tag,
                    )
                    chart.create_text(
                        x + 10, 46, anchor="w", text=size_text(size), fill=fg, tags=tag
                    )
                if index is not None:
                    chart.tag_bind(
                        tag, "<Button-1>", lambda _, i=index: self.open_index(i)
                    )
            x += w

    def parent(self):
        if self.current != self.data.root:
            self.current = self.current.parent
            self.view("Storage")

    def open_index(self, index):
        item = self.locations[index]
        if self.mode == "Storage" and item.directory:
            self.current = item.path
            self.view("Storage")
        else:
            reveal((item[1] if self.mode == "Duplicates" else item).path)

    def open_row(self, event=None):
        if self.tree.selection():
            self.open_index(int(self.tree.selection()[0]))
        else:
            self.status.set("Select a row first.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--smoke-test", action="store_true", help=argparse.SUPPRESS)
    Disk(parser.parse_args().folder).run()
