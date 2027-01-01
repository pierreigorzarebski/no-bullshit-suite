import unittest
from unittest.mock import patch

from preferences import association, change


class Preferences(unittest.TestCase):
    def test_extensions(self):
        self.assertEqual(association("TXT")[0], ".txt")
        for value in ("", "a/b", "a.b", "..\\app", "command &"):
            with self.assertRaises(ValueError):
                association(value)

    @patch("preferences.winreg")
    @patch("preferences.state", return_value="Modified")
    def test_leave_modified_keys_alone(self, _, registry):
        for enable in (True, False):
            with self.assertRaises(ValueError):
                change(enable)
        registry.DeleteKey.assert_not_called()
        registry.CreateKey.assert_not_called()
