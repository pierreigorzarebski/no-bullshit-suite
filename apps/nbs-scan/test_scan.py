import io
import tempfile
import unittest
import urllib.request
from pathlib import Path
from urllib.error import HTTPError, URLError

from PIL import Image, ImageChops

from pages import Sheet, export, transform
from phone import Receiver


class ScanTests(unittest.TestCase):
    def test_perspective(self):
        points = [(20, 20), (200, 10), (175, 200), (35, 213)]
        (w, h), (a, b, c, d, e, f, g, i) = transform(points)
        for (x, y), (u, v) in zip(
            [(0, 0), (w, 0), (w, h), (0, h)], points, strict=True
        ):
            self.assertAlmostEqual((a * x + b * y + c) / (g * x + i * y + 1), u)
            self.assertAlmostEqual((d * x + e * y + f) / (g * x + i * y + 1), v)

    def test_crossed(self):
        with self.assertRaises(ValueError):
            transform([(10, 10), (98, 80), (90, 5), (5, 89)])

    def test_rotate(self):
        image = Image.new("RGB", (300, 135), "orange")
        sheet = Sheet("test", image)
        for _ in range(4):
            sheet.rotate()
        self.assertIsNone(ImageChops.difference(sheet.render(), image).getbbox())

    def test_two_pages(self):
        stream = io.BytesIO()
        image = Image.new("RGB", (230, 145), "orange")
        export([Sheet("test", image), Sheet("mono", image, True)], stream)
        self.assertIn(b"/Count 2", stream.getvalue())

    def test_bad_crop_leaves_existing_export_intact(self):
        image = Image.new("RGB", (230, 145), "orange")
        page = Sheet("wrong", image)
        page.points.reverse()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "old.pdf"
            path.write_bytes(b"untouched")
            with self.assertRaises(ValueError):
                export([Sheet("first", image), page], path)
            self.assertEqual(path.read_bytes(), b"untouched")

    def test_single_use_receiver(self):
        receiver = Receiver("127.0.0.1")
        self.addCleanup(receiver.done.set)
        with urllib.request.urlopen(receiver.url, timeout=4) as response:
            self.assertIn(b"Send one photo", response.read())
        with self.assertRaises(HTTPError) as error:
            urllib.request.urlopen(receiver.url + "extra", timeout=4)
        self.assertEqual(error.exception.code, 404)
        with self.assertRaises(HTTPError):
            urllib.request.urlopen(receiver.url, data=b"not an image", timeout=4)
        stream = io.BytesIO()
        Image.new("RGB", (320, 420), "orange").save(stream, "PNG")
        with urllib.request.urlopen(
            receiver.url, data=stream.getvalue(), timeout=4
        ) as response:
            self.assertEqual(response.status, 200)
        self.assertEqual(receiver.received.get(timeout=2).size, (320, 420))
        self.assertTrue(receiver.done.is_set())
        with self.assertRaises((URLError, ConnectionError)):
            urllib.request.urlopen(receiver.url, data=stream.getvalue(), timeout=4)
