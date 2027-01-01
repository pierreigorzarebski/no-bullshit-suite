"""Repository layout and dependency locks must follow the installer catalog."""

import json
import unittest
from pathlib import Path

from delivery import catalog
from runtime import requirements

ROOT = Path(__file__).resolve().parent


class CollectionTests(unittest.TestCase):
    def test_shared_modules_stay_in_sync(self):
        for module, first, second in (
            *(
                ("kit.py", "download", other)
                for other in [
                    "reader",
                    "notes",
                    "board",
                    "translate",
                    "calendar",
                    "clipboard",
                    "focus",
                    "launcher",
                    "monitor",
                    "network",
                    "windows",
                    "defaults",
                    "install",
                    "uninstall",
                    "taskbar",
                ]
            ),
            *(
                (module, "cast", tool)
                for module in ("source.py", "frames.py", "screen.py", "display.py")
                for tool in ("remote", "nerdz")
            ),
            *((module, "cast", "remote") for module in ("lan.py", "pairing.py")),
            *(
                (module, "ocr", "translate")
                for module in ("screen.py", "recognize.py", "raster.py")
            ),
            ("raster.py", "ocr", "reader"),
            ("cards.py", "learn", "notes"),
            ("engine.py", "mpx-capture", "nerdz"),
            ("metrics.py", "monitor", "network"),
            ("foreground.py", "focus", "clipboard"),
            ("surfaces.py", "windows", "taskbar"),
            ("package_panel.py", "install", "uninstall"),
            ("packages_local.py", "install", "uninstall"),
            ("screen.py", "mpx-capture", "cast"),
            ("frames.py", "mpx-capture", "cast"),
            ("lan.py", "nerdz", "cast"),
            ("pairing.py", "nerdz", "cast"),
            ("lan.py", "nerdz", "transfer"),
            ("lan.py", "nerdz", "share"),
            ("pairing.py", "nerdz", "transfer"),
            ("symbols.py", "qr", "share"),
            ("drops.py", "player", "transfer"),
            ("engine.py", "mpx-capture", "convert"),
            ("drops.py", "player", "convert"),
            *(
                (module, "compress", other)
                for module in (
                    "engine.py",
                    "media.py",
                    "studio.py",
                    "drops.py",
                    "playback.py",
                )
                for other in ("cut", "audio")
            ),
            *(
                (module, "audio", "gif")
                for module in (
                    "engine.py",
                    "media.py",
                    "studio.py",
                    "drops.py",
                    "playback.py",
                )
            ),
            *(
                (module, "audio", tool)
                for module in ("engine.py", "media.py")
                for tool in ("dictate", "transcribe")
            ),
            ("drops.py", "audio", "transcribe"),
            ("recorder.py", "audio", "dictate"),
            ("speech.py", "transcribe", "dictate"),
            ("workspace.py", "transcribe", "dictate"),
            ("engine.py", "compress", "convert"),
            ("drops.py", "compress", "player"),
            ("playback.py", "compress", "player"),
        ):
            with self.subTest(module=module):
                a = ROOT / "apps" / ("nbs-" + first) / module
                b = ROOT / "apps" / ("nbs-" + second) / module
                self.assertEqual(
                    a.read_text(encoding="utf-8"), b.read_text(encoding="utf-8")
                )

    def test_app_folders(self):
        apps = catalog()
        self.assertEqual(
            {a.slug for a in apps},
            {p.name for p in (ROOT / "apps").glob("nbs-*") if p.is_dir()},
        )
        for app in apps:
            with self.subTest(app=app.name):
                folder = ROOT / "apps" / app.slug
                for file in (
                    "LICENSE",
                    "NOTICE",
                    "README.md",
                    "main.py",
                    "app.json",
                    "nbs.ico",
                ):
                    self.assertTrue((folder / file).is_file(), file)
                data = json.loads((folder / "app.json").read_text(encoding="utf-8"))
                for key in ("slug", "name", "version", "summary"):
                    self.assertEqual(data[key], getattr(app, key))
                self.assertIn(
                    app.url("exe"), (folder / "README.md").read_text(encoding="utf-8")
                )

    def test_pins_match_python_dependencies(self):
        for app in catalog():
            path = ROOT / "apps" / app.slug / "requirements.txt"
            pins = path.read_text().splitlines() if path.exists() else []
            self.assertCountEqual(
                pins, [line.split()[0] for line in requirements(app.slug)]
            )

    def test_release_matches_installer(self):
        meta = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
        for app in catalog():
            self.assertEqual(app.repository, meta["slug"])
            self.assertEqual(app.release, meta["version"])
