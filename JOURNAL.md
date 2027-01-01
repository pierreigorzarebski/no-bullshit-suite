# Project journal

A project earns **tested** after its checks pass locally, **pushed** after the remote commit is verified and **released** after the public assets are checked. The [roadmap](ROADMAP.md) keeps the original build order and the two skipped items.

## 2026-12-31 · Foundation

- Established the suite manifesto, the public build order and the fork policy.
- Chose GPL-3.0-or-later for the suite and its applications.
- Designed two delivery paths. The per-user Windows installer creates Start menu shortcuts. The Python launcher uses a notification-area menu and separately cached source archives.
- Chose Learn as the first application. It exercises persistent data, offline use and portability without needing an external service or a large runtime.

## 2026-12-31 · Desktop design and first release

- Created an original wordmark, ten SVG application icons, a two-theme palette and shared Tk controls. The [design guide](design) includes real Windows captures.
- Checked the reference at widths from 320 to 1,200 pixels in both themes. Contrast tests cover primary actions, header text, work surfaces and selected states.
- **NBS Learn v0.1.0** · [Pushed](https://github.com/pierreigorzarebski/nbs-learn/commit/75f5f7ccfdfc6b1843d755df59778c674aa5a79b) · [Released](https://github.com/pierreigorzarebski/nbs-learn/releases/tag/v0.1.0). Six tests passed, including rollback of a malformed import and theme changes during editing and review. Launched the EXE and PYZ under temporary Windows profiles. The three release asset digests matched local SHA-256 values.

## 2026-12-31 · First utility releases

- **NBS Rename v0.1.0** · [Pushed](https://github.com/pierreigorzarebski/nbs-rename/commit/53717104dca875aee1687240e489c6ddb70ee3c7) · [Released](https://github.com/pierreigorzarebski/nbs-rename/releases/tag/v0.1.0). Seven tests covered preview, reserved names, conflicts, external edits, rollback and undo. Undo lasts for the current session.
- **NBS Text v0.1.0** · [Pushed](https://github.com/pierreigorzarebski/nbs-text/commit/8f8e22507e536c9730210ec0f5f501d1e0d96dde) · [Released](https://github.com/pierreigorzarebski/nbs-text/releases/tag/v0.1.0). Seven tests covered Unicode, line endings, formatting, sorting, duplicate removal and diff output.
- All three application repositories passed GitHub Actions on Windows with Python 3.11 and 3.13. Their release digests matched the local builds.

## 2026-12-31 · Delivery

- Added per-user Setup, per-app Start menu shortcuts and removal through Windows Settings. The source launcher checks the Python archives and opens them from a native notification menu.
- Downloaded and launched all six public packages in temporary profiles. Verified shortcut targets, registry entries and removal without using the personal Start menu.
- An interface test exposed a second quit message left by the tray window. Removed the redundant message and added a regression check for selecting a single application.
- **No Bullshit Suite v0.1.0** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/b3a1ebe84f0e67219239f1bab5f52c07a1b02186) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.1.0) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53046260709). Thirteen suite tests passed. The unsigned installer was built and opened on Windows x64. The public download matched the tested build.
- Compared every file in the three public Python archives with the corresponding GitHub source tag. All 18 files matched byte for byte, with the entry point named `__main__.py` inside the ZIP.

### Release boundary

The installer catalog contains Learn, Rename and Text. Installation tests used temporary locations and registry keys. Windows Search indexing on a fresh machine remains unverified. Next in the [build order](ROADMAP.md) are Timer and Subscriptions.

## 2026-12-31 · Completing the first desktop tools

