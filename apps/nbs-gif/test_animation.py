import unittest
from dataclasses import replace
from pathlib import Path

from animation import Settings
from media import Media


class AnimationTests(unittest.TestCase):
    def setUp(self):
        self.video = Media(Path("a.mp4"), 6, 640, 360, False)
        self.settings = Settings(0.3, 2.3, 480, 12, "GIF")

    def test_fractional_range(self):
        self.settings.validate(self.video)
        self.assertEqual(self.settings.frames, 24)
        replace(self.settings, format="WebP").validate(self.video)

    def test_rejects_bad_intervals(self):
        for changes in (
            {"start": -1},
            {"end": 9},
            {"start": float("nan")},
            {"end": 0.32},
            {"fps": 0},
            {"width": 800},
            {"format": "PNG"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(self.settings, **changes).validate(self.video)

    def test_requires_moving_source(self):
        with self.assertRaises(ValueError):
            self.settings.validate(replace(self.video, seconds=0))
