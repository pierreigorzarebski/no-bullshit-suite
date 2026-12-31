"""A clip stores a source interval and an optional crop before clockwise rotation."""

import math
from dataclasses import dataclass

from media import Media

ROTATE = {0: "", 90: "transpose=clock,", 180: "hflip,vflip,", 270: "transpose=cclock,"}


@dataclass(frozen=True)
class Clip:
    media: Media
    start: float
    end: float
    angle: int = 0
    margins: tuple = (0, 0, 0, 0)

    def __post_init__(self):
        if self.media.kind != "video":
            raise ValueError("Choose video files for the timeline.")
        if not (
            0 <= self.start < self.end <= self.media.seconds and self.length >= 0.05
        ):
            raise ValueError(
                f"Enter a range of at least 0.05 s within 0 – {self.media.seconds:g} s."
            )
        if self.angle not in ROTATE or min(self.margins) < 0 or min(self.size) < 2:
            raise ValueError(
                "Crop margins must leave at least two pixels on each axis."
            )

    @property
    def length(self):
        return self.end - self.start

    @property
    def size(self):
        left, top, right, bottom = self.margins
        size = self.media.width - left - right, self.media.height - top - bottom
        return size[::-1] if self.angle in (90, 270) else size

    @property
    def filters(self):
        left, top, right, bottom = self.margins
        crop = (
            f"crop=iw-{left + right}:ih-{top + bottom}:{left}:{top}:exact=1,"
            if any(self.margins)
            else ""
        )
        return crop + ROTATE[self.angle]


def seconds(value):
    pieces = value.split(":")
    if len(pieces) > 3:
        raise ValueError("Use seconds or hh:mm:ss.sss")
    parts = [float(p) for p in pieces]
    if any(
        not math.isfinite(p) or p < 0 or (i and p >= 60) for i, p in enumerate(parts)
    ):
        raise ValueError("Invalid time.")
    return sum(value * 60**i for i, value in enumerate(reversed(parts)))


def render(job, clips, output):
    if not clips:
        raise ValueError("Add at least one clip.")
    video = output.suffix == ".mp4"
    sound = any(c.media.audio for c in clips)
    if not video and not sound:
        raise ValueError("None of the clips contain audio.")
    width, height = (n - n % 2 for n in clips[0].size)
    inputs, chains, streams = [], [], []
    for i, clip in enumerate(clips):
        duration = f"{clip.length:.6f}"
        inputs += ["-ss", str(clip.start), "-t", duration, *job.source(clip.media.path)]
        if video:
            chains.append(
                f"[{i}:V:0]{clip.filters}scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,setpts=PTS-STARTPTS[v{i}]"
            )
            streams.append(f"[v{i}]")
        if sound:
            # Missing tracks become silence so later sound stays aligned.
            start = (
                f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,apad"
                if clip.media.audio
                else "anullsrc=r=48000:cl=stereo"
            )
            chains.append(
                f"{start},atrim=duration={duration},asetpts=PTS-STARTPTS[a{i}]"
            )
            streams.append(f"[a{i}]")
    labels = ("[video]" if video else "") + ("[sound]" if sound else "")
    chains.append(
        "".join(streams)
        + f"concat=n={len(clips)}:v={int(video)}:a={int(sound)}"
        + labels
    )
    target = []
    if video:
        target += [
            "-map",
            "[video]",
            "-c:v",
            "libx264",
            "-crf",
            "19",
            "-movflags",
            "+faststart",
        ]
    if sound:
        codec = {".mp4": "aac", ".mp3": "libmp3lame", ".wav": "pcm_s16le"}[
            output.suffix
        ]
        target += ["-map", "[sound]", "-c:a", codec]
        if output.suffix != ".wav":
            target += ["-b:a", "192k"]
    job.run(
        [
            *inputs,
            "-filter_complex",
            ";".join(chains),
            *target,
            "-map_metadata",
            "-1",
            output,
        ]
    )
