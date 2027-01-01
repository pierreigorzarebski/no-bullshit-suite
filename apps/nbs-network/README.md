# NBS Network

Watch current throughput and request per-app usage from Windows.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-network.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-network.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Network on Windows](preview.png)

Live graphs combine all adapters. Choose 1, 7 or 30 days and press **Read usage** for the current internet profile. These figures come from [Windows attributed network usage](https://learn.microsoft.com/en-us/uwp/api/windows.networking.connectivity.connectionprofile.getattributednetworkusageasync). Availability depends on Windows, policy and the active profile. Windows can group or omit traffic, so totals may differ.

Use the buttons to open Windows connection controls. Changes are made there. NBS collects no packet contents or destination history.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-network` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
