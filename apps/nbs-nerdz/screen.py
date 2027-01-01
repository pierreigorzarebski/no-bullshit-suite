"""Visible Windows controls and physical desktop coordinates."""

import ctypes as c
import tkinter as tk
from ctypes import wintypes as w

user = c.WinDLL("user32", use_last_error=True)


def native(func, restype, *types):
    func.restype = restype
    func.argtypes = types
    return func


hit = native(user.WindowFromPoint, w.HWND, w.POINT)
ancestor = native(user.GetAncestor, w.HWND, w.HWND, w.UINT)
get_client = native(user.GetClientRect, w.BOOL, w.HWND, c.POINTER(w.RECT))
to_screen = native(user.ClientToScreen, w.BOOL, w.HWND, c.POINTER(w.POINT))


def client(hwnd):
    rect = w.RECT()
    origin = w.POINT()
    if not get_client(hwnd, c.byref(rect)) or not to_screen(hwnd, c.byref(origin)):
        raise OSError("The selected window is unavailable.")
    return (origin.x, origin.y, origin.x + rect.right, origin.y + rect.bottom)


def bounds():
    x, y, width, height = (user.GetSystemMetrics(i) for i in (76, 77, 78, 79))
    return x, y, x + width, y + height


def select(root, callback, window=False, on_cancel=None):
    """Hide the editor, then return a rectangle and the point under the pointer."""
    root.withdraw()

    def overlay():
        x, y, right, bottom = bounds()
        cover = tk.Toplevel(root)
        cover.overrideredirect(True)
        cover.attributes("-topmost", True)
        cover.attributes("-alpha", 0.33)
        cover.geometry(f"{right - x}x{bottom - y}+0+0")
        area = tk.Canvas(cover, bg="#111111", highlightthickness=0, cursor="crosshair")
        area.pack(fill="both", expand=True)
        cover.update_idletasks()
        # Tk's negative geometry offsets are relative to the opposite edge.
        # Move the native window in virtual desktop coordinates instead.
        handle = ancestor(cover.winfo_id(), 2)
        user.SetWindowPos(w.HWND(handle), None, x, y, right - x, bottom - y, 0x0004)
        cover.focus_force()
        start = []

        def begin(event):
            start[:] = [event.x_root, event.y_root]

        def drag(event):
            if start:
                area.delete("box")
                area.create_rectangle(
                    start[0] - x,
                    start[1] - y,
                    event.x,
                    event.y,
                    fill="#FFF2AA",
                    outline="#FFDA32",
                    width=4,
                    tags="box",
                )

        def cancel(_):
            cover.destroy()
            root.deiconify()
            if on_cancel:
                on_cancel()

        def end(event):
            if not start:
                return
            x0, x1 = sorted((start[0], event.x_root))
            y0, y1 = sorted((start[1], event.y_root))
            click = x1 - x0 < 8 and y1 - y0 < 8
            if (click and not window) or (not click and (x1 - x0 < 10 or y1 - y0 < 10)):
                cancel(event)
                return
            cover.destroy()
            point = ((x0 + x1) // 2, (y0 + y1) // 2)
            root.after(
                275, lambda: callback(None if click else (x0, y0, x1, y1), point)
            )

        cover.bind("<Escape>", cancel)
        area.bind("<Button-1>", begin)
        area.bind("<B1-Motion>", drag)
        area.bind("<ButtonRelease-1>", end)

    root.after(250, overlay)
