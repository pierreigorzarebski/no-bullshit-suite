# NBS Remote

Guide someone on a private network while they keep control of their keyboard and mouse.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-remote.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-remote.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Remote on Windows](preview.png)

On the presenting PC, select a window, region or primary display. Check the preview and create an invitation. On the other PC, enter the address. Compare every group of the pairing code through an independent trusted channel. Approve on both PCs, then use **Start sharing** on the presenter.

Click the shared picture to point, or send a short hint. Pointers and hints disappear after a few seconds. The helper cannot type, click controls or run commands on the other PC. Use the presenter strip to pause or stop. Capture can include private material in the selected area. A viewer can save what they see. Keep session details private.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-remote` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
