"""Small shared editor shell, copied with each tool so it can be forked alone."""

import logging
import os
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from queue import Empty, Queue
from tkinter import filedialog, messagebox, ttk

from engine import publish, with_engine
from media import Job
from playback import Playback

from desktop import Window, brand, button, colors, entry, label, row
from drops import enable_drops


class Preview:
    def __init__(self, parent, caption, height=250):
        frame = tk.Frame(parent, bg=brand.graphite)
        frame.pack(side="left", expand=True, fill="both", padx=(0, 8))
        frame.pack_propagate(False)
        frame.configure(height=height, width=340)
        self.label = label(frame, caption, color=brand.header_muted)
        self.label.pack(side="bottom", pady=10)
        self.canvas = label(frame)
        self.canvas.pack(expand=True, fill="both")

    def show(self, png, caption):
        self.image = tk.PhotoImage(data=png) if png else None
        self.canvas.configure(image=self.image or "")
        self.label.configure(text=caption)


class Studio(Window):
    def __init__(self, title, subtitle):
        super().__init__(title, subtitle, 1020, 710)
        self.controls = []
        self.working = False
        self.status = tk.StringVar(value="Open a file or drop it here.")
        self.directory = tk.StringVar()
        self.temporary = tempfile.TemporaryDirectory(prefix="nbs-")
        self.scratch = Path(self.temporary.name)
        self.player = None
        # Listen controls use an off-screen sink for videos with sound.
        self.sink = tk.Frame(self.body, width=1, height=1)
        self.sink.place(x=-2, y=-2)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Control-o>", lambda _: self.browse())
        enable_drops(self, self.accept)
        self.bar = row(self.body, pady=(0, 14))
        self.action(self.bar, "Open…", self.browse)
        self.name = label(self.bar, "No file selected", 11, bold=True, anchor="w")
        self.name.pack(side="left", fill="x", expand=True, padx=12)
        foot = row(self.body, side="bottom", pady=(0, 0))
        self.stop = button(foot, "Cancel", self.cancel)
        self.stop.pack(side="right")
        self.stop.configure(state="disabled")
        self.progress = ttk.Progressbar(foot, mode="indeterminate", length=112)
        self.progress.pack(side="right", padx=14)
        label(foot, textvariable=self.status, justify="left", anchor="w").pack(
            side="left", expand=True, fill="x"
        )
        self.outputs = row(self.body, side="bottom", pady=(14, 12))
        label(self.outputs, "Save to", bold=True).pack(side="left", padx=(0, 12))
        folder = entry(self.outputs, self.directory)
        folder.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 6))
        self.controls.append(folder)
        self.action(self.outputs, "Browse…", self.folder)
        self.action(self.outputs, "Show folder", self.show_folder)

    def action(self, parent, title, fn, primary=False):
        control = button(parent, title, fn, primary=primary)
        control.pack(side="left", padx=(0, 6))
        self.controls.append(control)
        return control

    def field(self, parent, caption, variable, width=7, values=None):
        label(parent, caption, color=colors.muted).pack(side="left", padx=(6, 6))
        if values:
            control = ttk.Combobox(
                parent,
                textvariable=variable,
                width=width,
                values=values,
                state="readonly",
            )
        else:
            control = entry(parent, variable, width)
        control.pack(side="left", ipady=5, padx=(0, 8))
        self.controls.append(control)
        return control

    def folder(self):
        if path := filedialog.askdirectory(parent=self, mustexist=True):
            self.directory.set(path)

    def destination(self):
        path = Path(self.directory.get())
        if not path.is_absolute() or not path.is_dir():
            raise ValueError("Choose an existing output folder.")
        return path

    def show_folder(self):
        try:
            os.startfile(self.destination())
        except (ValueError, OSError) as exc:
            self.status.set(str(exc))

    def browse(self):
        if not self.working:
            paths = filedialog.askopenfilenames(parent=self)
            if paths:
                self.accept(paths)

    def accept(self, paths):
        if paths and not self.working:
            self.load([Path(p) for p in paths])

    def play(self, path):
        if path and not self.working:
            try:
                if not self.player:
                    self.player = Playback()
                self.player.open(path, self.sink.winfo_id())
                self.status.set("Playing " + path.name)
            except (OSError, ValueError) as exc:
                self.status.set(str(exc))

    def silence(self):
        if self.player:
            self.player.close()

    def busy(self, flag):
        self.working = flag
        for control in self.controls:
            normal = "readonly" if isinstance(control, ttk.Combobox) else "normal"
            control.configure(state="disabled" if flag else normal)
        if flag:
            self.progress.start(14)
        else:
            self.progress.stop()
            self.stop.configure(state="disabled")

    def cancel(self):
        self.cancelled.set()
        self.status.set("Cancelling…")

    def work(self, description, process, done):
        if not self.working:
            self.silence()
            with_engine(
                self, lambda exe: self.start_job(exe, description, process, done)
            )

    def start_job(self, exe, description, process, done):
        self.status.set(description)
        self.busy(True)
        self.stop.configure(state="normal")
        self.cancelled = threading.Event()
        updates = Queue()
        job = Job(exe, self.cancelled, lambda text: updates.put(("status", text)))

        def worker():
            try:
                result = process(job)
            except Exception as exc:
                if not isinstance(exc, (ValueError, OSError)):
                    logging.getLogger(__name__).exception("Media operation failed")
                updates.put(("error", str(exc)))
            else:
                updates.put(("result", result))

        def poll():
            try:
                kind, value = updates.get_nowait()
            except Empty:
                self.after(80, poll)
                return
            if kind == "status":
                self.status.set(value)
                self.after(40, poll)
                return
            self.busy(False)
            if kind == "result":
                done(value)
            else:
                self.status.set(
                    value.splitlines()[-1] if value else "Processing failed."
                )
                if len(value) > 120:
                    messagebox.showerror("Media", value, parent=self)

        threading.Thread(target=worker, daemon=True).start()
        self.after(60, poll)

    @staticmethod
    def export(job, folder, stem, extension, render):
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            path = Path(temp) / ("render" + extension)
            render(path)
            job.check()
            return publish(path, folder, stem, extension)

    def close(self):
        if self.working:
            self.status.set("Stop the current job before closing.")
            return
        if self.player:
            self.player.dispose()
        self.temporary.cleanup()
        self.destroy()
