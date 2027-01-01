# NBS Uninstall

Remove a reviewed WinGet package and inspect possible leftover folders.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-uninstall.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-uninstall.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Uninstall on Windows](preview.png)

List installed packages, optionally filtered by name or ID. Select one and **Review** its exact ID. Confirm removal only after checking the result. Complete the interactive uninstaller. **Windows apps** opens Settings for programs outside the `winget` source.

The folder report checks top-level names under `%APPDATA%`, `%LOCALAPPDATA%` and `%ProgramData%`. Matches can be unrelated, shared or contain documents. Nothing in the report is automatically removed. Export the report to keep a record. Requires [WinGet](https://learn.microsoft.com/en-us/windows/package-manager/winget/).

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-uninstall` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
