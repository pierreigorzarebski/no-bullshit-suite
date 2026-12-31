"""Opt-in Windows integration check. Downloads and runs the pinned app releases.

Use a temporary profile, Programs directory and HKCU test key. Never point this
test at a personal Start menu or the Windows uninstall registry branch.
"""

import argparse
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
    $target = $shell.CreateShortcut($env:NBS_LINK).TargetPath
    if ($target -notin @($env:NBS_TARGET,$env:NBS_FULL_TARGET)) {exit 1}
    """
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        env=dict(
            os.environ,
            NBS_LINK=str(shortcut),
            NBS_TARGET=str(target),
            NBS_FULL_TARGET=str(target.resolve()),
        ),
        check=True,
    )


def check_companions(base, apps, env):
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
        for cmd in ([standalone(base, app)], [sys.executable, "-I", app.source(base)]):
            subprocess.run(
                [*cmd, *args, "--smoke-test"], env=env, cwd=base, check=True, timeout=40
            )
        print(f"Verified Explorer companion {slug}", flush=True)
    if sample.read_text(encoding="utf-8") != "Test data":
        raise ValueError("Opening a preview changed its input file")


def standalone(base, app):
    return base / "standalone" / (app.slug + ".exe")


def check_suite(install, setup, apps, env):
    install.install(setup, apps)
    if list(install.programs.iterdir()) != [install.link]:
        raise ValueError("Expected one Start menu item")
    check_shortcut(install.link, install.exe)
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, install.key) as key:
        if winreg.QueryValueEx(key, "DisplayName")[0] != "No Bullshit Suite":
            raise ValueError("Unexpected Windows display name")
    subprocess.run(
        [install.exe, "--check-host"], check=True, env=env, cwd=install.base, timeout=60
    )
    print(f"Verified one shortcut and {len(apps)} embedded tools", flush=True)


def verify(profile, setup=None, suite_only=False):
    base = profile / "NBS"
    registry = "Software\\NBS-Test-" + uuid.uuid4().hex
    install = WindowsInstall(base, base / "Programs", registry)
    env = dict(os.environ, LOCALAPPDATA=str(profile), APPDATA=str(profile))
    apps = catalog()
    try:
        if setup:
            check_suite(install, setup, apps, env)
        if suite_only:
            return
        for app in apps:
            archive = fetch(app, "pyz", app.source(base))
            executable = fetch(app, "exe", standalone(base, app))
            if not matches(executable, app.exe) or not matches(archive, app.pyz):
                raise ValueError(f"Bad release: {app.name}")
            for command in ([sys.executable, "-I", archive], [executable]):
                subprocess.run(
                    [*command, "--smoke-test"],
                    env=env,
                    cwd=base,
                    check=True,
                    timeout=40,
                )
            print(
                f"Verified standalone EXE and PYZ for {app.name}",
                flush=True,
            )
        subprocess.run(
            [sys.executable, ROOT / "main.py", "--check-host"],
            check=True,
            env=env,
            cwd=base,
            timeout=90,
        )
        print("Verified the in-process Python library from downloaded archives.")
        check_companions(base, apps, env)
        Tray([]).run(smoke=True)
        print("Created and removed the notification icon.")
    finally:
        if setup:
            install.remove()
            if install.exe.exists() or install.link.exists():
                raise OSError("Uninstall failed")
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, registry)
        except FileNotFoundError:
            pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup", type=Path, help="Local copy of NBS-Setup.exe")
    parser.add_argument("--sha256", help="Expected digest for the supplied copy")
    parser.add_argument(
        "--suite-only", action="store_true", help="Skip standalone downloads and checks"
    )
    args = parser.parse_args()
    if args.suite_only and not args.setup:
        parser.error("--suite-only requires --setup")
    if args.setup and not matches(args.setup, (args.sha256 or "").lower()):
        parser.error("Provide a matching --sha256 for Setup")
    with tempfile.TemporaryDirectory() as temp:
        verify(Path(temp), args.setup, args.suite_only)
