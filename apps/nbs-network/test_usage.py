import unittest

from usage import summarize, usage


class Usage(unittest.TestCase):
    def test_combine(self):
        data = [
            {"name": "web", "down": 9, "up": 1},
            {"name": "web", "down": 6, "up": 4},
            {"name": "chat", "down": 2, "up": 5},
        ]
        self.assertEqual(summarize(data), [("web", 15, 5, 20), ("chat", 2, 5, 7)])
        with self.assertRaises(ValueError):
            usage(2)
