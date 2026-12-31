import math
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from desktop import Window, brand, button, colors, label, row, table
from pages import Sheet, export, open_image
from phone import Receiver, interfaces
from symbols import encode


class Scan(Window):
    def __init__(self):
        super().__init__("Scan", "Straighten page photos and build a PDF.", 960, 685)
        self.pages = []
        self.page = None
        self.dragging = None
        self.mono = tk.BooleanVar()
        self.preview = tk.BooleanVar()
        self.info = tk.StringVar()
        bar = row(self.body, pady=(0, 12))
        for title, fn in [
            ("Add photos", self.open),
            ("From phone", self.phone),
            ("Up", lambda: self.change(-1)),
            ("Down", lambda: self.change(1)),
            ("Remove", lambda: self.change("remove")),
        ]:
            button(bar, title, fn, primary=title == "Add photos").pack(
                side="left", padx=(0, 6)
            )
        button(bar, "Save PDF", self.save, primary=True).pack(side="right")
        label(self.body, textvariable=self.info, anchor="w", color=colors.muted).pack(
            side="bottom", fill="x", pady=(12, 0)
        )
        left = tk.Frame(self.body, bg=colors.canvas, width=round(256 * self.scale))
        left.pack(side="left", fill="y", padx=(0, 16))
        left.pack_propagate(False)
        label(left, "Page order", bold=True).pack(anchor="w", pady=(9, 14))
        self.list = table(left, [("#", 40), ("Photo", 194)])
        self.list.bind("<<TreeviewSelect>>", self.choose)
        tools = row(self.body, pady=(0, 8))
        for title, fn in [
            ("Rotate", lambda: self.change("rotate")),
            ("Reset corners", lambda: self.change("reset")),
        ]:
            button(tools, title, fn).pack(side="left", padx=(0, 6))
        ttk.Checkbutton(
            tools, text="Grayscale", variable=self.mono, command=self.filter
        ).pack(side="left", padx=8)
        ttk.Checkbutton(
            tools, text="Preview", variable=self.preview, command=self.paint
        ).pack(side="left", padx=6)
        self.canvas = tk.Canvas(
            self.body, bg=colors.control, bd=0, highlightthickness=0, cursor="crosshair"
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.paint)
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "dragging", None))
        self.refresh()

    def open(self):
        for path in filedialog.askopenfilenames(
            filetypes=[("Photos", "*.jpg *.jpeg *.png *.bmp *.tiff *.tif *.webp")]
        ):
            try:
                self.pages.append(Sheet(Path(path).name, open_image(path)))
            except (OSError, ValueError, Image.DecompressionBombError) as exc:
                messagebox.showerror("Add photo", str(exc))
        self.refresh(len(self.pages) - 1)

    def phone(self):
        try:
            addresses = interfaces()
        except OSError as exc:
            messagebox.showerror("Network", str(exc))
            return
        if not addresses:
            messagebox.showinfo(
                "Phone capture",
                "No private IPv4 address found. Use Add photos to import files over USB.",
            )
            return
        pane = tk.Toplevel(self, bg=colors.canvas)
        pane.title("NBS Scan  /  From phone")
        pane.transient(self)
        pane.grab_set()
        label(pane, "Connect the phone to the same trusted Wi-Fi.", bold=True).pack(
            padx=22, pady=(18, 6)
        )
        label(
            pane,
            "Unencrypted HTTP. Anyone with this link can send one photo.\nUse USB for sensitive documents.",
            justify="left",
        ).pack(padx=22)
        address = ttk.Combobox(pane, state="readonly", values=addresses)
        address.current(0)
        address.pack(pady=12)
        notice = label(pane, "Choose this PC’s local address.")
        notice.pack()
        picture = label(pane)
        picture.pack(pady=6)
        receiver = None

        def close():
            if receiver:
                receiver.done.set()
            pane.destroy()

        def poll():
            if not pane.winfo_exists():
                return
            seconds = math.ceil(receiver.expires - time.monotonic())
            if not receiver.received.empty():
                self.pages.append(Sheet("Phone photo", receiver.received.get_nowait()))
                close()
                self.refresh(len(self.pages) - 1)
            elif seconds <= 0:
                close()
                self.info.set("Phone link expired.")
            else:
                notice.config(text=f"Scan to send a JPEG or PNG   ·   {seconds}s left")
                pane.after(300, poll)

        def start():
            nonlocal receiver
            try:
                receiver = Receiver(address.get())
            except OSError as exc:
                messagebox.showerror("Phone link", str(exc), parent=pane)
                return
            address.configure(state="disabled")
            create.destroy()
            code = encode(receiver.url)
            side = code.width // 10 * 6
            picture.qr = ImageTk.PhotoImage(
                code.resize((side, side), Image.Resampling.NEAREST)
            )
            picture.configure(image=picture.qr)
            poll()

        create = button(pane, "Open link for 3 minutes", start, primary=True)
        create.pack(pady=5)
        button(pane, "Close", close).pack(pady=(0, 14))
        pane.protocol("WM_DELETE_WINDOW", close)

    def refresh(self, index=0):
        self.list.delete(*self.list.get_children())
        self.page = None
        self.preview.set(False)
        for i, page in enumerate(self.pages):
            self.list.insert("", "end", iid=str(i), values=(i + 1, page.name))
        if self.pages:
            key = str(min(index, len(self.pages) - 1))
            self.list.selection_set(key)
            self.list.see(key)
        self.paint()

    def choose(self, event):
        if self.list.selection():
            self.page = self.pages[int(self.list.selection()[0])]
            self.mono.set(self.page.mono)
            self.preview.set(False)
            self.paint()

    def change(self, action):
        if self.page is None:
            return
        i = self.pages.index(self.page)
        if action == "remove":
            self.pages.pop(i)
        elif action == "rotate":
            self.page.rotate()
        elif action == "reset":
            self.page.reset()
        elif 0 <= i + action < len(self.pages):
            self.pages.insert(i + action, self.pages.pop(i))
            i += action
        self.refresh(i)

    def filter(self):
        if self.page:
            self.page.mono = self.mono.get()
            self.preview.set(True)
            self.paint()

    def paint(self, event=None):
        pane = self.canvas
        pane.delete("all")
        w, h = pane.winfo_width(), pane.winfo_height()
        if self.page is None:
            self.info.set("Add photos or send a page from your phone.")
            pane.create_text(
                w // 2,
                h // 2,
                text="Your page will appear here.",
                fill=colors.muted,
                font=("Segoe UI", 12),
            )
            return
        if self.preview.get():
            try:
                source = self.page.render()
            except ValueError as exc:
                self.preview.set(False)
                source = self.page.image
                messagebox.showwarning("Preview", str(exc))
        else:
            source = self.page.image
        self.zoom = min(max(1, w - 46) / source.width, max(1, h - 46) / source.height)
        size = (
            max(1, round(self.zoom * source.width)),
            max(1, round(self.zoom * source.height)),
        )
        self.x, self.y = (w - size[0]) // 2, (h - size[1]) // 2
        self.image = ImageTk.PhotoImage(source.resize(size, Image.Resampling.LANCZOS))
        pane.create_image(self.x, self.y, anchor="nw", image=self.image)
        if not self.preview.get():
            self.handles()
        state = (
            "Corrected page"
            if self.preview.get()
            else "Drag the four yellow dots to the paper corners, then check Preview."
        )
        self.info.set(f"{len(self.pages)} page(s)   ·   {state}")

    def handles(self):
        self.canvas.delete("handles")
        self.dots = [
            (self.x + x * self.zoom, self.y + y * self.zoom)
            for x, y in self.page.points
        ]
        self.canvas.create_polygon(
            self.dots, outline=brand.signal, width=3, fill="", tags="handles"
        )
        for x, y in self.dots:
            self.canvas.create_oval(
                x - 8,
                y - 8,
                x + 8,
                y + 8,
                fill=brand.signal,
                outline=brand.graphite,
                width=2,
                tags="handles",
            )

    def press(self, e):
        if self.page and not self.preview.get():
            self.dragging = min(
                range(4), key=lambda i: math.dist(self.dots[i], (e.x, e.y))
            )

    def drag(self, e):
        if self.dragging is not None and self.page:
            x = max(0, min(self.page.image.width, (e.x - self.x) / self.zoom))
            y = max(0, min(self.page.image.height, (e.y - self.y) / self.zoom))
            self.page.points[self.dragging] = (x, y)
            self.handles()

    def save(self):
        if self.pages and (
            path := filedialog.asksaveasfilename(
                defaultextension=".pdf", filetypes=[("PDF", "*.pdf")]
            )
        ):
            try:
                export(self.pages, path)
                self.info.set(f"Saved {len(self.pages)} page(s) to {Path(path).name}")
            except (OSError, ValueError, MemoryError) as exc:
                messagebox.showerror("Save PDF", str(exc))


if __name__ == "__main__":
    Scan().run()
