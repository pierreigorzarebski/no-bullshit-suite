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

## One app, 44 tools

**[Download NBS Setup for Windows x64](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/latest/download/NBS-Setup.exe)** · [Release notes and SHA-256](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/latest)

Setup installs one app for your Windows account. Search for **NBS** in Start. Open a tool in the library, then press **Ctrl+K** to find another one. **Open tools** returns to work in progress. **Close tool** ends that session. The tray menu opens tools in the same window.

Use **Pin** inside a tool, or right-click its card, to keep it at the top. Choose **Pinned** to see just your favourites. Search understands tasks such as `video call`, `calculator` and `EPUB`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/suite-dark.png">
  <img alt="The NBS library with search, category filters and 44 desktop tools" src="design/suite.png">
</picture>

**New in v0.9** · [Nerdz Messenger](apps/nbs-nerdz) adds calls between paired PCs. Both microphones and cameras start off. You can talk, turn on video or share a window. [Remote](apps/nbs-remote) lets a helper point at a shared screen while you keep control.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="apps/nbs-nerdz/call-dark.png">
  <img alt="Nerdz Messenger in a call, showing a shared NBS Board" src="apps/nbs-nerdz/call.png">
</picture>

**For study** · Mark a passage in [Reader](apps/nbs-reader), write linked Markdown in [Notes](apps/nbs-notes) and send question-and-answer pairs to [Learn](apps/nbs-learn). [Translate](apps/nbs-translate) works locally after you add a language pack.

**For Windows** · Arrange a workspace with [Windows](apps/nbs-windows), see which apps used your connection in [Network](apps/nbs-network) or try the optional [Taskbar](apps/nbs-taskbar) alongside Explorer.

<details>
<summary>Preview Cast</summary>


<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/cast-dark.png">
  <img alt="Cast sharing a sample window on the local network" src="design/cast.png">
</picture>

*Cast is sharing a test window showing [Nerdz Messenger](apps/nbs-nerdz) with fictional messages. All previews use sample data.*

</details>

**Scrolling screenshots** · [Screenshot](apps/nbs-screenshot) captures a whole scrolling window. Pick a browser page or drag around one pane and let it scroll from top to bottom. [See the eight-view PNG](apps/nbs-screenshot/scrolling.png).

**Upgrading?** Close NBS and run the new Setup. It replaces recognized per-tool shortcuts and uninstall entries with a single suite entry. Existing data stays in place. Old executables remain available for scheduled jobs. The Windows builds are unsigned.

<details>
<summary>Preview the installer</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/setup-dark.png">
  <img alt="NBS Setup for the current Windows user" src="design/setup.png">
</picture>

</details>

### Prefer Python?

Use 64-bit Windows Python 3.11+ with Tk. The launcher itself uses the standard library.

```powershell
git clone https://github.com/pierreigorzarebski/no-bullshit-suite.git
cd no-bullshit-suite
python main.py
```

Right-click the yellow **N** in the notification area to jump to a tool. Windows may put the icon under the overflow arrow. **Exit NBS** closes the suite and its tool sessions. Stop recordings before exiting.

Already have a checkout? Exit the tray, run `git pull --ff-only` from the suite folder and restart `python main.py` to get the new catalog.

The first run downloads all the Python apps as readable `.pyz` ZIP archives. No app launches until you select it. Some tools need extra libraries, listed per app in [wheels.json](wheels.json). If your isolated Python environment lacks the exact versions, the launcher asks before fetching wheels from PyPI. It installs them into private environments under `%LOCALAPPDATA%\NBS\runtimes` using [pinned hashes](wheels.json).

```powershell
python main.py --list
python main.py --fetch
python -m zipfile -l "$env:LOCALAPPDATA\NBS\source\nbs-learn\0.1.2\nbs-learn.pyz"
python main.py --run nbs-learn
```

## The collection

