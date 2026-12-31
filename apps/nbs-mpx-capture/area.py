"""Resolve a click to a visible control and guard against window movement."""

from ctypes import wintypes as w

from screen import ancestor, bounds, client, hit, user


def rectangle(box, desktop):
    x, y, r, b = box
    left, top, right, bottom = desktop
    if not (left <= x < r <= right and top <= y < b <= bottom):
        raise ValueError("Keep the full area on screen and try again.")
    # H.264 with 4:2:0 sampling needs even dimensions.
    width, height = (r - x) // 2 * 2, (b - y) // 2 * 2
    if width < 64 or height < 64:
        raise ValueError("Choose at least 64 × 64 pixels.")
    return x, y, width, height


class Area:
    def __init__(self, rect, point):
        self.owner = None
        if rect is None:
            control = hit(w.POINT(*point))
            self.owner = ancestor(control, 2)
            if not self.owner:
                raise ValueError("Click inside a visible window.")
            self.control = control
            rect = client(control)
            self.original = rect
        self.rect = rectangle(rect, bounds())
        self.check()

    def check(self):
        if not self.owner:
            return
        if user.IsIconic(w.HWND(self.owner)) or client(self.control) != self.original:
            raise OSError("The selected window moved, resized or minimized.")
        x, y, width, height = self.rect
        for u in (x + 10, x + width // 2, x + width - 11):
            for v in (y + 10, y + height // 2, y + height - 11):
                if ancestor(hit(w.POINT(u, v)), 2) != self.owner:
                    raise OSError("Another window covered the selected content.")


def pressed(key):
    return all(user.GetAsyncKeyState(k) & 0x8000 for k in (0x11, 0x10, key))
