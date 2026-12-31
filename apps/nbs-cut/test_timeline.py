import unittest
from pathlib import Path
from unittest.mock import Mock

from media import Media, parse
from timeline import Clip, render, seconds

VIDEO = Media(Path("file.mp4"), 30, 640, 360, False)


class TimelineTests(unittest.TestCase):
    def test_intervals(self):
        self.assertEqual(seconds("1:00:02.5"), 3602.5)
        for value in ("1:60", "nan", "-1", "1:2:3:4"):
            with self.assertRaises(ValueError):
                seconds(value)
        with self.assertRaises(ValueError):
            Clip(VIDEO, 2, 31)

    def test_geometry(self):
        clip = Clip(VIDEO, 1, 3, 90, (10, 20, 30, 40))
        self.assertEqual(clip.size, (300, 600))
        with self.assertRaises(ValueError):
            Clip(VIDEO, 0, 2, 0, (0, 0, 640, 0))

    def test_mp4_track_id_is_not_resolution(self):
        data = parse(
            VIDEO.path, "Duration: 00:00:12.04\n Stream #0:0[0x1]: Video: h264, 640x360"
        )
        self.assertEqual((data.width, data.height), (640, 360))

    def test_silent_extraction_rejected(self):
        with self.assertRaises(ValueError):
            render(Mock(), [Clip(VIDEO, 1, 5)], Path("out.wav"))
