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
