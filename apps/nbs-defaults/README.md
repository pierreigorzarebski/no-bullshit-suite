# NBS Defaults

Check default file handlers and startup folders, then open the relevant Windows controls.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-defaults.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-defaults.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Defaults on Windows](preview.png)

Enter an extension to see the registered handler. Use **Default apps** or **Startup apps** to change Windows preferences. Startup folders list shortcut and file entries only. Windows Settings covers other registered items.

Optionally add **Open in Notepad (NBS)** to the classic file context menu for this Windows account. Removing it here deletes only the matching NBS verb at `HKCU\Software\Classes\*\shell\NBS.OpenInNotepad`. Remove the verb before uninstalling NBS if you no longer want it. Modified entries are left alone.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-defaults` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
