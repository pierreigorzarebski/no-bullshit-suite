"""Static QR symbols with a quiet zone. Never follow decoded links."""

import zxingcpp as zx
from PIL import Image


def encode(text):
    if not text:
        raise ValueError("Enter text or a link first.")
    if len(text.encode("utf-8")) > 7089:
        raise ValueError("Too long for a single QR code.")
    try:
        symbol = zx.create_barcode(text, zx.BarcodeFormat.QRCode)
        raw = zx.write_barcode_to_image(symbol, scale=10, add_quiet_zones=True)
    except (ValueError, RuntimeError) as exc:
        raise ValueError("This text does not fit in a QR code.") from exc
    h, w = raw.shape
    return Image.frombytes("L", (w, h), memoryview(raw).tobytes())
