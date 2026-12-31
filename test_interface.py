"""Exercise the actual controls without opening a popup or installing an app."""

import ctypes
import time
import unittest
from unittest.mock import patch

import tray
from delivery import catalog
from main import Setup


class InterfaceTests(unittest.TestCase):
    def test_existing_apps_require_explicit_selection(self):
        with patch("install.WindowsInstall") as factory:
            installer = factory.return_value
            installer.present.side_effect = lambda app: app.slug == "nbs-rename"
            installer.installed_version.return_value = "0.1.0"
            window = Setup()
            self.addCleanup(window.destroy)
            window.update()
            for app, var in window.choices.items():
                self.assertEqual(var.get(), app.slug != "nbs-rename")
            window.select(False)
            self.assertTrue(window.count["text"].startswith("0 of"))
            window.select(True)
            self.assertTrue(all(v.get() for v in window.choices.values()))

    def test_installer_icon_coverage(self):
        from catalog_icons import ICONS

        self.assertEqual(set(ICONS), {a.slug for a in catalog()})

    def test_select_one(self):
        with patch("install.WindowsInstall") as factory:
            installation = factory.return_value
            installation.present.return_value = False
            window = Setup()
            self.addCleanup(window.destroy)
            window.update()
            chosen = window.apps[-1]
            for app, check in window.choices.items():
                check.set(app == chosen)
            window.apply.invoke()
            deadline = time.monotonic() + 4
            while window.working and time.monotonic() < deadline:
                window.update()
                time.sleep(0.01)
            self.assertFalse(window.working)
            installation.install.assert_called_once_with(chosen)
            self.assertIn("Installed", window.status.get())

    def test_notification_menu(self):
        names = [f"NBS {a.name}" for a in catalog()]
        clicked = []
        actions = [(name, lambda choice=name: clicked.append(choice)) for name in names]
        icon = tray.Tray(actions)
        self.addCleanup(tray.destroy_icon, icon.data.icon)
        self.addCleanup(tray.destroy_window, icon.window)

        def select_last(menu, *_):
            text = ctypes.create_unicode_buffer(256)
            for i, expected in enumerate(names):
                tray.user.GetMenuStringW(ctypes.c_void_p(menu), i, text, 256, 0x400)
                self.assertEqual(text.value, expected)
            return len(names)

        with patch("tray.track", side_effect=select_last), patch("tray.foreground"):
            icon.menu()
        self.assertEqual(clicked, [names[-1]])
