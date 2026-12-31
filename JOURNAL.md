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