- **NBS Timer v0.1.0** · [Pushed](https://github.com/pierreigorzarebski/nbs-timer/commit/87cd490c7a8a2bd501b27f22ec97ad99582de972) · [Released](https://github.com/pierreigorzarebski/nbs-timer/releases/tag/v0.1.0). Seven tests covered clock transitions, paused laps, late ticks, input errors and running several modes in the same window. Focus rounds require an explicit start after a break.
- **NBS Subscriptions v0.1.0** · [Pushed](https://github.com/pierreigorzarebski/nbs-subscriptions/commit/82dc5ddc3ab3d17695af64ef472a4577d51e32c8) · [Released](https://github.com/pierreigorzarebski/nbs-subscriptions/releases/tag/v0.1.0). Ten tests covered renewal dates, leap years, currency separation, JSON imports and the actual renewal form. Reminders run only while the app is open.
- Verified the release digests and launched both packaging formats for each project.

## 2026-12-31 · Files and storage

- **NBS Search v0.1.0** · [Pushed](https://github.com/pierreigorzarebski/nbs-search/commit/dd2ec5aa673d96a0388ba0b1d4a8c8535fc5373d) · [Released](https://github.com/pierreigorzarebski/nbs-search/releases/tag/v0.1.0). Eight tests covered patterns, UTF-8 and UTF-16 content, matches across read boundaries, cancellation and starting another scan.
- **NBS Disk v0.1.0** · [Pushed](https://github.com/pierreigorzarebski/nbs-disk/commit/34bb72a08f1f1cc645e2748aac6fcba329db86ba) · [Released](https://github.com/pierreigorzarebski/nbs-disk/releases/tag/v0.1.0). Seven tests covered the size map, hard links, changed files, cancellation and duplicate comparisons. The app reads contents only when asked to check duplicates.
- **NBS Rename v0.2.0** · [Pushed](https://github.com/pierreigorzarebski/nbs-rename/commit/fff032d098f22935fcff05d2d315bf51650f2e26) · [Released](https://github.com/pierreigorzarebski/nbs-rename/releases/tag/v0.2.0). Nine tests passed. The new file selection argument opens a preview. Users still confirm every batch.
- **NBS Explorer v0.1.0** · [Pushed](https://github.com/pierreigorzarebski/nbs-explorer/commit/e35eeebdc11a1c89a9052909fce30b0e83d776ed) · [Released](https://github.com/pierreigorzarebski/nbs-explorer/releases/tag/v0.1.0). Fourteen tests covered tab histories, navigation, sorting, filters, companion commands and Windows shell operations. Copy and move used actual temporary files. Recycling was simulated, with separate tests for user cancellation and the requested Windows warning.

### Suite v0.2.0 checks

- Updated the installer to show eight apps with individual icons, version changes and bulk selection. Existing apps start unchecked. A v0.1.0 user should select Rename for the Explorer integration.
- All 15 suite tests passed. The public integration check fetched and launched 16 app packages, verified temporary shortcuts and Windows registration, exercised the notification icon and removed the test installations.
- Matched all 56 files in the eight published Python archives to their source tags. Checked the Explorer companion pins and opened Search, Disk and Rename with the expected arguments in both formats.
- The binaries remain unsigned. Fresh-machine Windows Search indexing has yet to be verified. [PDF is next](ROADMAP.md).

**No Bullshit Suite v0.2.0** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/e1322c449e1dbe630e5f926bb6816ba3fd0e831c) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.2.0) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53048375432). The installer downloaded from the public release matched the local Windows build. The catalog now covers roadmap items 1 through 9.

### After the release

The main branches now read Tk widget options once during theme changes, improve error reporting at worker and Windows callback boundaries and clarify validation in the subscriptions importer. Ruff and all 83 local tests passed across the nine repositories. Release tags and downloads remain unchanged.

## 2026-12-31 · Capture, documents and backup

- Built and opened all six EXEs and Python archives on Windows x64. All 122 local tests passed in the initial check across the suite and 14 apps, including the opt-in English OCR test. The local integration run verified 28 launch paths, temporary Start shortcuts, uninstall entries, the notification icon and Explorer companion arguments, then removed the test installs.
- **Screenshot** · [Pushed](https://github.com/pierreigorzarebski/nbs-screenshot/commit/a030a861a03fe71d11f2cf6aacfb2a704961d98f) · [Released](https://github.com/pierreigorzarebski/nbs-screenshot/releases/tag/v0.1.0) · [Windows CI](https://github.com/pierreigorzarebski/nbs-screenshot/actions/runs/53050591538). Sixteen views reproduced every pixel of a 640 × 2,413 test document in a square-cornered window. The [Edge demo](https://github.com/pierreigorzarebski/nbs-screenshot/blob/main/scrolling.png) captured eight views from a halfway start. All content outside the four rounded corners matched a full-page reference. A second page preserved all 2,226 moving rows with one fixed header and footer.
- **PDF** rebuilt marked pages from pixels. The redaction test checked the rendered mask, text extraction, the embedded image, metadata and an attached file. The trade-off is an image-only document.
- **OCR** read a synthetic line with the installed Windows engine. Tests also checked multipage PDF order and lossless slicing of a long screenshot.
- **Scan** corrected four corners, exported multiple pages and rejected a second upload. The phone test used loopback. A physical phone and a real Wi-Fi link remain untested.
- **QR** decoded rotated, multilingual and multiple symbols offline.
- **Backup** restored two versions, preserved empty directories and rejected damaged objects, unsafe paths and overwrite attempts. Task Scheduler calls were mocked. No live task was registered and no network share was modified.
- Added private, opt-in Python dependencies with pinned wheel hashes. Tested clean environments for all five apps with extra packages. Scan and QR reused the same environment.
- Fixed a YAML parsing problem in the new dependency-install step. Screenshot's Windows jobs passed after quoting the wheel selector. GitHub temporarily limited new repository creation, so the remaining local builds stayed out of the public catalog during verification.

## 2027-01-01 · One repository

- Consolidated all 14 application folders under [apps](apps), with standalone entry points, previews, tests and licenses. The previous standalone releases remain available for older installations.
- Made one suite tag the source of every new download. Setup fetches the selected apps and the tray caches all Python archives on first launch. The suite release version selects the download location and each app version identifies its cache and installation.
- Rebuilt all eight earlier tools with their post-release fixes. Explorer pins the new Disk, Rename and Search files. Added a collection test runner, catalog checks and a release packager.
- All 126 local tests passed across the new checkout with English OCR enabled. The packager checked each archive against its app folder and staged 29 downloads plus SHA256SUMS.

### Public release verification

**No Bullshit Suite v0.3.0** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/503e9f5c6b693464ab8a90fd2620374bcbc8a44e) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.3.0) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53052514247)

- Published [PDF](apps/nbs-pdf), [Screenshot](apps/nbs-screenshot), [OCR](apps/nbs-ocr), [Scan](apps/nbs-scan), [QR](apps/nbs-qr) and [Backup](apps/nbs-backup) alongside the eight earlier tools. The [scrolling example](apps/nbs-screenshot/scrolling.png) and its [offline test page](apps/nbs-screenshot/tools/scroll-demo.html) are included.
- Fixed the Backup fixture to compare canonical paths on machines that report a short alias for the temporary directory. Windows CI passed on Python 3.11 and 3.13. The live OCR test runs separately on a PC with English recognition installed.
- Verified the 30 release asset digests. Downloaded Setup from the public latest-release URL and matched it against the tested binary. Compared all 101 files in the 14 Python archives byte for byte with the tagged source.
- Downloaded and launched every published EXE and PYZ under temporary Windows profiles. Checked 14 shortcut targets, registration and removal, Explorer's three companion tools and the tray icon. No live Start menu or user backup schedule was changed. The builds are unsigned. Fresh-machine Windows Search indexing remains unverified.

Next in the [roadmap](ROADMAP.md) is **Player**, followed by **MPX Capture**.

## 2027-01-01 · Media tools

- **[Player](apps/nbs-player)** uses Windows Media Foundation for embedded playback. A silent MP3 and an H.264/AAC MP4 exercised seeking, pause, resume, queue advance and the end state. Playback depends on installed Windows codecs.
- **[MPX Capture](apps/nbs-mpx-capture)** records a visible window, a fixed region or the default speaker mix. Added rolling replay, explicit start, keyboard stop and replay export on a worker thread. Windows exposed a WASAPI loopback device. Integration checks used silent synthetic audio instead of recording the user's desktop sound.
- **[Convert](apps/nbs-convert)** accepts Explorer drops, reports per-file progress, cancels stalled encoders and avoids overwriting existing names. A two-file Windows drop and seven output formats passed. Independent probing put all seven durations within 0.01 seconds of a five-second input.
- The initial recording pipeline repeated frames. Replaced that path with a reusable Windows bitmap and an integer frame clock for audio and video. A visible Edge test produced 118 distinct frames at 956 × 628. A separate 24 fps fixture produced 130 distinct frames. Audio and video durations differed by at most one millisecond in the synthetic replay check.
- Added [an opt-in desktop integration test](tools/check_media.py). The repeat run decoded all formats, advanced the player queue and saved 96/96 and 128/128 distinct frames in two replay clips. The regular local suite passed all 149 tests with the English OCR check enabled.
- MPX Capture and Convert use an existing FFmpeg installation or ask before fetching one shared copy. Verified both the wheel and binary hashes. Tested the MPX Python archive in a clean, private environment with the pinned PyAudioWPatch wheel.

### Public verification for v0.4.0

**No Bullshit Suite v0.4.0** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/edf3130a1d3470cae39a0efb17de973dab86689f) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.4.0) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53054742258)

