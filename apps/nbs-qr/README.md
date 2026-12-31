# NBS QR

Create and read static QR codes offline. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-qr.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.4.0/nbs-qr.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.4.0)

![NBS QR on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-qr`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Install the pinned dependencies in a virtual environment. The packaged Windows app includes them.

```powershell
python -m pip install -r requirements.txt
python main.py
```

Or run the downloadable archive with `python nbs-qr.pyz`. You can inspect its files with `python -m zipfile -l nbs-qr.pyz`.

## Static by design

Type or paste text, then press Ctrl+Enter. Save a full-size PNG or copy the generated symbol. The white border is intentional. Keep it when printing.

Read one or more QR codes from a picture, copied image or screen region. The app displays decoded text and never visits a URL. Multiple results are separated by an empty line. The preview re-encodes a single result as text, so its pattern can differ from the original. This tool is for text, not binary payloads. Treat unfamiliar links as untrusted.

Encoding and decoding run locally with ZXing-C++. See `symbols.py` for the entire conversion.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
