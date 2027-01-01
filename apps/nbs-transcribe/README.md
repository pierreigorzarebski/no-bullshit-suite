# NBS Transcribe

Transcribe recordings locally, correct the text and export subtitles.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.6.0/nbs-transcribe.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.6.0/nbs-transcribe.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.6.0)

![NBS Transcribe on Windows](preview.png)

## Review a recording

- Open a file or drop it on the tool. Select its spoken language or use automatic detection. Click **Transcribe**. Audio comes from the first audio stream of the recording.
- Select a row to edit its words and start or end time. Use hh:mm:ss.mmm. The editor checks for reversed or overlapping lines. **Play line** plays the chosen interval through Windows. **Remove** deletes a caption from the draft.
- Choose **SRT**, **VTT** or **TXT**, then **Export** and select a folder. Subtitles use millisecond timestamps. TXT exports the full text without timings. Existing files stay intact. **Copy text** sends the transcript to the clipboard.

## Local speech engine

The first setup asks before downloading the [whisper.cpp Windows CPU build](https://github.com/ggml-org/whisper.cpp/releases/tag/b5907) and [multilingual Whisper Base](https://huggingface.co/ggerganov/whisper.cpp/blob/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin). The two downloads total about 157 MB. Transcribe and Dictate share them under `%LOCALAPPDATA%\NBS\engines\whisper-b5907-base`. [The loader](speech.py) checks SHA-256 pins, extracts only the command-line tool and its runtime libraries and verifies the installed files. Close the tools and remove that folder to clear the speech cache.

For an offline setup, set both `NBS_WHISPER` and `NBS_WHISPER_MODEL` to absolute paths to a trusted compatible whisper-cli.exe and GGML .bin model. Overrides bypass the bundled pins. Recognition runs on the CPU. NBS uses temporary local files for decoded speech and recognition output. Review generated words, names, numbers and timings before relying on them.

## Shared media engine

Use an installed `ffmpeg.exe` on PATH, or set `NBS_FFMPEG` to an absolute executable path. Without an existing copy the app asks before downloading the 39 MB [imageio-ffmpeg 0.8.2 Windows wheel](https://pypi.org/project/imageio-ffmpeg/0.8.2/). It verifies the wheel and executable with SHA-256, extracts only FFmpeg and stores it in `%LOCALAPPDATA%\NBS\engines\ffmpeg-9.0.2`. This is a separate installation shared by the suite’s media tools. Remove that folder to clear it. An explicit path takes precedence over the shared cache and PATH. Media processing stays local.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-transcribe` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