- Verified all 36 release assets and matched the public Setup download to the tested installer. All 128 files inside the 17 Python archives matched the tagged source byte for byte.
- The public integration check launched all 17 EXEs and 17 Python archives. Verified temporary shortcut targets, registry entries, uninstall cleanup, the tray icon and three Explorer companion actions. The personal Start menu was left untouched.
- The builds remain unsigned. Live speaker capture, long-session device changes and Windows Search indexing on a fresh machine are still unverified.

Next in the [roadmap](ROADMAP.md) are **Compress / Make It Fit**, **Cut** and **Audio**.

## 2027-01-01 · One window and three editors

- Built [Library](library.py) around one Tk window. Ctrl+K focuses tool search. Switching tools preserves drafts and running jobs. Explorer sends selected files and folders directly to Rename, Disk and Search. The tray uses the same open sessions.
- [Setup](install.py) now installs one executable with one Start menu shortcut and one Windows uninstall entry. Upgrades check shortcut targets and registered locations before retiring per-tool entries. Existing files, settings and old executable paths used by scheduled tasks stay in place.
- [Compress](apps/nbs-compress) measured a 351,442-byte MP4 against a 360,000-byte budget. Photo, audio and silent portrait video also passed size checks. Saving copies the preview bytes.
- [Cut](apps/nbs-cut) joined a cropped, rotated shot with a silent portrait clip. Verified the MP4 geometry and matching WAV and MP3 durations. [Audio](apps/nbs-audio) cleaned six seconds of generated input to 4.11 seconds, retaining the pause between sections. Tested recording with a simulated input device.
- An interactive check exposed a collision between Ctrl+K and Tk's delete-to-end-of-line binding. Reserved the shortcut for navigation and verified the text on both sides of the cursor survives. Updated Learn to release its database when its view closes.
- Added [an integrated editing test](tools/check_editing.py) with generated local fixtures. It switches tools mid-encode, saves the measured output, joins clips and processes audio in one window.
- All 162 local tests passed across the suite and 20 tool folders with Windows OCR enabled. Verified shortcut creation, upgrade ownership checks, uninstall cleanup and all 20 hosted views with a temporary profile. The installed build and the Python archive cache each passed the same-window check.
- Windows CI exposed a short-path mismatch during legacy cleanup. WScript expanded the runner's 8.3 profile name before comparing the target. Setup now matches the expected path in either spelling. Added a regression test with a real short directory alias and a long-form shortcut target.

