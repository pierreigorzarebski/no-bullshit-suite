# NBS PDF

Organize, fill, compress and redact PDF pages. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-pdf.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-pdf.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.4.0)

![NBS PDF on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-pdf`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Install the pinned dependencies in a virtual environment. The packaged Windows app includes them.

```powershell
python -m pip install -r requirements.txt
python main.py
```

Or run the downloadable archive with `python nbs-pdf.pyz`. You can inspect its files with `python -m zipfile -l nbs-pdf.pyz`.

## Work on a copy

Add one or several PDFs. Select a row to move, rotate or remove it. **Save page** splits out that page. **Export PDF** writes the whole list in order. Choose a new filename. **Compress** tries stream compression and deduplication, or lower JPEG quality on marked exports. Size savings depend on the input.

**Fill text** places a printed answer at a click. Choose the point size first. **Redact** burns a black rectangle into the page. Rotate before marking, leave a margin around sensitive text and check the exported document before sharing. Undo applies to the selected page.

## What survives export

With any mark, the entire exported document is rendered at 144 dpi, marked and rebuilt from new images. This trades searchability, selectable text, interactive fields, links and accessibility tags for removal of the source objects. It doesn't find sensitive information on other pages or outside your rectangles. The original remains on disk.

Without marks, the app copies PDF pages with pypdf. It isn't a metadata scrubber. Bookmarks, form behavior and signatures may change or be lost. Use ordinary, unencrypted PDFs. Very large pages may exceed the renderer's memory guard. See `test_document.py` for the text, embedded image and file attachment checks.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
