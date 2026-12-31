# NBS MPX Capture

Record a visible browser window or region to MP4, or save the default Windows output as M4A.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-mpx-capture.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-mpx-capture.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.4.0)

![NBS MPX Capture on Windows](preview.png)

## Make a recording

Choose a folder and **Full recording** or a rolling history of 30, 60 or 120 seconds. Set the frame rate and choose whether to include the cursor and system audio.

- **Select & record** hides the controls. Click inside the visible document or drag around a region. Esc cancels the picker. Capture starts after selection.
- **Ctrl+Shift+F10** stops and saves. You can also restore MPX from the taskbar and press **Stop and save**.
- **Ctrl+Shift+F9** saves recent complete segments in replay mode without stopping. Stop includes the last partial interval. Expect up to two seconds of variation at a segment boundary.
- **System audio only** records the default speaker mix without video. There is no microphone fallback. To capture a single tab's sound, silence other apps first.

Only capture material you have permission to record. The selected rectangle records **visible screen pixels**, including notifications and overlays. Keep it unobscured. Window mode checks for movement and covering windows at nine points. A manually drawn region stays fixed. Protected or hardware-overlay surfaces may appear black. These checks do not guarantee privacy.

## Storage and timing

Two-second video and PCM segments stay in a temporary directory on the destination drive until export. Leave room for both the segments and final file. A crash or disk error can lose the current recording. Replay drops old segments automatically. Use a smaller region or lower frame rate if the encoder falls behind.

`frames.py` reads pixels with Windows GDI. `sound.py` opens WASAPI loopback only when requested. `recording.py` derives audio sample counts from the video frame counter, including rates such as 44.1 kHz. System audio requires PyAudioWPatch in Python, included in the Windows build.

## Shared media engine

Use an installed `ffmpeg.exe` on PATH, or set `NBS_FFMPEG` to an absolute executable path. Without an existing copy the app asks before downloading the 39 MB [imageio-ffmpeg 0.8.2 Windows wheel](https://pypi.org/project/imageio-ffmpeg/0.8.2/). It verifies the wheel and executable with SHA-256, extracts only FFmpeg and stores it in `%LOCALAPPDATA%\NBS\engines\ffmpeg-9.0.2`. This is a separate installation shared by Convert and MPX Capture. Remove that folder to clear it. An explicit path takes precedence over the shared cache and PATH. Media processing stays local.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-mpx-capture` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
