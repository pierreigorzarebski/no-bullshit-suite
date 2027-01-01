"""Markdown notebook with backlinks and a small offline reading view."""

import re
import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog

from desktop import FONT, colors, data_directory, label, row, table
from kit import Panel, action, card, editor, field, replace, selection
from markdown_notes import WIKI, commit, export_cards, links, path_for


class Notes(Panel):
    def __init__(self, folder=None):
        super().__init__("Notes", "Markdown", folder, 1090, 740)
        self.root_dir = self.directory
        self.learn = (Path(folder) if folder else data_directory("Learn")) / "cards.db"
        self.path = self.original = None
        self.query = tk.StringVar()
        bar = row(self.body, pady=(0, 12))
        action(bar, "New note", self.new, True)
        action(bar, "Folder…", self.choose)
        action(bar, "Save", self.save)
        action(bar, "Save copy", lambda: self.save(True))
        self.toggle = action(bar, "Preview", self.preview)
        action(bar, "Send to Learn", self.learn_cards, side="right")
        left = card(self.body, side="left", fill="y", padx=(0, 12))
        label(left, "Find notes", bold=True).pack(anchor="w", pady=(0, 6))
        field(row(left, pady=(0, 12)), self.query, 24, True)
        # Share the available height even when the suite navigation uses a row.
        lists = tk.Frame(left, bg=colors.surface)
        lists.pack(fill="both", expand=True)
        lists.columnconfigure(0, weight=1)
        for i, weight in enumerate((2, 1)):
            lists.rowconfigure(i, weight=weight, uniform="notes")
        notes = tk.Frame(lists, bg=colors.surface)
        links = tk.Frame(lists, bg=colors.surface)
        notes.grid(row=0, column=0, sticky="nsew")
        links.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        self.tree = table(notes, [("Notes", 204)], height=3)
        self.back = table(links, [("Linked from", 204)], height=2)
        for tree in (self.tree, self.back):
            tree.bind("<<TreeviewSelect>>", lambda event: self.open_row(event.widget))
        self.query.trace_add("write", lambda *_: self.list_notes())
        self.title_label = label(self.body, "Untitled", 16, bold=True, anchor="w")
        self.title_label.pack(fill="x", pady=(0, 9))
        self.body_edit = tk.Frame(self.body)
        self.body_edit.pack(fill="both", expand=True)
        self.text = editor(self.body_edit, mono=True)
        self.body_read = tk.Frame(self.body)
        self.rendered = editor(self.body_read)
        self.text.bind("<<Modified>>", lambda _: self.name())
        self.bind("<Control-s>", lambda _: self.save())
        self.bind("<Control-n>", lambda _: self.new())
        self.bind(
            "<<AppearanceChanged>>",
            lambda _: self.render() if self.body_read.winfo_manager() else None,
        )
        self.load(None)

    def name(self):
        title = self.path.stem if self.path else "Untitled"
        self.title_label.configure(
            text=title + ("  •" if self.text.edit_modified() else "")
        )

    def open_row(self, tree):
        if key := selection(tree):
            self.follow(key)

    def follow(self, name):
        try:
            path = path_for(self.root_dir, name)
            if path != self.path and self.leave():
                self.load(path)
        except (OSError, ValueError) as exc:
            self.status.set(str(exc))

    def leave(self):
        if not self.text.edit_modified():
            return True
        result = messagebox.askyesnocancel(
            "Unsaved note", "Save your changes?", parent=self
        )
        return self.save() if result else result is False

    def new(self):
        if self.leave():
            self.load(None)

    def choose(self):
        if self.leave() and (
            path := filedialog.askdirectory(parent=self, mustexist=True)
        ):
            self.root_dir = Path(path)
            self.load(None)

    def load(self, path):
        body = path.read_text(encoding="utf-8-sig") if path and path.is_file() else None
        self.path, self.original = path, body
        replace(
            self.text,
            body if body is not None else (f"# {path.stem}\n\n" if path else ""),
            False,
        )
        if body is None and path:
            self.text.edit_modified(True)
        self.edit()
        self.name()
        self.scan()
        self.status.set(
            "Use [[Title]] for a link and Question :: Answer for a flashcard. Ctrl + S saves."
        )

    def scan(self):
        self.items = {}
        self.back.delete(*self.back.get_children())
        try:
            for path in sorted(self.root_dir.glob("*.md")):
                if path.is_symlink() or not path.is_file():
                    continue
                try:
                    body = (
                        path.read_text(encoding="utf-8-sig")
                        if path.stat().st_size < 4_000_000
                        else ""
                    )
                except (OSError, UnicodeError):
                    continue
                self.items[path.stem] = (path.stem + " " + body).casefold()
                if (
                    self.path
                    and path != self.path
                    and self.path.stem.casefold() in links(body)
                ):
                    self.back.insert("", "end", iid=path.stem, values=(path.stem,))
        except OSError as exc:
            self.status.set(str(exc))
        self.list_notes()

    def list_notes(self):
        self.tree.delete(*self.tree.get_children())
        for title, body in self.items.items():
            if self.query.get().casefold() in body:
                self.tree.insert("", "end", iid=title, values=(title,))

    def save(self, copy=False):
        path = self.path
        try:
            if copy or not path:
                title = simpledialog.askstring("Save note", "Note title", parent=self)
                if not title:
                    return False
                path = path_for(self.root_dir, title)
            body = self.text.get("1.0", "end-1c")
            commit(path, body, None if copy else self.original)
        except (OSError, ValueError) as exc:
            self.status.set(str(exc))
            return False
        self.path, self.original = path, body
        self.text.edit_modified(False)
        self.scan()
        self.name()
        self.status.set(f"Saved   ·   {path}")
        return True

    def edit(self):
        self.body_read.pack_forget()
        self.body_edit.pack(fill="both", expand=True)
        self.toggle.configure(text="Preview")
        self.text.focus_set()

    def preview(self):
        if self.body_read.winfo_manager():
            self.edit()
            return
        self.body_edit.pack_forget()
        self.body_read.pack(fill="both", expand=True)
        self.toggle.configure(text="Edit")
        self.render()

    def render(self):
        t = self.rendered
        replace(t, "", False)
        t.tag_configure("strong", font=(FONT, 11, "bold"))
        t.tag_configure("code", font=("Consolas", 11), background=colors.control)
        for i in range(1, 4):
            t.tag_configure(
                f"h{i}", font=(FONT, 21 - 2 * i, "bold"), spacing1=10, spacing3=8
            )
        code = False
        for line in self.text.get("1.0", "end-1c").splitlines():
            if line.startswith("\x60\x60\x60"):
                code = not code
                continue
            if code:
                t.insert("end", line + "\n", "code")
                continue
            if header := re.match(r"^(#{1,3}) (.*)", line):
                t.insert("end", header[2] + "\n", f"h{len(header[1])}")
                continue
            for part in re.split(
                r"(\[\[.+?\]\]|\*\*.+?\*\*|\x60[^\x60]+\x60)",
                re.sub(r"^[-*] ", "• ", line),
            ):
                if link := WIKI.fullmatch(part):
                    title = link[1].strip()
                    tag = "link:" + title
                    t.tag_configure(tag, foreground=colors.focus, underline=True)
                    t.tag_bind(
                        tag, "<Button-1>", lambda _, name=title: self.follow(name)
                    )
                    t.insert("end", title, (tag,))
                elif part.startswith("**") and part.endswith("**"):
                    t.insert("end", part[2:-2], "strong")
                elif part.startswith("\x60") and part.endswith("\x60"):
                    t.insert("end", part[1:-1], "code")
                else:
                    t.insert("end", part)
            t.insert("end", "\n")
        t.configure(state="disabled")

    def learn_cards(self):
        deck = simpledialog.askstring(
            "NBS Learn",
            "Deck for lines written as Question :: Answer",
            initialvalue=self.path.stem if self.path else "Notes",
            parent=self,
        )
        if deck:
            try:
                n = export_cards(self.learn, deck, self.text.get("1.0", "end-1c"))
                self.status.set(
                    f"Added {n} cards. Existing questions kept their review history."
                )
            except (OSError, ValueError, sqlite3.Error) as exc:
                self.status.set(str(exc))

    def close(self):
        if self.leave():
            self.destroy()


if __name__ == "__main__":
    Notes().run()
