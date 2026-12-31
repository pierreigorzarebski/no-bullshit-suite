"""Explicitly targeted wheel scrolling and bounded, cancellable capture."""

import time
from ctypes import wintypes as w
from dataclasses import dataclass

from screen import ancestor, bounds, capture, client, hit, native, user
from stitch import AlignmentError, Panorama, profile, similar

post = native(user.PostMessageW, w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
WM_MOUSEWHEEL = 0x020A


class Interrupted(Exception):
    pass


@dataclass
class Result:
    image: object
    frames: int
    reason: str

    @property
    def complete(self):
        return not self.reason


class Target:
    def __init__(self, rect, point):
        self.point = point
        self.control = hit(w.POINT(*point))
        self.owner = ancestor(self.control, 2)
        if not self.owner:
            raise Interrupted("Choose a visible scrollable window.")
        self.initial = client(self.owner)
        self.rect = rect or client(self.control)
        x, y, r, b = self.rect
        l, t, right, bottom = bounds()
        if x < l or y < t or r > right or b > bottom or r - x < 80 or b - y < 100:
            raise Interrupted(
                "Drag around the visible scrollable pane, at least 80 × 100 pixels."
            )
        self.points = [
            point,
            (x + 8, y + 8),
            (r - 9, b - 9),
            (x + 8, b - 9),
            (r - 9, y + 8),
        ]
        self.check()

    def check(self):
        if user.GetAsyncKeyState(0x1B) & 0x8000:
            raise Interrupted("Stopped with Escape.")
        if self.initial != client(self.owner) or any(
            ancestor(hit(w.POINT(*p)), 2) != self.owner for p in self.points
        ):
            raise Interrupted("The selected window moved or was covered.")

    def snap(self):
        self.check()
        return capture(self.rect)

    def wheel(self, steps):
        self.check()
        x, y = self.point
        # Target the chosen control directly. Don't inject clicks or keys into
        # the active application. Coordinates are signed screen coordinates.
        pos = (x & 0xFFFF) | ((y & 0xFFFF) << 16)
        if not post(self.control, WM_MOUSEWHEEL, ((steps * 120) & 0xFFFF) << 16, pos):
            raise Interrupted("This control did not accept a wheel message.")


def settle(target, delay):
    """Wait for painting to stop, including smooth scrolling and short animations."""
    time.sleep(delay)
    frame = target.snap()
    for _ in range(7):
        time.sleep(0.075)
        following = target.snap()
        if similar(profile(frame), profile(following)):
            return following
        frame = following
    return frame


def scroll(target, step=1, delay=0.16, from_top=True, limit=250):
    frame = target.snap()
    if from_top:
        for _ in range(limit):
            target.wheel(8)
            new = settle(target, delay)
            still = similar(profile(frame), profile(new))
            frame = new
            if still:
                break
        else:
            raise Interrupted("Could not find the top. Try starting manually.")
    panorama = Panorama(frame)
    reason = "Reached the capture limit before detecting the bottom."
    stationary = 0
    for _ in range(limit):
        try:
            target.wheel(-step)
            new = settle(target, delay)
            if panorama.add(new):
                stationary = 0
            else:
                stationary += 1
                if stationary == 2:
                    reason = (
                        ""
                        if panorama.frames > 1
                        else "No scrolling detected. Try selecting just the document area."
                    )
                    break
        except (AlignmentError, Interrupted, OSError) as exc:
            reason = str(exc)
            break
    return Result(panorama.finish(), panorama.frames, reason)
