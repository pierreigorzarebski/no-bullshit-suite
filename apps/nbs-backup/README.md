# NBS Backup

Schedule, verify and restore file snapshots. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-backup.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-backup.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

![NBS Backup on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-backup`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Uses the standard library. No account is required.

```powershell
python main.py
```

Or run the downloadable archive with `python nbs-backup.pyz`. You can inspect its files with `python -m zipfile -l nbs-backup.pyz`.

## Make a snapshot

Choose two existing, separate folders. Use another disk or an accessible UNC share for the destination. **Back up now** stores file contents in `NBS Backup/objects` and creates a timestamped JSON file under `snapshots`. Identical data shares an object. Leave all objects and indexes together.

**These backups are unencrypted.** Choose storage you trust and restrict access. Checksums detect damaged content, not deliberate changes to both content and the index. Keep a second independent copy. No retention rule deletes old data. Failed runs can leave unused objects.

**Refresh** reads the destination. **Verify** reads all files referenced by the selected index. **Restore copy** writes into a new folder under the parent you choose and rechecks every restored file before publishing the folder. Test a real restore before relying on any backup.

## Scope and scheduling

The app backs up ordinary file contents, modification times and empty directories. It does not create a consistent live volume image, copy permissions, preserve alternate streams or follow links. It stops on locked files, junctions and cloud placeholders. Close applications changing important files first.

**Schedule** asks Windows Task Scheduler for one daily task under your user while signed in. It uses the two folders shown at creation. A disconnected drive, sleeping PC or unavailable network can prevent a snapshot. Check the last result on the next launch. Remove the schedule in the app before moving, updating or uninstalling it. Recreate it to change paths or time. Configuration and the last scheduled result live in `%LOCALAPPDATA%\NBS\data\backup`.

`vault.py` implements snapshot, verify and restore without UI dependencies. Tests write only to temporary folders and stub Windows task creation.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
