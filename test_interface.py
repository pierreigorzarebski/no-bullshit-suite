"""Exercise the actual controls without opening a popup or installing an app."""

import ctypes
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import tray
from delivery import catalog
from library import Suite


class InterfaceTests(unittest.TestCase):
    def test_pins_and_search_priority(self):
        with tempfile.TemporaryDirectory() as temp, patch("library.BASE", Path(temp)):
            (Path(temp) / "pinned-tools.txt").write_text(
                "nbs-retired\n", encoding="utf-8"
            )
            window = Suite(local=True)
            self.assertFalse(window.pinned)
            window.pin("nbs-windows")
            self.assertEqual(window.results[0], "nbs-windows")
            window.destroy()
            window = Suite(local=True)
            self.addCleanup(window.destroy)
            window.group.set("Pinned")
            self.assertEqual(window.results, ["nbs-windows"])
            window.open("nbs-windows")
            window.pin_button.invoke()
            window.home()
            self.assertFalse(window.results)
            window.clear()
            for query, first in [
                ("text", "text"),
                ("calculator", "launcher"),
                ("epub", "reader"),
                ("video call", "nerdz"),
            ]:
                window.query.set(query)
                self.assertEqual(window.results[0], "nbs-" + first)

    def test_library_restores_the_same_view_and_detaches_shortcuts(self):
        window = Suite(local=True)
        self.addCleanup(window.destroy)
        window.update()
        window.query.set("scroll")
        self.assertEqual(window.results, ["nbs-screenshot"])
        window.clear()
        window.open("nbs-text")
        self.assertIsNotNone(window.active)
        text = window.active
        text.left.insert("1.0", "Work in progress")
        self.assertIs(text.winfo_toplevel(), window)
        text.left.mark_set("insert", "1.4")
        window.update()
        text.left.focus_set()
        window.update()
        self.assertFalse(text.left.bind_class("Text", "<Control-k>"))
        if window.focus_get() is text.left:
            text.left.event_generate("<Control-k>")
        else:
            window.home()  # A non-interactive CI session may have no focus.
        self.assertIsNone(window.active)
        window.open("nbs-timer")
        self.assertIsNot(window.active, text)
        window.open("nbs-text")
        self.assertIs(window.active, text)
        self.assertEqual(text.left.get("1.0", "end-1c"), "Work in progress")
        window.close_active()
        self.assertNotIn("nbs-text", window.views)
        self.assertIsNone(window.active)
        window.open("nbs-timer")
        window.close_active()

    def test_tool_labels_are_independent_of_suite_navigation(self):
        window = Suite(local=True)
        self.addCleanup(window.destroy)
        for slug in ("nbs-cast", "nbs-share"):
            with self.subTest(slug=slug):
                window.open(slug)
                window.active.heading.configure(text="Changed inside the panel")
                window.home()
                window.open(slug)
                self.assertEqual(
                    window.tool_heading.cget("text"), window.apps[slug].name
                )

    def test_recording_indicator_across_views(self):
        window = Suite(local=True)
        self.addCleanup(window.destroy)
        window.open("nbs-audio")
        audio = window.active
        audio.title("REC · NBS Audio")
        window.home()
        window.recordings["nbs-audio"].invoke()
        self.assertIs(window.active, audio)
        audio.title("NBS Audio")
        self.assertFalse(window.recordings)
        window.close_active()

    def test_explorer_opens_tools_inside_suite(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            window = Suite(local=True)
            self.addCleanup(window.destroy)
            window.companion(path, "nbs-search", ["--folder", path])
            self.assertIs(window.active, window.views["nbs-search"])
            self.assertIs(window.active.winfo_toplevel(), window)
            window.close_active()

    def test_busy_tool_can_veto_shutdown(self):
        window = Suite(local=True)
        self.addCleanup(window.destroy)
        window.open("nbs-text")
        window.active.request_close = lambda: None
        window.shutdown()
        self.assertTrue(window.active.winfo_exists())

    def test_installer_icon_coverage(self):
        from catalog_icons import ICONS

        self.assertEqual(set(ICONS), {a.slug for a in catalog()})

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
