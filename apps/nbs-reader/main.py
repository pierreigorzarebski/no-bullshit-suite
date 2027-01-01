"""Bookmarks and highlights are local annotations, keyed by book contents."""

import tkinter as tk
from tkinter import filedialog, ttk
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from PIL import Image, ImageTk
from pypdfium2 import PdfiumError

from books import Book
from desktop import colors, label, row, table
from kit import Panel, action, card, editor, read, replace, save, selection

PROBLEMS = (
    OSError,
    ValueError,
    RuntimeError,
    KeyError,
    IndexError,
    BadZipFile,
    ParseError,
    PdfiumError,
    Image.DecompressionBombError,
)


class Reader(Panel):
    def __init__(self, folder=None):
        super().__init__("Reader", "Books and comics", folder, 1120, 790)
        self.book = None
        self.zoom = 100
        self.origin = None
        self.marking = False
        self.index = 0
        bar = row(self.body, pady=(0, 12))
        action(bar, "Open book…", self.choose, True)
        action(bar, "‹ Previous", lambda: self.goto(self.index - 1))
        action(bar, "Next ›", lambda: self.goto(self.index + 1))
        self.counter = label(bar, bold=True)
        self.counter.pack(side="left", padx=12)
        action(bar, "＋", lambda: self.scale_page(15), side="right")
        action(bar, "−", lambda: self.scale_page(-15), side="right")
        action(bar, "Highlight", self.highlight, side="right")
        action(bar, "Bookmark", self.bookmark, side="right")
        side = card(self.body, side="left", fill="y", padx=(0, 12))
        label(side, "Reading list", 14, bold=True).pack(anchor="w", pady=(0, 12))
        self.page = ttk.Combobox(side, state="readonly", width=27)
        self.page.pack(fill="x", ipady=5, pady=(0, 14))
        self.page.bind("<<ComboboxSelected>>", lambda _: self.goto(self.page.current()))
        action(row(side, side="bottom", pady=(12, 0)), "Remove mark", self.remove)
        self.marks = table(side, [("Marks", 183)])
        self.marks.bind("<<TreeviewSelect>>", self.jump)
        self.area = tk.Frame(self.body, bg=colors.surface)
        self.area.pack(fill="both", expand=True)
        self.bind("<Prior>", lambda _: self.goto(self.index - 1))
        self.bind("<Next>", lambda _: self.goto(self.index + 1))
        self.status.set(
            "Open a PDF, EPUB or CBZ. Marks and the last page stay on this PC."
        )
        label(self.area, "Open a book to start reading", 16, bold=True).place(
            relx=0.5, rely=0.5, anchor="center"
        )

    def choose(self):
        if path := filedialog.askopenfilename(
            parent=self, filetypes=[("Books", "*.epub *.pdf *.cbz *.zip")]
        ):
            self.load(path)

    def load(self, path):
        try:
            book = Book(path)
            file = self.directory / (book.token + ".json")
            data = read(file, {"page": 0, "marks": []})
        except PROBLEMS as exc:
            self.status.set(str(exc))
            return
        if self.book:
            self.book.close()
        self.book, self.file, self.data = book, file, data
        self.page.configure(values=book.titles)
        self.goto(data["page"])
        self.refresh()

    def refresh(self):
        self.marks.delete(*self.marks.get_children())
        for n, item in enumerate(self.data["marks"]):
            self.marks.insert(
                "",
                "end",
                iid=str(n),
                values=(f"{item['page'] + 1}     {item['text'][:26]}",),
            )

    def jump(self, _):
        if key := selection(self.marks):
            mark = self.data["marks"][int(key)]
            self.goto(mark["page"])
            if "start" in mark:
                self.text.see(mark["start"])
            if "box" in mark:
                self.canvas.yview_moveto(max(0, mark["box"][1] - 0.12))

    def scale_page(self, step):
        self.zoom = min(220, max(55, self.zoom + step))
        self.goto(self.index)

    def goto(self, index):
        if not self.book or not 0 <= index < len(self.book.titles):
            return
        try:
            self.index = index
            self.data["page"] = index
            save(self.file, self.data)
            self.page.current(index)
            self.counter.configure(
                text=f"{index + 1} / {len(self.book.titles)}    ·    {self.zoom}%"
            )
            self.marking = False
            self.origin = None
            for child in self.area.winfo_children():
                child.destroy()
            self.area.update_idletasks()
            marks = [m for m in self.data["marks"] if m["page"] == index]
            if self.book.kind == ".epub":
                self.text = editor(self.area)
                self.text.configure(
                    font=("Georgia", round(14 * self.zoom / 100)),
                    padx=32,
                    pady=25,
                    spacing3=6,
                )
                replace(self.text, self.book.prose(index))
                self.text.tag_configure(
                    "mark", background="#FFDF51", foreground="#121212"
                )
                for m in marks:
                    if "start" in m:
                        self.text.tag_add("mark", m["start"], m["end"])
            else:
                width = round(max(280, self.area.winfo_width() - 20) * self.zoom / 100)
                image = self.book.image(index, width)
                self.photo = ImageTk.PhotoImage(image)
                c = self.canvas = tk.Canvas(
                    self.area,
                    bg=colors.border,
                    highlightthickness=0,
                    scrollregion=(0, 0, *image.size),
                )
                for orient, side, fill, fn in [
                    ("vertical", "right", "y", c.yview),
                    ("horizontal", "bottom", "x", c.xview),
                ]:
                    scroll = ttk.Scrollbar(self.area, orient=orient, command=fn)
                    scroll.pack(side=side, fill=fill)
                    c.configure(
                        **{("y" if fill == "y" else "x") + "scrollcommand": scroll.set}
                    )
                c.pack(fill="both", expand=True)
                c.create_image(0, 0, anchor="nw", image=self.photo)
                c.bind(
                    "<MouseWheel>",
                    lambda e: c.yview_scroll(-int(e.delta / 120), "units"),
                )
                c.bind("<Button-1>", self.begin)
                c.bind("<B1-Motion>", self.drag)
                c.bind("<ButtonRelease-1>", self.finish)
                for m in marks:
                    if "box" in m:
                        c.create_rectangle(
                            *(v * image.size[n % 2] for n, v in enumerate(m["box"])),
                            fill="#FFDC24",
                            stipple="gray25",
                            outline="#CF9900",
                        )
            self.status.set(
                self.book.path.name + "    ·    Page Up / Page Down to turn pages"
            )
        except PROBLEMS as exc:
            self.status.set(str(exc))

    def add(self, text, **info):
        mark = {"page": self.index, "text": text, **info}
        if mark not in self.data["marks"]:
            self.data["marks"].append(mark)
            self.refresh()
        self.goto(self.index)
        if "start" in info:
            self.text.see(info["start"])
        if "box" in info:
            self.canvas.yview_moveto(max(0, info["box"][1] - 0.12))

    def bookmark(self):
        if self.book:
            self.add("Bookmark")

    def remove(self):
        if key := selection(self.marks):
            del self.data["marks"][int(key)]
            self.refresh()
            self.goto(self.index)

    def highlight(self):
        if not self.book:
            return
        if self.book.kind == ".epub":
            if not self.text.tag_ranges("sel"):
                self.status.set("Select some text first.")
                return
            self.add(
                self.text.get("sel.first", "sel.last")[:90],
                start=self.text.index("sel.first"),
                end=self.text.index("sel.last"),
            )
        else:
            self.marking = not self.marking
            self.canvas.configure(cursor="crosshair" if self.marking else "")
            self.status.set(
                "Drag across the page to highlight."
                if self.marking
                else "Highlight cancelled."
            )

    def point(self, e):
        c = self.canvas
        return (
            max(0, min(self.photo.width(), c.canvasx(e.x))),
            max(0, min(self.photo.height(), c.canvasy(e.y))),
        )

    def begin(self, e):
        if self.marking:
            self.origin = self.point(e)

    def drag(self, e):
        if self.origin:
            self.canvas.delete("drag")
            self.canvas.create_rectangle(
                *self.origin, *self.point(e), tags="drag", outline="#D9A900", width=2
            )

    def finish(self, e):
        if not self.origin:
            return
        x, y = self.origin
        xx, yy = self.point(e)
        self.origin = None
        if min(abs(xx - x), abs(yy - y)) < 3:
            return
        w, h = self.photo.width(), self.photo.height()
        self.add(
            "Highlight",
            box=[min(x, xx) / w, min(y, yy) / h, max(x, xx) / w, max(y, yy) / h],
        )

    def close(self):
        if self.book:
            self.book.close()
        self.destroy()


if __name__ == "__main__":
    Reader().run()