### Public verification for v0.5.0

**No Bullshit Suite v0.5.0** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/cdd448297cbc76091bbe044e3a8e4cb20247516b) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.5.0) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53058303762)

- Both Python 3.11 and 3.13 passed on Windows. The expanded local suite passed 163 tests. Verified all 42 release assets and compared 162 archived files against the public tag.
- Installed the public download in a temporary profile. Verified one shortcut, all 20 embedded tools and the same library from downloaded Python archives. Launched 20 standalone EXEs and 20 Python archives, then checked the tray and three Explorer companion actions.

## 2027-01-01 · Installer follow-up

A manual launch and removal check passed under a normal Windows environment. A custom PowerShell module search path could hide the Windows hash command and leave the program file behind. Setup now scopes its helper processes to the Windows module directory. Added a removal test that also verifies the helper leaves a newer file at the same path alone.

### Public verification for v0.5.1

**No Bullshit Suite v0.5.1** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/521536e4e36c7380b69c249b652e0c39cc716451) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.5.1) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53058750152)

- All 164 local tests passed. Windows CI passed on Python 3.11 and 3.13. Verified all 42 uploads and matched all 162 files in the published Python archives to the tag. The 40 standalone downloads are byte-identical to v0.5.0.
- Downloaded Setup from the public latest-release URL and verified SHA-256 `6cb4a236e01fb36e6dfe494982533088243c3fd411fe69e467179428ef23720d`. Verified one Start shortcut in a temporary Programs folder and all 20 tools under a single Tk root. A disposable installed copy opened directly to Library and exited cleanly. The removal helper waited for the file lock to clear in both default and custom shell environments.
- The personal Start menu was untouched. Windows Search indexing on a fresh machine, a real microphone and live speaker capture remain unverified. Windows builds are unsigned.

