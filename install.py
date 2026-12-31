"""A per-user Windows installation. The app data directory is never removed."""

import ctypes
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import winreg
from dataclasses import dataclass
from pathlib import Path

from delivery import matches

SHELL = (
    Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
)
UNINSTALL = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"


def shell_environment(**values):
    # A caller using another PowerShell version can shadow the Windows modules
    # needed by WScript and Get-FileHash. Scope the fix to our child process.
    return dict(os.environ, PSMODULEPATH=str(SHELL.parent / "Modules"), **values)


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
    subprocess.run(
        [SHELL, "-NoProfile", "-NonInteractive", "-Command", script],
        env=shell_environment(NBS_LINK=str(location), NBS_TARGET=str(executable)),
        check=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
        timeout=30,
    )


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def remove_running(path):
    """The one-file bootloader can outlive Python. Never delete a replacement."""
    script = """
    $ErrorActionPreference = 'Stop'
    for ($i = 0; $i -lt 100; $i++) {
        Start-Sleep -Milliseconds 300
        try {
            if ((Get-FileHash -LiteralPath $env:NBS_TARGET).Hash -ne $env:NBS_HASH) { exit }
            Remove-Item -LiteralPath $env:NBS_TARGET
            exit
        } catch [System.IO.IOException] { continue }
          catch [System.UnauthorizedAccessException] { continue }
    }
    """
    return subprocess.Popen(
        [SHELL, "-NoProfile", "-NonInteractive", "-Command", script],
        env=shell_environment(NBS_TARGET=str(path), NBS_HASH=digest(path)),
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


@dataclass(frozen=True)
class WindowsInstall:
    base: Path
    programs: Path
    registry: str = UNINSTALL

    @property
    def exe(self):
        return self.base / "suite" / "NBS.exe"

    @property
    def link(self):
        return self.programs / "NBS - No Bullshit Suite.lnk"

    @property
    def key(self):
        return self.registry + "\\NoBullshitSuite"

    def register(self, app):
        values = {
            "DisplayName": "No Bullshit Suite",
            "DisplayVersion": app.release,
            "DisplayIcon": str(self.exe),
            "InstallLocation": str(self.exe.parent),
            "Publisher": app.owner,
            "UninstallString": subprocess.list2cmdline([str(self.exe), "--uninstall"]),
        }
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, self.key) as key:
            for field, value in values.items():
                winreg.SetValueEx(key, field, 0, winreg.REG_SZ, value)
            for field in ("NoModify", "NoRepair"):
                winreg.SetValueEx(key, field, 0, winreg.REG_DWORD, 1)

    def install(self, source, apps):
        exe, link = self.exe, self.link
        exe.parent.mkdir(parents=True, exist_ok=True)
        link.parent.mkdir(parents=True, exist_ok=True)
        expected = digest(source)
        with tempfile.TemporaryDirectory(dir=exe.parent) as temp:
            save = Path(temp)
            before = {path: path.exists() for path in (exe, link)}
            for path, exists in before.items():
                if exists:
                    shutil.copyfile(path, save / path.name)
            changed = []
            try:
                if not matches(exe, expected):
                    staged = save / "incoming.exe"
                    shutil.copyfile(source, staged)
                    if not matches(staged, expected):
                        raise OSError("Suite copy failed verification")
                    staged.replace(exe)
                    changed.append(exe)
                changed.append(link)
                shortcut(link, exe)
                if not link.is_file():
                    raise OSError("Windows could not create the Start menu shortcut")
                self.register(apps[0])
            except Exception:
                for path in changed:
                    if before[path]:
                        shutil.copyfile(save / path.name, path)
                    else:
                        path.unlink(missing_ok=True)
                raise
        self.migrate(apps)

    def migrate(self, apps):
        """Retire only known old registrations. Scheduled tasks may still use the old EXEs."""
        links = {}
        for app in apps:
            path = self.base / "apps" / app.slug / (app.slug + ".exe")
            link = self.programs / f"NBS {app.name}.lnk"
            if link.is_file():
                # WScript may expand an 8.3 profile component (e.g. RUNNER~1).
                # Accept the installation path and its canonical spelling only.
                links[str(link)] = [str(path), str(path.resolve())]
            name = self.key + "." + app.slug
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, name) as key:
                    location = Path(winreg.QueryValueEx(key, "InstallLocation")[0])
                    title = winreg.QueryValueEx(key, "DisplayName")[0]
                if (
                    location.resolve() == path.parent.resolve()
                    and title == f"NBS {app.name}"
                ):
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, name)
            except FileNotFoundError:
                pass
        if links:
            script = """
            $ErrorActionPreference = 'Stop'
            $shell = New-Object -ComObject WScript.Shell
            $links = ConvertFrom-Json -InputObject $env:NBS_LINKS
            foreach ($item in $links.PSObject.Properties) {
                if ($item.Value -contains $shell.CreateShortcut($item.Name).TargetPath) {
                    Remove-Item -LiteralPath $item.Name
                }
            }
            """
            subprocess.run(
                [SHELL, "-NoProfile", "-NonInteractive", "-Command", script],
                env=shell_environment(NBS_LINKS=json.dumps(links)),
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=30,
            )

    def remove(self):
        if self.exe.resolve() == Path(sys.executable).resolve():
            remove_running(self.exe)
        else:
            self.exe.unlink(missing_ok=True)
        self.link.unlink(missing_ok=True)
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, self.key)
        except FileNotFoundError:
            pass
        for directory in (self.exe.parent, self.programs):
            try:
                directory.rmdir()
            except OSError:
                pass  # Leave unrelated files and user data alone.
