"""Opt-in GIF and WebP export checks using a local video test pattern."""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def fixture(folder, exe):
    video = folder / "sample.mp4"
    subprocess.run(
        [
            exe,
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=640x360:r=30:d=3",
            "-c:v",
            "libx264",
            video,
        ],
        check=True,
        timeout=30,
    )
    return video


def wait(window, ready, timeout=60):
    deadline = time.monotonic() + timeout
    while not ready():
        if time.monotonic() > deadline:
            raise TimeoutError("Editor did not finish")
        window.update()
        time.sleep(0.025)
    window.update()


def loops(window, video):
    window.open("nbs-gif")
    tool = window.active
    window.drop([video])
    wait(window, lambda: not tool.working)
    tool.start.set("0.5")
    tool.end.set("2.5")
    tool.width.set("320")
    for fmt in ("GIF", "WebP"):
        tool.format.set(fmt)
        tool.build()
        wait(window, lambda: not tool.working)
        if not tool.result:
            raise ValueError(tool.status.get())
        wait(window, lambda: tool.index >= 2)
        tool.toggle()
        tool.save()
        wait(window, lambda: not tool.working)
        saved = video.with_name("sample - loop." + fmt.lower())
        if saved.read_bytes() != tool.result.read_bytes():
            raise ValueError("Preview differs from the saved copy")
        with Image.open(saved) as im:
            duration = 0
            for frame in ImageSequence.Iterator(im):
                frame.load()
                duration += frame.info["duration"]
            if (
                im.n_frames != 24
                or im.size != (320, 180)
                or abs(duration - 2000) > 30
                or im.info["loop"] != 0
            ):
                raise ValueError("Incorrect loop geometry or timing")
            print(f"Verified {fmt}: {im.n_frames} frames, {duration} ms.")
    window.close_active()


def check(folder):
    from hosted import imports
    from library import Suite

    window = Suite(local=True)
    errors = []
    window.report_callback_exception = lambda kind, value, tb: errors.append(value)
    try:
        with imports(ROOT / "apps" / "nbs-gif", window):
            from engine import locate
        if not (exe := locate()):
            raise ValueError("Set NBS_FFMPEG to a local FFmpeg executable.")
        loops(window, fixture(folder, exe))
        if errors:
            raise errors[0]
    finally:
        window.destroy()


if __name__ == "__main__":
    with (
        tempfile.TemporaryDirectory() as temp,
        patch.dict(os.environ, LOCALAPPDATA=temp, APPDATA=temp),
    ):
        check(Path(temp))
