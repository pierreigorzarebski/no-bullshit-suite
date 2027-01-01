"""Screen and text translation. Only the explicit pack download uses the network."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from desktop import colors, label, row
from kit import Panel, action, choice, editor, replace
from language import OFFERS, fetch, install, translate
from recognize import extract
from screen import capture, select


class Translate(Panel):
    def __init__(self, folder=None):
        super().__init__("Translate", "Offline language packs", folder)
        self.packs = self.directory / "packs"
        self.pair = tk.StringVar()
        bar = row(self.body, pady=(0, 14))
        self.menu = choice(bar, self.pair, [], 26)
        action(bar, "Translate", self.run_local, True)
        action(bar, "Screen region", lambda: select(self, self.region))
        action(bar, "Get pack", self.download)
        action(bar, "Import…", self.local)
        cells = tk.Frame(self.body, bg=self.body["bg"])
        cells.pack(expand=True, fill="both")
        for col in (0, 1):
            cells.columnconfigure(col, weight=1, uniform="pairs")
        cells.rowconfigure(0, weight=1)
        for i, (name, cmd, caption) in enumerate(
            [("Source", self.clear, "Clear"), ("Translation", self.copy_result, "Copy")]
        ):
            cell = tk.Frame(cells, bg=colors.surface, padx=15, pady=15)
            cell.grid(
                row=0, column=i, sticky="nsew", padx=(0 if not i else 6, 0 if i else 6)
            )
            top = row(cell, pady=(0, 12))
            label(top, name, 14, bold=True).pack(side="left")
            action(top, caption, cmd, side="right")
            view = editor(cell)
            if i:
                self.output = view
                replace(view, "")
            else:
                self.source = view
        self.refresh()

    def refresh(self, new=None):
        self.models = {}
        for file in sorted(self.packs.glob("*/name.txt")):
            name = file.read_text(encoding="utf-8")
            if name in self.models:
                name += f" ({file.parent.name[:6]})"
            self.models[name] = file.parent
        options = list(dict.fromkeys([*self.models, *OFFERS]))
        self.menu.configure(values=options)
        self.pair.set(next((n for n, p in self.models.items() if new == p), options[0]))
        self.status.set(
            "Ready   ·   Text stays on this computer."
            if self.models
            else "Choose a pair and get its pack once, or import a trusted .argosmodel file."
        )

    def download(self):
        name = self.pair.get()
        if name in self.models:
            self.status.set("This pack is already installed.")
        elif name in OFFERS and messagebox.askyesno(
            "Download language pack",
            f"Download {name} from argos-net.com and check its SHA-256? Only the model is requested.",
        ):
            self.task(
                lambda: fetch(name, self.packs),
                self.refresh,
                "Downloading and verifying…",
            )

    def local(self):
        path = filedialog.askopenfilename(
            title="Open a trusted language pack",
            filetypes=[("Argos language pack", "*.argosmodel")],
        )
        if path:
            self.task(
                lambda: install(Path(path), self.packs), self.refresh, "Checking pack…"
            )

    def region(self, rect, _point):
        try:
            image = capture(rect)
        except OSError as exc:
            self.status.set(str(exc))
            return
        finally:
            self.deiconify()
        self.task(
            lambda: extract(image, lambda _: None),
            self.recognized,
            "Reading screen locally…",
        )

    def recognized(self, text):
        replace(self.source, text, False)
        self.run_local()

    def run_local(self):
        name = self.pair.get()
        path = self.models.get(name)
        if path is None:
            self.status.set("Get this language pack first.")
            return
        text = self.source.get("1.0", "end-1c")

        def ready(result):
            replace(self.output, result)
            self.status.set(f"{name}   ·   {len(text):,} characters   ·   Offline")

        self.task(lambda: translate(path, text), ready, "Translating locally…")

    def copy_result(self):
        self.copy(self.output.get("1.0", "end-1c"))

    def clear(self):
        if not self.working:
            replace(self.source, "", False)
            replace(self.output, "")


if __name__ == "__main__":
    Translate().run()
