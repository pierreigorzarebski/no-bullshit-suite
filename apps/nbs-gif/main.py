"""Loop a real GIF or WebP preview and save the exact copy on request."""

import shutil
import tkinter as tk

from PIL import Image, ImageTk

from animation import Settings, render
from desktop import brand, button, colors, label, row
from studio import Studio


class GIF(Studio):
    def __init__(self):
        super().__init__("GIF", "Animated images")
        self.media = self.result = self.image = self.tick = None
        self.start, self.end, self.width, self.rate, self.format = [
            tk.StringVar(value=v) for v in ("0", "5", "640", "12", "GIF")
        ]
        options = row(self.body, pady=(0, 12))
        self.field(options, "In (s)", self.start, 8)
        self.field(options, "Out (s)", self.end, 8)
        self.field(options, "Width", self.width, 6)
        self.field(options, "FPS", self.rate, 4)
        self.field(options, "Format", self.format, 7, ["GIF", "WebP"])
        self.action(options, "Build loop", self.build, True)
        self.action(options, "Save copy", self.save)
        self.details = label(self.body, color=colors.muted)
        self.details.pack(anchor="w", pady=(0, 10))
        panel = tk.Frame(self.body, bg=brand.graphite)
        panel.pack(fill="both", expand=True)
        panel.pack_propagate(False)
        bar = row(panel, side="bottom", pady=8)
        self.pause = button(bar, "Pause", self.toggle)
        self.pause.pack(side="left", padx=10)
        self.pause.configure(state="disabled")
        self.counter = label(bar, "Open a recording to begin.", color=brand.header_text)
        self.counter.pack(side="left", padx=10)
        label(bar, "Silent loop", color=brand.header_muted).pack(side="right", padx=14)
        self.display = label(panel)
        self.display.pack(fill="both", expand=True)
        for field in (self.start, self.end, self.width, self.rate, self.format):
            field.trace_add("write", self.invalidate)

    def invalidate(self, *_):
        if self.tick:
            self.after_cancel(self.tick)
            self.tick = None
        if self.image:
            self.image.close()
            self.image = None
        self.result = None
        self.pause.configure(state="disabled", text="Pause")
        self.display.configure(image=self.still if self.media else "")
        self.counter.configure(
            text="Source frame   ·   Build loop to preview your settings."
        )
        if self.media:
            self.status.set("Choose a range and build the loop.")

    def load(self, paths):
        def read(job):
            media = job.probe(paths[0])
            if media.kind != "video":
                raise ValueError("Open a video recording.")
            return media, job.preview(media, width=780, height=292)

        def ready(result):
            self.media, png = result
            self.still = tk.PhotoImage(data=png)
            self.directory.set(self.media.path.parent)
            self.name.configure(text=self.media.path.name)
            self.details.configure(
                text=f"Source   ·   {self.media.width} × {self.media.height}   ·   {self.media.seconds:g} seconds"
            )
            self.start.set("0")
            self.end.set(str(min(5, self.media.seconds)))
            self.width.set(str(min(640, self.media.width)))

        self.work("Reading video…", read, ready)

    def build(self):
        if not self.media:
            self.status.set("Open a video first.")
            return
        try:
            settings = Settings(
                float(self.start.get()),
                float(self.end.get()),
                int(self.width.get()),
                int(self.rate.get()),
                self.format.get(),
            )
            settings.validate(self.media)
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self.invalidate()

        def ready(result):
            path, frames, (width, height), size = result
            self.result = path
            self.image = Image.open(path)
            self.index = 0
            self.pause.configure(state="normal", text="Pause")
            self.counter.configure(
                text=f"{settings.format}   ·   {width} × {height}   ·   {frames} frames   ·   {size:,} bytes"
            )
            self.status.set(
                "Previewing the encoded loop. Save copy keeps this exact file."
            )
            self.advance()

        self.work(
            "Building loop…",
            lambda job: render(job, self.media, settings, self.scratch),
            ready,
        )

    def advance(self):
        # Decode a single frame at a time. Hidden suite sessions keep their place.
        if self.display.winfo_ismapped():
            self.image.seek(self.index)
            frame = self.image.convert("RGBA")
            frame.thumbnail((self.display.winfo_width(), self.display.winfo_height()))
            self.photo = ImageTk.PhotoImage(frame)
            self.display.configure(image=self.photo)
            self.index = (self.index + 1) % self.image.n_frames
            delay = max(10, int(self.image.info.get("duration", 80)))
        else:
            delay = 200
        self.tick = self.after(delay, self.advance)

    def toggle(self):
        if self.tick:
            self.after_cancel(self.tick)
            self.tick = None
            self.pause.configure(text="Resume")
        elif self.image:
            self.pause.configure(text="Pause")
            self.advance()

    def save(self):
        if not self.result:
            self.status.set("Build a loop before saving.")
            return
        try:
            folder = self.destination()
        except ValueError as exc:
            self.status.set(str(exc))
            return

        def copy(job):
            return self.export(
                job,
                folder,
                self.media.path.stem + " - loop",
                self.result.suffix,
                lambda path: shutil.copyfile(self.result, path),
            )

        self.work("Saving…", copy, lambda path: self.status.set("Saved " + path.name))

    def close(self):
        if not self.working:
            self.invalidate()
        super().close()


if __name__ == "__main__":
    GIF().run()
