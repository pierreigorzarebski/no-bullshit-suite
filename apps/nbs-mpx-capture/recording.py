"""Run one capture clock, retain a rolling history and publish completed files."""

import os
import shutil
import subprocess
import threading
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from engine import HIDDEN, publish
from frames import Frames
from sound import Loopback

SECONDS = 2


def command(engine, rect, fps):
    width, height = rect[2:]
    return [
        str(engine),
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-n",
        "-f",
        "rawvideo",
        "-pixel_format",
        "bgra",
        "-video_size",
        f"{width}x{height}",
        "-framerate",
        str(fps),
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-tune",
        "zerolatency",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-g",
        str(fps * SECONDS),
        "-sc_threshold",
        "0",
        "-f",
        "segment",
        "-segment_time",
        str(SECONDS),
        "-reset_timestamps",
        "1",
        "clip-%08d.mkv",
    ]


def segments(folder, seconds, video, audio, finished=False):
    """Use only matching, closed segments. Keep one partial interval at the end."""
    primary = ".mkv" if video else ".wav"
    files = sorted(folder.glob("clip-*" + primary))
    if not finished:
        files = files[:-1]
    if seconds:
        keep = seconds // SECONDS + int(finished)
        for old in files[:-keep]:
            old.unlink()
            if video and audio:
                old.with_suffix(".wav").unlink(missing_ok=True)
        files = files[-keep:]
    return files


def inputs(files, staging, extension):
    """Use generated ASCII names for the concat demuxer, even on Unicode paths."""
    manifest = staging / (extension[1:] + ".txt")
    entries = []
    for i, source in enumerate(files):
        part = staging / (f"part-{i}" + extension)
        source = source.with_suffix(extension)
        try:
            os.link(source, part)
        except OSError:
            shutil.copyfile(source, part)
        entries.append(f"file '{part.name}'\n")
    manifest.write_text("".join(entries), encoding="ascii")
    return ["-f", "concat", "-safe", "1", "-i", str(manifest)]


def finalize(engine, files, directory, video, audio, seconds=0):
    if not files:
        raise ValueError("No complete frames to save.")
    with TemporaryDirectory(dir=directory) as temp:
        staging = Path(temp)
        extension = ".mp4" if video else ".m4a"
        output = staging / ("ready" + extension)
        cmd = [str(engine), "-hide_banner", "-loglevel", "error", "-nostdin"]
        if video:
            cmd += inputs(files, staging, ".mkv")
        if audio:
            cmd += inputs(files, staging, ".wav")
        if video:
            cmd += ["-map", "0:v:0", "-c:v", "copy"]
        if audio:
            cmd += [
                "-map",
                "1:a:0" if video else "0:a:0",
                "-c:a",
                "aac",
                "-ac",
                "2",
                "-b:a",
                "160k",
            ]
        result = subprocess.run(
            [*cmd, "-movflags", "+faststart", str(output)],
            capture_output=True,
            creationflags=HIDDEN,
            check=False,
        )
        if result.returncode or not output.is_file() or output.stat().st_size < 256:
            raise OSError(
                "Could not assemble the recording. "
                + result.stderr.decode("utf-8", "replace")[-350:]
            )
        stem = ("Replay" if seconds else "Capture") + datetime.now().strftime(
            " %Y-%m-%d %H.%M.%S"
        )
        return publish(output, directory, stem, extension)


