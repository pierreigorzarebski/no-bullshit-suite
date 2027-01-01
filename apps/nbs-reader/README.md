# NBS Reader

Read a PDF, an EPUB in reading order, or a ZIP/CBZ of comic pages.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-reader.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-reader.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

![NBS Reader on Windows](preview.png)

Use **Page Up** and **Page Down** or jump from the reading list. Bookmark the current page. For EPUB, select text before pressing **Highlight**. For a PDF or comic, press **Highlight** and drag a rectangle.

The local reading record is keyed to the book’s content. Original documents stay unchanged. EPUB displays chapter text without page scripts, embedded widgets or publisher styling. Use unencrypted files.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-reader` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
