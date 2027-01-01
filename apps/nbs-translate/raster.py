"""Bounded PDFium rendering shared by the preview and export paths."""


def render(document, index, scale=2, angle=0, max_pixels=24_000_000):
    page = document[index]
    try:
        w, h = page.get_size()
        if min(w, h) <= 0 or (w * scale + 1) * (h * scale + 1) > max_pixels:
            raise ValueError(
                f"Page {index + 1} is too large to render at this resolution."
            )
        bitmap = page.render(scale=scale, rotation=angle, draw_annots=True)
        try:
            return bitmap.to_pil().convert("RGB")
        finally:
            bitmap.close()
    finally:
        page.close()
