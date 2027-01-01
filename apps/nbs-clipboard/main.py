"""Clipboard history lives only in this view. Snippets require a separate save."""

import time
import tkinter as tk
from tkinter import messagebox

from desktop import colors, label, row, table
from foreground import names, user
from history import sample, updated
from kit import (
    Panel,
    action,
    card,
    choice,
    editor,
    field,
    read,
    replace,
    save,
    selection,
)


class Clipboard(Panel):
    def __init__(self, folder=None):
        super().__init__("Clipboard", "Text and snippets", folder)
        self.file = self.directory / "snippets.json"
        self.snippets = read(self.file, [])
        self.history = []
        self.enabled = False
        self.excluded = tk.StringVar(
            value="KeePass.exe, KeePassXC.exe, 1Password.exe, Bitwarden.exe"
        )
        self.minutes = tk.StringVar(value="10")
        self.tab = tk.StringVar(value="History")
        prefs = card(self.body, fill="x", pady=(0, 12))
        top = row(prefs)
        self.toggle = action(top, "Start history", self.switch, True)
        action(top, "Clear history", self.clear)
        label(top, "Expire after", color=colors.muted).pack(side="left", padx=(10, 8))
        choice(top, self.minutes, ["1", "5", "10", "30", "60"], 4)
        label(top, "minutes", color=colors.muted).pack(side="left")
        options = row(prefs, pady=(10, 0))
        label(options, "Skip apps", bold=True).pack(side="left", padx=(0, 12))
        field(options, self.excluded, 18, True)
        controls = row(self.body, pady=(0, 12))
        menu = choice(controls, self.tab, ["History", "Snippets"], 12)
        menu.bind("<<ComboboxSelected>>", lambda _: self.render())
        action(controls, "Copy", self.again, True)
        action(controls, "Delete", self.remove)
        action(controls, "Save as snippet", self.pin)
        self.note = label(controls, "", color=colors.muted)
        self.note.pack(side="right")
        lower = card(self.body, side="bottom", fill="x", pady=(12, 0))
        label(lower, "Write a snippet", bold=True).pack(anchor="w", pady=(0, 8))
        action(lower, "Save text", self.write, side="right")
        self.text = editor(lower, height=2)
        self.listing = table(self.body, [("Text", 540), ("Retention", 110)], height=4)
        self.listing.bind("<Double-1>", lambda _: self.again())
        self.render()
        self.status.set("History is off. Only snippets you save are written to disk.")
        self.after(500, self.tick)

    def switch(self):
        if not self.enabled:
            if not messagebox.askokcancel(
                "Start text history?",
                "New text copies may include passwords or private messages. App exclusions are best effort. History runs until you stop or close this tool.",
            ):
                return
            self.sequence = user.GetClipboardSequenceNumber()
            self.enabled = True
            self.title("CLIP · NBS Clipboard")
        else:
            self.enabled = False
            self.title("NBS Clipboard")
            self.clear()
        self.toggle.configure(
            text="Stop and clear" if self.enabled else "Start history"
        )
        self.status.set(
            "Reading new text copies. Stop to clear the in-memory list."
            if self.enabled
            else "History off and cleared. Saved snippets remain."
        )
        self.render()

    def tick(self):
        if self.enabled:
            number = user.GetClipboardSequenceNumber()
            text = None
            if number and number != self.sequence:
                self.sequence = number
                try:
                    text = sample(names(self.excluded.get()))
                except (OSError, ValueError):
                    text = None
            data = updated(
                self.history, time.monotonic(), int(self.minutes.get()), text
            )
            if self.history != data:
                self.history = data
                if self.tab.get() == "History":
                    self.render()
        self.after(500, self.tick)

    def clear(self):
        self.history.clear()
        self.render()

    def render(self):
        self.listing.delete(*self.listing.get_children())
        saved = self.tab.get() == "Snippets"
        rows = self.snippets if saved else [v for _, v in self.history]
        for i, value in enumerate(rows):
            self.listing.insert(
                "",
                "end",
                iid=str(i),
                values=(
                    " ".join(value[:250].split()),
                    "On disk" if saved else "In memory",
                ),
            )
        self.note.configure(
            text=f"{len(rows)} items   ·   History {'on' if self.enabled else 'off'}"
        )

    def current(self):
        if (key := selection(self.listing)) is not None:
            i = int(key)
            return (
                self.snippets[i] if self.tab.get() == "Snippets" else self.history[i][1]
            )
        return None

    def again(self):
        if value := self.current():
            self.copy(value)
            if self.enabled:
                self.sequence = user.GetClipboardSequenceNumber()

    def remove(self):
        if (key := selection(self.listing)) is None:
            return
        if self.tab.get() == "Snippets":
            if messagebox.askyesno("Remove snippet", "Delete this saved text?"):
                self.store([v for i, v in enumerate(self.snippets) if i != int(key)])
        else:
            self.history.pop(int(key))
            self.render()

    def store(self, values):
        try:
            save(self.file, values)
        except OSError as exc:
            self.status.set(str(exc))
            return False
        self.snippets = values
        self.tab.set("Snippets")
        self.render()
        self.status.set("Saved snippets are plain text on this computer.")
        return True

    def pin(self):
        if (text := self.current()) and messagebox.askyesno(
            "Save snippet", "Keep this text on disk until you delete it?"
        ):
            self.store([text, *[s for s in self.snippets if s != text]])

    def write(self):
        text = self.text.get("1.0", "end-1c")
        if not text.strip() or len(text) > 16384:
            self.status.set("Use 1 to 16,384 characters.")
        elif self.store([text, *[s for s in self.snippets if s != text]]):
            replace(self.text, "", False)

    def close(self):
        if self.enabled:
            self.switch()
        super().close()


if __name__ == "__main__":
    Clipboard().run()
