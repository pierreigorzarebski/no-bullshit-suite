import unittest
from unittest.mock import patch

from foreground import names
from history import sample, updated


class Clips(unittest.TestCase):
    def test_expiry_and_duplicates(self):
        items = updated([(1, "old"), (58, "again"), (60, "new")], 61, 1, "again")
        self.assertEqual(items, [(61, "again"), (60, "new")])
        self.assertEqual(updated(items, 121, 1), [])
        self.assertEqual(names(" APP.exe, x "), {"app.exe", "x"})

    @patch("history.user")
    def test_do_not_read_private_format(self, user):
        self.assertIsNone(sample(set()))
        user.GetClipboardData.assert_not_called()
        user.CloseClipboard.assert_called_once()

    @patch("history.user")
    @patch("history.process", return_value="excluded.exe")
    def test_skip(self, _, user):
        user.IsClipboardFormatAvailable.side_effect = [True, False, False, False]
        self.assertIsNone(sample({"excluded.exe"}))
        user.GetClipboardData.assert_not_called()
