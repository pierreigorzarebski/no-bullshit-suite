import unittest

from formula import result


class Results(unittest.TestCase):
    def test_numeric(self):
        self.assertEqual(result("= (3 + 5) ^ 2"), "64")
        for text in [
            "1/0",
            "(-1)^0.5",
            "9^9^9",
            "2 + abs(2)",
            "6.__class__",
            "1e9999",
            "2+True",
        ]:
            self.assertIsNone(result(text))

    def test_units(self):
        self.assertEqual(result("32 F to C"), "0 C")
        self.assertEqual(result("1 GiB in MiB"), "1024 MiB")
        self.assertEqual(result("1 in to cm"), "2.54 cm")
        self.assertIsNone(result("1 lb to s"))
