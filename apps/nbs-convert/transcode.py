"""Convert local files one at a time with a cancellable FFmpeg process."""

import re
import subprocess
import tempfile
import threading
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from queue import Empty, Queue

from engine import HIDDEN, publish


@dataclass(frozen=True)
class Format:
    extension: str
    video: bool
    options: tuple[str, ...]


FORMATS = {
    "MP4 · H.264 + AAC": Format(
        ".mp4",
        True,
        (
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
        ),
    ),
    "WebM · VP9 + Opus": Format(
        ".webm",
        True,
        (
            "-c:v",
            "libvpx-vp9",
            "-b:v",
            "0",
            "-crf",
            "31",
            "-row-mt",
            "1",
            "-cpu-used",
            "4",
            "-c:a",
            "libopus",
            "-b:a",
            "128k",
        ),
    ),
    "MP3 · 192 kb/s": Format(".mp3", False, ("-c:a", "libmp3lame", "-b:a", "192k")),
    "M4A · AAC": Format(".m4a", False, ("-c:a", "aac", "-b:a", "192k")),
    "FLAC · Lossless": Format(".flac", False, ("-c:a", "flac")),
    "WAV · PCM 16-bit": Format(".wav", False, ("-c:a", "pcm_s16le")),
    "Opus · 128 kb/s": Format(".opus", False, ("-c:a", "libopus", "-b:a", "128k")),
}

MEDIA = {
    ".mp4",
    ".mov",
    ".avi",
    ".m4v",
    ".webm",
    ".mkv",
    ".wmv",
    ".mpeg",
    ".mpg",
    ".mts",
    ".ts",
    ".m2ts",
    ".mp3",
    ".ogg",
    ".opus",
    ".wav",
    ".flac",
    ".m4a",
    ".aac",
    ".wma",
    ".aif",
    ".aiff",
}


class Cancelled(Exception):
    pass


def options(source, format):
    # Upper-case V excludes attached album artwork. Audio exports map the
    # first real audio stream and never re-encode a video stream.
    tracks = (
        (
            "-map",
            "0:V:0",
            "-map",
            "0:a:0?",
            "-vf",
            "pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-pix_fmt",
            "yuv420p",
        )
        if format.video
        else ("-map", "0:a:0", "-vn")
    )
    return [
        "-hide_banner",
        "-nostdin",
        "-nostats",
        "-progress",
        "pipe:1",
        "-n",
        "-protocol_whitelist",
        "file,pipe",
        "-i",
        str(source.resolve()),
        *tracks,
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        *format.options,
    ]


def duration(line):
    found = re.search(r"Duration: (\d+):(\d+):([\d.]+)", line)
    if found:
        hours, minutes, seconds = map(float, found.groups())
        return hours * 3600 + minutes * 60 + seconds
    return None


def run(cmd, cancel, progress):
    """Keep reading progress even when a codec stalls or hasn't written a frame."""
    lines = Queue()
    tail = deque(maxlen=10)
    length = None
    with subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        creationflags=HIDDEN,
        text=True,
        encoding="utf-8",
        errors="replace",
    ) as process:

        def reader():
            try:
                for line in process.stdout:
                    lines.put(line.strip())
            finally:
                lines.put(None)

        pump = threading.Thread(target=reader, daemon=True)
        pump.start()
        try:
            while True:
                if cancel.is_set():
                    raise Cancelled()
                try:
                    line = lines.get(timeout=0.1)
                except Empty:
                    continue
                if line is None:
                    break
                if length is None:
                    length = duration(line)
                if line.startswith("out_time_us="):
                    value = line.partition("=")[2]
                    if length and value.isdigit():
                        progress(min(99, round(int(value) / 10000 / length)))
                elif line and not line.startswith(("frame=", "fps=", "progress=")):
                    tail.append(line)
            if process.wait():
                if any("matches no streams" in s for s in tail):
                    raise ValueError("No matching stream. Check the target format.")
                raise ValueError(" ".join(tail)[-450:] or "Conversion failed.")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            pump.join(timeout=3)


def convert(engine, source, format, directory, cancel, progress):
    source = Path(source)
    if not source.is_file() or source.suffix.lower() not in MEDIA:
        raise ValueError("Choose a supported local media file.")
    if cancel.is_set():
        raise Cancelled()
    with tempfile.TemporaryDirectory(dir=directory) as temp:
        staged = Path(temp) / ("output" + format.extension)
        run([str(engine), *options(source, format), str(staged)], cancel, progress)
        if cancel.is_set():
            raise Cancelled()
        return publish(staged, directory, source.stem, format.extension)
