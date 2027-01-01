"""Choose windows, arrange them on a display and restore a named layout."""

import os
import tkinter as tk
from tkinter import messagebox, simpledialog

from desktop import colors, label, row, table
from kit import Panel, action, card, choice, read, save
from layouts import match, tile
from surfaces import displays, place, windows


class Windows(Panel):
    def __init__(self, folder=None):
        super().__init__("Windows", "Layouts and displays", folder, 1070, 715)
        self.file = self.directory / "layouts.json"
        self.layouts = read(self.file, {})
        self.undo = []
        self.screen = tk.StringVar()
        self.style_name = tk.StringVar(value="Grid")
        self.name = tk.StringVar(value=next(iter(self.layouts), ""))
        top = card(self.body, fill="x", pady=(0, 12))
        line = row(top)
        label(line, "Move to", bold=True).pack(side="left", padx=(0, 10))
        self.target = choice(line, self.screen, [], 27)
        choice(line, self.style_name, ["Grid", "Columns", "Rows"], 11)
        action(line, "Tile selection", self.arrange, True)
        action(line, "Undo", self.revert)
        action(line, "Displays…", self.settings, side="right")
        lower = row(self.body, side="bottom", pady=(12, 0))
        action(lower, "Save layout", self.store)
        self.menu = choice(lower, self.name, list(self.layouts), 20)
        action(lower, "Restore", self.restore)
        action(lower, "Forget", self.forget)
        bar = row(self.body, pady=(0, 10))
        label(bar, "Open windows", 14, bold=True).pack(side="left")
        label(bar, "Ctrl or Shift to select several", color=colors.muted).pack(
            side="left", padx=15
        )
        action(bar, "Refresh", self.refresh, side="right")
        self.listing = table(
            self.body, [("App", 170), ("Window", 380), ("Position", 130), ("Size", 130)]
        )
        self.listing.configure(selectmode="extended")
        self.refresh()

    def refresh(self):
        try:
            self.screens = displays()
        except OSError as exc:
            self.status.set(str(exc))
            self.screens = []
        opts = [
            f"{'Primary' if not i else 'Display ' + str(i + 1)}   ·   {w} × {h}"
            for i, (_, _, w, h) in enumerate(self.screens)
        ]
        self.target.configure(values=opts)
        if self.screen.get() not in opts:
            self.screen.set(opts[0] if opts else "")
        self.items = {str(w.hwnd): w for w in windows() if not w.iconic}
        self.listing.delete(*self.listing.get_children())
        for key, w in self.items.items():
            x, y, width, height = w.rect
            self.listing.insert(
                "",
                "end",
                iid=key,
                values=(w.name, w.title, f"{x}, {y}", f"{width} × {height}"),
            )
        self.status.set(
            f"{len(self.items)} visible windows   ·   {len(opts)} displays   ·   Minimized windows stay put."
        )

    def selected(self):
        handles = set(self.listing.selection())
        return [
            w
            for w in windows()
            if str(w.hwnd) in handles
            and not w.iconic
            and w.pid == self.items[str(w.hwnd)].pid
        ]

    def arrange(self):
        chosen = self.selected()
        if not chosen or self.target.current() < 0:
            self.status.set("Choose a display and at least one visible window.")
            return
        try:
            if self.screens != displays():
                self.refresh()
                self.status.set("Displays changed. Select windows again.")
                return
            rects = tile(
                self.screens[self.target.current()], len(chosen), self.style_name.get()
            )
            self.apply(
                [(w, rect, False) for w, rect in zip(chosen, rects, strict=True)]
            )
        except (ValueError, OSError) as exc:
            self.status.set(str(exc))

    def apply(self, pairs):
        previous = []
        for w, rect, zoom in pairs:
            if place(w, rect, zoom):
                previous.append((w, w.rect, w.zoomed))
        if previous:
            self.undo = previous
        self.after(350, self.refresh)
        self.status.set(
            f"Requested {len(previous)} moves. Apps may enforce minimum sizes."
        )

    def revert(self):
        if self.undo:
            self.apply(self.undo)
            self.undo = []
        else:
            self.status.set("No recent move to undo.")

    def store(self):
        chosen = self.selected()
        if not chosen:
            self.status.set("Select windows to include in a layout.")
            return
        name = simpledialog.askstring(
            "Save layout",
            "Layout name   ·   App names, window titles and positions are stored locally.",
        )
        if not name or not name.strip():
            return
        name = name.strip()
        if name in self.layouts and not messagebox.askyesno("Replace layout", name):
            return
        self.commit(
            {
                **self.layouts,
                name: [[w.name, w.title, w.rect, w.zoomed] for w in chosen],
            },
            name,
        )

    def commit(self, data, name):
        try:
            save(self.file, data)
        except OSError as exc:
            self.status.set(str(exc))
            return
        self.layouts = data
        self.menu.configure(values=list(data))
        self.name.set(name)
        self.status.set("Layouts updated.")

    def forget(self):
        name = self.name.get()
        if name in self.layouts and messagebox.askyesno("Forget layout", name):
            data = {k: v for k, v in self.layouts.items() if k != name}
            self.commit(data, next(iter(data), ""))

    def restore(self):
        layout = self.layouts.get(self.name.get())
        if not layout:
            self.status.set("Save a layout first.")
            return
        try:
            pairs = match(layout, windows(), displays())
        except OSError as exc:
            self.status.set(str(exc))
            return
        if not pairs:
            self.status.set(
                "No unique matching app and title. Open the saved windows first."
            )
        elif messagebox.askyesno(
            "Restore layout",
            f"Move {len(pairs)} of {len(layout)} windows? Only exact, unique titles match.",
        ):
            self.apply(pairs)

    def settings(self):
        try:
            os.startfile("ms-settings:display")
        except OSError as exc:
            self.status.set(str(exc))


if __name__ == "__main__":
    Windows().run()
