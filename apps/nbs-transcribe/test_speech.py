import io
import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock, patch

from speech import download, has_signal, override, parse, prepare


class SpeechTests(unittest.TestCase):
    def test_timing_and_whitespace(self):
        parts = [
            {"offsets": {"from": 0, "to": 900}, "text": "  First\nline "},
            {"offsets": {"from": 900, "to": 950}, "text": " "},
        ]
        cues = parse({"transcription": parts})
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0].text, "First line")
        self.assertEqual(cues[0].end, 900)

    def test_refuses_partial_override(self):
        with (
            patch.dict(
                os.environ, {"NBS_WHISPER": "some.exe", "NBS_WHISPER_MODEL": ""}
            ),
            self.assertRaises(ValueError),
        ):
            override()

    def test_no_download_without_consent(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch("speech.override", return_value=None),
            patch("speech.urlopen") as get,
        ):
            with self.assertRaises(ValueError):
                prepare(Mock(), False, Path(temp) / "engine")
            get.assert_not_called()

    def test_wrong_digest_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            response = io.BytesIO(b"bad")
            response.geturl = lambda: "https://example.test"
            with (
                patch("speech.urlopen", return_value=response),
                self.assertRaises(ValueError),
            ):
                download(
                    Mock(),
                    "https://example.test",
                    Path(temp) / "download",
                    3,
                    "0" * 64,
                    "Test",
                )

    def test_digital_silence(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "quiet.wav"
            with wave.open(str(path), "wb") as stream:
                stream.setparams((1, 2, 16000, 0, "NONE", "unused"))
                stream.writeframes(bytes(48000))
            self.assertFalse(has_signal(Mock(), path))
