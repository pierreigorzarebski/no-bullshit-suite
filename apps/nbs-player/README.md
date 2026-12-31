# NBS Player

Play local audio and video in a single window with an editable queue.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-player.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-player.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.4.0)

![NBS Player on Windows](preview.png)

## Playback

Drop files from Explorer or choose **Add files**. The first file starts playing. Double-click a row to jump to it. Move or remove selected items with the queue controls. Repeat wraps around at the end. The volume slider changes only this player. No listening history is stored.

| Shortcut | Action |
| --- | --- |
| Ctrl+O | Add files |
| Space | Play or pause |
| Left / Right | Seek five seconds |
| Ctrl+Left / Ctrl+Right | Previous or next track |
| F11 / Esc | Enter or leave full screen |

Runs on Windows Media Foundation through [MFPlay](https://learn.microsoft.com/en-us/windows/win32/api/mfplay/nf-mfplay-mfpcreatemediaplayer). MP3 and H.264/AAC MP4 are the main targets. Other containers depend on installed Windows codecs. Windows N editions may need the Media Feature Pack. Unsupported files stop the queue. There are no codec or network downloads.

`playback.py` contains the Windows binding. `playlist.py` holds queue state. Run `python main.py "first.mp3" "next.mp4"` to open several files at startup.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-player` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
