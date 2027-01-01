"""Build a silent animated image from one local video interval."""

import math
from dataclasses import dataclass

from PIL import Image


@dataclass(frozen=True)
class Settings:
    start: float
    end: float
    width: int
    fps: int
    format: str

    def validate(self, media):
        if media.kind != "video":
            raise ValueError("Choose a video recording.")
        if self.format not in {"GIF", "WebP"} or not 1 <= self.fps <= 60:
            raise ValueError("Choose GIF or WebP and 1 to 60 frames per second.")
        if not 0 <= self.start < self.end <= media.seconds or self.frames < 2:
            raise ValueError(
                f"Select two or more frames within 0 – {media.seconds:g} seconds."
            )
        if not 2 <= self.width <= media.width:
            raise ValueError(f"Enter a width between 2 and {media.width} pixels.")

    @property
    def frames(self):
        return math.floor((self.end - self.start) * self.fps + 1e-6)


def render(job, media, settings, folder):
    settings.validate(media)
    path = folder / ("loop." + settings.format.lower())
    source = [
        "-ss",
        str(settings.start),
        "-t",
        str(settings.end - settings.start),
        *job.source(media.path),
    ]
    filters = f"fps={settings.fps},scale={settings.width}:-1:flags=lanczos,setsar=1"
    if settings.format == "GIF":
        # Separate passes keep palette generation from queuing the whole clip in RAM.
        palette = folder / "palette.png"
        job.report("Choosing a palette across the clip…")
        job.run(
            [
                *source,
                "-map",
                "0:V:0",
                "-vf",
                filters + ",palettegen=stats_mode=diff",
                "-frames:v",
                "1",
                "-update",
                "1",
                palette,
            ]
        )
        job.report("Dithering frames…")
        job.run(
            [
                *source,
                *job.source(palette),
                "-filter_complex",
                f"[0:V:0]{filters}[frames];[frames][1:v]paletteuse=dither=sierra2_4a[out]",
                "-map",
                "[out]",
                "-an",
                "-loop",
                "0",
                path,
            ]
        )
    else:
        job.report("Encoding animated WebP…")
        job.run(
            [
                *source,
                "-map",
                "0:V:0",
                "-vf",
                filters,
                "-an",
                "-c:v",
                "libwebp_anim",
                "-quality",
                "82",
                "-loop",
                "0",
                path,
            ]
        )
    job.check()
    with Image.open(path) as result:
        if result.n_frames < 2 or result.format != settings.format.upper():
            raise ValueError("No motion detected. Choose a longer or more varied clip.")
        frames = result.n_frames
        size = result.size
    return path, frames, size, path.stat().st_size
