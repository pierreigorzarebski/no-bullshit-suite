"""Edit an ordered list of source ranges without rewriting the inputs."""

import tkinter as tk

from studio import Preview, Studio
from timeline import Clip, render, seconds

from desktop import colors, label, row, table


class Cut(Studio):
    def __init__(self):
        super().__init__("Cut", "Video editor")
        self.clips = []
        self.selected = None
        self.start, self.end, self.angle = (tk.StringVar(value="0") for _ in range(3))
        self.margins = [tk.StringVar(value="0") for _ in range(4)]
        self.format = tk.StringVar(value="MP4")
        self.action(self.bar, "Move up", lambda: self.move(-1))
        self.action(self.bar, "Move down", lambda: self.move(1))
        self.action(self.bar, "Remove", self.remove)
        panels = tk.Frame(self.body, bg=colors.canvas)
        panels.pack(fill="both", expand=True, pady=(0, 12))
        self.preview = Preview(panels, "Preview at the start of your clip")
        self.list = table(
            panels,
            [("Clip", 180), ("In (s)", 76), ("Out (s)", 76), ("Turn", 65)],
            height=5,
        )
        self.list.bind("<<TreeviewSelect>>", self.select)
        interval = row(self.body, pady=4)
        self.field(interval, "In", self.start, 10)
        self.field(interval, "Out", self.end, 10)
        self.field(interval, "Rotate °", self.angle, 6, ["0", "90", "180", "270"])
        self.action(interval, "Apply & preview", self.apply)
        self.info = label(interval, color=colors.muted)
        self.info.pack(side="right")
        crop = row(self.body, pady=4)
        label(crop, "Crop in pixels", bold=True).pack(side="left", padx=(6, 12))
        for caption, variable in zip(
            ("Left", "Top", "Right", "Bottom"), self.margins, strict=True
        ):
            self.field(crop, caption, variable, 6)
        self.total = label(crop, color=colors.muted)
        self.total.pack(side="right")
        output = row(self.body, pady=(12, 0))
        self.field(output, "Format", self.format, 8, ["MP4", "MP3", "WAV"])
        self.action(output, "Export timeline", self.save, True)
        label(
            output,
            "Use seconds or hh:mm:ss. Choose MP3 or WAV to extract sound.",
            color=colors.muted,
        ).pack(side="left", padx=8)

    def load(self, paths):
        if not self.commit():
            return

        def inspect(job):
            items = [job.probe(path) for path in paths]
            return [Clip(item, 0, item.seconds) for item in items]

        def ready(clips):
            index = len(self.clips)
            self.clips.extend(clips)
            if not self.directory.get():
                self.directory.set(paths[0].parent)
            self.refresh(index)
            self.apply()

        self.work("Reading clips…", inspect, ready)

    def refresh(self, index):
        self.list.delete(*self.list.get_children())
        for i, clip in enumerate(self.clips):
            self.list.insert("", "end", iid=str(i), values=self.values(clip))
        self.update_total()
        self.selected = None
        if self.clips:
            self.list.selection_set(str(index))
            self.list.see(str(index))
            self.edit(index)
        else:
            self.name.configure(text="No file selected")
            self.preview.show(None, "Add a video")
            self.info.configure(text="")

    @staticmethod
    def values(clip):
        return (
            clip.media.path.name,
            f"{clip.start:g}",
            f"{clip.end:g}",
            str(clip.angle) + "°",
        )

    def update_total(self):
        self.total.configure(text=f"{sum(c.length for c in self.clips):.2f} s total")

    def edit(self, index):
        self.selected = index
        clip = self.clips[index]
        self.name.configure(text=clip.media.path.name)
        self.start.set(str(clip.start))
        self.end.set(str(clip.end))
        self.angle.set(clip.angle)
        for field, value in zip(self.margins, clip.margins, strict=True):
            field.set(value)
        self.info.configure(
            text=f"{clip.media.width} × {clip.media.height}  ·  {clip.media.seconds:g} s"
        )
        self.preview.show(None, "Apply & preview to inspect this clip")

    def select(self, _):
        selected = self.list.selection()
        if not selected or int(selected[0]) == self.selected:
            return
        if self.working or not self.commit():
            self.list.selection_set(str(self.selected))
            return
        self.edit(int(selected[0]))
        self.apply()

    def commit(self):
        i = self.selected
        if i is None:
            return True
        try:
            clip = Clip(
                self.clips[i].media,
                seconds(self.start.get()),
                seconds(self.end.get()),
                int(self.angle.get()),
                tuple(int(m.get()) for m in self.margins),
            )
        except ValueError as exc:
            self.status.set(str(exc))
            return False
        self.clips[i] = clip
        self.list.item(str(i), values=self.values(clip))
        self.update_total()
        return True

    def apply(self):
        if self.selected is None or not self.commit():
            return
        clip = self.clips[self.selected]

        def ready(png):
            self.preview.show(
                png, f"{clip.size[0]} × {clip.size[1]}   ·   {clip.length:.2f} s"
            )
            self.status.set("Preview updated. Open more files to append clips.")

        self.work(
            "Rendering preview…",
            lambda job: job.preview(clip.media, clip.start, clip.filters),
            ready,
        )

    def move(self, step):
        i = self.selected
        if i is not None and 0 <= i + step < len(self.clips) and self.commit():
            self.clips.insert(i + step, self.clips.pop(i))
            self.refresh(i + step)
            self.apply()

    def remove(self):
        if self.selected is not None:
            self.clips.pop(self.selected)
            self.refresh(min(self.selected, len(self.clips) - 1))
            self.apply()

    def save(self):
        if not self.clips or not self.commit():
            return
        try:
            folder = self.destination()
        except ValueError as exc:
            self.status.set(str(exc))
            return
        clips = self.clips.copy()
        extension = "." + self.format.get().lower()
        stem = clips[0].media.path.stem + " - cut"
        self.work(
            "Exporting timeline…",
            lambda job: self.export(
                job, folder, stem, extension, lambda path: render(job, clips, path)
            ),
            lambda path: self.status.set("Saved " + path.name),
        )


if __name__ == "__main__":
    Cut().run()