Next on the [roadmap](ROADMAP.md) are **GIF**, **Transcribe** and **Dictate**.

## 2027-01-01 · Animated images and local speech

- [GIF](apps/nbs-gif) turns a video range into a silent GIF or animated WebP. The preview decodes one frame at a time and pauses in hidden views. Saving preserves the exact preview bytes. A two-second test produced 24 frames at 320 × 180 in each format, measuring 2,000 ms and 1,999 ms.
- [Transcribe](https://github.com/pierreigorzarebski/no-bullshit-suite/tree/v0.9.0/apps/nbs-transcribe) produced four timed captions from a synthetic nine-second meeting recording. Edited a line and verified the change in TXT, SRT and WebVTT. Digital silence is checked before invoking the recognizer.
- [Dictate](https://github.com/pierreigorzarebski/no-bullshit-suite/tree/v0.9.0/apps/nbs-dictate) prepares the engine without opening the microphone. Hold F8 or the button while focused. Release to insert, or press Esc to cancel. A simulated microphone test verified that switching views stops the take and cancellation leaves the text unchanged. Copying each new take is opt-in.
- Both tools share pinned local [speech runtime files](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/v0.9.0/apps/nbs-transcribe/speech.py). Downloaded the CPU engine and multilingual model into an isolated test profile, verified the archive, model and extracted binaries, then reused the cached files. The model stays outside Setup.
- The [desktop integration check](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/v0.9.0/tools/check_speech.py) uses a generated test pattern, Windows speech synthesis and a simulated input device. A physical microphone and multilingual accuracy remain unverified. Review machine-generated captions before sharing them.
- All 178 local tests across the suite and 23 tool folders passed with the Windows OCR check enabled. Setup created a single shortcut in a temporary Programs folder and opened every view under the same Tk root.

### Public verification for v0.6.0

**No Bullshit Suite v0.6.0** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/e0abe2f6d0c6d871180c5c15b033271ff54b8a4b) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.6.0) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53059943863)

- Windows CI passed on Python 3.11 and 3.13. Verified all 48 release assets against local hashes. All 195 files inside the 23 public Python archives matched the tag.
- Downloaded Setup from the latest-release URL and verified SHA-256 `2cab7a21ee3c6828d29a428fc9e4efbc465a29ea5392bc3c8a988fb85ccab7b8`. Tested one shortcut, all 23 embedded views, normal Library startup, exit and removal in disposable profiles. The personal Start menu stayed untouched. Windows builds remain unsigned.
- Launched all 23 standalone EXEs and 23 Python archives. Verified the integrated Python launcher, the tray icon and three Explorer companion actions. The downloaded archives passed the animation, caption and simulated microphone checks. A separate F8 press and release test verified text insertion and undo.

Next on the [roadmap](ROADMAP.md) are **IP2IP Transfer**, **Nerdz Messenger** and **Share**.

