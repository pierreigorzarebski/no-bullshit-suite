import unittest

from metrics import size
from resources_local import compare


class Metrics(unittest.TestCase):
    def test_cpu_and_io(self):
        before = (1, 3, 7, 50, 100, {"p": ("A", 1, 2, 500)})
        after = (3, 4, 10, 57, 200, {"p": ("A", 1, 3, 550), "new": ("B", 2, 123, 5000)})
        cpu, memory, io, rows = compare(after, before, 2)
        self.assertEqual((cpu, memory, io, rows["p"][2]), (25, 57, 50, 25))
        self.assertEqual(rows["new"][2], 0)
        self.assertEqual(size(1024), "1.0 KiB")
