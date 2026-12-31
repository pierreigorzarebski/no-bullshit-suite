import tempfile
import threading
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from clean import Options, edges, measured
from recorder import record


class CleanTests(unittest.TestCase):
    def test_internal_silence_is_kept(self):
        log = "silence_start: 0\nsilence_end: 1\nsilence_start: 2\nsilence_end: 3\nsilence_start: 4\nsilence_end: 5"
        self.assertEqual(edges(log, 5), (0.95, 4.05))
        self.assertEqual(edges("silence_start: 2\nsilence_end: 3", 5), (0, 5))
        with self.assertRaises(ValueError):
            edges("silence_start: 0\nsilence_end: 5", 5)

    def test_invalid_levels(self):
        with self.assertRaises(ValueError):
            Options(True, False, True, -1)
        with self.assertRaises(ValueError):
            measured("no report", -16)

    def test_record_with_fake_input(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch("recorder.audio.PyAudio") as factory,
        ):
            device = factory.return_value
            device.get_default_input_device_info.return_value = {
                "maxInputChannels": 1,
                "defaultSampleRate": 48000,
                "index": 3,
            }
            stream = device.open.return_value
            stream.read.return_value = b"\x00\x40" * 1024
            stop = threading.Event()
            levels = []

            def update(_, peak):
                levels.append(peak)
                stop.set()

            path = record(Path(temp), stop, update)
            self.assertEqual(levels, [0.5])
            with wave.open(str(path)) as take:
                self.assertEqual(take.getnframes(), 1024)
            stream.close.assert_called_once()
            device.terminate.assert_called_once()
