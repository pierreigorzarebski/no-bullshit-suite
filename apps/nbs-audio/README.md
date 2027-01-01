# NBS Audio

Record from the default Windows microphone or clean up an existing track.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.6.0/nbs-audio.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.6.0/nbs-audio.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.6.0)

![NBS Audio on Windows](preview.png)

## Record or open

Choose a save folder. **Record microphone** starts a take using the default Windows input. **Stop & save WAV** closes the take and keeps the original WAV even if you decline the optional editor download. Stop before closing or switching away from a recording session. Recording ends automatically before the WAV size limit. A device or disk failure can lose an unfinished take.

Open an existing recording or drop a video to work with its first audio stream. The waveform shows up to five minutes. Playback uses Windows codecs.

## Export a copy

- **Trim silent edges** detects silence below −45 dB for at least 250 ms, retaining a 50 ms margin. Pauses between phrases stay in place.
- **Reduce noise** applies FFmpeg’s adaptive FFT filter. Check the result for changes in quieter speech.
- **Normalize** measures loudness first, then targets the selected LUFS value with a −1.5 dB true peak target. Extremely short or quiet tracks may need normalization disabled.

Choose WAV, FLAC or MP3 and export at 48 kHz. Compare the result using **Play original** and **Play export**.

## Shared media engine

Use an installed `ffmpeg.exe` on PATH, or set `NBS_FFMPEG` to an absolute executable path. Without an existing copy the app asks before downloading the 39 MB [imageio-ffmpeg 0.8.2 Windows wheel](https://pypi.org/project/imageio-ffmpeg/0.8.2/). It verifies the wheel and executable with SHA-256, extracts only FFmpeg and stores it in `%LOCALAPPDATA%\NBS\engines\ffmpeg-9.0.2`. This is a separate installation shared by the suite’s media tools. Remove that folder to clear it. An explicit path takes precedence over the shared cache and PATH. Media processing stays local.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-audio` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
