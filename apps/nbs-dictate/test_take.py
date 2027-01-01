import threading
import unittest
from unittest.mock import Mock, patch

from speech import Cue
from take import capture, insertion


class TakeTests(unittest.TestCase):
    def test_insert_spacing(self):
        self.assertEqual(insertion("Hello", "", ","), "Hello")
        self.assertEqual(insertion("Hello", "a", "b"), " Hello ")
        self.assertEqual(insertion("Hello", "\n", " "), "Hello")

    def test_temporary_audio_removed_on_success_and_failure(self):
        files = []

        def record(directory, *_):
            path = directory / "mic.wav"
            path.write_bytes(b"fixture")
            files.append(path)
            return path

        with (
            patch("take.record", record),
            patch(
                "take.recognize", side_effect=[[Cue(0, 200, "Hi")], ValueError("test")]
            ),
        ):
            args = (Mock(), Mock(), "en", threading.Event(), Mock())
            self.assertEqual(capture(*args), "Hi")
            with self.assertRaises(ValueError):
                capture(*args)
        self.assertTrue(all(not path.exists() for path in files))
