"""Search NBS and local Start menu shortcuts without interpreting shell commands."""

import os
import tkinter as tk
from pathlib import Path
from urllib.parse import quote

from desktop import colors, label, row, table
from formula import result
from kit import Panel, action, card, field, selection


def shortcuts():
    items = []
    for base in ("APPDATA", "ProgramData"):
        if root := os.environ.get(base):
            start = Path(root) / "Microsoft/Windows/Start Menu/Programs"
            items.extend(
                (p.stem, "Windows", p) for p in start.rglob("*.lnk") if p.is_file()
            )
    return sorted(items, key=lambda item: item[0].casefold())


class Launcher(Panel):
    def __init__(self, folder=None):
        super().__init__("Launcher", "Apps and quick calculations", folder, 920, 650)
        self.windows = []
        self.builtins = []
        if hasattr(self, "suite"):
            self.builtins = [
                (a.name, "NBS", a.slug)
                for a in self.suite.apps.values()
                if a.slug != "nbs-launcher"
            ]
        self.query = tk.StringVar()
        top = card(self.body, fill="x", pady=(0, 12))
        bar = row(top)
        self.box = field(bar, self.query, 30, True)
        self.primary = action(bar, "Open", self.go, True)
        action(bar, "Find files", self.search)
        action(bar, "Refresh", self.reload)
        self.hint = label(top, "", 13, bold=True)
        self.hint.pack(anchor="w", pady=(10, 0))
        self.listing = table(
            self.body, [("Name", 340), ("Source", 100), ("Location", 300)]
        )
        self.query.trace_add("write", self.update_list)
        self.box.bind("<Return>", lambda _: self.go())
        self.box.bind("<Down>", lambda _: self.listing.focus_set())
        self.listing.bind("<Double-1>", lambda _: self.go())
        self.listing.bind("<Return>", lambda _: self.go())
        self.box.focus_set()
        self.update_list()
        self.reload()

    def reload(self):
        def ready(found):
            self.windows = found
            self.update_list()

        self.task(shortcuts, ready, "Reading Start menu shortcuts…")

    def update_list(self, *_):
        query = self.query.get().strip()
        self.listing.delete(*self.listing.get_children())
        self.entries = []
        answer = result(query)
        self.primary.configure(text="Copy" if answer else "Open")
        if answer:
            self.entries.append((answer, "Copy result", None))
        self.hint.configure(
            text=f"= {answer}"
            if answer
            else "Try  (125 + 35) / 4     ·     12 mi to km     ·     72 F to C",
            fg=colors.positive if answer else colors.muted,
        )
        words = query.casefold().split()
        for name, source, key in self.builtins + self.windows:
            if all(word in f"{source} {name}".casefold() for word in words):
                self.entries.append((name, source, key))
        for i, (name, source, key) in enumerate(self.entries):
            detail = (
                key.parent.name
                if source == "Windows"
                else "Inside the suite"
                if source == "NBS"
                else "Enter to copy"
            )
            self.listing.insert("", "end", iid=str(i), values=(name, source, detail))
        if self.entries:
            self.listing.selection_set("0")
            self.listing.focus("0")
        self.status.set(
            f"{len(self.entries)} result{'s' if len(self.entries) != 1 else ''}   ·   Enter to open or copy   ·   Find files passes your query to Search"
        )

    def go(self):
        index = selection(self.listing)
        if index is None:
            self.search()
            return
        name, source, key = self.entries[int(index)]
        if source == "NBS":
            self.suite.open(key)
        elif source == "Windows":
            try:
                os.startfile(key)
            except OSError as exc:
                self.status.set(str(exc))
        else:
            self.copy(name)

    def search(self):
        if hasattr(self, "suite"):
            if "nbs-search" not in self.suite.apps:
                self.status.set(
                    "Search is unavailable. Reopen NBS to retry downloading it."
                )
                return
            self.suite.open("nbs-search")
            view = self.suite.views.get("nbs-search")
            if view and view.job is None:
                view.pattern.set(self.query.get())
                view.query_box.focus_set()
        else:
            try:
                os.startfile("search-ms:query=" + quote(self.query.get(), safe=""))
            except OSError as exc:
                self.status.set(str(exc))


if __name__ == "__main__":
    Launcher().run()