## 2027-01-01 · Direct connections

- [Nerdz Messenger](apps/nbs-nerdz) pairs two profiles, keeps an offline notes thread and stores drafts, stars and unread counts in SQLite. The [light](apps/nbs-nerdz/preview.png) and [dark](apps/nbs-nerdz/preview-dark.png) previews use fictional data. The conversation list and composer stay in the same window. Pairing uses the transcript area.
- [IP2IP Transfer](apps/nbs-transfer) waits for pairing approval on both sides, then shows the recipient the proposed file name and size. Verified a normal file, an empty file, an existing destination, refusal, interruption and a mismatched digest. An interrupted or invalid transfer leaves no final file.
- [Share](apps/nbs-share) gives a browser temporary read-only access to the visible files reviewed in its panel. Tested QR decoding, exact download bytes, expiry, revocation, replacement of a file and exclusion of hidden paths and subfolders.
- [The hosted integration test](tools/check_lan.py) exercised matching codes, two-way chat, a saved-message receipt, draft restoration, a theme switch, disconnection, a file transfer and a browser download on loopback. The suite test run includes this check. All 194 local unit tests across 27 projects passed with Windows OCR enabled.
- Fixed draft restoration on startup, scrolling the conversation list before the first click and case-insensitive search for accented text. The first combined build missed a cryptography submodule. Updated the packager to include it and report future startup failures without blocking on a dialog.
- Compare codes over a trusted channel for every pairing. Device keys and chat history are unencrypted on disk. Share uses unencrypted HTTP and grants access to anyone holding its link until expiry or revocation. A physical LAN, phone scanning and firewall prompts remain unverified.

### Public verification for v0.7.0

**No Bullshit Suite v0.7.0** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/1c00378a1e22e20da85365423cad5d108d2d1623) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.7.0) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53062558098)

- Windows CI passed on Python 3.11 and 3.13. All 54 uploaded files matched the local build. The 221 files inside the 26 public Python archives matched the tagged source.
- Downloaded Setup from the latest-release URL and verified SHA-256 `68eb8a535e62aea1276a070a528badb341cd0cd4f8843697e6bdaaee9565b48e`. Verified one shortcut, all 26 views, ordinary library startup, exit and removal in disposable profiles. Windows binaries remain unsigned.
- Launched all 26 standalone EXEs and 26 Python archives. Verified the tray, three Explorer companion actions and the hosted messaging, transfer and sharing workflows using the public archives. Each new tool also opened with its own hash-checked Python dependencies in a fresh environment.
- In a separate loopback check, two test profiles exchanged seven messages, disconnected and paired again. The same conversation reopened with its starred message intact. [Nerdz inside the suite](design/nerdz.png) shows this check with fictional data.

Next on the [roadmap](ROADMAP.md) are **Sync**, **Webcam** and **Cast**.

## 2027-01-01 · Cast

- Skipped roadmap items 28 and 29, Sync and Webcam. Kept the original numbering. [Cast](apps/nbs-cast) is item 30 and the 27th tool in the library.
- The presenter selects a window, region or primary display, checks a private still preview and invites one viewer. After both people compare codes and approve, the presenter explicitly starts sharing. The viewer can switch to full screen. A floating pause and stop bar remains visible when the suite is minimized.
- Cast reuses the [pairing code](apps/nbs-cast/pairing.py) with its own device key and protocol name. The [stream](apps/nbs-cast/stream.py) waits for each acknowledgement, replaces stale pictures and sends a repeat marker for identical frames. No audio or remote input is supported.
- The [hosted check](tools/check_lan.py) uses generated pictures. Verified two-sided approval, full screen, the suite header indicator, blanking on pause, resume and disconnect. Unit tests cover declined pairing, invalid frames, size limits and unexpected viewer commands. All 200 local tests passed across 28 projects with Windows OCR enabled.
- Ran the [native Windows check](tools/check_cast.py) on a disposable window. A separate test with the Nerdz sample matched every pixel in the local preview. The viewer received both light and dark content over loopback. Closing the window ended the cast. Also tested a known-colour rectangular region, the stop bar while minimized and restoring the suite on Stop.
- Setup created one shortcut in a disposable Programs folder and opened all 27 tools inside the same window. Tested normal startup and removal, all Python views and a clean environment with the pinned Cast dependencies. Physical LAN performance, firewall prompts, whole-monitor capture and multiple displays remain unverified.

