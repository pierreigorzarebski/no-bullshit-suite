"""Exercise the hosted editors with generated patterns and noise, without audio devices."""

import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def wait(window, tool):
    deadline = time.monotonic() + 60
    while tool.working:
        if time.monotonic() > deadline:
            raise TimeoutError(tool.status.get())
        window.update()
        time.sleep(0.025)
    print(tool.status.get())


def check(folder):
    # Import after redirecting the profile. The desktop module resolves paths once.
    from library import Suite
    from tray import Tray

    window = Suite(local=True)
    icon = Tray([("Library", window.home)])
    icon.attach(window.shutdown)
    try:
        window.open("nbs-compress")
        compress = window.active
        # Resolve the same engine as the editors. Never trigger a download in tests.
        from hosted import imports

        with imports(ROOT / "apps" / "nbs-compress", window):
            from engine import locate
            from media import Job
        engine = locate()
        if not engine:
            raise OSError("Install FFmpeg or set NBS_FFMPEG to run this test.")

        def generate(path, *args):
            subprocess.run(
                [engine, "-hide_banner", "-loglevel", "error", "-nostdin", *args, path],
                check=True,
                timeout=30,
            )

        video = folder / "Atlas.mp4"
        silent = folder / "Tower.mp4"
        audio = folder / "Booth.wav"
        generate(
            video,
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=640x360:r=30:d=6",
            "-f",
            "lavfi",
            "-i",
            "anoisesrc=d=6:seed=3",
            "-c:v",
            "libx264",
            "-crf",
            "13",
            "-c:a",
            "aac",
        )
        generate(
            silent,
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=260x480:r=24:d=4",
            "-c:v",
            "libx264",
        )
        generate(
            audio,
            "-f",
            "lavfi",
            "-i",
            "anoisesrc=d=6:r=48000:seed=7",
            "-af",
            "volume=0:enable='between(t,0,1)+between(t,2,3)+between(t,5,6)'",
        )
        window.drop([video])
        wait(window, compress)
        compress.limit.set("360")
        compress.unit.set("KB")
        compress.render()
        window.home()
        window.open("nbs-cut")
        cut = window.active
        window.drop([video, silent])
        wait(window, cut)
        wait(window, compress)
        window.open("nbs-compress")
        if window.active is not compress or not compress.result:
            raise ValueError("Lost the background encoding")
        compress.save()
        wait(window, compress)
        saved = folder / "Atlas - fit.mp4"
        if (
            saved.stat().st_size > 360000
            or saved.read_bytes() != compress.result.read_bytes()
        ):
            raise ValueError("Saved file does not match the measured preview")
        window.open("nbs-cut")
        cut.start.set("1.3")
        cut.end.set("3.8")
        cut.angle.set("90")
        for field, value in zip(cut.margins, [20, 30, 40, 30], strict=True):
            field.set(value)
        cut.apply()
        wait(window, cut)
        for fmt in ("MP4", "MP3", "WAV"):
            cut.format.set(fmt)
            cut.save()
            wait(window, cut)
        window.open("nbs-audio")
        editor = window.active
        window.drop([audio])
        wait(window, editor)
        editor.noise.set(True)
        editor.save()
        wait(window, editor)
        job = Job(engine, threading.Event(), print)
        for fmt in ("mp4", "mp3", "wav"):
            info = job.probe(folder / ("Atlas - cut." + fmt))
            if not info.audio or abs(info.seconds - 6.5) > 0.15:
                raise ValueError(f"Incorrect joined track {info}")
            if fmt == "mp4" and (info.width, info.height) != (300, 580):
                raise ValueError(f"Incorrect crop {info}")
        cleaned = job.probe(folder / "Booth - clean.wav")
        if abs(cleaned.seconds - 4.1) > 0.15:
            raise ValueError(f"Check silence boundaries {cleaned}")
        print(
            "Verified hosted editing, background encoding, measured copy, mixed clips and silence trimming."
        )
    finally:
        icon.detach()
        window.shutdown()


if __name__ == "__main__":
    with (
        tempfile.TemporaryDirectory() as temp,
        patch.dict(os.environ, LOCALAPPDATA=temp, APPDATA=temp),
    ):
        check(Path(temp))
