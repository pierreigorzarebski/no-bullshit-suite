"""MPX Capture records visible desktop pixels and optional speaker loopback."""

import logging
import os
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from area import Area, pressed
from desktop import Window, brand, button, colors, entry, label, row
from engine import clock, with_engine
from recording import Recorder
from screen import select

VIDEO = "Window or region"
AUDIO = "System audio only"
MODES = {
    "Full recording": 0,
    "Last 30 seconds": 30,
    "Last 60 seconds": 60,
    "Last 2 minutes": 120,
}


class Capture(Window):
    def __init__(self):
        super().__init__(
            "MPX Capture", "Visible pixels and Windows system audio.", 900, 602
        )
        default = Path.home() / "Videos"
        self.folder = tk.StringVar(
            value=str(default if default.is_dir() else Path.home())
        )
        self.source = tk.StringVar(value=VIDEO)
        self.mode = tk.StringVar(value=next(iter(MODES)))
        self.audio = tk.BooleanVar(value=True)
        self.mouse = tk.BooleanVar(value=False)
        self.fps = tk.StringVar(value="24")
        self.elapsed = tk.StringVar(value="00:00")
        self.state_text = tk.StringVar(value="READY")
        self.status = tk.StringVar(
            value="Click inside a visible window or drag a region after pressing Select & record. Esc cancels selection."
        )
        self.active = False
        self.recorder = None
        self.last_save = False
        self.controls = []
        banner = row(self.body, bg=brand.graphite)
        inside = row(banner, bg=brand.graphite, padx=22, pady=18)
        self.indicator = label(
            inside, textvariable=self.state_text, color=brand.signal, bold=True, size=11
        )
        self.indicator.pack(side="left")
        label(
            inside, textvariable=self.elapsed, color="#FFFFFF", bold=True, size=28
        ).pack(side="right")
        bar = row(self.body, pady=(20, 12))
        for mode in (VIDEO, AUDIO):
            control = ttk.Radiobutton(
                bar, text=mode, variable=self.source, value=mode, command=self.options
            )
            control.pack(side="left", padx=(0, 22))
            self.controls.append(control)
        settings = row(self.body, pady=(0, 12))
        label(settings, "Save", bold=True).pack(side="left", padx=(0, 12))
        self.length = ttk.Combobox(
            settings,
            textvariable=self.mode,
            state="readonly",
            values=list(MODES),
            width=19,
        )
        self.length.pack(side="left")
        self.length.bind("<<ComboboxSelected>>", self.options)
        self.rate = ttk.Combobox(
            settings,
            textvariable=self.fps,
            state="readonly",
            values=("12", "24", "30", "60"),
            width=5,
        )
        self.rate.pack(side="right")
        label(settings, "FPS", bold=True).pack(side="right", padx=8)
        self.cursor = ttk.Checkbutton(settings, text="Cursor", variable=self.mouse)
        self.cursor.pack(side="right", padx=10)
        self.sound = ttk.Checkbutton(settings, text="System audio", variable=self.audio)
        self.sound.pack(side="right", padx=10)
        output = row(self.body, pady=(4, 12))
        label(output, "Folder", bold=True).pack(side="left")
        for text, fn in [("Open", self.open_folder), ("Browse", self.browse)]:
            control = button(output, text, fn)
            control.pack(side="right", padx=(6, 0))
            self.controls.append(control)
        path = entry(output, self.folder)
        path.pack(side="left", fill="x", expand=True, ipady=6, padx=(12, 0))
        self.controls.append(path)
        keys = row(self.body, bg=colors.surface, pady=(0, 10))
        for shortcut, meaning in [
            ("Ctrl + Shift + F10", "Stop and save"),
            ("Ctrl + Shift + F9", "Save recent replay"),
        ]:
            label(keys, shortcut, bold=True).pack(side="left", padx=(15, 6), pady=14)
            label(keys, meaning, color=colors.muted).pack(side="left", padx=(0, 18))
        label(
            self.body,
            "All sound on the default output is included when enabled. No microphone. Keep the area visible and record only content you may capture.",
            color=colors.muted,
            anchor="w",
            wraplength=int(706 * self.scale),
            justify="left",
        ).pack(fill="x")
        bottom = row(self.body, side="bottom", pady=(10, 0))
        self.record_button = button(bottom, "Select & record", self.start, primary=True)
        self.record_button.pack(side="right")
        self.controls.append(self.record_button)
        self.stop_button = button(bottom, "Stop and save", self.stop)
        self.stop_button.pack(side="right", padx=6)
        self.save_button = button(bottom, "Save replay", self.save_replay)
        self.save_button.pack(side="left")
        label(
            self.body,
            textvariable=self.status,
            justify="left",
            anchor="w",
            wraplength=int(714 * self.scale),
        ).pack(side="bottom", fill="x", pady=(6, 4))
        self.options()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(80, self.poll)

    def options(self, event=None):
        video = self.source.get() == VIDEO
        editable = not self.active and video
        self.length.config(state="disabled" if self.active else "readonly")
        self.rate.config(state="readonly" if editable else "disabled")
        for widget in (self.cursor, self.sound):
            widget.config(state="normal" if editable else "disabled")
        self.stop_button.config(state="normal" if self.recorder else "disabled")
        self.save_button.config(
            state="normal" if self.recorder and self.recorder.replay else "disabled"
        )
        self.record_button.config(text="Select & record" if video else "Record audio")
        if event is not None or not self.active:
            if self.source.get() == AUDIO:
                self.status.set(
                    "Audio only uses the current Windows output device and produces M4A."
                )
            elif MODES[self.mode.get()]:
                self.status.set(
                    "Replay keeps a rolling history. Save recent segments with Ctrl + Shift + F9. Stop also saves the last interval."
                )
            else:
                self.status.set(
                    "Click inside a visible window or drag a region after pressing Select & record. Esc cancels selection."
                )

    def busy(self, flag):
        self.active = flag
        for widget in self.controls:
            widget.config(state="disabled" if flag else "normal")
        self.options()

    def browse(self):
        if folder := filedialog.askdirectory(mustexist=True):
            self.folder.set(folder)

    def open_folder(self):
        path = Path(self.folder.get())
        if path.is_dir():
            os.startfile(path.resolve())
        else:
            self.status.set("Choose an existing folder first.")

    def start(self):
        if not self.folder.get() or not Path(self.folder.get()).is_dir():
            self.status.set("Choose an existing output folder.")
            return
        with_engine(self, self.choose)

    def choose(self, engine):
        self.busy(True)
        if self.source.get() == AUDIO:
            self.begin(engine, None)
        else:

            def picked(rect, point):
                try:
                    area = Area(rect, point)
                except (ValueError, OSError) as exc:
                    self.deiconify()
                    self.busy(False)
                    self.status.set(str(exc))
                    return
                self.iconify()
                self.after(350, lambda: self.begin(engine, area))

            select(self, picked, window=True, on_cancel=lambda: self.busy(False))

    def begin(self, engine, area):
        task = Recorder(
            engine,
            Path(self.folder.get()).resolve(),
            area,
            self.audio.get() if area else True,
            int(self.fps.get()),
            self.mouse.get(),
            MODES[self.mode.get()],
        )
        self.recorder = task
        self.busy(True)
        self.last_save = False
        self.elapsed.set("00:00")
        self.state_text.set("REPLAY" if task.replay else "RECORDING")
        self.indicator.config(fg="#FF8579")
        self.status.set("Recording to a temporary folder. Stop to save.")

        def worker():
            try:
                path, reason = task.run(
                    lambda info: self.after(0, self.status.set, info)
                )
                result = f"Saved {path.name}" + ("   ·   " + reason if reason else "")
            except Exception as exc:
                logging.getLogger(__name__).exception("Recording failed")
                result = f"Recording stopped. {exc}"
            self.after(0, self.finish, result)

        threading.Thread(target=worker, daemon=True).start()

    def save_replay(self):
        if self.recorder and self.recorder.replay:
            self.status.set("Saving the latest complete segments…")
            self.recorder.save.set()

    def stop(self):
        if self.recorder and not self.recorder.stop.is_set():
            self.recorder.stop.set()
            self.state_text.set("SAVING")
            self.status.set("Finishing the recording…")
            self.stop_button.config(state="disabled")
            self.save_button.config(state="disabled")

    def poll(self):
        task = self.recorder
        if task and task.started and not task.stop.is_set():
            self.elapsed.set(clock(time.monotonic() - task.started))
            self.title(f"REC  {self.elapsed.get()}  ·  NBS MPX Capture")
            if pressed(0x79):
                self.stop()
            save = pressed(0x78)
            if save and not self.last_save:
                self.save_replay()
            self.last_save = save
        self.after(80, self.poll)

    def finish(self, result):
        self.title("NBS MPX Capture")
        self.state_text.set("READY")
        self.indicator.config(fg=brand.signal)
        self.recorder = None
        self.busy(False)
        self.status.set(result[:235])
        self.deiconify()
        self.lift()

    def close(self):
        if self.recorder:
            self.stop()
        elif not self.active:
            self.destroy()


if __name__ == "__main__":
    Capture().run()
