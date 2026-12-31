"""Opt-in Windows desktop test with a moving fixture and silent audio.

Uses a local FFmpeg installation, including the shared optional cache. Keep
the fixture visible. No network request or recording of system audio.
"""

import ctypes
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for name in ("mpx-capture", "convert", "player"):
    sys.path.insert(0, str(ROOT / "apps" / ("nbs-" + name)))

from area import Area
from engine import locate
from recording import Recorder
from sound import Loopback
from transcode import FORMATS, convert, duration

from main import Player


def run(engine, *args):
    return subprocess.run(
        [engine, "-hide_banner", "-nostdin", *args],
        capture_output=True,
        check=True,
        timeout=45,
    )


def check_formats(engine, folder):
    source = folder / "sample.mp4"
    run(
        engine,
        "-f",
        "lavfi",
        "-i",
        "testsrc2=size=480x270:rate=24",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=r=48000:cl=stereo",
        "-t",
        "4",
        "-c:v",
        "libx264",
        "-c:a",
        "aac",
        source,
    )
    for fmt in FORMATS.values():
        path = convert(engine, source, fmt, folder, threading.Event(), lambda _: None)
        probe = run(engine, "-i", path, "-f", "null", "-")
        length = duration(probe.stderr.decode("utf-8", "replace"))
        if length is None or abs(length - 4) > 0.15:
            raise ValueError(f"{path.name} has an unexpected duration: {length}")
        print("Decoded", fmt.extension, length, flush=True)
    return [source.with_suffix(".mp3"), source]


def check_player(files):
    ui = Player()
    ui.loudness.set(0)
    played = []

    def close_player():
        # This test reuses the process for a second Tk root. Cancel callbacks
        # belonging to the first interpreter before starting the capture test.
        for token in ui.tk.call("after", "info"):
            ui.after_cancel(token)
        ui.quit_player()

    def poll():
        index = ui.queue.current
        if index is None:
            close_player()
            return
        if ui.started and ui.seekbar.get() > 0.2 and index not in played:
            played.append(index)
            ui.seek(3.2)
        ui.after(100, poll)

    ui.after(150, ui.add, files)
    ui.after(450, poll)
    ui.after(24000, close_player)
    ui.mainloop()
    if played != [0, 1] or ui.info.get() != "End of queue.":
        raise RuntimeError(f"Playback did not finish normally: {played}")
    print("Played and advanced across MP3 and MP4.", flush=True)


def check_recorder(engine, folder):
    root = tk.Tk()
    root.title("NBS MPX Capture test · Keep visible")
    root.attributes("-topmost", True)
    root.geometry("640x360+90+90")
    canvas = tk.Canvas(root, bg="#17191B", highlightthickness=0, bd=0)
    canvas.pack(fill="both", expand=True)
    result = []
    errors = []

    def paint():
        canvas.delete("all")
        t = time.monotonic()
        x = round(t * 300) % 600
        canvas.create_rectangle(x, 20, x + 32, 340, fill="#FFDA32", width=0)
        canvas.create_text(
            320, 180, text=f"{t:.3f}", font=("Segoe UI", 24, "bold"), fill="white"
        )
        root.after(25, paint)

    def start():
        point = (canvas.winfo_rootx() + 200, canvas.winfo_rooty() + 100)
        control = canvas.winfo_id()

        def record():
            try:
                area = Area(None, point)
                if area.control != control:
                    raise RuntimeError("The test window is covered.")
                task = Recorder(engine, folder, area, audio=True, replay=4)
                # Reuse the production clock and muxer without opening WASAPI.
                with patch("recording.Loopback", return_value=Loopback(False)):
                    root.after(5000, task.save.set)
                    root.after(7300, task.stop.set)
                    path, reason = task.run(print)
                if reason:
                    raise RuntimeError(reason)
                result.append(path)
            except Exception as exc:  # noqa: BLE001 - re-raised on the UI thread below
                errors.append(exc)
            finally:
                root.after(0, root.destroy)

        threading.Thread(target=record, daemon=True).start()

    paint()
    root.after(600, start)
    root.after(30000, root.destroy)
    root.mainloop()
    if errors:
        raise errors[0]
    clips = list(folder.glob("Replay*.mp4"))
    if not result or len(clips) != 2:
        raise RuntimeError("Expected one replay during capture and one at stop.")
    for path in clips:
        report = run(engine, "-i", path, "-map", "0:v:0", "-f", "framemd5", "-")
        info = report.stderr.decode("utf-8", "replace")
        frames = [
            line.split(b",")[-1]
            for line in report.stdout.splitlines()
            if line.startswith(b"0,")
        ]
        length = duration(info)
        if not length or not 3.8 <= length <= 6.1 or "Audio: aac" not in info:
            raise ValueError("Unexpected replay length or missing AAC track.")
        if len(set(frames)) < len(frames) * 0.6:
            raise ValueError("The capture contains too many duplicate frames.")
        print(f"Replay {length}s, {len(set(frames))} distinct frames of {len(frames)}")


if __name__ == "__main__":
    ctypes.windll.user32.SetProcessDPIAware()
    binary = locate()
    if not binary:
        sys.exit("Install FFmpeg first, or set NBS_FFMPEG to its absolute path.")
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        check_player(check_formats(binary, directory))
        check_recorder(binary, directory)
