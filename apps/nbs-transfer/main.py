"""Direct PC-to-PC delivery with two explicit approvals and no relay."""

import os
import tkinter as tk
from pathlib import Path
from queue import Empty
from tkinter import filedialog, ttk

from desktop import Window, button, colors, data_directory, entry, label, row
from drops import enable_drops
from lan import endpoint, interfaces
from pairing import Session
from transfer import SERVICE, accept, human, offer


class IP2IPTransfer(Window):
    def __init__(self, folder=None):
        super().__init__("IP2IP Transfer", "Local network", 990, 666)
        self.folder = folder or data_directory("Transfer")
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.session = None
        self.file = None
        self.address = tk.StringVar()
        values = interfaces()
        self.host = tk.StringVar(value=values[0])
        self.destination = tk.StringVar()
        self.status = tk.StringVar(value="The receiver creates an invitation first.")
        self.controls = []
        panels = tk.Frame(self.body, bg=colors.canvas)
        panels.pack(fill="x")
        panels.columnconfigure((0, 1), weight=1, uniform="half")
        for i in range(2):
            box = tk.Frame(panels, bg=colors.surface, padx=20, pady=17)
            box.grid(row=0, column=i, sticky="nsew", padx=(10 if i else 0, 0))
            label(box, "Send a file" if i else "Receive a file", 16, bold=True).pack(
                anchor="w"
            )
            title = row(box, pady=(14, 4))
            label(
                title, "Receiver address" if i else "Local interface", bold=True
            ).pack(side="left")
            target = (
                entry(box, self.address)
                if i
                else ttk.Combobox(
                    box, values=values, state="readonly", textvariable=self.host
                )
            )
            target.pack(fill="x", ipady=6)
            self.controls.append(target)
            pick = row(box, pady=(14, 12))
            choose = button(
                pick,
                "Choose file…" if i else "Save to…",
                self.choose if i else self.browse,
            )
            choose.pack(side="left", padx=(0, 12))
            self.controls.append(choose)
            caption = label(
                pick,
                "Drop one file here" if i else "Choose a destination",
                anchor="w",
                color=colors.muted,
            )
            caption.pack(side="left", fill="x", expand=True)
            if i:
                self.file_label = caption
            else:
                self.folder_label = caption
            action = button(
                box,
                "Connect & send" if i else "Create invitation",
                lambda send=bool(i): self.begin(send),
                primary=bool(i),
            )
            action.pack(anchor="w")
            self.controls.append(action)
        self.card = tk.Frame(self.body, bg=colors.surface, padx=20, pady=14)
        self.card.pack(fill="both", expand=True, pady=(14, 0))
        foot = row(self.body, side="bottom", pady=(14, 0))
        self.cancel = button(foot, "Cancel", self.stop)
        self.cancel.pack(side="right")
        self.cancel.configure(state="disabled")
        label(
            foot,
            textvariable=self.status,
            justify="left",
            wraplength=int(710 * self.scale),
            color=colors.muted,
        ).pack(side="left")
        self.progress = ttk.Progressbar(self.body, mode="determinate", maximum=1)
        self.progress.pack(fill="x", side="bottom", pady=(12, 0))
        self.explain()
        enable_drops(self, self.drop)

    def explain(self):
        self.panel(
            "Direct transfer",
            "Use the same private network. Compare the code on both PCs before accepting. The receiver can review the file name and size before any file data is sent.",
        )

    def panel(self, title, detail):
        for widget in self.card.winfo_children():
            widget.destroy()
        label(
            self.card,
            title,
            14,
            bold=True,
            wraplength=int(800 * self.scale),
            justify="left",
        ).pack(anchor="w")
        label(
            self.card,
            detail,
            color=colors.muted,
            wraplength=int(805 * self.scale),
            justify="left",
        ).pack(anchor="w", pady=8)
        return row(self.card)

    def choose(self):
        if path := filedialog.askopenfilename(parent=self):
            self.drop([path])

    def drop(self, paths):
        if self.session:
            return
        if len(paths) != 1 or not Path(paths[0]).is_file():
            self.status.set("Choose one file at a time.")
            return
        self.file = Path(paths[0])
        self.file_label.configure(text=self.file.name)
        self.status.set(f"Ready to send {human(self.file.stat().st_size)}.")

    def browse(self):
        if path := filedialog.askdirectory(parent=self, mustexist=True):
            self.destination.set(path)
            self.folder_label.configure(text=Path(path).name or path)

    def busy(self, flag):
        for widget in self.controls:
            normal = "readonly" if isinstance(widget, ttk.Combobox) else "normal"
            widget.configure(state="disabled" if flag else normal)
        self.cancel.configure(state="normal" if flag else "disabled")

    def begin(self, sending):
        if self.session:
            return
        address = self.address.get().strip()
        dest = Path(self.destination.get())
        if sending:
            if not self.file or not self.file.is_file():
                self.status.set("Choose a file first.")
                return
            try:
                endpoint(address)
            except ValueError as exc:
                self.status.set(str(exc))
                return
        elif not dest.is_absolute() or not dest.is_dir():
            self.status.set("Choose where to save incoming files.")
            return
        self.sending = sending
        self.busy(True)
        self.progress.configure(value=0)
        self.status.set("Preparing a secure connection…")
        self.panel(
            "Pairing", "Address and file controls are locked until the session ends."
        )
        self.session = Session(self.folder, SERVICE)
        if sending:
            self.session.start(
                lambda session: offer(session, self.file), address=address
            )
        else:
            self.session.start(
                lambda session: accept(session, dest), host=self.host.get()
            )
        self.after(60, self.poll)

    def answer(self):
        self.session.decide(True)
        self.panel("Approved", "Waiting for the other device…")
        self.status.set("Approval sent.")

    def copy(self, value):
        self.clipboard_clear()
        self.clipboard_append(value)
        self.status.set("Copied.")

    def handle(self, kind, value):
        if kind == "listening":
            bar = self.panel(
                value,
                "Enter this receiver address on the sending PC within two minutes.",
            )
            button(bar, "Copy address", lambda: self.copy(value)).pack(side="left")
            self.status.set("Waiting for one sender…")
        elif kind == "confirm":
            ip, code = value
            bar = self.panel(
                code,
                f"Compare all four groups with the device at {ip}. Cancel if they differ.",
            )
            button(bar, "Codes match", self.answer, primary=True).pack(side="left")
            self.status.set("Confirm the pairing on both computers.")
        elif kind == "offer":
            name, size = value
            bar = self.panel(
                name, f"{size:,} bytes  ·  Save in {self.destination.get()}"
            )
            button(bar, "Accept file", self.answer, primary=True).pack(side="left")
            button(bar, "Decline", lambda: self.session.decide(False)).pack(
                side="left", padx=8
            )
            self.status.set("Only accept files from someone you trust.")
        elif kind == "status":
            self.status.set(value)
            self.panel(
                value, "Keep both devices connected until verification is complete."
            )
        elif kind == "progress":
            total, size, rate = value
            self.progress.configure(value=total / size if size else 1)
            self.status.set(f"{human(total)} of {human(size)}    ·    {human(rate)}/s")
        elif kind == "complete":
            path, digest = value
            self.progress.configure(value=1)
            self.status.set(
                "Recipient confirmed receipt."
                if self.sending
                else f"Saved in {path.parent}"
            )
            bar = self.panel(
                ("Sent   ·   " if self.sending else "Received   ·   ") + path.name,
                "SHA-256   " + digest,
            )
            button(bar, "Copy hash", lambda: self.copy(digest)).pack(side="left")
            button(bar, "Show folder", lambda: os.startfile(path.parent)).pack(
                side="left", padx=8
            )
        elif kind == "warning":
            self.status.set(value)
        elif kind == "error":
            self.panel("Session ended", value)
            self.status.set("Create a new invitation to try again.")
        elif kind == "closed":
            self.session = None
            self.busy(False)

    def poll(self):
        while self.session:
            try:
                kind, value = self.session.events.get_nowait()
            except Empty:
                self.after(70, self.poll)
                return
            self.handle(kind, value)

    def stop(self):
        if self.session:
            self.session.stop()
            self.cancel.configure(state="disabled")

    def close(self):
        if self.session:
            self.stop()
            self.status.set("Stopping transfer. Close again after cleanup.")
        else:
            self.destroy()


if __name__ == "__main__":
    IP2IPTransfer().run()
