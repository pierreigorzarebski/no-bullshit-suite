# NBS Translate

Offline text translation with optional screen recognition.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-translate.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-translate.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

![NBS Translate on Windows](preview.png)

Choose a pair, then **Get pack** to download a checksum-verified English → French or French → English model from [Argos](https://github.com/argosopentech/argospm-index). Alternatively, import a trusted single-pair `.argosmodel` with a SentencePiece tokenizer and CTranslate2 model. Packs reside in the local Translate data folder. The installer contains the runtime, with no bundled language packs.

Paste up to 12,000 characters or choose **Screen region** to read text with the Windows OCR engine. Install a matching Windows OCR language first. The selected image and text stay on this computer. Long passages are split into smaller batches, so check important translations.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-translate` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
