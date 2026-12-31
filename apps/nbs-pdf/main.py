"""Arrange local PDFs and mark a rendered preview."""

import logging
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from PIL import Image, ImageTk
from pypdf.errors import PyPdfError
from pypdfium2 import PdfiumError

from desktop import Window, button, colors, label, row, table
from document import load, save


class PDF(Window):
    def __init__(self):
        super().__init__("PDF", "Arrange pages and export a new document.", 1000, 725)
        self.pages = []
        self.page = None
        self.start = None
        self.preview = None
        self.compress = tk.BooleanVar()
        self.mode = tk.StringVar(value="Fill text")
        self.size = tk.IntVar(value=12)
        self.info = tk.StringVar()
        bar = row(self.body, pady=(0, 12))
        for title, fn in [
            ("Add PDFs", self.open),
            ("Up", lambda: self.change(-1)),
            ("Down", lambda: self.change(1)),
            ("Rotate", lambda: self.change("rotate")),
            ("Remove", lambda: self.change("remove")),
        ]:
            button(bar, title, fn, primary=title == "Add PDFs").pack(
                side="left", padx=(0, 5)
            )
        button(bar, "Export PDF", lambda: self.export(False), primary=True).pack(
            side="right"
        )
        button(bar, "Save page", lambda: self.export(True)).pack(side="right", padx=5)
        ttk.Checkbutton(bar, text="Compress", variable=self.compress).pack(
            side="right", padx=4
        )
        label(self.body, textvariable=self.info, anchor="w", color=colors.muted).pack(
            side="bottom", fill="x", pady=(12, 0)
        )
        left = tk.Frame(self.body, bg=colors.canvas, width=round(300 * self.scale))
        left.pack(side="left", fill="y", padx=(0, 16))
        left.pack_propagate(False)
        label(left, "Page order", bold=True).pack(anchor="w", pady=(9, 14))
        self.list = table(left, [("#", 40), ("Source", 174), ("Page", 62)])
        self.list.bind("<<TreeviewSelect>>", self.choose)
        tools = row(self.body, pady=(0, 8))
        for mode in ("Fill text", "Redact"):
            ttk.Radiobutton(tools, text=mode, variable=self.mode, value=mode).pack(
                side="left", padx=(0, 12)
            )
        ttk.Combobox(
            tools,
            textvariable=self.size,
            state="readonly",
            values=[8, 10, 12, 14, 16, 20, 24, 36],
            width=4,
        ).pack(side="left")
        label(tools, "pt", color=colors.muted).pack(side="left", padx=6)
        button(tools, "Undo mark", self.undo).pack(side="right")
        self.canvas = tk.Canvas(
            self.body, bg=colors.control, bd=0, highlightthickness=0, cursor="crosshair"
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.paint)
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.refresh()

    def report(self, exc):
        logging.getLogger(__name__).exception("PDF operation failed")
        messagebox.showerror("PDF", str(exc), parent=self)

    def open(self):
        for path in filedialog.askopenfilenames(filetypes=[("PDF", "*.pdf")]):
            try:
                self.pages.extend(load(path))
            except (
                OSError,
                ValueError,
                TypeError,
                RuntimeError,
                PyPdfError,
                PdfiumError,
                MemoryError,
            ) as exc:
                self.report(exc)
        self.refresh()

    def refresh(self, index=0):
        self.list.delete(*self.list.get_children())
        self.page = None
        self.preview = None
        for i, page in enumerate(self.pages):
            self.list.insert(
                "",
                "end",
                iid=str(i),
                values=(
                    i + 1,
                    page.source.name,
                    str(page.index + 1) + (" *" if page.marks else ""),
                ),
            )
        if self.pages:
            key = str(min(index, len(self.pages) - 1))
            self.list.selection_set(key)
            self.list.focus(key)
            self.list.see(key)
        self.paint()

    def choose(self, event):
        if self.list.selection():
            page = self.pages[int(self.list.selection()[0])]
            if page is not self.page:
                self.page = page
                self.preview = None
                self.paint()

    def change(self, action):
        if self.page is None:
            return
        i = self.pages.index(self.page)
        if action == "remove":
            self.pages.pop(i)
        elif action == "rotate":
            try:
                self.page.rotate()
            except ValueError as exc:
                self.info.set(str(exc))
                return
        elif 0 <= i + action < len(self.pages):
            self.pages.insert(i + action, self.pages.pop(i))
            i += action
        self.refresh(i)

    def paint(self, event=None):
        pane = self.canvas
        pane.delete("all")
        w, h = pane.winfo_width(), pane.winfo_height()
        if self.page is None:
            self.info.set(
                "Add one or more files. Save page extracts the selected page."
            )
            pane.create_text(
                w // 2,
                h // 2,
                text="Add PDFs to preview the pages.",
                font=("Segoe UI", 12),
                fill=colors.muted,
            )
            return
        if self.preview is None:
            try:
                self.preview = self.page.paint()
            except (
                OSError,
                ValueError,
                TypeError,
                RuntimeError,
                PyPdfError,
                PdfiumError,
                MemoryError,
            ) as exc:
                self.page = None
                self.report(exc)
                return
        ratio = min(
            max(1, w - 16) / self.preview.width, max(1, h - 16) / self.preview.height
        )
        self.w, self.h = (
            max(1, int(ratio * self.preview.width)),
            max(1, int(ratio * self.preview.height)),
        )
        self.x, self.y = (w - self.w) // 2, (h - self.h) // 2
        self.display = ImageTk.PhotoImage(
            self.preview.resize((self.w, self.h), Image.Resampling.LANCZOS)
        )
        pane.create_image(self.x, self.y, anchor="nw", image=self.display)
        notes = (
            "Marks flatten the export to images. Check all redactions."
            if any(p.marks for p in self.pages)
            else "Click to place text, or select Redact and drag over content."
        )
        self.info.set(
            f"{len(self.pages)} page(s)   ·   {self.page.rotation}° added   ·   {notes}"
        )

    def point(self, e):
        return ((e.x - self.x) / self.w, (e.y - self.y) / self.h)

    def press(self, e):
        if self.page is None:
            return
        point = self.point(e)
        if min(point) < 0 or max(point) > 1:
            return
        if self.mode.get() == "Redact":
            self.start = point
        elif text := simpledialog.askstring(
            "Fill text", "Text to place on the page", parent=self
        ):
            self.page.fill(point, text, self.size.get())
            self.refresh(self.pages.index(self.page))

    def drag(self, e):
        if self.start:
            self.canvas.delete("box")
            x, y = self.start
            self.canvas.create_rectangle(
                self.x + x * self.w,
                self.y + y * self.h,
                e.x,
                e.y,
                fill="black",
                tags="box",
            )

    def release(self, e):
        if self.start:
            self.canvas.delete("box")
            start, self.start = self.start, None
            try:
                self.page.redact(start, tuple(max(0, min(1, k)) for k in self.point(e)))
            except ValueError as exc:
                self.info.set(str(exc))
            else:
                self.refresh(self.pages.index(self.page))

    def undo(self):
        if self.page and self.page.marks:
            self.page.marks.pop()
            self.refresh(self.pages.index(self.page))

    def export(self, single):
        pages = [self.page] if single and self.page else [] if single else self.pages
        if not pages:
            self.info.set("Select a page to export.")
            return
        if any(page.marks for page in pages) and not messagebox.askokcancel(
            "Flatten exported pages?",
            "All exported pages become images. Text, links and forms will no longer be interactive. Review the saved file before sharing.",
        ):
            return
        if path := filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            confirmoverwrite=False,
        ):
            try:
                save(pages, path, self.compress.get())
                self.info.set(f"Saved {len(pages)} page(s) to {Path(path).name}")
            except (
                OSError,
                ValueError,
                TypeError,
                RuntimeError,
                PyPdfError,
                PdfiumError,
                MemoryError,
            ) as exc:
                self.report(exc)


if __name__ == "__main__":
    PDF().run()
