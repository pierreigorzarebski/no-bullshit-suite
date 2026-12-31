import unittest
from pathlib import Path

from budget import ceiling, rates
from media import Media, parse


class BudgetTests(unittest.TestCase):
    def test_exact_bytes(self):
        self.assertEqual(ceiling("1.23456789", "MB"), 1234567)
        self.assertEqual(ceiling("1", "MiB"), 1048576)
        for value in ("0", "-4", "NaN", "Inf", "foo", "1e60"):
            with self.assertRaises(ValueError):
                ceiling(value, "MB")

    def test_audio_cover_art_does_not_become_video(self):
        info = parse(
            Path("track.mp3"),
            "Duration: 00:01:00.01\n Stream #0:0: Audio: aac\n Stream #0:1: Video: mjpeg, 300x300 (attached pic)",
        )
        self.assertEqual(info.kind, "audio")
        self.assertEqual(rates(info, 1000000)[0], 0)

    def test_minimum_and_audio_budget(self):
        item = Media(Path("a"), 60, 1280, 720, True)
        with self.assertRaises(ValueError):
            rates(item, 2048)
        video, audio = rates(item, 10**6)
        self.assertGreater(audio, 0)
        self.assertLess((video + audio) * 60 / 8, 10**6)
