import unittest

from layouts import fit, match, tile
from surfaces import Item


class Layouts(unittest.TestCase):
    def test_grid(self):
        result = tile((-1000, 0, 1000, 600), 3, "Grid")
        self.assertEqual(result[-1], (-1000, 300, 1000, 300))
        self.assertEqual(sum(r[2] * r[3] for r in result), 600000)
        with self.assertRaises(ValueError):
            tile((0, 0, 800, 600), 20, "Rows")

    def test_restore(self):
        areas = [(0, 0, 1200, 768)]
        self.assertEqual(fit((-2000, 0, 1600, 900), areas), areas[0])
        item = Item(1, 2, "App", "Title", areas[0])
        layout = [["App", "Title", areas[0], False]]
        self.assertEqual(match(layout, [item, item], areas), [])
        self.assertEqual(len(match(layout, [item], areas)), 1)
