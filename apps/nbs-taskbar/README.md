# NBS Taskbar

Try a second, lightweight bar for switching windows and opening pinned apps.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-taskbar.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-taskbar.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Taskbar on Windows](preview.png)

Choose a display and edge, then **Show bar**. Switch windows, open a pin, or press **NBS** to return to the suite. Only pin executables or shortcuts you trust. Pins store paths locally. Windows can restrict switching to a foreground window.

The bar is an overlay and can cover part of an app. Close it with **×**, return to **Hide bar**, or close the tool. Explorer, the Start menu and the Windows taskbar stay in place, even if the companion exits unexpectedly. No shell replacement is installed.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-taskbar` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
