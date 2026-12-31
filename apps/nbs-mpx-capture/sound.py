"""WASAPI speaker loopback. Never substitute an input device for loopback."""

import threading

import pyaudiowpatch as audio


class Loopback:
    """Supply timed blocks, filling idle periods when WASAPI stops callbacks."""

    def __init__(self, enabled):
        self.rate = 48000
        self.channels = 2
        self.audio = None
        self.stream = None
        self.buffer = bytearray()
        self.lock = threading.Lock()
        if enabled:
            self.audio = audio.PyAudio()
            try:
                info = self.audio.get_default_wasapi_loopback()
                if (
                    not info
                    or not info.get("isLoopbackDevice")
                    or info["maxInputChannels"] < 1
                ):
                    raise OSError(
                        "No speaker loopback found. Select video without audio."
                    )
                self.rate = int(info["defaultSampleRate"])
                self.channels = int(info["maxInputChannels"])
                self.stream = self.audio.open(
                    format=audio.paInt16,
                    channels=self.channels,
                    input=True,
                    rate=self.rate,
                    input_device_index=info["index"],
                    frames_per_buffer=self.rate // 50,
                    stream_callback=self.receive,
                    start=False,
                )
            except (OSError, ValueError, RuntimeError, LookupError) as exc:
                self.close()
                raise OSError(
                    "Windows speaker loopback unavailable. Check your default output device."
                ) from exc

    def receive(self, data, frame_count, timing, flags):
        with self.lock:
            self.buffer.extend(data)
            # Bound latency if the encoder has fallen behind.
            limit = self.channels * 2 * (self.rate // 5)
            if len(self.buffer) > limit:
                del self.buffer[:-limit]
        return None, audio.paContinue

    def start(self):
        if self.stream:
            self.stream.start_stream()

    def block(self, samples):
        size = 2 * self.channels * samples
        if self.stream and not self.stream.is_active():
            raise OSError("Speaker loopback stopped. Check the audio device.")
        with self.lock:
            data = bytes(self.buffer[:size])
            del self.buffer[:size]
        return data.ljust(size, b"\x00")

    def close(self):
        if self.stream:
            self.stream.close()
            self.stream = None
        if self.audio:
            self.audio.terminate()
            self.audio = None
