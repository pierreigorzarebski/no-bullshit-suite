import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

from recognize import extract, tiles


class RecognitionTests(unittest.TestCase):
    def test_tall_input(self):
        image = Image.new("L", (15, 8600))
        image.putdata([i % 251 for i in range(15 * 8600)])
        strips = list(tiles(image))
        self.assertTrue(all(tile.height <= 3500 for tile in strips))
        self.assertEqual(b"".join(tile.tobytes() for tile in strips), image.tobytes())

    def test_wide(self):
        self.assertEqual(next(tiles(Image.new("RGB", (4100, 50)))).width, 3500)

    def test_pdf_order(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "pages.pdf"
            image = Image.new("RGB", (340, 120), "white")
            image.save(
                path,
                save_all=True,
                append_images=[Image.new("RGB", image.size, "black")],
            )
            self.assertEqual(
                extract(
                    path, lambda message: None, lambda img: str(img.getpixel((1, 1))[0])
                ),
                "255\n\n0",
            )

    @unittest.skipUnless(os.getenv("NBS_TEST_OCR"), "requires local English OCR")
    def test_local_english(self):
        image = Image.new("RGB", (800, 130), "white")
        ImageDraw.Draw(image).text(
            (40, 10),
            "ORANGE FOX 12345",
            font=ImageFont.truetype("arial.ttf", 53),
            fill="black",
        )
        self.assertIn("ORANGE FOX 12345", extract(image, lambda message: None))
