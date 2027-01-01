# NBS Search

Find files by name and text inside them. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.0/nbs-search.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.0/nbs-search.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.8.0)

![NBS Search on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-search`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Uses the standard library. No account is required.

```powershell
python main.py
```

Or run the downloadable archive with `python nbs-search.pyz`. You can inspect its files with `python -m zipfile -l nbs-search.pyz`.

## Find a file

Choose the starting folder. Type part of a filename, use a pattern such as `*.md`, or leave it empty to search by content. With both fields filled in, a file must match both. Press Enter to search and Escape to cancel. Results already displayed remain available. Double-click to reveal a match in Windows Explorer.

Use Ctrl+L for the folder field or Ctrl+F for the name filter. To start in a particular folder, run `python main.py --folder "C:\Projects"`.

## How it works

`scan.py` walks the chosen folder on a worker thread. It skips nested symlinks, Windows reparse points, offline files and inaccessible entries. There's no search index or background watcher.

`query.py` reads file contents only when a text filter is supplied. It searches for literal text in UTF-8 or BOM-marked UTF-16, displaying the first matching line. A small overlap preserves matches across chunk boundaries. Binary detection is heuristic. Compressed formats such as DOCX and PDF are searched by filename only in practice. Results stay in memory and display in pages of 250.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
