import random
from unittest import TestCase
from unittest.mock import patch

from PIL import Image, ImageChops, ImageDraw

from scroll import Interrupted, scroll
from stitch import AlignmentError, Panorama


def document(width, height):
    rng = random.Random(384)
    image = Image.new("RGB", (width, height), "white")
    pen = ImageDraw.Draw(image)
    for y in range(0, height, 24):
        pen.text(
            (6, y),
            f"Line {y // 24:03}   Project {rng.randrange(100_000)}",
            fill="#151719",
        )
        pen.rectangle(
            (width // 2, y + 2, rng.randrange(width // 2 + 2, width), y + 13),
            fill="#236789",
        )
    return image


class TestAlignment(TestCase):
    def setUp(self):
        self.body = document(380, 1877)

    def viewport(self, y):
        frame = Image.new("RGB", (380, 400), "#ffda32")
        frame.paste(self.body.crop((0, y, 380, y + 315)), (0, 51))
        return frame

    def test_fixed_header_and_footer(self):
        joined = Panorama(self.viewport(0))
        pos = 0
        for advance in (90, 111, 135, 53, 82, 17, 60, 101, 7):
            pos += advance
            self.assertEqual(joined.add(self.viewport(pos)), advance)
        reference = Image.new("RGB", (380, 400 + pos), "#ffda32")
        reference.paste(self.body.crop((0, 0, 380, 315 + pos)), (0, 51))
        self.assertIsNone(ImageChops.difference(joined.finish(), reference).getbbox())

    def test_identical_frame(self):
        p = Panorama(self.viewport(0))
        self.assertEqual(p.add(self.viewport(0)), 0)
        self.assertEqual(p.frames, 1)

    def test_unrelated_frame(self):
        with self.assertRaises(AlignmentError):
            Panorama(self.viewport(0)).add(Image.new("RGB", (380, 400), "purple"))

    def test_no_room(self):
        with self.assertRaises(AlignmentError):
            Panorama(self.viewport(0), max_pixels=380 * 410).add(self.viewport(83))

    def test_end_to_end_from_middle(self):
        class Fake:
            y = 401

            def snap(inner):
                return self.viewport(inner.y)

            def wheel(inner, n):
                inner.y = max(0, min(self.body.height - 315, inner.y - n * 90))

        with patch("scroll.time.sleep"):
            result = scroll(Fake())
        self.assertTrue(result.complete)
        self.assertEqual(result.image.height, self.body.height + 85)
        self.assertIsNone(
            ImageChops.difference(
                result.image.crop((0, 51, 380, 51 + self.body.height)), self.body
            ).getbbox()
        )

    def test_cancel_is_partial(self):
        class Fake:
            def snap(inner):
                return self.viewport(0)

            def wheel(inner, n):
                raise Interrupted("Cancelled")

        self.assertFalse(scroll(Fake(), from_top=False).complete)
