import unittest

from transform import OPERATIONS, differences, pretty


class TextTests(unittest.TestCase):
    def test_duplicates_keep_first(self):
        self.assertEqual(OPERATIONS["Remove duplicate lines"]("é\nx\né\n"), "é\nx\n")

    def test_line_endings(self):
        self.assertEqual(OPERATIONS["Trim line edges"](" x\r\n  a "), "x\na")
        self.assertEqual(OPERATIONS["Remove blank lines"](" \n \n"), "")

    def test_unicode_case(self):
        self.assertEqual(OPERATIONS["UPPERCASE"]("Straße"), "STRASSE")

    def test_sort_is_stable(self):
        self.assertEqual(OPERATIONS["Sort lines A–Z"]("z\na\nA"), "a\nA\nz")

    def test_invalid_json(self):
        for bad in ('{"x":1,"x":2}', "NaN", "[", "Infinity"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pretty(bad)
        self.assertIn("你好", pretty('{"word":"你好"}'))

    def test_diff(self):
        self.assertEqual(differences("x", "x"), "")
        self.assertIn("-x\n+y\n", differences("x\n", "y\n"))
        self.assertIn("No newline", differences("x", "x\n"))

    def test_empty_tools(self):
        for title, operation in OPERATIONS.items():
            if title != "Format JSON":
                with self.subTest(title=title):
                    self.assertEqual(operation(""), "")
