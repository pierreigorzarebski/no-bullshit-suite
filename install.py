"""A per-user Windows installation. The app data directory is never removed."""

import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import winreg
from dataclasses import dataclass
from pathlib import Path

from delivery import App, fetch, matches

UNINSTALL = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"


def start_folder():
    # The Programs folder can be redirected. Ask Windows instead of guessing its path.
    path = ctypes.create_unicode_buffer(32768)
    result = ctypes.windll.shell32.SHGetFolderPathW(None, 2, None, 0, path)
    if result:
        raise OSError("Windows could not locate the Start menu")
    return Path(path.value) / "No Bullshit Suite"


def shortcut(location, executable):
    """Pass paths as data, including any quotes and spaces in a Windows username."""
    script = """
    $ErrorActionPreference = 'Stop'
    $shell = New-Object -ComObject WScript.Shell
    $link = $shell.CreateShortcut($env:NBS_LINK)
    $link.TargetPath = $env:NBS_TARGET
    $link.WorkingDirectory = [IO.Path]::GetDirectoryName($env:NBS_TARGET)
    $link.Save()
    """
    powershell = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    subprocess.run(
        [powershell, "-NoProfile", "-NonInteractive", "-Command", script],
        env=dict(os.environ, NBS_LINK=str(location), NBS_TARGET=str(executable)),
        check=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
        timeout=30,
    )


@dataclass(frozen=True)
class WindowsInstall:
    base: Path
    programs: Path
    registry: str = UNINSTALL

    def exe(self, app: App):
        return self.base / "apps" / app.slug / f"{app.slug}.exe"

    def link(self, app):
        return self.programs / f"NBS {app.name}.lnk"

    def key(self, app):
        return self.registry + "\\NoBullshitSuite." + app.slug

    def present(self, app):
        return self.exe(app).is_file() or self.link(app).is_file()

    def installed_version(self, app):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.key(app)) as key:
                return winreg.QueryValueEx(key, "DisplayVersion")[0]
        except OSError:
            return None

    def register(self, app):
        # Keep a local copy of Setup. Deleting a download must not break removal.
        if getattr(sys, "frozen", False):
            manager = self.base / "setup" / "NBS-Setup.exe"
            manager.parent.mkdir(parents=True, exist_ok=True)
            source = Path(sys.executable)
            if source.resolve() != manager.resolve():
                with tempfile.TemporaryDirectory(dir=manager.parent) as temp:
                    copy = Path(temp) / "setup.exe"
                    shutil.copyfile(source, copy)
                    copy.replace(manager)
            command = [str(manager)]
        else:
            command = [
                sys.executable,
                str(Path(__file__).with_name("main.py").resolve()),
            ]
        values = {
            "DisplayName": f"NBS {app.name}",
            "DisplayVersion": app.version,
            "DisplayIcon": str(self.exe(app)),
            "InstallLocation": str(self.exe(app).parent),
            "Publisher": app.owner,
            "UninstallString": subprocess.list2cmdline(
                [*command, "--remove", app.slug]
            ),
        }
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, self.key(app)) as key:
            for field, value in values.items():
                winreg.SetValueEx(key, field, 0, winreg.REG_SZ, value)
            for field in ("NoModify", "NoRepair"):
                winreg.SetValueEx(key, field, 0, winreg.REG_DWORD, 1)

    def install(self, app):
        exe, link = self.exe(app), self.link(app)
        exe.parent.mkdir(parents=True, exist_ok=True)
        link.parent.mkdir(parents=True, exist_ok=True)
        # Back up only the two managed files during a repair or an upgrade.
        with tempfile.TemporaryDirectory(dir=exe.parent) as temp:
            save = Path(temp)
            before = {path: path.exists() for path in (exe, link)}
            for path, exists in before.items():
                if exists:
                    shutil.copyfile(path, save / path.name)
            try:
                fetch(app, "exe", exe)
                shortcut(link, exe)
                if not link.is_file() or not matches(exe, app.exe):
                    raise OSError("Installation verification failed")
                self.register(app)
            except Exception:
                for path, exists in before.items():
                    if exists:
                        shutil.copyfile(save / path.name, path)
                    else:
                        path.unlink(missing_ok=True)
                raise

    def remove(self, app):
        self.exe(app).unlink(missing_ok=True)
        self.link(app).unlink(missing_ok=True)
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, self.key(app))
        except FileNotFoundError:
            pass
        for directory in (self.exe(app).parent, self.programs):
            try:
                directory.rmdir()
            except OSError:
                pass  # Leave unrelated files and other apps alone.
