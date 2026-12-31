import unittest

from PIL import Image

from symbols import decode, encode


class SymbolTests(unittest.TestCase):
    def test_roundtrip(self):
        for text in (
            "https://example.org/a?x=3#part",
            "Montréal · 東京",
            "two\nlines  ",
        ):
            self.assertEqual(decode(encode(text).rotate(90)), [text])

    def test_several(self):
        page = Image.new("L", (900, 500), "white")
        for i, value in enumerate(("first", "second")):
            page.paste(encode(value), (i * 450, 0))
        self.assertCountEqual(decode(page), ["first", "second"])

    def test_invalid(self):
        for value in ("", "x" * 4000):
            with self.assertRaises(ValueError):
                encode(value)
        with self.assertRaises(ValueError):
            decode(Image.new("RGB", (300, 300)))
