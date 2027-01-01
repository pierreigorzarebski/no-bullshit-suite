# NBS Scan

Straighten phone photos and build a PDF. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.0/nbs-scan.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.0/nbs-scan.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.8.0)

![NBS Scan on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-scan`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Install the pinned dependencies in a virtual environment. The packaged Windows app includes them.

```powershell
python -m pip install -r requirements.txt
python main.py
```

Or run the downloadable archive with `python nbs-scan.pyz`. You can inspect its files with `python -m zipfile -l nbs-scan.pyz`.

## Paper to PDF

Open JPEG, PNG, BMP, WebP or TIFF photos. Drag the yellow handles to the four page corners. **Preview** straightens the image with a perspective transform. Rotate, reorder and set grayscale per page. **Save PDF** exports the current order at 200 dpi, without the original photo metadata. For searchable text, open the PDF in [NBS OCR](https://github.com/pierreigorzarebski/no-bullshit-suite/tree/main/apps/nbs-ocr).

## From phone

You can always import photos over USB. For one wireless photo, connect both devices to the same **trusted private Wi-Fi**, choose **From phone**, pick the PC's local address and explicitly open the link. Scan the QR code with the phone's camera, take a JPEG or PNG and tap **Send to PC**.

This opens an unencrypted HTTP listener on that one IPv4 interface. Use USB for sensitive material. Anyone who obtains the random link could submit a photo while it is active. The link closes after one accepted photo, three minutes, or closing the dialog. There is no file listing or remote access to the page collection. The app does not change firewall settings.

If your firewall or network blocks the transfer, use **Add photos** instead. Wireless uploads have a 20 MiB limit. Images are limited to 36 megapixels. The app keeps pages in memory until you close it, so export large jobs in batches.

`pages.py` contains the perspective solver. The one-photo receiver is in `phone.py`. Tests use a loopback connection only.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
