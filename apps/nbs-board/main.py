"""A pan-and-zoom drawing surface with editable geometry and portable board files."""

import tkinter as tk
from copy import deepcopy
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog

from desktop import FONT, colors, label, row
from drawing import INK, PALETTE, TYPES, bounds, center, points, svg, validate
from kit import Panel, action, read, save, write_text


class Board(Panel):
    def __init__(self, folder=None):
        super().__init__("Board", "Canvas", folder, 1130, 770)
        self.file = self.directory / "session.json"
        self.items = validate(read(self.file, []))
        self.zoom = 1
        self.x = self.y = 0
        self.chosen = self.dragging = self.anchor = None
        self.past, self.future = [], []
        self.ink = PALETTE[0]
        self.tools = {}
        bar = row(self.body, pady=(0, 8))
        for tool in ("Move", *TYPES, "Pan"):
            self.tools[tool] = action(bar, tool, lambda t=tool: self.mode(t))
        action(bar, "Export SVG", lambda: self.export(True), side="right")
        action(bar, "Save as…", lambda: self.export(False), side="right")
        action(bar, "Open…", self.load, side="right")
        bar = row(self.body, pady=(0, 10))
        self.chips = []
        for color in PALETTE:
            chip = tk.Button(
                bar,
                bg=color,
                activebackground=color,
                width=3,
                bd=0,
                fg=INK,
                cursor="hand2",
                command=lambda c=color: self.paint(c),
            )
            chip.pack(side="left", padx=(0, 5), ipady=4)
            self.chips.append(chip)
        action(bar, "Undo", self.undo)
        action(bar, "Redo", self.redo)
        action(bar, "Delete", self.remove)
        action(bar, "Clear", self.clear)
        self.percent = label(bar, bold=True)
        self.percent.pack(side="right", padx=10)
        action(bar, "Fit", self.fit, side="right")
        c = self.canvas = tk.Canvas(self.body, bg=colors.surface, highlightthickness=0)
        c.pack(fill="both", expand=True)
        c.bind("<Configure>", lambda _: self.draw())
        c.bind("<MouseWheel>", self.wheel)
        c.bind("<Button-1>", self.press)
        c.bind("<B1-Motion>", self.drag)
        c.bind("<ButtonRelease-1>", self.release)
        c.bind("<Double-Button-1>", self.edit)
        c.bind("<Button-2>", self.pan)
        c.bind("<B2-Motion>", self.drag)
        c.bind("<ButtonRelease-2>", self.release)
        self.bind("<Delete>", lambda _: self.remove())
        self.bind("<Control-z>", lambda _: self.undo())
        self.bind("<Control-y>", lambda _: self.redo())
        self.bind("<<AppearanceChanged>>", lambda _: self.draw())
        self.mode("Move")
        self.after(120, self.fit)

    def mode(self, name):
        self.tool = name
        self.anchor = self.dragging = None
        self.canvas.configure(
            cursor="fleur"
            if name == "Pan"
            else "arrow"
            if name == "Move"
            else "crosshair"
        )
        self.status.set(
            {
                "Move": "Drag an object. Double-click to edit its label. Scroll to zoom, middle-drag to pan.",
                "Link": "Click the first shape, then the second. Arrows follow connected shapes.",
                "Pan": "Drag anywhere to move around the canvas.",
                "Pen": "Drag to sketch.",
            }.get(name, "Click to add a shape, or drag to choose its size.")
        )
        self.draw()

    def screen(self, coords):
        return [
            v * self.zoom + (self.y if i % 2 else self.x) for i, v in enumerate(coords)
        ]

    def world(self, e):
        return [(e.x - self.x) / self.zoom, (e.y - self.y) / self.zoom]

    def wheel(self, e):
        a, b = self.world(e)
        self.zoom = max(0.1, min(6, self.zoom * (1.15 if e.delta > 0 else 1 / 1.15)))
        self.x, self.y = e.x - a * self.zoom, e.y - b * self.zoom
        self.draw()

    def fit(self):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if w < 30 or h < 30:
            return
        left, top, right, bottom = bounds(self.items)
        self.zoom = min(
            1, max(0.1, min(w / (right - left + 80), h / (bottom - top + 80)))
        )
        self.x = w / 2 - (left + right) * self.zoom / 2
        self.y = h / 2 - (top + bottom) * self.zoom / 2
        self.draw()

    def draw(self):
        c = self.canvas
        c.delete("all")
        self.percent.configure(text=f"{self.zoom:.0%}")
        for tool, button in self.tools.items():
            button.configure(
                relief="sunken" if tool == self.tool else "flat",
                fg=colors.focus if tool == self.tool else colors.text,
            )
        for chip in self.chips:
            chip.configure(text="✓" if chip["bg"] == self.ink else "")
        step = round(32 * self.zoom)
        while step < 20:
            step *= 2
        for x in range(int(self.x) % step, c.winfo_width(), step):
            for y in range(int(self.y) % step, c.winfo_height(), step):
                c.create_line(x, y, x + 2, y, fill=colors.border, width=2)
        nodes = {item["id"]: item for item in self.items}
        for item in sorted(self.items, key=lambda obj: obj["kind"] != "Link"):
            uid = item["id"]
            kind = item["kind"]
            tag = f"object{uid}"
            data = self.screen(points(item, nodes))
            selected = uid in (self.chosen, self.anchor)
            if kind in ("Pen", "Link"):
                ink = colors.muted if kind == "Link" else item["color"]
                c.create_line(
                    *data,
                    tags=tag,
                    width=max(2, 3 * self.zoom),
                    smooth=kind == "Pen",
                    fill=colors.focus if selected else ink,
                    arrow="last" if kind == "Link" else "none",
                    capstyle="round",
                )
            else:
                create = c.create_oval if kind == "Oval" else c.create_rectangle
                create(
                    *data,
                    tags=tag,
                    fill=item["color"],
                    outline=colors.focus if selected else "",
                    width=3,
                )
                c.create_text(
                    *self.screen(center(item)),
                    text=item["text"],
                    width=max(10, abs(data[2] - data[0]) - 12 * self.zoom),
                    tags=tag,
                    font=(FONT, max(5, round(12 * self.zoom)), "bold"),
                    fill=INK,
                    justify="center",
                )

    def hit(self):
        tags = self.canvas.gettags("current")
        return next((i for i in self.items if f"object{i['id']}" in tags), None)

    def paint(self, color):
        self.ink = color
        item = next((i for i in self.items if i["id"] == self.chosen), None)
        if item and item["kind"] != "Link" and self.tool == "Move":
            self.remember()
            item["color"] = color
            self.persist()
        self.draw()

    def remember(self):
        self.past = self.past[-49:] + [deepcopy(self.items)]
        self.future.clear()

    def persist(self):
        try:
            save(self.file, validate(self.items))
        except (OSError, ValueError) as exc:
            self.status.set(str(exc))
        self.draw()

    def step(self, source, target):
        if source:
            target.append(self.items)
            self.items = source.pop()
            self.chosen = self.anchor = self.dragging = None
            self.persist()

    def undo(self):
        self.step(self.past, self.future)

    def redo(self):
        self.step(self.future, self.past)

    def pan(self, e):
        self.dragging = ("Pan", e.x - self.x, e.y - self.y)

    def add(self, kind, coords, text="", **extra):
        uid = max((i["id"] for i in self.items), default=0) + 1
        obj = {
            "id": uid,
            "kind": kind,
            "color": self.ink,
            "text": text,
            "p": coords,
            **extra,
        }
        self.items.append(obj)
        self.chosen = uid
        return obj

    def press(self, e):
        self.canvas.focus_set()
        obj = self.hit()
        self.chosen = obj["id"] if obj else None
        x, y = self.world(e)
        if self.tool == "Pan" or (self.tool == "Move" and not obj):
            self.pan(e)
        elif self.tool == "Link":
            if obj and obj["kind"] in TYPES[:3]:
                if self.anchor and self.chosen != self.anchor:
                    self.remember()
                    self.add("Link", [0] * 4, a=self.anchor, b=self.chosen)
                    self.anchor = None
                    self.persist()
                else:
                    self.anchor = self.chosen
        elif self.tool == "Move":
            if obj["kind"] != "Link":
                self.dragging = ("Move", obj, obj["p"].copy(), x, y)
        else:
            title = ""
            if self.tool == "Note":
                title = simpledialog.askstring("New note", "Text", parent=self)
                if not title:
                    return
            self.remember()
            obj = self.add(self.tool, [x, y, x + 0.1, y + 0.1], title[:240])
            self.dragging = (self.tool, obj)
            if self.tool == "Note":
                obj["p"] = [x - 90, y - 43, x + 90, y + 43]
                self.dragging = None
                self.persist()
        self.draw()

    def drag(self, e):
        if not self.dragging:
            return
        x, y = self.world(e)
        kind, *args = self.dragging
        if kind == "Pan":
            self.x, self.y = e.x - args[0], e.y - args[1]
        elif kind == "Move":
            obj, old, a, b = args
            if old == obj["p"]:
                self.remember()
            obj["p"] = [v + (y - b if i % 2 else x - a) for i, v in enumerate(old)]
        elif kind == "Pen":
            if len(args[0]["p"]) < 20000:
                args[0]["p"].extend([x, y])
        else:
            args[0]["p"][2:] = [x, y]
        self.draw()

    def release(self, _):
        if self.dragging:
            kind, obj, *_ = self.dragging
            if kind in TYPES[:3]:
                x, y, r, b = obj["p"]
                obj["p"] = [
                    min(x, r),
                    min(y, b),
                    min(x, r) + max(60, abs(r - x)),
                    min(y, b) + max(45, abs(b - y)),
                ]
            self.dragging = None
            self.persist()

    def edit(self, _):
        obj = self.hit()
        if obj and obj["kind"] in TYPES[:3]:
            title = simpledialog.askstring(
                "Edit label", "Text", initialvalue=obj["text"], parent=self
            )
            if title is not None:
                self.remember()
                obj["text"] = title[:240]
                self.persist()

    def remove(self):
        if self.chosen:
            self.remember()
            self.items = [
                i
                for i in self.items
                if self.chosen not in (i["id"], i.get("a"), i.get("b"))
            ]
            self.chosen = self.anchor = self.dragging = None
            self.persist()

    def clear(self):
        if self.items and messagebox.askyesno(
            "Clear board?",
            "Clear the working canvas? You can undo this action.",
            parent=self,
        ):
            self.remember()
            self.items = []
            self.chosen = self.anchor = self.dragging = None
            self.persist()

    def load(self):
        if path := filedialog.askopenfilename(
            parent=self, filetypes=[("Board", "*.json")]
        ):
            try:
                new = validate(read(Path(path), []))
                self.remember()
                self.chosen = self.anchor = self.dragging = None
                self.items = new
                self.fit()
                self.persist()
            except (OSError, ValueError) as exc:
                self.status.set(str(exc))

    def export(self, vector):
        ext = ".svg" if vector else ".json"
        if path := filedialog.asksaveasfilename(
            parent=self,
            defaultextension=ext,
            filetypes=[("Artwork" if vector else "Board", "*" + ext)],
        ):
            try:
                write_text(path, svg(self.items)) if vector else save(path, self.items)
                self.status.set(f"Saved   ·   {path}")
            except OSError as exc:
                self.status.set(str(exc))


if __name__ == "__main__":
    Board().run()
