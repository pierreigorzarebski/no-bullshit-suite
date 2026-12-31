import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import Image, ImageGrab, ImageTk

from desktop import Window, button, colors, label, row
from screen import capture, copy_image, select
from symbols import decode, encode


class QR(Window):
    def __init__(self):
        super().__init__("QR", "Static codes. No redirects or expiry.", 860, 550)
        self.image = None
        bar = row(self.body)
        button(bar, "Create QR", self.create, primary=True).pack(side="left")
        for title, fn in [
            ("Read file", self.open),
            ("Read screen", lambda: select(self, self.read_screen)),
            ("Read clipboard", self.clipboard),
        ]:
            button(bar, title, fn).pack(side="left", padx=(6, 0))
        self.info = tk.StringVar(
            value="Enter your text on the left or read a code from an image."
        )
        bottom = row(self.body, side="bottom", pady=(14, 0))
        button(bottom, "Save PNG", self.save).pack(side="right")
        button(bottom, "Copy image", self.copy).pack(side="right", padx=6)
        label(
            bottom,
            textvariable=self.info,
            wraplength=int(460 * self.scale),
            justify="left",
            color=colors.muted,
        ).pack(side="left")
        labels = row(self.body, pady=(20, 6))
        label(labels, "Text or URL", bold=True).pack(side="left")
        button(labels, "Copy text", self.copy_text).pack(side="right")
        self.preview = tk.Canvas(
            self.body, highlightthickness=0, bg="#FFFFFF", width=int(360 * self.scale)
        )
        self.preview.pack(side="right", fill="y", padx=(12, 0))
        self.preview.bind("<Configure>", self.paint)
        self.editor = tk.Text(
            self.body,
            font=("Segoe UI", 12),
            wrap="word",
            undo=True,
            padx=15,
            pady=14,
            bd=0,
            bg=colors.surface,
            fg=colors.text,
            insertbackground=colors.text,
        )
        self.editor.pack(fill="both", expand=True)
        self.editor.bind("<<Modified>>", self.changed)
        self.editor.focus_set()
        self.bind("<Control-Return>", lambda _: self.create())

    def changed(self, event):
        if self.editor.edit_modified():
            self.editor.edit_modified(False)
            self.image = None
            self.paint()
            self.info.set("Create QR to preview your text.")

    def paint(self, event=None):
        pane = self.preview
        pane.delete("all")
        if self.image:
            side = min(pane.winfo_width(), pane.winfo_height())
            modules = self.image.width // 10
            side = modules * max(1, side // modules)
            self.symbol = ImageTk.PhotoImage(
                self.image.resize((side, side), Image.Resampling.NEAREST)
            )
            pane.create_image(
                pane.winfo_width() // 2, pane.winfo_height() // 2, image=self.symbol
            )
        else:
            pane.create_text(
                pane.winfo_width() // 2,
                pane.winfo_height() // 2,
                text="QR preview",
                fill="#555555",
                font=("Segoe UI", 12),
            )

    def text(self):
        return self.editor.get("1.0", "end-1c")

    def copy_text(self):
        self.clipboard_clear()
        self.clipboard_append(self.text())

    def create(self):
        try:
            self.image = encode(self.text())
            self.editor.edit_modified(False)
            self.paint()
            self.info.set(
                f"{len(self.text().encode('utf-8'))} bytes   ·   {self.image.width} × {self.image.height} px   ·   Static QR"
            )
            return True
        except ValueError as exc:
            self.info.set(str(exc))
            return False

    def read(self, loader):
        try:
            image = loader()
            if not isinstance(image, Image.Image):
                raise TypeError("Copy an image first.")
            with image:
                results = decode(image)
            self.editor.delete("1.0", "end")
            self.editor.insert("1.0", "\n\n".join(results))
            self.editor.edit_modified(False)
            self.image = None
            if len(results) == 1:
                self.create()
            else:
                self.paint()
            self.info.set(
                f"Read {len(results)} code(s). Review the text before using it."
            )
        except (
            RuntimeError,
            TypeError,
            ValueError,
            OSError,
            Image.DecompressionBombError,
        ) as exc:
            self.deiconify()
            messagebox.showerror("Read QR", str(exc), parent=self)

    def open(self):
        if path := filedialog.askopenfilename():
            self.read(lambda: Image.open(path))

    def read_screen(self, rect, point):
        try:
            self.read(lambda: capture(rect))
        finally:
            self.deiconify()

    def clipboard(self):
        self.read(ImageGrab.grabclipboard)

    def export(self, fn):
        if self.image or self.create():
            try:
                fn(self.image)
            except (OSError, MemoryError) as exc:
                messagebox.showerror("Export QR", str(exc))

    def copy(self):
        self.export(lambda image: copy_image(image, self.winfo_id()))

    def save(self):
        if path := filedialog.asksaveasfilename(
            defaultextension=".png", filetypes=[("PNG", "*.png")]
        ):
            self.export(lambda image: image.save(path, "PNG"))


if __name__ == "__main__":
    QR().run()
