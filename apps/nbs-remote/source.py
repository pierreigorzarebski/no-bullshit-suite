"""Windows capture sources. A window never falls back to a desktop rectangle."""

import ctypes as c
from contextlib import contextmanager
from ctypes import wintypes as w
from dataclasses import dataclass

from PIL import Image

from frames import Frames, api, flush, gdi
from screen import ancestor, bounds, hit, native, user

get_rect = native(user.GetWindowRect, w.BOOL, w.HWND, c.POINTER(w.RECT))
get_thread = native(user.GetWindowThreadProcessId, w.DWORD, w.HWND, c.POINTER(w.DWORD))
render = native(user.PrintWindow, w.BOOL, w.HWND, w.HDC, w.UINT)
clear = api(gdi, "PatBlt", w.BOOL, w.HDC, c.c_int, c.c_int, c.c_int, c.c_int, w.DWORD)


def window_info(handle):
    hwnd = w.HWND(handle)
    rect = w.RECT()
    pid = w.DWORD()
    thread = get_thread(hwnd, c.byref(pid))
    if (
        not thread
        or not user.IsWindowVisible(hwnd)
        or user.IsIconic(hwnd)
        or not get_rect(hwnd, c.byref(rect))
    ):
        raise OSError("The selected window was closed, hidden or minimized.")
    return (pid.value, thread), (rect.right - rect.left, rect.bottom - rect.top)


def primary():
    return (0, 0, user.GetSystemMetrics(0), user.GetSystemMetrics(1))


@dataclass(frozen=True)
class Source:
    name: str
    rect: tuple[int, int, int, int]  # x, y, width, height in physical pixels
    window: int = 0
    owner: tuple[int, int] | None = None
    layout: tuple[int, int, int, int] | None = None

    def __post_init__(self):
        width, height = self.rect[2:]
        if min(width, height) < 64 or width * height > 7680 * 4320:
            raise ValueError(
                "Select an area at least 64 × 64 and no larger than 33 megapixels."
            )

    @classmethod
    def from_window(cls, hwnd):
        owner, size = window_info(hwnd)
        return cls("Window", (0, 0, *size), hwnd, owner)

    @classmethod
    def select(cls, box, point=None):
        if box is None:
            return cls.from_window(ancestor(hit(w.POINT(*point)), 2))
        left, top, right, bottom = bounds()
        x, y, r, b = box
        if not (left <= x < r <= right and top <= y < b <= bottom):
            raise ValueError("Keep the selection inside the desktop.")
        return cls("Region", (x, y, r - x, b - y), layout=bounds())

    @classmethod
    def display(cls):
        return cls("Primary display", primary(), layout=bounds())

    def check(self):
        if self.window:
            if window_info(self.window) != (self.owner, self.rect[2:]):
                raise OSError("The window changed size or identity. Select it again.")
        elif self.layout != bounds() or (
            self.name == "Primary display" and self.rect != primary()
        ):
            raise OSError("The display layout changed. Select the area again.")

    @contextmanager
    def open(self):
        """Own all GDI objects on the capture thread. Never call PrintWindow on Tk."""
        size = self.rect[2:]
        with Frames(self.rect, mouse=not self.window) as buffer:

            def capture():
                self.check()
                if self.window:
                    # Clear stale pixels before asking the selected window to draw.
                    # PW_RENDERFULLCONTENT can still yield black on some GPU surfaces.
                    if not clear(buffer.buffer, 0, 0, *size, 0x00000042) or not render(
                        self.window, buffer.buffer, 2
                    ):
                        raise OSError(
                            "The app cannot render this window. Try a visible region."
                        )
                    flush()
                    data = memoryview(buffer.data).cast("B")
                else:
                    data = buffer.grab()
                self.check()
                return Image.frombytes("RGB", size, data, "raw", "BGRX")

            yield capture
