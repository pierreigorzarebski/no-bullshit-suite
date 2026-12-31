"""Record a take or open a local track and export an edited copy."""

import logging
import threading
import tkinter as tk
from dataclasses import replace
from pathlib import Path
from queue import Empty, Queue
from tkinter import ttk

from clean import Options, clean
from engine import clock
from recorder import record
from studio import Preview, Studio

from desktop import button, colors, label, row


class Audio(Studio):
    def __init__(self):
        super().__init__("Audio", "Record & clean")
        self.media = self.result = None
        self.recording = False
        music = Path.home() / "Music"
        self.directory.set(music if music.is_dir() else Path.home())
        self.action(self.bar, "Record microphone", self.record)
        self.finish = button(self.bar, "Stop & save WAV", self.stop_recording)
        self.finish.pack(side="left")
        self.finish.configure(state="disabled")
        meter = row(self.body, pady=(0, 12))
        self.time = label(meter, "00:00", 12, bold=True)
        self.time.pack(side="left", padx=(0, 14))
        self.meter = ttk.Progressbar(meter, maximum=1, mode="determinate")
        self.meter.pack(side="left", fill="x", expand=True)
        label(meter, "Default Windows input", color=colors.muted).pack(
            side="right", padx=(12, 0)
        )
        panels = tk.Frame(self.body, bg=colors.canvas)
        panels.pack(fill="both", expand=True)
        self.wave = Preview(panels, "Waveform   ·   first five minutes")
        listen = row(self.body, pady=(10, 8))
        self.action(
            listen,
            "Play original",
            lambda: self.play(self.media.path if self.media else None),
        )
        self.action(listen, "Play export", lambda: self.play(self.result))
        self.action(listen, "Stop", self.silence)
        label(listen, "Your original stays intact.", color=colors.muted).pack(
            side="right"
        )
        line = row(self.body, pady=(0, 6))
        self.trim, self.noise, self.norm = [
            tk.BooleanVar(value=v) for v in (True, False, True)
        ]
        for caption, variable in (
            ("Trim silent edges", self.trim),
            ("Reduce noise", self.noise),
            ("Normalize", self.norm),
        ):
            box = tk.Checkbutton(
                line,
                bg=colors.canvas,
                fg=colors.text,
                activeforeground=colors.text,
                activebackground=colors.canvas,
                selectcolor=colors.surface,
                text=caption,
                variable=variable,
            )
            box.pack(side="left", padx=(0, 12))
            self.controls.append(box)
        self.target = tk.StringVar(value="-16")
        self.format = tk.StringVar(value="WAV")
        self.field(line, "LUFS", self.target, 5)
        self.field(line, "Format", self.format, 7, ["WAV", "FLAC", "MP3"])
        self.action(line, "Export copy", self.save, True)
        self.status.set("Open a file or choose a save folder and record a take.")

    def load(self, paths):
        path = paths[0]

        def inspect(job):
            media = job.probe(path)
            if not media.audio:
                raise ValueError("Choose a recording or a video with sound.")
            return media, job.preview(
                replace(media, width=0, height=0), width=860, height=160
            )

        def ready(result):
            self.media, png = result
            self.result = None
            self.directory.set(path.parent)
            self.name.configure(text=path.name)
            self.wave.show(
                png,
                f"{self.media.seconds:.2f} seconds   ·   waveform shows up to 5 minutes",
            )
            self.status.set("Ready to export a copy.")

        self.work("Reading audio…", inspect, ready)

    def save(self):
        if not self.media:
            self.status.set("Open a recording first.")
            return
        try:
            options = Options(
                self.trim.get(),
                self.noise.get(),
                self.norm.get(),
                int(self.target.get()),
            )
            folder = self.destination()
        except ValueError as exc:
            self.status.set(str(exc))
            return
        stem = self.media.path.stem + " - clean"
        extension = "." + self.format.get().lower()

        def ready(path):
            self.result = path
            self.status.set("Saved " + path.name)

        self.work(
            "Preparing export…",
            lambda job: self.export(
                job,
                folder,
                stem,
                extension,
                lambda path: clean(job, self.media, options, path),
            ),
            ready,
        )

    def record(self):
        try:
            folder = self.destination()
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self.silence()
        self.busy(True)
        self.recording = True
        self.finish.configure(state="normal")
        self.status.set("Recording microphone · Stop & save WAV to finish.")
        self.title("REC · NBS Audio")
        self.stop_event = threading.Event()
        events = Queue()

        def worker():
            try:
                path = record(
                    folder,
                    self.stop_event,
                    lambda elapsed, peak: events.put((elapsed, peak)),
                )
            except Exception as exc:
                logging.getLogger(__name__).exception("Recording failed")
                events.put(("error", str(exc)))
            else:
                events.put(("done", path))

        def poll():
            while True:
                try:
                    kind, value = events.get_nowait()
                except Empty:
                    self.after(80, poll)
                    return
                if kind in ("done", "error"):
                    break
                self.time.configure(text=clock(kind))
                self.meter.configure(value=value)
            self.recording = False
            self.busy(False)
            self.finish.configure(state="disabled")
            self.title("NBS Audio")
            self.meter.configure(value=0)
            if kind == "error":
                self.status.set(value)
            else:
                self.status.set("Saved " + value.name)
                self.load([value])

        threading.Thread(target=worker, daemon=True).start()
        self.after(80, poll)

    def stop_recording(self):
        self.stop_event.set()
        self.finish.configure(state="disabled")
        self.status.set("Saving recording…")


if __name__ == "__main__":
    Audio().run()
