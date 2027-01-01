# NBS Notes

A notebook of ordinary Markdown files with search, backlinks and flashcard export.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-notes.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-notes.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

![NBS Notes on Windows](preview.png)

Choose a folder of `.md` files, then use **New note** or open one in the list. Save before switching. In **Preview**, follow `[[Note title]]` references. The backlink list shows which notes refer to the current one. Markdown preview covers a small subset of formatting.

Write one `question :: answer` per line and choose **Send to Learn**. Existing cards keep their review history. If another editor changes the file, use **Save copy** to keep both versions.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-notes` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
