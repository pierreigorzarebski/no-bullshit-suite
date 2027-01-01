# NBS Dictate

Hold a button or F8 to turn speech into editable text on this PC.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-dictate.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-dictate.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

![NBS Dictate on Windows](preview.png)

## Write by speaking

1. Choose a language and click **Prepare speech**. Preparing the engine leaves the microphone off.
2. Click in the draft or select words to replace. Hold **F8** while Dictate is focused, or press and hold **Hold to speak**. Release to transcribe. Switching tools or leaving the recording control also ends the take. **Esc** cancels.
3. Review the text and edit it as needed. **Ctrl+Z** undoes an insertion. **Save text** writes a UTF-8 copy. Closing an unsaved draft asks before discarding it.
4. To use the text elsewhere, choose **Copy all** or enable **Copy each new take**, then paste in the destination. Automatic copying is off by default. Windows clipboard history or sync can keep copies.

Dictate uses the default Windows microphone. Each take goes into a temporary local folder that is removed on success, error or cancellation. The app keeps no audio history. F8 works inside the active tool only.

## Local speech engine

The first setup asks before downloading the [whisper.cpp Windows CPU build](https://github.com/ggml-org/whisper.cpp/releases/tag/b5907) and [multilingual Whisper Base](https://huggingface.co/ggerganov/whisper.cpp/blob/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin). The two downloads total about 157 MB. Transcribe and Dictate share them under `%LOCALAPPDATA%\NBS\engines\whisper-b5907-base`. [The loader](speech.py) checks SHA-256 pins, extracts only the command-line tool and its runtime libraries and verifies the installed files. Close the tools and remove that folder to clear the speech cache.

For an offline setup, set both `NBS_WHISPER` and `NBS_WHISPER_MODEL` to absolute paths to a trusted compatible whisper-cli.exe and GGML .bin model. Overrides bypass the bundled pins. Recognition runs on the CPU. NBS uses temporary local files for decoded speech and recognition output. Review generated words, names, numbers and timings before relying on them.

## Shared media engine

Use an installed `ffmpeg.exe` on PATH, or set `NBS_FFMPEG` to an absolute executable path. Without an existing copy the app asks before downloading the 39 MB [imageio-ffmpeg 0.8.2 Windows wheel](https://pypi.org/project/imageio-ffmpeg/0.8.2/). It verifies the wheel and executable with SHA-256, extracts only FFmpeg and stores it in `%LOCALAPPDATA%\NBS\engines\ffmpeg-9.0.2`. This is a separate installation shared by the suite’s media tools. Remove that folder to clear it. An explicit path takes precedence over the shared cache and PATH. Media processing stays local.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-dictate` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