### Public verification for v0.8.0

**No Bullshit Suite v0.8.0** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/3c2972c53d326ef4153d75cc02a98fb9fcc71a85) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.8.0) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53064122940)

- Verified all 56 uploads and compared all 233 files in the 27 public Python archives to the tag. Verified the installer, launched the 27 EXEs and 27 Python archives, and exercised the tray and Explorer actions. Repeated the four connection workflows with downloaded archives. Verified Escape cancellation and click selection on a disposable window.
- A visual check of the integrated Cast panel found a navigation title showing an internal Tk widget path. Both Cast and Share had a panel label with the same attribute name as the host's heading.

### Navigation fix for v0.8.1

- Separated the suite title from controls inside each tool. The packaging check now verifies the displayed heading of every tool against the catalog. A [regression test](test_interface.py) changes the panel labels, navigates away and checks both tools when reopened.
- All 201 local tests passed. Checked [light](design/cast.png) and [dark](design/cast-dark.png) views during a live session with a disposable window showing the Nerdz sample. The low data rate in the captures reflects a stationary picture.

### Public verification for v0.8.1

**No Bullshit Suite v0.8.1** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/539f8fdefa9766fe8e98292354517d52e356b2b6) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.8.1) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53064626456)

- Both Python 3.11 and 3.13 jobs passed. Confirmed all 56 release asset digests. The 54 standalone files are byte-for-byte identical to the ones launched for v0.8.0. All 233 files inside the Python archives matched the new tag.
- Downloaded Setup from the latest-release URL and verified SHA-256 `89057363400d7db6493e68d4ea5355e666b5460fc2327e6c3d38a3edfa488a3c`. Checked one Start menu shortcut, 27 hosted views, navigation titles, normal startup, exit and removal in disposable profiles. Windows binaries remain unsigned.
- Verified all 27 tool headings from the public Python archives and tested the notification icon. Repeated the four connection workflows and a native Windows capture session using the published Cast archive on loopback.

Next on the [roadmap](ROADMAP.md) is **31. Call** in Nerdz Messenger.

## 2027-01-01 · Roadmap 31–48 and polish

- Built [Call](apps/nbs-nerdz#calls) into Nerdz Messenger and added [Remote](apps/nbs-remote) · [Download](apps/nbs-download) · [Reader](apps/nbs-reader) · [Notes](apps/nbs-notes) · [Board](apps/nbs-board) · [Translate](https://github.com/pierreigorzarebski/no-bullshit-suite/tree/v0.9.0/apps/nbs-translate) · [Calendar](apps/nbs-calendar) · [Clipboard](apps/nbs-clipboard) · [Focus](apps/nbs-focus) · [Launcher](apps/nbs-launcher) · [Monitor](apps/nbs-monitor) · [Network](apps/nbs-network) · [Windows](apps/nbs-windows) · [Defaults](apps/nbs-defaults) · [Install](apps/nbs-install) · [Uninstall](apps/nbs-uninstall) · [Taskbar](apps/nbs-taskbar). This brings the library to 44 tools. Sync and Webcam stay skipped.
- Kept a single installation, shortcut and notification icon. Added library pins and search terms for common tasks. Captured light and dark screenshots using fictional contacts, notes, windows and package lists.
- Connected two disposable profiles over loopback. Compared pairing codes, declined and answered calls, carried generated PCM and JPEG frames over the chat connection, then returned to chat. Verified Cast and Remote pause and stop. In Remote the helper sends only a pointer location or short text. No remote keystrokes or commands are supported.
- Exercised a local HTTP server for interrupted downloads, transferred Markdown cards to Learn, reopened PDF highlights and a board, and translated English and French with both checksum-pinned packs. Checked ICS files and simulated CalDAV import and publishing. Live CalDAV accounts and real A/V devices remain untested.
- Tested the temporary window mover and restored its exact rectangle. Read Windows app-usage totals and searched WinGet, reviewed a package and listed upgrades without installing or removing software. Simulated the WinGet change command, protected menu entries and clipboard exclusions. Opened and dismissed the companion bar. Explorer stays responsible for the shell. Replacing it would need separate crash recovery and rollback testing.
- Fixed a Windows packager name collision in Notes. Kept the ZXing and NumPy runtime DLL in both wheel-specific directories after the combined executable caught a problem that individual builds missed. Verified fresh hash-locked Python environments for Translate, Nerdz, Network, Reader and Remote. Added [panel workflow checks](tools/check_panels.py) and shared-module drift checks.
- **Tested locally** · Passed 242 tests across 45 projects, the native test-window capture and pointer checks, the paired loopback sessions and the panel workflows. Verified one temporary Windows shortcut, all 44 embedded tools and all 44 cached Python archives. Started the installed library normally, closed it and verified cleanup. Checked 348 local Markdown links and both desktop design themes at five viewport widths.

### Public verification for v0.9.0

**No Bullshit Suite v0.9.0** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/2ca8feb6928876f0898526113fc02a44f4775a7a) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53068692952)

