"""Review local speech recognition one timed caption at a time."""

import tempfile
import tkinter as tk
import winsound
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from desktop import colors, entry, label, row, table
from drops import enable_drops
from speech import LANGUAGES, Cue, recognize
from subtitles import encode, milliseconds, save, stamp
from workspace import SpeechWindow


class Transcribe(SpeechWindow):
    def __init__(self):
        super().__init__("Transcribe", "Local subtitles")
        self.source = None
        self.cues = []
        self.selected = None
        self.dirty = False
        self.preview = None
        self.format = tk.StringVar(value="SRT")
        self.start, self.end, self.line = (tk.StringVar() for _ in range(3))
        self.action(self.bar, "Open…", self.browse)
        self.action(self.bar, "Transcribe", self.transcribe, True)
        self.name = label(self.bar, "No recording selected", 11, bold=True, anchor="w")
        self.name.pack(side="left", fill="x", expand=True, padx=6)
        tools = row(self.body, side="bottom", pady=(14, 0))
        self.action(tools, "Copy text", self.copy)
        self.action(tools, "Export…", self.export)
        fmt = ttk.Combobox(
            tools,
            textvariable=self.format,
            state="readonly",
            values=["SRT", "VTT", "TXT"],
            width=7,
        )
        fmt.pack(side="left", ipady=5)
        self.controls.append(fmt)
        self.count = label(tools, "No captions", color=colors.muted)
        self.count.pack(side="right")
        editor = row(self.body, side="bottom", pady=(12, 0))
        self.action(editor, "Apply", self.apply)
        for tag, var, width in (
            ("In", self.start, 12),
            ("Out", self.end, 12),
            ("Text", self.line, 12),
        ):
            label(editor, tag, color=colors.muted).pack(side="left", padx=(6, 6))
            box = entry(editor, var, width)
            box.pack(side="left", ipady=5, fill="x", expand=var is self.line)
            box.bind("<Return>", lambda _: self.apply())
            self.controls.append(box)
        self.action(editor, "Play line", self.play)
        self.action(editor, "Remove", self.remove)
        self.list = table(
            self.body, [("In", 130), ("Out", 130), ("Caption", 580)], height=6
        )
        self.list.bind("<<TreeviewSelect>>", self.select)
        self.bind("<Control-o>", lambda _: self.browse())
        enable_drops(self, self.accept)
        self.status.set(
            "Open a recording or drop a video here. Recognition runs on this PC."
        )

    def discard(self):
        return not (self.dirty or self.changed()) or messagebox.askyesno(
            "Discard transcript?",
            "Discard the current transcript and any unexported changes?",
            parent=self,
        )

    def close(self):
        if self.working or self.discard():
            self.stop_preview()
            super().close()

    def browse(self):
        if not self.working and (path := filedialog.askopenfilename(parent=self)):
            self.accept([path])

    def accept(self, paths):
        if self.working or not paths:
            return
        path = Path(paths[0])
        if not path.is_file():
            self.status.set("Choose a local audio or video file.")
            return
        if not self.discard():
            return
        self.stop_preview()
        self.source = path
        self.name.configure(text=path.name)
        self.populate([])
        self.status.set("Choose the spoken language or use automatic detection.")

    def transcribe(self):
        if not self.source:
            self.status.set("Open a file first.")
            return
        if not self.discard():
            return
        self.stop_preview()
        language = LANGUAGES[self.language.get()]

        def process(job, recognizer):
            return job.exe, recognize(job, recognizer, self.source, language)

        def ready(result):
            self.exe, cues = result
            self.populate(cues)
            self.status.set("Review each line and its timing before export.")

        self.setup(process, ready)

    @staticmethod
    def values(cue):
        return stamp(cue.start), stamp(cue.end), cue.text

    def populate(self, cues, index=0):
        self.cues = cues
        self.dirty = bool(cues)
        self.list.delete(*self.list.get_children())
        for i, cue in enumerate(cues):
            self.list.insert("", "end", iid=str(i), values=self.values(cue))
        self.count.configure(text=f"{len(cues)} captions")
        self.selected = None
        if cues:
            index = min(index, len(cues) - 1)
            self.edit(index)
            self.list.selection_set(str(index))
            self.list.see(str(index))
        else:
            for field in (self.start, self.end, self.line):
                field.set("")

    def edit(self, index):
        self.selected = index
        a, b, text = self.values(self.cues[index])
        self.start.set(a)
        self.end.set(b)
        self.line.set(text)

    def changed(self):
        return self.selected is not None and (
            self.start.get(),
            self.end.get(),
            self.line.get(),
        ) != self.values(self.cues[self.selected])

    def select(self, _):
        items = self.list.selection()
        if not items or int(items[0]) == self.selected:
            return
        if self.working or not self.apply():
            if self.selected is not None:
                self.list.selection_set(str(self.selected))
            return
        self.edit(int(items[0]))

    def apply(self):
        if not self.changed():
            return True
        i = self.selected
        try:
            cue = Cue(
                milliseconds(self.start.get()),
                milliseconds(self.end.get()),
                " ".join(self.line.get().split()),
            )
            if (
                i
                and cue.start < self.cues[i - 1].end
                or i + 1 < len(self.cues)
                and cue.end > self.cues[i + 1].start
            ):
                raise ValueError("This timing overlaps another line.")
        except ValueError as exc:
            self.status.set(str(exc))
            return False
        self.cues[i] = cue
        self.list.item(str(i), values=self.values(cue))
        self.edit(i)
        self.dirty = True
        self.status.set("Caption updated.")
        return True

    def remove(self):
        if self.selected is not None and messagebox.askyesno(
            "Remove caption?", "Remove this line from the transcript?", parent=self
        ):
            self.cues.pop(self.selected)
            self.populate(self.cues, self.selected)

    def stop_preview(self):
        if self.preview:
            winsound.PlaySound(None, 0)
            self.preview.cleanup()
            self.preview = None

    def play(self):
        if self.selected is None or not self.apply():
            return
        self.stop_preview()
        cue = self.cues[self.selected]
        self.preview = tempfile.TemporaryDirectory(prefix="nbs-line-")
        path = Path(self.preview.name) / "line.wav"

        def extract(job):
            job.run(
                [
                    "-ss",
                    str(cue.start / 1000),
                    *job.source(self.source),
                    "-t",
                    str((cue.end - cue.start) / 1000),
                    "-map",
                    "0:a:0",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-c:a",
                    "pcm_s16le",
                    path,
                ]
            )
            return path

        def listen(path):
            try:
                winsound.PlaySound(
                    str(path),
                    winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
                )
                self.status.set("Playing the selected line.")
            except RuntimeError as exc:
                self.status.set(str(exc))

        self.run_job(self.exe, extract, listen)

    def copy(self):
        if self.cues and self.apply():
            self.clipboard_clear()
            self.clipboard_append(encode(self.cues, "TXT").strip())
            self.status.set("Copied transcript.")

    def export(self):
        if not self.cues or not self.apply():
            self.status.set("Check your captions before exporting.")
            return
        if folder := filedialog.askdirectory(
            parent=self, initialdir=self.source.parent, mustexist=True
        ):
            try:
                path = save(self.cues, self.format.get(), self.source, Path(folder))
                self.dirty = False
                self.status.set("Saved " + path.name)
            except (OSError, ValueError) as exc:
                self.status.set(str(exc))


if __name__ == "__main__":
    Transcribe().run()
