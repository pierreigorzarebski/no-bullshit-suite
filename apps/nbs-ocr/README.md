# NBS OCR

Extract text from images, screen areas and PDFs. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-ocr.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-ocr.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.4.0)

![NBS OCR on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-ocr`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Install the pinned dependencies in a virtual environment. The packaged Windows app includes them.

```powershell
python -m pip install -r requirements.txt
python main.py
```

Or run the downloadable archive with `python nbs-ocr.pyz`. You can inspect its files with `python -m zipfile -l nbs-ocr.pyz`.

## Get editable text

Drag around a screen region, paste a copied picture, or open a photo, multipage TIFF or PDF. Read the result, correct mistakes, then copy everything or save UTF-8 text. Tall images from NBS Screenshot are divided into strips. Prefer a crop for small text or dense columns.

Recognition uses the Windows OCR engine with your installed profile languages. Windows PowerShell 5.1 and a compatible Windows OCR language pack are required. No cloud API, account or model download. Keep an eye on line breaks, columns, handwriting and page boundaries. This produces plain text with a blank line between pages.

`recognize.py` passes one temporary PNG at a time to a fixed PowerShell script via an environment variable. It deletes the temporary folder on normal completion, including handled failures. PDFium renders PDFs locally. To exercise the real engine as well as the standard tests, set `$env:NBS_TEST_OCR = "1"` on a PC with English recognition available.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
