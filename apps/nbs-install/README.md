# NBS Install

Search the WinGet community catalog and review updates from inside NBS.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-install.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-install.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

![NBS Install on Windows](preview.png)

Enter a name or ID, then **Search**. Use **Updates** with a blank query to check for upgrades. Select an entry, review the exact package and publisher, then confirm **Install** or **Update**. Finish prompts in the WinGet window. NBS never accepts license agreements on your behalf.

Requires Microsoft App Installer with the [WinGet CLI](https://learn.microsoft.com/en-us/windows/package-manager/winget/). Searches contact the configured `winget` source. WinGet’s output varies by version and locale. Unsupported or truncated IDs require Windows’ own controls. External packages have their own licenses and terms.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-install` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
