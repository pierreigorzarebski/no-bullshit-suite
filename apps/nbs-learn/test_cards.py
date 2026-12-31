import io
import unittest
from datetime import datetime

from cards import Library, intervals


class CardsTest(unittest.TestCase):
    def setUp(self):
        self.lib = Library(":memory:")
        self.addCleanup(self.lib.db.close)
        self.lib.save("World", "Capital of Peru?", "Lima")

    def test_schedule(self):
        self.assertEqual(intervals(0)["Again"], 10)
        self.assertGreater(intervals(14400)["Easy"], intervals(14400)["Good"])
        (card,) = self.lib.cards()
        self.lib.review(card, "Good", datetime(2026, 1, 1))
        self.assertEqual(self.lib.cards()[0]["due"], "2026-01-03T00:00:00")

    def test_edit_preserves_progress(self):
        (card,) = self.lib.cards()
        self.lib.save("Geography", "Peru", "Lima", card["id"])
        self.assertEqual(self.lib.cards("Geography")[0]["due"], card["due"])
        self.lib.remove(card["id"])
        self.assertFalse(self.lib.cards())

    def test_unicode_multiline_roundtrip(self):
        self.lib.save("Français", "é,\nü", "你好")
        stream = io.StringIO()
        self.lib.export(stream)
        stream.seek(0)
        self.lib.remove(2)
        self.assertEqual(self.lib.load(stream), 1)
        self.assertEqual(self.lib.cards()[1]["front"], "é,\nü")

    def test_bad_import_rolls_back(self):
        with self.assertRaises(ValueError):
            self.lib.load(io.StringIO("deck,front,back\nx,q,a\nx,q,\n"))
        self.assertEqual(len(self.lib.cards()), 1)
