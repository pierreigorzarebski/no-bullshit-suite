"""Opt-in Windows integration check. Downloads and runs the pinned app releases.

Use a temporary profile, Programs directory and HKCU test key. Never point this
test at a personal Start menu or the Windows uninstall registry branch.
"""

import ast
import os
import subprocess
import sys
import tempfile
import uuid
import winreg
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from delivery import catalog, fetch, matches
from install import WindowsInstall
from tray import Tray


def check_shortcut(shortcut, target):
    script = """
    $shell = New-Object -ComObject WScript.Shell
    if ($shell.CreateShortcut($env:NBS_LINK).TargetPath -ne $env:NBS_TARGET) {exit 1}
    """
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        env=dict(os.environ, NBS_LINK=str(shortcut), NBS_TARGET=str(target)),
        check=True,
    )


def check_companions(base, install, apps, env):
    """Check that Explorer pins this release's companions and accepts their arguments."""
    explorer = next((app for app in apps if app.slug == "nbs-explorer"), None)
    if not explorer:
        return
    with zipfile.ZipFile(explorer.source(base)) as archive:
        tree = ast.parse(archive.read("versions.py"))
        pins = ast.literal_eval(
            next(node.value for node in tree.body if isinstance(node, ast.Assign))
        )
    sample = base / "Sample file.txt"
    sample.write_text("Test data", encoding="utf-8")
    for slug, pin in pins.items():
        app = next(a for a in apps if a.slug == slug)
        if any(pin[key] != getattr(app, key) for key in ("version", "pyz", "exe")):
            raise ValueError(f"Explorer pin mismatch for {slug}")
        args = ["--files", sample] if slug == "nbs-rename" else ["--folder", base]
        for cmd in ([install.exe(app)], [sys.executable, "-I", app.source(base)]):
            subprocess.run(
                [*cmd, *args, "--smoke-test"], env=env, cwd=base, check=True, timeout=40
            )
        print(f"Verified Explorer companion {slug}", flush=True)
    if sample.read_text(encoding="utf-8") != "Test data":
        raise ValueError("Opening a preview changed its input file")


def verify(profile):
    base = profile / "NBS"
    registry = "Software\\NBS-Test-" + uuid.uuid4().hex
    install = WindowsInstall(base, base / "Programs", registry)
    env = dict(os.environ, LOCALAPPDATA=str(profile), APPDATA=str(profile))
    apps = catalog()
    try:
        for app in apps:
            archive = fetch(app, "pyz", app.source(base))
            install.install(app)
            executable = install.exe(app)
            if not matches(executable, app.exe) or not matches(archive, app.pyz):
                raise ValueError(f"Bad release: {app.name}")
            check_shortcut(install.link(app), executable)
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, install.key(app)) as key:
                if winreg.QueryValueEx(key, "DisplayName")[0] != f"NBS {app.name}":
                    raise ValueError("Unexpected Windows display name")
            for command in ([sys.executable, "-I", archive], [executable]):
                subprocess.run(
                    [*command, "--smoke-test"],
                    env=env,
                    cwd=base,
                    check=True,
                    timeout=40,
                )
            print(
                f"Verified both launch paths and the shortcut for {app.name}",
                flush=True,
            )
        check_companions(base, install, apps, env)
        Tray([]).run(smoke=True)
        print("Created and removed the notification icon.")
    finally:
        for app in apps:
            install.remove(app)
            if install.present(app):
                raise OSError("Uninstall failed")
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, registry)
        except FileNotFoundError:
            pass


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        verify(Path(temp))
