# NBS Windows

Arrange selected windows on a connected display and save a layout to restore later.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-windows.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-windows.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Windows on Windows](preview.png)

Select one or more windows with Ctrl or Shift. Choose a work area and grid, rows or columns, then **Tile selection**. **Undo** requests the previous rectangles. Apps can reject moves or impose minimum sizes. **Displays** opens Windows display settings.

Saved layouts contain titles, process names and coordinates in plain text. Restore matches only unique exact titles and process names, adjusting for missing screens. Reopen documents first. Minimized windows are skipped.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-windows` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
