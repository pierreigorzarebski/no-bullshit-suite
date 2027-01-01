# NBS Launcher

Search suite tools and Windows shortcuts, calculate and convert units from one field.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-launcher.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-launcher.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Launcher on Windows](preview.png)

Start typing and press **Enter** to open a result or copy an answer. Only launch shortcuts you trust. **Find files** passes the query to NBS Search for review. The standalone app opens Windows Search instead.

Try `(25 + 5) * 3`, `2 ^ 10`, `20 C to F`, `1.5 GiB to MiB` or `2 mi to km`. Arithmetic uses bounded numeric operations. Supported conversions include length, mass, time, storage in bytes, volume in US gallons or litres, and temperature.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-launcher` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
