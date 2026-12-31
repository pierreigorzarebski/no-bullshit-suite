"""Static QR symbols with a quiet zone. Never follow decoded links."""

import zxingcpp as zx
from PIL import Image, ImageOps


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


def decode(image):
    if image.width * image.height > 50_000_000:
        raise ValueError("Choose a smaller image or crop the code first.")
    items = zx.read_barcodes(
        ImageOps.exif_transpose(image).convert("RGB"),
        formats=zx.BarcodeFormat.QRCode,
        text_mode=zx.TextMode.Plain,
    )
    if not items:
        raise ValueError("No QR code found. Try a clearer crop.")
    return [item.text for item in items]
