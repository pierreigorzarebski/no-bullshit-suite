"""Open the microphone only for the lifetime of an explicit recording."""

import tempfile
import wave
from array import array
from datetime import datetime
from pathlib import Path

import pyaudiowpatch as audio
from engine import publish


def record(directory, stop, update):
    device = audio.PyAudio()
    try:
        info = device.get_default_input_device_info()
        channels = min(2, int(info["maxInputChannels"]))
        if channels < 1 or info.get("isLoopbackDevice"):
            raise ValueError("Choose a microphone as the default Windows input device.")
        rate = int(info["defaultSampleRate"])
        with tempfile.TemporaryDirectory(dir=directory) as temp:
            path = Path(temp) / "take.wav"
            stream = device.open(
                format=audio.paInt16,
                channels=channels,
                rate=rate,
                input=True,
                input_device_index=info["index"],
                frames_per_buffer=1024,
            )
            count = 0
            try:
                with wave.open(str(path), "wb") as target:
                    target.setparams((channels, 2, rate, 0, "NONE", "not compressed"))
                    while not stop.is_set():
                        block = stream.read(1024)
                        target.writeframesraw(block)
                        count += len(block)
                        peak = max(map(abs, array("h", block)), default=0) / 32768
                        update(count / (2 * channels * rate), peak)
                        if count >= 4_000_000_000:
                            break  # Close WAV before the RIFF size field overflows.
            finally:
                stream.close()
            if not count:
                raise ValueError("No audio recorded.")
            stem = datetime.now().strftime("Take %Y-%m-%d %H-%M-%S")
            return publish(path, directory, stem, ".wav")
    finally:
        device.terminate()
