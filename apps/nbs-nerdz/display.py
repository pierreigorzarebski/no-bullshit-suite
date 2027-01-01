"""Letterboxed video, local preview and the sender's floating stop control."""

import tkinter as tk

from PIL import Image, ImageTk

from desktop import FONT, brand, button

INK = "#15181B"
PANEL = "#202429"
MUTED = "#B7BEC5"


class Display(tk.Canvas):
    def __init__(self, parent, scale):
        super().__init__(parent, bg=INK, highlightthickness=0, width=1, height=1)
        self.scale = scale
        self.note = ("", "")
        self.photo = None
        self.original = None
        self.bind("<Configure>", lambda _: self.draw())

    def clear(self, title, tip=""):
        self.note = (title, tip)
        self.original = None
        self.photo = None
        self.draw()

    def show(self, image):
        if self.original is image:
            return
        self.original = image
        self.draw()

    def draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        if min(w, h) < 4:
            return
        self.delete("all")
        x, y = w / 2, h / 2
        if self.original is not None:
            image = self.original
            ratio = min(w / image.width, h / image.height)
            size = (
                max(1, round(image.width * ratio)),
                max(1, round(image.height * ratio)),
            )
            if image.size != size:
                image = image.resize(size, Image.Resampling.BILINEAR)
            self.photo = ImageTk.PhotoImage(image)
            self.create_image(x, y, image=self.photo)
            return
        s = self.scale
        if h > 180 * s:
            # A monitor and two radio waves, drawn in the same grid as the app icon.
            top = y - 77 * s
            self.create_line(
                x - 31 * s,
                top + 14 * s,
                x - 31 * s,
                top,
                x + 31 * s,
                top,
                x + 31 * s,
                top + 44 * s,
                x + 5 * s,
                top + 44 * s,
                fill=MUTED,
                width=3 * s,
                joinstyle="round",
                capstyle="round",
            )
            for radius in (12 * s, 24 * s):
                self.create_arc(
                    x - 31 * s - radius,
                    top + 44 * s - radius,
                    x - 31 * s + radius,
                    top + 44 * s + radius,
                    start=0,
                    extent=90,
                    style="arc",
                    outline=brand.signal,
                    width=3 * s,
                )
            self.create_oval(
                x - 34 * s,
                top + 41 * s,
                x - 28 * s,
                top + 47 * s,
                fill=brand.signal,
                outline="",
            )
            y += 10 * s
        self.create_text(
            x, y, text=self.note[0], fill=brand.header_text, font=(FONT, 15, "bold")
        )
        self.create_text(
            x,
            y + 24 * s,
            text=self.note[1],
            width=max(100, w - 64 * s),
            anchor="n",
            justify="center",
            fill=MUTED,
            font=(FONT, 10),
        )


class Strip(tk.Toplevel):
    """Keep pause and stop reachable while the main suite is minimized."""

    def __init__(self, owner):
        super().__init__(owner, bg=brand.signal, padx=2, pady=2)
        self.withdraw()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", owner.stop)
        self.badge = tk.Label(
            self,
            bg=INK,
            fg=brand.signal,
            font=(FONT, 10, "bold"),
            padx=16,
            cursor="fleur",
        )
        self.badge.pack(side="left", fill="both")
        self.badge.bind("<Button-1>", self.hold)
        self.badge.bind("<B1-Motion>", self.drag)
        self.pause = button(self, "Pause", owner.pause)
        self.pause.pack(side="left")
        button(self, "Stop", owner.stop, primary=True).pack(side="left")
        self.set_paused(False)
        self.update_idletasks()
        self.geometry(
            f"+{max(0, (self.winfo_screenwidth() - self.winfo_reqwidth()) // 2)}+12"
        )
        self.deiconify()

    def set_paused(self, paused):
        self.badge.configure(text="Ⅱ   Cast paused" if paused else "●   Sharing screen")
        self.pause.configure(text="Resume" if paused else "Pause")

    def hold(self, event):
        self.offset = event.x_root - self.winfo_x(), event.y_root - self.winfo_y()

    def drag(self, event):
        x = max(
            0,
            min(
                self.winfo_screenwidth() - self.winfo_width(),
                event.x_root - self.offset[0],
            ),
        )
        y = max(
            0,
            min(
                self.winfo_screenheight() - self.winfo_height(),
                event.y_root - self.offset[1],
            ),
        )
        self.geometry(f"+{x}+{y}")
