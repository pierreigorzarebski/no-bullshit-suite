import tempfile
import unittest
from pathlib import Path

from markdown_notes import commit, export_cards, links, path_for


class NotesTests(unittest.TestCase):
    def test_external_change(self):
        with tempfile.TemporaryDirectory() as temp:
            path = path_for(Path(temp), "A")
            commit(path, "text", None)
            path.write_text("changed")
            with self.assertRaises(ValueError):
                commit(path, "other", "text")
            self.assertEqual(path.read_text(), "changed")
            with self.assertRaises(ValueError):
                path_for(Path(temp), "../Other")

    def test_links_and_reviews(self):
        self.assertEqual(links("A [[Draft]] [[draft ]]"), {"draft"})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reviews.db"
            self.assertEqual(export_cards(path, "Study", "One :: Un\nTwo :: Deux"), 2)
            self.assertEqual(export_cards(path, "Study", "Two :: Second"), 0)
