# NBS Calendar

Keep a local agenda of events, tasks and reminders. Exchange one-off items with other calendars.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-calendar.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-calendar.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Calendar on Windows](preview.png)

Choose a day, enter a title and local time, and select a reminder. **Edit** loads a selected item into the form. Select a different date to move it. **Done / reopen** toggles completion. Keep Calendar open in NBS for reminders. Missed reminders are checked for up to a day.

Import and export `.ics` files. Named time zones and recurring events are skipped. Duplicate IDs leave the local copy intact. **CalDAV** imports from an HTTPS calendar collection. With a selection, you can instead publish that item as a new resource. The app uses Basic authentication over HTTPS for one request. It stores no account password and does no automatic reconciliation. Use an app password if your server requires one.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-calendar` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