class Recorder:
    def __init__(
        self, engine, directory, area=None, audio=True, fps=24, mouse=False, replay=0
    ):
        self.engine = engine
        self.directory = Path(directory)
        self.area = area
        self.audio = audio
        self.fps = fps
        self.mouse = mouse
        self.replay = replay
        self.stop = threading.Event()
        self.save = threading.Event()
        self.started = None

    def files(self, folder, finished=False):
        return segments(folder, self.replay, bool(self.area), self.audio, finished)

    def run(self, notify):
        if not self.area and not self.audio:
            raise ValueError("Enable video or system audio.")
        if self.area:
            self.area.check()
        if not self.directory.is_dir():
            raise ValueError("Choose an existing folder.")
        with TemporaryDirectory(dir=self.directory, prefix=".nbs-recording-") as temp:
            folder = Path(temp)
            reason = self.record(folder, notify)
            files = self.files(folder, True)
            path = finalize(
                self.engine,
                files,
                self.directory,
                bool(self.area),
                self.audio,
                self.replay,
            )
            return path, reason

    def record(self, folder, notify):
        with ExitStack() as stack:
            sound = Loopback(self.audio)
            stack.callback(sound.close)
            frames = process = None
            error = folder / "encoder.log"
            if self.area:
                frames = stack.enter_context(Frames(self.area.rect, self.mouse))
                log = stack.enter_context(error.open("wb"))
                process = stack.enter_context(
                    subprocess.Popen(
                        command(self.engine, self.area.rect, self.fps),
                        stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL,
                        stderr=log,
                        creationflags=HIDDEN,
                        cwd=folder,
                        bufsize=0,
                    )
                )
            exporter = stack.enter_context(ThreadPoolExecutor(max_workers=1))
            try:
                reason = self.feed(folder, process, sound, frames, notify, exporter)
            except BrokenPipeError:
                reason = "The video encoder stopped."
            finally:
                if process:
                    try:
                        process.stdin.close()
                        process.wait(timeout=15)
                    except (OSError, subprocess.TimeoutExpired):
                        process.kill()
                        process.wait()
        if process and process.returncode:
            raise OSError(
                error.read_text(encoding="utf-8", errors="replace")[-450:]
                or "The recorder stopped unexpectedly."
            )
        return reason

    def feed(self, folder, process, sound, frames, notify, exporter=None):
        """Derive both streams from a common integer frame counter.

        Rounding cumulative sample counts keeps 44.1 kHz audio in step even
        when the sample rate isn't divisible by the chosen frame rate.
        """
        fps = self.fps if frames else 25
        sound.start()
        self.started = time.monotonic()
        tick = 0
        audio_file = None
        pending = None

        def exported(job):
            try:
                path = job.result()
            except (OSError, ValueError) as exc:
                notify(f"Replay export failed. {exc}")
            else:
                notify(f"Saved {path.name}")

        try:
            while not self.stop.is_set():
                if self.area:
                    try:
                        self.area.check()
                    except OSError as exc:
                        return str(exc)
                if self.audio and tick % (fps * SECONDS) == 0:
                    if audio_file:
                        audio_file.close()
                    chunk = tick // (fps * SECONDS)
                    # The next segment closes this file. The final partial
                    # segment is closed in the loop's finally block.
                    audio_file = wave.open(str(folder / f"clip-{chunk:08d}.wav"), "wb")  # noqa: SIM115
                    audio_file.setparams((sound.channels, 2, sound.rate, 0, "NONE", ""))
                if frames:
                    frame = frames.grab()
                    while frame:
                        n = process.stdin.write(frame)
                        if not n:
                            raise BrokenPipeError()
                        frame = frame[n:]
                due = self.started + (tick + 1) / fps
                self.stop.wait(max(0, due - time.monotonic()))
                if audio_file:
                    count = (tick + 1) * sound.rate // fps - tick * sound.rate // fps
                    audio_file.writeframesraw(sound.block(count))
                tick += 1
                if self.replay and (tick % fps == 0 or self.save.is_set()):
                    # Leave the closed segments in place while the worker is
                    # remuxing them. Never block the frame clock on an export.
                    if pending is not None and not pending.done():
                        if self.save.is_set():
                            self.save.clear()
                            notify("The previous replay is still saving.")
                        continue
                    files = self.files(folder)
                    if self.save.is_set():
                        self.save.clear()
                        if files:
                            pending = exporter.submit(
                                finalize,
                                self.engine,
                                files,
                                self.directory,
                                bool(frames),
                                self.audio,
                                self.replay,
                            )
                            pending.add_done_callback(exported)
                        else:
                            notify("Wait for the first two-second segment.")
                if time.monotonic() - due > 1.5:
                    return (
                        "Encoder fell behind. Try a smaller region or lower frame rate."
                    )
            return ""
        finally:
            if audio_file:
                audio_file.close()
