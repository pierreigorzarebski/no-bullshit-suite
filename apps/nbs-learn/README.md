# NBS Learn

Review flashcards with spaced repetition. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-learn.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-learn.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Learn on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-learn`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Uses the standard library. No account is required.

```powershell
python main.py
```

Or run the downloadable archive with `python nbs-learn.pyz`. You can inspect its files with `python -m zipfile -l nbs-learn.pyz`.

## Study a deck

1. Choose **New card**, give the deck a name and enter both sides. Double-click a row to edit it later.
2. Select a deck and choose **Review**. Recall the answer before pressing Space.
3. Pick a rating. The buttons show the wait until the next review. When no cards are due, choose **Refresh** to check again.

## How scheduling works

`cards.py` stores a local due time and interval per card. **Again** means ten minutes. **Hard**, **Good** and **Easy** multiply the previous interval by 1.25, 2.5 and 4, with floors of one, two and four days. Intervals round to whole days and cap at ten years. These are simple heuristics. The app has no background scheduler.

## Keep your data

The SQLite file lives in `%LOCALAPPDATA%\NBS\data\Learn\cards.db`. **Export all** creates UTF-8 CSV with the review intervals and local due times. Imports skip duplicate questions within a deck. One invalid row cancels the import.

```csv
deck,front,back
Geography,Capital of Peru?,Lima
French,An apple,Une pomme
```

Import only data you trust. Spreadsheet programs can interpret card text as formulas. Open the CSV with a text editor to inspect it.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
