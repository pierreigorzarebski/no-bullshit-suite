# Project journal

A project earns **tested** after its checks pass locally, **pushed** after the remote commit is verified and **released** after the public assets are checked. The [roadmap](ROADMAP.md) includes ideas that have no code yet.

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
