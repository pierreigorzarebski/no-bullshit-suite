"""Common speech setup and cancellable background work for two standalone tools."""

import logging
import threading
import tkinter as tk
from queue import Empty, Queue
from tkinter import messagebox, ttk

from desktop import Window, button, colors, label, row
from engine import with_engine
from media import Job
from speech import LANGUAGES, cached, override, prepare


class SpeechWindow(Window):
    def __init__(self, title, subtitle):
        super().__init__(title, subtitle, 1020, 690)
        self.controls = []
        self.status = tk.StringVar()
        self.working = False
        self.language = tk.StringVar(value="Auto detect")
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bar = row(self.body, pady=(0, 14))
        self.language_box = ttk.Combobox(
            self.bar,
            textvariable=self.language,
            values=list(LANGUAGES),
            width=14,
            state="readonly",
        )
        self.language_box.pack(side="right", ipady=5)
        self.controls.append(self.language_box)
        label(self.bar, "Spoken language", color=colors.muted).pack(
            side="right", padx=10
        )
        foot = row(self.body, side="bottom", pady=(14, 0))
        self.cancel_button = button(foot, "Cancel", self.cancel)
        self.cancel_button.pack(side="right")
        self.cancel_button.configure(state="disabled")
        self.progress = ttk.Progressbar(foot, mode="indeterminate", length=116)
        self.progress.pack(side="right", padx=12)
        label(
            foot, textvariable=self.status, justify="left", anchor="w", wraplength=650
        ).pack(side="left", fill="x", expand=True)

    def action(self, parent, title, fn, primary=False):
        control = button(parent, title, fn, primary=primary)
        control.pack(side="left", padx=(0, 8))
        self.controls.append(control)
        return control

    def busy(self, flag):
        self.working = flag
        for control in self.controls:
            normal = "readonly" if isinstance(control, ttk.Combobox) else "normal"
            control.configure(state="disabled" if flag else normal)
        if flag:
            self.progress.start(14)
        else:
            self.progress.stop()
            self.cancel_button.configure(state="disabled")

    def cancel(self):
        self.cancelled.set()
        self.status.set("Cancelling…")

    def setup(self, process, done):
        if self.working:
            return
        try:
            need = not override() and not cached()
        except ValueError as exc:
            self.status.set(str(exc))
            return
        if need and not messagebox.askokcancel(
            "Local speech recognition",
            "Download whisper.cpp from GitHub and the multilingual Whisper Base model from Hugging Face?\n\n"
            "About 157 MB total, shared by Transcribe and Dictate. NBS checks file hashes before use. Audio stays on this PC.",
            parent=self,
        ):
            return

        def start(exe):
            self.run_job(exe, lambda job: process(job, prepare(job, need)), done)

        with_engine(self, start)

    def run_job(self, exe, process, done):
        self.busy(True)
        self.cancelled = threading.Event()
        self.cancel_button.configure(state="normal")
        events = Queue()
        job = Job(exe, self.cancelled, lambda text: events.put(("status", text)))

        def worker():
            try:
                result = process(job)
            except Exception as exc:
                if not isinstance(exc, (ValueError, OSError)):
                    logging.getLogger(__name__).exception("Speech job failed")
                events.put(("error", str(exc)))
            else:
                events.put(("done", result))

        def poll():
            while True:
                try:
                    kind, value = events.get_nowait()
                except Empty:
                    self.after(60, poll)
                    return
                if kind != "status":
                    break
                self.status.set(value)
            self.busy(False)
            if self.cancelled.is_set():
                self.status.set("Cancelled.")
            elif kind == "error":
                self.status.set(value or "Speech processing failed.")
            else:
                done(value)

        threading.Thread(target=worker, daemon=True).start()
        self.after(50, poll)

    def close(self):
        if self.working:
            self.status.set("Finish or cancel the current operation before closing.")
        else:
            self.destroy()
