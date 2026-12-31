"""Exercise the downloader offline and isolate all Windows installation state."""

import hashlib
import io
import json
import tempfile
import unittest
import uuid
import winreg
from pathlib import Path
from unittest.mock import patch

from delivery import App, catalog, fetch, launch_python, matches
from install import WindowsInstall

DATA = b"example release"
SHA = hashlib.sha256(DATA).hexdigest()
APP = App("owner", "nbs-test", "Test", "1.2.3", "Test tool", SHA, SHA, "suite", "4.5.6")


class Response(io.BytesIO):
    def geturl(self):
        return "https://github.com/"


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.target = APP.source(self.root)

    def test_release_urls(self):
        for app in catalog():
            for kind in ("exe", "pyz"):
                self.assertEqual(
                    app.url(kind),
                    f"https://github.com/{app.owner}/{app.repository}/releases/download/v{app.release}/{app.slug}.{kind}",
                )
        self.assertIn("/suite/releases/download/v4.5.6/nbs-test.exe", APP.url("exe"))
        with self.assertRaises(ValueError):
            APP.url("../other")

    def test_host_is_not_a_free_form_url(self):
        with self.assertRaises(ValueError):
            App(**vars(APP) | {"repository": "https://example.org"})

    def test_invalid_repo_and_duplicate_name(self):
        with self.assertRaises(ValueError):
            App(**vars(APP) | {"slug": "../bad"})
        with self.assertRaises(ValueError):
            App(**vars(APP) | {"pyz": "bad"})
        data = vars(APP).copy()
        common = {k: data.pop(k) for k in ("owner", "repository", "release")}
        path = self.root / "catalog.json"
        path.write_text(json.dumps({**common, "apps": [data, data]}))
        with self.assertRaises(ValueError):
            catalog(path)

    def test_verified_cache_works_offline(self):
        with patch("delivery.urlopen", return_value=Response(DATA)) as get:
            fetch(APP, "pyz", self.target)
            fetch(APP, "pyz", self.target)
            self.assertEqual(get.call_count, 1)
        self.assertTrue(matches(self.target, SHA))

    def test_bad_release_preserves_previous_file(self):
        self.target.parent.mkdir(parents=True)
        self.target.write_bytes(b"previous")
        with (
            patch("delivery.urlopen", return_value=Response(b"different")),
            self.assertRaises(ValueError),
        ):
            fetch(APP, "pyz", self.target)
        self.assertEqual(self.target.read_bytes(), b"previous")
        self.assertEqual(list(self.target.parent.iterdir()), [self.target])

    def test_size_cap(self):
        with (
            patch("delivery.LIMIT", 1),
            patch("delivery.urlopen", return_value=Response(DATA)),
            self.assertRaises(ValueError),
        ):
            fetch(APP, "pyz", self.target)
        self.assertFalse(self.target.exists())

    def test_modified_cache_cannot_launch(self):
        self.target.parent.mkdir(parents=True)
        self.target.write_bytes(b"modified")
        with patch("delivery.subprocess.Popen") as spawn, self.assertRaises(ValueError):
            launch_python(APP, self.root)
        spawn.assert_not_called()


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / "A user's local folder"
        registry = "Software\\NBS-Test-" + uuid.uuid4().hex
        self.win = WindowsInstall(root, root / "Programs", registry)

        def cleanup():
            self.win.remove(APP)
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, registry)
            except FileNotFoundError:
                pass

        self.addCleanup(cleanup)

    def test_shortcut_registration_and_removal(self):
        self.assertIsNone(self.win.installed_version(APP))
        with patch("delivery.urlopen", return_value=Response(DATA)):
            self.win.install(APP)
        self.assertEqual(self.win.installed_version(APP), APP.version)
        self.assertTrue(self.win.link(APP).is_file())
        self.assertEqual(self.win.link(APP).name, "NBS Test.lnk")
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.win.key(APP)) as key:
            self.assertEqual(winreg.QueryValueEx(key, "DisplayName")[0], "NBS Test")
            self.assertIn(
                "--remove nbs-test", winreg.QueryValueEx(key, "UninstallString")[0]
            )
        personal = self.win.base / "data" / "keep.txt"
        personal.parent.mkdir()
        personal.write_text("personal")
        self.win.remove(APP)
        self.assertFalse(self.win.present(APP))
        self.assertTrue(personal.is_file())
        with self.assertRaises(FileNotFoundError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.win.key(APP))

    def test_failed_upgrade_restores_previous_binary(self):
        exe = self.win.exe(APP)
        exe.parent.mkdir(parents=True)
        exe.write_bytes(b"old")
        with (
            patch("delivery.urlopen", return_value=Response(DATA)),
            patch("install.shortcut", side_effect=OSError),
            self.assertRaises(OSError),
        ):
            self.win.install(APP)
        self.assertEqual(exe.read_bytes(), b"old")
        self.assertFalse(self.win.link(APP).exists())
