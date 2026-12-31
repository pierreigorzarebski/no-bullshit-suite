# NBS Disk

Map storage and verify duplicate files. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.5.0/nbs-disk.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.5.0/nbs-disk.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.5.0)

![NBS Disk on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-disk`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Uses the standard library. No account is required.

```powershell
python main.py
```

Or run the downloadable archive with `python nbs-disk.pyz`. You can inspect its files with `python -m zipfile -l nbs-disk.pyz`.

## Inspect a folder

Choose **Scan folder** to read names and sizes. Click a segment or double-click a folder row to drill down, then choose **Up** to return. **Largest files** lists individual files across the whole scan. Double-click a file to reveal it in Windows Explorer.

Use **Check duplicates** to explicitly read non-empty files that share a size. Candidate groups are hashed with SHA-256, then compared byte for byte. An identical hash alone never establishes a match. **Repeated** counts the extra copies in each group. This app has no delete command.

## What the numbers mean

`inventory.py` counts logical sizes, which can differ from physical disk allocation because of compression, sparse files and filesystem metadata. Hard links with the same file ID are counted once. Empty directories are omitted. The scan skips nested reparse points, offline files and entries it cannot read. The duplicate check skips files whose identity, length or modification time changed after scanning. Results describe a point in time. Rescan after editing files.

Press Escape to cancel. A cancelled operation leaves the last completed results available. Nothing is indexed in the background. You can also start in a particular folder with `python main.py --folder "C:\Projects"`.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
