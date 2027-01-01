# NBS Convert

Drop local files from Explorer, choose a format and convert the queue without replacing the originals.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-convert.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-convert.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Convert on Windows](preview.png)

## Batch conversion

Choose MP4 or WebM for video. Choose MP3, AAC in M4A, FLAC, WAV or Opus for audio only. Audio formats also extract the first audio track from a video. Video exports use the first video stream and optional first audio stream. Subtitles, additional tracks, cover art and chapters are not carried over.

Leave the folder blank to save beside each source. Existing names receive a number. The app converts one file at a time, stages output in the destination and renames only after successful encoding. **Cancel** stops the current encoder and leaves completed files intact. Select a row for its output path or error.

## Shared media engine

Use an installed `ffmpeg.exe` on PATH, or set `NBS_FFMPEG` to an absolute executable path. Without an existing copy the app asks before downloading the 39 MB [imageio-ffmpeg 0.8.2 Windows wheel](https://pypi.org/project/imageio-ffmpeg/0.8.2/). It verifies the wheel and executable with SHA-256, extracts only FFmpeg and stores it in `%LOCALAPPDATA%\NBS\engines\ffmpeg-9.0.2`. This is a separate installation shared by the suite’s media tools. Remove that folder to clear it. An explicit path takes precedence over the shared cache and PATH. Media processing stays local.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-convert` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