- The public tag points to the tested commit. Both Windows jobs passed on Python 3.11 and 3.13. Matched all 90 asset digests to the local build and all 377 files inside the Python archives to the published source tag.
- Downloaded Setup from the latest-release URL. Its SHA-256 is `6e063059a0cb3c5195e3d454a2528449ae85d72b8cc867b03ea3ae3b542d8559`. Verified one Start menu shortcut, 44 hosted views, normal startup, clean exit and removal in disposable profiles. Windows binaries are unsigned.
- Downloaded and launched the 44 standalone EXEs and 44 PYZ archives. Repeated the Python library and notification icon checks, Explorer handoffs, the five connection workflows and the new panel workflows using the released files.
- With network connections blocked for the translation step, the downloaded Translate archive produced the expected sentence in English and French. The downloaded Remote archive showed the helper pointer over a Windows test window and disconnected when the window closed.

The original build order now has first implementations for all requested entries. Sync and Webcam were skipped by request. The [roadmap](ROADMAP.md) preserves the numbering.

## 2027-01-01 · Retired three tools

- Removed Translate, Transcribe and Dictate from the catalog, search, categories, tray menu, Python downloads and Windows build. The library now contains 41 tools. Existing user files and optional downloads are left in place.
- Removed the language and speech code and its dependency locks. Moved the GIF and WebP checks to [check_gif.py](tools/check_gif.py). Earlier journal links point to the last release containing those tools.
- Added checks for stale pins, navigation entries and unused dependencies. The release keeps the single Start menu shortcut.
- **Tested locally** · Passed 229 tests in the suite and 41 app folders, plus the paired connection, panel and animation export checks. Inspected the packaged installer for the exact 41 embedded archives and confirmed that the retired launch commands are unavailable. An upgrade from v0.9.0 with stale pins kept one shortcut and preserved a sample note. The other 82 standalone files are byte-identical to their v0.9.0 builds.

### Public verification for v0.9.1

**No Bullshit Suite v0.9.1** · [Pushed](https://github.com/pierreigorzarebski/no-bullshit-suite/commit/90386e994f6b2cc37d867e2702a6ae41f5a91220) · [Released](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1) · [Windows CI passed](https://github.com/pierreigorzarebski/no-bullshit-suite/actions/runs/53103490121)

- Both Python 3.11 and 3.13 jobs passed. All 84 release assets matched the build. No retired tools appeared in the release downloads. All 345 files in the 41 published Python archives matched the source tag.
- The downloaded Windows installer measured 33,075,441 bytes and had SHA-256 `8440e50611b8f954b4dd263e1f88702555658475914ed9017e3d229fcac71a3e`. Verified one shortcut, all 41 embedded views, normal startup, clean exit and removal in disposable profiles. Windows builds remain unsigned.
- Verified all 41 downloaded Python views and the tray icon. Repeated the loopback connection and panel workflow tests against those public archives.
