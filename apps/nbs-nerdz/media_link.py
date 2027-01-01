"""Live call packets use the existing paired socket. Nothing here writes to disk."""

import io
import re
import subprocess
import threading
import time
from array import array
from collections import deque
from queue import Queue

import pyaudiowpatch as audio
from PIL import Image

RATE = 24000
SAMPLES = RATE // 25
MAX_VIDEO = 384 * 1024
CAPABILITY = "call/1"


def resample(block, size, channels=1):
    """Adapt native Windows rates to the 40 ms mono PCM packets used on the wire."""
    source = array("h", block)[::channels]
    if len(source) == size:
        return source.tobytes()
    if not source or not size:
        raise ValueError("Empty audio packet.")
    return array("h", (source[i * len(source) // size] for i in range(size))).tobytes()


def picture(image):
    image.thumbnail((1280, 720), Image.Resampling.BILINEAR)
    for quality in (82, 60, 35):
        target = io.BytesIO()
        image.save(target, "JPEG", quality=quality)
        if target.tell() <= MAX_VIDEO:
            return target.getvalue()
    raise ValueError("Try a smaller screen area.")


def unpack(blob):
    try:
        with Image.open(io.BytesIO(blob), formats=("JPEG",)) as image:
            if image.mode != "RGB" or image.width > 1280 or image.height > 720:
                raise ValueError("Unexpected call picture.")
            return image.copy()
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Damaged call picture.") from exc


class Media:
    """A session ID and short bounded buffers isolate calls from chat and from one another."""

    def __init__(self, token):
        self.token = token
        self.prefix = b"!" + token.encode("ascii")
        self.voice = deque(maxlen=4)
        self.pictures = deque(maxlen=1)
        self.sound = deque(maxlen=6)
        self.remote = deque(maxlen=1)
        self.local = deque(maxlen=1)
        self.notices = Queue()
        self.closed = threading.Event()
        self.mic_stop = None
        self.video_stop = None
        self.process = None
        self.peak = 0
        self.play = True

    def send(self, sock, write):
        for kind, queue in [(b"A", self.voice), (b"V", self.pictures)]:
            if self.closed.is_set():
                break
            try:
                payload = queue.popleft()
            except IndexError:
                continue
            write(sock, self.prefix + kind + payload)

    def receive(self, packet):
        if self.closed.is_set() or not packet.startswith(self.prefix):
            return
        kind, body = packet[33:34], packet[34:]
        if kind == b"A" and len(body) == 2 * SAMPLES:
            if self.play:
                self.peak = max(map(abs, array("h", body)))
                self.sound.append(body)
        elif kind == b"V" and len(body) <= MAX_VIDEO:
            self.remote.append(unpack(body) if body else None)
        else:
            raise ValueError("Invalid call packet.")

    def run(self, func, *args):
        def worker():
            try:
                func(*args)
            except (
                OSError,
                ValueError,
                RuntimeError,
                subprocess.SubprocessError,
            ) as exc:
                if not self.closed.is_set():
                    self.notices.put(str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def microphone(self, enabled):
        if self.mic_stop:
            self.mic_stop.set()
            self.mic_stop = None
        self.voice.clear()
        if enabled and not self.closed.is_set():
            self.mic_stop = threading.Event()
            stop = self.mic_stop

            def listen():
                try:
                    self.audio_loop(stop)
                finally:
                    stop.set()

            self.run(listen)

    def audio_loop(self, mic=None):
        # A silent or screen-only call never opens an audio device.
        if not mic:
            while not self.sound:
                if self.closed.wait(0.05):
                    return
        if self.closed.is_set() or (mic and mic.is_set()):
            return
        device = audio.PyAudio()
        try:
            if mic:
                info = device.get_default_input_device_info()
                if info.get("isLoopbackDevice"):
                    raise ValueError(
                        "Select a microphone as the default Windows input."
                    )
                channels = min(2, int(info["maxInputChannels"]))
            else:
                info = device.get_default_output_device_info()
                channels = min(2, int(info["maxOutputChannels"]))
            rate = int(info["defaultSampleRate"])
            size = rate // 25
            stream = device.open(
                format=audio.paInt16,
                channels=channels,
                rate=rate,
                input=bool(mic),
                output=not mic,
                frames_per_buffer=size,
            )
            try:
                while not self.closed.is_set():
                    if mic:
                        if mic.is_set():
                            break
                        block = stream.read(size, exception_on_overflow=False)
                        if not mic.is_set():
                            self.voice.append(resample(block, SAMPLES, channels))
                    elif self.sound and self.play:
                        try:
                            buf = self.sound.popleft()
                        except IndexError:
                            continue
                        pcm = resample(buf, size)
                        if channels == 2:
                            pcm = array(
                                "h", (s for s in array("h", pcm) for _ in range(2))
                            ).tobytes()
                        stream.write(pcm, exception_on_underflow=False)
                    else:
                        self.closed.wait(0.008)
            finally:
                stream.close()
        finally:
            device.terminate()

    def stop_picture(self):
        if self.video_stop:
            self.video_stop.set()
            self.video_stop = None
        process = self.process
        if process and process.poll() is None:
            process.terminate()
        self.pictures.append(b"")
        self.local.clear()

    def start_picture(self, func, *args):
        self.stop_picture()
        if self.closed.is_set():
            return
        stop = self.video_stop = threading.Event()

        def produce():
            try:
                func(stop, *args)
            finally:
                if self.video_stop is stop:
                    stop.set()
                    self.pictures.append(b"")

        self.run(produce)

    def publish(self, stop, image):
        blob = picture(image)
        if not stop.is_set() and not self.closed.is_set():
            self.local.append(image)
            self.pictures.append(blob)

    def screen(self, stop, source):
        with source.open() as capture:
            while not stop.is_set():
                start = time.monotonic()
                self.publish(stop, capture())
                stop.wait(max(0, 0.15 - time.monotonic() + start))

    def camera(self, stop, exe, name):
        # DirectShow device names come from a local chooser, never the peer.
        args = [
            exe,
            "-nostdin",
            "-loglevel",
            "error",
            "-f",
            "dshow",
            "-i",
            "video=" + name,
            "-vf",
            "fps=10,scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "pipe:1",
        ]
        with subprocess.Popen(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ) as process:
            self.process = process
            try:
                while not stop.is_set():
                    raw = process.stdout.read(640 * 360 * 3)
                    if len(raw) != 640 * 360 * 3:
                        if not stop.is_set():
                            raise OSError(
                                "Camera unavailable. Check Windows camera permissions."
                            )
                        break
                    self.publish(stop, Image.frombytes("RGB", (640, 360), raw))
            finally:
                if process.poll() is None:
                    process.terminate()
                if self.process is process:
                    self.process = None

    def close(self):
        self.closed.set()
        self.microphone(False)
        self.stop_picture()
        self.sound.clear()
        self.remote.clear()


def cameras(exe):
    result = subprocess.run(
        [
            exe,
            "-nostdin",
            "-hide_banner",
            "-list_devices",
            "true",
            "-f",
            "dshow",
            "-i",
            "dummy",
        ],
        check=False,
        capture_output=True,
        timeout=8,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return re.findall(
        r'"([^"\r\n]+)" \(video\)', result.stderr.decode("utf-8", "replace")
    )
