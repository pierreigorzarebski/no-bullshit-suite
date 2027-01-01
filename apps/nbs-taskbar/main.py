"""A reversible companion. Explorer keeps the desktop, Start and notification area."""

import os
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox

from desktop import FONT, brand, button, colors, label, row, table
from kit import Panel, action, card, choice, read, save, selection
from surfaces import displays, switch, windows


def pages(items, width):
    count = max(1, int((width - 350) // 160))
    return [items[i : i + count] for i in range(0, len(items), count)] or [[]]


class Taskbar(Panel):
    def __init__(self, folder=None):
        super().__init__("Taskbar", "Optional companion", folder, 1030, 690)
        self.file = self.directory / "pins.json"
        self.pins = read(self.file, [])
        self.edge = tk.StringVar(value="Top")
        self.screen = tk.StringVar()
        self.bar = None
        self.signature = None
        self.index = 0
        self.clock = tk.StringVar()
        self.items = []
        header = card(self.body, fill="x", pady=(0, 12))
        line = row(header)
        self.control = action(line, "Show bar", self.toggle, True)
        choice(line, self.edge, ["Top", "Bottom"], 10)
        self.monitor = choice(line, self.screen, [], 25)
        action(line, "Refresh", self.refresh)
        label(
            header,
            "Explorer keeps running. Close the bar with × or return here to hide it.",
            color=colors.muted,
        ).pack(anchor="w", pady=(10, 0))
        opts = row(self.body, pady=(0, 12))
        label(opts, "Pins and open windows", 14, bold=True).pack(side="left")
        action(opts, "Unpin", self.unpin, side="right")
        action(opts, "Pin app…", self.pin, side="right")
        action(opts, "Switch / open", self.go, side="right")
        self.listing = table(
            self.body, [("App", 210), ("Window or file", 480), ("Source", 110)]
        )
        self.listing.bind("<Double-1>", lambda _: self.go())
        self.refresh()
        self.tick()

    def refresh(self):
        try:
            self.screens = displays()
        except OSError as exc:
            self.status.set(str(exc))
            self.hide()
            return
        values = [
            f"{'Primary' if not i else 'Display ' + str(i + 1)}   ·   {w} × {h}"
            for i, (_, _, w, h) in enumerate(self.screens)
        ]
        self.monitor.configure(values=values)
        if self.screen.get() not in values:
            self.screen.set(values[0])
        entries = [(Path(p).stem, p, p) for p in self.pins] + [
            (w.name, w.title, w) for w in windows()
        ]
        entries[len(self.pins) :] = sorted(
            entries[len(self.pins) :], key=lambda item: item[2].hwnd
        )
        selected = selection(self.listing)
        old = self.items[int(selected)][2] if selected is not None else None
        self.items = entries
        self.listing.delete(*self.listing.get_children())
        for i, (name, detail, key) in enumerate(entries):
            self.listing.insert(
                "",
                "end",
                iid=str(i),
                values=(name, detail, "Pinned" if isinstance(key, str) else "Window"),
            )
            if key == old:
                self.listing.selection_set(str(i))
        self.status.set(
            f"{len(self.pins)} pinned   ·   {len(entries) - len(self.pins)} windows   ·   Standard Windows taskbar unchanged"
        )
        if self.bar:
            self.draw()

    def pin(self):
        path = filedialog.askopenfilename(
            title="Pin a trusted application",
            filetypes=[("Windows apps", "*.lnk *.exe")],
        )
        if (
            path
            and Path(path).suffix.lower() in (".lnk", ".exe")
            and path not in self.pins
        ):
            self.commit([*self.pins, path])

    def unpin(self):
        key = selection(self.listing)
        if key and int(key) < len(self.pins):
            self.commit([p for i, p in enumerate(self.pins) if i != int(key)])

    def commit(self, pins):
        try:
            save(self.file, pins)
        except OSError as exc:
            self.status.set(str(exc))
            return
        self.pins = pins
        self.index = 0
        self.refresh()

    def go(self):
        if key := selection(self.listing):
            self.open_item(self.items[int(key)][2])

    def open_item(self, key):
        if isinstance(key, str):
            try:
                if (
                    Path(key).suffix.lower() not in (".exe", ".lnk")
                    or not Path(key).is_file()
                ):
                    raise OSError("This pin is no longer available.")
                os.startfile(key)
            except OSError as exc:
                messagebox.showerror("Open pinned app", str(exc))
        elif not switch(key):
            self.status.set(
                "Windows could not activate that window. Refresh and try again."
            )

    def library(self):
        self.deiconify()
        self.lift()
        if hasattr(self, "suite"):
            self.suite.home()

    def toggle(self):
        if self.bar:
            self.hide()
            return
        self.refresh()
        if self.monitor.current() < 0:
            return
        self.bar = tk.Toplevel(self, bg=brand.graphite)
        self.bar.withdraw()
        self.bar.overrideredirect(True)
        self.bar.attributes("-topmost", True)
        self.bar.bind("<Escape>", lambda _: self.hide())
        self.control.configure(text="Hide bar")
        self.draw()

    def hide(self):
        if self.bar:
            self.bar.destroy()
            self.bar = None
        self.signature = None
        self.control.configure(text="Show bar")

    def page(self, offset):
        self.index += offset
        self.draw()

    def draw(self):
        x, y, width, height = self.screens[self.monitor.current()]
        sections = pages(self.items, width / self.scale)
        self.index %= len(sections)
        area = (x, y, width, height, self.edge.get())
        visible = sections[self.index]
        signature = (
            area,
            self.index,
            len(sections),
            [
                (a, b, k if isinstance(k, str) else (k.hwnd, k.pid))
                for a, b, k in visible
            ],
        )
        if signature == self.signature:
            return
        self.signature = signature
        for child in self.bar.winfo_children():
            child.destroy()
        button(self.bar, "NBS", self.library, primary=True).pack(
            side="left", padx=6, pady=5
        )
        button(self.bar, "×", self.hide).pack(side="right", padx=5)
        label(
            self.bar, textvariable=self.clock, color=brand.header_text, bold=True
        ).pack(side="right", padx=12)
        if len(sections) > 1:
            for caption, step in (("›", 1), ("‹", -1)):
                button(self.bar, caption, lambda s=step: self.page(s)).pack(
                    side="right", padx=2
                )
        for name, detail, key in visible:
            title = "★ " + name if isinstance(key, str) else detail
            item = button(
                self.bar,
                title[:16] + ("…" if len(title) > 16 else ""),
                lambda k=key: self.open_item(k),
            )
            item.configure(padx=4, width=10, font=(FONT, 10))
            item.pack(side="left", padx=3, fill="x", expand=True)
        self.bar.update_idletasks()
        h = self.bar.winfo_reqheight()
        if self.edge.get() == "Bottom":
            y += height - h
        self.bar.geometry(f"{width}x{h}+{x}+{y}")
        self.bar.deiconify()

    def tick(self):
        self.clock.set(datetime.now().strftime("%H:%M"))
        if self.bar:
            self.refresh()
        self.after(2000, self.tick)

    def close(self):
        self.hide()
        super().close()


if __name__ == "__main__":
    Taskbar().run()
