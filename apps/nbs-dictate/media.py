"""Local-only FFmpeg jobs. Input paths always follow -i as separate arguments."""

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from engine import HIDDEN


@dataclass(frozen=True)
class Media:
    path: Path
    seconds: float
    width: int
    height: int
    audio: bool

    @property
    def kind(self):
        if not self.width:
            return "audio"
        return "video" if self.seconds else "image"


def parse(path, report):
    duration = re.search(r"Duration: (\d+):(\d+):([\d.]+)", report)
    seconds = 0
    if duration:
        h, m, s = duration.groups()
        seconds = int(h) * 3600 + int(m) * 60 + float(s)
    width = height = 0
    audio = False
    for line in report.splitlines():
        if "Stream #" not in line:
            continue
        if "Audio:" in line:
            audio = True
        if "Video:" in line and "attached pic" not in line and not width:
            match = re.search(r"\b([1-9]\d{0,4})x([1-9]\d{0,4})\b", line)
            if match:
                width, height = map(int, match.groups())
    still = path.suffix.lower() in {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
        ".bmp",
        ".tif",
        ".tiff",
    }
    if not audio and still:
        seconds = 0
    if not width and not audio:
        raise ValueError("No readable media stream found.")
    if not seconds and (audio or not still):
        raise ValueError("Choose a local file with a known duration or a still image.")
    if re.search(r"rotation of -?(90|270)\.0+", report):
        width, height = height, width
    return Media(path, seconds, width, height, audio)


class Job:
    def __init__(self, exe, cancel, report):
        self.exe, self.cancel, self.report = exe, cancel, report

    def check(self):
        if self.cancel.is_set():
            raise InterruptedError("Cancelled.")

    @staticmethod
    def source(path):
        return [
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path.resolve(strict=True)),
        ]

    def run(self, args, *, inspect=False):
        self.check()
        cmd = [self.exe, "-nostdin", "-hide_banner", "-nostats", "-y", *args]
        with subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=HIDDEN
        ) as child:
            while True:
                try:
                    output, errors = child.communicate(timeout=0.15)
                    break
                except subprocess.TimeoutExpired:
                    if self.cancel.is_set():
                        child.kill()
                        child.communicate()
                        self.check()
        self.check()
        log = errors.decode("utf-8", "replace")
        # A metadata-only invocation exits with "no output file specified".
        if child.returncode and not inspect:
            raise ValueError(log.strip()[-450:] or "Encoding failed.")
        return output, log

    def probe(self, path):
        if not path.is_file():
            raise ValueError("Choose a local file.")
        return parse(path, self.run(self.source(path), inspect=True)[1])

    def preview(self, media, at=0, filters="", width=440, height=240):
        source = self.source(media.path)
        if media.kind == "audio":
            # Bound waveform memory even for very long recordings.
            args = [
                "-t",
                "300",
                *source,
                "-filter_complex",
                f"[0:a:0]aresample=8000,aformat=channel_layouts=mono,showwavespic=s={width}x{height}:colors=0xffd600:scale=sqrt",
            ]
        else:
            seek = ["-ss", str(at)] if at else []
            fit = f"scale={width}:{height}:force_original_aspect_ratio=decrease"
            args = [*seek, *source, "-map", "0:V:0", "-vf", filters + fit]
        png, _ = self.run(
            [*args, "-frames:v", "1", "-c:v", "png", "-f", "image2pipe", "pipe:1"]
        )
        if not png:
            raise ValueError("No preview frame. Try an earlier time.")
        return png
