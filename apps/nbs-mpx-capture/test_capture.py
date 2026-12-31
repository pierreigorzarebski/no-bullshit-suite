import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from area import rectangle
from recording import Recorder, command, segments
from sound import Loopback


class CaptureTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_multi_monitor_and_even_dimensions(self):
        self.assertEqual(
            rectangle((-675, 42, -10, 301), (-1200, 0, 1800, 1024)),
            (-675, 42, 664, 258),
        )
        with self.assertRaises(ValueError):
            rectangle((20, 40, 65, 56), (0, 0, 100, 100))

    def test_active_segment_is_never_exported(self):
        for i in range(6):
            for ext in (".mkv", ".wav"):
                (self.folder / f"clip-{i:08d}{ext}").touch()
        files = segments(self.folder, 4, True, True)
        self.assertEqual([p.stem for p in files], ["clip-00000003", "clip-00000004"])
        self.assertEqual(len(list(self.folder.iterdir())), 6)
        self.assertEqual(len(segments(self.folder, 4, True, True, True)), 3)

    def test_full_recording_keeps_all_segments(self):
        for i in range(6):
            (self.folder / f"clip-{i:08d}.wav").touch()
        self.assertEqual(len(segments(self.folder, 0, False, True, True)), 6)

    def test_unrelated_files_survive(self):
        untouched = self.folder / "other.mp4"
        untouched.touch()
        segments(self.folder, 30, True, False)
        self.assertTrue(untouched.exists())

    def test_muted_video_never_opens_audio(self):
        with patch("sound.audio.PyAudio") as device:
            loop = Loopback(False)
            self.assertEqual(loop.block(6), bytes(24))
            device.assert_not_called()

    def test_no_microphone_fallback(self):
        with patch("sound.audio.PyAudio") as audio:
            api = audio.return_value
            api.get_default_wasapi_loopback.return_value = {
                "isLoopbackDevice": False,
                "maxInputChannels": 2,
            }
            with self.assertRaises(OSError):
                Loopback(True)
            api.open.assert_not_called()
            api.terminate.assert_called_once()

    def test_short_callback_is_padded(self):
        loop = Loopback(False)
        loop.receive(b"abcd", 1, {}, 0)
        self.assertEqual(loop.block(2), b"abcd" + bytes(4))

    def test_pcm_boundaries(self):
        task = Recorder("ffmpeg", self.folder, audio=True)
        loop = Loopback(False)
        loop.rate = 44100
        ticks = 0

        def wait(_):
            nonlocal ticks
            ticks += 1
            if ticks == 56:
                task.stop.set()

        with patch.object(task.stop, "wait", side_effect=wait):
            task.feed(self.folder, None, loop, None, lambda _: None)
        counts = []
        for path in task.files(self.folder, True):
            with wave.open(str(path), "rb") as wav:
                counts.append(wav.getnframes())
        self.assertEqual(counts, [88200, 10584])

    def test_video_encoder_does_not_read_desktop(self):
        args = command("ffmpeg", (20, 30, 640, 360), 24)
        self.assertIn("640x360", args)
        self.assertIn("pipe:0", args)
        self.assertNotIn("desktop", args)
        self.assertEqual(args[args.index("-g") + 1], "48")
