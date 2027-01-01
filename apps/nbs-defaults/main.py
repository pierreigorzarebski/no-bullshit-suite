"""Windows choices collected in one place. Changes are always user initiated."""

import os
import tkinter as tk
from tkinter import messagebox

from desktop import colors, label, row, table
from kit import Panel, action, card, field
from preferences import association, change, startup, state


class Defaults(Panel):
    def __init__(self, folder=None):
        super().__init__("Defaults", "Windows preferences", folder, 1010, 735)
        self.suffix = tk.StringVar()
        self.formats = [".pdf", ".txt", ".md", ".png", ".jpg", ".mp3", ".mp4", ".zip"]
        bar = row(self.body, pady=(0, 12))
        self.files = action(bar, "File associations", lambda: self.tab(True), True)
        action(bar, "Startup folders", lambda: self.tab(False))
        action(bar, "Refresh", self.refresh)
        action(bar, "Startup apps…", lambda: self.settings("startupapps"), side="right")
        action(bar, "Default apps…", lambda: self.settings("defaultapps"), side="right")
        box = card(self.body, side="bottom", fill="x", pady=(14, 0))
        line = row(box)
        label(line, "File context menu", 14, bold=True).pack(side="left")
        self.toggle = action(line, "Enable", self.switch, side="right")
        self.mode = label(line, bold=True)
        self.mode.pack(side="right", padx=15)
        label(
            box,
            "Add “Open in Notepad (NBS)” to the classic right-click menu for files in your account.",
            color=colors.muted,
        ).pack(anchor="w", pady=(6, 0))
        top = row(self.body, pady=(0, 12))
        self.caption = label(top, "", 14, bold=True)
        self.caption.pack(side="left", padx=(0, 14))
        self.find = tk.Frame(top, bg=top["bg"])
        field(self.find, self.suffix, 10).bind("<Return>", lambda _: self.inspect())
        action(self.find, "Check extension", self.inspect)
        self.listing = table(
            self.body, [("Item", 250), ("Windows preference", 410)], height=4
        )
        self.tab(True)

    def tab(self, files):
        self.associations = files
        self.caption.configure(text="File associations" if files else "Startup folders")
        if files:
            self.find.pack(side="left")
        else:
            self.find.pack_forget()
        self.refresh()

    def inspect(self):
        try:
            item, _ = association(self.suffix.get())
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self.formats = [item, *[f for f in self.formats if f != item]]
        self.refresh()

    def refresh(self):
        try:
            self.listing.delete(*self.listing.get_children())
            data = map(association, self.formats) if self.associations else startup()
            for item in data:
                self.listing.insert("", "end", values=item)
            self.status.set(
                "Use Default apps to change the handler for an extension."
                if self.associations
                else "Folder entries only. Open Startup apps to see additional registrations and turn apps on or off."
            )
            mode = state()
            self.mode.configure(text=mode)
            self.toggle.configure(
                text="Remove" if mode == "On" else "Enable",
                state="disabled" if mode == "Modified" else "normal",
            )
        except OSError as exc:
            self.status.set(str(exc))

    def settings(self, page):
        try:
            os.startfile("ms-settings:" + page)
        except OSError as exc:
            self.status.set(str(exc))

    def switch(self):
        enable = self.mode.cget("text") == "Off"
        title = "Add" if enable else "Remove"
        if messagebox.askyesno(
            "File context menu",
            f"{title} the NBS Notepad command in your Windows account?\n\nThis changes one user menu entry and leaves file associations intact.",
        ):
            try:
                change(enable)
                self.refresh()
            except (OSError, ValueError) as exc:
                self.status.set(str(exc))


if __name__ == "__main__":
    Defaults().run()
