import unittest

from PIL import ImageChops

from main import annotate
from test_stitch import document


class EditTests(unittest.TestCase):
    def test_patch_undo(self):
        for mode in ("Box", "Blur", "Arrow"):
            image = document(280, 300)
            before = image.copy()
            box, patch = annotate(image, mode, (244, 205), (14, 2))
            self.assertIsNotNone(ImageChops.difference(before, image).getbbox())
            image.paste(patch, box)
            self.assertIsNone(ImageChops.difference(before, image).getbbox())
