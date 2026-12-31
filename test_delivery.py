"""Exercise the downloader offline and isolate all Windows installation state."""

import ctypes
import hashlib
import io
import json
import os
import tempfile
import unittest
import uuid
import winreg
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from delivery import App, catalog, fetch, matches
from hosted import load
from install import WindowsInstall, remove_running, shortcut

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
        with (
            patch("desktop.BASE", self.root),
            patch("hosted.runpy.run_path") as run,
            self.assertRaises(ValueError),
        ):
            load(APP, None)
        run.assert_not_called()


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / "A user's local folder"
        registry = "Software\\NBS-Test-" + uuid.uuid4().hex
        self.win = WindowsInstall(root, root / "Programs", registry)

        self.source = Path(temp.name) / "NBS-Setup.exe"
        self.source.write_bytes(DATA)

        def cleanup():
            self.win.remove()
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, registry)
            except FileNotFoundError:
                pass

        self.addCleanup(cleanup)

    def test_one_entry_for_the_entire_catalog(self):
        apps = catalog()
        self.win.install(self.source, apps)
        self.assertEqual(list(self.win.programs.iterdir()), [self.win.link])
        self.assertEqual(self.win.exe.read_bytes(), DATA)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.win.key) as key:
            self.assertEqual(
                winreg.QueryValueEx(key, "DisplayName")[0], "No Bullshit Suite"
            )
            self.assertEqual(
                winreg.QueryValueEx(key, "DisplayVersion")[0], apps[0].release
            )
            self.assertIn("--uninstall", winreg.QueryValueEx(key, "UninstallString")[0])
        personal = self.win.base / "data" / "keep.txt"
        personal.parent.mkdir()
        personal.write_text("personal")
        self.win.remove()
        self.assertFalse(self.win.exe.exists())
        self.assertFalse(self.win.link.exists())
        self.assertTrue(personal.is_file())
        with self.assertRaises(FileNotFoundError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.win.key)

    def test_migration_checks_ownership(self):
        self.win.programs.mkdir(parents=True)
        old = self.win.base / "apps" / APP.slug / "nbs-test.exe"
        old.parent.mkdir(parents=True)
        old.write_bytes(b"old")
        shortcut(self.win.programs / "NBS Test.lnk", old)
        custom = self.win.programs / "NBS Custom.lnk"
        shortcut(custom, self.source)
        name = self.win.key + "." + APP.slug
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, name) as key:
            winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, str(old.parent))
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, "NBS Test")
        self.win.install(
            self.source, [APP, replace(APP, name="Custom", slug="nbs-custom")]
        )
        self.assertCountEqual(self.win.programs.iterdir(), [self.win.link, custom])
        self.assertTrue(old.exists())
        with self.assertRaises(FileNotFoundError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, name)

    def test_short_profile_path_and_expanded_link_target(self):
        self.win.base.mkdir(parents=True)
        short = ctypes.create_unicode_buffer(32768)
        size = ctypes.windll.kernel32.GetShortPathNameW(
            str(self.win.base), short, len(short)
        )
        if not size or Path(short.value) == self.win.base.resolve():
            self.skipTest("Short file names unavailable on this volume")
        alias = WindowsInstall(Path(short.value), self.win.programs, self.win.registry)
        old = self.win.base.resolve() / "apps" / APP.slug / "nbs-test.exe"
        old.parent.mkdir(parents=True)
        old.write_bytes(b"old")
        self.win.programs.mkdir()
        link = self.win.programs / "NBS Test.lnk"
        shortcut(link, old)
        alias.migrate([APP])
        self.assertFalse(link.exists())
        self.assertTrue(old.exists())

    def test_uninstaller_uses_windows_modules_and_keeps_replacements(self):
        target = self.win.exe
        target.parent.mkdir(parents=True)
        target.write_bytes(b"old")
        with patch.dict(
            os.environ, PSModulePath=str(self.win.base / "foreign modules")
        ):
            child = remove_running(target)
            target.write_bytes(b"new")
            self.assertEqual(child.wait(timeout=15), 0)
            self.assertEqual(target.read_bytes(), b"new")
            self.assertEqual(remove_running(target).wait(timeout=15), 0)
            self.assertFalse(target.exists())

    def test_failed_upgrade_restores_previous_binary(self):
        exe = self.win.exe
        exe.parent.mkdir(parents=True)
        exe.write_bytes(b"old")
        with patch("install.shortcut", side_effect=OSError), self.assertRaises(OSError):
            self.win.install(self.source, [APP])
        self.assertEqual(exe.read_bytes(), b"old")
        self.assertFalse(self.win.link.exists())
