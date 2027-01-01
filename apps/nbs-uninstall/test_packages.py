import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from packages_local import apply_package, columns, exact, leftovers


class WinGet(unittest.TestCase):
    def test_tables(self):
        text = " / \nName           Id          Version   Available\n----------------------------------------------\nApp One        App.One     2.0       3.0\n音楽           App.Music   1         4\n"
        self.assertEqual(
            list(columns(text)),
            [["App One", "App.One", "2.0", "3.0"], ["音楽", "App.Music", "1", "4"]],
        )
        for package in ("App…", "--bad", "x & y", ""):
            with self.assertRaises(ValueError):
                exact(package)

    @patch("packages_local.executable", return_value="winget.exe")
    @patch("packages_local.subprocess.run")
    def test_only_exact_ids(self, run, _):
        run.return_value.returncode = 0
        apply_package("App.One", "upgrade")
        self.assertEqual(
            run.call_args.args[0],
            [
                "winget.exe",
                "upgrade",
                "--id",
                "App.One",
                "--exact",
                "--source",
                "winget",
                "--interactive",
            ],
        )

    def test_review_only(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "my-app"
            path.mkdir()
            (path / "keep").touch()
            (Path(temp) / "my-app-2").mkdir()
            self.assertEqual(leftovers("My App", "Apps.MyApp", [temp]), [str(path)])
            self.assertTrue((path / "keep").exists())