Small, independent desktop tools for Windows, maintained by [Pierre Igor Zarebski](https://github.com/pierreigorzarebski). All 44 tools live in [one checkout](apps). Each folder contains its own entry point, license, tests and instructions. Copy an app folder to use it independently or fork the whole suite.

[Build order](ROADMAP.md) · [Project journal](JOURNAL.md) · [Desktop design](design) · [Build guide](BUILD.md)

| Source | What it does | Standalone downloads |
| --- | --- | --- |
| [NBS Learn](apps/nbs-learn) | Study flashcards offline and keep your review history in CSV. | [v0.1.2 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-learn.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-learn.pyz) |
| [NBS Rename](apps/nbs-rename) | Preview a batch of file names and undo the last change. | [v0.2.1 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-rename.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-rename.pyz) |
| [NBS Text](apps/nbs-text) | Clean, sort and compare text in two editable panes. | [v0.1.1 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-text.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-text.pyz) |
| [NBS Timer](apps/nbs-timer) | Run a countdown, record laps and schedule focus rounds. | [v0.1.1 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-timer.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-timer.pyz) |
| [NBS Subscriptions](apps/nbs-subscriptions) | Track renewals manually and compare yearly costs by currency. | [v0.1.1 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-subscriptions.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-subscriptions.pyz) |
| [NBS Search](apps/nbs-search) | Find files by name, pattern or text without an index. | [v0.1.1 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-search.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-search.pyz) |
| [NBS Disk](apps/nbs-disk) | Map folder sizes, find large files and compare duplicates byte by byte. | [v0.1.1 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-disk.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-disk.pyz) |
| [NBS Explorer](apps/nbs-explorer) | Manage files in tabs and open companion tools in context. | [v0.1.1 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-explorer.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-explorer.pyz) |
| [NBS PDF](apps/nbs-pdf) | Merge, split and rotate pages, add text or redact a flattened copy. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-pdf.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-pdf.pyz) |
| [NBS Screenshot](apps/nbs-screenshot) | Select a scrolling window, capture its full height, then annotate one PNG. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-screenshot.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-screenshot.pyz) |
| [NBS OCR](apps/nbs-ocr) | Convert a region, long screenshot, photo or PDF to text with Windows OCR. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-ocr.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-ocr.pyz) |
| [NBS Scan](apps/nbs-scan) | Straighten photos from a camera or phone and export a multipage PDF. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-scan.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-scan.pyz) |
| [NBS QR](apps/nbs-qr) | Create and inspect static QR codes locally from files, clipboard or screen. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-qr.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-qr.pyz) |
| [NBS Backup](apps/nbs-backup) | Schedule folder snapshots, verify stored files and restore a new copy. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-backup.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-backup.pyz) |
| [NBS Player](apps/nbs-player) | Play local audio and video with a queue, seeking, repeat and keyboard controls. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-player.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-player.pyz) |
| [NBS MPX Capture](apps/nbs-mpx-capture) | Record a visible window, a region or system audio, or save recent replay clips. | [v0.1.1 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-mpx-capture.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-mpx-capture.pyz) |
| [NBS Convert](apps/nbs-convert) | Drop files into a queue and export MP4, WebM, MP3, M4A, FLAC, WAV or Opus. | [v0.1.1 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-convert.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-convert.pyz) |
| [NBS Audio](apps/nbs-audio) | Record, clean up and normalize audio. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-audio.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-audio.pyz) |
| [NBS Compress](apps/nbs-compress) | Fit a photo, video or audio file under a limit. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-compress.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-compress.pyz) |
| [NBS Cut](apps/nbs-cut) | Trim, join, rotate and crop local video. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-cut.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-cut.pyz) |
| [NBS GIF](apps/nbs-gif) | Select a video range, preview a silent loop and save GIF or WebP. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-gif.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-gif.pyz) |
| [NBS Transcribe](apps/nbs-transcribe) | Review timed captions and export SRT, WebVTT or plain text. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-transcribe.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-transcribe.pyz) |
| [NBS Dictate](apps/nbs-dictate) | Hold F8 to speak into an editable draft with optional clipboard output. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-dictate.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-dictate.pyz) |
| [NBS IP2IP Transfer](apps/nbs-transfer) | Approve a file, check its digest and keep existing files intact. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-transfer.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-transfer.pyz) |
| [NBS Nerdz Messenger](apps/nbs-nerdz) | Chat, call and share a screen with one paired PC. | [v0.2.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-nerdz.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-nerdz.pyz) |
| [NBS Share](apps/nbs-share) | Offer read-only downloads through an expiring QR link. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-share.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-share.pyz) |
| [NBS Cast](apps/nbs-cast) | Share a window, region or display with one viewer on a private network. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-cast.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-cast.pyz) |
| [NBS Remote](apps/nbs-remote) | Guide a paired screen with a pointer and notes. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-remote.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-remote.pyz) |
| [NBS Download](apps/nbs-download) | Queue, pause and resume downloads. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-download.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-download.pyz) |
| [NBS Reader](apps/nbs-reader) | Read books and comics, bookmark and highlight. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-reader.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-reader.pyz) |
| [NBS Notes](apps/nbs-notes) | Write Markdown, link notes and create cards. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-notes.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-notes.pyz) |
| [NBS Board](apps/nbs-board) | Sketch and connect ideas on an open canvas. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-board.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-board.pyz) |
| [NBS Translate](apps/nbs-translate) | Translate text or a screen selection offline. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-translate.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-translate.pyz) |
| [NBS Calendar](apps/nbs-calendar) | Plan events and set local reminders. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-calendar.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-calendar.pyz) |
| [NBS Clipboard](apps/nbs-clipboard) | Keep an optional text history and snippets. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-clipboard.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-clipboard.pyz) |
| [NBS Focus](apps/nbs-focus) | Schedule focus blocks with a quick override. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-focus.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-focus.pyz) |
| [NBS Launcher](apps/nbs-launcher) | Open apps, calculate and convert units. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-launcher.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-launcher.pyz) |
| [NBS Monitor](apps/nbs-monitor) | See resource history and running apps. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-monitor.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-monitor.pyz) |
| [NBS Network](apps/nbs-network) | Review network use and connection controls. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-network.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-network.pyz) |
| [NBS Windows](apps/nbs-windows) | Tile windows, save and restore layouts. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-windows.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-windows.pyz) |
| [NBS Defaults](apps/nbs-defaults) | Manage file associations and startup choices. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-defaults.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-defaults.pyz) |
| [NBS Install](apps/nbs-install) | Browse packages and review available updates. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-install.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-install.pyz) |
| [NBS Uninstall](apps/nbs-uninstall) | Remove software and inspect leftovers. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-uninstall.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-uninstall.pyz) |
| [NBS Taskbar](apps/nbs-taskbar) | Keep a companion bar for open windows. | [v0.1.0 · EXE](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-taskbar.exe) · [PYZ](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-taskbar.pyz) |

