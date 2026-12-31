![No Bullshit Suite](design/banner.svg)

## The manifesto

**You own your computer. You should be able to use it on your terms.**

- Free software, with source you can read, change and share.
- No accounts to unlock local features. No subscriptions, ads, tracking or paid tiers.
- No watermarks, artificial limits, bundled offers or forced updates.
- Local work stays local. Network features explain what they send and where.
- Your files belong to you. Use open formats and make it easy to leave.
- Each tool works independently. Close it and it stops running.
- Keep installation optional wherever possible. Make removal straightforward.

## Get the apps

**[Download NBS Setup for Windows x64](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/latest/download/NBS-Setup.exe)** · [Release notes and SHA-256](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/latest)

Select the apps you want, then search for **NBS** in Start. Setup downloads each selected app from its own GitHub release. It installs for your Windows account and registers each tool in **Settings → Apps → Installed apps**. The executables are unsigned.

<details>
<summary>Preview the installer</summary>

![NBS Setup showing the three available applications](design/setup.png)

</details>

### Prefer Python?

Use Python 3.11+ with Tk on Windows. The launcher and the current apps use the standard library. No pip install is required.

```powershell
git clone https://github.com/pierreigorzarebski/no-bullshit-suite.git
cd no-bullshit-suite
python main.py
```

Right-click the yellow **N** in the notification area to open an app. Windows may put the icon under the overflow arrow. Choose **Exit NBS** to stop the launcher. Open apps keep running independently.

The first run downloads all the Python apps as readable `.pyz` ZIP archives. No app launches until you select it. You can inspect each step before running any downloaded code.

```powershell
python main.py --list
python main.py --fetch
python -m zipfile -l "$env:LOCALAPPDATA\NBS\source\nbs-learn\0.1.0\nbs-learn.pyz"
python main.py --run nbs-learn
```

## The collection

Small, independent desktop tools for Windows, maintained by [Pierre Igor Zarebski](https://github.com/pierreigorzarebski). Each application has its own repository, version and tests.

[Build order](ROADMAP.md) · [Project journal](JOURNAL.md) · [Desktop design](design) · [Build guide](BUILD.md)

| App | What it does | Release |
| --- | --- | --- |
| [NBS Learn](https://github.com/pierreigorzarebski/nbs-learn) | Study flashcards offline and keep your review history in CSV. | [v0.1.0](https://github.com/pierreigorzarebski/nbs-learn/releases/tag/v0.1.0) |
| [NBS Rename](https://github.com/pierreigorzarebski/nbs-rename) | Preview a batch of file names and undo the last change. | [v0.1.0](https://github.com/pierreigorzarebski/nbs-rename/releases/tag/v0.1.0) |
| [NBS Text](https://github.com/pierreigorzarebski/nbs-text) | Clean, sort and compare text in two editable panes. | [v0.1.0](https://github.com/pierreigorzarebski/nbs-text/releases/tag/v0.1.0) |

## What runs on your machine

- [The catalog](catalog.json) pins release versions and SHA-256 digests. [The downloader](delivery.py) verifies files before replacing the cache. A hash checks the file against the catalog. You still need to trust the catalog and the code you choose to run.
- A valid cached copy works offline. There is no update service. For new releases, download a newer Setup or update your checkout and restart the launcher.
- [Setup](install.py) stores executables under `%LOCALAPPDATA%\NBS\apps`, keeps a copy of Setup for removal and uses Windows PowerShell to create per-user shortcuts. Remove an app through Settings or Setup. Your data stays under `%LOCALAPPDATA%\NBS\data`.
- [The tray launcher](tray.py) keeps its Python archives under `%LOCALAPPDATA%\NBS\source`. After exiting, you can delete this cache separately. It creates no shortcuts or startup entries.

## Desktop design

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/dark.png">
  <img alt="NBS colours, icons and Learn on Windows" src="design/light.png">
</picture>

[Dark mode](design/dark.png) · [SVG icons](design/icons) · [Colour values](design/tokens.json)

The icon set includes planned applications. The table above lists those available now.

## Forks welcome

This is a personal portfolio. Please fork anything you want to take in another direction. I don't actively review unsolicited pull requests. The projects use the [GNU GPL, version 3 or later](LICENSE).
