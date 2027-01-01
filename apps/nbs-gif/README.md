# NBS GIF

Turn a recording into an animated GIF or WebP. Inspect the loop before saving it.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-gif.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-gif.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

![NBS GIF on Windows](preview.png)

## Build a loop

1. Open a video or drop it on the tool. Enter the start and end in seconds. The initial range covers up to five seconds.
2. Choose a width and frame rate. Smaller frames and lower rates usually reduce file size. The tool preserves the aspect ratio and leaves out sound.
3. Choose GIF or WebP and click **Build loop**. The preview plays the encoded frames with the actual byte count. Pause to inspect an edge, gradient or caption.
4. **Save copy** writes that exact encoding under a new name. Changing a setting invalidates the preview.

GIF uses a palette generated across the clip and a second pass for dithering. WebP uses FFmpeg’s animated WebP encoder. A static clip can compress to a single frame. If that happens, select a range with more movement.

## Shared media engine

Use an installed `ffmpeg.exe` on PATH, or set `NBS_FFMPEG` to an absolute executable path. Without an existing copy the app asks before downloading the 39 MB [imageio-ffmpeg 0.8.2 Windows wheel](https://pypi.org/project/imageio-ffmpeg/0.8.2/). It verifies the wheel and executable with SHA-256, extracts only FFmpeg and stores it in `%LOCALAPPDATA%\NBS\engines\ffmpeg-9.0.2`. This is a separate installation shared by the suite’s media tools. Remove that folder to clear it. An explicit path takes precedence over the shared cache and PATH. Media processing stays local.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-gif` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
