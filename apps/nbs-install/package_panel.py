"""Review a specific WinGet package before any change."""

import os
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from desktop import label, row, table
from kit import Panel, action, editor, field, replace, selection, write_text
from packages_local import apply_package, leftovers, listing, review

VERBS = {"install": "Install", "upgrade": "Update", "uninstall": "Uninstall"}


class Browser(Panel):
    def __init__(self, mode, folder=None):
        super().__init__(VERBS[mode], "Windows Package Manager", folder, 1090, 750)
        self.mode = mode
        self.query = tk.StringVar()
        self.rows = []
        self.reviewed = None
        self.last = None
        self.report = ""
        bar = row(self.body, pady=(0, 12))
        field(bar, self.query, 22, True).bind(
            "<Return>", lambda _: self.browse(self.mode)
        )
        if mode == "install":
            action(bar, "Search", lambda: self.browse("install"), True)
            action(bar, "Updates", lambda: self.browse("upgrade"))
        else:
            action(bar, "List installed", lambda: self.browse("uninstall"), True)
        action(bar, "Windows apps…", self.settings)
        self.heading = label(self.body, "", 13, bold=True)
        self.heading.pack(anchor="w", pady=(0, 10))
        below = row(self.body, side="bottom", pady=(12, 0))
        options = row(below, pady=(0, 10))
        action(options, "Review", self.details)
        self.go = action(options, VERBS[mode] + "…", self.confirm, True)
        self.go.configure(state="disabled")
        if mode == "uninstall":
            action(options, "Check folders", self.scan)
            action(options, "Save report", self.export)
        self.view = editor(below, mono=True, height=6)
        self.listing = table(
            self.body,
            [("Name", 300), ("Package ID", 320), ("Version", 130), ("Update", 105)],
            height=4,
        )
        self.listing.bind("<<TreeviewSelect>>", lambda _: self.reset_review())
        self.listing.bind("<Double-1>", lambda _: self.details())
        self.reset_review()
        self.status.set(
            "WinGet runs only on request. Changes require a review and confirmation."
        )

    def reset_review(self):
        self.reviewed = None
        self.go.configure(state="disabled", text=VERBS[self.mode] + "…")
        self.heading.configure(
            text={
                "install": "Find a package",
                "upgrade": "Available updates",
                "uninstall": "Installed packages",
            }[self.mode]
        )
        replace(
            self.view,
            "Select a package and choose Review to check its exact ID.\n\nSource   ·   winget",
        )

    def browse(self, mode):
        if self.working:
            return
        self.mode = mode
        query = self.query.get().strip()
        self.listing.delete(*self.listing.get_children())
        self.rows = []
        self.reset_review()
        self.task(lambda: listing(mode, query), self.show_rows, "Reading WinGet…")

    def show_rows(self, rows):
        self.rows = rows
        for i, values in enumerate(rows):
            available = values[3] if self.mode == "upgrade" and len(values) > 3 else ""
            self.listing.insert("", "end", iid=str(i), values=(*values[:3], available))
        self.status.set(
            f"{len(rows)} packages   ·   Source winget   ·   Double-click to review"
        )

    def current(self):
        index = selection(self.listing)
        if index is not None:
            return tuple(self.rows[int(index)][:3])
        return None

    def details(self):
        row = self.current()
        if not row or self.working:
            return
        self.reset_review()

        def ready(text):
            if row == self.current():
                self.reviewed = row
                replace(self.view, text)
                self.go.configure(state="normal")
                self.status.set(
                    f"Check the name, version and publisher before continuing.   ·   {row[1]}"
                )

        self.task(
            lambda: review(row[1], self.mode), ready, "Checking the exact package…"
        )

    def confirm(self):
        row = self.current()
        if not row or self.working or row != self.reviewed:
            return
        mode = self.mode
        caption = VERBS[mode]
        if not messagebox.askyesno(
            caption + " package",
            f"{caption} {row[0]}?\n\nID   {row[1]}\nSource   winget\n\nThis can change your PC. Review any prompts in the WinGet window.",
            default="no",
        ):
            return
        self.reset_review()

        def done(_):
            self.listing.delete(*self.listing.get_children())
            self.rows = []
            self.status.set(
                f"WinGet completed for {row[1]}. Refresh the list to verify."
            )
            if mode == "uninstall":
                self.last = row
                self.scan(row)

        self.task(
            lambda: apply_package(row[1], mode), done, "Finish the prompts in WinGet…"
        )

    def scan(self, row=None):
        row = row or self.current() or self.last
        if not row:
            self.status.set("Select a program first.")
            return
        roots = [
            os.environ[k]
            for k in ("APPDATA", "LOCALAPPDATA", "ProgramData")
            if k in os.environ
        ]

        def ready(found):
            self.report = (
                f"Folder review for {row[0]} ({row[1]})\nName matches only. Folders may contain documents or shared files. Nothing was deleted.\n\n"
                + "\n".join(found or ["No matching top-level folders."])
            )
            self.reset_review()
            replace(self.view, self.report)
            self.status.set(
                f"Report ready for {row[0]}. Save it before changing selections."
            )

        self.task(
            lambda: leftovers(*row[:2], roots),
            ready,
            "Checking top-level folder names…",
        )

    def export(self):
        if not self.report:
            self.status.set("Check folders first.")
            return
        if name := filedialog.asksaveasfilename(
            defaultextension=".txt", filetypes=[("Text", "*.txt")]
        ):
            try:
                write_text(Path(name), self.report)
                self.status.set("Report saved.")
            except OSError as exc:
                self.status.set(str(exc))

    def settings(self):
        try:
            os.startfile("ms-settings:appsfeatures")
        except OSError as exc:
            self.status.set(str(exc))
