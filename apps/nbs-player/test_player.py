import ctypes
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from playback import TimeValue
from playlist import Playlist, clock


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.items = Playlist(
            [Path(name) for name in ("first.mp3", "second.mp4", "last.wav")], 1
        )

    def test_move_playing_or_neighbour(self):
        self.items.move(0, 1)
        self.assertEqual(self.items.current, 0)
        self.items.move(0, 1)
        self.assertEqual(self.items.paths[self.items.current], Path("second.mp4"))

    def test_remove_before_or_at_current(self):
        self.items.remove(0)
        self.assertEqual(self.items.current, 0)
        self.items.remove(0)
        self.assertIsNone(self.items.current)

    def test_repeat_and_end(self):
        self.assertEqual(self.items.following(), 2)
        self.items.current = 2
        self.assertIsNone(self.items.following())
        self.assertEqual(self.items.following(repeat=True), 0)
        self.assertIsNone(Playlist().following(repeat=True))

    def test_add_existing_media_only(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "concert.MP3"
            path.touch()
            self.assertEqual(
                self.items.add([path, path.with_suffix(".missing"), temp]), 2
            )
            self.assertEqual(self.items.paths[-1], path.resolve())

    def test_clock(self):
        self.assertEqual(clock(3691.8), "1:01:31")
        self.assertEqual(clock(-9), "00:00")

    def test_windows_variant_layout(self):
        self.assertEqual(ctypes.sizeof(TimeValue), 24)
        self.assertEqual(TimeValue.ticks.offset, 8)
