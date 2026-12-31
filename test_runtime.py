import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import runtime
from delivery import catalog


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.app = SimpleNamespace(slug="nbs-qr", name="QR")

    def test_requirements_are_pinned(self):
        data = json.loads(runtime.WHEELS.read_text(encoding="utf-8"))
        self.assertLessEqual(set(data["apps"]), {app.slug for app in catalog()})
        for app in data["apps"]:
            lines = runtime.requirements(app)
            self.assertTrue(lines)
            for line in lines:
                self.assertIn(" --hash=sha256:", line)
        self.assertEqual(runtime.requirements("nbs-backup"), [])

    def test_malformed_hash(self):
        source = self.root / "lock.json"
        source.write_text(
            json.dumps(
                {
                    "apps": {"nbs-qr": ["a"]},
                    "packages": {"a": {"version": "1.0", "sha256": ["no"]}},
                }
            )
        )
        with self.assertRaises(ValueError):
            runtime.requirements("nbs-qr", source)

    @patch("runtime.messagebox.askokcancel", return_value=False)
    @patch("runtime.compatible", return_value=False)
    @patch("runtime.install")
    def test_decline(self, install, check, ask):
        self.assertIsNone(runtime.choose(self.app, self.root))
        ask.assert_called_once()
        install.assert_not_called()

    @patch("runtime.messagebox.askokcancel")
    @patch("runtime.compatible", side_effect=[False, True])
    def test_reuse_private_runtime(self, check, ask):
        self.assertTrue(runtime.choose(self.app, self.root).is_relative_to(self.root))
        ask.assert_not_called()

    @patch("runtime.command")
    def test_hash_enforced_install(self, command):
        command.return_value.returncode = 0
        target = runtime.install(
            Path("python"), self.root, runtime.requirements("nbs-qr")
        )
        args = command.call_args.args
        self.assertEqual(args[0], target)
        for flag in (
            "--isolated",
            "--require-hashes",
            "--no-deps",
            "--only-binary=:all:",
        ):
            self.assertIn(flag, args)
