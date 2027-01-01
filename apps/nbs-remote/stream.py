"""Acknowledged screen frames. A viewer can return only suggestions and points."""

import io
import threading
import time
from collections import deque
from dataclasses import dataclass

from PIL import Image

from guidance import decode_hint, encode_hint
from pairing import frame, send_frame

SERVICE = "nbs-assist/1"
LIMIT = 6 * 1024 * 1024
PRESETS = {
    "Balanced": (1280, 720, 12, 80),
    "Sharp text": (1920, 1080, 8, 90),
    "Low bandwidth": (854, 480, 6, 65),
}


def resize(image, width, height):
    if image.height > image.width:
        width, height = height, width
    image.thumbnail((width, height), Image.Resampling.BILINEAR)
    return image


def encode(image, preset):
    width, height, _, quality = PRESETS[preset]
    resize(image, width, height)
    target = io.BytesIO()
    image.save(
        target, format="JPEG", quality=quality, subsampling=0 if quality >= 90 else 2
    )
    if target.tell() + 1 > LIMIT:
        raise ValueError(
            "Picture too large. Try a smaller region or another quality setting."
        )
    return b"I" + target.getvalue()


def decode(payload):
    if payload[:1] != b"I" or len(payload) > LIMIT:
        raise ValueError("Unexpected Remote packet.")
    try:
        # Validate the dimensions before allocating the full decoded picture.
        with Image.open(io.BytesIO(payload[1:]), formats=("JPEG",)) as image:
            if max(image.size) > 1920 or min(image.size) > 1080 or image.mode != "RGB":
                raise ValueError("Unsupported frame size or colour mode.")
            return image.copy()
    except (OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError("The viewer received an invalid picture.") from exc


@dataclass(frozen=True)
class Picture:
    image: Image.Image
    fps: float
    rate: int


class Stream:
    """The UI reads the latest image only. A slow display never builds a backlog."""

    def __init__(self):
        self.hints = deque(maxlen=6)
        self.started = threading.Event()
        self.live = threading.Event()
        self.changed = threading.Event()
        self.lock = threading.Lock()
        self.latest = None
        self.since = None
        self.frames = self.sent = 0
        self.fps = self.rate = 0

    def show(self, image, amount):
        self.frames += 1
        self.sent += amount + 4  # Payload and length field, before TLS overhead.
        now = time.monotonic()
        if self.since is None:
            self.since = now
            self.frames = self.sent = 0
        period = now - self.since
        if period >= 1:
            self.fps = self.frames / period
            self.rate = int(self.sent / period)
            self.frames = self.sent = 0
            self.since = now
        with self.lock:
            self.latest = Picture(image, self.fps, self.rate)

    def take(self):
        with self.lock:
            last, self.latest = self.latest, None
            return last

    def enable(self, live):
        if live:
            self.live.set()
            self.started.set()
        else:
            self.live.clear()
            self.take()
        self.changed.set()

    def transmit(self, session, payload):
        session.check()
        send_frame(session.sock, payload)
        reply = frame(session.sock, 1024)
        if reply != b"+" and self.live.is_set():
            session.emit("hint", decode_hint(reply))

    def share(self, session, source, preset):
        session.sock.settimeout(8)
        session.emit("paired")
        deadline = time.monotonic() + 120
        # The sender must deliberately press Start even after the code check.
        while not self.started.is_set():
            if time.monotonic() > deadline:
                raise TimeoutError("Start sharing expired. Create a new invitation.")
            self.transmit(session, b"W")
            self.started.wait(0.25)
        interval = 1 / PRESETS[preset][2]
        previous = picture = None
        with source.open() as capture:
            while True:
                session.check()
                self.changed.clear()
                if not self.live.is_set():
                    previous = picture = None
                    self.transmit(session, b"P")
                    self.changed.wait(0.25)
                    continue
                started = time.monotonic()
                image = capture()
                payload = encode(image, preset)
                if self.changed.is_set() or not self.live.is_set():
                    continue
                # Static documents need only a one-byte repeat marker. The viewer
                # has acknowledged the previous JPEG before we can reach here.
                if payload == previous:
                    payload = b"="
                else:
                    previous, picture = payload, image
                self.transmit(session, payload)
                if self.live.is_set():
                    self.show(picture, len(payload))
                self.changed.wait(max(0, interval - (time.monotonic() - started)))

    def watch(self, session):
        session.sock.settimeout(8)
        session.emit("paired")
        state = b"W"
        image = None
        while True:
            session.check()
            payload = frame(session.sock, LIMIT)
            if payload in (b"W", b"P"):
                if payload != state:
                    if payload == b"W":
                        raise ValueError("Unexpected change in Remote session.")
                    self.take()
                    session.emit("paused")
                state = payload
                image = None
            elif payload == b"=":
                if image is None:
                    raise ValueError("No previous Remote frame.")
                self.show(image, len(payload))
            else:
                image = decode(payload)
                if state != b"I":
                    session.emit("playing")
                state = b"I"
                self.show(image, len(payload))
            if state != b"I":
                self.hints.clear()
            send_frame(
                session.sock, encode_hint(self.hints.popleft()) if self.hints else b"+"
            )
