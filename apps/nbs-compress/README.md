# NBS Compress

Make a file fit a byte limit and inspect the actual result before saving.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-compress.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-compress.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

![NBS Compress on Windows](preview.png)

## Make it fit

1. Open a local file or drop it on the tool. Enter the maximum size in bytes, KB, MB or MiB. MB means 1,000,000 bytes. MiB means 1,048,576.
2. **Build preview** encodes a temporary copy. Compare the same frame from each file or listen to both soundtracks. The counter reports the measured bytes remaining.
3. **Save copy** writes that encoding under a new name. Changing the budget invalidates the preview. If no version fits, increase the size or shorten the video in [Cut](../nbs-cut).

Video uses two-pass H.264 with optional AAC and may reduce resolution. Audio exports to M4A. Still photos use JPEG with progressively lower quality or resolution. JPEG loses transparency. These formats are lossy. Keep the originals. The target is a ceiling, so some files finish well below it.

## Shared media engine

Use an installed `ffmpeg.exe` on PATH, or set `NBS_FFMPEG` to an absolute executable path. Without an existing copy the app asks before downloading the 39 MB [imageio-ffmpeg 0.8.2 Windows wheel](https://pypi.org/project/imageio-ffmpeg/0.8.2/). It verifies the wheel and executable with SHA-256, extracts only FFmpeg and stores it in `%LOCALAPPDATA%\NBS\engines\ffmpeg-9.0.2`. This is a separate installation shared by the suite’s media tools. Remove that folder to clear it. An explicit path takes precedence over the shared cache and PATH. Media processing stays local.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-compress` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
