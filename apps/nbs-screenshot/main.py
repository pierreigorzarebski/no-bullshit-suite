"""Capture and annotate a region or one vertically scrolling Windows control."""

import math
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageFilter, ImageTk

from desktop import Window, button, colors, label, row
from screen import capture, copy_image, select
from scroll import Interrupted, Result, Target, scroll


def annotate(image, mode, start, end):
    """Edit a small patch and return just enough data for undo."""
    x, y = start
    u, v = end
    left, top = sorted((x, u)), sorted((y, v))
    box = (left[0], top[0], left[1] + 1, top[1] + 1)
    if mode == "Blur":
        old = image.crop(box)
        image.paste(old.filter(ImageFilter.GaussianBlur(14)), box)
        return box, old
    width = max(3, round(image.width / 330))
    pad = width * 6
    box = (
        max(0, box[0] - pad),
        max(0, box[1] - pad),
        min(image.width, box[2] + pad),
        min(image.height, box[3] + pad),
    )
    old = image.crop(box)
    draw = ImageDraw.Draw(image)
    ink = "#E13B24"
    if mode == "Box":
        draw.rectangle((left[0], top[0], left[1], top[1]), outline=ink, width=width)
    else:
        theta = math.atan2(v - y, u - x)
        length = min(math.dist(start, end) * 0.45, pad * 0.88)
        tips = [
            (u - length * math.cos(theta + a), v - length * math.sin(theta + a))
            for a in (-0.48, 0.48)
        ]
        draw.line([start, end], fill=ink, width=width)
        draw.polygon([end, *tips], ink)
    return box, old


