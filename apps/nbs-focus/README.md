# NBS Focus

Run a focus timer now or schedule a block for selected weekdays.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-focus.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-focus.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Focus on Windows](preview.png)

Set the length in minutes. Start now, or choose days and a start time and save the schedule. Blocks can cross midnight. Focus must remain open in NBS.

Optionally enter distracting process names such as `game.exe`, separated by commas. When a named app is foreground during a block, a reminder offers a five-minute break or immediate override. Press **Esc** in Focus or the reminder to end early. Apps remain open. No input lock, background service or system setting is involved.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-focus` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
