# NBS Text

Clean, sort and compare text locally. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-text.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-text.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.4.0)

![NBS Text on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-text`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Uses the standard library. No account is required.

```powershell
python main.py
```

Or run the downloadable archive with `python nbs-text.pyz`. You can inspect its files with `python -m zipfile -l nbs-text.pyz`.

## Work with text

Paste into **Input**, choose a transformation and press **Ctrl+Enter**. The result appears on the right. Both panes are editable and support Ctrl+Z. Use **Swap** to chain operations, or paste a second version into **Result** and choose **Compare** for a unified diff.

- Remove duplicates in first-seen order, sort lines, trim whitespace, dedent or change case.
- Format JSON with two-space indentation. Duplicate keys and invalid numeric constants are rejected. The formatter uses Python's JSON number handling, which can round floating-point values.
- Copy a result or diff to the clipboard. The app creates no history files. Unsaved text disappears when you close the window.

`transform.py` contains the pure operations. Line tools normalize line endings to LF and preserve a trailing newline when output remains. This scratchpad is intended for ordinary pasted snippets. Very large comparisons can temporarily block the interface.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
