import io
import sys
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from engine import download, publish
from transcode import FORMATS, Cancelled, convert, duration, options, run


class ConversionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.input = self.directory / "original.mp4"
        self.input.write_bytes(b"untouched")

    def test_existing_file_survives(self):
        staged = self.directory / "new.mp4"
        staged.write_bytes(b"output")
        path = publish(staged, self.directory, "original", ".mp4")
        self.assertEqual(path.name, "original (2).mp4")
        self.assertEqual(self.input.read_bytes(), b"untouched")

    def test_duration(self):
        self.assertAlmostEqual(duration("Duration: 01:04:59.32, start: 0"), 3899.32)
        self.assertIsNone(duration("Duration: N/A"))

    def test_stream_mapping(self):
        for fmt in FORMATS.values():
            args = options(self.input, fmt)
            self.assertIn("0:V:0" if fmt.video else "0:a:0", args)
            self.assertIn("file,pipe", args)
            self.assertNotIn("-y", args)

    def test_cancel_stalled_encoder(self):
        stop = threading.Event()
        timer = threading.Timer(0.15, stop.set)
        timer.start()
        self.addCleanup(timer.cancel)
        with self.assertRaises(Cancelled):
            run(
                [sys.executable, "-c", "import time; time.sleep(20)"],
                stop,
                lambda n: None,
            )

    def test_progress(self):
        values = []
        run(
            [
                sys.executable,
                "-c",
                "print('Duration: 00:00:02.00');print('out_time_us=1000000')",
            ],
            threading.Event(),
            values.append,
        )
        self.assertEqual(values, [50])

    def test_partial_failure_is_not_published(self):
        def fail(cmd, *args):
            Path(cmd[-1]).write_bytes(b"partial")
            raise ValueError("encoder stopped")

        with patch("transcode.run", side_effect=fail), self.assertRaises(ValueError):
            convert(
                "ffmpeg",
                self.input,
                next(iter(FORMATS.values())),
                self.directory,
                threading.Event(),
                lambda n: None,
            )
        self.assertEqual(list(self.directory.iterdir()), [self.input])

    def test_invalid_engine_does_not_replace_cache(self):
        data = io.BytesIO(b"wrong")
        data.geturl = lambda: "https://example.com/engine"
        with patch("engine.urlopen", return_value=data), self.assertRaises(OSError):
            download(self.input)
        self.assertEqual(self.input.read_bytes(), b"untouched")
