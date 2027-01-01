"""A pointer is just a location in the displayed image. Never simulate OS input."""

import ctypes as c
import json
import tkinter as tk
from ctypes import wintypes as w

from desktop import FONT, brand
from screen import ancestor, user
from source import get_rect


def hint(value):
    if isinstance(value, str):
        if 1 <= len(value) <= 140 and value.strip() and value.isprintable():
            return value
    elif (
        isinstance(value, list)
        and len(value) == 2
        and all(type(n) is int and 0 <= n <= 10000 for n in value)
    ):
        return value
    raise ValueError("Use a short single-line hint or a point inside the picture.")


def encode_hint(value):
    return json.dumps(hint(value), ensure_ascii=False).encode("utf-8")


def decode_hint(value):
    try:
        return hint(json.loads(value.decode("utf-8")))
    except RecursionError as exc:
        raise ValueError("Invalid suggestion.") from exc


def position(x, y, viewport, picture):
    """Exclude the black bars when converting to ten-thousandths of the source."""
    width, height = viewport
    w, h = picture
    ratio = min(width / w, height / h)
    w, h = w * ratio, h * ratio
    x -= (width - w) / 2
    y -= (height - h) / 2
    if 0 <= x < w and 0 <= y < h:
        return [round(10000 * x / w), round(10000 * y / h)]
    return None


class Tip(tk.Toplevel):
    def __init__(self, parent, source, value):
        super().__init__(parent, bg=brand.graphite)
        self.withdraw()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        if isinstance(value, str):
            tk.Label(
                self,
                text="NBS helper",
                font=(FONT, 10, "bold"),
                fg=brand.signal,
                bg=brand.graphite,
            ).pack(anchor="w", padx=14, pady=(10, 0))
            tk.Label(
                self,
                text=value,
                font=(FONT, 12),
                wraplength=390,
                justify="left",
                fg=brand.header_text,
                bg=brand.graphite,
            ).pack(padx=14, pady=(4, 12))
            self.update_idletasks()
            self.geometry(
                f"+{max(0, self.winfo_screenwidth() - self.winfo_reqwidth() - 35)}+85"
            )
            self.deiconify()
            self.after(7000, self.destroy)
        else:
            x, y, wid, ht = source.rect
            if source.window:
                rect = w.RECT()
                if not get_rect(source.window, c.byref(rect)):
                    self.destroy()
                    return
                x, y = rect.left, rect.top
            chip = tk.Canvas(
                self, width=38, height=38, highlightthickness=0, bg="#010203"
            )
            chip.pack()
            chip.create_oval(5, 5, 33, 33, width=8, outline=brand.graphite)
            chip.create_oval(5, 5, 33, 33, width=4, outline=brand.signal)
            self.attributes("-transparentcolor", "#010203")
            self.update_idletasks()
            self.deiconify()
            user.SetWindowPos(
                w.HWND(ancestor(self.winfo_id(), 2)),
                None,
                x + round(wid * value[0] / 10000) - 19,
                y + round(ht * value[1] / 10000) - 19,
                38,
                38,
                0x0014,
            )
            self.after(1600, self.destroy)
        self.bind("<Button-1>", lambda _: self.destroy())
