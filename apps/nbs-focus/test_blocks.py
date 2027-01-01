import unittest
from datetime import datetime

from blocks import active, rule


class Blocks(unittest.TestCase):
    def test_midnight_and_end(self):
        block = rule("23:45", 30, [0])
        t = datetime(2026, 12, 29, 0, 14)
        self.assertEqual(active(block, t)[0].weekday(), 0)
        self.assertIsNone(active(block, t.replace(minute=15)))
        self.assertIsNone(active(block, t.replace(day=30)))

    def test_limits(self):
        for args in [("16:66", 15, [1]), ("09:00", 0, [0]), ("12:00", 50, [])]:
            with self.assertRaises(ValueError):
                rule(*args)
