"""Windows screen coordinates, area picker and the standard image clipboard."""

import ctypes as c
import io
import tkinter as tk
from ctypes import wintypes as w

from PIL import ImageGrab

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


def capture(rect):
    return ImageGrab.grab(bbox=rect, all_screens=True).convert("RGB")


def select(root, callback, window=False):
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


def copy_image(image, owner):
    with io.BytesIO() as data:
        image.convert("RGB").save(data, "BMP")
        payload = data.getvalue()[14:]  # CF_DIB has no BITMAPFILEHEADER.
    k = c.WinDLL("kernel32", use_last_error=True)
    allocate = native(k.GlobalAlloc, w.HANDLE, w.UINT, c.c_size_t)
    lock = native(k.GlobalLock, c.c_void_p, w.HANDLE)
    release = native(k.GlobalFree, w.HANDLE, w.HANDLE)
    transfer = native(user.SetClipboardData, w.HANDLE, w.UINT, w.HANDLE)
    handle = allocate(2, len(payload))
    if not handle:
        raise MemoryError("Not enough memory to copy this image.")
    try:
        pointer = lock(handle)
        if not pointer:
            raise OSError("Could not lock the clipboard buffer.")
        c.memmove(pointer, payload, len(payload))
        k.GlobalUnlock(w.HANDLE(handle))
        if not user.OpenClipboard(w.HWND(owner)):
            raise OSError("Clipboard busy. Try again.")
        try:
            if not user.EmptyClipboard() or not transfer(8, handle):
                raise OSError("Windows could not copy the image.")
            handle = None  # Ownership moved to Windows.
        finally:
            user.CloseClipboard()
    finally:
        if handle:
            release(handle)
