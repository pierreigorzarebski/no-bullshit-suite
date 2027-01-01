# NBS IP2IP Transfer

Send one file directly between two PCs on the same private network.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.0/nbs-transfer.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.0/nbs-transfer.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.8.0)

![NBS IP2IP Transfer on Windows](preview.png)

1. On the receiving PC choose a private IPv4 interface and a save folder. Select **Create invitation** and share the displayed address and port with the sender. The invitation expires after two minutes.
2. On the sending PC enter that address, then choose or drop one file. Select **Connect & send**.
3. Compare every group of the code in person or over another trusted channel. Cancel if they differ. Both people must approve the connection. The receiver separately reviews the name and exact byte count before accepting.
4. Keep both panels open until the receiver confirms the save. Use **Copy hash** to copy the SHA-256 digest. If confirmation fails, check with the recipient before resending.

The receiver stages the download in the chosen folder, checks the byte count and SHA-256 digest, then publishes under a free name. Existing files are preserved. Cancelling during transfer discards the partial file. Only accept files you trust. The integrity check cannot determine whether a file is safe to open.

Connections use direct TLS 1.3. Trust depends on both people comparing the pairing code. This tool keeps its own unencrypted private key under `%LOCALAPPDATA%\NBS\data\Transfer`. There is no relay, discovery service or automatic firewall change.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-transfer` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
