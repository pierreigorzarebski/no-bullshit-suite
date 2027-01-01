# NBS Rename

Preview and undo a batch of file renames. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.1/nbs-rename.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.1/nbs-rename.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.8.1)

![NBS Rename on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-rename`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Uses the standard library. No account is required.

```powershell
python main.py
```

Or run the downloadable archive with `python nbs-rename.pyz`. You can inspect its files with `python -m zipfile -l nbs-rename.pyz`.

## Preview a rename

Start with a selection from [NBS Explorer](https://github.com/pierreigorzarebski/no-bullshit-suite/tree/main/apps/nbs-explorer) or run `python main.py --files "First draft.txt" "Second draft.txt"`. Opening a selection never changes file names.

1. Choose files from one folder. Numbering follows the displayed alphabetical order.
2. Enter a literal, case-sensitive replacement, prefix or suffix. The final extension stays intact.
3. Review both columns before you confirm. **Undo batch** restores the last successful batch while the window remains open.

`batch.py` separates planning from execution. It rejects invalid names, symlinks, conflicting destinations and paths that are already occupied, including case-only renames. Windows refuses an overwrite if another process creates the destination between the check and the move.

A batch is a series of filesystem operations. If a move fails, the tool attempts to reverse completed moves. A crash or another process modifying those files can prevent recovery. Undo checks the file identifier, size and modification time. Try the tool on copies before renaming important files.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
