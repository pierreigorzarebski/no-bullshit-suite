"""Compare a real encoding with the original, then save that exact encoding."""

import shutil
import tkinter as tk

from budget import UNITS, ceiling, fit
from studio import Preview, Studio

from desktop import colors, label, row


class Compress(Studio):
    def __init__(self):
        super().__init__("Compress", "Make it fit")
        self.media = self.result = None
        self.limit = tk.StringVar(value="10")
        self.unit = tk.StringVar(value="MB")
        line = row(self.body, pady=(0, 16))
        self.field(line, "Maximum", self.limit, 10)
        self.field(line, "", self.unit, 7, list(UNITS))
        self.action(line, "Build preview", self.render, True)
        self.action(line, "Save copy", self.save)
        self.measure = label(line, color=colors.muted)
        self.measure.pack(side="right")
        panels = tk.Frame(self.body, bg=colors.canvas)
        panels.pack(fill="both", expand=True)
        self.before = Preview(panels, "Original")
        self.after_view = Preview(panels, "Encoded copy")
        listen = row(self.body, pady=(12, 0))
        self.action(listen, "Listen to original", lambda: self.listen(False))
        self.action(listen, "Listen to copy", lambda: self.listen(True))
        self.action(listen, "Stop", self.silence)
        label(listen, "JPEG  /  MP4  /  M4A", color=colors.muted).pack(side="right")
        for variable in (self.limit, self.unit):
            variable.trace_add("write", self.reset)

    def reset(self, *_):
        self.result = None
        self.after_view.show(None, "Encoded copy")
        self.measure.configure(text="")

    def listen(self, copy):
        if self.media and self.media.audio:
            if copy and not self.result:
                self.status.set("Build a preview first.")
            else:
                self.play(self.result if copy else self.media.path)
        else:
            self.status.set("Choose a file with sound.")

    def load(self, paths):
        path = paths[0]

        def inspect(job):
            media = job.probe(path)
            return media, job.preview(media, media.seconds / 3), path.stat().st_size

        def ready(result):
            self.media, png, self.size = result
            self.reset()
            self.name.configure(text=path.name)
            self.directory.set(path.parent)
            self.before.show(png, f"Original   ·   {self.size:,} bytes")
            self.status.set("Set the maximum size and build a preview.")

        self.work("Reading file…", inspect, ready)

    def render(self):
        if not self.media:
            self.status.set("Open a file first.")
            return
        try:
            limit = ceiling(self.limit.get(), self.unit.get())
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self.reset()

        def process(job):
            path = fit(job, self.media, limit, self.scratch)
            media = job.probe(path)
            return path, job.preview(media, self.media.seconds / 3), path.stat().st_size

        def ready(result):
            self.result, png, size = result
            self.after_view.show(png, f"Copy   ·   {size:,} bytes")
            self.measure.configure(
                text=f"{limit - size:,} bytes under limit", fg=colors.positive
            )
            self.status.set(
                "Verified. Save copy keeps this exact encoding."
                if size < self.size
                else "Your original is already smaller. Save only if you need the new format."
            )

        self.work("Encoding preview…", process, ready)

    def save(self):
        try:
            folder = self.destination()
            limit = ceiling(self.limit.get(), self.unit.get())
            if not self.result:
                raise ValueError("Build a preview before saving.")
        except ValueError as exc:
            self.status.set(str(exc))
            return

        def process(job):
            def copy(path):
                shutil.copyfile(self.result, path)
                if path.stat().st_size > limit:
                    raise ValueError("The copy exceeds the size limit.")

            return self.export(
                job, folder, self.media.path.stem + " - fit", self.result.suffix, copy
            )

        self.work(
            "Saving…", process, lambda path: self.status.set("Saved " + path.name)
        )


if __name__ == "__main__":
    Compress().run()
