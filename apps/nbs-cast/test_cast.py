import io
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from queue import Empty

from PIL import Image

from pairing import Session, send_frame
from source import Source
from stream import LIMIT, SERVICE, Stream, decode, encode


class TestScreen:
    """No monitor or user files are read by the test suite."""

    def __init__(self):
        self.calls = 0

    @contextmanager
    def open(self):
        def read():
            self.calls += 1
            return Image.new("RGB", (640, 360), (32, 64, 160))

        yield read


class CastTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = TestScreen()
        self.host = Stream()
        self.viewer = Stream()

    def test_quality_limits(self):
        for size, preset, expected in [
            ((2560, 1440), "Balanced", (1280, 720)),
            ((1440, 2560), "Sharp text", (1080, 1920)),
            ((1920, 1080), "Low bandwidth", (853, 480)),
            ((320, 240), "Sharp text", (320, 240)),
        ]:
            with self.subTest(preset=preset):
                encoded = encode(Image.new("RGB", size), preset)
                self.assertEqual(decode(encoded).size, expected)

    def test_bad_pictures(self):
        buffer = io.BytesIO()
        Image.new("RGB", (1921, 200)).save(buffer, "JPEG")
        for payload in [b"input", b"I", b"I" + buffer.getvalue(), b"I" * (LIMIT + 1)]:
            with self.assertRaises(ValueError):
                decode(payload)
        for rect in [(0, 0, 10, 100), (0, 0, 10000, 5000)]:
            with self.assertRaises(ValueError):
                Source("Region", rect)

    def finish(self, s):
        s.stop()
        s.worker.join(3)
        self.assertFalse(s.worker.is_alive())

    def expect(self, session, expected):
        kind, value = session.events.get(timeout=6)
        self.assertEqual(kind, expected, value)
        return value

    def pair(self, watch=None, share=None):
        def sender(session):
            self.host.share(session, self.source, "Balanced")

        a = Session(self.root / "host", SERVICE)
        b = Session(self.root / "guest", SERVICE)
        a.start(share or sender, host="127.0.0.1")
        self.addCleanup(self.finish, a)
        b.start(watch or self.viewer.watch, address=self.expect(a, "listening"))
        self.addCleanup(self.finish, b)
        self.assertEqual(self.expect(a, "confirm")[1], self.expect(b, "confirm")[1])
        return a, b

    def picture(self):
        for _ in range(250):
            if picture := self.viewer.take():
                return picture
            time.sleep(0.01)
        self.fail("No frame arrived")

    def test_share_pause_resume_disconnect(self):
        a, b = self.pair()
        a.decide(True)
        with self.assertRaises(Empty):
            a.events.get(timeout=0.1)
        self.assertEqual(self.source.calls, 0)
        b.decide(True)
        for s in (a, b):
            self.expect(s, "paired")
        time.sleep(0.1)
        self.assertEqual(self.source.calls, 0)
        self.host.enable(True)
        self.expect(b, "playing")
        picture = self.picture()
        self.assertEqual(picture.image.size, (640, 360))
        for value, sample in zip(
            picture.image.getpixel((70, 70)), (32, 64, 160), strict=True
        ):
            self.assertAlmostEqual(value, sample, delta=3)
        self.assertIs(self.picture().image, picture.image)  # Static frame repeated.
        self.host.enable(False)
        self.expect(b, "paused")
        self.assertIsNone(self.viewer.take())
        before = self.source.calls
        time.sleep(0.3)
        self.assertEqual(before, self.source.calls)
        self.host.enable(True)
        self.expect(b, "playing")
        self.assertIsNot(self.picture().image, picture.image)
        b.stop()
        self.expect(a, "error")
        self.expect(a, "closed")

    def test_declined_invitation(self):
        a, b = self.pair()
        b.decide(True)
        a.decide(False)
        for s in (a, b):
            self.expect(s, "error")
            self.expect(s, "closed")
        self.assertEqual(self.source.calls, 0)

    def test_no_remote_commands(self):
        a, b = self.pair(watch=lambda session: session.sock.sendall(b"x"))
        for s in (a, b):
            s.decide(True)
        self.expect(a, "paired")
        self.expect(a, "error")
        self.expect(a, "closed")
        self.assertEqual(self.source.calls, 0)

    def test_viewer_rejects_bad_frame(self):
        a, b = self.pair(share=lambda session: send_frame(session.sock, b"Ibad"))
        for s in (a, b):
            s.decide(True)
        self.expect(b, "paired")
        self.expect(b, "error")
        self.expect(b, "closed")
        self.assertIsNone(self.viewer.take())
