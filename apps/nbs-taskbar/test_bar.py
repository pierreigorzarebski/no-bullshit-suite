import unittest

from main import pages


class Paging(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual(pages([], 640), [[]])
        values = list(range(24))
        for width in (320, 1024, 1440.5, 3840):
            self.assertEqual([v for page in pages(values, width) for v in page], values)
