import tempfile
import unittest
from pathlib import Path

from speech import Cue, parse
from subtitles import encode, milliseconds, save, stamp


class SubtitleTests(unittest.TestCase):
    def setUp(self):
        self.lines = [Cue(0, 2000, "Café & cake"), Cue(2135, 4560, "Thank you.")]

    def test_round_trip_long_time(self):
        for value in (1, 1500, 65020, 360000005):
            self.assertEqual(milliseconds(stamp(value)), value)
        self.assertEqual(milliseconds("01:02:03,4"), 3723400)
        with self.assertRaises(ValueError):
            milliseconds("03:61:00")

    def test_files(self):
        self.assertIn("2\n00:00:02,135 --> 00:00:04,560", encode(self.lines, "SRT"))
        vtt = encode(self.lines, "VTT")
        self.assertTrue(vtt.startswith("WEBVTT\n\n00:00:00.000 -->"))
        self.assertIn("Café &amp; cake", vtt)
        self.assertEqual(encode(self.lines, "TXT"), "Café & cake Thank you.\n")

    def test_save_avoids_existing_files(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "voice.wav"
            original = path.with_suffix(".srt")
            original.write_text("unchanged")
            new = save(self.lines, "SRT", path, path.parent)
            self.assertEqual(new.name, "voice (2).srt")
            self.assertEqual(original.read_text(), "unchanged")

    def test_silence_and_bad_times(self):
        with self.assertRaises(ValueError):
            parse({"transcription": []})
        with self.assertRaises(ValueError):
            Cue(2, 1, "Hello")
