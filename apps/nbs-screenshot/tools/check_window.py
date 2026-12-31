"""Opt-in desktop integration test: scroll a dedicated visible Tk window."""

import ctypes
import sys
import threading
import tkinter as tk
from pathlib import Path

from PIL import ImageChops, ImageTk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scroll import Target, scroll
from test_stitch import document

ctypes.windll.user32.SetProcessDPIAware()
root = tk.Tk()
root.title("NBS scrolling capture fixture")
root.geometry("640x460+90+90")
root.attributes("-topmost", True)
body = document(640, 2413)
img = ImageTk.PhotoImage(body)
area = tk.Canvas(
    root,
    highlightthickness=0,
    bd=0,
    scrollregion=(0, 0, 640, body.height),
    yscrollincrement=1,
)
area.pack(fill="both", expand=True)
area.create_image(0, 0, anchor="nw", image=img)
area.yview_moveto(0.42)
root.bind(
    "<MouseWheel>", lambda e: area.yview_scroll(-int(e.delta / 120) * 139, "units")
)
root.update()
# Ask Windows 11 for square corners on the fixture. The default rounded
# corners clip pixels off the last seven rows of the client area.
ctypes.windll.dwmapi.DwmSetWindowAttribute(
    ctypes.windll.user32.GetParent(root.winfo_id()),
    33,
    ctypes.byref(ctypes.c_int(1)),
    4,
)
box = (
    area.winfo_rootx(),
    area.winfo_rooty(),
    area.winfo_rootx() + 640,
    area.winfo_rooty() + 460,
)
point = (box[0] + 300, box[1] + 200)
out = []


def check():
    try:
        target = Target(None, point)
        if target.rect != box:
            raise AssertionError((target.rect, box))
        result = scroll(target, delay=0.07)
        print(
            f"{result.frames} frames, {result.image.size}, {result.reason}", flush=True
        )
        if (
            not result.complete
            or result.image.size != body.size
            or ImageChops.difference(body, result.image).getbbox()
        ):
            raise AssertionError("Reconstructed content differs")
        out.append(True)
    finally:
        root.after(0, root.destroy)


root.after(700, lambda: threading.Thread(target=check, daemon=True).start())
root.mainloop()
if not out:
    sys.exit(1)
print("Every pixel of the scrolling window matched.")
