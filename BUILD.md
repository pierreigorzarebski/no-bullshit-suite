# Build and review the suite

Everything needed to work on the suite and all 44 desktop tools lives in this checkout. Use Windows x64, Python 3.11+ with Tk and PowerShell. Run commands from the repository root.

## Run one app or all tests

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py --local
python apps/nbs-screenshot/main.py
python tools/check.py
```

The root requirements cover the complete collection. For a single app, install only its own requirements file if present. Each folder under [apps](apps) is self-contained. Copy one folder out and run `python main.py` there to work on it independently. Use `python main.py --local` for the integrated editor and local tools. Without `--local` the launcher retrieves the catalog's pinned Python archives. `python main.py --check-host` verifies every cached archive and opens each view in the same Tk window. Run `python main.py --fetch` first for that check.

The test run includes [the local networking check](tools/check_lan.py). Run it independently with `python tools/check_lan.py`. It opens two disposable profiles inside the same suite, pairs over loopback, exchanges messages, verifies an approved file, requests the shared download and sends synthetic audio and images through Nerdz, Cast and Remote. It also checks the helper’s hint, pause and immediate disconnect. It does not exercise a physical network or firewall rules.

[Panel checks](tools/check_panels.py) use disposable profiles for Launcher → Search, Notes → Learn, Board undo, PDF annotations, tasks, snippets and focus overrides. Package review uses sample results and the companion bar closes before the test exits. To run these checks alone, use `python tools/check_panels.py`.

On an interactive Windows desktop, run [`python tools/check_cast.py`](tools/check_cast.py) for the optional native capture check. It uses its own small test window and two temporary identities. It tests the local preview, the received picture, pause and resume, stop controls while minimized and automatic disconnection on window close.

## How a tool fits into the suite

[The library](library.py) owns the only Tk root, the search filter and the open sessions. [The host](hosted.py) substitutes a frame for the standalone window during import. Its adapter routes keyboard shortcuts and Explorer drops to the visible tool. Closing a tool runs its own close handler so an active job can veto shutdown. Standalone windows still use their folder’s copy of `desktop.py`.

To add a tool, put an importable class named after its catalog entry in `main.py`, use the shared Window API and start the event loop only inside the main guard. Import local modules at module scope. Their short names are available during import, then released to avoid collisions between forks. Add the slug to the relevant category in `library.py`, then build the app and regenerate icons. For new native libraries check both the standalone executable and Setup. The packager scans tool imports and adds the verified archives as data.

The test runner opens the integrated views from local sources and starts a separate Python process for each standalone app. This keeps local imports like `desktop` independent. It runs unit tests and opens every main window in a temporary profile. Set `$env:NBS_TEST_OCR = "1"` for the optional test on a PC with English Windows OCR. Run `python apps/nbs-screenshot/tools/check_window.py` on a visible desktop for a pixel comparison of a complete scrolling window.

## Exercise media features

On an unlocked Windows desktop with FFmpeg available, run `python tools/check_media.py`. This opt-in test creates a moving pattern and silent PCM locally. It converts and decodes seven formats, opens a muted MP3 and MP4 queue and records its own temporary test window. Keep that window visible. It checks the replay duration, AAC stream and distinct frame count. It never opens a microphone or the default speaker mix. Live loopback quality depends on the output device and requires a separate manual check.

Run `python tools/check_editing.py` for a generated video, a silent vertical clip and a recording made of noise and silence. This test opens the tray and three hosted tools, switches views during encoding and checks the measured copy, crop, joined tracks and silence trimming.

Set `NBS_FFMPEG` to an absolute executable path to choose your engine explicitly. MPX Capture and the media editors share the same optional engine cache and wheel pins. The collection tests check that their copies of `engine.py` match. The tests also compare the shared editor, file-drop and playback modules across the relevant app folders.

## Exercise speech and animation

Set `NBS_WHISPER` and `NBS_WHISPER_MODEL` to trusted absolute paths to a compatible whisper-cli.exe and GGML model. An existing speech cache contains both files under `%LOCALAPPDATA%\NBS\engines\whisper-b5907-base`. Use the same FFmpeg setup as above.

Run `python tools/check_speech.py` on Windows with an English System.Speech voice installed. It generates a test pattern and spoken fixture locally, verifies GIF and WebP frames, exports edited TXT, SRT and WebVTT, then feeds the fixture through a simulated microphone. It checks that switching views stops the take and cancellation preserves the draft. The test makes no downloads and opens no real input device.

The two speech folders share identical `speech.py` and `workspace.py` modules. Keep the model revision, archive hashes, runtime file list and documented download size in sync. The optional CLI and model stay outside the release assets.

## Build a release

```powershell
python -m pip install pyinstaller==6.22.2
python tools/package.py
```

The packager builds every app, refreshes the optional Explorer companion pins, builds Explorer and then builds Setup with the final catalog, Python archives and runtime packages. Setup installs one NBS executable, shortcut and uninstall entry. It runs tests and opens the Windows executable and Python archive in a temporary profile. The output folder `dist/v<release>` contains Setup, one EXE and one PYZ per app, plus SHA256SUMS. Binaries are unsigned. Independent PyInstaller builds can differ at the byte level.

For development, build a single app with `python tools/build.py apps/nbs-text`. For changes to Disk, Search or Rename, rebuild the changed app, run `python tools/companions.py`, then build `apps/nbs-explorer`. When the app builds are ready, `python tools/package.py --stage-only` rebuilds Setup and checks all application hashes before staging. Build from a reviewed working tree. These commands update the checkout's catalog with **local** hashes. Keep a clean copy of the published catalog when checking public releases.

Each PYZ contains the app's top-level Python modules except `test_*.py`, plus LICENSE and NOTICE. Only put redistributable runtime modules there. Windows builds bundle dependencies and distribution metadata. The Python launcher uses [runtime.py](runtime.py) and [wheels.json](wheels.json). To change a dependency, review its Windows x64 and platform-independent wheels on PyPI, update the SHA-256 values and change the pinned requirements together. Private environments permit only hashed wheels and skip dependency resolution. Include every runtime dependency in the lock.

## Shared network code

Keep the copies of `pairing.py` in sync across Nerdz, Transfer, Cast and Remote. The [pairing worker](apps/nbs-nerdz/pairing.py) owns the socket. Tk reads queued events and supplies the user's decisions. It exchanges public certificates, uses TLS 1.3 with exact peer certificate checks, then waits for both people to compare and approve the displayed code. The four apps use different protocol names and different identity files. Share has a separate [HTTP server](apps/nbs-share/sharing.py) for browser downloads. All five apps share `lan.py`. The [collection tests](test_collection.py) check for drift.

Cast shares the selection overlay and GDI capture buffer with MPX Capture. [Window capture](apps/nbs-cast/source.py) calls PrintWindow on the worker thread and checks the handle, owning process, thread and size before and after each frame. The [stream](apps/nbs-cast/stream.py) allows one outstanding picture and replaces stale frames in memory. An unchanged picture needs only a repeat marker. The sender waits for an acknowledgement and accepts no remote input commands.

## Change the design

Edit [design](design), install `resvg-py==0.6.0` and run `python tools/assets.py . apps/nbs-learn` for the suite and an example app. Pass any additional app paths explicitly. Regenerate the installer icons after adding or removing app folders in the catalog. Review changes to shared `desktop.py` in each app deliberately and retest its UI.

## Publish from a fork

Set the owner, repository and release version in [catalog.json](catalog.json). Keep the release and root app.json versions in sync. Each app has its own version for caching, updates and compatibility. Update affected app versions, links and documentation before publishing. Use one immutable tag `v<release>` for the entire collection. Attach exactly the files listed by SHA256SUMS, plus SHA256SUMS itself, to that GitHub release. Keep older versioned assets available to existing launchers.

Run `python tools/verify.py --suite-only --setup <path> --sha256 <digest>` on Windows with a reviewed local build. The check installs it under a temporary profile, verifies one shortcut and its target, checks a temporary registry branch, opens all embedded tools and uninstalls the test copy.

After publication, replace the path and digest with those of the published Setup and omit `--suite-only`. This also downloads and **executes** published standalone EXEs and Python archives, exercises the Python library from the verified cache, runs the tray check and tests Explorer's companion arguments. Use the complete development environment above for the source checks.

### Forking a panel

[Panel conventions](apps/nbs-notes/kit.py) include background work, atomic text writes and the common controls. Copies travel with each standalone folder. [Collection tests](test_collection.py) cover shared code including Board and Calendar’s panel helpers, the WinGet UI, Windows and Taskbar’s window bindings, the two resource graphs and the Learn card store. Keep matching files together when fixing a bug.

Translate uses CTranslate2, SentencePiece and NumPy on the CPU. Argos packs are opt-in downloads or local imports. The build preserves each wheel’s native libraries, including separate locations for NumPy and ZXing’s same-named Microsoft runtime. Smoke-test the combined Setup as well as each standalone binary. Test a new pack by translating a known phrase in each direction without a network connection.

WinGet and Windows configuration changes require manual testing on a disposable Windows account. The automated checks never apply a real package change, edit a file association, enable clipboard monitoring, or turn on a camera or microphone.
