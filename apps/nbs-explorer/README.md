# NBS Explorer

Browse folders in tabs and manage files. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.5.0/nbs-explorer.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.5.0/nbs-explorer.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.5.0)

![NBS Explorer on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-explorer`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Uses the standard library. No account is required.

```powershell
python main.py
```

Or run the downloadable archive with `python nbs-explorer.pyz`. You can inspect its files with `python -m zipfile -l nbs-explorer.pyz`.

## Work in a folder

Open a folder with **Browse**, type a path or pass `--folder` on the command line. Each tab keeps its own location, history, filter and sort order. Double-click to enter a folder or open a file with its Windows association. Open only files you trust.

| Shortcut | Action |
| --- | --- |
| Ctrl+T / Ctrl+W | New tab / close tab |
| Alt+Left / Alt+Right / Alt+Up | Back / forward / parent |
| Ctrl+L / Ctrl+F | Address / filter in this folder |
| F5 | Refresh after external changes |
| Ctrl+Shift+N | New folder |
| F2 | Rename a selection |
| Delete | Review a request to recycle the selection |

Copy or move files and folders by choosing a destination. The app checks for existing destination names and prevents copying a folder inside itself. Multi-item operations can be partially completed if interrupted.

`operations.py` calls the Windows [IFileOperation interface](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-ifileoperation) for copies, moves and recycling. The app asks before removal and requests a Windows warning if permanent deletion is required. Cancel that prompt if you need recovery. Network shares and some drives may not support recycling.

## Optional suite integrations

In the [suite](../../README.md), **Search**, **Disk** and **Rename** open inside the same window. Search and Disk start in the active folder. Batch rename opens a preview of selected regular files. Switch back to Explorer and refresh after a rename.

When running Explorer on its own, `companions.py` verifies the three optional tools against `versions.py` before launch. The Python distribution only opens Python companions. The standalone Windows build looks for older per-tool installations. New Setup installations use the integrated suite. Standalone browsing works without them. To change the pinned versions in a fork, run `python tools/companions.py` from the suite root after updating its catalog.

This is an independent file manager. It leaves the Windows desktop, taskbar and default shell unchanged.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
