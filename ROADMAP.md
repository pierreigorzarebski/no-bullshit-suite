# Build order

The [journal](JOURNAL.md) records deliveries. Each numbered entry is a project or a feature of the named project. The [library](README.md) lists the available downloads and limits.

**Released in v0.1.0** · [Suite](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.1.0) · [Learn](apps/nbs-learn) · [Rename](apps/nbs-rename) · [Text](apps/nbs-text)

**Added in v0.2.0** · [Timer](apps/nbs-timer) · [Subscriptions](apps/nbs-subscriptions) · [Search](apps/nbs-search) · [Disk](apps/nbs-disk) · [Explorer](apps/nbs-explorer) · [Rename update](https://github.com/pierreigorzarebski/nbs-rename/releases/tag/v0.2.0)

**Added in v0.3.0** · [PDF](apps/nbs-pdf) · [Screenshot](apps/nbs-screenshot) · [OCR](apps/nbs-ocr) · [Scan](apps/nbs-scan) · [QR](apps/nbs-qr) · [Backup](apps/nbs-backup)

**Added in v0.4.0** · [Player](apps/nbs-player) · [MPX Capture](apps/nbs-mpx-capture) · [Convert](apps/nbs-convert)

**Added in v0.5.0** · [One-window library](library.py) · [Compress](apps/nbs-compress) · [Cut](apps/nbs-cut) · [Audio](apps/nbs-audio)

**Added in v0.6.0** · [GIF](apps/nbs-gif) · [Transcribe](https://github.com/pierreigorzarebski/no-bullshit-suite/tree/v0.9.0/apps/nbs-transcribe) · [Dictate](https://github.com/pierreigorzarebski/no-bullshit-suite/tree/v0.9.0/apps/nbs-dictate)

**Added in v0.7.0** · [IP2IP Transfer](apps/nbs-transfer) · [Nerdz Messenger](apps/nbs-nerdz) · [Share](apps/nbs-share)

**Added in v0.8.0** · [Cast](apps/nbs-cast)

**Fixed in v0.8.1** · Cast and Share navigation titles.

**Added in v0.9.0** · [Call in Nerdz](apps/nbs-nerdz#calls) · [Remote](apps/nbs-remote) · [Download](apps/nbs-download) · [Reader](apps/nbs-reader) · [Notes](apps/nbs-notes) · [Board](apps/nbs-board) · [Translate](https://github.com/pierreigorzarebski/no-bullshit-suite/tree/v0.9.0/apps/nbs-translate) · [Calendar](apps/nbs-calendar) · [Clipboard](apps/nbs-clipboard) · [Focus](apps/nbs-focus) · [Launcher](apps/nbs-launcher) · [Monitor](apps/nbs-monitor) · [Network](apps/nbs-network) · [Windows](apps/nbs-windows) · [Defaults](apps/nbs-defaults) · [Install](apps/nbs-install) · [Uninstall](apps/nbs-uninstall) · [Taskbar](apps/nbs-taskbar)

**v0.9.1** · Removed Transcribe, Dictate and Translate. The library now contains 41 tools.

**Status** · Entries 1–22, 25–27, 30–36 and 38–48 are active. Sync and Webcam stay skipped. The original numbers remain for journal links. Remote offers attended guidance with a pointer and text. Taskbar is an optional companion, leaving Explorer in place.

## 1 · Ship the first desktop tools

Build the launcher and installer alongside the first applications. Prove that a fresh machine can get an app, run it offline and remove it without losing personal files.

1. **Suite** — one searchable Windows app, integrated tool views, Python tray and release checks.
2. **Learn** — spaced repetition, editable decks, portable cards and scheduling.
3. **Rename** — preview batch changes, guard against collisions and undo a batch.
4. **Text** — clean, sort, compare and reformat text locally.
5. **Timer** — countdowns, stopwatch and focus sessions.
6. **Subscriptions** — manually track renewals, reminders and yearly costs.

## 2 · Files and documents

Start with read-only operations. Add write operations once recovery and previews have tests.

7. **Search** — filename and content search with cancellation.
8. **Disk** — storage map, large files and verified duplicate groups.
9. **Explorer** — tabs, file operations and integration with Rename and Search.
10. **PDF** — merge, split, rotate, reorder, compress and add text. Redacted copies rebuild every page from pixels.
11. **Screenshot** — select a window or pane, scroll it vertically into one PNG, then annotate or blur. [Real capture](apps/nbs-screenshot/scrolling.png)
12. **OCR** — extract text locally from screenshots, scans and documents.
13. **Scan** — phone capture, perspective correction and multipage export.
14. **QR** — create and decode static codes offline.
15. **Backup** — scheduled snapshots to disks and network shares, with restore tests.

## 3 · Media

Reuse format probing, cancellation, progress reporting and safe output naming. Keep bulky codecs optional.

16. **Player** — MP3 and MP4 playback, queues and keyboard controls.
17. **MPX Capture** — record a browser window or region and system audio for content you can record. Include Recorder's rolling replay buffer.
18. **Convert** — drag-and-drop format conversion.
19. **Compress / Make It Fit** — target a byte budget, preview quality and verify final size.
20. **Cut** — trim, join, rotate, crop and extract audio.
21. **Audio** — capture, normalize, denoise and trim silence.
22. **GIF** — turn a recording into a GIF or animated WebP.
23. **Transcribe** — removed in v0.9.1.
24. **Dictate** — removed in v0.9.1.

## 4 · Direct connections

Start on the LAN. Require explicit pairing, permissions, revocation and tests for interrupted transfers before broader networking.

25. **IP2IP Transfer** — direct file sending, receiver approval and integrity checks.
26. **Nerdz Messenger** — paired conversations and a Send to Myself inbox.
27. **Share** — temporary folder sharing with an expiring QR link.
28. **Sync** — skipped.
29. **Webcam** — skipped.
30. **Cast** — mirror one window, a selected area or the primary display to a paired PC.
31. **Call** — audio, video and screen sharing in Nerdz.
32. **Remote** — attended desktop assistance with visible controls and immediate disconnect.
33. **Download** — queues, resume and bandwidth limits.

## 5 · Reading and thinking

34. **Reader** — EPUB, PDF and comic archives with highlights and bookmarks.
35. **Notes** — Markdown files, backlinks, search and export to Learn.
36. **Board** — infinite canvas for diagrams and sketches.
37. **Translate** — removed in v0.9.1.
38. **Calendar** — local events, tasks, reminders and optional CalDAV.
39. **Clipboard** — opt-in history, snippets, exclusions and automatic expiry.
40. **Focus** — scheduled blocks with an accessible override.

## 6 · Windows integration

Deeper operating-system changes come last. Make them reversible and keep the standard desktop available as a fallback.

41. **Launcher** — apps, calculator, conversions and Search.
42. **Monitor** — understandable process and resource history.
43. **Network** — usage per app and connection controls.
44. **Windows** — tiling, saved layouts and display management.
45. **Defaults** — file associations, context menus and startup settings.
46. **Install** — graphical package browsing and updates beyond the suite.
47. **Uninstall** — program removal and a reviewable leftovers report.
48. **Taskbar experiment** — optional companion bar. Evaluate shell replacement only with crash recovery and a tested way back to Explorer.
