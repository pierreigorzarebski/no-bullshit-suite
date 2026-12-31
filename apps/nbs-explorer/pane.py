"""One tab. A slow folder cannot overwrite a newer navigation request."""

import tkinter as tk
from datetime import datetime
from queue import Empty, Queue
from threading import Event, Thread

from desktop import colors, table
from folders import History, human_size, snapshot, visible


class Pane(tk.Frame):
    def __init__(self, parent, folder, changed, opened):
        super().__init__(parent, bg=colors.canvas)
        self.history = History(folder)
        self.changed = changed
        self.entries = []
        self.rows = []
        self.query = ""
        self.sort = "Name"
        self.reverse = False
        self.skipped = 0
        self.loading = False
        self.error = ""
        self.stop = Event()
        self.paint_id = None
        self.poll_id = None
        self.tree = table(
            self, [("Name", 375), ("Type", 115), ("Size", 110), ("Modified", 175)]
        )
        self.tree.config(selectmode="extended")
        self.tree.bind("<Double-1>", opened)
        self.tree.bind("<Return>", opened)
        self.tree.bind("<<TreeviewSelect>>", lambda _: changed(self))
        self.tree.bind("<Control-a>", self.select_all)
        for column in self.tree["columns"]:
            self.tree.heading(column, command=lambda name=column: self.order(name))

    def select_all(self, _):
        self.tree.selection_set(self.tree.get_children())
        return "break"

    def order(self, column):
        self.reverse = not self.reverse if column == self.sort else False
        self.sort = column
        self.draw()

    def cancel(self):
        self.stop.set()
        if self.poll_id:
            self.after_cancel(self.poll_id)
            self.poll_id = None

    def destroy(self):
        self.cancel()
        if self.paint_id:
            self.after_cancel(self.paint_id)
        super().destroy()

    def load(self, path, direction=0):
        self.cancel()
        self.stop = stop = Event()
        self.error = ""
        self.loading = True
        self.changed(self)
        response = Queue()

        def worker():
            try:
                response.put(snapshot(path, stop))
            except (OSError, ValueError) as exc:
                response.put(str(exc))

        def poll():
            self.poll_id = None
            try:
                result = response.get_nowait()
            except Empty:
                self.poll_id = self.after(30, poll)
                return
            self.loading = False
            if isinstance(result, str):
                self.error = result
            else:
                self.entries, self.skipped = result
                if path != self.history.path:
                    self.query = ""
                self.history.visit(path, direction)
                self.draw()
            self.changed(self)

        Thread(target=worker, daemon=True).start()
        self.poll_id = self.after(20, poll)

    def draw(self):
        if self.paint_id:
            self.after_cancel(self.paint_id)
            self.paint_id = None
        self.tree.delete(*self.tree.get_children())
        self.rows = visible(self.entries, self.query, self.sort, self.reverse)
        for col in self.tree["columns"]:
            suffix = ("  ↓" if self.reverse else "  ↑") if col == self.sort else ""
            self.tree.heading(col, text=col + suffix)

        def batch(start):
            self.paint_id = None
            for index, item in enumerate(self.rows[start : start + 200], start):
                kind = (
                    "Folder" if item.folder else item.path.suffix[1:].upper() or "File"
                )
                size = "—" if item.folder else human_size(item.size)
                try:
                    date = datetime.fromtimestamp(item.modified).strftime(
                        "%Y-%m-%d   %H:%M"
                    )
                except (ValueError, OSError, OverflowError):
                    date = "—"
                self.tree.insert(
                    "", "end", iid=str(index), values=(item.path.name, kind, size, date)
                )
            if start + 200 < len(self.rows):
                self.paint_id = self.after(1, lambda: batch(start + 200))

        batch(0)
        self.changed(self)

    def selected(self):
        return [self.rows[int(key)] for key in self.tree.selection()]
