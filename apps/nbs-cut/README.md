# NBS Cut

Trim and join clips, crop edges, turn a shot or extract just the sound.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-cut.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-cut.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

![NBS Cut on Windows](preview.png)

## Build a timeline

- Drop one or more videos, then use **Move up** or **Move down** to set the order. Opening more files appends them.
- Select a clip. Enter its in and out times as seconds or hh:mm:ss.sss. Crop values remove pixels from each source edge before clockwise rotation. **Apply & preview** shows the first frame of the selected range. Edits also apply when you change rows or export.
- **Export timeline** creates a fresh file. MP4 uses the first edited clip’s even dimensions and fits later clips inside with padding. Output is H.264 at 30 fps. Where sound exists, AAC stereo includes silent gaps for clips without audio.
- Choose WAV or MP3 to extract the timeline’s audio. At least one clip must have sound. The tool re-encodes the selected ranges. It uses the first video and audio tracks and omits subtitles.

## Shared media engine

Use an installed `ffmpeg.exe` on PATH, or set `NBS_FFMPEG` to an absolute executable path. Without an existing copy the app asks before downloading the 39 MB [imageio-ffmpeg 0.8.2 Windows wheel](https://pypi.org/project/imageio-ffmpeg/0.8.2/). It verifies the wheel and executable with SHA-256, extracts only FFmpeg and stores it in `%LOCALAPPDATA%\NBS\engines\ffmpeg-9.0.2`. This is a separate installation shared by the suite’s media tools. Remove that folder to clear it. An explicit path takes precedence over the shared cache and PATH. Media processing stays local.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-cut` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
