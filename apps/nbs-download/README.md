# NBS Download

A persistent queue for HTTP and HTTPS files, with per-session bandwidth control.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-download.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-download.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Download on Windows](preview.png)

Paste a direct link, choose a new destination and press **Start queue**. Set a ceiling in KiB/s or use zero for unlimited speed. Pause before closing. Reopened queues wait for you.

Partial files are kept beside the destination. Resume depends on server support and a reliable validator. A changed or unsupported response can require restarting from zero. The queue keeps URLs and paths in plain text, including any query tokens. Remove sensitive entries when finished. Downloads never launch automatically.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-download` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
