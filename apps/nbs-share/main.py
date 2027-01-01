"""Preview the exact file list before opening a temporary download link."""

import math
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from PIL import Image, ImageTk

from desktop import Window, button, colors, label, row, table
from lan import interfaces
from sharing import Link, inventory
from symbols import encode


class Share(Window):
    def __init__(self):
        super().__init__("Share", "Local network", 990, 665)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.files = ()
        self.link = None
        self.timer = None
        self.minutes = tk.IntVar(value=15)
        hosts = interfaces()
        self.host = tk.StringVar(value=hosts[0])
        self.status = tk.StringVar(value="Choose a folder to review its contents.")
        self.caption = tk.StringVar(value="Files to share")
        bar = row(self.body, pady=(0, 16))
        choose = button(bar, "Choose folder…", self.choose)
        choose.pack(side="left")
        label(bar, "Interface", color=colors.muted).pack(side="left", padx=(20, 7))
        network = ttk.Combobox(
            bar, values=hosts, width=16, textvariable=self.host, state="readonly"
        )
        network.pack(side="left", ipady=4)
        label(bar, "Minutes", color=colors.muted).pack(side="left", padx=(20, 7))
        duration = ttk.Combobox(
            bar,
            values=(5, 15, 30, 60),
            width=5,
            textvariable=self.minutes,
            state="readonly",
        )
        duration.pack(side="left", ipady=4)
        self.settings = (choose, network, duration)
        self.action = button(bar, "Start sharing", self.toggle, primary=True)
        self.action.pack(side="right")
        footer = row(self.body, side="bottom", pady=(14, 0))
        label(
            footer,
            textvariable=self.status,
            wraplength=int(850 * self.scale),
            justify="left",
        ).pack(anchor="w")
        frame = tk.Frame(
            self.body, bg=colors.surface, padx=18, pady=16, width=int(320 * self.scale)
        )
        frame.pack(side="right", fill="y", padx=(14, 0))
        frame.pack_propagate(False)
        self.heading = label(frame, "Scan to download", 14, bold=True)
        self.heading.pack()
        self.code = label(
            frame,
            "Start sharing to generate a QR code.",
            color=colors.muted,
            wraplength=int(220 * self.scale),
        )
        self.code.pack(expand=True)
        self.copy = button(frame, "Copy link", self.copy_link)
        self.copy.pack(pady=(4, 14))
        self.copy.configure(state="disabled")
        label(
            frame,
            "Use trusted networks only. Anyone with the link can download these files over unencrypted HTTP.",
            color=colors.muted,
            wraplength=int(275 * self.scale),
            justify="left",
        ).pack()
        left = tk.Frame(self.body, bg=colors.surface, padx=18, pady=16)
        left.pack(fill="both", expand=True)
        label(left, textvariable=self.caption, size=14, bold=True, anchor="w").pack(
            fill="x"
        )
        label(
            left,
            "Visible files only. Subfolders and links are excluded.",
            color=colors.muted,
        ).pack(anchor="w", pady=(4, 15))
        self.tree = table(left, [("File name", 300), ("Bytes", 115)])
        self.tree.column("Bytes", anchor="e", stretch=False)
        self.tree.heading("Bytes", anchor="e")

    def choose(self):
        if folder := filedialog.askdirectory(parent=self, mustexist=True):
            self.review(Path(folder))

    def review(self, folder):
        self.tree.delete(*self.tree.get_children())
        self.caption.set("Files to share")
        self.files = ()
        try:
            self.files = inventory(folder)
        except (OSError, ValueError) as exc:
            self.status.set(str(exc))
            return
        self.caption.set(f"{len(self.files)} files   /   {folder.name or folder}")
        for file in self.files:
            self.tree.insert(
                "", "end", values=(file.path.name, f"{file.info.st_size:,}")
            )
        self.status.set(f"Review before sharing   ·   {folder}")

    def toggle(self):
        if self.link:
            self.stop()
            return
        if not self.files:
            self.status.set("Choose a folder with visible files first.")
            return
        try:
            self.link = Link(self.host.get(), self.files, self.minutes.get() * 60)
            image = encode(self.link.url)
            side = int(220 * self.scale)
            self.qr = ImageTk.PhotoImage(
                image.resize((side, side), Image.Resampling.NEAREST)
            )
        except (OSError, ValueError, RuntimeError) as exc:
            self.stop(str(exc))
            return
        self.code.configure(image=self.qr)
        self.copy.configure(state="normal")
        self.action.configure(text="Stop sharing")
        for control in self.settings:
            control.configure(state="disabled")
        self.status.set(
            "Loopback only. This link works on this PC."
            if self.host.get().startswith("127.")
            else "Sharing now. Scan on a device on the same network."
        )
        self.tick()

    def tick(self):
        self.timer = None
        if not self.link.live():
            self.stop("Link expired.")
            return
        minutes, seconds = divmod(math.ceil(self.link.deadline - time.monotonic()), 60)
        self.heading.configure(text=f"Link expires in {minutes:02}:{seconds:02}")
        self.timer = self.after(500, self.tick)

    def copy_link(self):
        if self.link and self.link.live():
            self.clipboard_clear()
            self.clipboard_append(self.link.url)
            self.status.set("Link copied. Share it only with people you trust.")

    def stop(self, message="Sharing stopped."):
        if self.timer:
            self.after_cancel(self.timer)
            self.timer = None
        if self.link:
            self.link.stop()
            self.link = None
        self.qr = None
        self.code.configure(image="")
        self.copy.configure(state="disabled")
        self.heading.configure(text="Scan to download")
        self.action.configure(text="Start sharing")
        for control in self.settings:
            control.configure(
                state="readonly" if isinstance(control, ttk.Combobox) else "normal"
            )
        self.status.set(message)

    def close(self):
        self.stop()
        self.destroy()


if __name__ == "__main__":
    Share().run()
