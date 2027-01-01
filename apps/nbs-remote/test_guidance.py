import unittest

from guidance import decode_hint, encode_hint, position


class Hints(unittest.TestCase):
    def test_letterbox(self):
        self.assertIsNone(position(50, 5, (100, 100), (200, 100)))
        self.assertEqual(position(50, 50, (100, 100), (200, 100)), [5000, 5000])

    def test_only_points_and_text(self):
        for value in ("Choose Fichier", [25, 800]):
            self.assertEqual(decode_hint(encode_hint(value)), value)
        for value in ([False, 1], [1, -3], [0, 10001], "a" * 141, "a\nb", {"click": 1}):
            with self.assertRaises(ValueError):
                encode_hint(value)
