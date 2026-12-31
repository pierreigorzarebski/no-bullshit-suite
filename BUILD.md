# Build and review the suite

Everything needed to work on the suite and all 14 desktop applications lives in this checkout. Use Windows x64, Python 3.11+ with Tk and PowerShell. Run commands from the repository root.

## Run one app or all tests

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --only-binary=":all:" -r requirements.txt
python apps/nbs-screenshot/main.py
python tools/check.py
```

The root requirements cover the complete collection. For a single app, install only its own requirements file if present. Each folder under [apps](apps) is self-contained. Copy one folder out and run `python main.py` there to work on it independently. The root `main.py` is the release launcher and retrieves the catalog's pinned Python archives.

The test runner starts a separate Python process for each app. This keeps local imports like `desktop` independent. It runs unit tests and opens every main window in a temporary profile. Set `$env:NBS_TEST_OCR = "1"` for the optional test on a PC with English Windows OCR. Run `python apps/nbs-screenshot/tools/check_window.py` on a visible desktop for a pixel comparison of a complete scrolling window.

## Exercise media features

On an unlocked Windows desktop with FFmpeg available, run `python tools/check_media.py`. This opt-in test creates a moving pattern and silent PCM locally. It converts and decodes seven formats, opens a muted MP3 and MP4 queue and records its own temporary test window. Keep that window visible. It checks the replay duration, AAC stream and distinct frame count. It never opens a microphone or the default speaker mix. Live loopback quality depends on the output device and requires a separate manual check.

Set `NBS_FFMPEG` to an absolute executable path to choose your engine explicitly. [MPX Capture](apps/nbs-mpx-capture) and [Convert](apps/nbs-convert) share the same optional engine cache and wheel pins. The collection tests check that their copies of `engine.py` match. Keep the two copies of `drops.py` synchronized in Player and Convert as well.

## Build a release

```powershell
python -m pip install pyinstaller==6.22.2
python tools/package.py
```

The packager builds every app, refreshes the optional Explorer companion pins, builds Explorer and then builds Setup with the final catalog. It runs tests and opens the Windows executable and Python archive in a temporary profile. The output folder `dist/v<release>` contains Setup, one EXE and one PYZ per app, plus SHA256SUMS. Binaries are unsigned. Independent PyInstaller builds can differ at the byte level.

For development, build a single app with `python tools/build.py apps/nbs-text`. For changes to Disk, Search or Rename, rebuild the changed app, run `python tools/companions.py`, then build `apps/nbs-explorer`. When the app builds are ready, `python tools/package.py --stage-only` rebuilds Setup and checks all application hashes before staging. Build from a reviewed working tree. These commands update the checkout's catalog with **local** hashes. Keep a clean copy of the published catalog when checking public releases.

Each PYZ contains the app's top-level Python modules except `test_*.py`, plus LICENSE and NOTICE. Only put redistributable runtime modules there. Windows builds bundle dependencies and distribution metadata. The Python launcher uses [runtime.py](runtime.py) and [wheels.json](wheels.json). To change a dependency, review its Windows x64 and platform-independent wheels on PyPI, update the SHA-256 values and change the pinned requirements together. Private environments permit only hashed wheels and skip dependency resolution. Include every runtime dependency in the lock.

## Change the design

Edit [design](design), install `resvg-py==0.6.0` and run `python tools/assets.py . apps/nbs-learn` for the suite and an example app. Pass any additional app paths explicitly. Regenerate the installer icons after adding or removing app folders in the catalog. Review changes to shared `desktop.py` in each app deliberately and retest its UI.

## Publish from a fork

Set the owner, repository and release version in [catalog.json](catalog.json). Keep the release and root app.json versions in sync. Each app has its own version for caching, updates and compatibility. Update affected app versions, links and documentation before publishing. Use one immutable tag `v<release>` for the entire collection. Attach exactly the files listed by SHA256SUMS, plus SHA256SUMS itself, to that GitHub release. Keep older versioned assets available to existing launchers.

After reviewing the released code and catalog, run `python tools/verify.py` on Windows. This downloads and **executes** published packages. It checks hashes, creates real shortcuts in a temporary Programs folder, verifies their targets, exercises a temporary registry branch, starts the tray, checks Explorer's companion arguments and removes the test installations.
