# NBS Clipboard

Keep new text copies in memory for a limited time or save snippets of text.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-clipboard.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-clipboard.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

![NBS Clipboard on Windows](preview.png)

History starts off every time. Before enabling it, add sensitive process names to **Skip apps**, separated by commas. History watches for new clipboard generations, including while you use other tools. Copies marked private, large items, unknown owners and excluded processes are skipped. Exclusions cannot detect every secret. Turn history off before working with sensitive data.

Up to 50 entries expire after the chosen interval. **Stop and clear** or closing this panel empties history. Saved snippets remain in plain text on disk until deleted. Clearing history does not change Windows’ clipboard or its own history settings.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-clipboard` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