class Screenshot(Window):
    def __init__(self):
        super().__init__(
            "Screenshot", "Capture a region or scroll an entire window.", 920, 680
        )
        self.image = None
        self.history = []
        self.start = None
        self.from_top = tk.BooleanVar(value=True)
        self.slow = tk.BooleanVar()
        self.mode = tk.StringVar(value="Box")
        self.info = tk.StringVar(
            value="Click inside the scrolling window or drag around one pane. Press Esc to stop."
        )
        bar = row(self.body)
        button(bar, "Scrolling window", lambda: self.choose(True), primary=True).pack(
            side="left"
        )
        button(bar, "Region", lambda: self.choose(False)).pack(side="left", padx=6)
        for name, value in [("From top", self.from_top), ("Slow page", self.slow)]:
            ttk.Checkbutton(bar, text=name, variable=value).pack(side="left", padx=6)
        button(bar, "Save PNG", self.save).pack(side="right")
        button(bar, "Copy", self.copy).pack(side="right", padx=6)
        tools = row(self.body, pady=12)
        for mode in ("Box", "Arrow", "Blur"):
            ttk.Radiobutton(tools, text=mode, variable=self.mode, value=mode).pack(
                side="left", padx=(0, 16)
            )
        button(tools, "Undo", self.undo).pack(side="left")
        label(tools, "Drag to annotate  ·  Wheel to inspect", color=colors.muted).pack(
            side="right"
        )
        label(
            self.body,
            textvariable=self.info,
            anchor="w",
            justify="left",
            wraplength=int(730 * self.scale),
        ).pack(side="bottom", fill="x", pady=(12, 0))
        self.view = tk.Canvas(
            self.body, bg=colors.control, highlightthickness=0, cursor="crosshair"
        )
        rail = ttk.Scrollbar(self.body, command=self.view.yview)
        rail.pack(side="right", fill="y")
        self.view.pack(fill="both", expand=True)
        self.view.configure(yscrollcommand=lambda a, b: (rail.set(a, b), self.draw()))
        self.view.bind("<Configure>", self.layout)
        self.view.bind("<Button-1>", self.press)
        self.view.bind("<B1-Motion>", self.drag)
        self.view.bind("<ButtonRelease-1>", self.release)
        self.view.bind(
            "<MouseWheel>",
            lambda e: self.view.yview_scroll(-int(e.delta / 120) * 3, "units"),
        )
        for key, action in (("s", self.save), ("z", self.undo), ("c", self.copy)):
            self.bind(f"<Control-{key}>", lambda _, f=action: f())

    def choose(self, window):
        top = self.from_top.get()
        delay = 0.42 if self.slow.get() else 0.16

        def grab(rect, point):
            try:
                result = (
                    scroll(Target(rect, point), from_top=top, delay=delay)
                    if window
                    else Result(capture(rect), 1, "")
                )
            except (OSError, Interrupted, ValueError, MemoryError) as exc:
                self.after(0, self.failed, str(exc) or "The capture ran out of memory.")
            else:
                self.after(0, self.show, result)

        select(
            self,
            lambda rect, p: threading.Thread(
                target=grab, args=(rect, p), daemon=True
            ).start(),
            window,
        )

    def failed(self, error):
        self.deiconify()
        messagebox.showerror("Capture stopped", error, parent=self)

    def show(self, result):
        self.deiconify()
        self.lift()
        self.history.clear()
        self.image = result.image
        state = f"{self.image.width:,} × {self.image.height:,} px  ·  {result.frames} view(s)"
        self.info.set(
            state + ("  ·  Partial capture — " + result.reason if result.reason else "")
        )
        self.layout()
        self.view.yview_moveto(0)
        if result.reason:
            messagebox.showwarning(
                "Partial capture",
                result.reason + "\nReview the captured portion before saving.",
                parent=self,
            )

    def layout(self, event=None):
        view = self.view
        w, h = view.winfo_width(), view.winfo_height()
        view.delete("all")
        if self.image is None:
            view.create_text(
                w // 2,
                h // 2,
                text="Choose Scrolling window, then click inside the document.\nKeep it visible until the preview opens.",
                justify="center",
                fill=colors.muted,
                font=("Segoe UI", 12),
            )
            return
        self.zoom = min(1, max(1, w - 24) / self.image.width)
        self.left = (w - round(self.zoom * self.image.width)) // 2
        self.height = round(self.zoom * self.image.height)
        view.configure(scrollregion=(0, 0, w, self.height))
        self.draw()

    def draw(self):
        # Only send visible rows to Tk. The saved image stays full resolution.
        if self.image is None or not hasattr(self, "height"):
            return
        y = max(0, int(self.view.canvasy(0)))
        bottom = min(self.height, y + self.view.winfo_height() + 1)
        if bottom <= y:
            return
        size = (max(1, round(self.zoom * self.image.width)), bottom - y)
        box = (
            0,
            y / self.zoom,
            self.image.width,
            min(self.image.height, bottom / self.zoom),
        )
        piece = self.image.resize(size, Image.Resampling.LANCZOS, box=box)
        self.preview = ImageTk.PhotoImage(piece)
        self.view.delete("pixels")
        self.view.create_image(
            self.left, y, anchor="nw", image=self.preview, tags="pixels"
        )
        self.view.tag_lower("pixels")

    def coords(self, e):
        return e.x, self.view.canvasy(e.y)

    def press(self, e):
        if self.image:
            self.start = self.coords(e)

    def drag(self, e):
        if self.start:
            self.view.delete("drag")
            if self.mode.get() == "Arrow":
                self.view.create_line(
                    *self.start,
                    *self.coords(e),
                    fill="#E13B24",
                    width=3,
                    arrow=tk.LAST,
                    tags="drag",
                )
            else:
                self.view.create_rectangle(
                    *self.start,
                    *self.coords(e),
                    outline="#E13B24",
                    width=3,
                    tags="drag",
                )

    def release(self, e):
        if not self.start:
            return

        def pixel(x, y):
            return (
                min(self.image.width - 1, max(0, int((x - self.left) / self.zoom))),
                min(self.image.height - 1, max(0, int(y / self.zoom))),
            )

        start, end = pixel(*self.start), pixel(*self.coords(e))
        self.start = None
        self.view.delete("drag")
        if math.dist(start, end) > 4:
            self.history.append(annotate(self.image, self.mode.get(), start, end))
            del self.history[:-12]
            self.draw()

    def undo(self):
        if self.history:
            box, old = self.history.pop()
            self.image.paste(old, box)
            self.draw()

    def copy(self):
        if self.image:
            try:
                copy_image(self.image, self.winfo_id())
            except (MemoryError, OSError) as exc:
                self.failed(str(exc))

    def save(self):
        if self.image and (
            path := filedialog.asksaveasfilename(
                defaultextension=".png", filetypes=[("PNG", "*.png")]
            )
        ):
            try:
                self.image.save(path, "PNG")
            except OSError as exc:
                self.failed(str(exc))


if __name__ == "__main__":
    Screenshot().run()
