"""Common units and live time-series drawing."""

import tkinter as tk

from desktop import colors, label, row


def size(value):
    for suffix in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(value) < 1024 or suffix == "TiB":
            return f"{value:.1f} {suffix}" if suffix != "B" else f"{int(value)} B"
        value /= 1024
    return ""


def rate(value, previous, seconds):
    return max(0, value - previous) / seconds if seconds > 0 else 0


class Trend(tk.Frame):
    def __init__(self, parent, caption):
        super().__init__(parent, bg=colors.surface, padx=15, pady=12)
        top = row(self)
        label(top, caption, bold=True, color=colors.muted).pack(side="left")
        self.value = label(top, "—", 15, bold=True)
        self.value.pack(side="right")
        self.graph = tk.Canvas(
            self, height=64, width=10, bg=colors.surface, highlightthickness=0
        )
        self.graph.pack(fill="x", pady=(10, 0))
        self.series = []
        self.graph.bind("<Configure>", lambda _: self.draw())

    def update_value(self, series, caption, limit=None):
        self.series = list(series)
        self.value.configure(text=caption)
        self.limit = limit
        self.draw()

    def draw(self):
        canvas = self.graph
        canvas.delete("all")
        if not self.series:
            return
        w, h = canvas.winfo_width(), canvas.winfo_height() - 2
        ceiling = self.limit or max(1, max(self.series))
        for fraction in (0.25, 0.5, 0.75, 1):
            canvas.create_line(0, h * fraction, w, h * fraction, fill=colors.border)
        points = [
            (w - i * w / 59, h * (1 - min(1, v / ceiling)) + 1)
            for i, v in enumerate(reversed(self.series[-60:]))
        ]
        if len(points) > 1:
            canvas.create_polygon(
                [(w, h), *points, (points[-1][0], h)], fill=colors.selected
            )
            canvas.create_line(points, width=2, fill=colors.focus)
        x, y = points[0]
        canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill=colors.focus, outline="")
