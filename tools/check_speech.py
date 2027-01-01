"""Opt-in editor checks. Use synthetic speech and a fake microphone, offline."""

import os
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def fixtures(folder, exe):
    video = folder / "sample.mp4"
    voice = folder / "meeting.wav"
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
    script = """
    $ErrorActionPreference='Stop'
    Add-Type -AssemblyName System.Speech
    $voice=New-Object System.Speech.Synthesis.SpeechSynthesizer
    try {
        $voice.SetOutputToWaveFile($env:NBS_FIXTURE)
        $voice.Speak('The meeting starts at nine tomorrow morning. Please bring the notes from last week. We will discuss the new library and prepare the final report.')
    } finally { $voice.Dispose() }
    """
    shell = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    subprocess.run(
        [shell, "-NoProfile", "-NonInteractive", "-Command", script],
        env=dict(os.environ, NBS_FIXTURE=str(voice)),
        check=True,
        timeout=30,
    )
    return video, voice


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


def captions(window, voice):
    window.open("nbs-transcribe")
    tool = window.active
    window.drop([voice])
    tool.language.set("English")
    tool.transcribe()
    wait(window, lambda: not tool.working)
    if len(tool.cues) < 2 or "meeting" not in tool.cues[0].text.casefold():
        raise ValueError(tool.status.get())
    tool.line.set("Edited caption")
    with patch("tkinter.filedialog.askdirectory", return_value=str(voice.parent)):
        for fmt in ("TXT", "VTT", "SRT"):
            tool.format.set(fmt)
            tool.export()
            text = voice.with_suffix("." + fmt.lower()).read_text(encoding="utf-8")
            if "Edited caption" not in text or (fmt != "TXT" and "-->" not in text):
                raise ValueError(f"Incorrect {fmt} export")
    print(f"Verified {len(tool.cues)} timed lines, edits and three export formats.")
    window.close_active()


def dictate(window, voice):
    # Patch the input library before constructing the view. No hardware is opened.
    with patch("pyaudiowpatch.PyAudio") as factory, wave.open(str(voice)) as audio:
        if audio.getsampwidth() != 2:
            raise ValueError("Expected 16-bit fixture audio")
        device = factory.return_value
        device.get_default_input_device_info.return_value = {
            "maxInputChannels": audio.getnchannels(),
            "defaultSampleRate": audio.getframerate(),
            "index": 1,
        }
        finished = threading.Event()

        def read(count):
            if block := audio.readframes(count):
                return block
            finished.set()
            time.sleep(0.02)
            return bytes(count * audio.getnchannels() * 2)

        device.open.return_value.read.side_effect = read
        window.open("nbs-dictate")
        tool = window.active
        window.update()
        tool.language.set("English")
        tool.prepare()
        wait(window, lambda: not tool.working)
        factory.assert_not_called()
        if not tool.recognizer:
            raise ValueError(tool.status.get())
        tool.hold.event_generate("<ButtonPress-1>")
        wait(window, finished.is_set, 8)
        if not tool.recording or "nbs-dictate" not in window.recordings:
            raise ValueError("Missing recording indicator")
        window.home()
        wait(window, lambda: not tool.working)
        if tool.recording or "meeting" not in tool.text().casefold():
            raise ValueError(tool.status.get())
        window.open("nbs-dictate")
        previous = tool.text()
        audio.rewind()
        finished.clear()
        tool.begin("keyboard")
        wait(window, finished.is_set, 8)
        tool.cancel()
        wait(window, lambda: not tool.working)
        if previous != tool.text() or tool.recording:
            raise ValueError("Cancel changed the draft")
        device.open.return_value.close.assert_called()
        tool.saved = tool.text()
        window.close_active()
        print(
            "Verified push-to-talk, automatic stop on switching views, insertion and cancellation."
        )


def check(folder):
    from hosted import imports
    from library import Suite

    window = Suite(local=True)
    errors = []
    window.report_callback_exception = lambda kind, value, tb: errors.append(value)
    try:
        with imports(ROOT / "apps" / "nbs-transcribe", window):
            from engine import locate
            from speech import override
        if not (exe := locate()) or not override():
            raise ValueError(
                "Set NBS_FFMPEG, NBS_WHISPER and NBS_WHISPER_MODEL to local paths."
            )
        video, voice = fixtures(folder, exe)
        loops(window, video)
        captions(window, voice)
        dictate(window, voice)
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
