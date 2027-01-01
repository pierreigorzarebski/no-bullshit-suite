"""Focused push-to-talk pad. No keyboard hooks, always-on listener or audio history."""

import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from desktop import FONT, brand, button, colors, label, row
from engine import clock, publish
from speech import LANGUAGES
from take import capture, insertion
from workspace import SpeechWindow


class Dictate(SpeechWindow):
    def __init__(self):
        super().__init__("Dictate", "Push to talk")
        self.recognizer = None
        self.recording = False
        self.saved = ""
        self.level = (0, 0)
        self.auto = tk.BooleanVar(value=False)
        self.enable = self.action(self.bar, "Prepare speech", self.prepare, True)
        label(self.bar, "Default Windows microphone", color=colors.muted).pack(
            side="left", padx=8
        )
        strip = row(self.body, brand.graphite, pady=(0, 16))
        self.hold = button(strip, "Hold to speak   ·   F8", lambda: None, primary=True)
        self.hold.pack(side="left", padx=16, pady=16)
        self.hold.configure(state="disabled")
        self.hold.bind("<ButtonPress-1>", lambda _: self.begin("mouse"))
        self.hold.bind("<ButtonRelease-1>", lambda _: self.release("mouse"))
        self.hold.bind("<Unmap>", lambda _: self.release())
        self.hold.bind("<FocusOut>", lambda _: self.release())
        self.bind("<KeyPress-F8>", lambda _: self.begin("keyboard"))
        self.bind("<KeyRelease-F8>", lambda _: self.release("keyboard"))
        self.bind("<Escape>", lambda _: self.cancel() if self.working else None)
        self.elapsed = label(strip, "00:00", 14, bold=True, color=brand.header_text)
        self.elapsed.pack(side="left", padx=(4, 16))
        self.meter = ttk.Progressbar(strip, maximum=1, mode="determinate")
        self.meter.pack(side="left", expand=True, fill="x", padx=8)
        self.mode = label(strip, "MIC OFF", bold=True, color=brand.header_muted)
        self.mode.pack(side="right", padx=18)
        tools = row(self.body, side="bottom", pady=(14, 0))
        self.action(tools, "Copy all", self.copy)
        self.action(tools, "Save text…", self.save)
        self.action(tools, "Clear", self.clear)
        auto = tk.Checkbutton(
            tools,
            variable=self.auto,
            text="Copy each new take",
            bg=colors.canvas,
            fg=colors.text,
            activebackground=colors.canvas,
            activeforeground=colors.text,
            selectcolor=colors.surface,
        )
        auto.pack(side="left", padx=10)
        self.controls.append(auto)
        self.count = label(tools, "0 words", color=colors.muted)
        self.count.pack(side="right")
        panel = tk.Frame(self.body, bg=colors.surface)
        panel.pack(fill="both", expand=True)
        self.pad = tk.Text(
            panel,
            wrap="word",
            undo=True,
            height=6,
            bd=0,
            padx=18,
            pady=14,
            font=(FONT, 13),
            fg=colors.text,
            bg=colors.surface,
            insertbackground=colors.text,
            highlightthickness=2,
            highlightbackground=colors.border,
            highlightcolor=colors.focus,
        )
        scroll = ttk.Scrollbar(panel, command=self.pad.yview)
        scroll.pack(side="right", fill="y")
        self.pad.configure(yscrollcommand=scroll.set)
        self.pad.pack(fill="both", expand=True)
        self.pad.bind("<<Modified>>", self.count_words)
        self.status.set(
            "Prepare speech to enable push-to-talk. The microphone stays off until you hold the button or F8."
        )

    def count_words(self, _):
        if self.pad.edit_modified():
            self.count.configure(text=f"{len(self.text().split())} words")
            self.pad.edit_modified(False)

    def text(self):
        return self.pad.get("1.0", "end-1c")

    def prepare(self):
        def ready(result):
            self.exe, self.recognizer = result
            self.enable.pack_forget()
            self.hold.configure(state="normal")
            self.status.set(
                "Hold F8 or the button while speaking. Release to insert at the cursor. Esc cancels."
            )
            self.pad.focus_set()

        self.setup(lambda job, model: (job.exe, model), ready)

    def begin(self, source):
        if self.working or not self.recognizer:
            return "break"
        self.hold.focus_set()
        self.recording = True
        self.how = source
        self.stop_event = threading.Event()
        self.title("REC · NBS Dictate")
        self.mode.configure(text="LISTENING", fg=brand.signal)
        self.status.set(
            "Recording locally. Release to transcribe or press Esc to discard."
        )
        self.level = (0, 0)
        language = LANGUAGES[self.language.get()]

        def update(elapsed, peak):
            self.level = (elapsed, peak)

        self.run_job(
            self.exe,
            lambda job: capture(
                job, self.recognizer, language, self.stop_event, update
            ),
            self.insert,
        )
        self.refresh_meter()
        return "break"

    def refresh_meter(self):
        if self.recording:
            elapsed, peak = self.level
            self.elapsed.configure(text=clock(elapsed))
            self.meter.configure(value=peak)
            self.after(80, self.refresh_meter)

    def release(self, source=None):
        if self.recording and (source is None or self.how == source):
            self.stop_event.set()
            self.recording = False
            self.title("NBS Dictate")
            self.mode.configure(text="MIC OFF", fg=brand.header_muted)
            self.meter.configure(value=0)
            self.status.set("Transcribing the take…")
        return "break"

    def cancel(self):
        self.release()
        if hasattr(self, "cancelled"):
            super().cancel()

    def busy(self, flag):
        if not flag:
            self.release()
        self.pad.configure(state="disabled" if flag else "normal")
        super().busy(flag)

    def insert(self, text):
        pad = self.pad
        pad.edit_separator()
        if pad.tag_ranges("sel"):
            pad.mark_set("insert", "sel.first")
            pad.delete("sel.first", "sel.last")
        before = pad.get("insert-1c", "insert")
        after = pad.get("insert", "insert+1c")
        pad.insert("insert", insertion(text, before, after))
        pad.edit_separator()
        pad.see("insert")
        if pad.winfo_ismapped():
            pad.focus_set()
        self.status.set(
            "Inserted at the cursor. Review before sharing. Ctrl+Z undoes the take."
        )
        if self.auto.get():
            self.copy(text)

    def copy(self, text=None):
        value = text or self.text()
        if value:
            self.clipboard_clear()
            self.clipboard_append(value)
            self.status.set(
                "Copied the latest take." if text else "Copied the entire draft."
            )

    def save(self):
        if not self.text().strip():
            return
        if directory := filedialog.askdirectory(parent=self, mustexist=True):
            try:
                with tempfile.TemporaryDirectory(dir=directory) as temp:
                    staged = Path(temp) / "draft.txt"
                    staged.write_text(self.text(), encoding="utf-8")
                    path = publish(staged, Path(directory), "Dictation", ".txt")
                self.saved = self.text()
                self.status.set("Saved " + path.name)
            except (OSError, ValueError) as exc:
                self.status.set(str(exc))

    def discard(self):
        return (
            not self.text()
            or self.text() == self.saved
            or messagebox.askyesno(
                "Discard draft?", "Discard the unsaved text in Dictate?", parent=self
            )
        )

    def clear(self):
        if self.discard():
            self.pad.delete("1.0", "end")
            self.saved = ""

    def close(self):
        self.release()
        if self.working or self.discard():
            super().close()


if __name__ == "__main__":
    Dictate().run()