### Connect two devices

In **Cast** choose a window, drag a rectangle or select the primary display. Review the preview and choose **Create invitation**. On the other PC select **View screen** and enter the address. Compare all code groups over a trusted channel, approve on both PCs and choose **Start sharing**. **F11** opens the viewer full screen. The presenter can stop with **Ctrl+Shift+F12**. Region and display capture include overlapping windows and notifications. [Cast instructions and limits](apps/nbs-cast)

In **Nerdz Messenger** select **Pair** on both PCs. One person creates the invitation on a private IPv4 interface. The other enters the address and port. Compare all four code groups in person or over a trusted channel. Approve only if every group matches. Two ticks indicate the other device confirmed saving a message. Search with **Ctrl+F**, right-click to star a message, or keep a note in **Send to Myself**. Select **Call** to invite a connected peer. Camera video uses FFmpeg. [Call controls and limits](apps/nbs-nerdz#calls)

In **IP2IP Transfer**, the receiver chooses the destination and creates the invitation. Compare codes as in Nerdz, then review the file name and size before accepting. Cast, Nerdz and Transfer use TLS 1.3, require approval for each connection and store their private keys locally. The keys and Nerdz history are unencrypted on disk.

For **Share**, review the list of visible files at the top level, choose an interface and duration, then start sharing. Anyone with the link can download those files over **unencrypted HTTP**. Use trusted networks only. **Stop sharing** or close the tool to revoke the link early. Returning to the library leaves the link active.

### Make a loop or write with your voice

Drop a screen recording into **GIF** and select a range in seconds. Adjust width and frame rate, then **Build loop** to see the actual animation and its file size. **Save copy** keeps those bytes.

In **Transcribe**, select a recording and language. Play back individual lines and correct names, words and timings before exporting. In **Dictate**, choose **Prepare speech**, then hold **F8** while the tool is active. Release to insert at the cursor. Esc cancels. Copy a finished draft or enable automatic copying for new takes.

Both speech tools ask before downloading a shared [whisper.cpp engine and multilingual model](apps/nbs-transcribe#local-speech-engine) of about 157 MB. Processing runs locally. Recordings and temporary files stay on the PC. Copying can put text in Windows clipboard history or sync.

### Record, watch and convert

In MPX Capture, choose a full recording or a rolling history. Press **Select & record**, then click inside a visible window or drag a rectangle. **Ctrl+Shift+F9** saves a recent replay. **Ctrl+Shift+F10** stops and saves. Keep the area visible. The default speaker mix includes other apps and notifications. Only record material you may capture.

Drop the result into Player or Convert. Player uses installed Windows codecs. MPX Capture and the media editors, including both speech tools, use a local FFmpeg installation or ask before fetching a shared, hash-checked copy from PyPI. The optional download is about 39 MB. Media stays on the PC. [Engine details and location](apps/nbs-convert#shared-media-engine)

### Capture a document

Open **Screenshot** and choose **Scrolling window**. Click inside the document, leave it visible and check the last line in the preview. Esc stops capture. Endless feeds, changing content and controls that ignore wheel messages can stop early. Save the PNG and open it in **OCR** for editable text. For paper documents, start in **Scan** and export a PDF. Use **PDF** to combine pages and mark a copy.

Scan's optional phone link uses unencrypted HTTP for one photo on trusted Wi-Fi. USB import also works. Backup writes unencrypted snapshots. Remove any daily backup schedule before uninstalling or moving Backup.

### A file workflow

Open a project folder in Explorer. **Disk** maps the space used by each subfolder. **Search** looks inside text files or filters filenames. Select files in Explorer and choose **Batch rename** to preview a new naming scheme. Press F5 in Explorer after making changes.

### Personal controls

Clipboard history starts off. If enabled, it expires in memory. Saved snippets remain in plain text. Calendar reminders and Focus blocks require their tools to remain open. CalDAV import and publishing are manual. Install and Uninstall use WinGet for external software with explicit review and confirmation. A leftovers report never deletes files. The optional Notepad context-menu entry can be removed in Defaults.

## What runs on your machine

- [The catalog](catalog.json) pins release versions and SHA-256 digests. [The downloader](delivery.py) verifies files before replacing the cache. A hash checks the file against the catalog. You still need to trust the catalog and the code you choose to run.
- A valid cached copy works offline. There is no update service. For new releases, download a newer Setup or update your checkout and restart the launcher.
- [Setup](install.py) bundles all tools in `%LOCALAPPDATA%\NBS\suite\NBS.exe`. It uses Windows PowerShell to create one per-user shortcut. Remove **No Bullshit Suite** in **Settings → Apps → Installed apps**. Your data stays under `%LOCALAPPDATA%\NBS\data`.
- [The Python launcher](main.py) keeps its Python archives under `%LOCALAPPDATA%\NBS\source`. After exiting, you can delete this cache separately. It creates no shortcuts or startup entries.

## Desktop design

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/dark.png">
  <img alt="NBS colours, icons and Learn on Windows" src="design/light.png">
</picture>

[Dark mode](design/dark.png) · [SVG icons](design/icons) · [Colour values](design/tokens.json)

## Forks welcome

This is a personal portfolio. Please fork anything you want to take in another direction. I don't actively review unsolicited pull requests. The projects use the [GNU GPL, version 3 or later](LICENSE).
