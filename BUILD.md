# Build and review

The apps target Windows x64 with Python 3.11 or newer and Tk. Run from a checkout with `python main.py`. No packaging tools are needed to run a Python app.

## Reproduce the packaging process

Keep the suite and app repositories side by side. From the suite root in PowerShell, with a Python virtual environment active, run the following.

```powershell
python -m pip install pyinstaller==6.22.2
python -m unittest discover -v
python tools/build.py ../nbs-learn
```

This runs the app tests, builds the standalone executable, creates an inspectable Python archive, launches each in a temporary profile and writes `SHA256SUMS`. Outputs are in `dist/<repo>/`. The catalog in the working tree is updated with local hashes. PyInstaller rebuilds can differ at the byte level. Keep the published catalog when testing public downloads.

Before publishing, check the top-level Python files. The archive includes all of them except `test_*.py`, plus LICENSE and NOTICE. Only put redistributable runtime modules there. Review every staged file and build from a clean checkout.

### Verify published apps

After reviewing the pinned catalog, run `python tools/verify.py` on Windows. This downloads and **executes** the published files. It checks the Python archives and executables, creates real shortcuts in a temporary Programs folder, checks their targets, exercises a temporary registry branch and removes the test installations. The regular unit tests use no public downloads.

### Keep Explorer and the installer in sync

1. Build Search, Disk and Rename before Explorer. Each successful app build writes its hashes into the working catalog.
2. With Explorer in the sibling `nbs-explorer` folder, run `python tools/companions.py`. Check the generated `versions.py` before committing and building Explorer. This lets the app reject a mismatched companion without contacting a server.
3. If the set of apps changed, add their SVGs under `design/icons` and run `python tools/assets.py .` to regenerate the installer icons.
4. After the apps are published, run `python tools/verify.py` to check the pinned versions and launch both formats with the arguments used by Explorer.

## Change the design

Edit the [design sources](design) and run the asset compiler. The SVG renderer is needed only for changes to the artwork or palette.

```powershell
python -m pip install resvg-py==0.6.0
python tools/assets.py . ../nbs-learn
```

If you change `desktop.py`, merge the changes into each app deliberately and rerun its tests. Keep app-specific changes in the app repository. No GitHub permissions or network access are needed for the compiler.

## Publish from a fork

Change the owner in `catalog.json` and use your own repository names and release tags. For each tested app, publish its EXE, PYZ and SHA256SUMS at `v<version>` in that app's repository. Verify the assets against the catalog and commit the reviewed catalog. Build the installer last with `python tools/build.py .` and publish `NBS-Setup.exe` and its SHA256SUMS in the suite repository. Keep older versioned assets available to existing launchers. Never silently replace an asset under an existing version.
