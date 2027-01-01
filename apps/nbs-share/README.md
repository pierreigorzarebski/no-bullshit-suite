# NBS Share

Give a phone or another computer temporary, read-only access to the files listed in the panel.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.7.0/nbs-share.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.7.0/nbs-share.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.7.0)

![NBS Share on Windows](preview.png)

1. Choose a folder. Review the list of visible files at the top level, up to 1,000. Subfolders, dotfiles, hidden and system files, symbolic links and Windows reparse points are excluded.
2. Select your LAN interface and a duration of 5, 15, 30 or 60 minutes. The loopback option works only on the current PC.
3. Select **Start sharing**. Scan the QR code on the same network or copy the link. A browser can list and download files. New files are excluded. Entries that have changed identity, size or modification time are refused on download.
4. **Stop sharing**, close the panel or wait for expiry to revoke the link. Returning to the suite library keeps the share active. Starting again creates a fresh link.

**Use only on a trusted network.** Anyone with the link can download the listed files. HTTP carries the link and file contents in clear text. Downloads already received remain on the receiving device. Keep files unchanged during sharing. For a private transfer between two PCs use [IP2IP Transfer](../nbs-transfer).

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-share` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
